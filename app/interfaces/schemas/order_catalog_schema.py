from uuid import UUID
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict


class OrderCatalogVariantResponse(BaseModel):

    id: UUID
    name: str
    price: Decimal

    is_available: bool
    has_stock: bool
    stock: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class OrderCatalogProductResponse(BaseModel):

    id: UUID
    name: str

    sale_price: Optional[Decimal] = None
    image_url: Optional[str] = None

    # Configuración heredada de la categoría.
    category_id: UUID
    category_name: Optional[str] = None
    role_code: Optional[str] = None
    menu_role: Optional[str] = None
    allow_addons: bool = False

    # El tipo técnico se obtiene desde la categoría,
    # no desde una relación directa del producto.
    type_id: UUID
    type_code: Optional[str] = None
    type_name: Optional[str] = None

    variants: list[OrderCatalogVariantResponse] = []

    model_config = ConfigDict(from_attributes=True)
