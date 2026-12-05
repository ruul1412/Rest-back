
from uuid import UUID
from decimal import Decimal
from datetime import date as date_type
from typing import Optional

from fastapi import HTTPException

from app.interfaces.schemas.order_schema import (
    OrderGroupCreateRequest,
    OrderGroupResponse,
    OrderCreateRequest,
    OrderResponse,
    OrderStatusRequest,
    OrderItemResponse,
)

from app.infrastructure.repositories.order_group_repository import (
    OrderGroupRepository,
)

from app.infrastructure.repositories.order_repository import (
    OrderRepository,
)

from app.domain.order.order_entity import (
    OrderGroupEntity,
    OrderEntity,
    OrderItemEntity,
)

from app.domain.user.user_entity import UserEntity


# ── Helpers de respuesta ──────────────────────────────────────────────────────

def _item_resp(e: OrderItemEntity) -> OrderItemResponse:
    return OrderItemResponse(
        id=e.id,
        product_id=e.product_id,
        product_name=e.product_name,
        sale_type=e.sale_type,
        quantity=e.quantity,
        unit_price=e.unit_price,
        subtotal=e.subtotal,
        is_free=e.is_free,
        is_auto=e.is_auto,
        variant_id=e.variant_id,
        variant_name=e.variant_name,
        menu_slot_id=e.menu_slot_id,
        parent_item_id=e.parent_item_id,
        notes=e.notes,
        children=[_item_resp(c) for c in e.children],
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
        items=[_item_resp(i) for i in e.items],
    )


def _group_resp(e: OrderGroupEntity) -> OrderGroupResponse:
    return OrderGroupResponse(
        id=e.id,
        user_id=e.user_id,
        status=e.status,
        total=e.total,
        table_id=e.table_id,
        table_number=e.table_number,
        customer_name=e.customer_name,
        notes_group=e.notes_group,
        created_at=e.created_at,
        closed_at=e.closed_at,
        orders=[_order_resp(o) for o in e.orders],
    )


# ── Helper para imprimir comandas ─────────────────────────────────────────────

def _build_comanda_items(order_items: list) -> list:

    def _to_dict(item) -> dict:
        return {
            "product_id": str(item.product_id),
            "product_name": item.product_name,
            "sale_type": item.sale_type,
            "cantidad": item.quantity,
            "notas": item.notes or "",
            "variant_id": (
                str(item.variant_id)
                if item.variant_id else ""
            ),
            "variant_name": item.variant_name or "",
            "children": [
                _to_dict(c)
                for c in (item.children or [])
            ],
        }

    return [_to_dict(item) for item in order_items]


# ── Recalcular total del grupo ────────────────────────────────────────────────

def _recalculate_group_total(
    order_repo: OrderRepository,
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


# ── OrderGroup Use Cases ──────────────────────────────────────────────────────

class ListOrderGroupsUseCase:

    def __init__(self, repo: OrderGroupRepository):
        self._repo = repo

    def execute(
        self,
        branch_id: UUID,
        status: Optional[str] = None,
        date: Optional[date_type] = None,
    ) -> list[OrderGroupResponse]:

        entities = self._repo.get_all(
            branch_id=branch_id,
            status=status,
            date=date,
        )

        return [_group_resp(e) for e in entities]


class GetOrderGroupUseCase:

    def __init__(self, repo: OrderGroupRepository):
        self._repo = repo

    def execute(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> OrderGroupResponse:

        entity = self._repo.get_by_id(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Grupo no encontrado",
            )

        return _group_resp(entity)


class CreateOrderGroupUseCase:

    def __init__(self, repo: OrderGroupRepository):
        self._repo = repo

    def execute(
        self,
        data: OrderGroupCreateRequest,
        current_user: UserEntity,
        branch_id: UUID,
    ) -> OrderGroupResponse:

        if data.table_id:

            # Verificar que la mesa pertenezca a la sucursal.
            table = self._repo.get_table(
                table_id=data.table_id,
                branch_id=branch_id,
            )

            if not table:
                raise HTTPException(
                    status_code=404,
                    detail="Mesa no encontrada",
                )

            if table.status == "inhabilitada":
                raise HTTPException(
                    status_code=400,
                    detail="No se puede abrir una cuenta en una mesa inhabilitada",
                )
            
            if table.status != "libre":
                raise HTTPException(
                    status_code=400,
                    detail="La mesa no está disponible",
                )

            # Comprobar si ya existe una cuenta abierta.
            existing = self._repo.get_open_by_table(
                table_id=data.table_id,
                branch_id=branch_id,
            )

            if existing:
                raise HTTPException(
                    status_code=400,
                    detail="La mesa ya tiene una cuenta abierta",
                )

            # Ocupar la mesa dentro de la sucursal correspondiente.
            updated = self._repo.update_table_status(
                table_id=data.table_id,
                branch_id=branch_id,
                status="ocupada",
            )

            if not updated:
                raise HTTPException(
                    status_code=404,
                    detail="No se pudo actualizar el estado de la mesa",
                )

        entity = self._repo.create(
            user_id=current_user.id,
            branch_id=branch_id,
            table_id=data.table_id,
            customer_name=data.customer_name,
            notes_group=data.notes_group,
        )

        return _group_resp(entity)


class CloseOrderGroupUseCase:

    def __init__(self, repo: OrderGroupRepository):
        self._repo = repo

    def execute(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> dict:

        entity = self._repo.get_by_id(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Grupo no encontrado",
            )

        if entity.status != "abierto":
            raise HTTPException(
                status_code=400,
                detail="El grupo no está abierto",
            )

        closed = self._repo.close(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not closed:
            raise HTTPException(
                status_code=400,
                detail="No se pudo cerrar el grupo",
            )

        return {
            "detail": "Cuenta cerrada correctamente"
        }


class CancelOrderGroupUseCase:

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
        branch_id: UUID,
    ) -> dict:

        entity = self._group_repo.get_by_id(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Grupo no encontrado",
            )

        if entity.status == "cerrado":
            raise HTTPException(
                status_code=400,
                detail="No se puede cancelar un grupo cerrado",
            )

        if entity.status == "cancelado":
            raise HTTPException(
                status_code=400,
                detail="El grupo ya está cancelado",
            )

        # Restaurar el stock de las órdenes que no estaban canceladas.
        for order in entity.orders:

            if order.status != "cancelado":
                self._order_repo.restore_stock_for_order(
                    order_id=order.id,
                    branch_id=branch_id,
                )

        cancelled = self._group_repo.cancel(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not cancelled:
            raise HTTPException(
                status_code=400,
                detail="No se pudo cancelar el grupo",
            )

        return {
            "detail": "Grupo cancelado"
        }


# ── Order Use Cases ───────────────────────────────────────────────────────────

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


class CreateOrderUseCase:
    """
    Crea una orden con sus items aplicando las reglas actuales:

      - menu: precio del slot y descuento de stock.
      - carta: precio del producto o variante.
      - entrada: gratis hasta el límite de platos de menú pedidos.
      - adicional: precio del producto y relación con su item padre.
      - descartables: S/ 1.00 por unidad.
    """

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
        # PROCESAR ITEMS
        # --------------------------------------------------

        for item_req in data.items:

            is_free = False

            # ----------------------------------------------
            # MENU
            # ----------------------------------------------

            if item_req.sale_type == "menu":

                if not item_req.menu_slot_id:
                    raise HTTPException(
                        status_code=400,
                        detail="Los items de tipo 'menu' requieren menu_slot_id",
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

                unit_price = self._order_repo.get_product_price(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                )

                if unit_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Producto no encontrado",
                    )

                menu_count = self._order_repo.count_menu_items_in_order(
                    order_id=order_id,
                    branch_id=branch_id,
                )

                entry_count = self._order_repo.count_entry_items_in_order(
                    order_id=order_id,
                    branch_id=branch_id,
                )

                entries_free = max(
                    0,
                    menu_count - entry_count,
                )

                is_free = entries_free >= item_req.quantity

                if is_free:
                    unit_price = Decimal("0")

            # ----------------------------------------------
            # CARTA
            # ----------------------------------------------

            elif item_req.sale_type == "carta":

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
                            detail="Producto no encontrado",
                        )

            # ----------------------------------------------
            # ADICIONAL
            # ----------------------------------------------

            elif item_req.sale_type == "adicional":

                if not item_req.parent_item_id:
                    raise HTTPException(
                        status_code=400,
                        detail="Los adicionales requieren parent_item_id",
                    )

                unit_price = self._order_repo.get_product_price(
                    product_id=item_req.product_id,
                    branch_id=branch_id,
                )

                if unit_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Producto no encontrado",
                    )

            else:

                raise HTTPException(
                    status_code=400,
                    detail=f"sale_type inválido: {item_req.sale_type}",
                )

            # --------------------------------------------------
            # CALCULAR SUBTOTAL
            # --------------------------------------------------

            subtotal = unit_price * item_req.quantity
            order_total += subtotal

            # --------------------------------------------------
            # AGREGAR ITEM PRINCIPAL
            # --------------------------------------------------

            parent_model = self._order_repo.add_item(
                order_id=order_id,
                branch_id=branch_id,
                product_id=item_req.product_id,
                sale_type=item_req.sale_type,
                quantity=item_req.quantity,
                unit_price=unit_price,
                subtotal=subtotal,
                is_free=is_free,
                variant_id=item_req.variant_id,
                menu_slot_id=item_req.menu_slot_id,
                parent_item_id=item_req.parent_item_id,
                notes=item_req.notes,
            )

            if not parent_model:
                raise HTTPException(
                    status_code=400,
                    detail="No se pudo agregar el producto al pedido. Verifica sus relaciones y sucursal",
                )

            # --------------------------------------------------
            # ADICIONALES ANIDADOS
            # --------------------------------------------------

            for ad in (item_req.adicionales or []):

                ad_price = self._order_repo.get_product_price(
                    product_id=ad.product_id,
                    branch_id=branch_id,
                )

                if ad_price is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Adicional no encontrado",
                    )

                ad_subtotal = ad_price * ad.quantity
                order_total += ad_subtotal

                ad_model = self._order_repo.add_item(
                    order_id=order_id,
                    branch_id=branch_id,
                    product_id=ad.product_id,
                    sale_type="adicional",
                    quantity=ad.quantity,
                    unit_price=ad_price,
                    subtotal=ad_subtotal,
                    is_free=False,
                    variant_id=None,
                    menu_slot_id=None,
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
            order_repo=self._order_repo,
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


class UpdateOrderStatusUseCase:

    def __init__(
        self,
        repo: OrderRepository,
        group_repo: OrderGroupRepository,
    ):
        self._repo = repo
        self._group_repo = group_repo

    def execute(
        self,
        order_id: UUID,
        data: OrderStatusRequest,
        branch_id: UUID,
    ) -> OrderResponse:

        current = self._repo.get_by_id(
            order_id=order_id,
            branch_id=branch_id,
        )

        if not current:
            raise HTTPException(
                status_code=404,
                detail="Orden no encontrada",
            )

        # Restaurar stock solamente al cancelar por primera vez.
        if (
            data.status == "cancelado"
            and current.status != "cancelado"
        ):
            self._repo.restore_stock_for_order(
                order_id=order_id,
                branch_id=branch_id,
            )

        entity = self._repo.update_status(
            order_id=order_id,
            branch_id=branch_id,
            status=data.status,
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Orden no encontrada",
            )

        _recalculate_group_total(
            order_repo=self._repo,
            group_repo=self._group_repo,
            group_id=entity.group_id,
            branch_id=branch_id,
        )

        return _order_resp(entity)
