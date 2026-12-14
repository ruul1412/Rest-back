
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status

from app.infrastructure.repositories.product_component_repository import (
    ProductComponentRepository
)

from app.infrastructure.repositories.product_repository import (
    ProductRepository
)


class ProductComponentUseCases:

    def __init__(
        self,
        component_repo: ProductComponentRepository,
        product_repo: ProductRepository
    ):
        self._component_repo = component_repo
        self._product_repo = product_repo

    # --------------------------------------------------
    # OBTENER PRODUCTO Y VALIDAR EXISTENCIA
    # --------------------------------------------------

    def _get_product(
        self,
        product_id: UUID,
        branch_id: UUID
    ):

        product = self._product_repo.get_by_id(
            product_id=product_id,
            branch_id=branch_id
        )

        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Producto no encontrado en esta sucursal"
            )

        if not product.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El producto no está activo"
            )

        if not product.category.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La categoría del producto no está activa"
            )

        return product

    # --------------------------------------------------
    # VALIDAR PRODUCTO PADRE
    # --------------------------------------------------

    def _validate_parent(
        self,
        parent_product_id: UUID,
        branch_id: UUID
    ):

        parent = self._get_product(
            parent_product_id,
            branch_id
        )

        if parent.category.product_type.code != "composite":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El producto padre debe ser de tipo compuesto"
            )

        return parent

    # --------------------------------------------------
    # VALIDAR COMPONENTE
    # --------------------------------------------------

   
    def _validate_component(
        self,
        parent_product_id: UUID,
        component_product_id: UUID,
        branch_id: UUID
    ):

        if parent_product_id == component_product_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Un producto no puede ser componente de sí mismo"
            )

        component = self._get_product(
            component_product_id,
            branch_id
        )

        if component.category.product_type.code != "simple":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Solo se permiten productos de tipo simple como componentes"
            )

        return component

    # --------------------------------------------------
    # VALIDAR CICLOS
    # --------------------------------------------------

    def _validate_no_cycle(
        self,
        parent_product_id: UUID,
        component_product_id: UUID,
        branch_id: UUID
    ):

        visited = set()

        def contains_parent(current_id: UUID) -> bool:

            if current_id == parent_product_id:
                return True

            if current_id in visited:
                return False

            visited.add(current_id)

            relations = self._component_repo.get_all_by_parent(
                parent_product_id=current_id,
                branch_id=branch_id
            )

            for relation in relations:

                if contains_parent(relation.component_product_id):
                    return True

            return False

        if contains_parent(component_product_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La relación generaría un ciclo entre productos"
            )

    # --------------------------------------------------
    # VALIDAR CANTIDAD
    # --------------------------------------------------

    def _validate_quantity(self, quantity: Decimal):

        if quantity is None or quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La cantidad debe ser mayor que cero"
            )

    # --------------------------------------------------
    # LISTAR COMPONENTES
    # --------------------------------------------------

    def list(
        self,
        parent_product_id: UUID,
        branch_id: UUID
    ):

        self._validate_parent(
            parent_product_id,
            branch_id
        )

        return self._component_repo.get_all_by_parent(
            parent_product_id=parent_product_id,
            branch_id=branch_id
        )

    # --------------------------------------------------
    # AGREGAR COMPONENTE
    # --------------------------------------------------

    def create(
        self,
        parent_product_id: UUID,
        component_product_id: UUID,
        branch_id: UUID,
        quantity: Decimal
    ):

        self._validate_parent(
            parent_product_id,
            branch_id
        )

        self._validate_component(
            parent_product_id,
            component_product_id,
            branch_id
        )

        self._validate_quantity(quantity)

        self._validate_no_cycle(
            parent_product_id,
            component_product_id,
            branch_id
        )

        existing = self._component_repo.get_by_products(
            parent_product_id=parent_product_id,
            component_product_id=component_product_id
        )

        if existing:

            if not existing.is_deleted:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Este componente ya está agregado al producto"
                )

            existing.is_deleted = False
            existing.quantity = quantity

            return existing

        return self._component_repo.create(
            parent_product_id=parent_product_id,
            component_product_id=component_product_id,
            quantity=quantity
        )

    # --------------------------------------------------
    # ACTUALIZAR CANTIDAD
    # --------------------------------------------------

    def update(
        self,
        component_id: UUID,
        parent_product_id: UUID,
        branch_id: UUID,
        quantity: Decimal
    ):

        self._validate_parent(
            parent_product_id,
            branch_id
        )

        self._validate_quantity(quantity)

        component = self._component_repo.update(
            component_id=component_id,
            parent_product_id=parent_product_id,
            quantity=quantity,
            branch_id=branch_id
        )

        if not component:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Componente no encontrado"
            )

        return component

    # --------------------------------------------------
    # ELIMINAR COMPONENTE
    # --------------------------------------------------

    def delete(
        self,
        component_id: UUID,
        parent_product_id: UUID,
        branch_id: UUID
    ):

        self._validate_parent(
            parent_product_id,
            branch_id
        )

        deleted = self._component_repo.delete(
            component_id=component_id,
            parent_product_id=parent_product_id,
            branch_id=branch_id
        )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Componente no encontrado"
            )

        return {
            "detail": "Componente eliminado correctamente"
        }

    # --------------------------------------------------
    # RESTAURAR COMPONENTE
    # --------------------------------------------------

    def restore(
        self,
        component_id: UUID,
        parent_product_id: UUID,
        branch_id: UUID
    ):

        self._validate_parent(
            parent_product_id,
            branch_id
        )

        component = self._component_repo.restore(
            component_id=component_id,
            parent_product_id=parent_product_id,
            branch_id=branch_id
        )

        if not component:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Componente eliminado no encontrado"
            )

        self._validate_component(
            parent_product_id,
            component.component_product_id,
            branch_id
        )

        self._validate_no_cycle(
            parent_product_id,
            component.component_product_id,
            branch_id
        )

        return component
