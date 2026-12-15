
from pydantic import BaseModel, field_validator, model_validator, Field
from typing import Optional
from uuid import UUID
from decimal import Decimal
from datetime import datetime

SALE_TYPES = {"menu", "carta", "adicional", "entrada"}

ORDER_STATUSES = {
    "pendiente",
    "en_proceso",
    "listo",
    "entregado",
    "cancelado"
}


# ── OrderItem ─────────────────────────────────────────────

class OrderItemAdicionalRequest(BaseModel):
    product_id: UUID
    quantity: int = 1
    notes: Optional[str] = None

    @field_validator("quantity")
    @classmethod
    def quantity_positive(cls, v):
        if v <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")
        return v


class OrderItemRequest(BaseModel):
    product_id: UUID
    sale_type: str
    quantity: int = 1
    variant_id: Optional[UUID] = None
    menu_slot_id: Optional[UUID] = None
    menu_entry_id: Optional[UUID] = None
    parent_item_id: Optional[UUID] = None
    notes: Optional[str] = None

    adicionales: list[OrderItemAdicionalRequest] = Field(
        default_factory=list
    )

    @field_validator("sale_type")
    @classmethod
    def valid_sale_type(cls, v):
        if v not in SALE_TYPES:
            raise ValueError(
                f"sale_type inválido. Opciones: {SALE_TYPES}"
            )
        return v

    @field_validator("quantity")
    @classmethod
    def quantity_positive(cls, v):
        if v <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")
        return v

    @model_validator(mode="after")
    def validate_sale_relationships(self):

        # MENU
        if self.sale_type == "menu":
            if not self.menu_slot_id:
                raise ValueError(
                    "Los productos de menú requieren menu_slot_id"
                )

        elif self.menu_slot_id is not None:
            raise ValueError(
                "menu_slot_id solamente puede utilizarse en productos de menú"
            )

        # ENTRADA
        if self.sale_type == "entrada":
            if not self.menu_entry_id:
                raise ValueError(
                    "Las entradas requieren menu_entry_id"
                )

        elif self.menu_entry_id is not None:
            raise ValueError(
                "menu_entry_id solamente puede utilizarse en entradas"
            )

        # VARIANTES
        if self.variant_id is not None and self.sale_type != "carta":
            raise ValueError(
                "Las variantes solamente pueden utilizarse en productos de carta"
            )

        # PRODUCTO PADRE
        if (
            self.parent_item_id is not None
            and self.sale_type != "adicional"
        ):
            raise ValueError(
                "parent_item_id solamente puede utilizarse en adicionales"
            )

        # ADICIONALES ANIDADOS
        if self.sale_type == "adicional" and self.adicionales:
            raise ValueError(
                "Un adicional no puede contener otros adicionales"
            )

        return self


class OrderItemResponse(BaseModel):
    id: UUID
    product_id: UUID
    product_name: str
    item_type: str

    quantity: Decimal
    unit_price: Decimal
    subtotal: Decimal

    is_free: bool = False

    variant_id: Optional[UUID] = None
    variant_name: Optional[str] = None

    menu_slot_id: Optional[UUID] = None
    menu_entry_id: Optional[UUID] = None

    parent_item_id: Optional[UUID] = None

    notes: Optional[str] = None

    children: list["OrderItemResponse"] = Field(
        default_factory=list
    )


# ── Order ─────────────────────────────────────────────────

class OrderCreateRequest(BaseModel):
    items: list[OrderItemRequest]

    type: Optional[str] = None
    notes: Optional[str] = None
    disposables_qty: int = 0

    @field_validator("items")
    @classmethod
    def items_not_empty(cls, v):
        if not v:
            raise ValueError(
                "El pedido debe tener al menos un item"
            )
        return v

    @field_validator("disposables_qty")
    @classmethod
    def disposables_non_negative(cls, v):
        if v < 0:
            raise ValueError(
                "La cantidad de descartables no puede ser negativa"
            )
        return v


class OrderStatusRequest(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def valid_status(cls, v):
        if v not in ORDER_STATUSES:
            raise ValueError(
                f"Estado inválido. Opciones: {ORDER_STATUSES}"
            )
        return v


class OrderResponse(BaseModel):
    id: UUID
    group_id: UUID
    status: str
    total: Decimal
    type: Optional[str] = None
    notes: Optional[str] = None
    disposables_qty: int = 0

    items: list[OrderItemResponse] = Field(
        default_factory=list
    )


# ── OrderGroup ────────────────────────────────────────────

class OrderGroupCreateRequest(BaseModel):
    table_id: Optional[UUID] = None
    customer_name: Optional[str] = None
    notes_group: Optional[str] = None


class OrderGroupResponse(BaseModel):
    id: UUID
    user_id: UUID
    status: str
    total: Decimal

    table_id: Optional[UUID] = None
    table_number: Optional[int] = None

    customer_name: Optional[str] = None
    notes_group: Optional[str] = None

    created_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None

    orders: list[OrderResponse] = Field(
        default_factory=list
    )
