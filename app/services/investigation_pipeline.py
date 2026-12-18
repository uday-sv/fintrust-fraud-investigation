import json
from pathlib import Path

from app.domain.enums import RuntimeName
from app.domain.routing import RouteEvidence, decide_route
from app.schemas.api import CaseCreateRequest, CaseRecord
from app.schemas.policy import PolicyRetrievalOutput
from app.schemas.result import InvestigationResult
from app.services.evidence_service import EvidenceService
from app.services.intake_service import IntakeService
from app.services.report_service import ReportService
from app.tools.registry import ToolRegistry


class InvestigationPipeline:
    def __init__(
        self,
        intake: IntakeService,
        evidence: EvidenceService,
        report: ReportService,
        registry: ToolRegistry,
        fixture_dir: str | Path,
    ):
        self.intake = intake
        self.evidence = evidence
        self.report = report
        self.registry = registry
        self.fixture_dir = Path(fixture_dir)

    def run(
        self,
        case: CaseCreateRequest | CaseRecord,
        runtime: RuntimeName,
    ) -> InvestigationResult:
        intake = self.intake.extract(case)
        bundle = self.evidence.collect(case)
        policy_response = self.registry.call(
            "search_policy",
            query=self._policy_query(case),
            top_k=3,
        )
        policy = policy_response.data or PolicyRetrievalOutput(
            abstained=True,
            abstention_reason=policy_response.error_detail
            or "policy retrieval returned no usable result",
        )
        decision = decide_route(
            RouteEvidence(
                intake=intake,
                transaction_device=bundle.transaction_device,
                risk_indicator_history=bundle.risk_indicator_history,
                policy_retrieval=policy,
                evidence_ids=bundle.evidence_ids,
                policy_evidence_id=policy_response.evidence_id,
            )
        )
        recommendation = self.report.build(case, bundle, policy, decision)
        return InvestigationResult(
            case_id=case.case_id,
            runtime=runtime,
            intake=intake,
            transaction_device_evidence=bundle.transaction_device,
            risk_indicator_history=bundle.risk_indicator_history,
            policy_retrieval=policy,
            report_recommendation=recommendation,
        )

    def _policy_query(self, case: CaseCreateRequest | CaseRecord) -> str:
        fixture_path = self.fixture_dir / "cases.json"
        if fixture_path.exists():
            fixtures = json.loads(fixture_path.read_text(encoding="utf-8"))
            query = fixtures.get(case.case_id, {}).get("policy_query")
            if query:
                return query
        return (
            f"{case.allegation_type.value} {case.channel} dispute: "
            f"{case.complaint_text}"
        )
