from sqlalchemy import Column, String, Boolean, Numeric, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase
import uuid


class ProductModel(Base, AuditableBase):
    __tablename__ = "products"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name = Column(String, nullable=False)

    cost_price = Column(Numeric(12, 2), nullable=True)

    # sale_price = Column(Numeric(12, 2), nullable=False)
    sale_price = Column(Numeric(12, 2), nullable=True)
    image_url = Column(String, nullable=True)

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

    # stock = Column(Integer, nullable=True, default=0)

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

    order_items = relationship(
        "OrderItemModel",
        back_populates="product"
    )

    variants = relationship(
        "ProductVariantModel",
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductVariantModel.orden_num"
    )

    menu_slots = relationship(
        "MenuDaySlotModel",
        back_populates="product"
    )

    menu_entries = relationship(
        "MenuDayEntryModel",
        back_populates="product"
    )