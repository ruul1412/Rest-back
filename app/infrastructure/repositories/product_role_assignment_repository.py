
from uuid import UUID

from sqlalchemy.orm import Session
from app.infrastructure.models.product_role_model import ProductRoleModel
from app.infrastructure.models.product_role_assignment_model import (
    ProductRoleAssignmentModel
)


class ProductRoleAssignmentRepository:

    def __init__(self, db: Session):
        self._db = db

    # Asignaciones activas de un producto
    def get_by_product(
        self,
        product_id: UUID
    ) -> list[ProductRoleAssignmentModel]:

        return (
            self._db.query(ProductRoleAssignmentModel)
            .filter(
                ProductRoleAssignmentModel.product_id == product_id,
                ProductRoleAssignmentModel.is_deleted.is_(False)
            )
            .all()
        )

    # Todas las asignaciones, incluidas las eliminadas
    def get_all_by_product(
        self,
        product_id: UUID
    ) -> list[ProductRoleAssignmentModel]:

        return (
            self._db.query(ProductRoleAssignmentModel)
            .filter(
                ProductRoleAssignmentModel.product_id == product_id
            )
            .all()
        )

    # Buscar una asignación específica, activa o eliminada
    def get_by_product_and_role(
        self,
        product_id: UUID,
        role_id: UUID
    ) -> ProductRoleAssignmentModel | None:

        return (
            self._db.query(ProductRoleAssignmentModel)
            .filter(
                ProductRoleAssignmentModel.product_id == product_id,
                ProductRoleAssignmentModel.role_id == role_id
            )
            .first()
        )

    def create(
        self,
        product_id: UUID,
        role_id: UUID
    ) -> ProductRoleAssignmentModel:

        assignment = ProductRoleAssignmentModel(
            product_id=product_id,
            role_id=role_id
        )

        self._db.add(assignment)
        self._db.flush()
        self._db.refresh(assignment)

        return assignment

    def restore(
        self,
        assignment: ProductRoleAssignmentModel
    ) -> ProductRoleAssignmentModel:

        assignment.is_deleted = False

        self._db.flush()
        self._db.refresh(assignment)

        return assignment

    def soft_delete(
        self,
        assignment: ProductRoleAssignmentModel
    ) -> ProductRoleAssignmentModel:

        assignment.is_deleted = True

        self._db.flush()
        self._db.refresh(assignment)

        return assignment

    def get_roles_by_product(
        self,
        product_id: UUID
    ) -> list[ProductRoleModel]:

        return (
            self._db.query(ProductRoleModel)
            .join(
                ProductRoleAssignmentModel,
                ProductRoleAssignmentModel.role_id == ProductRoleModel.id
            )
            .filter(
                ProductRoleAssignmentModel.product_id == product_id,
                ProductRoleAssignmentModel.is_deleted.is_(False),
                ProductRoleModel.is_deleted.is_(False)
            )
            .order_by(ProductRoleModel.name)
            .all()
        )

