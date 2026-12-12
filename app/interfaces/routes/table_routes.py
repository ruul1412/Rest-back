
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db

from app.interfaces.schemas.table_schema import (
    TableCreateRequest,
    TableUpdateRequest,
    TableStatusRequest,
)

from app.application.table.table_use_cases import (
    ListTablesDescripUseCase,
    ListTablesUseCase,
    CreateTableUseCase,
    UpdateTableUseCase,
    UpdateTableStatusUseCase,
    DeleteTableUseCase,
)

from app.interfaces.dependencies.auth_dependencies import (
    get_current_auth_context,
    require_roles,
)

from app.infrastructure.repositories.table_repository import TableRepository
from app.infrastructure.unit_of_work import UnitOfWork


router = APIRouter(prefix="/tables", tags=["Tables"])


# --------------------------------------------------
# DEPENDENCIAS
# --------------------------------------------------

def _repo(db: Session = Depends(get_db)):
    return TableRepository(db)


_admin = Depends(require_roles(["admin"]))

_all_staff = Depends(
    require_roles(["admin", "mesero", "cajero", "cocina", "bartender"])
)

_table_ops = Depends(
    require_roles(["admin", "mesero", "cajero"])
)


def get_branch_id(context: dict) -> UUID:
    return context["payload"]["branch_id"]


# --------------------------------------------------
# LISTAR MESAS POR DESCRIPCIÓN / UBICACIÓN
# --------------------------------------------------

@router.get("/descrip", dependencies=[_all_staff])
def list_tables_descrip(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(
        default=settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE
    ),
    description: str | None = Query(default=None),
    context: dict = Depends(get_current_auth_context),
    repo: TableRepository = Depends(_repo),
):
    branch_id = get_branch_id(context)

    return ListTablesDescripUseCase(repo).execute(
        branch_id=branch_id,
        page=page,
        page_size=page_size,
        description=description
    )


# --------------------------------------------------
# LISTAR TODAS LAS MESAS
# --------------------------------------------------

@router.get("", dependencies=[_all_staff])
def list_tables(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(
        default=settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE
    ),
    context: dict = Depends(get_current_auth_context),
    repo: TableRepository = Depends(_repo),
):
    branch_id = get_branch_id(context)

    return ListTablesUseCase(repo).execute(
        branch_id=branch_id,
        page=page,
        page_size=page_size
    )


# --------------------------------------------------
# CREAR MESA
# --------------------------------------------------

@router.post("", dependencies=[_admin])
def create_table(
    data: TableCreateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    result = CreateTableUseCase(uow.tables).execute(
        data=data,
        branch_id=branch_id
    )

    uow.commit()

    return result


# --------------------------------------------------
# ACTUALIZAR MESA
# --------------------------------------------------

@router.put("/{table_id}", dependencies=[_admin])
def update_table(
    table_id: UUID,
    data: TableUpdateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    result = UpdateTableUseCase(uow.tables).execute(
        table_id=table_id,
        data=data,
        branch_id=branch_id
    )

    uow.commit()

    return result


# --------------------------------------------------
# ACTUALIZAR ESTADO
# --------------------------------------------------

@router.patch("/{table_id}/status", dependencies=[_table_ops])
def update_table_status(
    table_id: UUID,
    data: TableStatusRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    result = UpdateTableStatusUseCase(uow.tables).execute(
        table_id=table_id,
        data=data,
        branch_id=branch_id
    )

    uow.commit()

    return result


# --------------------------------------------------
# ELIMINAR MESA
# --------------------------------------------------

@router.delete("/{table_id}", dependencies=[_admin])
def delete_table(
    table_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = get_branch_id(context)

    uow = UnitOfWork(db)

    result = DeleteTableUseCase(uow.tables).execute(
        table_id=table_id,
        branch_id=branch_id
    )

    uow.commit()

    return result
