from fastapi import FastAPI

app = FastAPI(title="Price Tag Generator")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
