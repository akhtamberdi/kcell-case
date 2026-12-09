from fastapi import FastAPI, HTTPException

from app.config import PRODUCTS_FILE
from app.products import Product, ProductRepository

app = FastAPI(title="Price Tag Generator", version="1.0.0")

products = ProductRepository(PRODUCTS_FILE)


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
