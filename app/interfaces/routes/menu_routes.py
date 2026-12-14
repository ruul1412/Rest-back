
from uuid import UUID
from typing import Callable, TypeVar

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db

from app.interfaces.schemas.menu_schema import (
    MenuDayCreateRequest,
    MenuDayUpdateRequest,
    MenuDayResponse,
    SlotCreateRequest,
    SlotUpdateRequest,
    SlotResponse,
    EntryCreateRequest,
    EntryUpdateRequest,
    EntryResponse,
)

from app.interfaces.dependencies.auth_dependencies import (
    require_roles,
    get_current_auth_context,
)

from app.infrastructure.unit_of_work import UnitOfWork

from app.application.menu.menu_day_use_cases import (
    ListMenuDaysUseCase,
    GetMenuDayUseCase,
    GetTodayMenuUseCase,
    CreateMenuDayUseCase,
    UpdateMenuDayUseCase,
    DeleteMenuDayUseCase,
)

from app.application.menu.menu_slot_use_cases import (
    AddSlotUseCase,
    UpdateSlotUseCase,
    DeleteSlotUseCase,
)

from app.application.menu.menu_entry_use_cases import (
    AddEntryUseCase,
    UpdateEntryUseCase,
    DeleteEntryUseCase,
)


router = APIRouter(prefix="/menu", tags=["Menu"])


# ── Tipos y utilidades ────────────────────────────────────

T = TypeVar("T")


def route_message(message: str):
    def decorator(func):
        func.response_message = message
        return func
    return decorator


def execute_write(
    uow: UnitOfWork,
    operation: Callable[[], T],
) -> T:
    """
    Ejecuta una operación de escritura y controla
    el commit y rollback de la transacción.
    """
    try:
        result = operation()
        uow.commit()
        return result

    except Exception:
        uow.rollback()
        raise


def get_branch_id(context: dict) -> UUID:
    branch_id = context["payload"].get("branch_id")

    if not branch_id:
        raise HTTPException(
            status_code=403,
            detail="Se requiere un contexto de sucursal",
        )

    return UUID(str(branch_id))


# ── Permisos ──────────────────────────────────────────────

_admin = Depends(
    require_roles(["admin"])
)

_admin_cocina = Depends(
    require_roles(["admin", "cocina"])
)

_all_staff = Depends(
    require_roles([
        "admin",
        "mesero",
        "cajero",
        "cocina",
        "bartender",
    ])
)


# ── MenuDay ───────────────────────────────────────────────

@route_message("Menús obtenidos correctamente")
@router.get("", dependencies=[_all_staff])
def list_menu_days(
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

    uow = UnitOfWork(db)

    return ListMenuDaysUseCase(uow.menu_days).execute(
        branch_id=branch_id,
        page=page,
        page_size=page_size,
    )


@route_message("Menú del día obtenido correctamente")
@router.get(
    "/today",
    response_model=MenuDayResponse,
    dependencies=[_all_staff],
)
def get_today_menu(
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return GetTodayMenuUseCase(uow.menu_days).execute(
        branch_id
    )


@route_message("Menú obtenido correctamente")
@router.get(
    "/{menu_day_id}",
    response_model=MenuDayResponse,
    dependencies=[_all_staff],
)
def get_menu_day(
    menu_day_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return GetMenuDayUseCase(uow.menu_days).execute(
        menu_day_id,
        branch_id,
    )


@route_message("Menú creado correctamente")
@router.post(
    "",
    response_model=MenuDayResponse,
    status_code=201,
    dependencies=[_admin_cocina],
)
def create_menu_day(
    data: MenuDayCreateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return execute_write(
        uow,
        lambda: CreateMenuDayUseCase(
            uow.menu_days
        ).execute(data, branch_id),
    )


@route_message("Menú actualizado correctamente")
@router.patch(
    "/{menu_day_id}",
    response_model=MenuDayResponse,
    dependencies=[_admin_cocina],
)
def update_menu_day(
    menu_day_id: UUID,
    data: MenuDayUpdateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return execute_write(
        uow,
        lambda: UpdateMenuDayUseCase(
            uow.menu_days
        ).execute(menu_day_id, data, branch_id),
    )


@route_message("Menú eliminado correctamente")
@router.delete(
    "/{menu_day_id}",
    dependencies=[_admin],
)
def delete_menu_day(
    menu_day_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return execute_write(
        uow,
        lambda: DeleteMenuDayUseCase(
            uow.menu_days
        ).execute(menu_day_id, branch_id),
    )


# ── Slots ─────────────────────────────────────────────────

@route_message("Segundo agregado correctamente")
@router.post(
    "/{menu_day_id}/slots",
    response_model=SlotResponse,
    status_code=201,
    dependencies=[_admin_cocina],
)
def add_slot(
    menu_day_id: UUID,
    data: SlotCreateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return execute_write(
        uow,
        lambda: AddSlotUseCase(
            menu_day_repo=uow.menu_days,
            slot_repo=uow.menu_slots,
            product_repo=uow.products,
        ).execute(menu_day_id, data, branch_id),
    )


@route_message("Segundo actualizado correctamente")
@router.patch(
    "/slots/{slot_id}",
    response_model=SlotResponse,
    dependencies=[_admin_cocina],
)
def update_slot(
    slot_id: UUID,
    data: SlotUpdateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return execute_write(
        uow,
        lambda: UpdateSlotUseCase(
            uow.menu_slots
        ).execute(slot_id, data, branch_id),
    )


@route_message("Segundo eliminado correctamente")
@router.delete(
    "/slots/{slot_id}",
    dependencies=[_admin],
)
def delete_slot(
    slot_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return execute_write(
        uow,
        lambda: DeleteSlotUseCase(
            uow.menu_slots
        ).execute(slot_id, branch_id),
    )


# ── Entries ───────────────────────────────────────────────

@route_message("Entrada agregada correctamente")
@router.post(
    "/{menu_day_id}/entries",
    response_model=EntryResponse,
    status_code=201,
    dependencies=[_admin_cocina],
)
def add_entry(
    menu_day_id: UUID,
    data: EntryCreateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return execute_write(
        uow,
        lambda: AddEntryUseCase(
            menu_day_repo=uow.menu_days,
            entry_repo=uow.menu_entries,
            product_repo=uow.products,
        ).execute(menu_day_id, data, branch_id),
    )


@route_message("Entrada actualizada correctamente")
@router.patch(
    "/entries/{entry_id}",
    response_model=EntryResponse,
    dependencies=[_admin_cocina],
)
def update_entry(
    entry_id: UUID,
    data: EntryUpdateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return execute_write(
        uow,
        lambda: UpdateEntryUseCase(
            uow.menu_entries
        ).execute(entry_id, data, branch_id),
    )


@route_message("Entrada eliminada correctamente")
@router.delete(
    "/entries/{entry_id}",
    dependencies=[_admin],
)
def delete_entry(
    entry_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    return execute_write(
        uow,
        lambda: DeleteEntryUseCase(
            uow.menu_entries
        ).execute(entry_id, branch_id),
    )
