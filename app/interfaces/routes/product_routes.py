
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.interfaces.dependencies.auth_dependencies import get_current_auth_context

from app.infrastructure.repositories.product_repository import ProductRepository

from app.application.catalog.products.product_use_cases import (
    ListProductsUseCase,
    GetProductUseCase,
    CreateProductUseCase,
    UpdateProductUseCase,
    DeleteProductUseCase
)

from app.interfaces.schemas.product_schema import (
    ProductCreateRequest,
    ProductUpdateRequest,
    ProductResponse
)

router = APIRouter(
    prefix="/products",
    tags=["Products"]
)


def get_branch_id(context: dict) -> UUID:
    return context["payload"]["branch_id"]


@router.get("")
def list_products(
    page: int = 1,
    page_size: int | None = None,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db)
):
    branch_id = get_branch_id(context)

    repo = ProductRepository(db)

    use_case = ListProductsUseCase(repo)

    return use_case.execute(
        branch_id=branch_id,
        page=page,
        page_size=page_size
    )


@router.get(
    "/{product_id}",
    response_model=ProductResponse
)
def get_product(
    product_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db)
):
    branch_id = get_branch_id(context)

    repo = ProductRepository(db)

    use_case = GetProductUseCase(repo)

    return use_case.execute(
        product_id=product_id,
        branch_id=branch_id
    )


@router.post(
    "",
    response_model=ProductResponse,
    status_code=201
)
def create_product(
    data: ProductCreateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db)
):
    branch_id = get_branch_id(context)

    repo = ProductRepository(db)

    use_case = CreateProductUseCase(repo)

    result = use_case.execute(
        branch_id=branch_id,
        name=data.name,
        type_id=data.type_id,
        category_id=data.category_id,
        sale_price=data.sale_price,
        cost_price=data.cost_price,
        image_url=data.image_url
    )

    db.commit()

    return result


@router.put(
    "/{product_id}",
    response_model=ProductResponse
)
def update_product(
    product_id: UUID,
    data: ProductUpdateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db)
):
    branch_id = get_branch_id(context)

    repo = ProductRepository(db)

    use_case = UpdateProductUseCase(repo)

    result = use_case.execute(
        product_id=product_id,
        branch_id=branch_id,
        name=data.name,
        sale_price=data.sale_price,
        cost_price=data.cost_price,
        image_url=data.image_url,
        type_id=data.type_id,
        category_id=data.category_id,
        is_available=data.is_available,
        is_active=data.is_active
    )

    db.commit()

    return result


@router.delete("/{product_id}")
def delete_product(
    product_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db)
):
    branch_id = get_branch_id(context)

    repo = ProductRepository(db)

    use_case = DeleteProductUseCase(repo)

    result = use_case.execute(
        product_id=product_id,
        branch_id=branch_id
    )

    db.commit()

    return result
