from dataclasses import dataclass
from uuid import UUID
from app.domain.productType.product_type_entity import ProductTypeEntity

@dataclass
class CategoryEntity:
    id: UUID
    name: str
    product_type: ProductTypeEntity
    role_code: str
    menu_role: str
    allow_addons: bool
    is_active: bool