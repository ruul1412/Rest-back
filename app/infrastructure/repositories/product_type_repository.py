
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.infrastructure.models.product_type_model import ProductTypeModel
from app.domain.productType.product_type_entity import ProductTypeEntity


def _to_entity(m: ProductTypeModel) -> ProductTypeEntity:
    return ProductTypeEntity(
        id=m.id,
        code=m.code,
        name=m.name,
        description=m.description
    )


class ProductTypeRepository:

    def __init__(self, db: Session):
        self._db = db

    def get_all(self) -> list[ProductTypeEntity]:

        models = (
            self._db.query(ProductTypeModel)
            .filter(
                ProductTypeModel.is_deleted.is_(False)
            )
            .order_by(ProductTypeModel.name)
            .all()
        )

        return [_to_entity(m) for m in models]

    def get_by_id(
        self,
        type_id: UUID
    ) -> Optional[ProductTypeEntity]:

        m = (
            self._db.query(ProductTypeModel)
            .filter(
                ProductTypeModel.id == type_id,
                ProductTypeModel.is_deleted.is_(False)
            )
            .first()
        )

        return _to_entity(m) if m else None

    def get_by_code(
        self,
        code: str
    ) -> Optional[ProductTypeEntity]:

        m = (
            self._db.query(ProductTypeModel)
            .filter(
                ProductTypeModel.code == code,
                ProductTypeModel.is_deleted.is_(False)
            )
            .first()
        )

        return _to_entity(m) if m else None
