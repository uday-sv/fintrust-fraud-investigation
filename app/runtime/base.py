from typing import Protocol

from app.schemas.api import CaseCreateRequest, CaseRecord
from app.schemas.result import HumanReviewComplianceOutput, InvestigationResult


class InvestigationRuntime(Protocol):
    def run(
        self, case_input: CaseCreateRequest | CaseRecord
    ) -> InvestigationResult:
        ...

    def resume_human_review(
        self, case_id: str, review: HumanReviewComplianceOutput
    ) -> HumanReviewComplianceOutput:
        ...
