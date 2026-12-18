from app.core.config import Settings, get_settings
from app.domain.enums import CaseStatus, RuntimeName
from app.domain.errors import InvestigationFailedError
from app.domain.state_machine import assert_transition
from app.persistence.audit import AuditStore
from app.persistence.database import Database
from app.persistence.repositories import CaseRepository, InvestigationResultRepository
from app.runtime.factory import InvestigationRuntimeFactory
from app.schemas.result import InvestigationResult


class InvestigationService:
    def __init__(
        self,
        database: Database,
        settings: Settings | None = None,
        runtime_factory: InvestigationRuntimeFactory | None = None,
    ):
        self.database = database
        self.settings = settings or get_settings()
        self.cases = CaseRepository(database)
        self.results = InvestigationResultRepository(database)
        self.audit = AuditStore(database)
        self.runtime_factory = runtime_factory or InvestigationRuntimeFactory(
            self.settings, database
        )
        self.last_runtime = None

    def run_investigation(
        self, case_id: str, runtime: RuntimeName
    ) -> InvestigationResult:
        runtime_impl = self.runtime_factory.create(runtime)
        self.last_runtime = runtime_impl
        case = self.cases.get_case(case_id)
        if case.status not in {CaseStatus.CASE_CREATED, CaseStatus.INVESTIGATION_FAILED}:
            assert_transition(case.status, CaseStatus.INVESTIGATING)
        case = self.cases.update_status(
            case_id, case.status, CaseStatus.INVESTIGATING
        )
        started = self.audit.append_event(
            case_id,
            actor="system",
            action="INVESTIGATION_STARTED",
            payload={"runtime": runtime.value},
        )
        try:
            result = runtime_impl.run(case)
            self.cases.update_status(
                case_id,
                CaseStatus.INVESTIGATING,
                CaseStatus.PENDING_ANALYST_REVIEW,
            )
            completed = self.audit.append_event(
                case_id,
                actor="system",
                action="INVESTIGATION_COMPLETED",
                payload={
                    "runtime": runtime.value,
                    "recommended_route": result.report_recommendation.recommended_route.value,
                    "review_priority": result.report_recommendation.evidence_backed_review_priority.value,
                },
            )
            result = result.model_copy(
                update={"audit_event_ids": [started.event_id, completed.event_id]}
            )
            self.results.save_result(result)
        except Exception as exc:
            self.cases.update_status(
                case_id,
                CaseStatus.INVESTIGATING,
                CaseStatus.INVESTIGATION_FAILED,
            )
            self.audit.append_event(
                case_id,
                actor="system",
                action="INVESTIGATION_FAILED",
                payload={"runtime": runtime.value},
            )
            raise InvestigationFailedError("investigation runtime failed") from exc
        return result
