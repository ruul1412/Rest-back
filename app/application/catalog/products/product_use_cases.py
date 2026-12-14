
from uuid import UUID

from fastapi import HTTPException

from app.infrastructure.repositories.product_repository import ProductRepository
from app.core.pagination import (
    normalize_pagination,
    build_paginated_response
)


UNSET = object()


class ListProductsUseCase:

    def __init__(self, repo: ProductRepository):
        self._repo = repo

    def execute(
        self,
        branch_id: UUID,
        page: int = 1,
        page_size: int | None = None,
        category_id: UUID | None = None,
        is_active: bool | None = None,
        is_available: bool | None = None
    ) -> dict:

        page, page_size, skip = normalize_pagination(
            page,
            page_size
        )

        items = self._repo.get_all(
            branch_id=branch_id,
            skip=skip,
            limit=page_size,
            category_id=category_id,
            is_active=is_active,
            is_available=is_available
        )

        total = self._repo.count(
            branch_id=branch_id,
            category_id=category_id,
            is_active=is_active,
            is_available=is_available
        )

        return build_paginated_response(
            items,
            total,
            page,
            page_size
        )


class GetProductUseCase:

    def __init__(self, repo: ProductRepository):
        self._repo = repo

    def execute(
        self,
        product_id: UUID,
        branch_id: UUID
    ):

        product = self._repo.get_by_id(
            product_id,
            branch_id
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado"
            )

        return product


class CreateProductUseCase:

    def __init__(self, repo: ProductRepository):
        self._repo = repo

    def execute(
        self,
        branch_id: UUID,
        name: str,
        category_id: UUID,
        sale_price: float | None = None,
        cost_price: float | None = None,
        image_url: str | None = None
    ):

        # ── Validar nombre ─────────────────────────────

        name = name.strip()

        if not name:
            raise HTTPException(
                status_code=400,
                detail="El nombre del producto es obligatorio"
            )

        if self._repo.name_exists(name, branch_id):
            raise HTTPException(
                status_code=400,
                detail="Ya existe un producto con ese nombre"
            )

        # ── Validar categoría ───────────────────────────

        if not self._repo.category_exists(category_id, branch_id):
            raise HTTPException(
                status_code=400,
                detail="La categoría no existe o está inactiva en esta sucursal"
            )

        # ── Obtener tipo desde la categoría ──────────────

        type_code = self._repo.get_category_type_code(
            category_id,
            branch_id
        )

        if type_code not in ("simple", "variants", "composite"):
            raise HTTPException(
                status_code=400,
                detail="La categoría no tiene un tipo de producto válido"
            )

        # ── Validar precio según el tipo ────────────────

        if type_code in ("simple", "composite"):

            if sale_price is None:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "El precio de venta es obligatorio "
                        "para este tipo de producto"
                    )
                )

        elif type_code == "variants":
            sale_price = None

        if sale_price is not None and sale_price < 0:
            raise HTTPException(
                status_code=400,
                detail="El precio de venta no puede ser negativo"
            )

        # ── Validar costo ───────────────────────────────

        if cost_price is not None and cost_price < 0:
            raise HTTPException(
                status_code=400,
                detail="El costo del producto no puede ser negativo"
            )

        # ── Crear producto ──────────────────────────────

        return self._repo.create(
            name=name,
            category_id=category_id,
            branch_id=branch_id,
            sale_price=sale_price,
            cost_price=cost_price,
            image_url=image_url
        )


class UpdateProductUseCase:

    def __init__(
        self,
        repo: ProductRepository,
        variant_repo,
        component_repo
    ):
        self._repo = repo
        self._variant_repo = variant_repo
        self._component_repo = component_repo

    def execute(
        self,
        product_id: UUID,
        branch_id: UUID,
        name=UNSET,
        sale_price=UNSET,
        cost_price=UNSET,
        image_url=UNSET,
        category_id=UNSET,
        is_available=UNSET,
        is_active=UNSET
    ):

        # ── Obtener producto ────────────────────────────

        product = self._repo.get_by_id(
            product_id,
            branch_id
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado"
            )

        # ── Validar nombre ──────────────────────────────

        if name is not UNSET:

            name = name.strip()

            if not name:
                raise HTTPException(
                    status_code=400,
                    detail="El nombre del producto es obligatorio"
                )

            if self._repo.name_exists(
                name,
                branch_id,
                exclude_id=product_id
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Ya existe otro producto con ese nombre"
                )

        # ── Determinar categoría final ──────────────────

        final_category_id = (
            category_id
            if category_id is not UNSET
            else product.category.id
        )

        if category_id is not UNSET:

            if not self._repo.category_exists(
                final_category_id,
                branch_id
            ):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "La categoría no existe o está inactiva "
                        "en esta sucursal"
                    )
                )

        # ── Obtener tipo actual y final ─────────────────

        current_type_code = product.category.product_type.code

        final_type_code = self._repo.get_category_type_code(
            final_category_id,
            branch_id
        )

        if final_type_code not in ("simple", "variants", "composite"):
            raise HTTPException(
                status_code=400,
                detail="La categoría no tiene un tipo de producto válido"
            )

        # ── Validar cambio de comportamiento ────────────

        if current_type_code != final_type_code:

            if self._variant_repo.has_any_by_product(product_id):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "No se puede cambiar la categoría a otra "
                        "con un tipo diferente porque el producto "
                        "tiene variantes registradas"
                    )
                )

            if (
                self._component_repo.has_any_by_parent(product_id)
                or self._component_repo.has_any_by_component(product_id)
            ):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "No se puede cambiar la categoría a otra "
                        "con un tipo diferente porque el producto "
                        "participa en una composición"
                    )
                )

        # ── Determinar precio final ─────────────────────

        final_sale_price = (
            sale_price
            if sale_price is not UNSET
            else product.sale_price
        )

        if final_type_code == "variants":
            final_sale_price = None

        elif final_sale_price is None:
            raise HTTPException(
                status_code=400,
                detail=(
                    "El precio de venta es obligatorio "
                    "para este tipo de producto"
                )
            )

        if final_sale_price is not None and final_sale_price < 0:
            raise HTTPException(
                status_code=400,
                detail="El precio de venta no puede ser negativo"
            )

        # ── Validar costo final ─────────────────────────

        final_cost_price = (
            cost_price
            if cost_price is not UNSET
            else product.cost_price
        )

        if final_cost_price is not None and final_cost_price < 0:
            raise HTTPException(
                status_code=400,
                detail="El costo del producto no puede ser negativo"
            )

        # ── Construir campos ────────────────────────────

        fields = {}

        if (
            sale_price is not UNSET
            or final_type_code != current_type_code
        ):
            fields["sale_price"] = final_sale_price

        optional_fields = {
            "name": name,
            "cost_price": final_cost_price,
            "category_id": category_id,
            "is_available": is_available,
            "is_active": is_active
        }

        for key, value in optional_fields.items():

            if value is not UNSET:
                fields[key] = value

        if image_url is not UNSET:
            fields["image_url"] = image_url

        # ── Actualizar producto ─────────────────────────

        if not fields:
            return product

        return self._repo.update(
            product_id=product_id,
            branch_id=branch_id,
            **fields
        )


class DeleteProductUseCase:

    def __init__(self, repo: ProductRepository):
        self._repo = repo

    def execute(
        self,
        product_id: UUID,
        branch_id: UUID
    ):

        product = self._repo.get_by_id(
            product_id,
            branch_id
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado"
            )

        if not self._repo.delete(
            product_id,
            branch_id
        ):
            raise HTTPException(
                status_code=400,
                detail="No se pudo eliminar el producto"
            )

        return {
            "detail": "Producto eliminado correctamente"
        }
