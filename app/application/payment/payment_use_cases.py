from uuid import UUID
from decimal import Decimal

from fastapi import HTTPException

from app.interfaces.schemas.payment_schema import (
    PaymentCreateRequest,
    PaymentResponse,
    SplitResponse,
)
from app.infrastructure.repositories.payment_repository import PaymentRepository
from app.infrastructure.repositories.order_repository import OrderRepository
from app.infrastructure.repositories.order_group_repository import OrderGroupRepository
from app.domain.payment.payment_entity import PaymentEntity


# ── Helper ────────────────────────────────────────────────────────────────────

def _resp(e: PaymentEntity) -> PaymentResponse:
    return PaymentResponse(
        id=e.id,
        group_id=e.group_id,
        amount=e.amount,
        status=e.status,
        pagado_at=e.pagado_at,
        splits=[
            SplitResponse(
                id=s.id,
                method=s.method,
                amount=s.amount,
                reference=s.reference,
            )
            for s in e.splits
        ],
    )


# ── Use Cases ─────────────────────────────────────────────────────────────────


class GetPaymentByGroupUseCase:

    def __init__(self, repo: PaymentRepository):
        self._repo = repo

    def execute(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> PaymentResponse:

        entity = self._repo.get_by_group(group_id, branch_id)

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Pago no encontrado",
            )

        return _resp(entity)


class ProcessPaymentUseCase:
    """
    Procesa el pago completo de un grupo:

    1. Verifica que el grupo esté abierto en la sucursal.
    2. Verifica que no haya sido pagado anteriormente.
    3. Obtiene el total de los pedidos válidos del grupo.
    4. Comprueba que los métodos de pago sumen el total exacto.
    5. Registra el pago y sus divisiones.
    6. Cierra el grupo y libera la mesa.
    7. Marca las órdenes como entregadas.
    """

    def __init__(
        self,
        pay_repo: PaymentRepository,
        group_repo: OrderGroupRepository,
        order_repo: OrderRepository,
    ):
        self._pay_repo = pay_repo
        self._group_repo = group_repo
        self._order_repo = order_repo

    def execute(
        self,
        group_id: UUID,
        branch_id: UUID,
        data: PaymentCreateRequest,
    ) -> PaymentResponse:

        # 1. Verificar que el grupo esté abierto en esta sucursal.
        if not self._pay_repo.group_exists_and_open(
            group_id,
            branch_id,
        ):
            raise HTTPException(
                status_code=400,
                detail="El grupo no existe o no está abierto",
            )

        # 2. Verificar que no haya sido pagado.
        if self._pay_repo.already_paid(
            group_id,
            branch_id,
        ):
            raise HTTPException(
                status_code=400,
                detail="Este grupo ya fue pagado",
            )

        # 3. Obtener el total real de los pedidos del grupo.
        group_total = self._group_repo.get_group_total(
            group_id,
            branch_id,
        )

        if group_total is None or group_total <= Decimal("0.00"):
            raise HTTPException(
                status_code=400,
                detail="El grupo no tiene un importe válido para pagar",
            )

        # 4. Comprobar que los métodos de pago sumen el total exacto.
        splits_total = sum(
            (s.amount for s in data.splits),
            Decimal("0.00"),
        )

        if splits_total != group_total:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Los métodos de pago suman S/{splits_total:.2f}, "
                    f"pero el total del grupo es S/{group_total:.2f}"
                ),
            )

        # 5. Registrar el pago y sus divisiones.
        entity = self._pay_repo.create_and_pay(
            group_id=group_id,
            branch_id=branch_id,
            amount=group_total,
            splits=[
                {
                    "method": s.method,
                    "amount": s.amount,
                    "reference": s.reference,
                }
                for s in data.splits
            ],
        )

        # 6. Cerrar el grupo y liberar la mesa.
        closed = self._group_repo.close(
            group_id,
            branch_id,
        )

        if not closed:
            raise HTTPException(
                status_code=400,
                detail="No se pudo cerrar el grupo",
            )

        # 7. Sin módulo de cocina todavía:
        # el pago se considera la señal de que las órdenes fueron servidas.
        self._order_repo.mark_group_orders_delivered(
            group_id,
            branch_id,
        )

        return _resp(entity)


class CancelPaymentUseCase:

    def __init__(
        self,
        pay_repo: PaymentRepository,
        group_repo: OrderGroupRepository,
    ):
        self._pay_repo = pay_repo
        self._group_repo = group_repo

    def execute(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> dict:

        # 1. Buscar el pago dentro de la sucursal.
        entity = self._pay_repo.get_by_group(
            group_id,
            branch_id,
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Pago no encontrado",
            )

        # 2. Solo se puede cancelar un pago realizado.
        if entity.status != "pagado":
            raise HTTPException(
                status_code=400,
                detail="Solo se puede cancelar un pago en estado 'pagado'",
            )

        # 3. Cancelar el pago.
        cancelled = self._pay_repo.cancel(
            entity.id,
            branch_id,
        )

        if not cancelled:
            raise HTTPException(
                status_code=400,
                detail="No se pudo cancelar el pago",
            )

        # 4. Reabrir el grupo de forma segura.
        reopened = self._group_repo.reopen_after_payment_cancel(
            group_id,
            branch_id,
        )

        if not reopened:
            raise HTTPException(
                status_code=400,
                detail="El pago fue cancelado, pero no se pudo reabrir el grupo",
            )

        return {
            "detail": "Pago cancelado y grupo reabierto",
        }