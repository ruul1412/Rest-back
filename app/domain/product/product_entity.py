
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional
from uuid import UUID

from app.domain.productVariant.variant_entity import ProductVariantEntity
from app.domain.productRole.product_role_entity import ProductRoleEntity


@dataclass
class ProductEntity:

    id: UUID
    name: str
    is_available: bool
    is_active: bool

    sale_price: Optional[Decimal] = None

    category_id: Optional[UUID] = None
    category_name: Optional[str] = None

    type_id: Optional[UUID] = None
    type_code: Optional[str] = None
    type_name: Optional[str] = None

    cost_price: Optional[Decimal] = None
    image_url: Optional[str] = None

    variants: list[ProductVariantEntity] = field(default_factory=list)

    roles: list[ProductRoleEntity] = field(default_factory=list)
