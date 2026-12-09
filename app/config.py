"""Пути к данным. Можно переопределить переменными окружения (удобно для Docker и тестов)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

PRODUCTS_FILE = Path(os.getenv("PRODUCTS_FILE", BASE_DIR / "data" / "products.json"))
TEMPLATES_DIR = Path(os.getenv("TEMPLATES_DIR", BASE_DIR / "templates"))
FONTS_DIR = Path(os.getenv("FONTS_DIR", BASE_DIR / "app" / "fonts"))
STATIC_DIR = BASE_DIR / "app" / "static"
