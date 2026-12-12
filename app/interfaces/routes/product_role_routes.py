
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.interfaces.dependencies.auth_dependencies import (
    get_current_auth_context
)

from app.infrastructure.repositories.product_role_repository import (
    ProductRoleRepository
)

from app.application.catalog.product_roles.product_role_use_cases import (
    ListProductRolesUseCase,
    GetProductRoleUseCase
)

from app.interfaces.schemas.product_role_schema import (
    ProductRoleResponse
)


router = APIRouter(
    prefix="/product-roles",
    tags=["Product Roles"]
)


@router.get(
    "",
    response_model=list[ProductRoleResponse]
)
def list_product_roles(
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db)
):
    repo = ProductRoleRepository(db)

    use_case = ListProductRolesUseCase(repo)

    return use_case.execute()


@router.get(
    "/{role_id}",
    response_model=ProductRoleResponse
)
def get_product_role(
    role_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db)
):
    repo = ProductRoleRepository(db)

    use_case = GetProductRoleUseCase(repo)

    return use_case.execute(role_id)
