
from uuid import UUID

from fastapi import HTTPException

from app.infrastructure.repositories.category_repository import (
    CategoryRepository
)
from app.infrastructure.repositories.product_type_repository import (
    ProductTypeRepository
)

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

    def __init__(
        self,
        repo: CategoryRepository,
        type_repo: ProductTypeRepository
    ):
        self._repo = repo
        self._type_repo = type_repo

    def execute(
        self,
        branch_id: UUID,
        name: str,
        type_id: UUID,
        role_code: str = "PRODUCT",
        menu_role: str = "NONE",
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

        product_type = self._type_repo.get_by_id(type_id)

        if not product_type:
            raise HTTPException(
                status_code=400,
                detail="El tipo de producto seleccionado no existe"
            )

        valid_roles = {"PRODUCT", "ADD_ON"}
        valid_menu_roles = {"NONE", "MAIN", "ENTRY"}

        if role_code not in valid_roles:
            raise HTTPException(
                status_code=400,
                detail="El rol de categoría no es válido"
            )

        if menu_role not in valid_menu_roles:
            raise HTTPException(
                status_code=400,
                detail="El rol de menú no es válido"
            )

        if role_code == "ADD_ON" and menu_role != "NONE":
            raise HTTPException(
                status_code=400,
                detail="Una categoría de adicionales no puede participar en el menú"
            )

        if role_code == "ADD_ON" and allow_addons:
            raise HTTPException(
                status_code=400,
                detail="Una categoría de adicionales no puede recibir adicionales"
            )

        return self._repo.create(
            name=name,
            branch_id=branch_id,
            type_id=type_id,
            role_code=role_code,
            menu_role=menu_role,
            allow_addons=allow_addons
        )


class UpdateCategoryUseCase:

    def __init__(
        self,
        repo: CategoryRepository,
        type_repo: ProductTypeRepository
    ):
        self._repo = repo
        self._type_repo = type_repo

    def execute(
        self,
        category_id: UUID,
        branch_id: UUID,
        name: str | None = None,
        type_id: UUID | None = None,
        role_code: str | None = None,
        menu_role: str | None = None,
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

        # Obtener los valores finales de la configuración.
        new_type_id = (
            type_id
            if type_id is not None
            else category.product_type.id
        )

        new_role_code = (
            role_code
            if role_code is not None
            else category.role_code
        )

        new_menu_role = (
            menu_role
            if menu_role is not None
            else category.menu_role
        )

        new_allow_addons = (
            allow_addons
            if allow_addons is not None
            else category.allow_addons
        )

        product_type = self._type_repo.get_by_id(new_type_id)

        if not product_type:
            raise HTTPException(
                status_code=400,
                detail="El tipo de producto seleccionado no existe"
            )

        valid_roles = {"PRODUCT", "ADD_ON"}
        valid_menu_roles = {"NONE", "MAIN", "ENTRY"}

        if new_role_code not in valid_roles:
            raise HTTPException(
                status_code=400,
                detail="El rol de categoría no es válido"
            )

        if new_menu_role not in valid_menu_roles:
            raise HTTPException(
                status_code=400,
                detail="El rol de menú no es válido"
            )

        if new_role_code == "ADD_ON" and new_menu_role != "NONE":
            raise HTTPException(
                status_code=400,
                detail="Una categoría de adicionales no puede participar en el menú"
            )

        if new_role_code == "ADD_ON" and new_allow_addons:
            raise HTTPException(
                status_code=400,
                detail="Una categoría de adicionales no puede recibir adicionales"
            )

        return self._repo.update(
            category_id=category_id,
            branch_id=branch_id,
            name=name,
            type_id=type_id,
            role_code=role_code,
            menu_role=menu_role,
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
