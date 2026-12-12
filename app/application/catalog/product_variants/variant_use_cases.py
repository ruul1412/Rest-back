
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status

from app.infrastructure.repositories.product_variant_repository import (
    ProductVariantRepository
)

_UNSET = object()

class VariantUseCases:

    def __init__(self, repo: ProductVariantRepository):
        self._repo = repo

    # --------------------------------------------------
    # VALIDAR PRODUCTO
    # --------------------------------------------------

    def _validate_product(self, product_id: UUID, branch_id: UUID):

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

    # --------------------------------------------------
    # LISTAR
    # --------------------------------------------------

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

    # --------------------------------------------------
    # OBTENER POR ID
    # --------------------------------------------------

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

    # --------------------------------------------------
    # CREAR
    # --------------------------------------------------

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

    # --------------------------------------------------
    # ACTUALIZAR
    # --------------------------------------------------

    def update(
        self,
        variant_id: UUID,
        product_id: UUID,
        branch_id: UUID,
        name: str | None = None,
        price: Decimal | None = None,
        orden_num: int | None = None,
        is_available: bool | None = None,
        stock: int | None | object = _UNSET,
        has_stock: bool | None = None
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

        # NOMBRE
        if name is not None:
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

        # PRECIO
        if price is not None:
            if price < 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El precio no puede ser negativo"
                )

            fields["price"] = price

        # ORDEN
        if orden_num is not None:
            if orden_num < 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El orden debe ser mayor o igual a 1"
                )

            fields["orden_num"] = orden_num

        # DISPONIBILIDAD
        if is_available is not None:
            fields["is_available"] = is_available

            # CONTROL DE STOCK
        new_has_stock = (
            current.has_stock if has_stock is None else has_stock
        )

        if has_stock is not None:
            fields["has_stock"] = has_stock

        if not new_has_stock:

            if stock is not _UNSET:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No puedes modificar el stock si el control está desactivado"
                )

            if has_stock is False or current.has_stock:
                fields["stock"] = None

        else:

            if stock is not _UNSET:

                if stock is None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="El stock no puede ser nulo cuando está activado"
                    )

                if stock < 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="El stock no puede ser negativo"
                    )

                fields["stock"] = stock

            elif has_stock is True and not current.has_stock:
                fields["stock"] = 0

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
    # --------------------------------------------------
    # ELIMINAR
    # --------------------------------------------------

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

        return {"detail": "Variante eliminada correctamente"}

    # --------------------------------------------------
    # REACTIVAR
    # --------------------------------------------------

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
