
from dataclasses import dataclass, field
from typing import Optional
from uuid import UUID
from decimal import Decimal


@dataclass
class OrderItemEntity:

    id: UUID
    order_id: UUID
    product_id: UUID

    product_name: str

    quantity: Decimal
    unit_price: Decimal
    subtotal: Decimal

    category_id: Optional[UUID] = None
    category_name: Optional[str] = None

    is_free: bool = False

    variant_id: Optional[UUID] = None
    variant_name: Optional[str] = None

    menu_slot_id: Optional[UUID] = None
    menu_entry_id: Optional[UUID] = None

    parent_item_id: Optional[UUID] = None

    notes: Optional[str] = None

    children: list["OrderItemEntity"] = field(default_factory=list)
