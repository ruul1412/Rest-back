
from uuid import UUID
from decimal import Decimal
from typing import Optional

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator
)


class VariantCreateRequest(BaseModel):

    name: str = Field(..., min_length=1, max_length=100)
    price: Decimal = Field(..., ge=0)
    orden_num: int = Field(default=1, ge=1)

    has_stock: bool = False
    stock: Optional[int] = Field(default=None, ge=0)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("El nombre no puede estar vacío")

        return value

    @model_validator(mode="after")
    def validate_stock(self):

        if not self.has_stock and self.stock is not None:
            raise ValueError(
                "No puedes establecer stock si el control está desactivado"
            )

        return self


class VariantUpdateRequest(BaseModel):

    name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    price: Optional[Decimal] = Field(
        default=None,
        ge=0
    )

    orden_num: Optional[int] = Field(
        default=None,
        ge=1
    )

    is_available: Optional[bool] = None

    has_stock: Optional[bool] = None

    stock: Optional[int] = Field(
        default=None,
        ge=0
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):

        if value is not None:

            value = value.strip()

            if not value:
                raise ValueError("El nombre no puede estar vacío")

        return value


class VariantResponse(BaseModel):

    id: UUID
    product_id: UUID

    name: str
    price: Decimal
    orden_num: int

    is_available: bool

    stock: Optional[int] = None
    has_stock: bool

    model_config = {
        "from_attributes": True
    }
