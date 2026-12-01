
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreateSchema(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=100
    )
    is_additional: bool = False


class CategoryUpdateSchema(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )
    is_additional: bool | None = None
    is_active: bool | None = None


class CategoryResponseSchema(BaseModel):
    id: UUID
    name: str
    is_additional: bool
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
