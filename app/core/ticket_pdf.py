from io import BytesIO

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def _ticket_rows(data: bytes) -> list[tuple[str, bool, bool, str]]:
    rows = []
    current_line = bytearray()
    bold = False
    large = False
    alignment = "left"
    index = 0

    while index < len(data):
        byte = data[index]

        if byte == 0x1B:
            command = data[index + 1]
            if command == ord("@"):
                index += 2
                continue
            if command == ord("B"):
                index += 4
                continue
            if command in (ord("E"), ord("!"), ord("a"), ord("M")):
                value = data[index + 2]
                if command == ord("E"):
                    bold = value != 0
                elif command == ord("!"):
                    large = value != 0
                elif command == ord("a"):
                    alignment = {0: "left", 1: "center", 2: "right"}.get(
                        value,
                        "left",
                    )
                index += 3
                continue
            index += 2
            continue

        if byte == 0x1D:
            index += 4
            continue

        if byte == 0x0A:
            rows.append((
                current_line.decode("utf-8"),
                bold,
                large,
                alignment,
            ))
            current_line.clear()
            index += 1
            continue

        current_line.append(byte)
        index += 1

    if current_line:
        rows.append((
            current_line.decode("utf-8"),
            bold,
            large,
            alignment,
        ))

    return rows


def render_ticket_pdf(data: bytes) -> bytes:
    rows = _ticket_rows(data)
    line_heights = [5.4 * mm if row[2] else 4.2 * mm for row in rows]
    page_width = 80 * mm
    page_height = 8 * mm + sum(line_heights)
    margin = 4 * mm

    output = BytesIO()
    document = canvas.Canvas(
        output,
        pagesize=(page_width, page_height),
        pageCompression=1,
    )

    y = page_height - 4 * mm
    for (text, bold, large, alignment), line_height in zip(rows, line_heights):
        y -= line_height
        if text:
            font_name = "Courier-Bold" if bold else "Courier"
            font_size = 11 if large else 8
            document.setFont(font_name, font_size)

            if alignment == "center":
                document.drawCentredString(page_width / 2, y, text)
            elif alignment == "right":
                document.drawRightString(page_width - margin, y, text)
            else:
                document.drawString(margin, y, text)

    document.save()
    return output.getvalue()
