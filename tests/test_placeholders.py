import pytest

from app.placeholders import money, render_text

DATA = {"name": "iPhone", "price": 909990, "installment": {"months": 12}}


def test_money_format():
    assert money(909990) == "909 990"
    assert money(990) == "990"


def test_plain_and_nested_fields():
    assert render_text("{name}: 0 - 0 - {installment.months}", DATA) == "iPhone: 0 - 0 - 12"


def test_filter():
    assert render_text("{price|money} ₸", DATA) == "909 990 ₸"


def test_text_without_placeholders():
    assert render_text("В КОМПЛЕКТЕ ДЕШЕВЛЕ", DATA) == "В КОМПЛЕКТЕ ДЕШЕВЛЕ"


def test_unknown_field():
    with pytest.raises(KeyError, match="nope"):
        render_text("{nope}", DATA)


def test_unknown_filter():
    with pytest.raises(KeyError, match="bad"):
        render_text("{price|bad}", DATA)
