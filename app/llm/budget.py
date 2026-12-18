from collections.abc import Callable
from contextlib import closing
from datetime import date

from app.llm.errors import LLMBudgetExceededError
from app.persistence.database import Database


class DailyBudgetGuard:
    def __init__(
        self,
        database: Database,
        max_calls_per_day: int,
        today: Callable[[], date] = date.today,
    ):
        self.database = database
        self.max_calls_per_day = max_calls_per_day
        self.today = today

    def calls_today(self) -> int:
        call_date = self.today().isoformat()
        with closing(self.database.connect()) as connection:
            row = connection.execute(
                "SELECT calls FROM llm_daily_usage WHERE call_date = ?", (call_date,)
            ).fetchone()
        return 0 if row is None else int(row["calls"])

    def remaining(self) -> int:
        return max(0, self.max_calls_per_day - self.calls_today())

    def consume(self) -> int:
        call_date = self.today().isoformat()
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO llm_daily_usage (call_date, calls)
                VALUES (?, 0)
                ON CONFLICT(call_date) DO NOTHING
                """,
                (call_date,),
            )
            calls = int(
                connection.execute(
                    "SELECT calls FROM llm_daily_usage WHERE call_date = ?", (call_date,)
                ).fetchone()["calls"]
            )
            if calls >= self.max_calls_per_day:
                raise LLMBudgetExceededError(
                    f"Gemini daily call budget exhausted: {calls}/{self.max_calls_per_day}"
                )
            calls += 1
            connection.execute(
                "UPDATE llm_daily_usage SET calls = ? WHERE call_date = ?",
                (calls, call_date),
            )
            return calls
