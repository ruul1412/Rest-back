
from uuid import UUID

from app.infrastructure.repositories.order_catalog_repository import (
    OrderCatalogRepository,
)


class GetOrderCatalogUseCase:

    def __init__(self, repo: OrderCatalogRepository):
        self._repo = repo

    def execute(self, branch_id: UUID):
        products = self._repo.get_available_products(
            branch_id=branch_id
        )

        result = []

        for product in products:

            available_variants = [
                variant
                for variant in product.variants
                if (
                    not variant.is_deleted
                    and variant.is_available
                )
            ]

            category = product.category

            product_type = (
                category.product_type
                if category is not None
                else None
            )

            result.append({
                "id": product.id,
                "name": product.name,
                "sale_price": product.sale_price,
                "image_url": product.image_url,

                # Categoría
                "category_id": product.category_id,
                "category_name": (
                    category.name
                    if category is not None
                    else None
                ),

                # Configuración comercial de la categoría
                "role_code": (
                    category.role_code
                    if category is not None
                    else None
                ),
                "menu_role": (
                    category.menu_role
                    if category is not None
                    else None
                ),
                "allow_addons": (
                    category.allow_addons
                    if category is not None
                    else False
                ),

                # Tipo técnico heredado de la categoría
                "type_id": (
                    category.type_id
                    if category is not None
                    else None
                ),
                "type_code": (
                    product_type.code
                    if product_type is not None
                    else None
                ),
                "type_name": (
                    product_type.name
                    if product_type is not None
                    else None
                ),

                # Variantes disponibles
                "variants": [
                    {
                        "id": variant.id,
                        "name": variant.name,
                        "price": variant.price,
                        "is_available": variant.is_available,
                        "has_stock": variant.has_stock,
                        "stock": variant.stock,
                    }
                    for variant in available_variants
                ],
            })

        return result
