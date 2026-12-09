"""Товары: модель и чтение из JSON-файла.

Добавление/редактирование товаров по заданию необязательно, поэтому храним их в JSON.
"""
import json
from pathlib import Path

from pydantic import BaseModel


class Installment(BaseModel):
    monthly_payment: int
    months: int


class Tariff(BaseModel):
    minutes_to_other_networks: int
    internet_gb: int


class Product(BaseModel):
    id: str
    name: str
    currency: str
    price_without_tariff: int
    price_with_tariff: int
    installment: Installment
    tariff: Tariff
    qr_data: str


class ProductRepository:
    """Читает товары из JSON. Файл перечитывается при каждом запросе,
    чтобы правки в products.json подхватывались без перезапуска."""

    def __init__(self, path: Path):
        self.path = path

    def list(self) -> list[Product]:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        return [Product.model_validate(item) for item in raw]

    def get(self, product_id: str) -> Product | None:
        return next((p for p in self.list() if p.id == product_id), None)
