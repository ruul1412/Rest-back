import socket
import time
import textwrap
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.core.config import settings

PRINTER_IP   = settings.PRINTER_IP
PRINTER_PORT = settings.PRINTER_PORT

# sale_type que van a la sección ENTRADAS (sumados globalmente).
# Los demás van a la sección PLATOS.
TIPOS_ENTRADA = {"entrada", "sopa"}


# ---------------------------------------------------------------------------
# Bajo nivel: socket → impresora
# ---------------------------------------------------------------------------

def send_to_printer(
    data: bytes,
    retries: int = 3,
    retry_delay: float = 0.6,
) -> bool:

    for attempt in range(1, retries + 1):
        start = time.perf_counter()

        try:
            with socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM,
            ) as s:

                s.settimeout(5)

                t1 = time.perf_counter()
                s.connect((PRINTER_IP, PRINTER_PORT))
                t2 = time.perf_counter()

                s.sendall(data)
                t3 = time.perf_counter()

                print(
                    f"[PRINTER] Intento {attempt}: "
                    f"conexión={t2-t1:.3f}s | "
                    f"envío={t3-t2:.3f}s | "
                    f"total={t3-start:.3f}s | "
                    f"bytes={len(data)}",
                    flush=True,
                )

            return True

        except Exception as e:
            print(
                f"[PRINTER] Intento {attempt}/{retries}: "
                f"{type(e).__name__}: {e} | "
                f"tiempo={time.perf_counter()-start:.3f}s",
                flush=True,
            )

            if attempt < retries:
                time.sleep(retry_delay)

    return False

# def send_to_printer(data: bytes, retries: int = 3, retry_delay: float = 0.6) -> bool:
#     """
#     Muchas impresoras térmicas de red duermen su módulo Wi-Fi/Ethernet tras
#     un rato sin tráfico, o solo aceptan una conexión TCP a la vez. El primer
#     intento después de estar inactiva puede colgarse hasta el timeout —
#     por eso reintentamos automáticamente con un pequeño delay en vez de
#     fallar directo (evita que el usuario tenga que cancelar y recrear
#     la orden para que imprima).
#     """
#     last_error = None
#     for attempt in range(1, retries + 1):
#         try:
#             with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
#                 s.settimeout(5)
#                 s.connect((PRINTER_IP, PRINTER_PORT))
#                 s.sendall(data)
#             return True
#         except Exception as e:
#             last_error = e
#             print(f"[PRINTER] Intento {attempt}/{retries} falló: {e}")
#             if attempt < retries:
#                 time.sleep(retry_delay)

#     print(f"[PRINTER] Error tras {retries} intentos: {last_error}")
#     return False          # fallo silencioso — no revienta la orden


# ---------------------------------------------------------------------------
# Helpers ESC/POS
# ---------------------------------------------------------------------------
ESC = b'\x1b'
GS  = b'\x1d'

def _bold(on: bool) -> bytes:
    return ESC + b'E' + (b'\x01' if on else b'\x00')

def _align(pos: str) -> bytes:
    code = {'left': b'\x00', 'center': b'\x01', 'right': b'\x02'}.get(pos, b'\x00')
    return ESC + b'a' + code

def _font_size(big: bool) -> bytes:
    return ESC + b'!' + (b'\x30' if big else b'\x00')

def _line(text: str = '') -> bytes:
    return (text + '\n').encode('utf-8')

def _separator(char: str = '-', width: int = 32) -> bytes:
    return (char * width + '\n').encode()


# ---------------------------------------------------------------------------
# Consolidación de items
# ---------------------------------------------------------------------------

def _consolidate(items: list) -> tuple[list, list]:

    plato_buckets = {}
    entrada_buckets = {}

    def _acumular_entrada(item):
        qty = item.get("cantidad", 0)

        if qty <= 0:
            return

        pid = item.get("product_id", "")
        vid = item.get("variant_id") or ""
        key = (pid, vid)

        if key not in entrada_buckets:
            entrada_buckets[key] = {
                **item,
                "cantidad": qty,
                "notas": "",
                "children": [],
            }
        else:
            entrada_buckets[key]["cantidad"] += qty

    for item in items:

        # Las entradas se agrupan globalmente.
        if item.get("menu_entry_id"):
            _acumular_entrada(item)
            continue

        pid = item.get("product_id", "")
        vid = item.get("variant_id") or ""
        nota = (item.get("notas") or "").strip()

        # Agrupar platos por producto, variante y nota.
        key = (pid, vid, nota)

        if key not in plato_buckets:
            plato_buckets[key] = {
                **item,
                "notas": nota,
                "children": [],
            }
        else:
            plato_buckets[key]["cantidad"] += item.get(
                "cantidad", 1
            )

        # Procesar adicionales del plato.
        for child in item.get("children", []):

            # Una entrada nunca debería estar anidada,
            # pero conservamos esta comprobación.
            if child.get("menu_entry_id"):
                _acumular_entrada(child)
                continue

            cpid = child.get("product_id", "")
            cvid = child.get("variant_id") or ""
            cnota = (child.get("notas") or "").strip()

            child_key = (cpid, cvid, cnota)

            children = plato_buckets[key]["children"]

            existing = next(
                (
                    c for c in children
                    if (
                        c.get("product_id", ""),
                        c.get("variant_id") or "",
                        (c.get("notas") or "").strip(),
                    ) == child_key
                ),
                None,
            )

            if existing:
                existing["cantidad"] += child.get("cantidad", 1)
            else:
                children.append({
                    **child,
                    "notas": cnota,
                })

    return (
        list(plato_buckets.values()),
        list(entrada_buckets.values()),
    )


# ---------------------------------------------------------------------------
# Construcción de la comanda
# ---------------------------------------------------------------------------
def _build_comanda(tipo, cliente_nombre, notas_group, items) -> bytes:
    platos, entradas = _consolidate(items)
    lines: list[bytes] = []

    # ── Reset e inicialización ────────────────────────────────────────────
    lines.append(ESC + b'@')
    lines.append(GS  + b'W' + b'\x40\x02')   # ancho 576 dots
    lines.append(ESC + b'M\x00')              # font A

    # ── Cabecera ──────────────────────────────────────────────────────────
    lines.append(_align('center'))
    lines.append(_bold(True))
    lines.append(_font_size(True))
    lines.append(_line('Restaurante Hank\u00b4a'))
    lines.append(_font_size(False))
    lines.append(_bold(False))
    lines.append(_line())
    lines.append(_bold(True))
    lines.append(_line('*** COMANDA ***'))
    lines.append(_bold(False))
    lines.append(_align('left'))

    # ── Datos de la orden ─────────────────────────────────────────────────
    lines.append(_separator())
    lines.append(_bold(True))
    lines.append(_font_size(True))
    lines.append(_line(f'Tipo   : {(tipo or "mesa").upper()}'))
    lines.append(_line(f'Cliente: {cliente_nombre or "-"}'))
    lines.append(_font_size(False))
    lines.append(_bold(False))
    if notas_group:
        lines.append(_line(f'Nota   : {notas_group}'))
    lines.append(_separator())

    # ── Sección PLATOS ────────────────────────────────────────────────────
    if platos:
        lines.append(_bold(True))
        lines.append(_line('-- PLATOS --'))
        lines.append(_bold(False))
        lines.append(_line())

        for item in platos:
            qty  = item["cantidad"]
            name = item["product_name"]
            variant = item.get("variant_name") or item.get("variante") or ""
            display_name = f'{name} ({variant})' if variant else name

            lines.append(_bold(True))
            lines.append(_line(f'  x{qty}  {display_name}'))
            lines.append(_bold(False))

            if item.get("notas"):
                lines.append(_line(f'       >> {item["notas"]}'))

            for child in item.get("children", []):
                child_qty  = child.get("cantidad", 1)
                child_name = child.get("product_name", "")
                lines.append(_line(f'         + x{child_qty} {child_name}'))
                if child.get("notas"):
                    lines.append(_line(f'           >> {child["notas"]}'))

            lines.append(_line())

        lines.append(_separator())

    # ── Sección ENTRADAS ──────────────────────────────────────────────────
    if entradas:
        lines.append(_bold(True))
        lines.append(_line('-- ENTRADAS --'))
        lines.append(_bold(False))
        lines.append(_line())

        for item in entradas:
            qty  = item["cantidad"]
            name = item["product_name"]
            lines.append(_line(f'  x{qty}  {name}'))

        lines.append(_line())
        lines.append(_separator())

    # ── Pie ───────────────────────────────────────────────────────────────
    total = sum(i["cantidad"] for i in platos) + sum(i["cantidad"] for i in entradas)
    lines.append(_align('center'))
    lines.append(_line(f'{total} producto(s)'))
    lines.append(_line())
    lines.append(GS + b'V\x41\x03')   # corte parcial
    # Buzzer
    lines.append(ESC + b'\x42\x03\x03')

    return b''.join(lines)


# ---------------------------------------------------------------------------
# Punto de entrada público
# ---------------------------------------------------------------------------
def print_comanda(tipo, cliente_nombre, notas_group, items) -> bool:
    data = _build_comanda(tipo, cliente_nombre, notas_group, items)
    return send_to_printer(data)


def _format_quantity(value) -> str:
    quantity = Decimal(str(value))
    return format(quantity.normalize(), "f")


def _append_wrapped(lines: list[bytes], text: str, indent: str = "") -> None:
    for part in textwrap.wrap(
        str(text),
        width=32 - len(indent),
        break_long_words=True,
        break_on_hyphens=False,
    ):
        lines.append(_line(f"{indent}{part}"))


def _format_ticket_datetime(value: datetime | None) -> str:
    if value is None:
        return "-"

    local_tz = ZoneInfo("America/Lima")
    if value.tzinfo is None:
        value = value.replace(tzinfo=local_tz)

    return value.astimezone(local_tz).strftime("%d/%m/%Y %H:%M")


def _ticket_header(
    title: str,
    business: dict,
) -> list[bytes]:
    lines = [
        ESC + b"@",
        GS + b"W" + b"\x40\x02",
        ESC + b"M\x00",
        _align("center"),
        _bold(True),
        _font_size(True),
        _line(business.get("business_name") or "Restaurante"),
        _font_size(False),
        _bold(False),
    ]

    labels = {
        "branch_name": "SUCURSAL",
        "ruc": "RUC",
        "address": "DIRECCIÓN",
        "phone": "TELÉFONO",
    }
    for key, label in labels.items():
        value = business.get(key)
        if value:
            _append_wrapped(lines, f"{label}: {value}")

    lines.extend([
        _line(),
        _bold(True),
        _line(title),
        _bold(False),
        _align("left"),
        _separator(),
    ])
    return lines


def _append_order_items(
    lines: list[bytes],
    items: list[dict],
    *,
    include_prices: bool,
) -> None:
    for item in items:
        quantity = _format_quantity(item.get("cantidad", 1))
        name = item.get("product_name") or "Producto"
        variant = item.get("variant_name") or item.get("variante") or ""
        display_name = f"{name} ({variant})" if variant else name

        _append_wrapped(lines, f"x{quantity} {display_name}", indent="  ")

        if include_prices:
            unit_price = Decimal(str(item.get("unit_price") or 0))
            subtotal = Decimal(str(item.get("subtotal") or 0))
            price_line = (
                f"  {quantity} x S/ {unit_price:.2f} = S/ {subtotal:.2f}"
            )
            _append_wrapped(lines, price_line)

        notes = (item.get("notas") or "").strip()
        if notes:
            _append_wrapped(lines, f">> {notes}", indent="    ")

        for child in item.get("children") or []:
            child_quantity = _format_quantity(child.get("cantidad", 1))
            child_name = child.get("product_name") or "Adicional"
            _append_wrapped(
                lines,
                f"+ x{child_quantity} {child_name}",
                indent="    ",
            )
            if include_prices:
                child_unit_price = Decimal(str(child.get("unit_price") or 0))
                child_subtotal = Decimal(str(child.get("subtotal") or 0))
                _append_wrapped(
                    lines,
                    (
                        f"  {child_quantity} x S/ {child_unit_price:.2f} "
                        f"= S/ {child_subtotal:.2f}"
                    ),
                    indent="    ",
                )
            child_notes = (child.get("notas") or "").strip()
            if child_notes:
                _append_wrapped(
                    lines,
                    f">> {child_notes}",
                    indent="      ",
                )


def _ticket_footer(lines: list[bytes]) -> bytes:
    lines.extend([
        _line(),
        _align("center"),
        _line("Gracias por su visita"),
        _line(),
        GS + b"V\x41\x03",
        ESC + b"\x42\x03\x03",
    ])
    return b"".join(lines)


def _build_order_confirmation(
    *,
    business: dict,
    customer_name: str | None,
    table_number: int | None,
    created_at: datetime | None,
    notes_group: str | None,
    orders: list[dict],
) -> bytes:
    lines = _ticket_header("CONFIRMACION DE PEDIDO", business)
    lines.append(_line(f"Fecha: {_format_ticket_datetime(created_at)}"))
    if customer_name:
        _append_wrapped(lines, f"Cliente: {customer_name}")
    if table_number is not None:
        lines.append(_line(f"Mesa: {table_number}"))
    if notes_group:
        _append_wrapped(lines, f"Nota: {notes_group}")
    lines.append(_separator())

    for index, order in enumerate(orders, start=1):
        if len(orders) > 1:
            lines.append(_bold(True))
            lines.append(_line(f"PEDIDO {index}"))
            lines.append(_bold(False))

        order_type = order.get("type")
        if order_type:
            _append_wrapped(lines, f"Tipo: {order_type}")
        if order.get("notes"):
            _append_wrapped(lines, f"Nota: {order['notes']}")

        _append_order_items(
            lines,
            order.get("items") or [],
            include_prices=False,
        )

        disposables_qty = order.get("disposables_qty") or 0
        if disposables_qty:
            lines.append(_line(f"Descartables: {disposables_qty}"))
        lines.append(_line())

    lines.append(_separator())
    return _ticket_footer(lines)


def _build_payment_receipt(
    *,
    business: dict,
    customer_name: str | None,
    table_number: int | None,
    paid_at: datetime | None,
    payment_id: str,
    amount: Decimal,
    splits: list[dict],
    orders: list[dict],
) -> bytes:
    lines = _ticket_header("BOLETA SIMPLE", business)
    _append_wrapped(lines, f"Pago: {payment_id}")
    lines.append(_line(f"Fecha: {_format_ticket_datetime(paid_at)}"))
    if customer_name:
        _append_wrapped(lines, f"Cliente: {customer_name}")
    if table_number is not None:
        lines.append(_line(f"Mesa: {table_number}"))
    lines.append(_separator())

    for index, order in enumerate(orders, start=1):
        if len(orders) > 1:
            lines.append(_bold(True))
            lines.append(_line(f"PEDIDO {index}"))
            lines.append(_bold(False))

        _append_order_items(
            lines,
            order.get("items") or [],
            include_prices=True,
        )

    lines.extend([
        _separator(),
        _bold(True),
        _line(f"TOTAL: S/ {amount:.2f}"),
        _bold(False),
        _line(),
        _bold(True),
        _line("PAGOS"),
        _bold(False),
    ])

    for split in splits:
        _append_wrapped(
            lines,
            f"{split['method'].upper()}: S/ {Decimal(str(split['amount'])):.2f}",
        )
        if split.get("reference"):
            _append_wrapped(lines, f"Ref.: {split['reference']}", indent="  ")

    return _ticket_footer(lines)


def print_order_confirmation(
    *,
    business: dict,
    customer_name: str | None,
    table_number: int | None,
    created_at: datetime | None,
    notes_group: str | None,
    orders: list[dict],
) -> bool:
    return send_to_printer(_build_order_confirmation(
        business=business,
        customer_name=customer_name,
        table_number=table_number,
        created_at=created_at,
        notes_group=notes_group,
        orders=orders,
    ))


def print_payment_receipt(
    *,
    business: dict,
    customer_name: str | None,
    table_number: int | None,
    paid_at: datetime | None,
    payment_id: str,
    amount: Decimal,
    splits: list[dict],
    orders: list[dict],
) -> bool:
    return send_to_printer(_build_payment_receipt(
        business=business,
        customer_name=customer_name,
        table_number=table_number,
        paid_at=paid_at,
        payment_id=payment_id,
        amount=amount,
        splits=splits,
        orders=orders,
    ))


# ---------------------------------------------------------------------------
# DEBUG temporal — eliminar una vez confirmada la estructura de items
# Agrega esta función y llámala en lugar de print_comanda para ver el log
# ---------------------------------------------------------------------------
def debug_items(items) -> None:
    """
    Llama esto desde donde invocas print_comanda para ver en los logs
    exactamente qué estructura llega antes de procesar.
    
    Uso rápido:
        from app.utils.printer import debug_items
        debug_items(orden.items)
    """
    import json
    print("[PRINTER-DEBUG] === items recibidos ===", flush=True)
    for i, item in enumerate(items):
        children = item.get("children") or []
        print(
            f"  [{i}] "
            f"menu_slot_id={item.get('menu_slot_id')} "
            f"menu_entry_id={item.get('menu_entry_id')} "
            f"cantidad={item.get('cantidad')} "
            f"name={item.get('product_name')!r} "
            f"children={[c.get('product_name') for c in children]}",
            flush=True
        )
    print("[PRINTER-DEBUG] === fin ===", flush=True)