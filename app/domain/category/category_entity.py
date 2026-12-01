from dataclasses import dataclass
from uuid import UUID


@dataclass
class CategoryEntity:
    id: UUID
    name: str
    is_additional: bool
    is_active: bool