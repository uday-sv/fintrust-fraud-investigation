from functools import lru_cache
from pathlib import Path
import json
from typing import Any, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["local", "test", "production"] = "local"
    llm_mode: Literal["fake", "live"] = "fake"

    google_api_key: str | None = None
    google_genai_use_vertexai: bool = False
    gemini_model: str = "gemini-3.5-flash"
    gemini_fallback_model: str = "gemini-3.5-flash-lite"
    gemini_max_calls_per_day: int = Field(default=18, ge=0)

    app_db_path: Path = Path("data/app.db")
    langgraph_checkpoint_db_path: Path = Path("data/langgraph_checkpoints.db")
    chroma_path: Path = Path("data/chroma")
    policy_path: Path = Path("data/policies")
    fixture_path: Path = Path("data/fixtures")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    policy_rag_max_distance: float = Field(default=0.75, ge=0.0, le=2.0)

    api_keys_json: str = (
        '{"demo-customer-key":{"role":"customer","identity":"demo-customer","customer_id":"CUST-1024"},'
        '"demo-analyst-key":{"role":"analyst","identity":"demo-analyst"},'
        '"demo-auditor-key":{"role":"auditor","identity":"demo-auditor"}}'
    )

    langsmith_tracing: bool = False
    langsmith_api_key: str | None = None
    langsmith_project: str = "fintrust-capstone"
    anonymized_telemetry: bool = False
    use_truststore: bool = False

    request_timeout_seconds: float = Field(default=30.0, gt=0)
    complaint_max_length: int = Field(default=4000, ge=100)

    @field_validator("api_keys_json")
    @classmethod
    def validate_api_keys_json(cls, value: str) -> str:
        parsed = json.loads(value)
        if not isinstance(parsed, dict) or not parsed:
            raise ValueError("API_KEYS_JSON must be a non-empty JSON object")
        for key, record in parsed.items():
            if not key or not isinstance(record, dict):
                raise ValueError("each API key must map to an object")
            if "role" not in record or "identity" not in record:
                raise ValueError("each API key record needs role and identity")
        return value

    def api_key_map(self) -> dict[str, dict[str, Any]]:
        return json.loads(self.api_keys_json)

    def ensure_directories(self) -> None:
        for path in (
            self.app_db_path.parent,
            self.langgraph_checkpoint_db_path.parent,
            self.chroma_path,
            self.policy_path,
            self.fixture_path,
        ):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
