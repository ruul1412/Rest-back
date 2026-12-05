
from typing import Optional
from uuid import UUID
from decimal import Decimal
from sqlalchemy import and_
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.infrastructure.models.order_group_model import OrderGroupModel
from app.infrastructure.models.order_model import OrderModel
from app.infrastructure.models.order_item_model import OrderItemModel
from app.infrastructure.models.product_model import ProductModel
from app.infrastructure.models.product_variant_model import ProductVariantModel
from app.infrastructure.models.menu_day_slot_model import MenuDaySlotModel
from app.infrastructure.models.menu_day_model import MenuDayModel

from app.domain.order.order_entity import (
    OrderEntity,
    OrderItemEntity,
)
from app.domain.enums.order_enum import OrderStatus


# --------------------------------------------------
# MAPPERS
# --------------------------------------------------

def _item_to_entity(item: OrderItemModel) -> OrderItemEntity:
    return OrderItemEntity(
        id=item.id,
        order_id=item.order_id,
        product_id=item.product_id,
        product_name=item.product.name if item.product else "",
        sale_type=item.sale_type,
        quantity=item.quantity,
        unit_price=item.unit_price,
        subtotal=item.subtotal,
        is_free=item.is_free,
        is_auto=item.is_auto,
        variant_id=item.variant_id,
        variant_name=item.variant.name if item.variant else None,
        menu_slot_id=item.menu_slot_id,
        parent_item_id=item.parent_item_id,
        notes=item.notes,
        children=[
            _item_to_entity(child)
            for child in (item.children or [])
            if not child.is_deleted
        ],
    )


def _order_to_entity(order: OrderModel) -> OrderEntity:
    return OrderEntity(
        id=order.id,
        group_id=order.group_id,
        status=order.status,
        total=order.total,
        type=order.type,
        notes=order.notes,
        disposables_qty=order.disposables_qty,
        items=[
            _item_to_entity(item)
            for item in (order.order_items or [])
            if not item.is_deleted and item.parent_item_id is None
        ],
    )


def _item_options():
    return joinedload(OrderModel.order_items).options(
        joinedload(OrderItemModel.product),
        joinedload(OrderItemModel.variant),
        joinedload(OrderItemModel.children).joinedload(
            OrderItemModel.product
        ),
    )


# --------------------------------------------------
# ORDER REPOSITORY
# --------------------------------------------------

class OrderRepository:

    def __init__(self, db: Session):
        self._db = db

    # --------------------------------------------------
    # CONSULTA BASE POR SUCURSAL
    # --------------------------------------------------

    def _branch_query(self):
        return (
            self._db.query(OrderModel)
            .join(
                OrderGroupModel,
                OrderModel.group_id == OrderGroupModel.id,
            )
            .filter(
                OrderModel.is_deleted == False,
                OrderGroupModel.is_deleted == False,
            )
            .options(_item_options())
        )

    # --------------------------------------------------
    # OBTENER PEDIDO POR ID
    # --------------------------------------------------

    def get_by_id(
        self,
        order_id: UUID,
        branch_id: UUID,
    ) -> Optional[OrderEntity]:

        order = self._branch_query().filter(
            OrderModel.id == order_id,
            OrderGroupModel.branch_id == branch_id,
        ).first()

        return _order_to_entity(order) if order else None

    # --------------------------------------------------
    # LISTAR PEDIDOS DE UN GRUPO
    # --------------------------------------------------

    def get_by_group(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> list[OrderEntity]:

        orders = self._branch_query().filter(
            OrderModel.group_id == group_id,
            OrderGroupModel.branch_id == branch_id,
        ).all()

        return [
            _order_to_entity(order)
            for order in orders
        ]

    # --------------------------------------------------
    # CREAR PEDIDO
    # --------------------------------------------------

    def create(
        self,
        group_id: UUID,
        branch_id: UUID,
        type: Optional[str],
        notes: Optional[str],
        disposables_qty: int,
    ) -> Optional[OrderModel]:

        group = self._db.query(OrderGroupModel).filter(
            OrderGroupModel.id == group_id,
            OrderGroupModel.branch_id == branch_id,
            OrderGroupModel.is_deleted == False,
            OrderGroupModel.status == "abierto",
        ).first()

        if not group:
            return None

        order = OrderModel(
            group_id=group_id,
            status="pendiente",
            total=Decimal("0"),
            type=type,
            notes=notes,
            disposables_qty=disposables_qty,
        )

        self._db.add(order)
        self._db.flush()

        return order

    # --------------------------------------------------
    # ACTUALIZAR TOTAL DEL PEDIDO
    # --------------------------------------------------

    
    def update_total(
        self,
        order_id: UUID,
        branch_id: UUID,
        total: Decimal,
    ) -> bool:

        order = (
            self._db.query(OrderModel)
            .join(
                OrderGroupModel,
                OrderModel.group_id == OrderGroupModel.id,
            )
            .filter(
                OrderModel.id == order_id,
                OrderModel.is_deleted == False,
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted == False,
            )
            .first()
        )

        if not order:
            return False

        order.total = total

        self._db.flush()

        return True

    # --------------------------------------------------
    # ACTUALIZAR ESTADO DEL PEDIDO
    # --------------------------------------------------

    def update_status(
        self,
        order_id: UUID,
        branch_id: UUID,
        status: str,
    ) -> Optional[OrderEntity]:

        order = (
            self._db.query(OrderModel)
            .join(
                OrderGroupModel,
                OrderModel.group_id == OrderGroupModel.id,
            )
            .filter(
                OrderModel.id == order_id,
                OrderModel.is_deleted == False,
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted == False,
            )
            .first()
        )

        if not order:
            return None

        order.status = status
        self._db.flush()

        return self.get_by_id(order_id, branch_id)

    # --------------------------------------------------
    # MARCAR PEDIDOS DEL GRUPO COMO ENTREGADOS
    # --------------------------------------------------

    def mark_group_orders_delivered(
        self,
        group_id: UUID,
        branch_id: UUID,
    ) -> bool:

        updated = self._db.query(OrderModel).filter(
            OrderModel.group_id == group_id,
            OrderModel.is_deleted == False,
            OrderModel.group.has(
                and_(
                    OrderGroupModel.branch_id == branch_id,
                    OrderGroupModel.is_deleted == False,
                )
            ),
            OrderModel.status != OrderStatus.cancelado,
        ).update(
            {"status": OrderStatus.entregado},
            synchronize_session=False,
        )

        self._db.flush()

        return updated > 0

    # --------------------------------------------------
    # VALIDAR PRODUCTO DE LA SUCURSAL
    # --------------------------------------------------

    def product_belongs_to_branch(
        self,
        product_id: UUID,
        branch_id: UUID,
    ) -> bool:

        return self._db.query(ProductModel.id).filter(
            ProductModel.id == product_id,
            ProductModel.branch_id == branch_id,
            ProductModel.is_deleted == False,
            ProductModel.is_active == True,
            ProductModel.is_available == True,
        ).first() is not None

    # --------------------------------------------------
    # OBTENER PRECIO DEL PRODUCTO
    # --------------------------------------------------

    def get_product_price(
        self,
        product_id: UUID,
        branch_id: UUID,
    ) -> Optional[Decimal]:

        product = self._db.query(ProductModel).filter(
            ProductModel.id == product_id,
            ProductModel.branch_id == branch_id,
            ProductModel.is_deleted == False,
            ProductModel.is_active == True,
            ProductModel.is_available == True,
        ).first()

        return product.sale_price if product else None

    # --------------------------------------------------
    # OBTENER PRECIO DE VARIANTE
    # --------------------------------------------------

    def get_variant_price(
        self,
        variant_id: UUID,
        product_id: UUID,
        branch_id: UUID,
    ) -> Optional[Decimal]:

        variant = (
            self._db.query(ProductVariantModel)
            .join(
                ProductModel,
                ProductVariantModel.product_id == ProductModel.id,
            )
            .filter(
                ProductVariantModel.id == variant_id,
                ProductVariantModel.product_id == product_id,
                ProductVariantModel.is_deleted == False,
                ProductVariantModel.is_available == True,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted == False,
                ProductModel.is_active == True,
                ProductModel.is_available == True,
            )
            .first()
        )

        return variant.price if variant else None

    # --------------------------------------------------
    # PRECIO DE SLOT DE MENÚ
    # --------------------------------------------------

    def get_slot_price(
        self,
        slot_id: UUID,
        branch_id: UUID,
    ) -> Optional[Decimal]:

        slot = (
            self._db.query(MenuDaySlotModel)
            .join(
                MenuDayModel,
                MenuDaySlotModel.menu_day_id == MenuDayModel.id,
            )
            .filter(
                MenuDaySlotModel.id == slot_id,
                MenuDayModel.branch_id == branch_id,
            )
            .first()
        )

        return slot.menu_price if slot else None

    # --------------------------------------------------
    # DESCONTAR STOCK DEL SLOT
    # --------------------------------------------------

    def decrement_slot_stock(
        self,
        slot_id: UUID,
        branch_id: UUID,
        quantity: int = 1,
    ) -> bool:

        slot = (
            self._db.query(MenuDaySlotModel)
            .join(
                MenuDayModel,
                MenuDaySlotModel.menu_day_id == MenuDayModel.id,
            )
            .filter(
                MenuDaySlotModel.id == slot_id,
                MenuDayModel.branch_id == branch_id,
            )
            .with_for_update()
            .first()
        )

        if (
            not slot
            or not slot.is_available
            or slot.stock_current < quantity
        ):
            return False

        slot.stock_current -= quantity

        if slot.stock_current == 0:
            slot.is_available = False

        self._db.flush()
        return True

    # --------------------------------------------------
    # RESTAURAR STOCK DEL SLOT
    # --------------------------------------------------

    def restore_slot_stock(
        self,
        slot_id: UUID,
        branch_id: UUID,
        quantity: int = 1,
    ) -> None:

        slot = (
            self._db.query(MenuDaySlotModel)
            .join(
                MenuDayModel,
                MenuDaySlotModel.menu_day_id == MenuDayModel.id,
            )
            .filter(
                MenuDaySlotModel.id == slot_id,
                MenuDayModel.branch_id == branch_id,
            )
            .first()
        )

        if not slot:
            return

        slot.stock_current += quantity

        if slot.stock_current > 0:
            slot.is_available = True

        self._db.flush()

    # --------------------------------------------------
    # RESTAURAR STOCK DE UNA ORDEN
    # --------------------------------------------------

    def restore_stock_for_order(
        self,
        order_id: UUID,
        branch_id: UUID,
    ) -> None:

        items = (
            self._db.query(OrderItemModel)
            .join(
                OrderModel,
                OrderItemModel.order_id == OrderModel.id,
            )
            .join(
                OrderGroupModel,
                OrderModel.group_id == OrderGroupModel.id,
            )
            .filter(
                OrderItemModel.order_id == order_id,
                OrderItemModel.is_deleted == False,
                OrderModel.is_deleted == False,
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted == False,
                OrderItemModel.sale_type == "menu",
                OrderItemModel.menu_slot_id.isnot(None),
            )
            .all()
        )

        for item in items:
            self.restore_slot_stock(
                item.menu_slot_id,
                branch_id,
                item.quantity,
            )

    # --------------------------------------------------
    # CONTAR PRODUCTOS DE MENÚ
    # --------------------------------------------------

    def count_menu_items_in_order(
        self,
        order_id: UUID,
        branch_id: UUID,
    ) -> int:

        result = (
            self._db.query(func.sum(OrderItemModel.quantity))
            .join(
                OrderModel,
                OrderItemModel.order_id == OrderModel.id,
            )
            .join(
                OrderGroupModel,
                OrderModel.group_id == OrderGroupModel.id,
            )
            .filter(
                OrderItemModel.order_id == order_id,
                OrderItemModel.is_deleted == False,
                OrderModel.is_deleted == False,
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted == False,
                OrderItemModel.sale_type == "menu",
                OrderItemModel.is_free == False,
            )
            .scalar()
        )

        return int(result or 0)

    # --------------------------------------------------
    # CONTAR ENTRADAS
    # --------------------------------------------------

    def count_entry_items_in_order(
        self,
        order_id: UUID,
        branch_id: UUID,
    ) -> int:

        result = (
            self._db.query(func.sum(OrderItemModel.quantity))
            .join(
                OrderModel,
                OrderItemModel.order_id == OrderModel.id,
            )
            .join(
                OrderGroupModel,
                OrderModel.group_id == OrderGroupModel.id,
            )
            .filter(
                OrderItemModel.order_id == order_id,
                OrderItemModel.is_deleted == False,
                OrderModel.is_deleted == False,
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted == False,
                OrderItemModel.sale_type == "entrada",
            )
            .scalar()
        )

        return int(result or 0)

    # --------------------------------------------------
    # AGREGAR ITEM AL PEDIDO
    # --------------------------------------------------

    def add_item(
        self,
        order_id: UUID,
        branch_id: UUID,
        product_id: UUID,
        sale_type: str,
        quantity: int,
        unit_price: Decimal,
        subtotal: Decimal,
        is_free: bool = False,
        is_auto: bool = False,
        variant_id: Optional[UUID] = None,
        menu_slot_id: Optional[UUID] = None,
        parent_item_id: Optional[UUID] = None,
        notes: Optional[str] = None,
    ) -> Optional[OrderItemModel]:

        # Validar pedido y sucursal.
        order_exists = (
            self._db.query(OrderModel.id)
            .join(
                OrderGroupModel,
                OrderModel.group_id == OrderGroupModel.id,
            )
            .filter(
                OrderModel.id == order_id,
                OrderModel.is_deleted == False,
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted == False,
            )
            .first()
        )

        if not order_exists:
            return None

        # Validar producto activo y disponible.
        if not self.product_belongs_to_branch(
            product_id,
            branch_id,
        ):
            return None

        # Validar variante, si corresponde.
        if variant_id:
            variant_exists = (
                self._db.query(ProductVariantModel.id)
                .join(
                    ProductModel,
                    ProductVariantModel.product_id == ProductModel.id,
                )
                .filter(
                    ProductVariantModel.id == variant_id,
                    ProductVariantModel.product_id == product_id,
                    ProductVariantModel.is_deleted == False,
                    ProductVariantModel.is_available == True,
                    ProductModel.branch_id == branch_id,
                    ProductModel.is_deleted == False,
                    ProductModel.is_active == True,
                    ProductModel.is_available == True,
                )
                .first()
            )

            if not variant_exists:
                return None

        # Validar slot de menú, si corresponde.
        if menu_slot_id:
            slot_exists = (
                self._db.query(MenuDaySlotModel.id)
                .join(
                    MenuDayModel,
                    MenuDaySlotModel.menu_day_id == MenuDayModel.id,
                )
                .filter(
                    MenuDaySlotModel.id == menu_slot_id,
                    MenuDayModel.branch_id == branch_id,
                )
                .first()
            )

            if not slot_exists:
                return None

        # Validar que el item padre pertenezca al mismo pedido.
        if parent_item_id:
            parent_exists = self._db.query(
                OrderItemModel.id
            ).filter(
                OrderItemModel.id == parent_item_id,
                OrderItemModel.order_id == order_id,
                OrderItemModel.is_deleted == False,
            ).first()

            if not parent_exists:
                return None

        item = OrderItemModel(
            order_id=order_id,
            product_id=product_id,
            sale_type=sale_type,
            quantity=quantity,
            unit_price=unit_price,
            subtotal=subtotal,
            is_free=is_free,
            is_auto=is_auto,
            variant_id=variant_id,
            menu_slot_id=menu_slot_id,
            parent_item_id=parent_item_id,
            notes=notes,
        )

        self._db.add(item)
        self._db.flush()

        return item
