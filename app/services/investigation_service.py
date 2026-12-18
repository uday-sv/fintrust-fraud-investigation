from app.domain.enums import RuntimeName
from app.domain.errors import RuntimeNotImplementedError
from app.persistence.database import Database
from app.persistence.repositories import CaseRepository
from app.schemas.result import InvestigationResult


class InvestigationService:
    def __init__(self, database: Database):
        self.database = database
        self.cases = CaseRepository(database)

    def run_investigation(
        self, case_id: str, runtime: RuntimeName
    ) -> InvestigationResult:
        self.cases.get_case(case_id)
        raise RuntimeNotImplementedError(
            f"runtime {runtime.value} is implemented in a later phase"
        )
