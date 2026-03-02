from fastapi import APIRouter
from app.api.v1.endpoints.extract import router as extract_router

router = APIRouter()
router.include_router(extract_router, prefix="/ctos", tags=["CTOS"])