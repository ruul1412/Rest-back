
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
from app.infrastructure.models.menu_day_entry_model import MenuDayEntryModel

from app.domain.order.order_entity import (
    OrderEntity,
    OrderItemEntity,
)
from app.domain.enums.order_enum import OrderStatus
from app.infrastructure.models.category_model import CategoryModel

# --------------------------------------------------
# MAPPERS
# --------------------------------------------------


def _item_to_entity(item: OrderItemModel) -> OrderItemEntity:
    return OrderItemEntity(
        id=item.id,
        order_id=item.order_id,
        product_id=item.product_id,
        product_name=item.product.name if item.product else "",
        item_type=item.item_type,
        quantity=item.quantity,
        unit_price=item.unit_price,
        subtotal=item.subtotal,
        is_free=item.is_free,
        variant_id=item.variant_id,
        variant_name=item.variant.name if item.variant else None,
        menu_slot_id=item.menu_slot_id,
        menu_entry_id=item.menu_entry_id,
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

    def lock_order(
        self,
        order_id: UUID,
        branch_id: UUID,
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
            .with_for_update(of=OrderModel)
            .first()
        )

        return order is not None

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
            OrderModel.status != OrderStatus.CANCELADO.value,
        ).update(
            {"status": OrderStatus.ENTREGADO.value},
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
                MenuDaySlotModel.is_deleted == False,
                MenuDayModel.branch_id == branch_id,
                MenuDayModel.is_deleted == False,
                MenuDayModel.is_active == True,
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

        if quantity <= 0:
            return False

        slot = (
            self._db.query(MenuDaySlotModel)
            .join(
                MenuDayModel,
                MenuDaySlotModel.menu_day_id == MenuDayModel.id,
            )
            .filter(
                MenuDaySlotModel.id == slot_id,
                MenuDaySlotModel.is_deleted == False,
                MenuDayModel.branch_id == branch_id,
                MenuDayModel.is_deleted == False,
                MenuDayModel.is_active == True,
            )
            .with_for_update()
            .first()
        )

        if not slot or not slot.is_available:
            return False

        # Si no controla stock, no se descuenta nada.
        if not slot.has_stock:
            return True

        if slot.stock_current is None or slot.stock_current < quantity:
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

        if quantity <= 0:
            return

        slot = (
            self._db.query(MenuDaySlotModel)
            .join(
                MenuDayModel,
                MenuDaySlotModel.menu_day_id == MenuDayModel.id,
            )
            .filter(
                MenuDaySlotModel.id == slot_id,
                MenuDaySlotModel.is_deleted == False,
                MenuDayModel.branch_id == branch_id,
                MenuDayModel.is_deleted == False,
            )
            .with_for_update()
            .first()
        )

        if not slot or not slot.has_stock:
            return

        if slot.stock_current is None:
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
                OrderItemModel.menu_slot_id.isnot(None),
                OrderItemModel.parent_item_id.is_(None),
            )
            .all()
        )

        for item in items:
            if item.menu_slot_id:
                if item.quantity != item.quantity.to_integral_value():
                    raise ValueError(
                        "La cantidad de platos del menú debe ser entera."
                    )

                self.restore_slot_stock(
                    item.menu_slot_id,
                    branch_id,
                    int(item.quantity),
                )

    # --------------------------------------------------
    # CONTAR PRODUCTOS DE MENÚ
    # --------------------------------------------------

    
    def count_menu_items_in_order(
        self,
        order_id: UUID,
        branch_id: UUID,
    ) -> Decimal:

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
                OrderItemModel.menu_slot_id.isnot(None),
                OrderItemModel.parent_item_id.is_(None),
                OrderItemModel.is_free == False,
            )
            .scalar()
        )

        return result or Decimal("0")

    # --------------------------------------------------
    # CONTAR ENTRADAS
    # --------------------------------------------------

    
    def count_entry_items_in_order(
        self,
        order_id: UUID,
        branch_id: UUID,
    ) -> Decimal:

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
                OrderItemModel.menu_entry_id.isnot(None),
                OrderItemModel.is_free == True,
            )
            .scalar()
        )

        return result or Decimal("0")


    # --------------------------------------------------
    # AGREGAR ITEM AL PEDIDO
    # --------------------------------------------------

    
    def add_item(
        self,
        order_id: UUID,
        branch_id: UUID,
        product_id: UUID,
        item_type: str,
        quantity: Decimal,
        unit_price: Decimal,
        subtotal: Decimal,
        is_free: bool = False,
        variant_id: Optional[UUID] = None,
        menu_slot_id: Optional[UUID] = None,
        menu_entry_id: Optional[UUID] = None,
        parent_item_id: Optional[UUID] = None,
        notes: Optional[str] = None,
    ) -> Optional[OrderItemModel]:

        # Validar cantidades y precios.
        if quantity <= 0 or unit_price < 0 or subtotal < 0:
            return None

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

        # Validar producto.
        if not self.product_belongs_to_branch(product_id, branch_id):
            return None

        # Validar variante, si corresponde.
        if variant_id:
            variant_price = self.get_variant_price(
                variant_id,
                product_id,
                branch_id,
            )

            if variant_price is None:
                return None

        # Validar slot de menú, si corresponde.
        if menu_slot_id:
            slot = (
                self._db.query(MenuDaySlotModel)
                .join(
                    MenuDayModel,
                    MenuDaySlotModel.menu_day_id == MenuDayModel.id,
                )
                .filter(
                    MenuDaySlotModel.id == menu_slot_id,
                    MenuDaySlotModel.product_id == product_id,
                    MenuDaySlotModel.is_deleted == False,
                    # MenuDaySlotModel.is_available == True,
                    MenuDayModel.branch_id == branch_id,
                    MenuDayModel.is_deleted == False,
                    MenuDayModel.is_active == True,
                )
                .first()
            )

            if not slot:
                return None

        # Validar entrada del menú, si corresponde.
        if menu_entry_id:
            entry = (
                self._db.query(MenuDayEntryModel)
                .join(
                    MenuDayModel,
                    MenuDayEntryModel.menu_day_id == MenuDayModel.id,
                )
                .filter(
                    MenuDayEntryModel.id == menu_entry_id,
                    MenuDayEntryModel.product_id == product_id,
                    MenuDayEntryModel.is_deleted == False,
                    MenuDayEntryModel.is_active == True,
                    MenuDayModel.branch_id == branch_id,
                    MenuDayModel.is_deleted == False,
                    MenuDayModel.is_active == True,
                )
                .first()
            )

            if not entry:
                return None

        # Validar que el padre pertenezca al mismo pedido.
        if parent_item_id:
            parent_exists = (
                self._db.query(OrderItemModel.id)
                .filter(
                    OrderItemModel.id == parent_item_id,
                    OrderItemModel.order_id == order_id,
                    OrderItemModel.is_deleted == False,
                )
                .first()
            )

            if not parent_exists:
                return None

        # Crear ítem.
        item = OrderItemModel(
            order_id=order_id,
            product_id=product_id,
            item_type=item_type,
            quantity=quantity,
            unit_price=unit_price,
            subtotal=subtotal,
            is_free=is_free,
            variant_id=variant_id,
            menu_slot_id=menu_slot_id,
            menu_entry_id=menu_entry_id,
            parent_item_id=parent_item_id,
            notes=notes,
        )

        self._db.add(item)
        self._db.flush()

        return item
   
    # --------------------------------------------------
    # VALIDAR FUNCIÓN DEL PRODUCTO SEGÚN SU CATEGORÍA
    # --------------------------------------------------

    def product_has_category_role(
        self,
        product_id: UUID,
        branch_id: UUID,
        role_code: str,
    ) -> bool:

        result = (
            self._db.query(ProductModel.id)
            .join(
                CategoryModel,
                CategoryModel.id == ProductModel.category_id,
            )
            .filter(
                ProductModel.id == product_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False),
                ProductModel.is_active.is_(True),
                ProductModel.is_available.is_(True),
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False),
                CategoryModel.is_active.is_(True),
                CategoryModel.role_code == role_code,
            )
            .first()
        )

        return result is not None


        # --------------------------------------------------
    # VALIDAR FUNCIÓN DEL PRODUCTO EN EL MENÚ
    # --------------------------------------------------

    def product_has_menu_role(
        self,
        product_id: UUID,
        branch_id: UUID,
        menu_role: str,
    ) -> bool:

        result = (
            self._db.query(ProductModel.id)
            .join(
                CategoryModel,
                CategoryModel.id == ProductModel.category_id,
            )
            .filter(
                ProductModel.id == product_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False),
                ProductModel.is_active.is_(True),
                ProductModel.is_available.is_(True),
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False),
                CategoryModel.is_active.is_(True),
                CategoryModel.role_code == "PRODUCT",
                CategoryModel.menu_role == menu_role,
            )
            .first()
        )

        return result is not None
    
    # --------------------------------------------------
    # VALIDAR SI EL PRODUCTO PADRE DE UN ITEM PERMITE ADICIONALES
    # --------------------------------------------------

    def parent_item_allows_addons(
        self,
        parent_item_id: UUID,
        order_id: UUID,
        branch_id: UUID,
    ) -> bool:

        result = (
            self._db.query(CategoryModel.allow_addons)
            .select_from(OrderItemModel)
            .join(
                OrderModel,
                OrderModel.id == OrderItemModel.order_id,
            )
            .join(
                OrderGroupModel,
                OrderGroupModel.id == OrderModel.group_id,
            )
            .join(
                ProductModel,
                ProductModel.id == OrderItemModel.product_id,
            )
            .join(
                CategoryModel,
                CategoryModel.id == ProductModel.category_id,
            )
            .filter(
                OrderItemModel.id == parent_item_id,
                OrderItemModel.order_id == order_id,
                OrderItemModel.is_deleted.is_(False),
                OrderItemModel.parent_item_id.is_(None),
                OrderModel.is_deleted.is_(False),
                OrderGroupModel.branch_id == branch_id,
                OrderGroupModel.is_deleted.is_(False),
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False),
                ProductModel.is_active.is_(True),
                ProductModel.is_available.is_(True),
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False),
                CategoryModel.is_active.is_(True),
                CategoryModel.role_code == "PRODUCT",
            )
            .scalar()
        )

        return result is True

    # --------------------------------------------------
    # VALIDAR SI LA CATEGORÍA DEL PRODUCTO PERMITE ADICIONALES
    # --------------------------------------------------

    def category_allows_addons(
        self,
        product_id: UUID,
        branch_id: UUID,
    ) -> bool:

        result = (
            self._db.query(CategoryModel.allow_addons)
            .join(
                ProductModel,
                ProductModel.category_id == CategoryModel.id,
            )
            .filter(
                ProductModel.id == product_id,
                ProductModel.branch_id == branch_id,
                ProductModel.is_deleted.is_(False),
                ProductModel.is_active.is_(True),
                ProductModel.is_available.is_(True),
                CategoryModel.branch_id == branch_id,
                CategoryModel.is_deleted.is_(False),
                CategoryModel.is_active.is_(True),
                CategoryModel.role_code == "PRODUCT",
            )
            .scalar()
        )

        return result is True
