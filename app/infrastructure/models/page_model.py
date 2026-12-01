import uuid

from sqlalchemy import Boolean, CheckConstraint, Column, Integer, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.domain.page.page_constants import PAGE_COMPONENT_KEYS, PAGE_ICON_KEYS, PAGE_SCOPES
from app.infrastructure.db.mixins.auditable import AuditableBase


def _quoted_values(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{value}'" for value in values)


class PageModel(Base, AuditableBase):
    __tablename__ = "pages"
    __table_args__ = (
        UniqueConstraint("code", name="uq_pages_code"),
        UniqueConstraint("path", name="uq_pages_path"),
        CheckConstraint(
            f"scope IN ({_quoted_values(PAGE_SCOPES)})",
            name="ck_pages_scope",
        ),
        CheckConstraint(
            f"component_key IN ({_quoted_values(PAGE_COMPONENT_KEYS)})",
            name="ck_pages_component_key",
        ),
        CheckConstraint(
            f"icon IN ({_quoted_values(PAGE_ICON_KEYS)})",
            name="ck_pages_icon",
        ),
        CheckConstraint(
            "path LIKE '/%' AND path NOT LIKE '//%'",
            name="ck_pages_path_absolute",
        ),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(80), nullable=False)
    name = Column(String(120), nullable=False)
    path = Column(String(255), nullable=False)
    icon = Column(String(40), nullable=False)
    component_key = Column(String(50), nullable=False)
    scope = Column(String(20), nullable=False)
    sort_order = Column(Integer, nullable=False, default=0, server_default=text("0"))
    is_active = Column(Boolean, nullable=False, default=True, server_default=text("true"))
