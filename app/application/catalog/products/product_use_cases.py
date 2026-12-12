from uuid import UUID
from fastapi import HTTPException

from app.infrastructure.repositories.product_repository import ProductRepository
from app.core.pagination import normalize_pagination, build_paginated_response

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
        type_id: UUID,
        category_id: UUID,
        sale_price: float | None = None,
        cost_price: float | None = None,
        image_url: str | None = None
    ):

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

        if not self._repo.category_exists(category_id, branch_id):
            raise HTTPException(
                status_code=400,
                detail="La categoría no existe en esta sucursal"
            )

        type_code = self._repo.get_type_code(type_id)

        if not type_code:
            raise HTTPException(
                status_code=400,
                detail="El tipo de producto no existe"
            )

        if type_code in ("simple", "composite") and sale_price is None:
            raise HTTPException(
                status_code=400,
                detail="El precio de venta es obligatorio para este tipo de producto"
            )

        if type_code == "variants":
            sale_price = None

        if sale_price is not None and sale_price < 0:
            raise HTTPException(
                status_code=400,
                detail="El precio de venta no puede ser negativo"
            )

        if cost_price is not None and cost_price < 0:
            raise HTTPException(
                status_code=400,
                detail="El costo del producto no puede ser negativo"
            )

        return self._repo.create(
            name=name,
            sale_price=sale_price,
            cost_price=cost_price,
            image_url=image_url,
            type_id=type_id,
            category_id=category_id,
            branch_id=branch_id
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
        type_id=UNSET,
        category_id=UNSET,
        is_available=UNSET,
        is_active=UNSET
    ):

        product = self._repo.get_by_id(product_id, branch_id)

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado"
            )

        # ------------------------------------------
        # VALIDAR NOMBRE
        # ------------------------------------------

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

        # ------------------------------------------
        # DETERMINAR TIPO FINAL
        # ------------------------------------------

        final_type_id = (
            type_id if type_id is not UNSET
            else product.type_id
        )

        type_code = self._repo.get_type_code(final_type_id)

        if not type_code:
            raise HTTPException(
                status_code=400,
                detail="El tipo de producto no existe"
            )

        # ------------------------------------------
        # VALIDAR CAMBIO DE TIPO
        # ------------------------------------------

        if final_type_id != product.type_id:

            if self._variant_repo.has_any_by_product(product_id):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "No se puede cambiar el tipo de producto "
                        "porque tiene variantes registradas"
                    )
                )

            if (
                self._component_repo.has_any_by_parent(product_id)
                or self._component_repo.has_any_by_component(product_id)
            ):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "No se puede cambiar el tipo de producto "
                        "porque participa en una composición"
                    )
                )

        # ------------------------------------------
        # VALIDAR CATEGORÍA
        # ------------------------------------------

        if category_id is not UNSET:
            if not self._repo.category_exists(category_id, branch_id):
                raise HTTPException(
                    status_code=400,
                    detail="La categoría no existe o está inactiva en esta sucursal"
                )

        # ------------------------------------------
        # DETERMINAR PRECIO FINAL
        # ------------------------------------------

        final_sale_price = (
            sale_price if sale_price is not UNSET
            else product.sale_price
        )

        if type_code == "variants":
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

        # ------------------------------------------
        # VALIDAR COSTO
        # ------------------------------------------

        final_cost_price = (
            cost_price if cost_price is not UNSET
            else product.cost_price
        )

        if final_cost_price is not None and final_cost_price < 0:
            raise HTTPException(
                status_code=400,
                detail="El costo del producto no puede ser negativo"
            )

        # ------------------------------------------
        # CONSTRUIR CAMPOS
        # ------------------------------------------

        fields = {
            "sale_price": final_sale_price
        }

        optional_fields = {
            "name": name,
            "cost_price": final_cost_price,
            "image_url": image_url,
            "type_id": type_id,
            "category_id": category_id,
            "is_available": is_available,
            "is_active": is_active
        }

        for key, value in optional_fields.items():
            if value is not UNSET:
                fields[key] = value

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

        if not self._repo.delete(product_id, branch_id):
            raise HTTPException(
                status_code=400,
                detail="No se pudo eliminar el producto"
            )

        return {
            "detail": "Producto eliminado correctamente"
        }
