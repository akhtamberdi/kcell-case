"""Отрисовка одного ценника на холсте ReportLab.

ReportLab считает координаты в пунктах (pt) от левого нижнего угла,
а в шаблоне они в мм/см от левого верхнего угла ценника — переводим здесь.
"""
from functools import lru_cache

import qrcode
from reportlab.lib.colors import HexColor
from reportlab.lib.units import cm, mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from app.config import FONTS_DIR
from app.placeholders import render_text
from app.templates import CircleElement, QrElement, RectElement, Template, TextElement

UNITS = {"mm": mm, "cm": cm}

FONT = "DejaVuSans"
FONT_BOLD = "DejaVuSans-Bold"

pdfmetrics.registerFont(TTFont(FONT, FONTS_DIR / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont(FONT_BOLD, FONTS_DIR / "DejaVuSans-Bold.ttf"))


def draw_tag(canvas: Canvas, template: Template, data: dict, left: float, bottom: float) -> None:
    """Рисует ценник, левый нижний угол которого в точке (left, bottom) на листе, в pt."""
    unit = UNITS[template.unit]
    width = template.width * unit
    height = template.height * unit
    radius = min(template.corner_radius * unit, width / 2, height / 2)

    canvas.saveState()
    canvas.translate(left, bottom)

    # всё, что выходит за границы ценника, обрезается
    clip = canvas.beginPath()
    clip.roundRect(0, 0, width, height, radius)
    canvas.clipPath(clip, stroke=0, fill=0)

    for element in template.elements:
        if isinstance(element, TextElement):
            draw_text(canvas, element, data, unit, height)
        elif isinstance(element, RectElement):
            draw_rect(canvas, element, unit, height)
        elif isinstance(element, CircleElement):
            draw_circle(canvas, element, unit, height)
        elif isinstance(element, QrElement):
            draw_qr(canvas, element, data, unit, height)

    canvas.restoreState()

    if template.cut_lines:
        canvas.saveState()
        canvas.setDash(2, 2)
        canvas.setLineWidth(0.3)
        canvas.setStrokeColor(HexColor("#999999"))
        canvas.roundRect(left, bottom, width, height, radius, stroke=1, fill=0)
        canvas.restoreState()


def set_style(canvas: Canvas, fill: str | None, stroke: str | None, stroke_width: float) -> None:
    if fill:
        canvas.setFillColor(HexColor(fill))
    if stroke:
        canvas.setStrokeColor(HexColor(stroke))
        canvas.setLineWidth(stroke_width)


MIN_FONT_SIZE = 3


def split_lines(text: str, font: str, size: float, width: float) -> list[str]:
    """Явные переносы "\\n" + автоматический перенос по словам в пределах ширины."""
    lines = []
    for paragraph in text.split("\n"):
        lines += simpleSplit(paragraph, font, size, width) or [""]
    return lines


def draw_text(canvas: Canvas, el: TextElement, data: dict, unit: float, tag_height: float) -> None:
    font = FONT_BOLD if el.bold else FONT
    width = el.width * unit
    text = render_text(el.text, data)

    size = el.font_size
    lines = split_lines(text, font, size, width)
    while el.max_lines and len(lines) > el.max_lines and size > MIN_FONT_SIZE:
        size -= 0.25
        lines = split_lines(text, font, size, width)

    canvas.setFont(font, size)
    canvas.setFillColor(HexColor(el.color))
    x = el.x * unit
    baseline = tag_height - el.y * unit - size
    for line in lines:
        if el.align == "center":
            canvas.drawCentredString(x + width / 2, baseline, line)
        elif el.align == "right":
            canvas.drawRightString(x + width, baseline, line)
        else:
            canvas.drawString(x, baseline, line)
        baseline -= size * el.line_height


def draw_rect(canvas: Canvas, el: RectElement, unit: float, tag_height: float) -> None:
    set_style(canvas, el.fill, el.stroke, el.stroke_width)
    canvas.roundRect(
        el.x * unit,
        tag_height - (el.y + el.height) * unit,
        el.width * unit,
        el.height * unit,
        el.radius * unit,
        stroke=int(el.stroke is not None),
        fill=int(el.fill is not None),
    )


def draw_circle(canvas: Canvas, el: CircleElement, unit: float, tag_height: float) -> None:
    set_style(canvas, el.fill, el.stroke, el.stroke_width)
    canvas.circle(
        el.x * unit,
        tag_height - el.y * unit,
        el.radius * unit,
        stroke=int(el.stroke is not None),
        fill=int(el.fill is not None),
    )


@lru_cache(maxsize=1024)
def qr_rows(text: str) -> tuple[tuple[tuple[int, int], ...], ...]:
    """Матрица QR в виде отрезков тёмных клеток по строкам: ((начало, длина), ...).
    Кэшируется: у копий одного товара QR одинаковый."""
    qr = qrcode.QRCode(border=0)
    qr.add_data(text)
    rows = []
    for cells in qr.get_matrix():
        runs, start = [], None
        for col, dark in enumerate([*cells, False]):
            if dark and start is None:
                start = col
            elif not dark and start is not None:
                runs.append((start, col - start))
                start = None
        rows.append(tuple(runs))
    return tuple(rows)


def draw_qr(canvas: Canvas, el: QrElement, data: dict, unit: float, tag_height: float) -> None:
    rows = qr_rows(render_text(el.data, data))
    module = el.size * unit / len(rows)
    left = el.x * unit
    top = tag_height - el.y * unit

    # один контур из горизонтальных полос вместо отдельного квадрата на каждую клетку
    path = canvas.beginPath()
    for row, runs in enumerate(rows):
        for start, length in runs:
            path.rect(left + start * module, top - (row + 1) * module, length * module, module)
    canvas.setFillColor(HexColor(el.color))
    canvas.drawPath(path, stroke=0, fill=1)
