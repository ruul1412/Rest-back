from dataclasses import dataclass
from uuid import UUID

@dataclass
class CategoryEntity:
    id: UUID
    name: str
    allow_addons: bool
    is_active: bool
