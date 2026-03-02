from fastapi import FastAPI
from app.core.logging import setup_logging
from app.api.v1.router import router as v1_router

setup_logging()

app = FastAPI(title="CTOS PDF Extractor", version="1.0.0")
app.include_router(v1_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"ok": True}