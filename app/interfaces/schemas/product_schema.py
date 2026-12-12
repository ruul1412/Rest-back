
from pydantic import BaseModel, field_validator, Field
from uuid import UUID
from decimal import Decimal
from typing import Optional


class ProductRoleResponse(BaseModel):
    id: UUID
    code: str
    name: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class ProductCreateRequest(BaseModel):

    name: str = Field(min_length=1)
    type_id: UUID
    category_id: UUID

    sale_price: Optional[Decimal] = Field(
        default=None,
        ge=0
    )

    cost_price: Optional[Decimal] = Field(
        default=None,
        ge=0
    )

    image_url: Optional[str] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        v = v.strip()

        if not v:
            raise ValueError("El nombre del producto es obligatorio")

        return v


class ProductResponse(BaseModel):

    id: UUID
    name: str

    sale_price: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None

    image_url: Optional[str] = None

    is_available: bool
    is_active: bool

    category_id: UUID
    category_name: Optional[str] = None

    type_id: UUID
    type_code: Optional[str] = None
    type_name: Optional[str] = None

    roles: list[ProductRoleResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ProductUpdateRequest(BaseModel):

    name: Optional[str] = None
    type_id: Optional[UUID] = None
    category_id: Optional[UUID] = None

    sale_price: Optional[Decimal] = Field(
        default=None,
        ge=0
    )

    cost_price: Optional[Decimal] = Field(
        default=None,
        ge=0
    )

    image_url: Optional[str] = None

    is_available: Optional[bool] = None
    is_active: Optional[bool] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if v is not None:
            v = v.strip()

            if not v:
                raise ValueError("El nombre del producto es obligatorio")

        return v
