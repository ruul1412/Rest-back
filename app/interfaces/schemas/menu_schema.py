from pydantic import BaseModel, field_validator, Field,model_validator
from typing import Optional
from uuid import UUID
from decimal import Decimal
from datetime import date


# ── Slot (segundo del menú) ───────────────────────────────────────────────────


from pydantic import BaseModel, field_validator, model_validator
from typing import Optional
from decimal import Decimal
from uuid import UUID


class SlotCreateRequest(BaseModel):
    product_id: UUID
    menu_price: Decimal
    has_stock: bool = False
    stock_start: Optional[int] = None
    order_num: int = 1

    @field_validator("menu_price")
    @classmethod
    def price_positive(cls, v):
        if v <= 0:
            raise ValueError("El precio debe ser mayor a 0")
        return v

    @model_validator(mode="after")
    def validate_stock(self):
        if self.has_stock:
            if self.stock_start is None:
                raise ValueError(
                    "Debe indicar el stock inicial cuando se controla stock"
                )
            if self.stock_start < 0:
                raise ValueError("El stock no puede ser negativo")
        else:
            self.stock_start = None

        return self


class SlotUpdateRequest(BaseModel):
    menu_price: Optional[Decimal] = None
    has_stock: Optional[bool] = None
    stock_start: Optional[int] = None
    order_num: Optional[int] = None
    is_available: Optional[bool] = None

    @field_validator("menu_price")
    @classmethod
    def price_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError("El precio debe ser mayor a 0")
        return v

    @field_validator("stock_start")
    @classmethod
    def stock_nonnegative(cls, v):
        if v is not None and v < 0:
            raise ValueError("El stock no puede ser negativo")
        return v


class SlotResponse(BaseModel):
    id: UUID
    product_id: UUID
    product_name: str
    menu_price: Decimal

    has_stock: bool
    stock_start: Optional[int] = None
    stock_current: Optional[int] = None

    order_num: int
    is_available: bool


# ── Entry (entrada del menú) ──────────────────────────────────────────────────

class EntryCreateRequest(BaseModel):
    product_id: UUID
    order_num:  int = 1


class EntryUpdateRequest(BaseModel):
    order_num:  Optional[int]  = None
    is_active:  Optional[bool] = None


class EntryResponse(BaseModel):
    id:           UUID
    product_id:   UUID
    product_name: str
    order_num:    int
    is_active:    bool


# ── MenuDay ───────────────────────────────────────────────────────────────────

class MenuDayCreateRequest(BaseModel):
    date:  date
    notes: Optional[str] = None


class MenuDayUpdateRequest(BaseModel):
    is_active: Optional[bool] = None
    notes:     Optional[str]  = None


class MenuDayResponse(BaseModel):
    id: UUID
    date: date
    is_active: bool
    notes: Optional[str] = None
    slots: list[SlotResponse] = Field(default_factory=list)
    entries: list[EntryResponse] = Field(default_factory=list)