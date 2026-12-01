
from pydantic import BaseModel, Field, field_validator
from uuid import UUID
from decimal import Decimal
from typing import Optional


# --------------------------------------------------
# CREAR VARIANTE
# --------------------------------------------------

class VariantCreateRequest(BaseModel):

    name: str = Field(..., min_length=1, max_length=100)

    price: Decimal = Field(..., ge=0)

    orden_num: int = Field(default=1, ge=1)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("El nombre de la variante es obligatorio")

        return value


# --------------------------------------------------
# ACTUALIZAR VARIANTE
# --------------------------------------------------

class VariantUpdateRequest(BaseModel):

    name: Optional[str] = Field(default=None, min_length=1, max_length=100)

    price: Optional[Decimal] = Field(default=None, ge=0)

    orden_num: Optional[int] = Field(default=None, ge=1)

    is_available: Optional[bool] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError("El nombre de la variante es obligatorio")

        return value


# --------------------------------------------------
# RESPUESTA
# --------------------------------------------------

class VariantResponse(BaseModel):

    id: UUID
    product_id: UUID
    name: str
    price: Decimal
    orden_num: int
    is_available: bool

    model_config = {
        "from_attributes": True
    }
