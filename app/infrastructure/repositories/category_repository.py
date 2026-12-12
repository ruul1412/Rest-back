
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.infrastructure.models.category_model import CategoryModel
from app.domain.category.category_entity import CategoryEntity


def _to_entity(m: CategoryModel) -> CategoryEntity:
    return CategoryEntity(
        id=m.id,
        name=m.name,
        allow_addons=m.allow_addons,
        is_active=m.is_active
    )


class CategoryRepository:

    def __init__(self, db: Session):
        self._db = db

    def count(self, branch_id: UUID) -> int:
        return (
            self._db.query(CategoryModel.id)
            .filter(
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False)
            )
            .count()
        )

    def get_all(
        self,
        branch_id: UUID,
        skip: int = 0,
        limit: int | None = None
    ) -> list[CategoryEntity]:

        q = self._db.query(CategoryModel).filter(
            CategoryModel.branch_id == branch_id,
            CategoryModel.is_deleted.is_(False)
        )

        q = q.order_by(CategoryModel.name)

        if skip:
            q = q.offset(skip)

        if limit is not None:
            q = q.limit(limit)

        return [_to_entity(m) for m in q.all()]

    def get_by_id(
        self,
        category_id: UUID,
        branch_id: UUID
    ) -> Optional[CategoryEntity]:

        m = (
            self._db.query(CategoryModel)
            .filter(
                CategoryModel.id == category_id,
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False)
            )
            .first()
        )

        return _to_entity(m) if m else None

    def name_exists(
        self,
        name: str,
        branch_id: UUID,
        exclude_id: Optional[UUID] = None
    ) -> bool:

        q = self._db.query(CategoryModel.id).filter(
            CategoryModel.name.ilike(name.strip()),
            CategoryModel.branch_id == branch_id,
            CategoryModel.is_deleted.is_(False)
        )

        if exclude_id is not None:
            q = q.filter(CategoryModel.id != exclude_id)

        return q.first() is not None

    def create(
        self,
        name: str,
        branch_id: UUID,
        allow_addons: bool = True
    ) -> CategoryEntity:

        m = CategoryModel(
            name=name.strip(),
            branch_id=branch_id,
            allow_addons=allow_addons,
            is_active=True
        )

        self._db.add(m)
        self._db.flush()
        self._db.refresh(m)

        return _to_entity(m)

    def update(
        self,
        category_id: UUID,
        branch_id: UUID,
        **fields
    ) -> Optional[CategoryEntity]:

        m = (
            self._db.query(CategoryModel)
            .filter(
                CategoryModel.id == category_id,
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False)
            )
            .first()
        )

        if not m:
            return None

        allowed_fields = {
            "name",
            "allow_addons"
        }

        for key, value in fields.items():

            if key not in allowed_fields or value is None:
                continue

            if key == "name":
                value = value.strip()

            setattr(m, key, value)

        self._db.flush()

        return _to_entity(m)

    def change_status(
        self,
        category_id: UUID,
        branch_id: UUID,
        is_active: bool
    ) -> Optional[CategoryEntity]:

        m = (
            self._db.query(CategoryModel)
            .filter(
                CategoryModel.id == category_id,
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False)
            )
            .first()
        )

        if not m:
            return None

        m.is_active = is_active

        self._db.flush()

        return _to_entity(m)
