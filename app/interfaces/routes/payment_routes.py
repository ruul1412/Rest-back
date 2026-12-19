from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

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
from app.infrastructure.repositories.order_group_repository import (
    OrderGroupRepository,
)
from app.infrastructure.unit_of_work import UnitOfWork
from app.infrastructure.models.branch_model import BranchModel


router = APIRouter(prefix="/payments", tags=["Payments"])


def route_message(message: str):
    def decorator(func):
        func.response_message = message
        return func
    return decorator


# ── PERMISOS ──────────────────────────────────────────────────────────────────

_admin = Depends(require_roles(["admin"]))
_admin_cajero = Depends(require_roles(["admin", "cajero"]))


def _get_print_data(
    group_id: UUID,
    branch_id: UUID,
    db: Session,
):
    group = OrderGroupRepository(db).get_by_id(group_id, branch_id)
    if not group:
        raise HTTPException(status_code=404, detail="Grupo de pedidos no encontrado")

    branch = (
        db.query(BranchModel)
        .options(joinedload(BranchModel.company))
        .filter(
            BranchModel.id == branch_id,
            BranchModel.is_deleted.is_(False),
        )
        .first()
    )
    if not branch:
        raise HTTPException(status_code=404, detail="Sucursal no encontrada")

    company = branch.company
    business = {
        "business_name": company.name or branch.name,
        "branch_name": branch.name if branch.name != company.name else None,
        "ruc": company.ruc,
        "address": branch.address,
        "phone": branch.phone or company.phone,
    }

    def item_data(item):
        return {
            "product_name": item.product_name,
            "cantidad": item.quantity,
            "unit_price": item.unit_price,
            "subtotal": item.subtotal,
            "variant_name": item.variant_name,
            "notas": item.notes,
            "children": [
                item_data(child)
                for child in (item.children or [])
            ],
        }

    orders = [
        {
            "type": order.type,
            "notes": order.notes,
            "disposables_qty": order.disposables_qty,
            "items": [item_data(item) for item in order.items],
        }
        for order in group.orders
        if order.status != "cancelado"
    ]

    return group, business, orders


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


@route_message("Confirmación del pedido enviada a impresión")
@router.post(
    "/groups/{group_id}/print-order",
    dependencies=[_admin_cajero],
)
def print_order(
    group_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    from app.core.printer import print_order_confirmation

    branch_id = UUID(str(context["payload"]["branch_id"]))
    group, business, orders = _get_print_data(group_id, branch_id, db)

    printed = print_order_confirmation(
        business=business,
        customer_name=group.customer_name,
        table_number=group.table_number,
        created_at=group.created_at,
        notes_group=group.notes_group,
        orders=orders,
    )
    if not printed:
        raise HTTPException(
            status_code=503,
            detail="No se pudo imprimir la confirmación del pedido",
        )

    return {"printed": True}


@route_message("Boleta enviada a impresión")
@router.post(
    "/groups/{group_id}/print-receipt",
    dependencies=[_admin_cajero],
)
def print_receipt(
    group_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
):
    from app.core.printer import print_payment_receipt

    branch_id = UUID(str(context["payload"]["branch_id"]))
    payment = PaymentRepository(db).get_by_group(group_id, branch_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    if payment.status != "pagado":
        raise HTTPException(
            status_code=400,
            detail="Solo se puede imprimir la boleta de un pago confirmado",
        )

    group, business, orders = _get_print_data(group_id, branch_id, db)
    printed = print_payment_receipt(
        business=business,
        customer_name=group.customer_name,
        table_number=group.table_number,
        paid_at=payment.pagado_at,
        payment_id=str(payment.id),
        amount=payment.amount,
        splits=[
            {
                "method": split.method,
                "amount": split.amount,
                "reference": split.reference,
            }
            for split in payment.splits
        ],
        orders=orders,
    )
    if not printed:
        raise HTTPException(
            status_code=503,
            detail="No se pudo imprimir la boleta",
        )

    return {"printed": True}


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