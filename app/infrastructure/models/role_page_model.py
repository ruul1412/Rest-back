from sqlalchemy import Column, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class RolePageModel(Base):
    __tablename__ = "role_pages"
    __table_args__ = (
        Index("ix_role_pages_page_id", "page_id"),
    )

    role_code = Column(
        String(50),
        ForeignKey("roles.code", ondelete="CASCADE"),
        primary_key=True,
    )
    page_id = Column(
        UUID(as_uuid=True),
        ForeignKey("pages.id", ondelete="RESTRICT"),
        primary_key=True,
    )
