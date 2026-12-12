
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.infrastructure.models.menu_day_model import MenuDayModel
from app.infrastructure.models.menu_day_entry_model import MenuDayEntryModel

from app.domain.menu.menu_entity import MenuDayEntryEntity


# ── Mapper ───────────────────────────────────────────────

def _to_entity(m: MenuDayEntryModel) -> MenuDayEntryEntity:
    return MenuDayEntryEntity(
        id=m.id,
        menu_day_id=m.menu_day_id,
        product_id=m.product_id,
        product_name=m.product.name if m.product else "",
        order_num=m.order_num,
        is_active=m.is_active,
    )


# ── MenuEntryRepository ──────────────────────────────────

class MenuEntryRepository:

    def __init__(self, db: Session):
        self._db = db

    def _base_query(self):
        return (
            self._db.query(MenuDayEntryModel)
            .options(
                joinedload(MenuDayEntryModel.product)
            )
            .join(
                MenuDayModel,
                MenuDayModel.id == MenuDayEntryModel.menu_day_id
            )
            .filter(
                MenuDayEntryModel.is_deleted.is_(False),
                MenuDayModel.is_deleted.is_(False),
            )
        )

    def get_by_id(
        self,
        entry_id: UUID,
        branch_id: UUID,
    ) -> Optional[MenuDayEntryEntity]:

        m = (
            self._base_query()
            .filter(
                MenuDayEntryModel.id == entry_id,
                MenuDayModel.branch_id == branch_id,
            )
            .first()
        )

        return _to_entity(m) if m else None

    def get_all_by_menu(
        self,
        menu_day_id: UUID,
        branch_id: UUID,
    ) -> list[MenuDayEntryEntity]:

        models = (
            self._base_query()
            .filter(
                MenuDayEntryModel.menu_day_id == menu_day_id,
                MenuDayModel.branch_id == branch_id,
            )
            .order_by(MenuDayEntryModel.order_num)
            .all()
        )

        return [_to_entity(m) for m in models]

    def product_exists(
        self,
        menu_day_id: UUID,
        product_id: UUID,
    ) -> bool:

        return (
            self._db.query(MenuDayEntryModel.id)
            .filter(
                MenuDayEntryModel.menu_day_id == menu_day_id,
                MenuDayEntryModel.product_id == product_id,
                MenuDayEntryModel.is_deleted.is_(False),
            )
            .first()
            is not None
        )

    def add(
        self,
        menu_day_id: UUID,
        product_id: UUID,
        order_num: int,
    ) -> MenuDayEntryEntity:

        m = MenuDayEntryModel(
            menu_day_id=menu_day_id,
            product_id=product_id,
            order_num=order_num,
            is_active=True,
        )

        self._db.add(m)
        self._db.flush()
        self._db.refresh(m)

        return self.get_by_id(
            m.id,
            self._get_branch_id(menu_day_id),
        )

    def update(
        self,
        entry_id: UUID,
        branch_id: UUID,
        **fields,
    ) -> Optional[MenuDayEntryEntity]:

        m = (
            self._db.query(MenuDayEntryModel)
            .join(
                MenuDayModel,
                MenuDayModel.id == MenuDayEntryModel.menu_day_id
            )
            .filter(
                MenuDayEntryModel.id == entry_id,
                MenuDayEntryModel.is_deleted.is_(False),
                MenuDayModel.is_deleted.is_(False),
                MenuDayModel.branch_id == branch_id,
            )
            .first()
        )

        if not m:
            return None

        allowed_fields = {"order_num", "is_active"}

        for key, value in fields.items():
            if key in allowed_fields:
                setattr(m, key, value)

        self._db.flush()

        return self.get_by_id(entry_id, branch_id)

    def delete(
        self,
        entry_id: UUID,
        branch_id: UUID,
    ) -> bool:

        m = (
            self._db.query(MenuDayEntryModel)
            .join(
                MenuDayModel,
                MenuDayModel.id == MenuDayEntryModel.menu_day_id
            )
            .filter(
                MenuDayEntryModel.id == entry_id,
                MenuDayEntryModel.is_deleted.is_(False),
                MenuDayModel.is_deleted.is_(False),
                MenuDayModel.branch_id == branch_id,
            )
            .first()
        )

        if not m:
            return False

        m.is_deleted = True
        self._db.flush()

        return True

    def _get_branch_id(self, menu_day_id: UUID) -> UUID:

        branch_id = (
            self._db.query(MenuDayModel.branch_id)
            .filter(
                MenuDayModel.id == menu_day_id,
                MenuDayModel.is_deleted.is_(False),
            )
            .scalar()
        )

        if branch_id is None:
            raise ValueError("Menú no encontrado")

        return branch_id
