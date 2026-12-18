from pathlib import Path
import sqlite3
from typing import Any, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from app.domain.enums import RuntimeName
from app.domain.routing import RouteEvidence, decide_route
from app.schemas.api import CaseCreateRequest, CaseRecord
from app.schemas.evidence import (
    CustomerHistoryData,
    DeviceAuthEvidenceData,
    RiskIndicatorHistoryOutput,
    ToolResponse,
    TransactionDetails,
    TransactionDeviceEvidenceOutput,
)
from app.schemas.intake import ComplaintIntakeOutput
from app.schemas.policy import PolicyRetrievalOutput
from app.schemas.result import (
    HumanReviewComplianceOutput,
    InvestigationResult,
    ReportRecommendationOutput,
    RouteDecision,
)
from app.services.evidence_service import EvidenceBundle, EvidenceService
from app.services.intake_service import IntakeService
from app.services.policy_query import policy_query_for_case
from app.services.report_service import ReportService
from app.tools.registry import ToolRegistry


class InvestigationState(TypedDict, total=False):
    case: dict[str, Any]
    intake: dict[str, Any]
    transaction_response: dict[str, Any]
    device_response: dict[str, Any]
    transaction_device_evidence: dict[str, Any]
    history_response: dict[str, Any]
    risk_indicator_history: dict[str, Any]
    policy_response: dict[str, Any]
    policy_retrieval: dict[str, Any]
    route_decision: dict[str, Any]
    report_recommendation: dict[str, Any]
    result: dict[str, Any]
    human_review: dict[str, Any]


class LangGraphRuntime:
    def __init__(
        self,
        intake: IntakeService,
        evidence: EvidenceService,
        report: ReportService,
        registry: ToolRegistry,
        fixture_dir: str | Path,
        checkpoint_db_path: str | Path | None = None,
        checkpointer: Any | None = None,
    ):
        self.intake = intake
        self.evidence = evidence
        self.report = report
        self.registry = registry
        self.fixture_dir = Path(fixture_dir)
        self.checkpoint_db_path = (
            Path(checkpoint_db_path) if checkpoint_db_path is not None else None
        )
        self._connection = None
        if checkpointer is None:
            if self.checkpoint_db_path is None:
                raise ValueError("checkpoint_db_path is required")
            self.checkpoint_db_path.parent.mkdir(parents=True, exist_ok=True)
            self._connection = sqlite3.connect(
                self.checkpoint_db_path,
                check_same_thread=False,
            )
            checkpointer = SqliteSaver(self._connection)
        self.checkpointer = checkpointer
        self.graph = self._build_graph()

    @property
    def llm_call_count(self) -> int:
        return int(getattr(self.report.llm, "call_count", 0))

    def run(
        self, case_input: CaseCreateRequest | CaseRecord
    ) -> InvestigationResult:
        thread_id = self._thread_id(case_input.case_id)
        delete_thread = getattr(self.checkpointer, "delete_thread", None)
        if delete_thread is not None:
            delete_thread(thread_id)
        output = self.graph.invoke(
            {"case": case_input.model_dump(mode="json")},
            self._config(thread_id),
        )
        values = output or self.graph.get_state(self._config(thread_id)).values
        result = InvestigationResult.model_validate(values["result"])
        return result.model_copy(
            update={"trace_ids": [f"langgraph-checkpoint:{thread_id}"]}
        )

    def resume_human_review(
        self, case_id: str, review: HumanReviewComplianceOutput
    ) -> HumanReviewComplianceOutput:
        thread_id = self._thread_id(case_id)
        output = self.graph.invoke(
            Command(resume=review.model_dump(mode="json")),
            self._config(thread_id),
        )
        values = output or self.graph.get_state(self._config(thread_id)).values
        return HumanReviewComplianceOutput.model_validate(values["human_review"])

    def _build_graph(self):
        builder = StateGraph(InvestigationState)
        builder.add_node("intake", self._intake_node)
        builder.add_node("transaction_device_evidence", self._transaction_device_node)
        builder.add_node("risk_history", self._risk_history_node)
        builder.add_node("policy_retrieval", self._policy_node)
        builder.add_node("routing", self._routing_node)
        builder.add_node("reporting", self._reporting_node)
        builder.add_node("human_review", self._human_review_node)
        builder.add_edge(START, "intake")
        builder.add_edge("intake", "transaction_device_evidence")
        builder.add_edge("transaction_device_evidence", "risk_history")
        builder.add_edge("risk_history", "policy_retrieval")
        builder.add_edge("policy_retrieval", "routing")
        builder.add_edge("routing", "reporting")
        builder.add_edge("reporting", "human_review")
        builder.add_edge("human_review", END)
        return builder.compile(checkpointer=self.checkpointer)

    def _intake_node(self, state: InvestigationState) -> dict[str, Any]:
        output = self.intake.extract(self._case(state))
        return {"intake": output.model_dump(mode="json")}

    def _transaction_device_node(self, state: InvestigationState) -> dict[str, Any]:
        bundle = self.evidence.collect_transaction_device(self._case(state))
        return {
            "transaction_response": bundle.transaction_response.model_dump(mode="json"),
            "device_response": bundle.device_response.model_dump(mode="json"),
            "transaction_device_evidence": bundle.output.model_dump(mode="json"),
        }

    def _risk_history_node(self, state: InvestigationState) -> dict[str, Any]:
        transaction = ToolResponse[TransactionDetails].model_validate(
            state["transaction_response"]
        )
        device = ToolResponse[DeviceAuthEvidenceData].model_validate(
            state["device_response"]
        )
        history, risk = self.evidence.collect_risk_history(
            self._case(state), transaction, device
        )
        return {
            "history_response": history.model_dump(mode="json"),
            "risk_indicator_history": risk.model_dump(mode="json"),
        }

    def _policy_node(self, state: InvestigationState) -> dict[str, Any]:
        case = self._case(state)
        response = self.registry.call(
            "search_policy",
            query=policy_query_for_case(case, self.fixture_dir),
            top_k=3,
        )
        policy = response.data or PolicyRetrievalOutput(
            abstained=True,
            abstention_reason=response.error_detail
            or "policy retrieval returned no usable result",
        )
        return {
            "policy_response": response.model_dump(mode="json"),
            "policy_retrieval": policy.model_dump(mode="json"),
        }

    def _routing_node(self, state: InvestigationState) -> dict[str, Any]:
        transaction = ToolResponse[TransactionDetails].model_validate(
            state["transaction_response"]
        )
        device = ToolResponse[DeviceAuthEvidenceData].model_validate(
            state["device_response"]
        )
        history = ToolResponse[CustomerHistoryData].model_validate(
            state["history_response"]
        )
        policy_response = ToolResponse[PolicyRetrievalOutput].model_validate(
            state["policy_response"]
        )
        decision = decide_route(
            RouteEvidence(
                intake=ComplaintIntakeOutput.model_validate(state["intake"]),
                transaction_device=TransactionDeviceEvidenceOutput.model_validate(
                    state["transaction_device_evidence"]
                ),
                risk_indicator_history=RiskIndicatorHistoryOutput.model_validate(
                    state["risk_indicator_history"]
                ),
                policy_retrieval=PolicyRetrievalOutput.model_validate(
                    state["policy_retrieval"]
                ),
                evidence_ids=[
                    transaction.evidence_id,
                    device.evidence_id,
                    history.evidence_id,
                ],
                policy_evidence_id=policy_response.evidence_id,
            )
        )
        return {"route_decision": decision.model_dump(mode="json")}

    def _reporting_node(self, state: InvestigationState) -> dict[str, Any]:
        case = self._case(state)
        bundle = EvidenceBundle(
            transaction_response=ToolResponse[TransactionDetails].model_validate(
                state["transaction_response"]
            ),
            device_response=ToolResponse[DeviceAuthEvidenceData].model_validate(
                state["device_response"]
            ),
            history_response=ToolResponse[CustomerHistoryData].model_validate(
                state["history_response"]
            ),
            transaction_device=TransactionDeviceEvidenceOutput.model_validate(
                state["transaction_device_evidence"]
            ),
            risk_indicator_history=RiskIndicatorHistoryOutput.model_validate(
                state["risk_indicator_history"]
            ),
        )
        policy = PolicyRetrievalOutput.model_validate(state["policy_retrieval"])
        decision = RouteDecision.model_validate(state["route_decision"])
        recommendation = self.report.build(case, bundle, policy, decision)
        result = InvestigationResult(
            case_id=case.case_id,
            runtime=RuntimeName.LANGGRAPH,
            intake=ComplaintIntakeOutput.model_validate(state["intake"]),
            transaction_device_evidence=bundle.transaction_device,
            risk_indicator_history=bundle.risk_indicator_history,
            policy_retrieval=policy,
            report_recommendation=recommendation,
        )
        return {
            "report_recommendation": recommendation.model_dump(mode="json"),
            "result": result.model_dump(mode="json"),
        }

    def _human_review_node(self, state: InvestigationState) -> dict[str, Any]:
        resume_value = interrupt(
            {
                "case_id": state["case"]["case_id"],
                "required_role": "analyst",
                "status": "PENDING_ANALYST_REVIEW",
                "final_decision_by": "HUMAN_ANALYST_REQUIRED",
            }
        )
        review = HumanReviewComplianceOutput.model_validate(resume_value)
        return {"human_review": review.model_dump(mode="json")}

    def _case(self, state: InvestigationState) -> CaseCreateRequest:
        allowed = set(CaseCreateRequest.model_fields)
        return CaseCreateRequest.model_validate(
            {key: value for key, value in state["case"].items() if key in allowed}
        )

    @staticmethod
    def _thread_id(case_id: str) -> str:
        return f"investigation:{case_id}"

    @staticmethod
    def _config(thread_id: str) -> dict[str, Any]:
        return {"configurable": {"thread_id": thread_id}}
