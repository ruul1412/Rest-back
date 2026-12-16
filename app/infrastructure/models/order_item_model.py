
from sqlalchemy import (
    Column,
    String,
    Numeric,
    Boolean,
    ForeignKey,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase

import uuid


class OrderItemModel(Base, AuditableBase):

    __tablename__ = "order_items"

    id = Column( 
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.id"),
        nullable=False
    )

    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False
    )

    # Snapshot de categoría al momento de la venta
    category_id = Column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True
    )

    category_name = Column(
        String(100),
        nullable=True
    )

    variant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("product_variants.id"),
        nullable=True
    )

    menu_slot_id = Column(
        UUID(as_uuid=True),
        ForeignKey("menu_day_slots.id"),
        nullable=True
    )

    menu_entry_id = Column(
        UUID(as_uuid=True),
        ForeignKey("menu_day_entries.id"),
        nullable=True
    )

    parent_item_id = Column(
        UUID(as_uuid=True),
        ForeignKey("order_items.id"),
        nullable=True
    )

    quantity = Column(
        Numeric(12, 3),
        nullable=False
    )

    unit_price = Column(
        Numeric(10, 2),
        nullable=False
    )

    subtotal = Column(
        Numeric(10, 2),
        nullable=False
    )

    notes = Column(
        String,
        nullable=True
    )

    is_free = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false"
    )

    # Relaciones
    order = relationship(
        "OrderModel",
        back_populates="order_items"
    )

    product = relationship(
        "ProductModel"
    )

    category = relationship(
        "CategoryModel"
    )

    variant = relationship(
        "ProductVariantModel"
    )

    menu_slot = relationship(
        "MenuDaySlotModel"
    )

    menu_entry = relationship(
        "MenuDayEntryModel"
    )

    parent = relationship(
        "OrderItemModel",
        remote_side=[id],
        back_populates="children"
    )

    children = relationship(
        "OrderItemModel",
        back_populates="parent"
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_order_item_quantity_positive"
        ),
        CheckConstraint(
            "unit_price >= 0",
            name="ck_order_item_unit_price_nonnegative"
        ),
        CheckConstraint(
            "subtotal >= 0",
            name="ck_order_item_subtotal_nonnegative"
        ),
    )
