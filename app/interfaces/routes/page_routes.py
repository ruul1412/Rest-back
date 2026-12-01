from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.application.page.page_use_cases import PageCatalogUseCase
from app.infrastructure.unit_of_work import UnitOfWork
from app.interfaces.dependencies.auth_dependencies import require_platform_admin
from app.interfaces.schemas.page_schema import (
    PageCreateRequest,
    PageResponse,
    PageUpdateRequest,
)


router = APIRouter(prefix="/pages", tags=["Pages"])
_platform_admin = Depends(require_platform_admin())


def route_message(message: str):
    def decorator(func):
        func.response_message = message
        return func
    return decorator


def _commit_or_conflict(uow: UnitOfWork, detail: str) -> None:
    try:
        uow.commit()
    except IntegrityError as exc:
        uow.rollback()
        raise HTTPException(status_code=409, detail=detail) from exc


@route_message("Páginas obtenidas correctamente")
@router.get("", response_model=list[PageResponse], dependencies=[_platform_admin])
def list_pages(db: Session = Depends(get_db)):
    return PageCatalogUseCase(UnitOfWork(db).pages).list()


@route_message("Página obtenida correctamente")
@router.get(
    "/{page_id}",
    response_model=PageResponse,
    dependencies=[_platform_admin],
)
def get_page(page_id: UUID, db: Session = Depends(get_db)):
    return PageCatalogUseCase(UnitOfWork(db).pages).get(page_id)


@route_message("Página creada correctamente")
@router.post(
    "",
    response_model=PageResponse,
    status_code=201,
    dependencies=[_platform_admin],
)
def create_page(data: PageCreateRequest, db: Session = Depends(get_db)):
    uow = UnitOfWork(db)
    try:
        result = PageCatalogUseCase(uow.pages).create(data)
        _commit_or_conflict(uow, "El código o la ruta de la página ya existe")
        return result
    except IntegrityError as exc:
        uow.rollback()
        raise HTTPException(
            status_code=409,
            detail="El código o la ruta de la página ya existe",
        ) from exc


@route_message("Página actualizada correctamente")
@router.put(
    "/{page_id}",
    response_model=PageResponse,
    dependencies=[_platform_admin],
)
def update_page(
    page_id: UUID,
    data: PageUpdateRequest,
    db: Session = Depends(get_db),
):
    uow = UnitOfWork(db)
    try:
        result = PageCatalogUseCase(uow.pages).update(page_id, data)
        _commit_or_conflict(uow, "El código o la ruta de la página ya existe")
        return result
    except IntegrityError as exc:
        uow.rollback()
        raise HTTPException(
            status_code=409,
            detail="El código o la ruta de la página ya existe",
        ) from exc


@route_message("Página eliminada correctamente")
@router.delete("/{page_id}", dependencies=[_platform_admin])
def delete_page(page_id: UUID, db: Session = Depends(get_db)):
    uow = UnitOfWork(db)
    try:
        result = PageCatalogUseCase(uow.pages).delete(page_id)
        uow.commit()
        return result
    except IntegrityError as exc:
        uow.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar la página mientras esté asignada a uno o más roles",
        ) from exc
