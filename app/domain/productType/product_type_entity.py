from dataclasses import dataclass
from typing import Optional
from uuid import UUID


@dataclass
class ProductTypeEntity:
    id: UUID
    name: str
    code: str
    description: Optional[str] = None