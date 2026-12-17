
from typing import Optional
from uuid import UUID
from decimal import Decimal
from datetime import datetime, date as date_type, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.infrastructure.models.order_group_model import OrderGroupModel
from app.infrastructure.models.order_model import OrderModel
from app.infrastructure.models.order_item_model import OrderItemModel
from app.infrastructure.models.table_model import TableModel

from app.domain.order.order_entity import (
    OrderEntity,
    OrderItemEntity,
    
)

from app.domain.order.order_group_entity import OrderGroupEntity
from app.domain.enums.order_enum import OrderStatus


LOCAL_TZ = ZoneInfo("America/Lima")


def _day_bounds_local(day: date_type) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, tzinfo=LOCAL_TZ)
    end = start + timedelta(days=1)
    return start, end


# --------------------------------------------------
# MAPPERS
# --------------------------------------------------

def _item_to_entity(item: OrderItemModel) -> OrderItemEntity:
    return OrderItemEntity(
        id=item.id,
        order_id=item.order_id,
        product_id=item.product_id,
        product_name=item.product.name if item.product else "",

        # Snapshot histórico de categoría
        category_id=item.category_id,
        category_name=item.category_name,

        quantity=item.quantity,
        unit_price=item.unit_price,
        subtotal=item.subtotal,
        is_free=item.is_free,

        variant_id=item.variant_id,
        variant_name=item.variant.name if item.variant else None,

        menu_slot_id=item.menu_slot_id,
        menu_entry_id=item.menu_entry_id,
        parent_item_id=item.parent_item_id,
        notes=item.notes,

        children=[
            _item_to_entity(child)
            for child in (item.children or [])
            if not child.is_deleted
        ],
    )



def _order_to_entity(order: OrderModel) -> OrderEntity:
    return OrderEntity(
        id=order.id,
        group_id=order.group_id,
        status=order.status,
        total=order.total,
        type=order.type,
        notes=order.notes,
        disposables_qty=order.disposables_qty,
        items=[
            _item_to_entity(item)
            for item in (order.order_items or [])
            if not item.is_deleted and item.parent_item_id is None
        ],
    )


def _group_to_entity(group: OrderGroupModel) -> OrderGroupEntity:
    return OrderGroupEntity(
        id=group.id,
        user_id=group.user_id,
        status=group.status,
        total=group.total,
        table_id=group.table_id,
        table_number=group.table.number if group.table else None,
        customer_name=group.customer_name,
        notes_group=group.notes_group,
        created_at=group.created_at,
        closed_at=group.closed_at,
        orders=[
            _order_to_entity(order)
            for order in (group.orders or [])
            if not order.is_deleted
        ],
    )


def _group_options():
    return [
        joinedload(OrderGroupModel.table),
        joinedload(OrderGroupModel.orders).options(
            joinedload(OrderModel.order_items).options(
                joinedload(OrderItemModel.product),
                joinedload(OrderItemModel.variant),
                joinedload(OrderItemModel.children).joinedload(
                    OrderItemModel.product
                ),
            )
        ),
    ]


# --------------------------------------------------
# ORDER GROUP REPOSITORY
# --------------------------------------------------

class OrderGroupRepository:

    def __init__(self, db: Session):
        self._db = db

    # --------------------------------------------------
    # CONSULTA BASE
    # --------------------------------------------------

    def _base_query(self, branch_id: UUID):
        return (
            self._db.query(OrderGroupModel)
            .filter(
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted == False,
            )
            .options(*_group_options())
        )

    # --------------------------------------------------
    # LISTAR GRUPOS
    # --------------------------------------------------

    def get_all(
        self,
        branch_id: UUID,
        status: Optional[str] = None,
        date: Optional[date_type] = None,
    ) -> list[OrderGroupEntity]:

        q = self._base_query(branch_id).order_by(
            OrderGroupModel.created_at.desc()
        )

        if status:
            q = q.filter(OrderGroupModel.status == status)

        if status in ("cerrado", "cancelado"):
            target_day = date or datetime.now(LOCAL_TZ).date()
            start_local, end_local = _day_bounds_local(target_day)

            q = q.filter(
                OrderGroupModel.closed_at >= start_local,
                OrderGroupModel.closed_at < end_local,
            )

        return [
            _group_to_entity(group)
            for group in q.all()
        ]

    # --------------------------------------------------
    # OBTENER GRUPO POR ID
    # --------------------------------------------------

    def get_by_id(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> Optional[OrderGroupEntity]:

        group = self._base_query(branch_id).filter(
            OrderGroupModel.id == group_id
        ).first()

        return _group_to_entity(group) if group else None

    # --------------------------------------------------
    # OBTENER GRUPO ABIERTO DE UNA MESA
    # --------------------------------------------------

    def get_open_by_table(
        self,
        table_id: UUID,
        branch_id: UUID,
    ) -> Optional[OrderGroupEntity]:

        group = self._base_query(branch_id).filter(
            OrderGroupModel.table_id == table_id,
            OrderGroupModel.status == "abierto",
        ).first()

        return _group_to_entity(group) if group else None

    # --------------------------------------------------
    # VALIDAR MESA
    # --------------------------------------------------

    def get_table(
        self,
        table_id: UUID,
        branch_id: UUID,
    ) -> Optional[TableModel]:

        return self._db.query(TableModel).filter(
            TableModel.id == table_id,
            TableModel.branch_id == branch_id,
            TableModel.is_deleted == False,
        ).first()

    # --------------------------------------------------
    # ACTUALIZAR ESTADO DE MESA
    # --------------------------------------------------

    def update_table_status(
        self,
        table_id: UUID,
        branch_id: UUID,
        status: str,
    ) -> bool:

        updated = self._db.query(TableModel).filter(
            TableModel.id == table_id,
            TableModel.branch_id == branch_id,
            TableModel.is_deleted == False,
        ).update(
            {"status": status},
            synchronize_session=False,
        )

        self._db.flush()
        return updated > 0

    # --------------------------------------------------
    # CREAR GRUPO
    # --------------------------------------------------

    def create(
        self,
        user_id: UUID,
        branch_id: UUID,
        table_id: Optional[UUID],
        customer_name: Optional[str],
        notes_group: Optional[str],
    ) -> OrderGroupEntity:

        group = OrderGroupModel(
            user_id=user_id,
            branch_id=branch_id,
            table_id=table_id,
            customer_name=customer_name,
            notes_group=notes_group,
            status="abierto",
            total=Decimal("0"),
        )

        self._db.add(group)
        self._db.flush()

        created = self._base_query(branch_id).filter(
            OrderGroupModel.id == group.id
        ).first()

        if not created:
            raise RuntimeError("No se pudo recuperar el grupo creado")

        return _group_to_entity(created)

    # --------------------------------------------------
    # ACTUALIZAR TOTAL
    # --------------------------------------------------

    def update_total(
        self,
        group_id: UUID,
        branch_id: UUID,
        total: Decimal,
    ) -> bool:

        updated = self._db.query(OrderGroupModel).filter(
            OrderGroupModel.id == group_id,
            OrderGroupModel.branch_id == branch_id,
            OrderGroupModel.is_deleted == False,
        ).update(
            {"total": total},
            synchronize_session=False,
        )

        self._db.flush()
        return updated > 0

    # --------------------------------------------------
    # CALCULAR TOTAL DEL GRUPO
    # --------------------------------------------------

    def get_group_total(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> Decimal:

        total = (
            self._db.query(func.sum(OrderModel.total))
            .join(
                OrderGroupModel,
                OrderModel.group_id == OrderGroupModel.id,
            )
            .filter(
                OrderGroupModel.id == group_id,
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted == False,
                OrderModel.is_deleted == False,
                OrderModel.status != OrderStatus.CANCELADO.value,
            )
            .scalar()
        )

        return Decimal(total or 0)

    # --------------------------------------------------
    # CERRAR GRUPO
    # --------------------------------------------------

    def close(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> bool:

        group = self._base_query(branch_id).filter(
            OrderGroupModel.id == group_id,
            OrderGroupModel.status == "abierto",
        ).first()

        if not group:
            return False

        group.status = "cerrado"
        group.closed_at = datetime.now(LOCAL_TZ)

        if group.table_id:
            self.update_table_status(
                table_id=group.table_id,
                branch_id=branch_id,
                status="libre",
            )

        self._db.flush()
        return True

    # --------------------------------------------------
    # REABRIR GRUPO DESPUÉS DE CANCELAR UN PAGO
    # --------------------------------------------------

    def reopen_after_payment_cancel(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> bool:

        group = self._base_query(branch_id).filter(
            OrderGroupModel.id == group_id,
            OrderGroupModel.status == "cerrado",
        ).first()

        if not group:
            return False

        if group.table_id:

            existing_group = self._base_query(branch_id).filter(
                OrderGroupModel.table_id == group.table_id,
                OrderGroupModel.status == "abierto",
                OrderGroupModel.id != group_id,
            ).first()

            if existing_group:
                return False

            table = self.get_table(
                table_id=group.table_id,
                branch_id=branch_id,
            )

            if not table:
                return False

            if table.status != "libre":
                return False

            table.status = "ocupada"

        group.status = "abierto"
        group.closed_at = None

        self._db.flush()
        return True

    # --------------------------------------------------
    # CANCELAR GRUPO
    # --------------------------------------------------

    def cancel(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> bool:

        group = self._base_query(branch_id).filter(
            OrderGroupModel.id == group_id,
            OrderGroupModel.status == "abierto",
        ).first()

        if not group:
            return False

        group.status = "cancelado"
        group.closed_at = datetime.now(LOCAL_TZ)

        for order in group.orders:
            if not order.is_deleted:
                order.status = "cancelado"

        if group.table_id:
            self.update_table_status(
                table_id=group.table_id,
                branch_id=branch_id,
                status="libre",
            )

        self._db.flush()
        return True

    # --------------------------------------------------
    # BLOQUEAR GRUPO
    # --------------------------------------------------

    def lock_group(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> bool:

        group = (
            self._db.query(OrderGroupModel)
            .filter(
                OrderGroupModel.id == group_id,
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted == False,
            )
            .with_for_update()
            .first()
        )

        return group is not None
