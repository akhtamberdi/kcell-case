"""Интеграционные тесты: запрос к API → настоящий PDF → проверяем, что внутри."""
import json

import pytest

from tests.pdf_tools import page_sizes_mm, page_texts, read_qr_codes

SAMSUNG = "samsung-galaxy-s25-fe-128-white"
IPHONE = "apple-iphone-18-pro-max-256-burgundy"
AIRPODS = "apple-airpods-5-white"


def render(client, template_id, items, **options):
    response = client.post("/render", json={"template_id": template_id, "items": items, **options})
    assert response.status_code == 200, response.text
    return response.content


@pytest.mark.parametrize(
    ("template_id", "expected"),
    [
        ("qr-small", ["Samsung Galaxy S25 FE"]),
        ("installment", ["Samsung Galaxy S25 FE 5G White, 128 GB", "69 166 x 6", "120мин", "30 ГБ",
                         "414 996 ₸", "414 990 ₸", "0 - 0 - 6", "Басқа желілерге", "Без тарифа"]),
        ("promo", ["Samsung Galaxy S25 FE 5G White, 128 GB", "В КОМПЛЕКТЕ", "ДЕШЕВЛЕ", "KCELL"]),
    ],
)
def test_pdf_contains_product_data(client, template_id, expected):
    text = page_texts(render(client, template_id, [{"product_id": SAMSUNG}]))[0]
    for fragment in expected:
        assert fragment in text


def test_pages_are_a4(client):
    pdf = render(client, "promo", [{"product_id": SAMSUNG, "copies": 20}])
    assert page_sizes_mm(pdf) == [(210, 297)] * 3  # 9 ценников на лист


def test_tags_fill_pages_in_order(client):
    # qr-small: 63 ценника на лист; 60 Samsung + 10 AirPods
    pdf = render(client, "qr-small", [{"product_id": SAMSUNG, "copies": 60}, {"product_id": AIRPODS, "copies": 10}])
    first, second = page_texts(pdf)
    assert first.count("Samsung") == 60 and first.count("AirPods") == 3
    assert second.count("Samsung") == 0 and second.count("AirPods") == 7


@pytest.mark.parametrize("template_id", ["qr-small", "installment", "promo"])
def test_qr_codes_are_scannable(client, template_id):
    products = {p["id"]: p["qr_data"] for p in client.get("/products").json()}
    pdf = render(client, template_id, [{"product_id": product_id} for product_id in products])
    assert sorted(read_qr_codes(pdf)) == sorted(products.values())


def test_template_lifecycle(client):
    """Создать шаблон через API → он сохранился файлом → печать по нему → изменить → печать изменилась."""
    template = {
        "id": "integration-tag",
        "name": "Интеграционный",
        "unit": "cm",
        "width": 6,
        "height": 4,
        "elements": [
            {"type": "text", "x": 0.2, "y": 0.2, "width": 5.6, "text": "Цена: {price_without_tariff|money} ₸"},
            {"type": "qr", "x": 3.5, "y": 1.5, "size": 2.2, "data": "{id}"},
        ],
    }
    assert client.put("/templates/integration-tag", json=template).status_code == 200

    saved_file = client.app_templates_dir / "integration-tag.json"
    assert json.loads(saved_file.read_text(encoding="utf-8"))["unit"] == "cm"
    assert "integration-tag" in [t["id"] for t in client.get("/templates").json()]

    pdf = render(client, "integration-tag", [{"product_id": AIRPODS}])
    assert "Цена: 95 990 ₸" in page_texts(pdf)[0]
    assert read_qr_codes(pdf) == [AIRPODS]

    template["elements"][0]["text"] = "Рассрочка {installment.months} мес"
    client.put("/templates/integration-tag", json=template)
    assert "Рассрочка 12 мес" in page_texts(render(client, "integration-tag", [{"product_id": AIRPODS}]))[0]

    assert client.delete("/templates/integration-tag").status_code == 204
    assert not saved_file.exists()
    assert client.post("/render", json={"template_id": "integration-tag", "items": [{"product_id": AIRPODS}]}).status_code == 404


def test_delete_unknown_template(client):
    assert client.delete("/templates/nope").status_code == 404
    assert client.delete("/templates/..%2Fapp").status_code == 404


def test_long_name_is_shrunk_to_fit(client):
    # max_lines=1 в installment: длинное название AirPods остаётся одной строкой
    text = page_texts(render(client, "installment", [{"product_id": AIRPODS}]))[0]
    assert "Apple AirPods 5 with Wireless Charging Case White" in text.splitlines()


def test_preview_matches_render(client):
    body = {"template_id": "installment", "items": [{"product_id": IPHONE, "copies": 3}]}
    preview = client.post("/preview", json=body).content
    assert page_texts(preview) == page_texts(render(client, body["template_id"], body["items"]))
