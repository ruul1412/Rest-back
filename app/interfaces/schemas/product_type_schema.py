
from pydantic import BaseModel
from uuid import UUID
from typing import Optional


class ProductTypeResponse(BaseModel):
    id: UUID
    code: str
    name: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}
