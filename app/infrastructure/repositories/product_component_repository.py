
from uuid import UUID

from sqlalchemy.orm import Session

from app.infrastructure.models.product_component_model import (
    ProductComponentModel
)


class ProductComponentRepository:

    def __init__(self, db: Session):
        self._db = db

    def get_all_by_parent(
        self,
        parent_product_id: UUID
    ) -> list[ProductComponentModel]:

        return (
            self._db.query(ProductComponentModel)
            .filter(
                ProductComponentModel.parent_product_id == parent_product_id,
                ProductComponentModel.is_deleted.is_(False)
            )
            .all()
        )

    def get_all_by_component(
        self,
        component_product_id: UUID
    ) -> list[ProductComponentModel]:

        return (
            self._db.query(ProductComponentModel)
            .filter(
                ProductComponentModel.component_product_id == component_product_id,
                ProductComponentModel.is_deleted.is_(False)
            )
            .all()
        )

    def has_any_by_parent(
        self,
        parent_product_id: UUID
    ) -> bool:

        return (
            self._db.query(ProductComponentModel.id)
            .filter(
                ProductComponentModel.parent_product_id == parent_product_id
            )
            .first()
            is not None
        )

    def has_any_by_component(
        self,
        component_product_id: UUID
    ) -> bool:

        return (
            self._db.query(ProductComponentModel.id)
            .filter(
                ProductComponentModel.component_product_id == component_product_id
            )
            .first()
            is not None
        )
