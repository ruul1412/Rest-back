
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, field_validator


# --------------------------------------------------
# CREAR COMPONENTE
# --------------------------------------------------

class ProductComponentCreateRequest(BaseModel):

    component_product_id: UUID

    quantity: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=3
    )


# --------------------------------------------------
# ACTUALIZAR COMPONENTE
# --------------------------------------------------

class ProductComponentUpdateRequest(BaseModel):

    quantity: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=3
    )


# --------------------------------------------------
# RESPUESTA
# --------------------------------------------------

class ProductComponentResponse(BaseModel):

    id: UUID
    parent_product_id: UUID
    component_product_id: UUID
    quantity: Decimal

    model_config = ConfigDict(from_attributes=True)
