from uuid import UUID

from fastapi import HTTPException

from app.infrastructure.repositories.product_role_repository import (
    ProductRoleRepository
)

from app.infrastructure.repositories.product_repository import (
    ProductRepository
)

from app.infrastructure.repositories.product_role_assignment_repository import (
    ProductRoleAssignmentRepository
)


class ListProductRolesUseCase:

    def __init__(self, repo: ProductRoleRepository):
        self._repo = repo

    def execute(self):

        return self._repo.get_all()


class GetProductRoleUseCase:

    def __init__(self, repo: ProductRoleRepository):
        self._repo = repo

    def execute(
        self,
        role_id: UUID
    ):

        role = self._repo.get_by_id(role_id)

        if not role:
            raise HTTPException(
                status_code=404,
                detail="Rol de producto no encontrado"
            )

        return role

class GetProductRolesUseCase:

    def __init__(
        self,
        product_repo: ProductRepository,
        assignment_repo: ProductRoleAssignmentRepository
    ):
        self._product_repo = product_repo
        self._assignment_repo = assignment_repo

    def execute(
        self,
        product_id: UUID,
        branch_id: UUID
    ):

        if not self._product_repo.exists(product_id, branch_id):
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado"
            )

        return self._assignment_repo.get_roles_by_product(product_id)

    
class SyncProductRolesUseCase:

    def __init__(
        self,
        product_repo: ProductRepository,
        role_repo: ProductRoleRepository,
        assignment_repo: ProductRoleAssignmentRepository
    ):
        self._product_repo = product_repo
        self._role_repo = role_repo
        self._assignment_repo = assignment_repo

    def execute(
        self,
        product_id: UUID,
        branch_id: UUID,
        role_codes: list[str] | None
    ):

        # 1. Verificar que el producto exista en la sucursal
        if not self._product_repo.exists(product_id, branch_id):
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado"
            )

        # 2. Normalizar los códigos recibidos
        normalized_codes = []

        for code in role_codes or []:

            if not isinstance(code, str) or not code.strip():
                raise HTTPException(
                    status_code=400,
                    detail="Código de rol inválido"
                )

            normalized_codes.append(code.strip().upper())

        # Eliminar códigos repetidos conservando el orden
        role_codes = list(dict.fromkeys(normalized_codes))

        # 3. Obtener roles disponibles
        available_roles = self._role_repo.get_all()

        roles_by_code = {
            role.code: role
            for role in available_roles
        }

        # 4. Validar que todos los códigos existan
        invalid_codes = [
            code
            for code in role_codes
            if code not in roles_by_code
        ]

        if invalid_codes:
            raise HTTPException(
                status_code=400,
                detail=f"Roles no válidos: {', '.join(invalid_codes)}"
            )

        # 5. Obtener todas las asignaciones del producto,
        # incluidas las eliminadas lógicamente
        current_assignments = (
            self._assignment_repo.get_all_by_product(product_id)
        )

        assignments_by_role = {
            assignment.role_id: assignment
            for assignment in current_assignments
        }

        # 6. Obtener los IDs de los roles seleccionados
        selected_role_ids = {
            roles_by_code[code].id
            for code in role_codes
        }

        # 7. Crear o restaurar asignaciones seleccionadas
        for role_id in selected_role_ids:

            assignment = assignments_by_role.get(role_id)

            if assignment:

                if assignment.is_deleted:
                    self._assignment_repo.restore(assignment)

            else:
                self._assignment_repo.create(
                    product_id=product_id,
                    role_id=role_id
                )

        # 8. Desactivar asignaciones que ya no fueron seleccionadas
        for assignment in current_assignments:

            if (
                not assignment.is_deleted
                and assignment.role_id not in selected_role_ids
            ):
                self._assignment_repo.soft_delete(assignment)

        return True
