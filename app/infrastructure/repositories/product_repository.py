
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.infrastructure.models.product_model import ProductModel
from app.infrastructure.models.category_model import CategoryModel
from app.infrastructure.models.product_type_model import ProductTypeModel

from app.domain.product.product_entity import ProductEntity


def _to_entity(m: ProductModel) -> ProductEntity:
    return ProductEntity(
        id=m.id,
        name=m.name,
        sale_price=m.sale_price,
        is_available=m.is_available,
        is_active=m.is_active,
        category_id=m.category_id,
        category_name=m.category.name if m.category else None,
        type_id=m.type_id,
        type_code=m.product_type.code if m.product_type else None,
        type_name=m.product_type.name if m.product_type else None,
        cost_price=m.cost_price,
        image_url=m.image_url
    )


class ProductRepository:

    def __init__(self, db: Session):
        self._db = db

    def count(self, branch_id: UUID) -> int:
        return (
            self._db.query(ProductModel.id)
            .filter(
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False)
            )
            .count()
        )

    def get_all(
        self,
        branch_id: UUID,
        skip: int = 0,
        limit: int | None = None
    ) -> list[ProductEntity]:

        q = self._db.query(ProductModel).filter(
            ProductModel.branch_id == branch_id,
            ProductModel.is_deleted.is_(False)
        )

        q = q.order_by(ProductModel.name)

        if skip:
            q = q.offset(skip)

        if limit is not None:
            q = q.limit(limit)

        return [_to_entity(m) for m in q.all()]

    def get_by_id(
        self,
        product_id: UUID,
        branch_id: UUID
    ) -> Optional[ProductEntity]:

        m = (
            self._db.query(ProductModel)
            .filter(
                ProductModel.id == product_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False)
            )
            .first()
        )

        return _to_entity(m) if m else None

    def name_exists(
        self,
        name: str,
        branch_id: UUID,
        exclude_id: UUID | None = None
    ) -> bool:

        q = self._db.query(ProductModel.id).filter(
            ProductModel.name.ilike(name.strip()),
            ProductModel.branch_id == branch_id,
            ProductModel.is_deleted.is_(False)
        )

        if exclude_id is not None:
            q = q.filter(ProductModel.id != exclude_id)

        return q.first() is not None

    def category_exists(
        self,
        category_id: UUID,
        branch_id: UUID
    ) -> bool:

        return (
            self._db.query(CategoryModel.id)
            .filter(
                CategoryModel.id == category_id,
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False)
            )
            .first()
            is not None
        )

    def product_type_exists(self, type_id: UUID) -> bool:

        return (
            self._db.query(ProductTypeModel.id)
            .filter(
                ProductTypeModel.id == type_id,
                ProductTypeModel.is_deleted.is_(False)
            )
            .first()
            is not None
        )
    def create(
        self,
        name: str,
        type_id: UUID,
        category_id: UUID,
        branch_id: UUID,
        sale_price: float | None = None,
        cost_price: float | None = None,
        image_url: str | None = None
    ) -> ProductEntity:

        m = ProductModel(
            name=name.strip(),
            sale_price=sale_price,
            cost_price=cost_price,
            image_url=image_url,
            type_id=type_id,
            category_id=category_id,
            branch_id=branch_id,
            is_available=True,
            is_active=True
        )

        self._db.add(m)
        self._db.flush()
        self._db.refresh(m)

        return _to_entity(m)

    def update(
        self,
        product_id: UUID,
        branch_id: UUID,
        **fields
    ) -> Optional[ProductEntity]:

        m = (
            self._db.query(ProductModel)
            .filter(
                ProductModel.id == product_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False)
            )
            .first()
        )

        if not m:
            return None

        allowed_fields = {
            "name",
            "sale_price",
            "cost_price",
            "image_url",
            "type_id",
            "category_id",
            "is_available",
            "is_active"
        }

        nullable_fields = {
            "sale_price",
            "cost_price",
            "image_url"
        }

        for key, value in fields.items():

            if key not in allowed_fields:
                continue

            if value is None and key not in nullable_fields:
                continue

            if key == "name":
                value = value.strip()

                if not value:
                    raise ValueError(
                        "El nombre del producto es obligatorio"
                    )

            setattr(m, key, value)


        self._db.flush()

        return _to_entity(m)
    
    def delete(
        self,
        product_id: UUID,
        branch_id: UUID
    ) -> bool:

        m = (
            self._db.query(ProductModel)
            .filter(
                ProductModel.id == product_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False)
            )
            .first()
        )

        if not m:
            return False

        m.is_deleted = True
        m.is_active = False
        m.is_available = False

        self._db.flush()

        return True

    def get_type_code(self, type_id: UUID) -> Optional[str]:

        product_type = (
            self._db.query(ProductTypeModel)
            .filter(
                ProductTypeModel.id == type_id,
                ProductTypeModel.is_deleted.is_(False)
            )
            .first()
        )

        return product_type.code if product_type else None  