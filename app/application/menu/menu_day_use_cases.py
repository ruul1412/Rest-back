
from uuid import UUID

from fastapi import HTTPException

from app.interfaces.schemas.menu_schema import (
    MenuDayCreateRequest,
    MenuDayUpdateRequest,
    MenuDayResponse,
    SlotResponse,
    EntryResponse,
)

from app.infrastructure.repositories.menu_day_repository import (
    MenuDayRepository,
)

from app.core.pagination import (
    build_paginated_response,
    normalize_pagination,
)


# ── Helpers ───────────────────────────────────────────────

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


def _entry_resp(e) -> EntryResponse:
    return EntryResponse(
        id=e.id,
        product_id=e.product_id,
        product_name=e.product_name,
        order_num=e.order_num,
        is_active=e.is_active,
    )


def _menu_resp(e) -> MenuDayResponse:
    return MenuDayResponse(
        id=e.id,
        date=e.date,
        is_active=e.is_active,
        notes=e.notes,
        slots=[_slot_resp(s) for s in e.slots],
        entries=[_entry_resp(en) for en in e.entries],
    )


# ── MenuDay Use Cases ─────────────────────────────────────

class ListMenuDaysUseCase:

    def __init__(self, repo: MenuDayRepository):
        self._repo = repo

    def execute(
        self,
        branch_id: UUID,
        page: int = 1,
        page_size: int | None = None,
    ) -> dict:

        page, page_size, skip = normalize_pagination(page, page_size)

        entities = self._repo.get_all(
            branch_id=branch_id,
            skip=skip,
            limit=page_size,
        )

        total = self._repo.count(branch_id=branch_id)

        items = [_menu_resp(e) for e in entities]

        return build_paginated_response(
            items,
            total,
            page,
            page_size,
        )


class GetMenuDayUseCase:

    def __init__(self, repo: MenuDayRepository):
        self._repo = repo

    def execute(
        self,
        menu_day_id: UUID,
        branch_id: UUID,
    ) -> MenuDayResponse:

        entity = self._repo.get_by_id(menu_day_id, branch_id)

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Menú no encontrado",
            )

        return _menu_resp(entity)


class GetTodayMenuUseCase:

    def __init__(self, repo: MenuDayRepository):
        self._repo = repo

    def execute(self, branch_id: UUID) -> MenuDayResponse:

        entity = self._repo.get_today(branch_id)

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="No hay menú configurado para hoy",
            )

        return _menu_resp(entity)


class CreateMenuDayUseCase:

    def __init__(self, repo: MenuDayRepository):
        self._repo = repo

    def execute(
        self,
        data: MenuDayCreateRequest,
        branch_id: UUID,
    ) -> MenuDayResponse:

        if self._repo.date_exists(data.date, branch_id):
            raise HTTPException(
                status_code=400,
                detail=f"Ya existe un menú para el {data.date}",
            )

        entity = self._repo.create(
            branch_id=branch_id,
            target_date=data.date,
            notes=data.notes,
        )

        return _menu_resp(entity)


class UpdateMenuDayUseCase:

    def __init__(self, repo: MenuDayRepository):
        self._repo = repo

    def execute(
        self,
        menu_day_id: UUID,
        data: MenuDayUpdateRequest,
        branch_id: UUID,
    ) -> MenuDayResponse:

        entity = self._repo.update(
            menu_day_id,
            branch_id,
            **data.model_dump(exclude_unset=True),
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Menú no encontrado",
            )

        return _menu_resp(entity)


class DeleteMenuDayUseCase:

    def __init__(self, repo: MenuDayRepository):
        self._repo = repo

    def execute(
        self,
        menu_day_id: UUID,
        branch_id: UUID,
    ) -> dict:

        entity = self._repo.get_by_id(menu_day_id, branch_id)

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Menú no encontrado",
            )

        self._repo.delete(menu_day_id, branch_id)

        return {"detail": "Menú eliminado"}
