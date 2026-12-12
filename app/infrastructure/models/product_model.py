
import uuid

from sqlalchemy import Column, String, Boolean, Numeric, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase


class ProductModel(Base, AuditableBase):
    __tablename__ = "products"

    # Identificación
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name = Column(String, nullable=False)

    # Precios
    cost_price = Column(Numeric(12, 2), nullable=True)
    sale_price = Column(Numeric(12, 2), nullable=True)

    # Información adicional
    image_url = Column(String, nullable=True)

    # Estados
    is_available = Column(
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

    # Claves foráneas
    type_id = Column(
        UUID(as_uuid=True),
        ForeignKey("product_types.id"),
        nullable=False
    )

    category_id = Column(
        UUID(as_uuid=True),
        ForeignKey("categories.id"),
        nullable=False
    )

    branch_id = Column(
        UUID(as_uuid=True),
        ForeignKey("branches.id"),
        nullable=False
    )

    # Relaciones principales
    product_type = relationship(
        "ProductTypeModel",
        back_populates="products"
    )

    category = relationship(
        "CategoryModel",
        back_populates="products"
    )

    branch = relationship(
        "BranchModel",
        back_populates="branch_products"
    )

    # Relaciones comerciales
    order_items = relationship(
        "OrderItemModel",
        back_populates="product"
    )

    variants = relationship(
        "ProductVariantModel",
        back_populates="product",
        order_by="ProductVariantModel.orden_num"
    )

    # Relaciones con menú diario
    menu_slots = relationship(
        "MenuDaySlotModel",
        back_populates="product"
    )

    menu_entries = relationship(
        "MenuDayEntryModel",
        back_populates="product"
    )

    # Funciones del producto
    role_assignments = relationship(
        "ProductRoleAssignmentModel",
        back_populates="product"
    )

    # Composición de productos
    components = relationship(
        "ProductComponentModel",
        foreign_keys="ProductComponentModel.parent_product_id",
        back_populates="parent_product"
    )

    used_in_composites = relationship(
        "ProductComponentModel",
        foreign_keys="ProductComponentModel.component_product_id",
        back_populates="component_product"
    )
