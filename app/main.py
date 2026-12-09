import math

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.auth import require_admin
from app.config import PRODUCTS_FILE, STATIC_DIR, TEMPLATES_DIR
from app.pdf import build_pdf, grid_positions
from app.products import Product, ProductRepository
from app.templates import Template, TemplateRepository

app = FastAPI(title="Price Tag Generator", version="1.0.0")

products = ProductRepository(PRODUCTS_FILE)
templates = TemplateRepository(TEMPLATES_DIR)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/products", response_model=list[Product])
def list_products() -> list[Product]:
    return products.list()


@app.get("/products/{product_id}", response_model=Product)
def get_product(product_id: str) -> Product:
    product = products.get(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product '{product_id}' not found")
    return product


@app.get("/templates", response_model=list[Template])
def list_templates() -> list[Template]:
    return templates.list()


@app.get("/templates/{template_id}", response_model=Template)
def get_template(template_id: str) -> Template:
    template = templates.get(template_id)
    if template is None:
        raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")
    return template


@app.put("/templates/{template_id}", response_model=Template, dependencies=[Depends(require_admin)])
def save_template(template_id: str, template: Template) -> Template:
    """Создать или обновить шаблон."""
    if template.id != template_id:
        raise HTTPException(status_code=400, detail="Template id in URL and body must match")
    templates.save(template)
    return template


@app.delete("/templates/{template_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_template(template_id: str) -> None:
    if not templates.delete(template_id):
        raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")


class RenderItem(BaseModel):
    product_id: str
    copies: int = Field(default=1, ge=1, le=1000)


class RenderRequest(BaseModel):
    template_id: str
    items: list[RenderItem] = Field(min_length=1)
    # переопределяют значения из шаблона только для этой печати (gap — в единицах шаблона)
    gap: float | None = Field(default=None, ge=0)
    cut_lines: bool | None = None
    corner_radius: float | None = Field(default=None, ge=0)


class PreviewRequest(RenderRequest):
    template: Template | None = None  # несохранённый шаблон (из редактора); если задан, template_id не нужен


def make_pdf(template: Template | None, request: RenderRequest, disposition: str) -> Response:
    if template is None:
        template = templates.get(request.template_id)
    if template is None:
        raise HTTPException(status_code=404, detail=f"Template '{request.template_id}' not found")

    overrides = {"gap": request.gap, "cut_lines": request.cut_lines, "corner_radius": request.corner_radius}
    template = template.model_copy(update={k: v for k, v in overrides.items() if v is not None})

    tags = []
    for item in request.items:
        product = products.get(item.product_id)
        if product is None:
            raise HTTPException(status_code=404, detail=f"Product '{item.product_id}' not found")
        tags += [product.model_dump()] * item.copies

    try:
        pdf = build_pdf(template, tags)
        per_page = len(grid_positions(template))
    except (KeyError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error))

    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'{disposition}; filename="price-tags.pdf"',
            "X-Tags-Per-Page": str(per_page),
            "X-Pages": str(math.ceil(len(tags) / per_page)),
        },
    )


@app.post("/render", response_class=Response)
def render(request: RenderRequest) -> Response:
    """PDF с ценниками на листах A4 (скачивание). Каждый товар печатается `copies` раз."""
    return make_pdf(None, request, "attachment")


@app.post("/preview", response_class=Response)
def preview(request: PreviewRequest) -> Response:
    """Тот же PDF, но открывается в браузере, а не скачивается."""
    return make_pdf(request.template, request, "inline")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/editor", include_in_schema=False, dependencies=[Depends(require_admin)])
def editor() -> FileResponse:
    return FileResponse(STATIC_DIR / "editor.html")
