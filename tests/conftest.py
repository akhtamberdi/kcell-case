import re
import shutil

import pytest
from fastapi.testclient import TestClient

from app import main
from app.config import TEMPLATES_DIR


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Клиент API, который работает с копией шаблонов во временной папке."""
    shutil.copytree(TEMPLATES_DIR, tmp_path, dirs_exist_ok=True)
    monkeypatch.setattr(main.templates, "directory", tmp_path)
    client = TestClient(main.app)
    client.app_templates_dir = tmp_path
    return client


def count_pages(pdf: bytes) -> int:
    return len(re.findall(rb"/Type /Page\b", pdf))
