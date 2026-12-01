import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

PageComponentKey = Literal[
    "branch_dashboard",
    "platform_dashboard",
    "tables",
    "categories",
    "products",
    "menu",
    "orders",
    "payments",
    "companies",
    "users",
]
PageIconKey = Literal[
    "laptop",
    "table",
    "newspaper",
    "user",
    "book",
    "cart",
    "chart",
    "cash_register",
    "tags",
    "building",
]
PageScope = Literal["platform", "branch"]

_PATH_SEGMENT = re.compile(r"^(?:[A-Za-z0-9_-]+|:[A-Za-z_][A-Za-z0-9_]*)$")
_PAGE_CODE = re.compile(r"^[a-z][a-z0-9_]*$")


def validate_page_path(path: str) -> str:
    if not path.startswith("/") or "?" in path or "#" in path or "\\" in path:
        raise ValueError("La ruta debe ser absoluta y no incluir query ni fragmento")
    if path == "/":
        return path

    segments = path[1:].split("/")
    if any(
        segment in {"", ".", ".."} or not _PATH_SEGMENT.fullmatch(segment)
        for segment in segments
    ):
        raise ValueError("La ruta contiene un segmento inválido")
    return path


class PageFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=80, pattern=_PAGE_CODE.pattern)
    name: str = Field(min_length=1, max_length=120)
    path: str = Field(min_length=1, max_length=255)
    icon: PageIconKey
    component_key: PageComponentKey
    scope: PageScope
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True

    @field_validator("name", "code", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        return validate_page_path(value)

class PageCreateRequest(PageFields):
    pass


class PageUpdateRequest(PageFields):
    pass


class PageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    path: str
    icon: PageIconKey
    component_key: PageComponentKey
    scope: PageScope
    sort_order: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class RolePageOptionResponse(PageResponse):
    assigned: bool


class RolePagesReplaceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page_ids: list[UUID]

    @field_validator("page_ids")
    @classmethod
    def reject_duplicate_ids(cls, value: list[UUID]) -> list[UUID]:
        if len(value) != len(set(value)):
            raise ValueError("page_ids no debe contener IDs duplicados")
        return value
