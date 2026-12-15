
from typing import Optional
from uuid import UUID
from datetime import date

from sqlalchemy.orm import Session, joinedload

from app.infrastructure.models.menu_day_model import MenuDayModel
from app.infrastructure.models.menu_day_slot_model import MenuDaySlotModel
from app.infrastructure.models.menu_day_entry_model import MenuDayEntryModel

from app.domain.menu.menu_entity import (
    MenuDayEntity,
    MenuDaySlotEntity,
    MenuDayEntryEntity,
)


# ── Mappers ──────────────────────────────────────────────

def _slot_to_entity(m: MenuDaySlotModel) -> MenuDaySlotEntity:
    return MenuDaySlotEntity(
        id=m.id,
        menu_day_id=m.menu_day_id,
        product_id=m.product_id,
        product_name=m.product.name if m.product else "",
        menu_price=m.menu_price,
        stock_start=m.stock_start,
        stock_current=m.stock_current,
        order_num=m.order_num,
        is_available=m.is_available,

        has_stock=m.has_stock,
    )


def _entry_to_entity(m: MenuDayEntryModel) -> MenuDayEntryEntity:
    return MenuDayEntryEntity(
        id=m.id,
        menu_day_id=m.menu_day_id,
        product_id=m.product_id,
        product_name=m.product.name if m.product else "",
        order_num=m.order_num,
        is_active=m.is_active,
    )


def _menu_to_entity(m: MenuDayModel) -> MenuDayEntity:
    return MenuDayEntity(
        id=m.id,
        date=m.date,
        is_active=m.is_active,
        notes=m.notes,
        slots=[
            _slot_to_entity(s)
            for s in (m.slots or [])
            if not s.is_deleted
        ],
        entries=[
            _entry_to_entity(e)
            for e in (m.entries or [])
            if not e.is_deleted
        ],
    )

# rl
# ── MenuDayRepository ────────────────────────────────────

class MenuDayRepository:

    def __init__(self, db: Session):
        self._db = db

    def _base_query(self):
        return (
            self._db.query(MenuDayModel)
            .options(
                joinedload(MenuDayModel.slots).joinedload(
                    MenuDaySlotModel.product
                ),
                joinedload(MenuDayModel.entries).joinedload(
                    MenuDayEntryModel.product
                ),
            )
            .filter(
                MenuDayModel.is_deleted.is_(False)
            )
        )

    def count(self, branch_id: UUID) -> int:
        return (
            self._db.query(MenuDayModel.id)
            .filter(
                MenuDayModel.branch_id == branch_id,
                MenuDayModel.is_deleted.is_(False),
            )
            .count()
        )

    def get_all(
        self,
        branch_id: UUID,
        skip: int = 0,
        limit: int | None = None,
    ) -> list[MenuDayEntity]:

        q = (
            self._base_query()
            .filter(MenuDayModel.branch_id == branch_id)
            .order_by(MenuDayModel.date.desc())
        )

        if skip:
            q = q.offset(skip)

        if limit is not None:
            q = q.limit(limit)

        return [_menu_to_entity(m) for m in q.all()]

    def get_by_id(
        self,
        menu_day_id: UUID,
        branch_id: UUID,
    ) -> Optional[MenuDayEntity]:

        m = (
            self._base_query()
            .filter(
                MenuDayModel.id == menu_day_id,
                MenuDayModel.branch_id == branch_id,
            )
            .first()
        )

        return _menu_to_entity(m) if m else None

    def get_by_date(
        self,
        target_date: date,
        branch_id: UUID,
    ) -> Optional[MenuDayEntity]:

        m = (
            self._base_query()
            .filter(
                MenuDayModel.date == target_date,
                MenuDayModel.branch_id == branch_id,
            )
            .first()
        )

        return _menu_to_entity(m) if m else None

    def get_today(
        self,
        branch_id: UUID,
    ) -> Optional[MenuDayEntity]:

        return self.get_by_date(date.today(), branch_id)

    def date_exists(
        self,
        target_date: date,
        branch_id: UUID,
        exclude_id: UUID | None = None,
    ) -> bool:

        q = self._db.query(MenuDayModel.id).filter(
            MenuDayModel.date == target_date,
            MenuDayModel.branch_id == branch_id,
            MenuDayModel.is_deleted.is_(False),
        )

        if exclude_id:
            q = q.filter(MenuDayModel.id != exclude_id)

        return q.first() is not None

    def create(
        self,
        branch_id: UUID,
        target_date: date,
        notes: Optional[str] = None,
    ) -> MenuDayEntity:

        m = MenuDayModel(
            branch_id=branch_id,
            date=target_date,
            notes=notes,
            is_active=True,
        )

        self._db.add(m)
        self._db.flush()

        return self.get_by_id(m.id, branch_id)

    def update(
        self,
        menu_day_id: UUID,
        branch_id: UUID,
        **fields,
    ) -> Optional[MenuDayEntity]:

        m = (
            self._db.query(MenuDayModel)
            .filter(
                MenuDayModel.id == menu_day_id,
                MenuDayModel.branch_id == branch_id,
                MenuDayModel.is_deleted.is_(False),
            )
            .first()
        )

        if not m:
            return None

        allowed_fields = {"is_active", "notes"}

        for key, value in fields.items():
            if key in allowed_fields:
                setattr(m, key, value)

        self._db.flush()

        return self.get_by_id(menu_day_id, branch_id)

    def delete(
        self,
        menu_day_id: UUID,
        branch_id: UUID,
    ) -> bool:

        m = (
            self._db.query(MenuDayModel)
            .filter(
                MenuDayModel.id == menu_day_id,
                MenuDayModel.branch_id == branch_id,
                MenuDayModel.is_deleted.is_(False),
            )
            .first()
        )

        if not m:
            return False

        m.is_deleted = True
        self._db.flush()

        return True
