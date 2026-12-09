"""Шаблоны ценников: модель и хранение в виде JSON-файлов в папке templates/.

Все размеры и координаты задаются в единицах шаблона (`unit`: mm или cm).
Начало координат — левый верхний угол ценника, ось Y направлена вниз.
Размер шрифта — в пунктах (pt), как принято в типографике.
"""
import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, Field

Color = str  # HEX, например "#7B2CBF"


class TextElement(BaseModel):
    type: Literal["text"]
    x: float
    y: float
    width: float  # текст переносится по словам в пределах этой ширины
    text: str  # может содержать подстановки: "{name}", "{price_with_tariff|money}"
    font_size: float = 10
    bold: bool = False
    color: Color = "#000000"
    align: Literal["left", "center", "right"] = "left"
    line_height: float = 1.2  # множитель от font_size
    max_lines: int | None = Field(default=None, ge=1)  # если не влезает — шрифт уменьшается


class RectElement(BaseModel):
    type: Literal["rect"]
    x: float
    y: float
    width: float
    height: float
    fill: Color | None = None
    stroke: Color | None = None
    stroke_width: float = 0.5  # pt
    radius: float = 0  # скругление углов


class CircleElement(BaseModel):
    type: Literal["circle"]
    x: float  # центр
    y: float
    radius: float
    fill: Color | None = None
    stroke: Color | None = None
    stroke_width: float = 0.5


class QrElement(BaseModel):
    type: Literal["qr"]
    x: float
    y: float
    size: float
    data: str = "{qr_data}"
    color: Color = "#000000"


Element = Annotated[
    TextElement | RectElement | CircleElement | QrElement,
    Field(discriminator="type"),
]


class Template(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9_-]+$")  # id = имя файла, поэтому без "/" и ".."
    name: str
    unit: Literal["mm", "cm"] = "mm"
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    page_margin: float = 5  # поля листа A4
    gap: float = 0  # расстояние между ценниками
    cut_lines: bool = True  # пунктирная рамка для резки
    corner_radius: float = Field(default=0, ge=0)  # скругление углов ценника, 0 — прямые
    elements: list[Element] = []


class TemplateRepository:
    """Каждый шаблон — отдельный файл templates/<id>.json.
    Новый шаблон = новый файл (или POST /templates), код менять не нужно."""

    def __init__(self, directory: Path):
        self.directory = directory

    def list(self) -> list[Template]:
        files = sorted(self.directory.glob("*.json"))
        return [Template.model_validate_json(f.read_text(encoding="utf-8")) for f in files]

    def get(self, template_id: str) -> Template | None:
        return next((t for t in self.list() if t.id == template_id), None)

    def delete(self, template_id: str) -> bool:
        path = self.directory / f"{template_id}.json"
        if self.get(template_id) is None or not path.exists():
            return False
        path.unlink()
        return True

    def save(self, template: Template) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / f"{template.id}.json"
        data = template.model_dump(exclude_none=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
