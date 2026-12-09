"""Сборка PDF: раскладка ценников сеткой на листах A4 с переносом на следующие листы."""
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from app.renderer import UNITS, draw_tag
from app.templates import Template

PAGE_WIDTH, PAGE_HEIGHT = A4


def grid_positions(template: Template) -> list[tuple[float, float]]:
    """Левые нижние углы всех ячеек на одном листе (в pt), слева направо и сверху вниз."""
    unit = UNITS[template.unit]
    width = template.width * unit
    height = template.height * unit
    margin = template.page_margin * unit
    gap = template.gap * unit

    columns = int((PAGE_WIDTH - 2 * margin + gap) // (width + gap))
    rows = int((PAGE_HEIGHT - 2 * margin + gap) // (height + gap))
    if columns < 1 or rows < 1:
        raise ValueError(f"Tag {template.width}x{template.height} {template.unit} does not fit on A4")

    return [
        (margin + col * (width + gap), PAGE_HEIGHT - margin - height - row * (height + gap))
        for row in range(rows)
        for col in range(columns)
    ]


def build_pdf(template: Template, tags: list[dict]) -> bytes:
    """tags — данные товаров, по одному на каждый экземпляр ценника."""
    positions = grid_positions(template)
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=A4)
    canvas.setTitle(template.name)

    for index, data in enumerate(tags):
        if index > 0 and index % len(positions) == 0:
            canvas.showPage()
        left, bottom = positions[index % len(positions)]
        draw_tag(canvas, template, data, left, bottom)

    canvas.save()
    return buffer.getvalue()
