import unittest
from datetime import datetime
from decimal import Decimal

from app.core.printer import (
    _build_order_confirmation,
    _build_payment_receipt,
)


class PaymentPrintingTests(unittest.TestCase):
    def setUp(self):
        self.business = {
            "business_name": "Restaurante de Prueba",
            "branch_name": "Sucursal Centro",
            "ruc": "20123456789",
            "address": "Av. Principal 123",
            "phone": "999888777",
        }
        self.orders = [
            {
                "type": "mesa",
                "notes": None,
                "disposables_qty": 0,
                "items": [
                    {
                        "product_name": "Lomo saltado",
                        "cantidad": Decimal("2"),
                        "unit_price": Decimal("25.00"),
                        "subtotal": Decimal("50.00"),
                        "variant_name": None,
                        "notas": "Sin cebolla",
                        "children": [],
                    }
                ],
            }
        ]

    def test_order_confirmation_does_not_print_prices(self):
        ticket = _build_order_confirmation(
            business=self.business,
            customer_name="Ana",
            table_number=4,
            created_at=datetime(2026, 12, 18, 19, 0),
            notes_group=None,
            orders=self.orders,
        ).decode("utf-8")

        self.assertIn("CONFIRMACION DE PEDIDO", ticket)
        self.assertIn("Lomo saltado", ticket)
        self.assertIn("Sin cebolla", ticket)
        self.assertNotIn("25.00", ticket)
        self.assertNotIn("50.00", ticket)

    def test_payment_receipt_prints_items_and_payment_splits(self):
        ticket = _build_payment_receipt(
            business=self.business,
            customer_name="Ana",
            table_number=4,
            paid_at=datetime(2026, 12, 18, 19, 0),
            payment_id="payment-123",
            amount=Decimal("50.00"),
            splits=[
                {
                    "method": "efectivo",
                    "amount": Decimal("30.00"),
                    "reference": None,
                },
                {
                    "method": "yape",
                    "amount": Decimal("20.00"),
                    "reference": "operacion-456",
                },
            ],
            orders=self.orders,
        ).decode("utf-8")

        self.assertIn("BOLETA SIMPLE", ticket)
        self.assertIn("Lomo saltado", ticket)
        self.assertIn("S/ 25.00", ticket)
        self.assertIn("TOTAL: S/ 50.00", ticket)
        self.assertIn("EFECTIVO: S/ 30.00", ticket)
        self.assertIn("YAPE: S/ 20.00", ticket)
        self.assertIn("Ref.: operacion-456", ticket)


if __name__ == "__main__":
    unittest.main()
