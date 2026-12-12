from sqlalchemy import Column, String, Boolean, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey
from app.infrastructure.db.mixins.auditable import AuditableBase
from app.core.database import Base
import uuid


class ProductVariantModel(Base, AuditableBase ):
    __tablename__ = "product_variants"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    name       = Column(String,  nullable=False)
    price      = Column(Numeric(12, 2), nullable=False)
    orden_num      = Column(Integer, nullable=False, default=1, server_default="1")
    is_available = Column(Boolean, nullable=False, default=True, server_default="true")

    product     = relationship("ProductModel",   back_populates="variants")
    order_items = relationship("OrderItemModel", back_populates="variant")
 
    has_stock = Column(Boolean, nullable=False, default=False, server_default="false")
    stock = Column(Integer, nullable=True, default=None)
