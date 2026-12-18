from app.llm.base import StructuredLLM
from app.llm.errors import LLMError
from app.llm.fake import FakeLLM
from app.llm.prompts import build_narrative_prompt
from app.schemas.api import CaseCreateRequest, CaseRecord
from app.schemas.intake import NarrativeOutput
from app.schemas.policy import PolicyRetrievalOutput
from app.schemas.result import (
    NormalizedCaseReport,
    ReportRecommendationOutput,
    RouteDecision,
)
from app.services.evidence_service import EvidenceBundle


class ReportService:
    def __init__(self, llm: StructuredLLM):
        self.llm = llm

    def build(
        self,
        case: CaseCreateRequest | CaseRecord,
        bundle: EvidenceBundle,
        policy: PolicyRetrievalOutput,
        decision: RouteDecision,
    ) -> ReportRecommendationOutput:
        facts = {
            "case_id": case.case_id,
            "customer_id": case.customer_id,
            "transaction_id": case.transaction_id,
            "allegation_type": case.allegation_type.value,
            "amount": str(case.amount),
            "currency": case.currency,
            "channel": case.channel,
            "observed_indicators": bundle.risk_indicator_history.observed_indicators,
            "contradictions": bundle.risk_indicator_history.contradictions,
            "missing_evidence": bundle.risk_indicator_history.missing_evidence,
            "tool_statuses": {
                "transaction": bundle.transaction_response.status.value,
                "device_auth": bundle.device_response.status.value,
                "customer_history": bundle.history_response.status.value,
            },
            "policy_abstained": policy.abstained,
        }
        evidence_ids = _deduplicate(bundle.evidence_ids + ["EV-POLICY-SEARCH"])
        citation_ids = [item.citation_id for item in policy.citations]
        narrative, narrative_source = self._narrative(
            case.case_id, facts, decision.reasons, [item.text for item in policy.policy_passages]
        )
        facts["narrative_source"] = narrative_source
        report = NormalizedCaseReport(
            summary=(
                f"Case {case.case_id} is a {case.allegation_type.value} dispute for "
                f"{case.amount} {case.currency}; recommended route is {decision.route.value}."
            ),
            facts=facts,
            reasons=decision.reasons,
            evidence_ids=evidence_ids,
            policy_citation_ids=citation_ids,
            narrative=narrative,
        )
        return ReportRecommendationOutput(
            normalized_case_report=report,
            evidence_backed_review_priority=decision.priority,
            recommended_route=decision.route,
            human_review_flag=True,
        )

    def _narrative(
        self,
        case_id: str,
        facts: dict,
        reasons: list[str],
        policy_passages: list[str],
    ) -> tuple[str, str]:
        prompt = build_narrative_prompt(case_id, facts, reasons, policy_passages)
        try:
            output = self.llm.generate_json(
                prompt,
                NarrativeOutput,
                operation="report-narrative-summary",
            )
            return NarrativeOutput.model_validate(output).narrative, "llm"
        except LLMError:
            return (
                FakeLLM().generate_text(prompt, operation="report-narrative-fallback"),
                "deterministic_fallback",
            )


def _deduplicate(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))
