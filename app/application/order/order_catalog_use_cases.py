from uuid import UUID

from app.infrastructure.repositories.order_catalog_repository import (
    OrderCatalogRepository
)


class GetOrderCatalogUseCase:

    def __init__(self, repo: OrderCatalogRepository):
        self._repo = repo

    def execute(
        self,
        branch_id: UUID
    ):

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

            product_roles = [
                {
                    "id": assignment.role.id,
                    "code": assignment.role.code,
                    "name": assignment.role.name,
                }
                for assignment in product.role_assignments
                if (
                    not assignment.is_deleted
                    and assignment.role is not None
                    and not assignment.role.is_deleted
                )
            ]
            active_assignment = next(
                (
                    assignment
                    for assignment in product.role_assignments
                    if (
                        not assignment.is_deleted
                        and assignment.role
                        and not assignment.role.is_deleted
                    )
                ),
                None
            )

            role_code = (
                active_assignment.role.code
                if active_assignment
                else None
            )

            result.append({
                "id": product.id,
                "name": product.name,

                "sale_price": product.sale_price,
                "image_url": product.image_url,

                "category_id": product.category_id,
                "category_name": (
                    product.category.name
                    if product.category else None
                ),
                "allow_addons": (
                    product.category.allow_addons
                    if product.category else False
                ),
                "role_code": role_code,
                "type_id": product.type_id,
                "type_code": (
                    product.product_type.code
                    if product.product_type else None
                ),
                "roles": product_roles,
                "type_name": (
                    product.product_type.name
                    if product.product_type else None
                ),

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
                ]
            })

        return result