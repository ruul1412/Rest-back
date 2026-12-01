
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.infrastructure.models.category_model import CategoryModel
from app.infrastructure.models.product_model import ProductModel
from app.domain.category.category_entity import CategoryEntity


def _to_entity(m: CategoryModel) -> CategoryEntity:
    return CategoryEntity(
        id=m.id,
        name=m.name,
        is_additional=m.is_additional,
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
        is_additional: bool = False
    ) -> CategoryEntity:

        m = CategoryModel(
            name=name.strip(),
            branch_id=branch_id,
            is_additional=is_additional,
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

        # Buscar la categoría dentro de la sucursal
        m = (
            self._db.query(CategoryModel)
            .filter(
                CategoryModel.id == category_id,
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False)
            )
            .first()
        )

        # Verificar si existe
        if not m:
            return None

        # Campos que se pueden modificar
        allowed_fields = {
            "name",
            "is_additional",
            "is_active"
        }

        # Actualizar únicamente los campos permitidos
        for key, value in fields.items():

            if key not in allowed_fields or value is None:
                continue

            if key == "name":
                value = value.strip()

                if not value:
                    raise ValueError(
                        "El nombre de la categoría es obligatorio"
                    )

            setattr(m, key, value)

        # Enviar cambios a la base de datos
        self._db.flush()

        # Convertir el modelo en entidad
        return _to_entity(m)

    def delete(
        self,
        category_id: UUID,
        branch_id: UUID
    ) -> bool:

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
            return False

        m.is_deleted = True
        m.is_active = False

        self._db.flush()

        return True

    def has_products(
        self,
        category_id: UUID,
        branch_id: UUID
    ) -> bool:

        return (
            self._db.query(ProductModel.id)
            .filter(
                ProductModel.category_id == category_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted == False
            )
            .first()
            is not None
        )
