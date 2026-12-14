
import uuid

from sqlalchemy import (
    Column,
    ForeignKey,
    Numeric,
    CheckConstraint,
    UniqueConstraint
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase


class ProductComponentModel(Base, AuditableBase):
    __tablename__ = "product_components"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    parent_product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False
    )

    component_product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False
    )

    quantity = Column(
        Numeric(12, 3),
        nullable=False
    )

    parent_product = relationship(
        "ProductModel",
        foreign_keys=[parent_product_id],
        back_populates="components"
    )

    component_product = relationship(
        "ProductModel",
        foreign_keys=[component_product_id],
        back_populates="used_in_composites"
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_product_component_quantity_positive"
        ),
        CheckConstraint(
            "parent_product_id <> component_product_id",
            name="ck_product_component_not_self"
        ),
        UniqueConstraint(
            "parent_product_id",
            "component_product_id",
            name="uq_product_component_pair"
        ),
    )
