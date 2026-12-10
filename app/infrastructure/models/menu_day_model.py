from sqlalchemy import Column, String, Boolean, Date, ForeignKey
from sqlalchemy import Index, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase


class MenuDayModel(Base, AuditableBase):
    __tablename__ = "menu_days"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    date = Column(Date, nullable=False)

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    notes = Column(String, nullable=True)

    branch_id = Column(
        UUID(as_uuid=True),
        ForeignKey("branches.id"),
        nullable=False
    )

    branch = relationship(
        "BranchModel",
        back_populates="branch_menu_day"
    )

    slots = relationship(
        "MenuDaySlotModel",
        back_populates="menu_day",
        order_by="MenuDaySlotModel.order_num"
    )

    entries = relationship(
        "MenuDayEntryModel",
        back_populates="menu_day",
        order_by="MenuDayEntryModel.order_num"
    )

    __table_args__ = (
        Index(
            "uq_menu_day_branch_date_active",
            "branch_id",
            "date",
            unique=True,
            postgresql_where=text("is_deleted = false")
        ),
    )