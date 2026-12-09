import pytest

from app.config import TEMPLATES_DIR
from tests.conftest import count_pages

PRODUCT = "apple-airpods-5-white"
SAMPLE_TEMPLATES = sorted(path.stem for path in TEMPLATES_DIR.glob("*.json"))


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_web_pages(client):
    assert "Генератор ценников" in client.get("/").text
    assert "Редактор шаблонов" in client.get("/editor").text


def test_products(client):
    products = client.get("/products").json()
    assert len(products) == 3
    assert client.get(f"/products/{PRODUCT}").json()["installment"]["months"] == 12
    assert client.get("/products/nope").status_code == 404


def test_templates_list(client):
    ids = [t["id"] for t in client.get("/templates").json()]
    assert ids == SAMPLE_TEMPLATES
    assert client.get("/templates/nope").status_code == 404


def test_save_new_template(client):
    template = client.get("/templates/qr-small").json() | {"id": "my-tag", "name": "Мой", "unit": "cm", "width": 3}
    assert client.put("/templates/my-tag", json=template).status_code == 200
    assert client.get("/templates/my-tag").json()["width"] == 3


def test_save_template_validation(client):
    template = client.get("/templates/qr-small").json()
    assert client.put("/templates/other", json=template).status_code == 400  # id в URL и теле не совпадают
    assert client.put("/templates/x", json=template | {"id": "x", "width": -1}).status_code == 422
    assert client.put("/templates/x", json=template | {"id": "x", "elements": [{"type": "star"}]}).status_code == 422


@pytest.mark.parametrize("template_id", SAMPLE_TEMPLATES)
def test_render_every_sample_template(client, template_id):
    items = [{"product_id": p["id"], "copies": 2} for p in client.get("/products").json()]
    response = client.post("/render", json={"template_id": template_id, "items": items})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_render_many_copies_spans_pages(client):
    # qr-small: 7 x 9 = 63 ценника на лист
    response = client.post("/render", json={"template_id": "qr-small", "items": [{"product_id": PRODUCT, "copies": 64}]})
    assert count_pages(response.content) == 2
    assert response.headers["content-disposition"].startswith("attachment")


def test_gap_override_in_request(client):
    # qr-small встык помещается 7 x 9 = 63 на лист; с зазором 5 мм — 6 x 8 = 48
    body = {"template_id": "qr-small", "items": [{"product_id": PRODUCT, "copies": 63}]}
    assert count_pages(client.post("/render", json=body | {"gap": 0}).content) == 1
    assert count_pages(client.post("/render", json=body | {"gap": 5}).content) == 2
    assert client.post("/render", json=body | {"gap": -1}).status_code == 422
    assert client.get("/templates/qr-small").json()["gap"] == 1  # шаблон не изменился


def test_corner_radius_override(client):
    body = {"template_id": "promo", "items": [{"product_id": PRODUCT}]}
    assert client.post("/preview", json=body | {"corner_radius": 3}).status_code == 200
    assert client.post("/preview", json=body | {"corner_radius": 1000}).status_code == 200  # ограничивается половиной стороны
    assert client.post("/preview", json=body | {"corner_radius": -1}).status_code == 422


def test_page_count_headers(client):
    # installment: 2 x 4 = 8 ценников на лист, 20 копий -> 3 листа
    response = client.post("/render", json={"template_id": "installment", "items": [{"product_id": PRODUCT, "copies": 20}]})
    assert response.headers["x-tags-per-page"] == "8"
    assert response.headers["x-pages"] == "3"
    assert count_pages(response.content) == 3


def test_preview_is_inline(client):
    response = client.post("/preview", json={"template_id": "promo", "items": [{"product_id": PRODUCT}]})
    assert response.status_code == 200
    assert response.headers["content-disposition"].startswith("inline")


def test_preview_unsaved_template(client):
    draft = client.get("/templates/qr-small").json() | {"id": "draft"}
    response = client.post("/preview", json={"template_id": "draft", "template": draft, "items": [{"product_id": PRODUCT}]})
    assert response.status_code == 200
    assert client.get("/templates/draft").status_code == 404


def test_render_errors(client):
    def render(body):
        return client.post("/render", json=body).status_code

    assert render({"template_id": "nope", "items": [{"product_id": PRODUCT}]}) == 404
    assert render({"template_id": "promo", "items": [{"product_id": "nope"}]}) == 404
    assert render({"template_id": "promo", "items": [{"product_id": PRODUCT, "copies": 0}]}) == 422
    assert render({"template_id": "promo", "items": []}) == 422


def test_template_with_unknown_field_returns_422(client):
    broken = client.get("/templates/qr-small").json()
    broken["elements"][0]["text"] = "{unknown_field}"
    response = client.post("/preview", json={"template_id": "x", "template": broken, "items": [{"product_id": PRODUCT}]})
    assert response.status_code == 422
    assert "unknown_field" in response.json()["detail"]
