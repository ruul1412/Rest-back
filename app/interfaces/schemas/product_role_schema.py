from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional

class ProductRoleResponse(BaseModel):
    id: UUID
    code: str
    name: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class SyncProductRolesRequest(BaseModel):
    role_codes: list[str] = Field(default_factory=list)