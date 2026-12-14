
import uuid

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

    # Configuración técnica
    type_id = Column(
        UUID(as_uuid=True),
        ForeignKey("product_types.id"),
        nullable=False
    )

    # Función del producto en el catálogo
    role_code = Column(
        String(30),
        nullable=False,
        default="PRODUCT",
        server_default="PRODUCT"
    )

    # Función dentro del menú diario
    menu_role = Column(
        String(30),
        nullable=False,
        default="NONE",
        server_default="NONE"
    )

    # Permite recibir adicionales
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

    product_type = relationship(
        "ProductTypeModel",
        back_populates="categories"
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
