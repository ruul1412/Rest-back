
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional
from uuid import UUID

from app.domain.category.category_entity import CategoryEntity
from app.domain.productVariant.variant_entity import ProductVariantEntity


@dataclass
class ProductEntity:

    id: UUID
    name: str
    is_available: bool
    is_active: bool

    category: CategoryEntity

    sale_price: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None
    image_url: Optional[str] = None

    variants: list[ProductVariantEntity] = field(default_factory=list)
