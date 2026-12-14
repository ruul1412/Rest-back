
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID


@dataclass
class ProductComponentEntity:

    id: UUID
    parent_product_id: UUID
    component_product_id: UUID
    quantity: Decimal
