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

    category_id: UUID
    category_name: Optional[str] = None

    type_id: UUID
    type_code: Optional[str] = None
    type_name: Optional[str] = None

    variants: list[OrderCatalogVariantResponse] = []

    model_config = ConfigDict(from_attributes=True)