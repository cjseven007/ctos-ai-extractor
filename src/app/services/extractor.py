import json
from app.schemas.ctos_full import CTOSReport
from app.services.llm import AzureLLMClient

SYSTEM_PROMPT = """You are an information extraction engine for CTOS-style Malaysia company reports.
You must return ONLY valid JSON that matches the provided JSON schema.

Rules:
- If a field is not found, set it to null (or empty list for arrays).
- Do not hallucinate. Do not invent names, numbers, dates, or entities.
- Use numbers (not strings) for numeric fields whenever possible.
- Keep arrays even if empty.
"""

def build_user_prompt(pdf_text: str, schema_dict: dict) -> str:
    return f"""
Extract the required CTOS fields from the PDF text below.

JSON SCHEMA (you MUST match this shape exactly):
{json.dumps(schema_dict, indent=2)}

PDF TEXT:
{pdf_text}
""".strip()


class CTOSExtractorService:
    def __init__(self) -> None:
        self.llm = AzureLLMClient()

    def extract(self, pdf_text: str) -> CTOSReport:
        schema_dict = CTOSReport.model_json_schema()

        user_prompt = build_user_prompt(pdf_text=pdf_text, schema_dict=schema_dict)
        data = self.llm.extract_json(system_prompt=SYSTEM_PROMPT, user_prompt=user_prompt)

        # Validate + coerce into your typed schema
        return CTOSReport.model_validate(data)