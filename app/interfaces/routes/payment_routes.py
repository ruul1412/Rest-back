from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.interfaces.schemas.payment_schema import (
    PaymentCreateRequest,
    PaymentResponse,
)

from app.interfaces.dependencies.auth_dependencies import (
    require_roles,
    get_current_auth_context,
)

from app.application.payment.payment_use_cases import (
    GetPaymentByGroupUseCase,
    ProcessPaymentUseCase,
    CancelPaymentUseCase,
)

from app.infrastructure.repositories.payment_repository import PaymentRepository
from app.infrastructure.unit_of_work import UnitOfWork


router = APIRouter(prefix="/payments", tags=["Payments"])


def route_message(message: str):
    def decorator(func):
        func.response_message = message
        return func
    return decorator


# ── PERMISOS ──────────────────────────────────────────────────────────────────

_admin = Depends(require_roles(["admin"]))
_admin_cajero = Depends(require_roles(["admin", "cajero"]))


# ── OBTENER PAGO ──────────────────────────────────────────────────────────────

@route_message("Pago obtenido correctamente")
@router.get(
    "/groups/{group_id}",
    response_model=Optional[PaymentResponse],
    dependencies=[_admin_cajero],
)
def get_payment(
    group_id: str,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    try:
        parsed_group_id = UUID(group_id)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=400,
            detail="group_id inválido",
        )

    branch_id = UUID(str(context["payload"]["branch_id"]))

    return GetPaymentByGroupUseCase(
        PaymentRepository(db)
    ).execute(
        group_id=parsed_group_id,
        branch_id=branch_id,
    )


# ── PROCESAR PAGO ─────────────────────────────────────────────────────────────

@route_message("Pago procesado correctamente")
@router.post(
    "/groups/{group_id}",
    response_model=PaymentResponse,
    status_code=201,
    dependencies=[_admin_cajero],
)
def process_payment(
    group_id: UUID,
    data: PaymentCreateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = UUID(str(context["payload"]["branch_id"]))

    uow = UnitOfWork(db)

    try:
        result = ProcessPaymentUseCase(
            pay_repo=uow.payments,
            group_repo=uow.order_groups,
            order_repo=uow.orders,
        ).execute(
            group_id=group_id,
            branch_id=branch_id,
            data=data,
        )

        uow.commit()

        return result

    except Exception:
        uow.rollback()
        raise


# ── CANCELAR PAGO ─────────────────────────────────────────────────────────────

@route_message("Pago cancelado correctamente")
@router.patch(
    "/groups/{group_id}/cancel",
    dependencies=[_admin],
)
def cancel_payment(
    group_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    branch_id = UUID(str(context["payload"]["branch_id"]))

    uow = UnitOfWork(db)

    try:
        result = CancelPaymentUseCase(
            pay_repo=uow.payments,
            group_repo=uow.order_groups,
        ).execute(
            group_id=group_id,
            branch_id=branch_id,
        )

        uow.commit()

        return result

    except Exception:
        uow.rollback()
        raise