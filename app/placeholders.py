"""Подстановка данных товара в текст шаблона.

"{name}"                     -> "Apple AirPods 5 ..."
"{installment.months}"       -> "12"          (вложенные поля через точку)
"{price_with_tariff|money}"  -> "96 012"      (фильтр после "|")
"""
import re

PLACEHOLDER = re.compile(r"\{([\w.]+)(?:\|(\w+))?\}")


def money(value) -> str:
    return f"{int(value):,}".replace(",", " ")


FILTERS = {
    "money": money,
    "upper": lambda value: str(value).upper(),
}


def get_field(data: dict, path: str):
    value = data
    for key in path.split("."):
        if not isinstance(value, dict) or key not in value:
            raise KeyError(f"Unknown field '{path}'")
        value = value[key]
    return value


def render_text(text: str, data: dict) -> str:
    def replace(match: re.Match) -> str:
        field, filter_name = match.groups()
        value = get_field(data, field)
        if filter_name:
            if filter_name not in FILTERS:
                raise KeyError(f"Unknown filter '{filter_name}'")
            value = FILTERS[filter_name](value)
        return str(value)

    return PLACEHOLDER.sub(replace, text)
