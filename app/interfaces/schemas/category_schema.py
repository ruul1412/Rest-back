
from uuid import UUID

from pydantic import BaseModel, field_validator

from app.interfaces.schemas.product_type_schema import (
    ProductTypeResponse
)


# --------------------------------------------------
# REQUESTS
# --------------------------------------------------

class CategoryCreateRequest(BaseModel):
    name: str
    type_id: UUID
    role_code: str = "PRODUCT"
    menu_role: str = "NONE"
    allow_addons: bool = True

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()

        if not value:
            raise ValueError(
                "El nombre de la categoría es obligatorio"
            )

        if len(value) > 100:
            raise ValueError(
                "El nombre no puede superar los 100 caracteres"
            )

        return value

    @field_validator("role_code")
    @classmethod
    def validate_role_code(cls, value):
        value = value.strip().upper()

        if value not in {"PRODUCT", "ADD_ON"}:
            raise ValueError(
                "El rol de categoría no es válido"
            )

        return value

    @field_validator("menu_role")
    @classmethod
    def validate_menu_role(cls, value):
        value = value.strip().upper()

        if value not in {"NONE", "MAIN", "ENTRY"}:
            raise ValueError(
                "El rol de menú no es válido"
            )

        return value


class CategoryUpdateRequest(BaseModel):
    name: str | None = None
    type_id: UUID | None = None
    role_code: str | None = None
    menu_role: str | None = None
    allow_addons: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError(
                    "El nombre de la categoría es obligatorio"
                )

            if len(value) > 100:
                raise ValueError(
                    "El nombre no puede superar los 100 caracteres"
                )

        return value

    @field_validator("role_code")
    @classmethod
    def validate_role_code(cls, value):
        if value is not None:
            value = value.strip().upper()

            if value not in {"PRODUCT", "ADD_ON"}:
                raise ValueError(
                    "El rol de categoría no es válido"
                )

        return value

    @field_validator("menu_role")
    @classmethod
    def validate_menu_role(cls, value):
        if value is not None:
            value = value.strip().upper()

            if value not in {"NONE", "MAIN", "ENTRY"}:
                raise ValueError(
                    "El rol de menú no es válido"
                )

        return value


class CategoryStatusRequest(BaseModel):
    is_active: bool


# --------------------------------------------------
# RESPONSES
# --------------------------------------------------

class CategoryResponse(BaseModel):
    id: UUID
    name: str
    product_type: ProductTypeResponse
    role_code: str
    menu_role: str
    allow_addons: bool
    is_active: bool

    model_config = {
        "from_attributes": True
    }
