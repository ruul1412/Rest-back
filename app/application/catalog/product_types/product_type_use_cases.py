
from uuid import UUID

from fastapi import HTTPException

from app.infrastructure.repositories.product_type_repository import (
    ProductTypeRepository
)


class ListProductTypesUseCase:

    def __init__(self, repo: ProductTypeRepository):
        self._repo = repo

    def execute(self):

        return self._repo.get_all()


class GetProductTypeUseCase:

    def __init__(self, repo: ProductTypeRepository):
        self._repo = repo

    def execute(
        self,
        type_id: UUID
    ):

        product_type = self._repo.get_by_id(type_id)

        if not product_type:
            raise HTTPException(
                status_code=404,
                detail="Tipo de producto no encontrado"
            )

        return product_type

class GetProductTypeByCodeUseCase:

    def __init__(self, repo: ProductTypeRepository):
        self._repo = repo

    def execute(self, code: str):

        product_type = self._repo.get_by_code(code)

        if not product_type:
            raise HTTPException(
                status_code=404,
                detail="Tipo de producto no encontrado"
            )

        return product_type