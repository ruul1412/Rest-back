
from uuid import UUID
from decimal import Decimal

from sqlalchemy.orm import Session, aliased

from app.infrastructure.models.product_component_model import (
    ProductComponentModel
)

from app.infrastructure.models.product_model import (
    ProductModel
)


class ProductComponentRepository:

    def __init__(self, db: Session):
        self._db = db

    # --------------------------------------------------
    # VALIDAR PRODUCTOS DE LA SUCURSAL
    # --------------------------------------------------

    def products_belong_to_branch(
        self,
        parent_product_id: UUID,
        component_product_id: UUID,
        branch_id: UUID
    ) -> bool:

        products = (
            self._db.query(ProductModel.id)
            .filter(
                ProductModel.id.in_([
                    parent_product_id,
                    component_product_id
                ]),
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False)
            )
            .all()
        )

        return len(products) == (
            1 if parent_product_id == component_product_id else 2
        )

    # --------------------------------------------------
    # LISTAR COMPONENTES DE UN PRODUCTO COMPUESTO
    # --------------------------------------------------

    def get_all_by_parent(
        self,
        parent_product_id: UUID,
        branch_id: UUID
    ) -> list[ProductComponentModel]:

        ComponentProduct = aliased(ProductModel)

        return (
            self._db.query(ProductComponentModel)
            .join(
                ProductModel,
                ProductModel.id == ProductComponentModel.parent_product_id
            )
            .join(
                ComponentProduct,
                ComponentProduct.id ==
                ProductComponentModel.component_product_id
            )
            .filter(
                ProductComponentModel.parent_product_id == parent_product_id,
                ProductModel.branch_id == branch_id,
                ComponentProduct.branch_id == branch_id,
                ProductModel.is_deleted.is_(False),
                ComponentProduct.is_deleted.is_(False),
                ProductComponentModel.is_deleted.is_(False)
            )
            .all()
        )

    # --------------------------------------------------
    # LISTAR PRODUCTOS DONDE SE UTILIZA UN COMPONENTE
    # --------------------------------------------------

    def get_all_by_component(
        self,
        component_product_id: UUID,
        branch_id: UUID
    ) -> list[ProductComponentModel]:

        ParentProduct = aliased(ProductModel)

        return (
            self._db.query(ProductComponentModel)
            .join(
                ParentProduct,
                ParentProduct.id ==
                ProductComponentModel.parent_product_id
            )
            .join(
                ProductModel,
                ProductModel.id ==
                ProductComponentModel.component_product_id
            )
            .filter(
                ProductComponentModel.component_product_id == component_product_id,
                ParentProduct.branch_id == branch_id,
                ProductModel.branch_id == branch_id,
                ParentProduct.is_deleted.is_(False),
                ProductModel.is_deleted.is_(False),
                ProductComponentModel.is_deleted.is_(False)
            )
            .all()
        )

    # --------------------------------------------------
    # OBTENER RELACIÓN POR ID
    # --------------------------------------------------

    
    def get_by_id(
        self,
        component_id: UUID,
        parent_product_id: UUID,
        branch_id: UUID
    ) -> ProductComponentModel | None:

        ComponentProduct = aliased(ProductModel)

        return (
            self._db.query(ProductComponentModel)
            .join(
                ProductModel,
                ProductModel.id == ProductComponentModel.parent_product_id
            )
            .join(
                ComponentProduct,
                ComponentProduct.id ==
                ProductComponentModel.component_product_id
            )
            .filter(
                ProductComponentModel.id == component_id,
                ProductComponentModel.parent_product_id == parent_product_id,
                ProductModel.branch_id == branch_id,
                ComponentProduct.branch_id == branch_id,
                ProductModel.is_deleted.is_(False),
                ComponentProduct.is_deleted.is_(False),
                ProductComponentModel.is_deleted.is_(False)
            )
            .first()
        )

    # --------------------------------------------------
    # BUSCAR RELACIÓN EXISTENTE (INCLUYE ELIMINADAS)
    # --------------------------------------------------

    def get_by_products(
        self,
        parent_product_id: UUID,
        component_product_id: UUID
    ) -> ProductComponentModel | None:

        return (
            self._db.query(ProductComponentModel)
            .filter(
                ProductComponentModel.parent_product_id == parent_product_id,
                ProductComponentModel.component_product_id == component_product_id
            )
            .first()
        )

    # --------------------------------------------------
    # CREAR COMPONENTE
    # --------------------------------------------------

    def create(
        self,
        parent_product_id: UUID,
        component_product_id: UUID,
        quantity: Decimal
    ) -> ProductComponentModel:

        component = ProductComponentModel(
            parent_product_id=parent_product_id,
            component_product_id=component_product_id,
            quantity=quantity
        )

        self._db.add(component)
        self._db.flush()
        self._db.refresh(component)

        return component

    # --------------------------------------------------
    # ACTUALIZAR CANTIDAD
    # --------------------------------------------------

    def update(
        self,
        component_id: UUID,
        parent_product_id: UUID,
        quantity: Decimal,
        branch_id: UUID
    ) -> ProductComponentModel | None:

        component = self.get_by_id(
            component_id=component_id,
            parent_product_id=parent_product_id,
            branch_id=branch_id
        )

        if not component:
            return None

        component.quantity = quantity

        self._db.flush()
        self._db.refresh(component)

        return component

    # --------------------------------------------------
    # ELIMINAR LÓGICAMENTE
    # --------------------------------------------------

    def delete(
        self,
        component_id: UUID,
        parent_product_id: UUID,
        branch_id: UUID
    ) -> bool:

        component = self.get_by_id(
            component_id=component_id,
            parent_product_id=parent_product_id,
            branch_id=branch_id
        )

        if not component:
            return False

        component.is_deleted = True

        self._db.flush()

        return True

    # --------------------------------------------------
    # RESTAURAR
    # --------------------------------------------------

    
    def restore(
        self,
        component_id: UUID,
        parent_product_id: UUID,
        branch_id: UUID
    ) -> ProductComponentModel | None:

        ComponentProduct = aliased(ProductModel)

        component = (
            self._db.query(ProductComponentModel)
            .join(
                ProductModel,
                ProductModel.id == ProductComponentModel.parent_product_id
            )
            .join(
                ComponentProduct,
                ComponentProduct.id ==
                ProductComponentModel.component_product_id
            )
            .filter(
                ProductComponentModel.id == component_id,
                ProductComponentModel.parent_product_id == parent_product_id,
                ProductComponentModel.is_deleted.is_(True),
                ProductModel.branch_id == branch_id,
                ComponentProduct.branch_id == branch_id,
                ProductModel.is_deleted.is_(False),
                ComponentProduct.is_deleted.is_(False)
            )
            .first()
        )

        if not component:
            return None

        component.is_deleted = False

        self._db.flush()
        self._db.refresh(component)

        return component

    # --------------------------------------------------
    # VERIFICAR HISTORIAL DEL PRODUCTO PADRE
    # --------------------------------------------------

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

    # --------------------------------------------------
    # VERIFICAR HISTORIAL DE USO COMO COMPONENTE
    # --------------------------------------------------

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
