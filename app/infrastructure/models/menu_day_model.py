from sqlalchemy import Column, String, Boolean, Date,ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.infrastructure.db.mixins.auditable import AuditableBase
import uuid


class MenuDayModel(Base, AuditableBase):
    __tablename__ = "menu_days"

    id     = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    date  = Column(Date,    nullable=False)
    is_active  = Column(Boolean, nullable=False, default=True, server_default="true")
    notes  = Column(String,  nullable=True)   # ej: "feriado, menú reducido"

    branch_id = Column(
        UUID(as_uuid=True),
        ForeignKey("branches.id"),
        nullable=False
    )
    branch = relationship("BranchModel", back_populates="branch_menu_day")

    slots = relationship(
        "MenuDaySlotModel",
        back_populates="menu_day",
        cascade="all, delete-orphan",
        order_by="MenuDaySlotModel.order_num",
    )
    entries = relationship(
        "MenuDayEntryModel",
        back_populates="menu_day",
        cascade="all, delete-orphan",
        order_by="MenuDayEntryModel.order_num",
    )
    