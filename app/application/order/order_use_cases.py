
from uuid import UUID
from decimal import Decimal

from fastapi import HTTPException

from app.interfaces.schemas.order_schema import (
    OrderCreateRequest,
    OrderResponse,
    OrderItemResponse,
)

from app.infrastructure.repositories.order_group_repository import (
    OrderGroupRepository,
)

from app.infrastructure.repositories.order_repository import (
    OrderRepository,
)

from app.domain.order.order_entity import (
    OrderEntity,
    OrderItemEntity,
)


# ── Mapeo de entidades a respuestas ──────────────────────────────────────────

def _item_resp(e: OrderItemEntity) -> OrderItemResponse:
    return OrderItemResponse(
        id=e.id,
        product_id=e.product_id,
        product_name=e.product_name,
        item_type=e.item_type,
        quantity=e.quantity,
        unit_price=e.unit_price,
        subtotal=e.subtotal,
        is_free=e.is_free,
        variant_id=e.variant_id,
        variant_name=e.variant_name,
        menu_slot_id=e.menu_slot_id,
        menu_entry_id=e.menu_entry_id,
        parent_item_id=e.parent_item_id,
        notes=e.notes,
        children=[
            _item_resp(child)
            for child in (e.children or [])
        ],
    )


def _order_resp(e: OrderEntity) -> OrderResponse:
    return OrderResponse(
        id=e.id,
        group_id=e.group_id,
        status=e.status,
        total=e.total,
        type=e.type,
        notes=e.notes,
        disposables_qty=e.disposables_qty,
        items=[
            _item_resp(item)
            for item in (e.items or [])
        ],
    )


# ── Preparar items para imprimir la comanda ───────────────────────────────────

def _build_comanda_items(order_items: list) -> list:

    def _to_dict(item) -> dict:
        return {
            "product_id": str(item.product_id),
            "product_name": item.product_name,
            "sale_type": item.item_type,
            "cantidad": item.quantity,
            "notas": item.notes or "",
            "variant_id": (
                str(item.variant_id)
                if item.variant_id else ""
            ),
            "variant_name": item.variant_name or "",
            "children": [
                _to_dict(child)
                for child in (item.children or [])
            ],
        }

    return [
        _to_dict(item)
        for item in order_items
    ]


# ── Recalcular total del grupo ────────────────────────────────────────────────

def _recalculate_group_total(
    group_repo: OrderGroupRepository,
    group_id: UUID,
    branch_id: UUID,
) -> None:

    total = group_repo.get_group_total(
        group_id=group_id,
        branch_id=branch_id,
    )

    group_repo.update_total(
        group_id=group_id,
        branch_id=branch_id,
        total=Decimal(total or 0),
    )


# ── Obtener pedido ────────────────────────────────────────────────────────────

class GetOrderUseCase:

    def __init__(self, repo: OrderRepository):
        self._repo = repo

    def execute(
        self,
        order_id: UUID,
        branch_id: UUID,
    ) -> OrderResponse:

        entity = self._repo.get_by_id(
            order_id=order_id,
            branch_id=branch_id,
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Orden no encontrada",
            )

        return _order_resp(entity)


# ── Crear pedido ──────────────────────────────────────────────────────────────


class CreateOrderUseCase:

    def __init__(
        self,
        group_repo: OrderGroupRepository,
        order_repo: OrderRepository,
    ):
        self._group_repo = group_repo
        self._order_repo = order_repo

    def execute(
        self,
        group_id: UUID,
        data: OrderCreateRequest,
        branch_id: UUID,
    ) -> OrderResponse:

        # --------------------------------------------------
        # VALIDAR GRUPO
        # --------------------------------------------------

        group = self._group_repo.get_by_id(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not group:
            raise HTTPException(
                status_code=404,
                detail="Grupo no encontrado",
            )

        if group.status != "abierto":
            raise HTTPException(
                status_code=400,
                detail="El grupo no está abierto",
            )

        # --------------------------------------------------
        # CREAR ORDEN
        # --------------------------------------------------

        order_model = self._order_repo.create(
            group_id=group_id,
            branch_id=branch_id,
            type=data.type,
            notes=data.notes,
            disposables_qty=data.disposables_qty,
        )

        if not order_model:
            raise HTTPException(
                status_code=404,
                detail="Grupo no encontrado en esta sucursal",
            )

        order_id = order_model.id
        order_total = Decimal("0")

        # --------------------------------------------------
        # CONTAR MENÚS SOLICITADOS
        # --------------------------------------------------

        menu_count = sum(
            item.quantity
            for item in data.items
            if item.sale_type == "menu"
        )

        # --------------------------------------------------
        # PROCESAR ITEMS
        # --------------------------------------------------

        for item_req in data.items:

            item_parts = []
            is_free = False

            # ----------------------------------------------
            # MENU
            # ----------------------------------------------

            if item_req.sale_type == "menu":

                if not item_req.menu_slot_id:
                    raise HTTPException(
                        status_code=400,
                        detail="Los items de menú requieren menu_slot_id",
                    )

                has_role = self._order_repo.product_has_menu_role(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                    menu_role="MAIN",
                )

                if not has_role:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "El producto debe pertenecer a una categoría "
                            "configurada como plato principal del menú"
                        ),
                    )

                unit_price = self._order_repo.get_slot_price(
                    slot_id=item_req.menu_slot_id,
                    branch_id=branch_id,
                )

                if unit_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Slot de menú no encontrado",
                    )

                ok = self._order_repo.decrement_slot_stock(
                    slot_id=item_req.menu_slot_id,
                    branch_id=branch_id,
                    quantity=item_req.quantity,
                )

                if not ok:
                    raise HTTPException(
                        status_code=400,
                        detail="No hay stock disponible para ese plato del menú",
                    )

            # ----------------------------------------------
            # ENTRADA
            # ----------------------------------------------

            elif item_req.sale_type == "entrada":

                if not item_req.menu_entry_id:
                    raise HTTPException(
                        status_code=400,
                        detail="Las entradas requieren menu_entry_id",
                    )

                has_role = self._order_repo.product_has_menu_role(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                    menu_role="ENTRY",
                )

                if not has_role:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "El producto debe pertenecer a una categoría "
                            "configurada como entrada del menú"
                        ),
                    )

                unit_price = self._order_repo.get_product_price(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                )

                if unit_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Entrada no encontrada o sin precio habitual",
                    )

                # Contar entradas gratuitas ya registradas
                entry_count = self._order_repo.count_entry_items_in_order(
                    order_id=order_id,
                    branch_id=branch_id,
                )

                # Cada menú permite una entrada gratuita
                entries_free = max(
                    0,
                    menu_count - entry_count,
                )

                free_quantity = min(
                    entries_free,
                    item_req.quantity,
                )

                paid_quantity = (
                    item_req.quantity - free_quantity
                )

                if free_quantity > 0:
                    item_parts.append((
                        free_quantity,
                        Decimal("0"),
                        True,
                    ))

                if paid_quantity > 0:
                    item_parts.append((
                        paid_quantity,
                        unit_price,
                        False,
                    ))

            # ----------------------------------------------
            # CARTA
            # ----------------------------------------------

            elif item_req.sale_type == "carta":

                has_role = self._order_repo.product_has_menu_role(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                    menu_role="NONE",
                )

                if not has_role:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "El producto debe pertenecer a una categoría "
                            "configurada para venta por carta"
                        ),
                    )

                if item_req.variant_id:

                    unit_price = self._order_repo.get_variant_price(
                        variant_id=item_req.variant_id,
                        product_id=item_req.product_id,
                        branch_id=branch_id,
                    )

                    if unit_price is None:
                        raise HTTPException(
                            status_code=404,
                            detail="Variante no encontrada",
                        )

                else:

                    unit_price = self._order_repo.get_product_price(
                        product_id=item_req.product_id,
                        branch_id=branch_id,
                    )

                    if unit_price is None:
                        raise HTTPException(
                            status_code=404,
                            detail="Producto no encontrado o sin precio",
                        )

            # ----------------------------------------------
            # ADICIONAL
            # ----------------------------------------------

            elif item_req.sale_type == "adicional":

                # El adicional puede ser independiente.
                # Si tiene padre, validar la relación.

                if item_req.parent_item_id:

                    allows_addons = (
                        self._order_repo.parent_item_allows_addons(
                            parent_item_id=item_req.parent_item_id,
                            order_id=order_id,
                            branch_id=branch_id,
                        )
                    )

                    if not allows_addons:
                        raise HTTPException(
                            status_code=400,
                            detail=(
                                "El producto principal no permite adicionales"
                            ),
                        )

                has_role = self._order_repo.product_has_category_role(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                    role_code="ADD_ON",
                )

                if not has_role:
                    raise HTTPException(
                        status_code=400,
                        detail="El producto no está habilitado como adicional",
                    )

                unit_price = self._order_repo.get_product_price(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                )

                if unit_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Adicional no encontrado o sin precio",
                    )

            # ----------------------------------------------
            # PREPARAR LINEA NORMAL
            # ----------------------------------------------

            if not item_parts:
                item_parts.append((
                    item_req.quantity,
                    unit_price,
                    is_free,
                ))

            # ----------------------------------------------
            # REGISTRAR ITEMS
            # ----------------------------------------------

            parent_model = None

            for quantity, price, free in item_parts:

                subtotal = price * quantity
                order_total += subtotal

                created_item = self._order_repo.add_item(
                    order_id=order_id,
                    branch_id=branch_id,
                    product_id=item_req.product_id,
                    item_type=item_req.sale_type,
                    quantity=quantity,
                    unit_price=price,
                    subtotal=subtotal,
                    is_free=free,
                    variant_id=item_req.variant_id,
                    menu_slot_id=item_req.menu_slot_id,
                    menu_entry_id=item_req.menu_entry_id,
                    parent_item_id=item_req.parent_item_id,
                    notes=item_req.notes,
                )

                if not created_item:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "No se pudo agregar el producto al pedido. "
                            "Verifica sus relaciones y sucursal"
                        ),
                    )

                if parent_model is None:
                    parent_model = created_item

            # ----------------------------------------------
            # ADICIONALES ANIDADOS
            # ----------------------------------------------

            for ad in (item_req.adicionales or []):

                if not parent_model:
                    raise HTTPException(
                        status_code=400,
                        detail="No se encontró el producto principal del adicional",
                    )

                allows_addons = self._order_repo.category_allows_addons(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                )

                if not allows_addons:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "La categoría del producto no permite adicionales"
                        ),
                    )

                has_role = self._order_repo.product_has_category_role(
                    product_id=ad.product_id,
                    branch_id=branch_id,
                    role_code="ADD_ON",
                )

                if not has_role:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "El producto seleccionado no está "
                            "habilitado como adicional"
                        ),
                    )

                ad_price = self._order_repo.get_product_price(
                    product_id=ad.product_id,
                    branch_id=branch_id,
                )

                if ad_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Adicional no encontrado o sin precio",
                    )

                ad_subtotal = ad_price * ad.quantity
                order_total += ad_subtotal

                ad_model = self._order_repo.add_item(
                    order_id=order_id,
                    branch_id=branch_id,
                    product_id=ad.product_id,
                    item_type="adicional",
                    quantity=ad.quantity,
                    unit_price=ad_price,
                    subtotal=ad_subtotal,
                    is_free=False,
                    variant_id=None,
                    menu_slot_id=None,
                    menu_entry_id=None,
                    parent_item_id=parent_model.id,
                    notes=ad.notes,
                )

                if not ad_model:
                    raise HTTPException(
                        status_code=400,
                        detail="No se pudo agregar el adicional al pedido",
                    )

        # --------------------------------------------------
        # DESCARTABLES
        # --------------------------------------------------

        disposable_price = Decimal("1.00")

        order_total += (
            disposable_price
            * Decimal(data.disposables_qty or 0)
        )

        # --------------------------------------------------
        # ACTUALIZAR TOTALES
        # --------------------------------------------------

        self._order_repo.update_total(
            order_id=order_id,
            branch_id=branch_id,
            total=order_total,
        )

        _recalculate_group_total(
            group_repo=self._group_repo,
            group_id=group_id,
            branch_id=branch_id,
        )

        # --------------------------------------------------
        # RECUPERAR ORDEN COMPLETA
        # --------------------------------------------------

        order_entity = self._order_repo.get_by_id(
            order_id=order_id,
            branch_id=branch_id,
        )

        if not order_entity:
            raise HTTPException(
                status_code=404,
                detail="No se pudo recuperar la orden creada",
            )

        # --------------------------------------------------
        # IMPRIMIR COMANDA
        # --------------------------------------------------

        try:
            from app.core.printer import print_comanda

            print_comanda(
                tipo=data.type or "mesa",
                cliente_nombre=group.customer_name,
                notas_group=group.notes_group,
                items=_build_comanda_items(order_entity.items),
            )

        except Exception as e:
            print(
                f"[PRINTER] No se pudo imprimir la comanda: {e}"
            )

        return _order_resp(order_entity)
