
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
        category_name=e.category_name,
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
            "cantidad": item.quantity,
            "notas": item.notes or "",
            "variant_id": (
                str(item.variant_id)
                if item.variant_id else ""
            ),
            "variant_name": item.variant_name or "",
            "menu_slot_id": (
                str(item.menu_slot_id)
                if item.menu_slot_id else None
            ),
            "menu_entry_id": (
                str(item.menu_entry_id)
                if item.menu_entry_id else None
            ),
            "children": [
                _to_dict(child)
                for child in (item.children or [])
            ],
        }

    return [_to_dict(item) for item in order_items]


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
        # VALIDAR REFERENCIAS DEL MENÚ
        # --------------------------------------------------

        for item in data.items:

            if (
                item.menu_slot_id is not None
                and item.menu_entry_id is not None
            ):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Un producto no puede tener "
                        "menu_slot_id y menu_entry_id simultáneamente"
                    ),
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
        # CONTAR PLATOS PRINCIPALES DEL MENÚ
        # --------------------------------------------------

        menu_count = sum(
            (
                item.quantity
                for item in data.items
                if item.menu_slot_id is not None
            ),
            0,
        )

        # --------------------------------------------------
        # PROCESAR ITEMS
        # --------------------------------------------------

        for item_req in data.items:

            item_parts = []
            unit_price = None

            # --------------------------------------------------
            # VALIDAR TIPO TÉCNICO Y VARIANTES
            # --------------------------------------------------

            accepts_variants = (
                self._order_repo.product_accepts_variants(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                )
            )

            if item_req.variant_id and not accepts_variants:
                raise HTTPException(
                    status_code=400,
                    detail="Este producto no admite variantes",
                )

            if (
                accepts_variants
                and not item_req.variant_id
                and item_req.menu_slot_id is None
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Debes seleccionar una variante del producto",
                )

            # --------------------------------------------------
            # CASO 1: PLATO PRINCIPAL DEL MENÚ
            # --------------------------------------------------

            if item_req.menu_slot_id is not None:

                if item_req.parent_item_id:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "Un plato principal del menú "
                            "no puede vincularse como adicional"
                        ),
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

                # El menú utiliza el precio configurado en el slot.
                # No se permiten variantes en esta operación.
                if item_req.variant_id:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "Los platos principales del menú "
                            "no admiten variantes en esta operación"
                        ),
                    )

                unit_price = self._order_repo.get_slot_price(
                    slot_id=item_req.menu_slot_id,
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                )

                if unit_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Slot de menú no encontrado",
                    )

                ok = self._order_repo.decrement_slot_stock(
                    slot_id=item_req.menu_slot_id,
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                    quantity=item_req.quantity,
                )

                if not ok:
                    raise HTTPException(
                        status_code=400,
                        detail="No hay stock disponible para ese plato del menú",
                    )

            # --------------------------------------------------
            # CASO 2: ENTRADA DEL MENÚ
            # --------------------------------------------------

            elif item_req.menu_entry_id is not None:

                if item_req.parent_item_id:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "Una entrada del menú "
                            "no puede vincularse como adicional"
                        ),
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

                if item_req.variant_id:
                    unit_price = self._order_repo.get_variant_price(
                        variant_id=item_req.variant_id,
                        product_id=item_req.product_id,
                        branch_id=branch_id,
                    )
                else:
                    unit_price = self._order_repo.get_product_price(
                        product_id=item_req.product_id,
                        branch_id=branch_id,
                    )

                if unit_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Entrada no encontrada o sin precio",
                    )

                # Contar entradas gratuitas registradas en esta orden.
                entry_count = self._order_repo.count_entry_items_in_order(
                    order_id=order_id,
                    branch_id=branch_id,
                )

                # Una entrada gratuita por cada plato principal.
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

            # --------------------------------------------------
            # CASO 3: PRODUCTO ADICIONAL
            # --------------------------------------------------

            elif self._order_repo.product_has_category_role(
                product_id=item_req.product_id,
                branch_id=branch_id,
                role_code="ADD_ON",
            ):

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

                if item_req.variant_id:
                    unit_price = self._order_repo.get_variant_price(
                        variant_id=item_req.variant_id,
                        product_id=item_req.product_id,
                        branch_id=branch_id,
                    )
                else:
                    unit_price = self._order_repo.get_product_price(
                        product_id=item_req.product_id,
                        branch_id=branch_id,
                    )

                if unit_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Adicional no encontrado o sin precio",
                    )

            # --------------------------------------------------
            # CASO 4: PRODUCTO NORMAL
            # --------------------------------------------------

            else:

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
                            "configurada para venta normal"
                        ),
                    )

                if item_req.parent_item_id:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "Solo los adicionales pueden vincularse "
                            "a un producto principal"
                        ),
                    )

                if item_req.variant_id:
                    unit_price = self._order_repo.get_variant_price(
                        variant_id=item_req.variant_id,
                        product_id=item_req.product_id,
                        branch_id=branch_id,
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

            # --------------------------------------------------
            # PREPARAR LÍNEA NORMAL
            # --------------------------------------------------

            if not item_parts:
                item_parts.append((
                    item_req.quantity,
                    unit_price,
                    False,
                ))

            # --------------------------------------------------
            # REGISTRAR ITEMS
            # --------------------------------------------------

            parent_model = None

            for quantity, price, free in item_parts:

                subtotal = price * quantity
                order_total += subtotal

                created_item = self._order_repo.add_item(
                    order_id=order_id,
                    branch_id=branch_id,
                    product_id=item_req.product_id,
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

            # --------------------------------------------------
            # ADICIONALES ANIDADOS
            # --------------------------------------------------

            for ad in (item_req.adicionales or []):

                if not parent_model:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "No se encontró el producto principal "
                            "del adicional"
                        ),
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

        return _order_resp(order_entity)
