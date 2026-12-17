
from uuid import UUID

from fastapi import HTTPException

from app.interfaces.schemas.order_schema import (
    OrderStatusRequest,
    OrderResponse,
)

from app.infrastructure.repositories.order_repository import (
    OrderRepository,
)

from app.infrastructure.repositories.order_group_repository import (
    OrderGroupRepository,
)

from app.domain.order.order_entity import (
    OrderEntity,
    OrderItemEntity,
)


# ── Mapeo de entidades a respuestas ──────────────────────────────────────────

def _item_resp(e: OrderItemEntity):
    from app.interfaces.schemas.order_schema import OrderItemResponse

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


# ── Recalcular total del grupo ────────────────────────────────────────────────

def _recalculate_group_total(
    group_repo: OrderGroupRepository,
    group_id: UUID,
    branch_id: UUID,
) -> None:

    from decimal import Decimal

    total = group_repo.get_group_total(
        group_id=group_id,
        branch_id=branch_id,
    )

    group_repo.update_total(
        group_id=group_id,
        branch_id=branch_id,
        total=Decimal(total or 0),
    )


# ── Actualizar estado del pedido ──────────────────────────────────────────────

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

        # --------------------------------------------------
        # 1. BLOQUEAR ORDEN
        # --------------------------------------------------

        locked = self._repo.lock_order(
            order_id=order_id,
            branch_id=branch_id,
        )

        if not locked:
            raise HTTPException(
                status_code=404,
                detail="Orden no encontrada",
            )

        # --------------------------------------------------
        # 2. OBTENER ESTADO ACTUAL
        # --------------------------------------------------

        current = self._repo.get_by_id(
            order_id=order_id,
            branch_id=branch_id,
        )

        if not current:
            raise HTTPException(
                status_code=404,
                detail="Orden no encontrada",
            )

        # --------------------------------------------------
        # 3. EVITAR REACTIVAR UNA ORDEN CANCELADA
        # --------------------------------------------------

        if (
            current.status == OrderStatus.CANCELADO.value
            and data.status != OrderStatus.CANCELADO.value
        ):
            raise HTTPException(
                status_code=400,
                detail="No se puede cambiar el estado de una orden cancelada",
            )

        # --------------------------------------------------
        # 4. RESTAURAR STOCK AL CANCELAR POR PRIMERA VEZ
        # --------------------------------------------------

        if (
            data.status == OrderStatus.CANCELADO.value
            and current.status != OrderStatus.CANCELADO.value
        ):
            self._repo.restore_stock_for_order(
                order_id=order_id,
                branch_id=branch_id,
            )

        # --------------------------------------------------
        # 5. ACTUALIZAR ESTADO
        # --------------------------------------------------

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

        # --------------------------------------------------
        # 6. RECALCULAR TOTAL DEL GRUPO
        # --------------------------------------------------

        _recalculate_group_total(
            group_repo=self._group_repo,
            group_id=entity.group_id,
            branch_id=branch_id,
        )

        return _order_resp(entity)
