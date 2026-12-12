from dataclasses import dataclass
from decimal import Decimal
from typing import Optional
from uuid import UUID


@dataclass
class ProductVariantEntity:
    id: UUID
    product_id: UUID
    name: str
    price: Decimal
    orden_num: int
    is_available: bool
    stock: Optional[int] = None
    has_stock: bool = False