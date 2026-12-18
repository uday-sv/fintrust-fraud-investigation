from datetime import date
import json
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.persistence.database import Database
from app.schemas.api import CaseCreateRequest


@pytest.fixture(autouse=True)
def test_environment(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "fake")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("ANONYMIZED_TELEMETRY", "false")
    yield
    get_settings.cache_clear()


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "app.db")
    database.initialize()
    return database


@pytest.fixture
def fixture_root() -> Path:
    return Path("data/fixtures")


@pytest.fixture
def sample_case_request(fixture_root) -> CaseCreateRequest:
    payload = json.loads((fixture_root / "cases.json").read_text())
    return CaseCreateRequest.model_validate(payload["BFS-FRD-1001"]["case"])


@pytest.fixture
def fixed_today():
    return lambda: date(2026, 12, 18)
