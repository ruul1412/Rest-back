
from uuid import UUID

from fastapi import HTTPException

from app.interfaces.schemas.menu_schema import (
    EntryCreateRequest,
    EntryUpdateRequest,
    EntryResponse,
)

from app.infrastructure.repositories.menu_day_repository import (
    MenuDayRepository,
)

from app.infrastructure.repositories.menu_entry_repository import (
    MenuEntryRepository,
)

from app.infrastructure.repositories.product_repository import (
    ProductRepository,
)


def _entry_resp(e) -> EntryResponse:
    return EntryResponse(
        id=e.id,
        product_id=e.product_id,
        product_name=e.product_name,
        order_num=e.order_num,
        is_active=e.is_active,
    )


class AddEntryUseCase:

    def __init__(
        self,
        menu_day_repo: MenuDayRepository,
        entry_repo: MenuEntryRepository,
        product_repo: ProductRepository,
    ):
        self._menu_day_repo = menu_day_repo
        self._entry_repo = entry_repo
        self._product_repo = product_repo

    def execute(
        self,
        menu_day_id: UUID,
        data: EntryCreateRequest,
        branch_id: UUID,
    ) -> EntryResponse:

        menu = self._menu_day_repo.get_by_id(
            menu_day_id,
            branch_id,
        )

        if not menu:
            raise HTTPException(
                status_code=404,
                detail="Menú no encontrado",
            )

        product = self._product_repo.get_by_id(
            data.product_id,
            branch_id,
        )

        if (
            not product
            or not product.is_active
            or not product.is_available
        ):
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado o inactivo",
            )

        category = product.category

        if (
            not category
            or not category.is_active
            or category.role_code != "PRODUCT"
            or category.menu_role != "ENTRY"
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "El producto debe pertenecer a una categoría "
                    "activa configurada como entrada del menú"
                ),
            )

        if self._entry_repo.product_exists(
            menu_day_id,
            data.product_id,
        ):
            raise HTTPException(
                status_code=400,
                detail="Esa entrada ya está en el menú de este día",
            )

        entity = self._entry_repo.add(
            menu_day_id=menu_day_id,
            product_id=data.product_id,
            order_num=data.order_num,
        )

        return _entry_resp(entity)


class UpdateEntryUseCase:

    def __init__(self, repo: MenuEntryRepository):
        self._repo = repo

    def execute(
        self,
        entry_id: UUID,
        data: EntryUpdateRequest,
        branch_id: UUID,
    ) -> EntryResponse:

        entity = self._repo.update(
            entry_id,
            branch_id,
            **data.model_dump(exclude_unset=True),
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Entrada no encontrada",
            )

        return _entry_resp(entity)


class DeleteEntryUseCase:

    def __init__(self, repo: MenuEntryRepository):
        self._repo = repo

    def execute(
        self,
        entry_id: UUID,
        branch_id: UUID,
    ) -> dict:

        if not self._repo.delete(entry_id, branch_id):
            raise HTTPException(
                status_code=404,
                detail="Entrada no encontrada",
            )

        return {"detail": "Entrada eliminada"}
