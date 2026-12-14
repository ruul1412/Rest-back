from uuid import UUID

from sqlalchemy.orm import Session, joinedload, selectinload

from app.infrastructure.models.category_model import CategoryModel
from app.infrastructure.models.product_model import ProductModel


class OrderCatalogRepository:

    def __init__(self, db: Session):
        self._db = db

    def get_available_products(
        self,
        branch_id: UUID,
    ) -> list[ProductModel]:

        products = (
            self._db.query(ProductModel)
            .options(
                joinedload(ProductModel.category).joinedload(
                    CategoryModel.product_type
                ),
                selectinload(ProductModel.variants),
            )
            .join(
                CategoryModel,
                CategoryModel.id == ProductModel.category_id,
            )
            .filter(
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False),
                ProductModel.is_active.is_(True),
                ProductModel.is_available.is_(True),
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False),
                CategoryModel.is_active.is_(True),
            )
            .order_by(ProductModel.name)
            .all()
        )

        return products
