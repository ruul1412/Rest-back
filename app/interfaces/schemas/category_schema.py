
from pydantic import BaseModel, field_validator
from uuid import UUID
from typing import Optional


# ── Requests ──────────────────────────────────────────────────────────────

class CategoryCreateRequest(BaseModel):
    name: str
    is_additional: bool = False

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        v = v.strip()

        if not v:
            raise ValueError("El nombre de la categoría es obligatorio")

        return v


class CategoryUpdateRequest(BaseModel):
    name: Optional[str] = None
    is_additional: Optional[bool] = None
    is_active: Optional[bool] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if v is not None:
            v = v.strip()

            if not v:
                raise ValueError("El nombre de la categoría es obligatorio")

        return v


# ── Response ─────────────────────────────────────────────────────────────

class CategoryResponse(BaseModel):
    id: UUID
    name: str
    is_additional: bool
    is_active: bool

    model_config = {"from_attributes": True}
