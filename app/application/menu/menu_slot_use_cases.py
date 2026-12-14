
from uuid import UUID

from fastapi import HTTPException

from app.interfaces.schemas.menu_schema import (
    SlotCreateRequest,
    SlotUpdateRequest,
    SlotResponse,
)

from app.infrastructure.repositories.menu_day_repository import (
    MenuDayRepository,
)

from app.infrastructure.repositories.menu_slot_repository import (
    MenuSlotRepository,
)

from app.infrastructure.repositories.product_repository import (
    ProductRepository,
)


def _slot_resp(e) -> SlotResponse:
    return SlotResponse(
        id=e.id,
        product_id=e.product_id,
        product_name=e.product_name,
        menu_price=e.menu_price,
        has_stock=e.has_stock,
        stock_start=e.stock_start,
        stock_current=e.stock_current,
        order_num=e.order_num,
        is_available=e.is_available,
    )


class AddSlotUseCase:

    def __init__(
        self,
        menu_day_repo: MenuDayRepository,
        slot_repo: MenuSlotRepository,
        product_repo: ProductRepository,
    ):
        self._menu_day_repo = menu_day_repo
        self._slot_repo = slot_repo
        self._product_repo = product_repo

    def execute(
        self,
        menu_day_id: UUID,
        data: SlotCreateRequest,
        branch_id: UUID,
    ) -> SlotResponse:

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
            or category.menu_role != "MAIN"
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "El producto debe pertenecer a una categoría "
                    "activa configurada como plato principal del menú"
                ),
            )

        if self._slot_repo.product_exists(
            menu_day_id,
            data.product_id,
        ):
            raise HTTPException(
                status_code=400,
                detail="Ese producto ya está en el menú de este día",
            )

        entity = self._slot_repo.add(
            menu_day_id=menu_day_id,
            product_id=data.product_id,
            menu_price=data.menu_price,
            has_stock=data.has_stock,
            stock_start=data.stock_start,
            order_num=data.order_num,
        )

        return _slot_resp(entity)


class UpdateSlotUseCase:

    def __init__(self, repo: MenuSlotRepository):
        self._repo = repo

    def execute(
        self,
        slot_id: UUID,
        data: SlotUpdateRequest,
        branch_id: UUID,
    ) -> SlotResponse:

        try:
            entity = self._repo.update(
                slot_id,
                branch_id,
                **data.model_dump(exclude_unset=True),
            )
        except ValueError as e:
            raise HTTPException(
                status_code=400,
                detail=str(e),
            )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Slot no encontrado",
            )

        return _slot_resp(entity)


class DeleteSlotUseCase:

    def __init__(self, repo: MenuSlotRepository):
        self._repo = repo

    def execute(
        self,
        slot_id: UUID,
        branch_id: UUID,
    ) -> dict:

        if not self._repo.delete(slot_id, branch_id):
            raise HTTPException(
                status_code=404,
                detail="Slot no encontrado",
            )

        return {"detail": "Slot eliminado"}
