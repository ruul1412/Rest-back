
from typing import Optional
from uuid import UUID
from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session, joinedload

from app.infrastructure.models.payment_model import PaymentModel
from app.infrastructure.models.payment_split_model import PaymentSplitModel
from app.infrastructure.models.order_group_model import OrderGroupModel

from app.domain.payment.payment_entity import (
    PaymentEntity,
    PaymentSplitEntity,
)


LOCAL_TZ = ZoneInfo("America/Lima")


# --------------------------------------------------
# MAPPERS
# --------------------------------------------------

def _split_to_entity(m: PaymentSplitModel) -> PaymentSplitEntity:
    return PaymentSplitEntity(
        id=m.id,
        method=m.method,
        amount=m.amount,
        reference=m.reference,
    )


def _payment_to_entity(m: PaymentModel) -> PaymentEntity:
    return PaymentEntity(
        id=m.id,
        group_id=m.group_id,
        amount=m.amount,
        status=m.status,
        pagado_at=m.pagado_at,
        splits=[
            _split_to_entity(s)
            for s in (m.splits or [])
            if not s.is_deleted
        ],
    )


# --------------------------------------------------
# PAYMENT REPOSITORY
# --------------------------------------------------

class PaymentRepository:

    def __init__(self, db: Session):
        self._db = db

    # --------------------------------------------------
    # CONSULTA BASE
    # --------------------------------------------------

    def _base_query(self, branch_id: UUID):
        return (
            self._db.query(PaymentModel)
            .filter(
                PaymentModel.branch_id == branch_id,
                PaymentModel.is_deleted == False,
            )
            .options(joinedload(PaymentModel.splits))
        )

    # --------------------------------------------------
    # OBTENER PAGO POR ID
    # --------------------------------------------------

    def get_by_id(
        self,
        payment_id: UUID,
        branch_id: UUID,
    ) -> Optional[PaymentEntity]:

        payment = self._base_query(branch_id).filter(
            PaymentModel.id == payment_id
        ).first()

        return _payment_to_entity(payment) if payment else None

    # --------------------------------------------------
    # OBTENER PAGO POR GRUPO
    # --------------------------------------------------

    def get_by_group(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> Optional[PaymentEntity]:

        payment = self._base_query(branch_id).filter(
            PaymentModel.group_id == group_id
        ).order_by(
            PaymentModel.created_at.desc()
        ).first()

        return _payment_to_entity(payment) if payment else None

    # --------------------------------------------------
    # OBTENER TOTAL DEL GRUPO
    # --------------------------------------------------

    def get_group_total(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> Decimal:

        result = self._db.query(
            OrderGroupModel.total
        ).filter(
            OrderGroupModel.id == group_id,
            OrderGroupModel.branch_id == branch_id,
            OrderGroupModel.is_deleted == False,
        ).first()

        return Decimal(result[0] or 0) if result else Decimal("0")

    # --------------------------------------------------
    # VALIDAR GRUPO ABIERTO
    # --------------------------------------------------

    def group_exists_and_open(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> bool:

        result = self._db.query(
            OrderGroupModel.id
        ).filter(
            OrderGroupModel.id == group_id,
            OrderGroupModel.branch_id == branch_id,
            OrderGroupModel.is_deleted == False,
            OrderGroupModel.status == "abierto",
        ).first()

        return result is not None

    # --------------------------------------------------
    # VALIDAR SI YA EXISTE UN PAGO VIGENTE
    # --------------------------------------------------

    def already_paid(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> bool:

        result = self._base_query(branch_id).filter(
            PaymentModel.group_id == group_id,
            PaymentModel.status == "pagado",
        ).first()

        return result is not None

    # --------------------------------------------------
    # CREAR Y PROCESAR PAGO
    # --------------------------------------------------

    def create_and_pay(
        self,
        group_id: UUID,
        branch_id: UUID,
        amount: Decimal,
        splits: list[dict],
    ) -> PaymentEntity:

        now = datetime.now(LOCAL_TZ)

        payment = PaymentModel(
            group_id=group_id,
            branch_id=branch_id,
            amount=amount,
            status="pagado",
            pagado_at=now,
        )

        self._db.add(payment)
        self._db.flush()

        for split in splits:
            self._db.add(
                PaymentSplitModel(
                    payment_id=payment.id,
                    method=split["method"],
                    amount=split["amount"],
                    reference=split.get("reference"),
                )
            )

        self._db.flush()

        created = self._base_query(branch_id).filter(
            PaymentModel.id == payment.id
        ).first()

        if not created:
            raise RuntimeError("No se pudo recuperar el pago creado")

        return _payment_to_entity(created)

    # --------------------------------------------------
    # CANCELAR PAGO
    # --------------------------------------------------

    def cancel(
        self,
        payment_id: UUID,
        branch_id: UUID,
    ) -> bool:

        payment = self._base_query(branch_id).filter(
            PaymentModel.id == payment_id,
            PaymentModel.status == "pagado",
        ).first()

        if not payment:
            return False

        payment.status = "cancelado"

        self._db.flush()
        return True
