
import uuid

from sqlalchemy import Column, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase


class ProductTypeModel(Base, AuditableBase):
    __tablename__ = "product_types"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    code = Column(
        String(30),
        nullable=False,
        unique=True
    )

    name = Column(
        String(50),
        nullable=False
    )

    description = Column(
        String,
        nullable=True
    )

    # Una categoría selecciona un tipo técnico.
    categories = relationship(
        "CategoryModel",
        back_populates="product_type"
    )
