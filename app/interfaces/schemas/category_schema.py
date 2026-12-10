
from pydantic import BaseModel, field_validator
from uuid import UUID


# ── Requests ──────────────────────────────────────────────

class CategoryCreateRequest(BaseModel):
    name: str
    allow_addons: bool = True

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        v = v.strip()

        if not v:
            raise ValueError(
                "El nombre de la categoría es obligatorio"
            )

        if len(v) > 100:
            raise ValueError(
                "El nombre no puede superar los 100 caracteres"
            )

        return v


class CategoryUpdateRequest(BaseModel):
    name: str | None = None
    allow_addons: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if v is not None:
            v = v.strip()

            if not v:
                raise ValueError(
                    "El nombre de la categoría es obligatorio"
                )

            if len(v) > 100:
                raise ValueError(
                    "El nombre no puede superar los 100 caracteres"
                )

        return v


class CategoryStatusRequest(BaseModel):
    is_active: bool


# ── Responses ────────────────────────────────────────────

class CategoryResponse(BaseModel):
    id: UUID
    name: str
    allow_addons: bool
    is_active: bool

    model_config = {
        "from_attributes": True
    }
