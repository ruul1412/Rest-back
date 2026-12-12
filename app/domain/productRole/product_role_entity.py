from dataclasses import dataclass
from typing import Optional
from uuid import UUID


@dataclass
class ProductRoleEntity:
    id: UUID
    code: str
    name: str
    description: Optional[str] = None