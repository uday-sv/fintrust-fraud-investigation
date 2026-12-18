from app.domain.enums import RuntimeName
from app.domain.errors import CaseNotFoundError
from app.persistence.database import Database
from app.persistence.repositories import InvestigationResultRepository
from app.runtime.factory import InvestigationRuntimeFactory
from app.schemas.decision import AnalystDecisionRecord
from app.schemas.result import HumanReviewComplianceOutput


class RuntimeResumeService:
    def __init__(
        self,
        database: Database,
        runtime_factory: InvestigationRuntimeFactory,
    ):
        self.results = InvestigationResultRepository(database)
        self.runtime_factory = runtime_factory

    def resume_after_decision(self, record: AnalystDecisionRecord) -> None:
        try:
            result = self.results.get_latest_result(record.case_id)
        except CaseNotFoundError:
            return
        if result.runtime is not RuntimeName.LANGGRAPH:
            return
        review = HumanReviewComplianceOutput(
            analyst_identity=record.analyst_identity,
            approval_rejection_rationale=record.rationale,
            final_case_routing=record.final_route,
            timestamp=record.timestamp,
            audit_event_ids=record.audit_event_ids,
            decision=record.decision,
        )
        self.runtime_factory.create(result.runtime).resume_human_review(
            record.case_id, review
        )
