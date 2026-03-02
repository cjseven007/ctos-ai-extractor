import json
import logging
from openai import AzureOpenAI
from app.core.config import settings

logger = logging.getLogger(__name__)


class AzureLLMClient:
    def __init__(self) -> None:
        self.client = AzureOpenAI(
            api_version=settings.AZURE_OPENAI_API_VERSION,
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
        )
        self.deployment = settings.AZURE_OPENAI_DEPLOYMENT

    def extract_json(self, system_prompt: str, user_prompt: str) -> dict:
        """
        Returns a Python dict. We try strict JSON output. If the model returns extra text,
        we attempt to recover JSON robustly.
        """
        response = self.client.chat.completions.create(
            model=self.deployment,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            top_p=1.0,
            max_tokens=4096,
            # If your Azure deployment supports it, you can try:
            # response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content or ""
        logger.info("LLM raw response length=%s", len(content))

        # Best effort: parse JSON even if wrapped with text
        return _safe_json_loads(content)


def _safe_json_loads(text: str) -> dict:
    text = text.strip()

    # direct parse
    try:
        return json.loads(text)
    except Exception:
        pass

    # find first {...} block
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        return json.loads(candidate)

    raise ValueError("Model did not return valid JSON.")