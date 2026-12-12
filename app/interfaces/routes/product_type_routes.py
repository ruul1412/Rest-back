
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.infrastructure.repositories.product_type_repository import (
    ProductTypeRepository
)

from app.application.catalog.product_types.product_type_use_cases import (
    ListProductTypesUseCase,
    GetProductTypeUseCase,
    GetProductTypeByCodeUseCase
)

from app.interfaces.schemas.product_type_schema import (
    ProductTypeResponse
)


router = APIRouter(
    prefix="/product-types",
    tags=["Product Types"]
)


@router.get(
    "",
    response_model=list[ProductTypeResponse]
)
def list_product_types(
    db: Session = Depends(get_db)
):
    repo = ProductTypeRepository(db)

    use_case = ListProductTypesUseCase(repo)

    return use_case.execute()


@router.get(
    "/{type_id}",
    response_model=ProductTypeResponse
)
def get_product_type(
    type_id: UUID,
    db: Session = Depends(get_db)
):
    repo = ProductTypeRepository(db)

    use_case = GetProductTypeUseCase(repo)

    return use_case.execute(type_id)

@router.get(
    "/code/{code}",
    response_model=ProductTypeResponse
)
def get_product_type_by_code(
    code: str,
    db: Session = Depends(get_db)
):
    repo = ProductTypeRepository(db)

    use_case = GetProductTypeByCodeUseCase(repo)

    return use_case.execute(code)