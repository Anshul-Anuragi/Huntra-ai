import json
import logging
from typing import Any, Dict, Optional
import httpx

from app.ai.base import BaseAIProvider
from app.ai.prompt import SYSTEM_PROMPT, build_evaluation_prompt
from app.ai.schemas import Stage2AIEvaluation

logger = logging.getLogger(__name__)


class GeminiProvider(BaseAIProvider):
    """
    Google Gemini Generative AI provider using asynchronous HTTP requests with structured JSON mode.
    """

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-1.5-flash",
        timeout: float = 10.0,
    ):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    async def evaluate_match(
        self,
        opportunity_data: Dict[str, Any],
        user_preference_data: Dict[str, Any],
    ) -> Stage2AIEvaluation:
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured. Stage-2 AI evaluation requires a valid API key.")

        url = f"{self.BASE_URL}/{self.model}:generateContent?key={self.api_key}"
        user_prompt = build_evaluation_prompt(user_preference_data, opportunity_data)

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": f"{SYSTEM_PROMPT}\n\n{user_prompt}"}
                    ]
                }
            ],
            "generationConfig": {
                "response_mime_type": "application/json",
                "temperature": 0.2,
            },
        }

        headers = {
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload, headers=headers)
                
                if response.status_code == 429:
                    raise RuntimeError("Gemini API rate limit exceeded (HTTP 429).")
                elif response.status_code in (401, 403):
                    raise RuntimeError(f"Gemini API authentication failed (HTTP {response.status_code}). Check GEMINI_API_KEY.")
                
                response.raise_for_status()
                response_json = response.json()

        except httpx.TimeoutException as exc:
            logger.error(f"Gemini API call timed out after {self.timeout}s: {exc}")
            raise RuntimeError(f"Gemini API request timed out after {self.timeout}s") from exc
        except httpx.HTTPStatusError as exc:
            logger.error(f"Gemini API returned HTTP error {exc.response.status_code}: {exc.response.text}")
            raise RuntimeError(f"Gemini API returned HTTP error {exc.response.status_code}") from exc
        except httpx.RequestError as exc:
            logger.error(f"Network error while connecting to Gemini API: {exc}")
            raise RuntimeError(f"Network error connecting to Gemini API: {str(exc)}") from exc

        # Extract generated content
        try:
            candidates = response_json.get("candidates", [])
            if not candidates:
                raise ValueError("No candidates returned in Gemini API response.")

            parts = candidates[0].get("content", {}).get("parts", [])
            if not parts or "text" not in parts[0]:
                raise ValueError("No content text found in Gemini candidate parts.")

            raw_text = parts[0]["text"].strip()
            # Clean possible markdown code fence markers if model added them
            if raw_text.startswith("```json"):
                raw_text = raw_text[7:]
            elif raw_text.startswith("```"):
                raw_text = raw_text[3:]
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3]
            raw_text = raw_text.strip()

            parsed_dict = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            logger.error(f"Failed to parse Gemini response as JSON: {exc} | Raw response: {response_json}")
            raise ValueError(f"Malformed JSON returned by Gemini: {exc}") from exc
        except Exception as exc:
            logger.error(f"Unexpected error extracting Gemini response content: {exc}")
            raise

        # Validate with strict Pydantic model
        try:
            return Stage2AIEvaluation.model_validate(parsed_dict)
        except Exception as exc:
            logger.error(f"Validation error on Gemini structured output: {exc} | Parsed dict: {parsed_dict}")
            raise ValueError(f"Gemini output failed Stage2AIEvaluation validation: {exc}") from exc

