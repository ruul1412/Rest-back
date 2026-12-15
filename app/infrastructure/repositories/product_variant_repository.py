
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.infrastructure.models.product_variant_model import ProductVariantModel
from app.infrastructure.models.product_model import ProductModel
from app.infrastructure.models.category_model import CategoryModel
from app.infrastructure.models.product_type_model import ProductTypeModel

from app.domain.productVariant.variant_entity import ProductVariantEntity


class ProductVariantRepository:

    def __init__(self, db: Session):
        self._db = db

    # ── Conversión Model -> Entity ──────────────────────

    def _to_entity(
        self,
        model: ProductVariantModel
    ) -> ProductVariantEntity:

        return ProductVariantEntity(
            id=model.id,
            product_id=model.product_id,
            name=model.name,
            price=model.price,
            orden_num=model.orden_num,
            is_available=model.is_available,
            stock=model.stock,
            has_stock=model.has_stock
        )

    # ── Obtener tipo mediante categoría ────────────────

    def get_product_type_code(
        self,
        product_id: UUID,
        branch_id: UUID
    ) -> Optional[str]:

        return (
            self._db.query(ProductTypeModel.code)
            .join(
                CategoryModel,
                CategoryModel.type_id == ProductTypeModel.id
            )
            .join(
                ProductModel,
                ProductModel.category_id == CategoryModel.id
            )
            .filter(
                ProductModel.id == product_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False),
                CategoryModel.is_deleted.is_(False),
                CategoryModel.is_active.is_(True),
                ProductTypeModel.is_deleted.is_(False)
            )
            .scalar()
        )

    # ── Listar variantes ───────────────────────────────

    def get_all(
        self,
        product_id: UUID,
        branch_id: UUID
    ) -> list[ProductVariantEntity]:

        models = (
            self._db.query(ProductVariantModel)
            .join(
                ProductModel,
                ProductModel.id == ProductVariantModel.product_id
            )
            .filter(
                ProductVariantModel.product_id == product_id,
                ProductVariantModel.is_deleted.is_(False),
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False)
            )
            .order_by(ProductVariantModel.orden_num)
            .all()
        )

        return [
            self._to_entity(model)
            for model in models
        ]

    # ── Obtener variante ────────────────────────────────

    def get_by_id(
        self,
        variant_id: UUID,
        product_id: UUID,
        branch_id: UUID
    ) -> Optional[ProductVariantEntity]:

        model = (
            self._db.query(ProductVariantModel)
            .join(
                ProductModel,
                ProductModel.id == ProductVariantModel.product_id
            )
            .filter(
                ProductVariantModel.id == variant_id,
                ProductVariantModel.product_id == product_id,
                ProductVariantModel.is_deleted.is_(False),
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False)
            )
            .first()
        )

        return self._to_entity(model) if model else None

    # ── Verificar nombre duplicado ──────────────────────

    def name_exists(
        self,
        product_id: UUID,
        name: str,
        exclude_id: Optional[UUID] = None
    ) -> bool:

        query = self._db.query(ProductVariantModel.id).filter(
            ProductVariantModel.product_id == product_id,
            ProductVariantModel.name.ilike(name.strip()),
            ProductVariantModel.is_deleted.is_(False)
        )

        if exclude_id is not None:
            query = query.filter(
                ProductVariantModel.id != exclude_id
            )

        return query.first() is not None

    # ── Crear variante ──────────────────────────────────

    def create(
        self,
        product_id: UUID,
        name: str,
        price,
        orden_num: int = 1,
        stock=None,
        has_stock: bool = False
    ) -> ProductVariantEntity:

        model = ProductVariantModel(
            product_id=product_id,
            name=name.strip(),
            price=price,
            orden_num=orden_num,
            is_available=True,
            stock=stock,
            has_stock=has_stock
        )

        self._db.add(model)
        self._db.flush()
        self._db.refresh(model)

        return self._to_entity(model)

    # ── Actualizar variante ─────────────────────────────

    def update(
        self,
        variant_id: UUID,
        product_id: UUID,
        **fields
    ) -> Optional[ProductVariantEntity]:

        model = (
            self._db.query(ProductVariantModel)
            .filter(
                ProductVariantModel.id == variant_id,
                ProductVariantModel.product_id == product_id,
                ProductVariantModel.is_deleted.is_(False)
            )
            .first()
        )

        if not model:
            return None

        allowed_fields = {
            "name",
            "price",
            "orden_num",
            "is_available",
            "stock",
            "has_stock"
        }

        for key, value in fields.items():

            if key not in allowed_fields:
                continue

            if key == "name":
                value = value.strip()

            setattr(model, key, value)

        self._db.flush()
        self._db.refresh(model)

        return self._to_entity(model)

    # ── Eliminar lógicamente ────────────────────────────

    def delete(
        self,
        variant_id: UUID,
        product_id: UUID
    ) -> bool:

        model = (
            self._db.query(ProductVariantModel)
            .filter(
                ProductVariantModel.id == variant_id,
                ProductVariantModel.product_id == product_id,
                ProductVariantModel.is_deleted.is_(False)
            )
            .first()
        )

        if not model:
            return False

        model.is_deleted = True
        model.is_available = False

        self._db.flush()

        return True

    # ── Restaurar variante ──────────────────────────────

    def restore(
        self,
        variant_id: UUID,
        product_id: UUID
    ) -> Optional[ProductVariantEntity]:

        model = (
            self._db.query(ProductVariantModel)
            .filter(
                ProductVariantModel.id == variant_id,
                ProductVariantModel.product_id == product_id,
                ProductVariantModel.is_deleted.is_(True)
            )
            .first()
        )

        if not model:
            return None

        if self.name_exists(
            product_id=product_id,
            name=model.name
        ):
            raise ValueError(
                "Ya existe una variante activa con ese nombre"
            )

        model.is_deleted = False
        model.is_available = True

        self._db.flush()
        self._db.refresh(model)

        return self._to_entity(model)

    # ── Verificar si tiene variantes ────────────────────

    def has_any_by_product(
        self,
        product_id: UUID
    ) -> bool:

        return (
            self._db.query(ProductVariantModel.id)
            .filter(
                ProductVariantModel.product_id == product_id
            )
            .first()
            is not None
        )
