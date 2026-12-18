import asyncio

from app.core.config import Settings
from app.mcp_server import build_evidence_tools, create_mcp_server


def test_mcp_server_exposes_only_read_only_evidence_tools(tmp_path):
    settings = Settings(
        _env_file=None,
        llm_mode="fake",
        chroma_path=tmp_path / "chroma",
    )
    server = create_mcp_server(build_evidence_tools(settings))
    tools = asyncio.run(server.list_tools())

    assert {tool.name for tool in tools} == {
        "get_transaction",
        "get_device_auth_evidence",
        "get_customer_history",
        "search_policy",
    }
    for tool in tools:
        annotations = tool.annotations.model_dump(mode="json")
        assert annotations["read_only_hint"] is True
        assert annotations["destructive_hint"] is False


def test_mcp_transaction_tool_returns_shared_envelope(tmp_path):
    settings = Settings(
        _env_file=None,
        llm_mode="fake",
        chroma_path=tmp_path / "chroma",
    )
    server = create_mcp_server(build_evidence_tools(settings))
    result = asyncio.run(
        server.call_tool(
            "get_transaction", {"transaction_id": "TXN-98765"}
        )
    )

    assert result.is_error is False
    assert result.structured_content["status"] == "OK"
    assert result.structured_content["source_id"] == "transaction-ledger"
    assert result.structured_content["evidence_id"] == "EV-TXN-98765"
    assert result.structured_content["data"]["amount"] == "45000.00"
