
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.infrastructure.repositories.product_variant_repository import (
    ProductVariantRepository
)

from app.application.catalog.product_variants.variant_use_cases import (
    VariantUseCases
)

from app.interfaces.schemas.variant_schema import (
    VariantCreateRequest,
    VariantUpdateRequest,
    VariantResponse
)

from app.interfaces.dependencies.auth_dependencies import (
    require_roles,
    get_current_auth_context,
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
    prefix="/products",
    tags=["Product Variants"]
)


def get_variant_use_cases(
    db: Session = Depends(get_db)
) -> VariantUseCases:

    repo = ProductVariantRepository(db)

    return VariantUseCases(repo)


# --------------------------------------------------
# LISTAR VARIANTES
# --------------------------------------------------

@router.get(
    "/{product_id}/variants",
    response_model=list[VariantResponse],
    dependencies=[_all_staff]
)
def list_variants(
    product_id: UUID,
    use_case: VariantUseCases = Depends(get_variant_use_cases),
    context: dict = Depends(get_current_auth_context)
):

    branch_id = UUID(str(context["payload"]["branch_id"]))

    return use_case.list(
        product_id=product_id,
        branch_id=branch_id
    )


# --------------------------------------------------
# OBTENER VARIANTE
# --------------------------------------------------

@router.get(
    "/{product_id}/variants/{variant_id}",
    response_model=VariantResponse,
    dependencies=[_all_staff]
)
def get_variant(
    product_id: UUID,
    variant_id: UUID,
    use_case: VariantUseCases = Depends(get_variant_use_cases),
    context: dict = Depends(get_current_auth_context)
):

    branch_id = UUID(str(context["payload"]["branch_id"]))

    return use_case.get(
        variant_id=variant_id,
        product_id=product_id,
        branch_id=branch_id
    )


# --------------------------------------------------
# CREAR VARIANTE
# --------------------------------------------------

@router.post(
    "/{product_id}/variants",
    response_model=VariantResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[_admin]
)
def create_variant(
    product_id: UUID,
    data: VariantCreateRequest,
    db: Session = Depends(get_db),
    use_case: VariantUseCases = Depends(get_variant_use_cases),
    context: dict = Depends(get_current_auth_context)
):

    branch_id = UUID(str(context["payload"]["branch_id"]))

    try:

        result = use_case.create(
            product_id=product_id,
            branch_id=branch_id,
            name=data.name,
            price=data.price,
            orden_num=data.orden_num,
            stock=data.stock,
            has_stock=data.has_stock
        )

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# ACTUALIZAR VARIANTE
# --------------------------------------------------

@router.put(
    "/{product_id}/variants/{variant_id}",
    response_model=VariantResponse,
    dependencies=[_admin]
)
def update_variant(
    product_id: UUID,
    variant_id: UUID,
    data: VariantUpdateRequest,
    db: Session = Depends(get_db),
    use_case: VariantUseCases = Depends(get_variant_use_cases),
    context: dict = Depends(get_current_auth_context)
):

    branch_id = UUID(str(context["payload"]["branch_id"]))

    try:

        result = use_case.update(
            variant_id=variant_id,
            product_id=product_id,
            branch_id=branch_id,
            **data.model_dump(exclude_unset=True)
        )

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# ELIMINAR VARIANTE
# --------------------------------------------------

@router.delete(
    "/{product_id}/variants/{variant_id}",
    dependencies=[_admin]
)
def delete_variant(
    product_id: UUID,
    variant_id: UUID,
    db: Session = Depends(get_db),
    use_case: VariantUseCases = Depends(get_variant_use_cases),
    context: dict = Depends(get_current_auth_context)
):

    branch_id = UUID(str(context["payload"]["branch_id"]))

    try:

        result = use_case.delete(
            variant_id=variant_id,
            product_id=product_id,
            branch_id=branch_id
        )

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# RESTAURAR VARIANTE
# --------------------------------------------------

@router.patch(
    "/{product_id}/variants/{variant_id}/restore",
    response_model=VariantResponse,
    dependencies=[_admin]
)
def restore_variant(
    product_id: UUID,
    variant_id: UUID,
    db: Session = Depends(get_db),
    use_case: VariantUseCases = Depends(get_variant_use_cases),
    context: dict = Depends(get_current_auth_context)
):

    branch_id = UUID(str(context["payload"]["branch_id"]))

    try:

        result = use_case.restore(
            variant_id=variant_id,
            product_id=product_id,
            branch_id=branch_id
        )

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise
