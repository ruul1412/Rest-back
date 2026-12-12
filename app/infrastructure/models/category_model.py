
from sqlalchemy import (
    Column,
    String,
    Boolean,
    ForeignKey,
    UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase

import uuid


class CategoryModel(Base, AuditableBase):
    __tablename__ = "categories"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name = Column(
        String(100),
        nullable=False
    )

    allow_addons = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    branch_id = Column(
        UUID(as_uuid=True),
        ForeignKey("branches.id"),
        nullable=False
    )

    # Relaciones
    branch = relationship(
        "BranchModel",
        back_populates="branch_categories"
    )

    products = relationship(
        "ProductModel",
        back_populates="category"
    )

    __table_args__ = (
        UniqueConstraint(
            "branch_id",
            "name",
            name="uq_category_branch_name"
        ),
    )
