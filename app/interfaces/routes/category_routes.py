
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db

from app.interfaces.schemas.category_schema import (
    CategoryCreateRequest,
    CategoryUpdateRequest,
    CategoryStatusRequest,
    CategoryResponse,
)

from app.interfaces.dependencies.auth_dependencies import (
    require_roles,
    get_current_auth_context,
)

from app.infrastructure.repositories.category_repository import (
    CategoryRepository,
)

from app.infrastructure.repositories.product_type_repository import (
    ProductTypeRepository,
)

from app.application.catalog.categories.category_use_cases import (
    ListCategoriesUseCase,
    GetCategoryUseCase,
    CreateCategoryUseCase,
    UpdateCategoryUseCase,
    ChangeCategoryStatusUseCase,
)


router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
)


_admin = Depends(require_roles(["admin"]))

_all_staff = Depends(
    require_roles([
        "admin",
        "mesero",
        "cajero",
        "cocina",
        "bartender",
    ])
)


def get_branch_id(context: dict) -> UUID:
    return context["payload"]["branch_id"]


@router.get(
    "",
    dependencies=[_all_staff],
)
def list_categories(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(
        default=settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
    ),
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)
    repo = CategoryRepository(db)

    return ListCategoriesUseCase(repo).execute(
        branch_id=branch_id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{category_id}",
    response_model=CategoryResponse,
    dependencies=[_all_staff],
)
def get_category(
    category_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)
    repo = CategoryRepository(db)

    return GetCategoryUseCase(repo).execute(
        category_id=category_id,
        branch_id=branch_id,
    )


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=201,
    dependencies=[_admin],
)
def create_category(
    data: CategoryCreateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    repo = CategoryRepository(db)
    type_repo = ProductTypeRepository(db)

    result = CreateCategoryUseCase(
        repo,
        type_repo
    ).execute(
        branch_id=branch_id,
        name=data.name,
        type_id=data.type_id,
        role_code=data.role_code,
        menu_role=data.menu_role,
        allow_addons=data.allow_addons,
    )

    db.commit()
    return result


@router.put(
    "/{category_id}",
    response_model=CategoryResponse,
    dependencies=[_admin],
)
def update_category(
    category_id: UUID,
    data: CategoryUpdateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    repo = CategoryRepository(db)
    type_repo = ProductTypeRepository(db)

    result = UpdateCategoryUseCase(
        repo,
        type_repo
    ).execute(
        category_id=category_id,
        branch_id=branch_id,
        name=data.name,
        type_id=data.type_id,
        role_code=data.role_code,
        menu_role=data.menu_role,
        allow_addons=data.allow_addons,
    )

    db.commit()
    return result


@router.patch(
    "/{category_id}/status",
    response_model=CategoryResponse,
    dependencies=[_admin],
)
def change_category_status(
    category_id: UUID,
    data: CategoryStatusRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)
    repo = CategoryRepository(db)

    result = ChangeCategoryStatusUseCase(repo).execute(
        category_id=category_id,
        branch_id=branch_id,
        is_active=data.is_active,
    )

    db.commit()
    return result
