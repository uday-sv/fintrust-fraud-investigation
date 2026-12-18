from app.core.config import Settings
from app.llm.base import StructuredLLM
from app.llm.budget import DailyBudgetGuard
from app.llm.fake import FakeLLM
from app.llm.gemini import GeminiLLM
from app.persistence.database import Database


def get_llm_client(settings: Settings, database: Database) -> StructuredLLM:
    if settings.llm_mode == "fake":
        return FakeLLM()
    budget = DailyBudgetGuard(database, settings.gemini_max_calls_per_day)
    return GeminiLLM(settings=settings, budget=budget)
