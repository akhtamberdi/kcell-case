import pytest

from app import auth


@pytest.fixture
def with_password(monkeypatch):
    monkeypatch.setattr(auth, "ADMIN_USER", "admin")
    monkeypatch.setattr(auth, "ADMIN_PASSWORD", "secret")


def test_no_password_means_no_login(client):
    template = client.get("/templates/qr-small").json()
    assert client.put("/templates/qr-small", json=template).status_code == 200
    assert client.get("/editor").status_code == 200


def test_editing_requires_login(client, with_password):
    template = client.get("/templates/qr-small").json()

    response = client.put("/templates/qr-small", json=template)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Basic"
    assert client.get("/editor").status_code == 401
    assert client.put("/templates/qr-small", json=template, auth=("admin", "wrong")).status_code == 401

    assert client.put("/templates/qr-small", json=template, auth=("admin", "secret")).status_code == 200
    assert client.get("/editor", auth=("admin", "secret")).status_code == 200


def test_printing_is_public(client, with_password):
    assert client.get("/").status_code == 200
    body = {"template_id": "promo", "items": [{"product_id": "apple-airpods-5-white"}]}
    assert client.post("/render", json=body).status_code == 200
    assert client.post("/preview", json=body).status_code == 200
