import logging
from fastapi import APIRouter, UploadFile, File, HTTPException

from app.core.config import settings
from app.services.pdf_reader import extract_text_from_pdf_bytes
from app.services.extractor import CTOSExtractorService

from app.services.scoring import score_ctos_report  # NEW

logger = logging.getLogger(__name__)
router = APIRouter()
svc = CTOSExtractorService()


def _validate_pdf(file: UploadFile, pdf_bytes: bytes) -> None:
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    max_bytes = settings.MAX_PDF_MB * 1024 * 1024
    if len(pdf_bytes) > max_bytes:
        raise HTTPException(status_code=413, detail=f"PDF too large. Max {settings.MAX_PDF_MB}MB.")


def _extract_text_or_422(pdf_bytes: bytes) -> str:
    text = extract_text_from_pdf_bytes(pdf_bytes)
    if not text:
        raise HTTPException(status_code=422, detail="No extractable text found in PDF (might be scanned).")
    return text


@router.post("/extract")
async def extract_ctos(file: UploadFile = File(...)):
    pdf_bytes = await file.read()
    _validate_pdf(file, pdf_bytes)

    try:
        text = _extract_text_or_422(pdf_bytes)

        # Now returns CTOSReport (full schema)
        report = svc.extract(text)
        return report.model_dump()

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Extraction failed")
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


@router.post("/extract-and-score")
async def extract_and_score(file: UploadFile = File(...)):
    pdf_bytes = await file.read()
    _validate_pdf(file, pdf_bytes)

    try:
        text = _extract_text_or_422(pdf_bytes)

        # Same extraction (full schema)
        report = svc.extract(text)

        # Score on the same validated CTOSReport object
        scoring = score_ctos_report(report)

        return {
            "extracted": report.model_dump(),
            "scoring": scoring.model_dump(),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Extract-and-score failed")
        raise HTTPException(status_code=500, detail=f"Extract-and-score failed: {str(e)}")