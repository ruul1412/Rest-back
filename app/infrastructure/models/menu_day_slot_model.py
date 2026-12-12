
from sqlalchemy import (
    Column, Integer, Numeric, Boolean,
    ForeignKey, Index, CheckConstraint, text
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase
import uuid


class MenuDaySlotModel(Base, AuditableBase):
    __tablename__ = "menu_day_slots"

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

    menu_price = Column(Numeric(12, 2), nullable=False)

    has_stock = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false"
    )

    stock_start = Column(Integer, nullable=True)
    stock_current = Column(Integer, nullable=True)

    order_num = Column(
        Integer,
        nullable=False,
        default=1,
        server_default="1"
    )

    is_available = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    menu_day = relationship(
        "MenuDayModel",
        back_populates="slots"
    )

    product = relationship(
        "ProductModel",
        back_populates="menu_slots"
    )

    order_items = relationship(
        "OrderItemModel",
        back_populates="menu_slot"
    )

    __table_args__ = (
        Index(
            "uq_menu_slot_product_active",
            "menu_day_id",
            "product_id",
            unique=True,
            postgresql_where=text("is_deleted = false")
        ),
        CheckConstraint(
            "menu_price >= 0",
            name="ck_menu_slot_price_nonnegative"
        ),
        CheckConstraint(
            """
            (
                has_stock = false
                AND stock_start IS NULL
                AND stock_current IS NULL
            )
            OR
            (
                has_stock = true
                AND stock_start >= 0
                AND stock_current >= 0
                AND stock_current <= stock_start
            )
            """,
            name="ck_menu_slot_stock_consistency"
        ),
        CheckConstraint(
            "order_num >= 1",
            name="ck_menu_slot_order_positive"
        ),
    )
