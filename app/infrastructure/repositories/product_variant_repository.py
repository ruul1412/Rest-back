
from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session

from app.infrastructure.models.product_variant_model import ProductVariantModel
from app.infrastructure.models.product_model import ProductModel
from app.infrastructure.models.product_type_model import ProductTypeModel

from app.domain.productVariant.variant_entity import ProductVariantEntity


class ProductVariantRepository:

    def __init__(self, db: Session):
        self._db = db

    # --------------------------------------------------
    # CONVERSION MODEL -> ENTITY
    # --------------------------------------------------

    def _to_entity(self, model: ProductVariantModel) -> ProductVariantEntity:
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

    # --------------------------------------------------
    # VALIDAR PRODUCTO Y TIPO
    # --------------------------------------------------

    def get_product_type_code(
        self,
        product_id: UUID,
        branch_id: UUID
    ) -> Optional[str]:

        result = (
            self._db.query(ProductTypeModel.code)
            .join(
                ProductModel,
                ProductModel.type_id == ProductTypeModel.id
            )
            .filter(
                ProductModel.id == product_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted == False,
                ProductTypeModel.is_deleted == False
            )
            .first()
        )

        return result[0] if result else None

    # --------------------------------------------------
    # LISTAR VARIANTES
    # --------------------------------------------------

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
                ProductVariantModel.is_deleted == False,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted == False
            )
            .order_by(ProductVariantModel.orden_num)
            .all()
        )

        return [self._to_entity(model) for model in models]

    # --------------------------------------------------
    # OBTENER VARIANTE
    # --------------------------------------------------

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
                ProductVariantModel.is_deleted == False,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted == False
            )
            .first()
        )

        return self._to_entity(model) if model else None

    # --------------------------------------------------
    # VALIDAR NOMBRE DUPLICADO
    # --------------------------------------------------

    def name_exists(
        self,
        product_id: UUID,
        name: str,
        exclude_id: Optional[UUID] = None
    ) -> bool:

        query = self._db.query(ProductVariantModel).filter(
            ProductVariantModel.product_id == product_id,
            ProductVariantModel.name.ilike(name.strip()),
            ProductVariantModel.is_deleted == False
        )

        if exclude_id:
            query = query.filter(ProductVariantModel.id != exclude_id)

        return query.first() is not None

    # --------------------------------------------------
    # CREAR VARIANTE
    # --------------------------------------------------

    def create(
        self,
        product_id: UUID,
        name: str,
        price,
        orden_num: int = 1,
        stock=None,
        has_stock=False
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

    # --------------------------------------------------
    # ACTUALIZAR VARIANTE
    # --------------------------------------------------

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
                ProductVariantModel.is_deleted == False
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

    # --------------------------------------------------
    # ELIMINAR LÓGICAMENTE
    # --------------------------------------------------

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
                ProductVariantModel.is_deleted == False
            )
            .first()
        )

        if not model:
            return False

        model.is_deleted = True
        model.is_available = False

        self._db.flush()

        return True

    # --------------------------------------------------
    # REACTIVAR VARIANTE
    # --------------------------------------------------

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
                ProductVariantModel.is_deleted == True
            )
            .first()
        )

        if not model:
            return None

        # Evitar que exista otra variante activa con el mismo nombre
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

    def has_any_by_product(self, product_id: UUID) -> bool:
        return (
            self._db.query(ProductVariantModel.id)
            .filter(
                ProductVariantModel.product_id == product_id
            )
            .first()
            is not None
        )