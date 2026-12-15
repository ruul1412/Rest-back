
from typing import Optional
from uuid import UUID
from datetime import date as date_type

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.interfaces.schemas.order_schema import (
    OrderGroupCreateRequest,
    OrderGroupResponse,
    OrderCreateRequest,
    OrderResponse,
    OrderStatusRequest,
)

# ── Casos de uso: grupos ─────────────────────────────────────────────────────

from app.application.groups.group_use_cases import (
    ListOrderGroupsUseCase,
    GetOrderGroupUseCase,
    CreateOrderGroupUseCase,
)

from app.application.groups.group_status_use_cases import (
    CloseOrderGroupUseCase,
    CancelOrderGroupUseCase,
)

# ── Casos de uso: pedidos ────────────────────────────────────────────────────

from app.application.order.order_use_cases import (
    GetOrderUseCase,
    CreateOrderUseCase,
)

from app.application.order.order_status_use_cases import (
    UpdateOrderStatusUseCase,
)

# ── Dependencias de autenticación ────────────────────────────────────────────

from app.interfaces.dependencies.auth_dependencies import (
    require_roles,
    get_current_auth_context,
)

# ── Repositorios ─────────────────────────────────────────────────────────────

from app.infrastructure.repositories.order_repository import (
    OrderRepository,
)

from app.infrastructure.repositories.order_group_repository import (
    OrderGroupRepository,
)

from app.infrastructure.repositories.order_catalog_repository import (
    OrderCatalogRepository,
)

# ── Catálogo de pedidos ──────────────────────────────────────────────────────

from app.application.order.order_catalog_use_cases import (
    GetOrderCatalogUseCase,
)

from app.interfaces.schemas.order_catalog_schema import (
    OrderCatalogProductResponse,
)

from app.domain.user.user_entity import UserEntity


router = APIRouter(prefix="/orders", tags=["Orders"])


# ── Helpers ──────────────────────────────────────────────────────────────────

def route_message(message: str):
    def decorator(func):
        func.response_message = message
        return func
    return decorator


def get_branch_id(context: dict) -> UUID:
    return UUID(str(context["payload"]["branch_id"]))


# ── Roles ────────────────────────────────────────────────────────────────────

_admin = Depends(require_roles(["admin"]))

_all_staff = Depends(
    require_roles(["admin", "mesero", "cajero", "cocina", "bartender"])
)

_create_order = Depends(
    require_roles(["admin", "mesero", "bartender"])
)

_update_status = Depends(
    require_roles(["admin", "mesero", "cocina", "bartender"])
)

_close_order = Depends(
    require_roles(["admin", "cajero"])
)


# ── Grupos de pedidos ────────────────────────────────────────────────────────

@route_message("Grupos de pedido obtenidos correctamente")
@router.get(
    "/groups",
    response_model=list[OrderGroupResponse],
    dependencies=[_all_staff],
)
def list_groups(
    status: Optional[str] = None,
    date: Optional[date_type] = None,
    db: Session = Depends(get_db),
    context: dict = Depends(get_current_auth_context),
):
    branch_id = get_branch_id(context)

    return ListOrderGroupsUseCase(
        OrderGroupRepository(db)
    ).execute(branch_id, status, date)


@route_message("Grupo de pedido obtenido correctamente")
@router.get(
    "/groups/{group_id}",
    response_model=OrderGroupResponse,
    dependencies=[_all_staff],
)
def get_group(
    group_id: UUID,
    db: Session = Depends(get_db),
    context: dict = Depends(get_current_auth_context),
):
    branch_id = get_branch_id(context)

    return GetOrderGroupUseCase(
        OrderGroupRepository(db)
    ).execute(group_id, branch_id)


@route_message("Grupo de pedido creado correctamente")
@router.post(
    "/groups",
    response_model=OrderGroupResponse,
    status_code=201,
)
def create_group(
    data: OrderGroupCreateRequest,
    db: Session = Depends(get_db),
    current_user: UserEntity = Depends(
        require_roles(["admin", "mesero", "cajero", "bartender"])
    ),
    context: dict = Depends(get_current_auth_context),
):
    branch_id = get_branch_id(context)

    try:
        result = CreateOrderGroupUseCase(
            OrderGroupRepository(db)
        ).execute(data, current_user, branch_id)

        db.commit()
        return result

    except Exception:
        db.rollback()
        raise


@route_message("Grupo de pedido cerrado correctamente")
@router.patch(
    "/groups/{group_id}/close",
    dependencies=[_close_order],
)
def close_group(
    group_id: UUID,
    db: Session = Depends(get_db),
    context: dict = Depends(get_current_auth_context),
):
    branch_id = get_branch_id(context)

    try:
        result = CloseOrderGroupUseCase(
            OrderGroupRepository(db)
        ).execute(group_id, branch_id)

        db.commit()
        return result

    except Exception:
        db.rollback()
        raise


@route_message("Grupo de pedido cancelado correctamente")
@router.patch(
    "/groups/{group_id}/cancel",
    dependencies=[_admin],
)
def cancel_group(
    group_id: UUID,
    db: Session = Depends(get_db),
    context: dict = Depends(get_current_auth_context),
):
    branch_id = get_branch_id(context)

    try:
        result = CancelOrderGroupUseCase(
            group_repo=OrderGroupRepository(db),
            order_repo=OrderRepository(db),
        ).execute(group_id, branch_id)

        db.commit()
        return result

    except Exception:
        db.rollback()
        raise


# ── Catálogo para pedidos ────────────────────────────────────────────────────

@route_message("Catálogo de productos obtenido correctamente")
@router.get(
    "/catalog",
    response_model=list[OrderCatalogProductResponse],
    dependencies=[_create_order],
)
def get_order_catalog(
    db: Session = Depends(get_db),
    context: dict = Depends(get_current_auth_context),
):
    branch_id = get_branch_id(context)

    return GetOrderCatalogUseCase(
        OrderCatalogRepository(db)
    ).execute(branch_id)


# ── Pedidos ──────────────────────────────────────────────────────────────────

@route_message("Pedido obtenido correctamente")
@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    dependencies=[_all_staff],
)
def get_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    context: dict = Depends(get_current_auth_context),
):
    branch_id = get_branch_id(context)

    return GetOrderUseCase(
        OrderRepository(db)
    ).execute(order_id, branch_id)



@route_message("Pedido creado correctamente")
@router.post(
    "/groups/{group_id}/orders",
    response_model=OrderResponse,
    status_code=201,
    dependencies=[_create_order],
)
def create_order(
    group_id: UUID,
    data: OrderCreateRequest,
    db: Session = Depends(get_db),
    context: dict = Depends(get_current_auth_context),
):
    branch_id = get_branch_id(context)

    try:
        result = CreateOrderUseCase(
            group_repo=OrderGroupRepository(db),
            order_repo=OrderRepository(db),
        ).execute(group_id, data, branch_id)

        # Primero confirmar la transacción.
        db.commit()

    except Exception:
        db.rollback()
        raise

    # --------------------------------------------------
    # IMPRIMIR COMANDA DESPUÉS DEL COMMIT
    # --------------------------------------------------

    try:
        from app.core.printer import print_comanda
        from app.application.order.order_use_cases import (
            _build_comanda_items,
        )

        order_entity = OrderRepository(db).get_by_id(
            order_id=result.id,
            branch_id=branch_id,
        )

        group = OrderGroupRepository(db).get_by_id(
            group_id=group_id,
            branch_id=branch_id,
        )

        if order_entity and group:
            print_comanda(
                tipo=data.type or "mesa",
                cliente_nombre=group.customer_name,
                notas_group=group.notes_group,
                items=_build_comanda_items(order_entity.items),
            )

    except Exception as e:
        print(
            f"[PRINTER] No se pudo imprimir la comanda: {e}"
        )

    return result



@route_message("Estado del pedido actualizado correctamente")
@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    dependencies=[_update_status],
)
def update_order_status(
    order_id: UUID,
    data: OrderStatusRequest,
    db: Session = Depends(get_db),
    context: dict = Depends(get_current_auth_context),
):
    branch_id = get_branch_id(context)

    try:
        result = UpdateOrderStatusUseCase(
            repo=OrderRepository(db),
            group_repo=OrderGroupRepository(db),
        ).execute(order_id, data, branch_id)

        db.commit()
        return result

    except Exception:
        db.rollback()
        raise
