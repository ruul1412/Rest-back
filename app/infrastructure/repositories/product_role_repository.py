from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.infrastructure.models.product_role_model import ProductRoleModel
from app.domain.productRole.product_role_entity import ProductRoleEntity


def _to_entity(m: ProductRoleModel) -> ProductRoleEntity:
    return ProductRoleEntity(
        id=m.id,
        code=m.code,
        name=m.name,
        description=m.description
    )


class ProductRoleRepository:

    def __init__(self, db: Session):
        self._db = db

    def get_all(self) -> list[ProductRoleEntity]:

        models = (
            self._db.query(ProductRoleModel)
            .filter(
                ProductRoleModel.is_deleted.is_(False)
            )
            .order_by(ProductRoleModel.name)
            .all()
        )

        return [_to_entity(m) for m in models]

    def get_by_id(
        self,
        role_id: UUID
    ) -> Optional[ProductRoleEntity]:

        m = (
            self._db.query(ProductRoleModel)
            .filter(
                ProductRoleModel.id == role_id,
                ProductRoleModel.is_deleted.is_(False)
            )
            .first()
        )

        return _to_entity(m) if m else None

    def get_by_code(
        self,
        code: str
    ) -> Optional[ProductRoleEntity]:

        m = (
            self._db.query(ProductRoleModel)
            .filter(
                ProductRoleModel.code == code.strip().upper(),
                ProductRoleModel.is_deleted.is_(False)
            )
            .first()
        )

        return _to_entity(m) if m else None