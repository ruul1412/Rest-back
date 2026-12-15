
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.interfaces.dependencies.auth_dependencies import (
    require_roles,
    get_current_auth_context
)

from app.infrastructure.repositories.product_repository import (
    ProductRepository
)

from app.infrastructure.repositories.product_component_repository import (
    ProductComponentRepository
)

from app.application.catalog.product_components.product_component_use_cases import (
    ProductComponentUseCases
)

from app.interfaces.schemas.product_component_schema import (
    ProductComponentCreateRequest,
    ProductComponentUpdateRequest,
    ProductComponentResponse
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

_admin = Depends(
    require_roles(["admin"])
)


router = APIRouter(
    prefix="/products/{parent_product_id}/components",
    tags=["Product Components"]
)


# --------------------------------------------------
# SUCURSAL AUTENTICADA
# --------------------------------------------------

def get_branch_id(context: dict) -> UUID:
    return UUID(str(context["payload"]["branch_id"]))


# --------------------------------------------------
# DEPENDENCIA DEL CASO DE USO
# --------------------------------------------------

def get_component_use_cases(
    db: Session = Depends(get_db)
) -> ProductComponentUseCases:

    component_repo = ProductComponentRepository(db)
    product_repo = ProductRepository(db)

    return ProductComponentUseCases(
        component_repo=component_repo,
        product_repo=product_repo
    )


# --------------------------------------------------
# LISTAR COMPONENTES
# --------------------------------------------------

@router.get(
    "",
    response_model=list[ProductComponentResponse],
    dependencies=[_all_staff]
)
def list_components(
    parent_product_id: UUID,
    context: dict = Depends(get_current_auth_context),
    use_case: ProductComponentUseCases = Depends(
        get_component_use_cases
    )
):

    branch_id = get_branch_id(context)

    return use_case.list(
        parent_product_id=parent_product_id,
        branch_id=branch_id
    )


# --------------------------------------------------
# AGREGAR COMPONENTE
# --------------------------------------------------

@router.post(
    "",
    response_model=ProductComponentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[_admin]
)
def create_component(
    parent_product_id: UUID,
    data: ProductComponentCreateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
    use_case: ProductComponentUseCases = Depends(
        get_component_use_cases
    )
):

    branch_id = get_branch_id(context)

    try:

        result = use_case.create(
            parent_product_id=parent_product_id,
            component_product_id=data.component_product_id,
            branch_id=branch_id,
            quantity=data.quantity
        )

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# ACTUALIZAR COMPONENTE
# --------------------------------------------------

@router.put(
    "/{component_id}",
    response_model=ProductComponentResponse,
    dependencies=[_admin]
)
def update_component(
    parent_product_id: UUID,
    component_id: UUID,
    data: ProductComponentUpdateRequest,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
    use_case: ProductComponentUseCases = Depends(
        get_component_use_cases
    )
):

    branch_id = get_branch_id(context)

    try:

        result = use_case.update(
            component_id=component_id,
            parent_product_id=parent_product_id,
            branch_id=branch_id,
            quantity=data.quantity
        )

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# ELIMINAR COMPONENTE
# --------------------------------------------------

@router.delete(
    "/{component_id}",
    dependencies=[_admin]
)
def delete_component(
    parent_product_id: UUID,
    component_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
    use_case: ProductComponentUseCases = Depends(
        get_component_use_cases
    )
):

    branch_id = get_branch_id(context)

    try:

        result = use_case.delete(
            component_id=component_id,
            parent_product_id=parent_product_id,
            branch_id=branch_id
        )

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# RESTAURAR COMPONENTE
# --------------------------------------------------

@router.patch(
    "/{component_id}/restore",
    dependencies=[_admin]
)
def restore_component(
    parent_product_id: UUID,
    component_id: UUID,
    context: dict = Depends(get_current_auth_context),
    db: Session = Depends(get_db),
    use_case: ProductComponentUseCases = Depends(
        get_component_use_cases
    )
):

    branch_id = get_branch_id(context)

    try:

        result = use_case.restore(
            component_id=component_id,
            parent_product_id=parent_product_id,
            branch_id=branch_id
        )

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise
