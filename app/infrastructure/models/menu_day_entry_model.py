from sqlalchemy import Column, Integer, Boolean, ForeignKey
from sqlalchemy import Index, CheckConstraint, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase


class MenuDayEntryModel(Base, AuditableBase):
    __tablename__ = "menu_day_entries"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    menu_day_id = Column(
        UUID(as_uuid=True),
        ForeignKey("menu_days.id"),
        nullable=False
    )

    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False
    )

    order_num = Column(
        Integer,
        nullable=False,
        default=1,
        server_default="1"
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    menu_day = relationship(
        "MenuDayModel",
        back_populates="entries"
    )

    product = relationship(
        "ProductModel",
        back_populates="menu_entries"
    )

    __table_args__ = (
        Index(
            "uq_menu_entry_product_active",
            "menu_day_id",
            "product_id",
            unique=True,
            postgresql_where=text("is_deleted = false")
        ),
        CheckConstraint(
            "order_num >= 1",
            name="ck_menu_entry_order_positive"
        ),
    )

    order_items = relationship(
    "OrderItemModel",
    back_populates="menu_entry"
    )