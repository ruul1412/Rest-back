
import uuid

from sqlalchemy import Column, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase


class ProductRoleAssignmentModel(Base, AuditableBase):
    __tablename__ = "product_role_assignments"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False
    )

    role_id = Column(
        UUID(as_uuid=True),
        ForeignKey("product_roles.id"),
        nullable=False
    )

    product = relationship(
        "ProductModel",
        back_populates="role_assignments"
    )

    role = relationship(
        "ProductRoleModel",
        back_populates="assignments"
    )

    __table_args__ = (
        UniqueConstraint(
            "product_id",
            "role_id",
            name="uq_product_role_assignment"
        ),
    )
