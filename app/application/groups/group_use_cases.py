
from uuid import UUID
from typing import Optional
from datetime import date as date_type

from fastapi import HTTPException

from app.interfaces.schemas.order_schema import (
    OrderGroupCreateRequest,
    OrderGroupResponse,
    OrderResponse,
    OrderItemResponse,
)

from app.infrastructure.repositories.order_group_repository import (
    OrderGroupRepository,
)

from app.domain.order.order_entity import (
    OrderEntity,
    OrderItemEntity,
)
from app.domain.order.order_group_entity import OrderGroupEntity

from app.domain.user.user_entity import UserEntity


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
        orders=[
            _order_resp(order)
            for order in (e.orders or [])
        ],
    )


# ── Listar grupos ─────────────────────────────────────────────────────────────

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

        return [
            _group_resp(entity)
            for entity in entities
        ]


# ── Obtener grupo ─────────────────────────────────────────────────────────────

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


# ── Crear grupo ───────────────────────────────────────────────────────────────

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
