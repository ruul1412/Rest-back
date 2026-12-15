
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status

from app.infrastructure.repositories.product_variant_repository import (
    ProductVariantRepository
)


UNSET = object()


class VariantUseCases:

    def __init__(self, repo: ProductVariantRepository):
        self._repo = repo

    # ── Validar producto ───────────────────────────────

    def _validate_product(
        self,
        product_id: UUID,
        branch_id: UUID
    ):

        type_code = self._repo.get_product_type_code(
            product_id=product_id,
            branch_id=branch_id
        )

        if not type_code:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Producto no encontrado"
            )

        if type_code != "variants":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Este producto no admite variantes"
            )

    # ── Listar ─────────────────────────────────────────

    def list(
        self,
        product_id: UUID,
        branch_id: UUID
    ):

        self._validate_product(product_id, branch_id)

        return self._repo.get_all(
            product_id=product_id,
            branch_id=branch_id
        )

    # ── Obtener por ID ──────────────────────────────────

    def get(
        self,
        variant_id: UUID,
        product_id: UUID,
        branch_id: UUID
    ):

        self._validate_product(product_id, branch_id)

        variant = self._repo.get_by_id(
            variant_id=variant_id,
            product_id=product_id,
            branch_id=branch_id
        )

        if not variant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Variante no encontrada"
            )

        return variant

    # ── Crear ──────────────────────────────────────────

    def create(
        self,
        product_id: UUID,
        branch_id: UUID,
        name: str,
        price: Decimal,
        orden_num: int = 1,
        stock: int | None = None,
        has_stock: bool = False
    ):

        self._validate_product(product_id, branch_id)

        name = name.strip()

        if not name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El nombre de la variante es obligatorio"
            )

        if price < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El precio no puede ser negativo"
            )

        if orden_num < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El orden debe ser mayor o igual a 1"
            )

        if has_stock:

            if stock is None:
                stock = 0

            if stock < 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El stock no puede ser negativo"
                )

        else:
            stock = None

        if self._repo.name_exists(product_id, name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe una variante con ese nombre"
            )

        return self._repo.create(
            product_id=product_id,
            name=name,
            price=price,
            orden_num=orden_num,
            stock=stock,
            has_stock=has_stock
        )

    # ── Actualizar ─────────────────────────────────────

    def update(
        self,
        variant_id: UUID,
        product_id: UUID,
        branch_id: UUID,
        name=UNSET,
        price=UNSET,
        orden_num=UNSET,
        is_available=UNSET,
        stock=UNSET,
        has_stock=UNSET
    ):

        self._validate_product(product_id, branch_id)

        current = self._repo.get_by_id(
            variant_id=variant_id,
            product_id=product_id,
            branch_id=branch_id
        )

        if not current:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Variante no encontrada"
            )

        fields = {}

        # ── Nombre ─────────────────────────────────────

        if name is not UNSET:

            if name is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El nombre de la variante no puede ser nulo"
                )

            name = name.strip()

            if not name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El nombre de la variante es obligatorio"
                )

            if self._repo.name_exists(
                product_id,
                name,
                exclude_id=variant_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Ya existe una variante con ese nombre"
                )

            fields["name"] = name

        # ── Precio ─────────────────────────────────────

        if price is not UNSET:

            if price is None or price < 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El precio debe ser mayor o igual a cero"
                )

            fields["price"] = price

        # ── Orden ───────────────────────────────────────

        if orden_num is not UNSET:

            if orden_num is None or orden_num < 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El orden debe ser mayor o igual a 1"
                )

            fields["orden_num"] = orden_num

        # ── Disponibilidad ──────────────────────────────

        if is_available is not UNSET:

            if is_available is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="La disponibilidad no puede ser nula"
                )

            fields["is_available"] = is_available

        # ── Control de stock ────────────────────────────

        new_has_stock = (
            current.has_stock
            if has_stock is UNSET
            else has_stock
        )

        if new_has_stock is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El control de stock no puede ser nulo"
            )

        if has_stock is not UNSET:
            fields["has_stock"] = new_has_stock

        if not new_has_stock:

            if stock is not UNSET:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "No puedes modificar el stock "
                        "si el control está desactivado"
                    )
                )

            if current.has_stock or has_stock is False:
                fields["stock"] = None

        else:

            if stock is not UNSET:

                if stock is None or stock < 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            "El stock debe ser mayor o igual a cero"
                        )
                    )

                fields["stock"] = stock

            elif has_stock is True and not current.has_stock:

                fields["stock"] = 0

        # ── Verificar cambios ───────────────────────────

        if not fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se proporcionaron datos para actualizar"
            )

        return self._repo.update(
            variant_id=variant_id,
            product_id=product_id,
            **fields
        )

    # ── Eliminar ───────────────────────────────────────

    def delete(
        self,
        variant_id: UUID,
        product_id: UUID,
        branch_id: UUID
    ):

        self._validate_product(product_id, branch_id)

        variant = self._repo.get_by_id(
            variant_id=variant_id,
            product_id=product_id,
            branch_id=branch_id
        )

        if not variant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Variante no encontrada"
            )

        self._repo.delete(
            variant_id=variant_id,
            product_id=product_id
        )

        return {
            "detail": "Variante eliminada correctamente"
        }

    # ── Restaurar ──────────────────────────────────────

    def restore(
        self,
        variant_id: UUID,
        product_id: UUID,
        branch_id: UUID
    ):

        self._validate_product(product_id, branch_id)

        try:

            variant = self._repo.restore(
                variant_id=variant_id,
                product_id=product_id
            )

            if not variant:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Variante eliminada no encontrada"
                )

            return variant

        except ValueError as error:

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(error)
            )
