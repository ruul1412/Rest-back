from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.page.page_use_cases import RolePagesUseCase
from app.core.database import get_db
from app.infrastructure.unit_of_work import UnitOfWork
from app.interfaces.dependencies.auth_dependencies import get_current_auth_context
from app.interfaces.schemas.page_schema import (
    PageResponse,
    RolePageOptionResponse,
    RolePagesReplaceRequest,
)


router = APIRouter(prefix="/role-pages", tags=["Role Pages"])


def route_message(message: str):
    def decorator(func):
        func.response_message = message
        return func
    return decorator


@route_message("Páginas del usuario obtenidas correctamente")
@router.get("/me", response_model=list[PageResponse])
def get_my_pages(
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    uow = UnitOfWork(db)
    return RolePagesUseCase(uow.role_pages).for_current_user(context)


@route_message("Opciones de páginas del rol obtenidas correctamente")
@router.get(
    "/{role_code}",
    response_model=list[RolePageOptionResponse],
)
def get_role_pages(
    role_code: str,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    uow = UnitOfWork(db)
    return RolePagesUseCase(uow.role_pages).assignment_options(
        role_code,
        context,
    )


@route_message("Asignaciones de páginas actualizadas correctamente")
@router.put("/{role_code}")
def replace_role_pages(
    role_code: str,
    data: RolePagesReplaceRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    uow = UnitOfWork(db)
    try:
        result = RolePagesUseCase(uow.role_pages).replace_assignments(
            role_code,
            data,
            context,
        )
        uow.commit()
        return result
    except IntegrityError as exc:
        uow.rollback()
        raise HTTPException(
            status_code=409,
            detail="Las asignaciones cambiaron; vuelve a cargar las páginas e inténtalo otra vez",
        ) from exc
