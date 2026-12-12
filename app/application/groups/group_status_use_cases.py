
from uuid import UUID

from fastapi import HTTPException

from app.infrastructure.repositories.order_group_repository import (
    OrderGroupRepository,
)

from app.infrastructure.repositories.order_repository import (
    OrderRepository,
)


# ── Cerrar grupo ──────────────────────────────────────────────────────────────

class CloseOrderGroupUseCase:

    def __init__(self, repo: OrderGroupRepository):
        self._repo = repo

    def execute(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> dict:

        # 1. Bloquear el grupo antes de validar su estado.
        locked = self._repo.lock_group(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not locked:
            raise HTTPException(
                status_code=404,
                detail="Grupo no encontrado",
            )

        # 2. Obtener el estado actual después del bloqueo.
        entity = self._repo.get_by_id(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Grupo no encontrado",
            )

        # 3. Validar estado.
        if entity.status != "abierto":
            raise HTTPException(
                status_code=400,
                detail="El grupo no está abierto",
            )

        # 4. Cerrar grupo.
        closed = self._repo.close(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not closed:
            raise HTTPException(
                status_code=400,
                detail="No se pudo cerrar el grupo",
            )

        return {
            "detail": "Cuenta cerrada correctamente"
        }


# ── Cancelar grupo ────────────────────────────────────────────────────────────

class CancelOrderGroupUseCase:

    def __init__(
        self,
        group_repo: OrderGroupRepository,
        order_repo: OrderRepository,
    ):
        self._group_repo = group_repo
        self._order_repo = order_repo

    def execute(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> dict:

        # 1. Bloquear el grupo.
        locked = self._group_repo.lock_group(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not locked:
            raise HTTPException(
                status_code=404,
                detail="Grupo no encontrado",
            )

        # 2. Obtener el grupo después del bloqueo.
        entity = self._group_repo.get_by_id(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not entity:
            raise HTTPException(
                status_code=404,
                detail="Grupo no encontrado",
            )

        # 3. Validar estado.
        if entity.status == "cerrado":
            raise HTTPException(
                status_code=400,
                detail="No se puede cancelar un grupo cerrado",
            )

        if entity.status == "cancelado":
            raise HTTPException(
                status_code=400,
                detail="El grupo ya está cancelado",
            )

        # 4. Restaurar stock de las órdenes no canceladas.
        for order in entity.orders:

            if order.status != "cancelado":

                self._order_repo.restore_stock_for_order(
                    order_id=order.id,
                    branch_id=branch_id,
                )

        # 5. Cancelar grupo y sus órdenes.
        cancelled = self._group_repo.cancel(
            group_id=group_id,
            branch_id=branch_id,
        )

        if not cancelled:
            raise HTTPException(
                status_code=400,
                detail="No se pudo cancelar el grupo",
            )

        return {
            "detail": "Grupo cancelado correctamente"
        }
