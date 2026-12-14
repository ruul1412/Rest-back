
import uuid

from sqlalchemy import (
    Column,
    String,
    Boolean,
    ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase


class BranchModel(Base, AuditableBase):
    __tablename__ = "branches"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    description = Column(
        String,
        nullable=True
    )

    phone = Column(
        String,
        nullable=True
    )

    name = Column(
        String,
        nullable=False
    )

    address = Column(
        String,
        nullable=False
    )

    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companys.id"),
        nullable=False
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    # --------------------------------------------------
    # RELACIONES
    # --------------------------------------------------

    company = relationship(
        "CompanyModel",
        back_populates="branches"
    )

    branch_users = relationship(
        "BranchUserModel",
        back_populates="branch"
    )

    branch_categories = relationship(
        "CategoryModel",
        back_populates="branch"
    )

    branch_menu_day = relationship(
        "MenuDayModel",
        back_populates="branch"
    )

    branch_order_groups = relationship(
        "OrderGroupModel",
        back_populates="branch"
    )

    branch_payments = relationship(
        "PaymentModel",
        back_populates="branch"
    )

    branch_products = relationship(
        "ProductModel",
        back_populates="branch"
    )

    branch_tables = relationship(
        "TableModel",
        back_populates="branch"
    )
