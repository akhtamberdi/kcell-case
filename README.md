# Конструктор ценников

Backend-сервис на FastAPI: создаёт ценники по настраиваемым шаблонам и собирает PDF для печати на листах A4.

- Шаблоны — JSON-файлы в `templates/`: новый шаблон добавляется без изменения кода.
- Размеры в `mm` или `cm`, положение каждого элемента (текст, цена, характеристики, QR) задаётся координатами.
- Любое количество товаров и копий, автоматический перенос на следующие листы.
- Веб-интерфейс с предпросмотром PDF без скачивания.
- Графический редактор шаблонов с перетаскиванием элементов.

Задание: [price-tag-generator-winter-camp-2026](https://github.com/zfazylz/price-tag-generator-winter-camp-2026).

## Запуск

```bash
docker compose up --build
```

- Интерфейс с предпросмотром: http://localhost:8000
- Редактор шаблонов: http://localhost:8000/editor
- Документация API (Swagger): http://localhost:8000/docs

### Тесты

```bash
docker compose --profile test run --rm tests   # unit + интеграционные
docker compose --profile test run --rm e2e     # e2e против запущенного контейнера api
```

- **Unit** (`test_placeholders.py`, `test_pdf.py`): подстановки, сетка на листе, перенос на листы, мм и см.
- **API** (`test_api.py`, `test_auth.py`): эндпоинты, валидация, коды ошибок, вход.
- **Интеграционные** (`test_integration.py`): разбирают готовый PDF. Проверяют тексты и цены на ценнике, размер листа A4, порядок ценников по листам и казахские буквы. Отрисовывают страницу в картинку и **сканируют QR-коды**. Проходят полный цикл шаблона: создать → напечатать → изменить → удалить.
- **E2E** (`tests/e2e`): те же сценарии по HTTP против живого сервиса, например задеплоенного: `BASE_URL=https://... E2E_ADMIN_PASSWORD=... pytest tests/e2e`. Без `BASE_URL` эти тесты пропускаются.

<details>
<summary>Без Docker (Python 3.10+)</summary>

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
pytest
```
</details>

### Вход для редактирования

Печать и предпросмотр доступны всем. Редактор и сохранение шаблонов (`PUT /templates/{id}`) требуют входа (HTTP Basic), если задан пароль:

```bash
ADMIN_USER=admin ADMIN_PASSWORD=secret docker compose up --build
```

Без `ADMIN_PASSWORD` вход выключен, это удобно для локальной разработки.

### Деплой на Render

В репозитории есть `render.yaml`. На [render.com](https://render.com): **New → Blueprint** → выбрать репозиторий → задать `ADMIN_PASSWORD` → **Deploy**. Render соберёт сервис из `Dockerfile`.

На бесплатном тарифе нет постоянного диска, поэтому шаблоны, созданные в редакторе, сбрасываются при перезапуске сервиса. Шаблоны из `templates/` в репозитории есть всегда. Для постоянного хранения можно подключить к сервису Render Disk и смонтировать его в `/app/templates`.

## API

| Метод | Путь | Описание |
|---|---|---|
| GET | `/products` | список товаров |
| GET | `/products/{id}` | товар |
| GET | `/templates` | список шаблонов |
| GET | `/templates/{id}` | шаблон |
| PUT | `/templates/{id}` | создать или обновить шаблон (нужен вход) |
| DELETE | `/templates/{id}` | удалить шаблон (нужен вход) |
| POST | `/render` | PDF для скачивания |
| POST | `/preview` | тот же PDF для просмотра в браузере (`inline`); принимает и несохранённый шаблон в поле `template` |

Пример:

```bash
curl -X POST http://localhost:8000/render \
  -H "Content-Type: application/json" \
  -d '{"template_id": "installment", "items": [
        {"product_id": "samsung-galaxy-s25-fe-128-white", "copies": 5},
        {"product_id": "apple-airpods-5-white", "copies": 10}
      ]}' \
  -o price-tags.pdf
```

Необязательные поля `gap` (зазор между ценниками), `corner_radius` (скругление углов, `0` — прямые) и `cut_lines` (линии реза) переопределяют значения шаблона только для этой печати. Например, `"gap": 0` ставит ценники встык, и соседние ценники режутся по одной общей линии.

## Шаблоны

В `templates/` три примера по образцам из задания:

| Шаблон | Размер | На листе A4 |
|---|---|---|
| `qr-small` — название и QR | 25.4 × 27.9 мм | 63 |
| `installment` — рассрочка, тариф, цены, QR в телефоне | 84.5 × 67.5 мм | 8 |
| `promo` — «смартфон + тариф», QR в телефоне | 60 × 85 мм | 9 |

Чтобы добавить шаблон, положите JSON-файл в `templates/` (папка смонтирована в контейнер), отправьте его в `PUT /templates/{id}` или создайте в редакторе.

**Редактор** (`/editor`): элементы перетаскиваются мышью, синий квадрат меняет размер, Ctrl+клик (или Shift+клик) выделяет несколько элементов (например, все части телефона), стрелки сдвигают на 0.1, Delete удаляет. Свойства редактируются в панели справа. Предпросмотр PDF рисует бэкенд (`POST /preview` с несохранённым шаблоном), а кнопка «Сохранить» вызывает `PUT /templates/{id}`.

### Формат

```json
{
  "id": "my-tag",
  "name": "Мой ценник",
  "unit": "mm",
  "width": 60,
  "height": 40,
  "page_margin": 10,
  "gap": 0,
  "cut_lines": true,
  "corner_radius": 0,
  "elements": [
    {"type": "text", "x": 2, "y": 2, "width": 56, "text": "{name}", "font_size": 8, "bold": true, "align": "center", "max_lines": 2},
    {"type": "text", "x": 2, "y": 30, "width": 30, "text": "{price_without_tariff|money} ₸", "font_size": 12},
    {"type": "qr", "x": 40, "y": 18, "size": 18}
  ]
}
```

Все координаты и размеры задаются в единицах `unit` (`mm` или `cm`) от левого верхнего угла ценника. Размер шрифта задаётся в пунктах.

| Элемент | Поля |
|---|---|
| `text` | `x`, `y`, `width`, `text`, `font_size`, `bold`, `color`, `align` (`left`/`center`/`right`), `line_height`, `max_lines` |
| `rect` | `x`, `y`, `width`, `height`, `fill`, `stroke`, `stroke_width`, `radius` |
| `circle` | `x`, `y` (центр), `radius`, `fill`, `stroke`, `stroke_width` |
| `qr` | `x`, `y`, `size`, `color`, `data` (по умолчанию `{qr_data}`) |

- Текст переносится по словам в пределах `width` и по `\n`. Если задан `max_lines` и текст не помещается, шрифт уменьшается.
- Всё, что выходит за границы ценника, обрезается (с учётом скругления углов `corner_radius`).
- Подстановки: `{name}`, вложенные поля через точку `{installment.months}`, фильтры `{price_with_tariff|money}` → `414 996` и `|upper`.
- Неизвестное поле в шаблоне даёт ошибку 422 с его названием.

## Структура

```
app/
  main.py          API
  auth.py          вход для редактирования (HTTP Basic)
  products.py      товары (чтение data/products.json)
  templates.py     модель шаблона (Pydantic) и хранение в templates/*.json
  placeholders.py  подстановка данных товара в текст
  renderer.py      отрисовка одного ценника (ReportLab)
  pdf.py           раскладка по листам A4
  static/          веб-интерфейс: печать (index.html) и редактор (editor.html)
  fonts/           DejaVu Sans: кириллица, казахские буквы, знак ₸
data/products.json
templates/         шаблоны
tests/
```

## Решения и упрощения

- Товары хранятся в JSON. Добавлять и редактировать их по заданию не обязательно.
- Шрифт DejaVu Sans лежит в репозитории: стандартные шрифты PDF не поддерживают кириллицу, казахские буквы и знак ₸.
- QR рисуется векторными квадратами, поэтому его цвет можно задать любым и при печати он не размывается.
- Иконки из образцов (трубка, глобус, Trade-In) не повторяются: элемента «картинка» в шаблонах нет.
