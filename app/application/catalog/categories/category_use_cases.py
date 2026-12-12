
from uuid import UUID

from fastapi import HTTPException

from app.infrastructure.repositories.category_repository import CategoryRepository
from app.core.pagination import (
    normalize_pagination,
    build_paginated_response
)


class ListCategoriesUseCase:

    def __init__(self, repo: CategoryRepository):
        self._repo = repo

    def execute(
        self,
        branch_id: UUID,
        page: int = 1,
        page_size: int | None = None
    ) -> dict:

        page, page_size, skip = normalize_pagination(
            page,
            page_size
        )

        items = self._repo.get_all(
            branch_id=branch_id,
            skip=skip,
            limit=page_size
        )

        total = self._repo.count(branch_id)

        return build_paginated_response(
            items,
            total,
            page,
            page_size
        )


class GetCategoryUseCase:

    def __init__(self, repo: CategoryRepository):
        self._repo = repo

    def execute(
        self,
        category_id: UUID,
        branch_id: UUID
    ):

        category = self._repo.get_by_id(
            category_id,
            branch_id
        )

        if not category:
            raise HTTPException(
                status_code=404,
                detail="Categoría no encontrada"
            )

        return category


class CreateCategoryUseCase:

    def __init__(self, repo: CategoryRepository):
        self._repo = repo

    def execute(
        self,
        branch_id: UUID,
        name: str,
        allow_addons: bool = True
    ):

        name = name.strip()

        if not name:
            raise HTTPException(
                status_code=400,
                detail="El nombre de la categoría es obligatorio"
            )

        if self._repo.name_exists(name, branch_id):
            raise HTTPException(
                status_code=400,
                detail="Ya existe una categoría con ese nombre"
            )

        return self._repo.create(
            name=name,
            branch_id=branch_id,
            allow_addons=allow_addons
        )


class UpdateCategoryUseCase:

    def __init__(self, repo: CategoryRepository):
        self._repo = repo

    def execute(
        self,
        category_id: UUID,
        branch_id: UUID,
        name: str | None = None,
        allow_addons: bool | None = None
    ):

        category = self._repo.get_by_id(
            category_id,
            branch_id
        )

        if not category:
            raise HTTPException(
                status_code=404,
                detail="Categoría no encontrada"
            )

        if name is not None:

            name = name.strip()

            if not name:
                raise HTTPException(
                    status_code=400,
                    detail="El nombre de la categoría es obligatorio"
                )

            if self._repo.name_exists(
                name,
                branch_id,
                exclude_id=category_id
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Ya existe otra categoría con ese nombre"
                )

        return self._repo.update(
            category_id=category_id,
            branch_id=branch_id,
            name=name,
            allow_addons=allow_addons
        )


class ChangeCategoryStatusUseCase:

    def __init__(self, repo: CategoryRepository):
        self._repo = repo

    def execute(
        self,
        category_id: UUID,
        branch_id: UUID,
        is_active: bool
    ):

        category = self._repo.change_status(
            category_id=category_id,
            branch_id=branch_id,
            is_active=is_active
        )

        if not category:
            raise HTTPException(
                status_code=404,
                detail="Categoría no encontrada"
            )

        return category
