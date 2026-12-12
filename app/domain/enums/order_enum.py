import enum


class GroupStatus(str, enum.Enum):
    ABIERTO = "abierto"
    CERRADO = "cerrado"
    CANCELADO = "cancelado"


class OrderStatus(str, enum.Enum):
    PENDIENTE = "pendiente"
    PREPARACION = "preparacion"
    LISTO = "listo"
    ENTREGADO = "entregado"
    CANCELADO = "cancelado"


class OrderType(str, enum.Enum):
    MESA = "mesa"
    LLEVAR = "llevar"
    DELIVERY = "delivery"