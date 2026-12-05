from sqlalchemy import Column, String,ForeignKey, Boolean, UniqueConstraint
from app.core.database import Base
import uuid
from sqlalchemy.dialects.postgresql import UUID
from app.infrastructure.db.mixins.auditable import AuditableBase
from sqlalchemy.orm import relationship

class CategoryModel(Base, AuditableBase):
    __tablename__ = "categories"
 
    id   = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
 
    products = relationship("ProductModel", back_populates="category")

    __table_args__ = (
        UniqueConstraint(
            "branch_id",
            "name",
            name="uq_category_branch_name"
        ),
    )

    is_additional = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false"
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    branch_id = Column( UUID(as_uuid=True),ForeignKey("branches.id"), nullable=False)
    branch = relationship("BranchModel", back_populates="branch_categories")

      # codigo = Column(
        #     String,
        #     nullable=True
        # )
        # 01 es menu
        # 02 entrada
        # 03 plato carta
        # 04 otros
    
        # enum estatico
