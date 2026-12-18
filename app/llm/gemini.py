from collections.abc import Callable
import json
import time
from typing import Any

from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.llm.budget import DailyBudgetGuard
from app.llm.errors import LLMUnavailableError, LLMValidationError

Requester = Callable[[str, str, dict[str, Any] | None], str]
Sleeper = Callable[[float], None]


class GeminiLLM:
    def __init__(
        self,
        settings: Settings,
        budget: DailyBudgetGuard,
        requester: Requester | None = None,
        sleeper: Sleeper = time.sleep,
        max_attempts_per_model: int = 2,
    ):
        self.settings = settings
        self.budget = budget
        self.requester = requester or self._default_requester
        self.sleeper = sleeper
        self.max_attempts_per_model = max_attempts_per_model
        self.call_count = 0
        self._client = None

    def list_available_models(self) -> set[str]:
        self.budget.consume()
        client = self._get_client()
        return {model.name for model in client.models.list()}

    def generate_json(
        self, prompt: str, schema: type[BaseModel], *, operation: str
    ) -> BaseModel:
        config = {
            "response_mime_type": "application/json",
            "response_schema": _schema_for_gemini(schema.model_json_schema()),
        }
        raw = self._request_with_fallback(prompt, config=config, operation=operation)
        try:
            return schema.model_validate(_load_json(raw))
        except (ValidationError, ValueError, TypeError) as first_error:
            correction = (
                f"{prompt}\n\nReturn only one JSON object matching the requested schema. "
                f"Previous output failed validation: {first_error}"
            )
            raw_retry = self._request_with_fallback(
                correction, config=config, operation=f"{operation}-schema-retry"
            )
            try:
                return schema.model_validate(_load_json(raw_retry))
            except (ValidationError, ValueError, TypeError) as second_error:
                raise LLMValidationError(
                    f"Gemini output failed schema validation for {operation}"
                ) from second_error

    def generate_text(self, prompt: str, *, operation: str) -> str:
        return self._request_with_fallback(prompt, config=None, operation=operation)

    def _request_with_fallback(
        self,
        prompt: str,
        config: dict[str, Any] | None,
        operation: str,
    ) -> str:
        errors: list[str] = []
        for model in dict.fromkeys(
            (self.settings.gemini_model, self.settings.gemini_fallback_model)
        ):
            for attempt in range(1, self.max_attempts_per_model + 1):
                self.budget.consume()
                self.call_count += 1
                try:
                    return self.requester(model, prompt, config)
                except Exception as exc:
                    errors.append(f"{model}: {type(exc).__name__}")
                    status = _status_code(exc)
                    if status not in {429, 500, 502, 503, 504}:
                        break
                    if attempt < self.max_attempts_per_model:
                        self.sleeper(0.25 * attempt)
        raise LLMUnavailableError(
            f"Gemini unavailable for {operation}: {'; '.join(errors) or 'no attempts made'}"
        )

    def _default_requester(
        self, model: str, contents: str, config: dict[str, Any] | None
    ) -> str:
        client = self._get_client()
        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=config,
        )
        return getattr(response, "text", "") or ""

    def _get_client(self):
        if self._client is not None:
            return self._client
        if not self.settings.google_api_key:
            raise LLMUnavailableError("GOOGLE_API_KEY is required for live Gemini mode")
        try:
            from google import genai
        except ImportError as exc:
            raise LLMUnavailableError("google-genai is not installed") from exc
        kwargs: dict[str, Any] = {}
        if self.settings.google_genai_use_vertexai:
            kwargs["vertexai"] = True
        else:
            kwargs["api_key"] = self.settings.google_api_key
        self._client = genai.Client(**kwargs)
        return self._client


def _schema_for_gemini(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _schema_for_gemini(item)
            for key, item in value.items()
            if key != "additionalProperties"
        }
    if isinstance(value, list):
        return [_schema_for_gemini(item) for item in value]
    return value


def _load_json(raw: str) -> Any:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise
        return json.loads(raw[start : end + 1])


def _status_code(exc: Exception) -> int | None:
    for attribute in ("status_code", "code"):
        value = getattr(exc, attribute, None)
        if isinstance(value, int):
            return value
    response = getattr(exc, "response", None)
    value = getattr(response, "status_code", None)
    return value if isinstance(value, int) else None
