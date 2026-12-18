from pathlib import Path

import pytest

from app.domain.enums import ToolStatus
from app.domain.errors import ToolNotAllowedError
from app.tools.evidence_tools import EvidenceTools
from app.tools.fixtures import FixtureStore
from app.tools.registry import ToolRegistry
from app.tools.simulation import ToolOutageSimulator
from app.rag.policy_store import PolicySearchService
from tests.helpers import KeywordEmbedder


def build_tools() -> EvidenceTools:
    return EvidenceTools(FixtureStore(Path("data/fixtures")))


def test_transaction_tool_returns_fixture_evidence():
    response = build_tools().get_transaction("TXN-45678")
    assert response.status is ToolStatus.OK
    assert response.source_id == "transaction-ledger"
    assert response.evidence_id == "EV-TXN-45678"
    assert response.data is not None
    assert response.data.duplicate_group == ["TXN-45678", "TXN-45679"]


def test_device_fixture_can_simulate_service_outage():
    response = build_tools().get_device_auth_evidence("TXN-33445")
    assert response.status is ToolStatus.UNAVAILABLE
    assert response.source_id == "device-auth-service"
    assert response.evidence_id == "EV-DEVICE-33445"
    assert response.data is None


def test_customer_history_returns_prior_disputes_and_confirmations():
    response = build_tools().get_customer_history("CUST-1025")
    assert response.status is ToolStatus.OK
    assert response.data is not None
    assert response.data.prior_disputes[0].dispute_id == "DSP-1001"
    assert response.data.verified_confirmations[0].confirmation_id == "CNF-9001"


def test_search_policy_tool_returns_abstention_as_not_found(tmp_path):
    policy = PolicySearchService(
        Path("data/policies"),
        tmp_path / "chroma",
        embedder=KeywordEmbedder(),
    )
    tools = EvidenceTools(FixtureStore(Path("data/fixtures")), policy_service=policy)
    response = tools.search_policy("intergalactic wire settlement exception")
    assert response.status is ToolStatus.NOT_FOUND
    assert response.source_id == "policy-rag"
    assert response.data is not None
    assert response.data.abstained is True


def test_explicit_outage_simulator_returns_unavailable_not_exception():
    simulator = ToolOutageSimulator({"get_transaction"})
    tools = EvidenceTools(FixtureStore(Path("data/fixtures")), outage_simulator=simulator)
    response = tools.get_transaction("TXN-98765")
    assert response.status is ToolStatus.UNAVAILABLE


def test_registry_is_limited_to_approved_read_only_tools():
    registry = ToolRegistry(build_tools())
    assert registry.tool_names == (
        "get_customer_history",
        "get_device_auth_evidence",
        "get_transaction",
        "search_policy",
    )
    with pytest.raises(ToolNotAllowedError):
        registry.call("delete_case", case_id="BFS-FRD-1001")
    with pytest.raises(ToolNotAllowedError):
        registry.call("get_transaction", transaction_id="TXN-98765", write=True)
