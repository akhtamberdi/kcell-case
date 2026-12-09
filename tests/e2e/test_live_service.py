"""E2E-тесты против запущенного сервиса по HTTP (Docker или задеплоенный).

    BASE_URL=http://localhost:8000 pytest tests/e2e
    docker compose --profile test run --rm e2e

Без BASE_URL тесты пропускаются. Если на сервере включён вход, передайте E2E_ADMIN_PASSWORD.
"""
import os
import uuid

import httpx
import pytest

from tests.pdf_tools import page_texts, read_qr_codes

BASE_URL = os.getenv("BASE_URL")
ADMIN = (os.getenv("E2E_ADMIN_USER", "admin"), os.getenv("E2E_ADMIN_PASSWORD", ""))

pytestmark = pytest.mark.skipif(not BASE_URL, reason="BASE_URL is not set")


@pytest.fixture(scope="module")
def http():
    with httpx.Client(base_url=BASE_URL, timeout=60) as client:  # Render может «просыпаться» до минуты
        yield client


@pytest.fixture(scope="module")
def products(http):
    return http.get("/products").json()


def test_service_is_up(http):
    assert http.get("/health").json() == {"status": "ok"}
    assert http.get("/").status_code == 200
    assert http.get("/docs").status_code == 200


def test_print_every_template(http, products):
    items = [{"product_id": p["id"], "copies": 1} for p in products]
    for template in http.get("/templates").json():
        response = http.post("/render", json={"template_id": template["id"], "items": items})
        assert response.status_code == 200, template["id"]
        assert response.headers["content-type"] == "application/pdf"
        assert sorted(read_qr_codes(response.content)) == sorted(p["qr_data"] for p in products), template["id"]


def test_preview_opens_in_browser(http, products):
    response = http.post("/preview", json={"template_id": "installment", "items": [{"product_id": products[0]["id"]}]})
    assert response.headers["content-disposition"].startswith("inline")


def test_editing_requires_login_when_enabled(http):
    if not ADMIN[1]:
        pytest.skip("E2E_ADMIN_PASSWORD is not set")
    assert http.get("/editor").status_code == 401
    assert http.get("/editor", auth=ADMIN).status_code == 200


def test_create_print_delete_template(http, products):
    template_id = f"e2e-{uuid.uuid4().hex[:8]}"
    template = {
        "id": template_id, "name": "E2E", "width": 50, "height": 30,
        "elements": [{"type": "text", "x": 2, "y": 2, "width": 46, "text": "E2E {price_with_tariff|money} ₸"}],
    }
    auth = ADMIN if ADMIN[1] else None
    assert http.put(f"/templates/{template_id}", json=template, auth=auth).status_code == 200
    try:
        product = products[0]
        pdf = http.post("/render", json={"template_id": template_id, "items": [{"product_id": product["id"]}]}).content
        price = f"{product['price_with_tariff']:,}".replace(",", " ")
        assert f"E2E {price} ₸" in page_texts(pdf)[0]
    finally:
        assert http.delete(f"/templates/{template_id}", auth=auth).status_code == 204
    assert http.get(f"/templates/{template_id}").status_code == 404
