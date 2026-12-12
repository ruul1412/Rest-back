from dataclasses import dataclass, field
from typing import Optional
from uuid import UUID
from decimal import Decimal
from datetime import date


@dataclass
class MenuDaySlotEntity:
    id: UUID
    menu_day_id: UUID
    product_id: UUID
    product_name: str
    menu_price: Decimal

    has_stock: bool = False
    stock_start: Optional[int] = None
    stock_current: Optional[int] = None

    order_num: int = 1
    is_available: bool = True


@dataclass
class MenuDayEntryEntity:
    id:           UUID
    menu_day_id:  UUID
    product_id:   UUID
    product_name: str
    order_num:    int
    is_active:    bool


@dataclass
class MenuDayEntity:
    id:        UUID
    date:      date
    is_active: bool
    notes:     Optional[str]           = None
    slots:     list[MenuDaySlotEntity] = field(default_factory=list)
    entries:   list[MenuDayEntryEntity] = field(default_factory=list)