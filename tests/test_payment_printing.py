import unittest
from datetime import datetime
from decimal import Decimal

from app.core.printer import (
    _build_order_confirmation,
    _build_payment_receipt,
)
from app.core.ticket_pdf import _ticket_rows, render_ticket_pdf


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
        self.assertIn("SUCURSAL: Sucursal Centro", ticket)
        self.assertIn("DIRECCIÓN: Av. Principal 123", ticket)
        self.assertIn("TELÉFONO: 999888777", ticket)
        self.assertNotIn("BRANCH_NAME", ticket)
        self.assertNotIn("ADDRESS", ticket)
        self.assertNotIn("PHONE", ticket)
        self.assertIn("Lomo saltado", ticket)
        self.assertIn("Sin cebolla", ticket)
        self.assertNotIn("25.00", ticket)
        self.assertNotIn("50.00", ticket)

    def test_payment_receipt_prints_items_and_payment_splits(self):
        ticket_bytes = _build_payment_receipt(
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
        )
        ticket = ticket_bytes.decode("utf-8")

        self.assertIn("BOLETA SIMPLE", ticket)
        self.assertIn("SUCURSAL: Sucursal Centro", ticket)
        self.assertIn("DIRECCIÓN: Av. Principal 123", ticket)
        self.assertIn("TELÉFONO: 999888777", ticket)
        self.assertNotIn("BRANCH_NAME", ticket)
        self.assertNotIn("ADDRESS", ticket)
        self.assertNotIn("PHONE", ticket)
        self.assertIn("Lomo saltado", ticket)
        self.assertIn("S/ 25.00", ticket)
        self.assertIn("TOTAL: S/ 50.00", ticket)
        self.assertIn("EFECTIVO: S/ 30.00", ticket)
        self.assertIn("YAPE: S/ 20.00", ticket)
        self.assertIn("Ref.: operacion-456", ticket)
        self.assertTrue(render_ticket_pdf(ticket_bytes).startswith(b"%PDF-"))

    def test_pdf_matches_ticket_content_and_is_a_pdf_file(self):
        ticket_bytes = _build_order_confirmation(
            business=self.business,
            customer_name="Ana",
            table_number=4,
            created_at=datetime(2026, 12, 18, 19, 0),
            notes_group=None,
            orders=self.orders,
        )
        pdf = render_ticket_pdf(ticket_bytes)
        visible_lines = [row[0] for row in _ticket_rows(ticket_bytes)]

        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertTrue(any("Lomo saltado" in line for line in visible_lines))
        self.assertFalse(any("25.00" in line for line in visible_lines))


if __name__ == "__main__":
    unittest.main()
