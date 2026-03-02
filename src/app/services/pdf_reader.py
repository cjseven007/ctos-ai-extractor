from pypdf import PdfReader


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    reader = PdfReader(io_bytes := __import__("io").BytesIO(pdf_bytes))
    parts = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        parts.append(f"\n--- PAGE {i+1} ---\n{text}")
    return "\n".join(parts).strip()