from fastapi import FastAPI, HTTPException

from app.config import PRODUCTS_FILE, TEMPLATES_DIR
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


@app.put("/templates/{template_id}", response_model=Template)
def save_template(template_id: str, template: Template) -> Template:
    """Создать или обновить шаблон."""
    if template.id != template_id:
        raise HTTPException(status_code=400, detail="Template id in URL and body must match")
    templates.save(template)
    return template
