
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import (
    Session,
    joinedload
)

from app.infrastructure.models.product_model import ProductModel
from app.infrastructure.models.category_model import CategoryModel
from app.infrastructure.models.product_type_model import ProductTypeModel

from app.domain.product.product_entity import ProductEntity
from app.domain.category.category_entity import CategoryEntity
from app.domain.productType.product_type_entity import ProductTypeEntity


def _to_entity(m: ProductModel) -> ProductEntity:

    # -----------------------------------------------
    # Categoría y tipo técnico
    # -----------------------------------------------

    if not m.category or not m.category.product_type:
        raise ValueError(
            "El producto no tiene una categoría o tipo de producto válido"
        )

    product_type = ProductTypeEntity(
        id=m.category.product_type.id,
        name=m.category.product_type.name,
        code=m.category.product_type.code,
        description=m.category.product_type.description
    )

    category = CategoryEntity(
        id=m.category.id,
        name=m.category.name,
        product_type=product_type,
        role_code=m.category.role_code,
        menu_role=m.category.menu_role,
        allow_addons=m.category.allow_addons,
        is_active=m.category.is_active
    )

    # -----------------------------------------------
    # Producto
    # -----------------------------------------------

    return ProductEntity(
        id=m.id,
        name=m.name,
        sale_price=m.sale_price,
        cost_price=m.cost_price,
        image_url=m.image_url,
        is_available=m.is_available,
        is_active=m.is_active,
        category=category
    )


class ProductRepository:

    def __init__(self, db: Session):
        self._db = db

    # -----------------------------------------------
    # Cargar relaciones
    # -----------------------------------------------

    def _with_relations(self, query):

        return query.options(
            joinedload(ProductModel.category)
            .joinedload(CategoryModel.product_type)
        )

    # -----------------------------------------------
    # Contar productos
    # -----------------------------------------------

    def count(
        self,
        branch_id: UUID,
        category_id: UUID | None = None,
        is_active: bool | None = None,
        is_available: bool | None = None
    ) -> int:

        q = self._db.query(ProductModel.id).filter(
            ProductModel.branch_id == branch_id,
            ProductModel.is_deleted.is_(False)
        )

        if category_id is not None:
            q = q.filter(
                ProductModel.category_id == category_id
            )

        if is_active is not None:
            q = q.filter(
                ProductModel.is_active.is_(is_active)
            )

        if is_available is not None:
            q = q.filter(
                ProductModel.is_available.is_(is_available)
            )

        return q.count()

    # -----------------------------------------------
    # Obtener todos los productos
    # -----------------------------------------------

    def get_all(
        self,
        branch_id: UUID,
        skip: int = 0,
        limit: int | None = None,
        category_id: UUID | None = None,
        is_active: bool | None = None,
        is_available: bool | None = None
    ) -> list[ProductEntity]:

        q = self._db.query(ProductModel).filter(
            ProductModel.branch_id == branch_id,
            ProductModel.is_deleted.is_(False)
        )

        if category_id is not None:
            q = q.filter(
                ProductModel.category_id == category_id
            )

        if is_active is not None:
            q = q.filter(
                ProductModel.is_active.is_(is_active)
            )

        if is_available is not None:
            q = q.filter(
                ProductModel.is_available.is_(is_available)
            )

        q = self._with_relations(q)
        q = q.order_by(ProductModel.name)

        if skip:
            q = q.offset(skip)

        if limit is not None:
            q = q.limit(limit)

        return [
            _to_entity(m)
            for m in q.all()
        ]

    # -----------------------------------------------
    # Obtener producto por ID
    # -----------------------------------------------

    def get_by_id(
        self,
        product_id: UUID,
        branch_id: UUID
    ) -> Optional[ProductEntity]:

        q = self._db.query(ProductModel).filter(
            ProductModel.id == product_id,
            ProductModel.branch_id == branch_id,
            ProductModel.is_deleted.is_(False)
        )

        q = self._with_relations(q)

        m = q.first()

        return _to_entity(m) if m else None

    # -----------------------------------------------
    # Verificar nombre existente
    # -----------------------------------------------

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
            q = q.filter(
                ProductModel.id != exclude_id
            )

        return q.first() is not None

    # -----------------------------------------------
    # Verificar categoría
    # -----------------------------------------------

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
                CategoryModel.is_deleted.is_(False),
                CategoryModel.is_active.is_(True)
            )
            .first()
            is not None
        )

    # -----------------------------------------------
    # Obtener tipo técnico mediante categoría
    # -----------------------------------------------

    def get_category_type_code(
        self,
        category_id: UUID,
        branch_id: UUID
    ) -> Optional[str]:

        return (
            self._db.query(ProductTypeModel.code)
            .join(
                CategoryModel,
                CategoryModel.type_id == ProductTypeModel.id
            )
            .filter(
                CategoryModel.id == category_id,
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False),
                CategoryModel.is_active.is_(True),
                ProductTypeModel.is_deleted.is_(False)
            )
            .scalar()
        )

    # -----------------------------------------------
    # Crear producto
    # -----------------------------------------------

    def create(
        self,
        name: str,
        category_id: UUID,
        branch_id: UUID,
        sale_price=None,
        cost_price=None,
        image_url: str | None = None
    ) -> ProductEntity:

        if not self.category_exists(category_id, branch_id):
            raise ValueError(
                "La categoría no existe o no está activa en esta sucursal"
            )

        m = ProductModel(
            name=name.strip(),
            sale_price=sale_price,
            cost_price=cost_price,
            image_url=image_url,
            category_id=category_id,
            branch_id=branch_id,
            is_available=True,
            is_active=True
        )

        self._db.add(m)
        self._db.flush()

        q = self._db.query(ProductModel).filter(
            ProductModel.id == m.id,
            ProductModel.branch_id == branch_id
        )

        m = self._with_relations(q).first()

        return _to_entity(m)

    # -----------------------------------------------
    # Actualizar producto
    # -----------------------------------------------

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
            "category_id",
            "is_available",
            "is_active"
        }

        # Campos que permiten recibir None explícitamente.
        nullable_fields = {
            "sale_price",
            "cost_price",
            "image_url"
        }

        # -------------------------------------------
        # Validar cambio de categoría
        # -------------------------------------------

        category_changed = False

        if "category_id" in fields:

            category_id = fields["category_id"]

            if category_id is None:
                raise ValueError(
                    "La categoría del producto es obligatoria"
                )

            if not self.category_exists(category_id, branch_id):
                raise ValueError(
                    "La categoría no existe o no está activa en esta sucursal"
                )

            category_changed = category_id != m.category_id

        # -------------------------------------------
        # Actualizar campos
        # -------------------------------------------

        for key, value in fields.items():

            if key not in allowed_fields:
                continue

            if value is None and key not in nullable_fields:
                raise ValueError(
                    f"El campo '{key}' no admite valores nulos"
                )

            if key == "name":

                value = value.strip()

                if not value:
                    raise ValueError(
                        "El nombre del producto es obligatorio"
                    )

            setattr(m, key, value)

        self._db.flush()

        # -------------------------------------------
        # Recargar relación si cambió la categoría
        # -------------------------------------------

        if category_changed:
            self._db.expire(m, ["category"])

        q = self._db.query(ProductModel).filter(
            ProductModel.id == product_id,
            ProductModel.branch_id == branch_id,
            ProductModel.is_deleted.is_(False)
        )

        # Fuerza la actualización de los datos y relaciones
        # existentes en la sesión de SQLAlchemy.
        m = self._with_relations(q).populate_existing().first()

        return _to_entity(m) if m else None

    # -----------------------------------------------
    # Eliminar producto (borrado lógico)
    # -----------------------------------------------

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

    # -----------------------------------------------
    # Verificar existencia
    # -----------------------------------------------

    def exists(
        self,
        product_id: UUID,
        branch_id: UUID
    ) -> bool:

        return (
            self._db.query(ProductModel.id)
            .filter(
                ProductModel.id == product_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False)
            )
            .first()
            is not None
        )
