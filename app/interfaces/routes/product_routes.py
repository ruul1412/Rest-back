
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.interfaces.dependencies.auth_dependencies import get_current_auth_context

from app.infrastructure.repositories.product_repository import ProductRepository
from app.infrastructure.repositories.product_variant_repository import (
    ProductVariantRepository
)
from app.infrastructure.repositories.product_component_repository import (
    ProductComponentRepository
)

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


# --------------------------------------------------
# Sucursal autenticada
# --------------------------------------------------

def get_branch_id(context: dict) -> UUID:
    return context["payload"]["branch_id"]


# --------------------------------------------------
# Mapear entidad a respuesta
# --------------------------------------------------

def map_product_response(product) -> ProductResponse:

    return ProductResponse.model_validate({
        "id": product.id,
        "name": product.name,
        "sale_price": product.sale_price,
        "cost_price": product.cost_price,
        "image_url": product.image_url,
        "is_available": product.is_available,
        "is_active": product.is_active,
        "category": product.category
    })


# --------------------------------------------------
# Listar productos
# --------------------------------------------------

@router.get("")
def list_products(
    page: int = 1,
    page_size: int | None = None,
    category_id: UUID | None = None,
    is_active: bool | None = None,
    is_available: bool | None = None,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db)
):

    branch_id = get_branch_id(context)

    repo = ProductRepository(db)
    use_case = ListProductsUseCase(repo)

    result = use_case.execute(
        branch_id=branch_id,
        page=page,
        page_size=page_size,
        category_id=category_id,
        is_active=is_active,
        is_available=is_available
    )

    result["items"] = [
        map_product_response(product)
        for product in result["items"]
    ]

    return result


# --------------------------------------------------
# Obtener producto
# --------------------------------------------------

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

    result = use_case.execute(
        product_id=product_id,
        branch_id=branch_id
    )

    return map_product_response(result)


# --------------------------------------------------
# Crear producto
# --------------------------------------------------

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
        category_id=data.category_id,
        sale_price=data.sale_price,
        cost_price=data.cost_price,
        image_url=data.image_url
    )

    db.commit()

    return map_product_response(result)


# --------------------------------------------------
# Actualizar producto
# --------------------------------------------------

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

    product_repo = ProductRepository(db)
    variant_repo = ProductVariantRepository(db)
    component_repo = ProductComponentRepository(db)

    use_case = UpdateProductUseCase(
        product_repo,
        variant_repo,
        component_repo
    )

    update_data = data.model_dump(exclude_unset=True)

    result = use_case.execute(
        product_id=product_id,
        branch_id=branch_id,
        **update_data
    )

    db.commit()

    return map_product_response(result)


# --------------------------------------------------
# Eliminar producto
# --------------------------------------------------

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
