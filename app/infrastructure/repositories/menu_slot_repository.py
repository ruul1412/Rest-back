
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.infrastructure.models.menu_day_model import MenuDayModel
from app.infrastructure.models.menu_day_slot_model import MenuDaySlotModel

from app.domain.menu.menu_entity import MenuDaySlotEntity


# ── Mapper ───────────────────────────────────────────────

def _to_entity(model: MenuDaySlotModel) -> MenuDaySlotEntity:
    return MenuDaySlotEntity(
        id=model.id,
        menu_day_id=model.menu_day_id,
        product_id=model.product_id,
        product_name=model.product.name,
        menu_price=model.menu_price,
        has_stock=model.has_stock,
        stock_start=model.stock_start,
        stock_current=model.stock_current,
        order_num=model.order_num,
        is_available=model.is_available,
    )


# ── MenuSlotRepository ───────────────────────────────────

class MenuSlotRepository:

    def __init__(self, db: Session):
        self._db = db

    def _base_query(self):
        return (
            self._db.query(MenuDaySlotModel)
            .options(
                joinedload(MenuDaySlotModel.product)
            )
            .join(
                MenuDayModel,
                MenuDayModel.id == MenuDaySlotModel.menu_day_id
            )
            .filter(
                MenuDaySlotModel.is_deleted.is_(False),
                MenuDayModel.is_deleted.is_(False),
            )
        )

    def get_by_id(
        self,
        slot_id: UUID,
        branch_id: UUID,
    ) -> Optional[MenuDaySlotEntity]:

        m = (
            self._base_query()
            .filter(
                MenuDaySlotModel.id == slot_id,
                MenuDayModel.branch_id == branch_id,
            )
            .first()
        )

        return _to_entity(m) if m else None

    def get_all_by_menu(
        self,
        menu_day_id: UUID,
        branch_id: UUID,
    ) -> list[MenuDaySlotEntity]:

        models = (
            self._base_query()
            .filter(
                MenuDaySlotModel.menu_day_id == menu_day_id,
                MenuDayModel.branch_id == branch_id,
            )
            .order_by(MenuDaySlotModel.order_num)
            .all()
        )

        return [_to_entity(m) for m in models]

    def product_exists(
        self,
        menu_day_id: UUID,
        product_id: UUID,
    ) -> bool:

        return (
            self._db.query(MenuDaySlotModel.id)
            .filter(
                MenuDaySlotModel.menu_day_id == menu_day_id,
                MenuDaySlotModel.product_id == product_id,
                MenuDaySlotModel.is_deleted.is_(False),
            )
            .first()
            is not None
        )

    def add(
        self,
        menu_day_id: UUID,
        product_id: UUID,
        menu_price,
        has_stock: bool,
        stock_start: int | None,
        order_num: int,
    ) -> MenuDaySlotEntity:

        m = MenuDaySlotModel(
            menu_day_id=menu_day_id,
            product_id=product_id,
            menu_price=menu_price,
            has_stock=has_stock,
            stock_start=stock_start if has_stock else None,
            stock_current=stock_start if has_stock else None,
            order_num=order_num,
            is_available=True,
        )

        self._db.add(m)
        self._db.flush()
        self._db.refresh(m)

        return self.get_by_id(
            m.id,
            self._get_branch_id(menu_day_id)
        )

   
    def update(
        self,
        slot_id: UUID,
        branch_id: UUID,
        **fields,
    ) -> Optional[MenuDaySlotEntity]:

        m = (
            self._db.query(MenuDaySlotModel)
            .join(
                MenuDayModel,
                MenuDayModel.id == MenuDaySlotModel.menu_day_id
            )
            .filter(
                MenuDaySlotModel.id == slot_id,
                MenuDaySlotModel.is_deleted.is_(False),
                MenuDayModel.is_deleted.is_(False),
                MenuDayModel.branch_id == branch_id,
            )
            .first()
        )

        if not m:
            return None

        # Guardar valores anteriores antes de modificar
        old_has_stock = m.has_stock
        old_stock_start = m.stock_start
        old_stock_current = m.stock_current

        allowed_fields = {
            "menu_price",
            "order_num",
            "is_available",
        }

        # Actualizar campos independientes del stock
        for key, value in fields.items():
            if key in allowed_fields:
                setattr(m, key, value)

        # Determinar el nuevo estado del control de stock
        new_has_stock = fields.get("has_stock", old_has_stock)

        if not new_has_stock:
            m.has_stock = False
            m.stock_start = None
            m.stock_current = None

        else:
            new_stock_start = fields.get("stock_start")

            if not old_has_stock:
                # Activar control de stock por primera vez
                if new_stock_start is None:
                    new_stock_start = 0

                m.has_stock = True
                m.stock_start = new_stock_start
                m.stock_current = new_stock_start

            else:
                m.has_stock = True

                if new_stock_start is not None:
                    consumed = old_stock_start - old_stock_current

                    if new_stock_start < consumed:
                        raise ValueError(
                            "El stock inicial no puede ser menor "
                            "a las unidades ya consumidas"
                        )

                    m.stock_start = new_stock_start
                    m.stock_current = new_stock_start - consumed

        self._db.flush()

        return self.get_by_id(slot_id, branch_id)

    def delete(
        self,
        slot_id: UUID,
        branch_id: UUID,
    ) -> bool:

        m = (
            self._db.query(MenuDaySlotModel)
            .join(
                MenuDayModel,
                MenuDayModel.id == MenuDaySlotModel.menu_day_id
            )
            .filter(
                MenuDaySlotModel.id == slot_id,
                MenuDaySlotModel.is_deleted.is_(False),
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
