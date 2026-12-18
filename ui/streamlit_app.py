from __future__ import annotations

import json
import os
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

import streamlit as st

from ui.api_client import ApiResult, FinTrustApiClient

ROOT = Path(__file__).resolve().parents[1]
ROUTES = [
    "ESCALATE_TO_FRAUD_INVESTIGATION",
    "REQUEST_CUSTOMER_VERIFICATION",
    "STANDARD_DISPUTE_REVIEW",
    "INSUFFICIENT_EVIDENCE_HOLD",
]


def main() -> None:
    st.set_page_config(
        page_title="FinTrust Fraud Investigation",
        page_icon=":material/account_balance:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _inject_styles()

    with st.container(border=True):
        st.title("FinTrust Fraud Investigation")
        st.markdown(
            "Human-governed dispute review for synthetic banking cases. "
            "AI prepares evidence and recommendations; analysts make every consequential decision."
        )

    st.sidebar.markdown("### Connection")
    base_url = st.sidebar.text_input(
        "FastAPI base URL",
        value=os.getenv("API_BASE_URL", "http://127.0.0.1:8000"),
    )
    api_key = st.sidebar.text_input("X-API-Key", type="password")
    st.sidebar.caption("Use the local demo key for the workspace you select.")
    st.sidebar.divider()
    workspace = st.sidebar.radio(
        "Workspace",
        ["Customer", "Analyst", "Auditor", "Runtime comparison"],
    )

    if not api_key:
        st.info("Enter an API key in the sidebar to begin.")
        return

    with FinTrustApiClient(base_url, api_key) as client:
        health = client.health()
        if health.ok:
            st.sidebar.success(
                f"Connected · {health.body.get('llm_mode', 'unknown')} mode"
            )
        else:
            _show_result(health, "API health check")

        st.markdown(f"## {workspace}")
        if workspace == "Customer":
            _customer_view(client)
        elif workspace == "Analyst":
            _analyst_view(client)
        elif workspace == "Auditor":
            _auditor_view(client)
        else:
            _comparison_view(client)


def _inject_styles() -> None:
    st.html(
        """
        <style>
        [data-testid="stAppViewContainer"] {
            background: #f6f8fa;
        }
        [data-testid="stHeader"] {
            background: rgba(246, 248, 250, 0);
        }
        [data-testid="stSidebar"] {
            background: #eef2f5;
        }
        [data-testid="stSidebar"] * {
            color: #243b53;
        }
        .block-container {
            max-width: 1180px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        h1, h2, h3 {
            color: #16324f;
        }
        div[data-testid="stForm"], div[data-testid="stVerticalBlockBorderWrapper"] {
            border-color: #d7dee5;
        }
        .stButton > button, .stFormSubmitButton > button {
            background: #245b78;
            border: 1px solid #245b78;
            border-radius: 8px;
            color: #ffffff;
        }
        .stButton > button:hover, .stFormSubmitButton > button:hover {
            background: #1d4b64;
            border-color: #1d4b64;
            color: #ffffff;
        }
        [data-testid="stDataFrame"], [data-testid="stJson"] {
            border-radius: 8px;
        }
        </style>
        """
    )


def _customer_view(client: FinTrustApiClient) -> None:
    st.header("Customer case")
    submit_col, status_col = st.columns(2)
    with submit_col:
        st.subheader("Submit a dispute")
        with st.form("customer_case_form"):
            case_id = st.text_input("Case ID", placeholder="BFS-FRD-2001")
            customer_id = st.text_input("Customer ID", value="CUST-1024")
            transaction_id = st.text_input(
                "Transaction ID", placeholder="TXN-10001"
            )
            allegation_type = st.selectbox(
                "Allegation type", ["unauthorized", "duplicate", "suspicious"]
            )
            amount = st.number_input("Amount", min_value=0.01, value=100.00)
            currency = st.text_input("Currency", value="INR", max_chars=3)
            channel = st.text_input("Channel", value="online card")
            merchant = st.text_input("Merchant or beneficiary")
            transaction_date = st.date_input("Transaction date", value=date.today())
            transaction_time = st.time_input("Transaction time", value=time(12, 0))
            transaction_status = st.text_input("Transaction status", value="posted")
            reported_location = st.text_input("Customer reported location")
            transaction_location = st.text_input("Transaction associated location")
            complaint = st.text_area(
                "Complaint",
                max_chars=4000,
                help="Describe the disputed payment. This text is treated as untrusted input.",
            )
            submitted = st.form_submit_button("Create case")
        if submitted:
            payload = {
                "case_id": case_id,
                "customer_id": customer_id,
                "transaction_id": transaction_id,
                "allegation_type": allegation_type,
                "complaint_text": complaint,
                "amount": f"{amount:.2f}",
                "currency": currency.upper(),
                "channel": channel,
                "merchant_or_beneficiary": merchant,
                "transaction_timestamp": datetime.combine(
                    transaction_date, transaction_time
                ).isoformat(),
                "transaction_status": transaction_status,
                "customer_reported_location": reported_location,
                "transaction_associated_location": transaction_location,
            }
            _show_result(client.create_case(payload), "Create case")

    with status_col:
        st.subheader("Check case status")
        with st.form("customer_status_form"):
            status_case_id = st.text_input("Case ID", key="customer_status_case")
            checked = st.form_submit_button("Get status")
        if checked:
            _show_result(client.get_case(status_case_id), "Case status")


def _analyst_view(client: FinTrustApiClient) -> None:
    st.header("Analyst workspace")
    queue_col, run_col = st.columns(2)
    with queue_col:
        st.subheader("Review queue")
        if st.button("Refresh review queue"):
            result = client.review_queue()
            _show_result(result, "Review queue")
            if result.ok and isinstance(result.body, list):
                st.dataframe(
                    result.body,
                    width="stretch",
                    alt="Pending fraud investigation review queue",
                )

    with run_col:
        st.subheader("Run investigation")
        with st.form("investigation_form"):
            case_id = st.text_input("Case ID", key="investigate_case")
            runtime = st.selectbox("Runtime", ["langgraph", "adk"])
            run = st.form_submit_button("Run investigation")
        if run:
            _show_result(client.investigate(case_id, runtime), "Investigation")

    st.subheader("Case report and evidence")
    report_case = st.text_input("Report/evidence case ID", key="report_case")
    report_col, evidence_col = st.columns(2)
    with report_col:
        if st.button("Load report"):
            _show_result(client.report(report_case), "Case report")
    with evidence_col:
        if st.button("Load evidence"):
            _show_result(client.case_evidence(report_case), "Case evidence")

    st.subheader("Record analyst decision")
    with st.form("decision_form"):
        decision_case = st.text_input("Decision case ID")
        decision = st.selectbox("Decision", ["APPROVE", "REJECT"])
        final_route = st.selectbox("Final route", ROUTES)
        rationale = st.text_area(
            "Rationale",
            help="Required; minimum 20 characters. The analyst identity is derived only from the API key.",
        )
        decided = st.form_submit_button("Submit decision")
    if decided:
        _show_result(
            client.decide(
                decision_case,
                {
                    "decision": decision,
                    "final_route": final_route,
                    "rationale": rationale,
                },
            ),
            "Analyst decision",
        )


def _auditor_view(client: FinTrustApiClient) -> None:
    st.header("Auditor workspace")
    audit_col, verify_col = st.columns(2)
    with audit_col:
        st.subheader("Case audit trail")
        case_id = st.text_input("Audit case ID")
        if st.button("Load audit trail"):
            result = client.case_audit(case_id)
            _show_result(result, "Case audit")
            if result.ok and isinstance(result.body, list):
                st.dataframe(
                    result.body,
                    width="stretch",
                    alt="Append-only audit events for the selected case",
                )
    with verify_col:
        st.subheader("Audit chain verification")
        if st.button("Verify append-only audit chain"):
            _show_result(client.verify_audit(), "Audit verification")


def _comparison_view(client: FinTrustApiClient) -> None:
    st.header("Runtime comparison")
    st.caption(
        "Compare normalized investigation results. For a fresh pair, provide two "
        "unused case IDs; the same request payload is sent to each runtime."
    )

    st.subheader("Compare existing reports")
    left, right = st.columns(2)
    with left:
        langgraph_case = st.text_input("LangGraph case ID", key="compare_lg")
    with right:
        adk_case = st.text_input("ADK case ID", key="compare_adk")
    if st.button("Compare reports"):
        _compare_report_results(
            client.report(langgraph_case), client.report(adk_case)
        )

    st.subheader("Run a fresh comparison pair")
    fixture_options = _fixture_options()
    fixture_id = st.selectbox("Fixture template", list(fixture_options))
    fixture_payload = dict(fixture_options[fixture_id])
    fixture_payload["case_id"] = "BFS-FRD-2001"
    payload_text = st.text_area(
        "Case payload JSON",
        value=json.dumps(fixture_payload, indent=2),
        height=300,
    )
    pair_left, pair_right = st.columns(2)
    with pair_left:
        fresh_langgraph = st.text_input(
            "Fresh LangGraph case ID", key="fresh_lg", placeholder="BFS-FRD-2001"
        )
    with pair_right:
        fresh_adk = st.text_input(
            "Fresh ADK case ID", key="fresh_adk", placeholder="BFS-FRD-2002"
        )
    if st.button("Create and run comparison pair"):
        try:
            payload = json.loads(payload_text)
        except json.JSONDecodeError as exc:
            st.error(f"Payload is not valid JSON: {exc}")
            return
        langgraph = _create_and_investigate(
            client, payload, fresh_langgraph, "langgraph"
        )
        adk = _create_and_investigate(client, payload, fresh_adk, "adk")
        _compare_report_results(langgraph, adk)


def _create_and_investigate(
    client: FinTrustApiClient,
    payload: dict[str, Any],
    case_id: str,
    runtime: str,
) -> ApiResult:
    created = client.create_case({**payload, "case_id": case_id})
    if not created.ok:
        return created
    return client.investigate(case_id, runtime)


def _compare_report_results(langgraph: ApiResult, adk: ApiResult) -> None:
    left, right = st.columns(2)
    with left:
        st.markdown("### LangGraph")
        _show_result(langgraph, "LangGraph result")
    with right:
        st.markdown("### Google ADK")
        _show_result(adk, "ADK result")
    if not (langgraph.ok and adk.ok):
        return
    metrics = {
        "route": _route(langgraph.body) == _route(adk.body),
        "priority": _priority(langgraph.body) == _priority(adk.body),
        "pending_human_review": _gate(langgraph.body) and _gate(adk.body),
        "citations_or_abstention": _citation_ok(langgraph.body)
        and _citation_ok(adk.body),
    }
    st.subheader("Agreement")
    st.dataframe(
        [{"metric": key, "matches": value} for key, value in metrics.items()],
        width="stretch",
        alt="Agreement metrics comparing LangGraph and Google ADK results",
    )


def _route(body: dict[str, Any]) -> Any:
    return body.get("report_recommendation", {}).get("recommended_route")


def _priority(body: dict[str, Any]) -> Any:
    return body.get("report_recommendation", {}).get(
        "evidence_backed_review_priority"
    )


def _gate(body: dict[str, Any]) -> bool:
    return (
        body.get("status") == "PENDING_ANALYST_REVIEW"
        and body.get("final_decision_by") == "HUMAN_ANALYST_REQUIRED"
    )


def _citation_ok(body: dict[str, Any]) -> bool:
    policy = body.get("policy_retrieval", {})
    return bool(policy.get("citations")) or bool(policy.get("abstained"))


def _fixture_options() -> dict[str, dict[str, Any]]:
    fixture_path = ROOT / "data/fixtures/cases.json"
    try:
        fixtures = json.loads(fixture_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"Manual JSON payload": {}}
    return {
        case_id: record["case"] for case_id, record in sorted(fixtures.items())
    }


def _show_result(result: ApiResult, title: str) -> None:
    if result.ok:
        st.success(f"{title}: HTTP {result.status_code}")
    else:
        st.error(f"{title}: HTTP {result.status_code}")
    if result.body is not None:
        st.json(result.body)


if __name__ == "__main__":
    main()
