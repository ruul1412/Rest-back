
# app/domain/order/order_entity.py

from dataclasses import dataclass, field
from typing import Optional
from uuid import UUID
from decimal import Decimal

from app.domain.order.order_item_entity import OrderItemEntity


@dataclass
class OrderEntity:

    id: UUID
    group_id: UUID

    status: str
    total: Decimal

    type: Optional[str] = None
    notes: Optional[str] = None

    disposables_qty: int = 0

    items: list[OrderItemEntity] = field(default_factory=list)
