from sqlalchemy import Column, Integer, Numeric,Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey
from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase
import uuid


class MenuDaySlotModel(Base, AuditableBase):
    __tablename__ = "menu_day_slots"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    menu_day_id = Column(UUID(as_uuid=True), ForeignKey("menu_days.id"),  nullable=False)
    product_id  = Column(UUID(as_uuid=True), ForeignKey("products.id"),   nullable=False)

    menu_price      = Column(Numeric(12, 2), nullable=False)
    stock_start    = Column(Integer, nullable=False, default=0)
    stock_current  = Column(Integer, nullable=False, default=0)
    order_num        = Column(Integer, nullable=False, default=1, server_default="1")
    is_available = Column(Boolean, nullable=False, default=True, server_default="true")

    menu_day    = relationship("MenuDayModel",    back_populates="slots")
    product     = relationship("ProductModel",    back_populates="menu_slots")
    order_items = relationship("OrderItemModel",  back_populates="menu_slot")