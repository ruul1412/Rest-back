
# app/domain/order/order_group_entity.py

from dataclasses import dataclass, field
from typing import Optional
from uuid import UUID
from decimal import Decimal
from datetime import datetime

from app.domain.order.order_entity import OrderEntity


@dataclass
class OrderGroupEntity:

    id: UUID
    user_id: UUID

    status: str
    total: Decimal

    table_id: Optional[UUID] = None
    table_number: Optional[int] = None

    customer_name: Optional[str] = None
    notes_group: Optional[str] = None

    created_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None

    orders: list[OrderEntity] = field(default_factory=list)
