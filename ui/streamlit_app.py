from __future__ import annotations

import json
import os
from datetime import date, datetime, time
from typing import Any

import streamlit as st

from ui.api_client import ApiResult, FinTrustApiClient
from ui.demo_auth import DemoUser, authenticate

STATUS_COLORS = {
    "PENDING_ANALYST_REVIEW": "orange",
    "ESCALATE_TO_FRAUD_INVESTIGATION": "red",
    "REQUEST_CUSTOMER_VERIFICATION": "blue",
    "STANDARD_DISPUTE_REVIEW": "green",
    "INSUFFICIENT_EVIDENCE_HOLD": "gray",
    "HIGH": "red",
    "MEDIUM": "orange",
    "LOW": "green",
    "CASE_CREATED": "blue",
    "ANALYST_APPROVED": "green",
    "ANALYST_REJECTED": "red",
}


def main() -> None:
    st.set_page_config(
        page_title="FinTrust dispute review",
        page_icon=":material/account_balance:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _styles()
    _state_defaults()
    _header()

    user = st.session_state.get("demo_user")
    if user is None:
        _login()
        return

    base_url = _sidebar(user)
    with FinTrustApiClient(base_url, user.api_key) as client:
        health = client.health()
        if not health.ok:
            _api_error(health, "The API is not running. Start it with ./run.sh api.")
            return
        st.sidebar.caption(f"API connected · {health.body.get('llm_mode', 'unknown')} mode")

        if user.role == "customer":
            _customer_page(client, user)
        elif user.role == "analyst":
            _analyst_page(client)
        else:
            _auditor_page(client)


def _state_defaults() -> None:
    defaults: dict[str, Any] = {
        "analysis_case": "",
        "analysis_result": None,
        "analysis_evidence": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _styles() -> None:
    st.html(
        """
        <style>
        [data-testid="stAppViewContainer"] { background: #f7f9fb; }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stSidebar"] { background: #eef2f6; }
        .block-container { max-width: 1120px; padding-top: 1rem; padding-bottom: 3rem; }
        h1, h2, h3, [data-testid="stSidebar"] * { color: #17324d; }
        .stButton > button, .stFormSubmitButton > button,
        [data-testid="stSidebar"] .stButton > button {
            background: #17577a;
            border: 1px solid #17577a;
            border-radius: 8px;
            color: #ffffff;
        }
        .stButton > button:hover, .stFormSubmitButton > button:hover {
            background: #104862;
            border-color: #104862;
            color: #ffffff;
        }
        </style>
        """
    )


def _header() -> None:
    with st.container(border=True):
        st.title("FinTrust dispute review")
        st.markdown(
            "A simple, human-governed fraud investigation demo. "
            "AI prepares the evidence; a person records every decision."
        )


def _login() -> None:
    _, center, _ = st.columns([1, 1.5, 1])
    with center:
        with st.container(border=True):
            st.subheader("Sign in")
            account_type = st.segmented_control(
                "Account type",
                ["Customer", "Staff"],
                default="Customer",
            )
            with st.form("demo_login"):
                if account_type == "Customer":
                    identifier = st.text_input("Customer ID", placeholder="CUST-1024")
                    secret = st.text_input("PIN", type="password")
                else:
                    identifier = st.text_input("Username")
                    secret = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign in", width="stretch")
            st.caption(
                "Demo credentials: CUST-1024 / 1234 · "
                "analyst1 / Analyst@123 · auditor1 / Auditor@123"
            )
    if submitted:
        user = authenticate(account_type, identifier, secret)
        if user is None:
            st.error("Invalid credentials")
        else:
            st.session_state.demo_user = user
            st.rerun()


def _sidebar(user: DemoUser) -> str:
    st.sidebar.markdown("### Account")
    st.sidebar.success(f"Logged in as {user.display_name} ({user.role})")
    if st.sidebar.button("Logout", width="stretch"):
        st.session_state.clear()
        st.rerun()
    st.sidebar.divider()
    return st.sidebar.text_input(
        "API URL",
        value=os.getenv("API_BASE_URL", "http://127.0.0.1:8000"),
    )


def _customer_page(client: FinTrustApiClient, user: DemoUser) -> None:
    st.header("Customer")
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.subheader("Raise a dispute")
        with st.form("raise_dispute"):
            st.text_input("Customer ID", value=user.username, disabled=True)
            transaction_id = st.text_input("Transaction ID", placeholder="TXN-20001")
            allegation = st.selectbox(
                "What happened?", ["unauthorized", "duplicate", "suspicious"]
            )
            amount = st.number_input("Amount", min_value=0.01, value=100.00)
            currency = st.text_input("Currency", value="INR", max_chars=3)
            channel = st.text_input("Payment channel", value="online_card")
            merchant = st.text_input("Merchant or beneficiary")
            transaction_date = st.date_input("Transaction date", value=date.today())
            transaction_time = st.time_input("Transaction time", value=time(12, 0))
            transaction_status = st.text_input("Transaction status", value="posted")
            reported_location = st.text_input("Your location")
            transaction_location = st.text_input("Transaction location")
            complaint = st.text_area(
                "Tell us what happened", max_chars=4000, height=140
            )
            submitted = st.form_submit_button("Submit dispute", width="stretch")

        if submitted:
            case_id = _new_case_id()
            payload = {
                "case_id": case_id,
                "customer_id": user.username,
                "transaction_id": transaction_id,
                "allegation_type": allegation,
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
            result = client.create_case(payload)
            if result.ok:
                st.success(f"Dispute submitted. Your case ID is {case_id}.")
                with st.expander("Details"):
                    st.json(result.body)
            else:
                _api_error(result)

    with right:
        st.subheader("My cases")
        _my_cases(client)


def _new_case_id() -> str:
    return f"BFS-FRD-{str(int(datetime.now().timestamp()))[-4:]}"


def _my_cases(client: FinTrustApiClient) -> None:
    result = client.list_cases()
    if not result.ok:
        _api_error(result)
        return
    if not result.body:
        st.info("No cases yet.")
        return
    _case_list_table(result.body, "Cases submitted by this customer")


def _case_list_table(cases: list[dict[str, Any]], alt: str) -> None:
    st.dataframe(
        [
            {
                "Case": item.get("case_id"),
                "Status": _label(item.get("status", "Unknown")),
                "Created": _short_time(item.get("created_at")),
                "Route": _label(item.get("recommended_route") or "—"),
                "Priority": item.get("review_priority") or "—",
            }
            for item in cases
        ],
        width="stretch",
        hide_index=True,
        alt=alt,
    )


def _analyst_page(client: FinTrustApiClient) -> None:
    st.header("Analyst")
    case_result = client.list_cases()
    if not case_result.ok:
        _api_error(case_result)
        return
    cases = case_result.body or []
    if not cases:
        st.info("No cases have been created yet.")
        return

    left, right = st.columns([1.1, 1], gap="large")
    with left:
        st.subheader("Case list")
        _case_list_table(cases, "All cases and their review status")
        selected = st.selectbox(
            "Selected case", [item["case_id"] for item in cases]
        )
    selected_case = next(item for item in cases if item["case_id"] == selected)

    if st.session_state.analysis_case != selected:
        st.session_state.analysis_case = selected
        st.session_state.analysis_result = None
        st.session_state.analysis_evidence = None

    with right:
        st.subheader("Investigate")
        if selected_case.get("status") == "CASE_CREATED":
            runtime = st.selectbox(
                "Runtime", ["langgraph", "adk"], format_func=str.title
            )
            if st.button("Run investigation", width="stretch"):
                result = client.investigate(selected, runtime)
                if result.ok:
                    st.session_state.analysis_result = result.body
                    evidence = client.case_evidence(selected)
                    st.session_state.analysis_evidence = (
                        evidence.body if evidence.ok else result.body
                    )
                    st.success("Investigation finished")
                elif result.status_code == 504:
                    st.warning(
                        "Investigation is taking longer than expected. "
                        "Refresh in a moment."
                    )
                elif result.status_code == 409:
                    st.info("This case has already been investigated.")
                    if st.button(
                        "Load report", key=f"load_report_{selected}", width="stretch"
                    ):
                        _load_saved_analysis(client, selected)
                else:
                    _show_result(result, "Investigation finished")
        else:
            st.info("This case has already been investigated.")
            if st.button(
                "Load report", key=f"load_report_{selected}", width="stretch"
            ):
                _load_saved_analysis(client, selected)

    result = st.session_state.analysis_result
    if result:
        _analysis_summary(result, st.session_state.analysis_evidence or result)
        _decision_form(client, selected, result)


def _load_saved_analysis(client: FinTrustApiClient, case_id: str) -> None:
    report = client.report(case_id)
    if not report.ok:
        _show_result(report, "Saved report loaded")
        return
    evidence = client.case_evidence(case_id)
    st.session_state.analysis_result = report.body
    st.session_state.analysis_evidence = (
        evidence.body if evidence.ok else report.body
    )
    if evidence.ok:
        st.success("Saved report loaded")
    else:
        _api_error(evidence)


def _analysis_summary(result: dict[str, Any], evidence: dict[str, Any]) -> None:
    report = result.get("report_recommendation", {})
    normalized = report.get("normalized_case_report", {})
    route = report.get("recommended_route", "UNKNOWN")
    priority = report.get("evidence_backed_review_priority", "UNKNOWN")

    cards = st.columns(3)
    with cards[0]:
        _card("Status", "Pending review")
    with cards[1]:
        _card("Route", _label(route))
    with cards[2]:
        _card("Priority", priority)

    st.subheader("Summary")
    st.write(normalized.get("summary", "No summary returned."))
    if normalized.get("narrative"):
        st.caption(normalized["narrative"])

    st.subheader("Evidence")
    _evidence_table(evidence)
    risk = result.get("risk_indicator_history", {})
    st.caption(
        "Indicators: "
        + ", ".join(risk.get("observed_indicators") or ["none"])
        + " · Missing: "
        + ", ".join(risk.get("missing_evidence") or ["none"])
    )

    st.subheader("Policy citations")
    citations = result.get("policy_retrieval", {}).get("citations", [])
    if citations:
        st.dataframe(citations, width="stretch", hide_index=True, alt="Policy citations")
    else:
        st.info(result.get("policy_retrieval", {}).get("abstention_reason", "No policy citations returned."))

    with st.expander("Details"):
        st.json({"investigation": result, "evidence": evidence})


def _evidence_table(evidence: dict[str, Any]) -> None:
    tx = evidence.get("transaction_device_evidence", {})
    details = tx.get("transaction_details") or {}
    device = tx.get("device_recognition") or {}
    rows = [
        {
            "Item": "Transaction",
            "Value": f"{details.get('amount', '—')} {details.get('currency', '')} · {details.get('merchant_or_beneficiary', '—')}",
        },
        {
            "Item": "Device",
            "Value": "Recognized" if device.get("recognized") else "Not recognized",
        },
        {
            "Item": "Authentication",
            "Value": _label(tx.get("authentication_evidence_status", "UNKNOWN")),
        },
    ]
    st.dataframe(rows, width="stretch", hide_index=True, alt="Key transaction and device evidence")


def _decision_form(
    client: FinTrustApiClient, case_id: str, result: dict[str, Any]
) -> None:
    st.subheader("Record decision")
    recommended = result.get("report_recommendation", {}).get(
        "recommended_route", "INSUFFICIENT_EVIDENCE_HOLD"
    )
    with st.form("analyst_decision"):
        decision = st.selectbox("Decision", ["APPROVE", "REJECT"])
        reason = st.text_area("Reason", height=110)
        submitted = st.form_submit_button("Submit decision", width="stretch")
    if submitted:
        final_route = (
            recommended if decision == "APPROVE" else "INSUFFICIENT_EVIDENCE_HOLD"
        )
        response = client.decide(
            case_id,
            {"decision": decision, "rationale": reason, "final_route": final_route},
        )
        _show_result(response, "Decision saved")


def _auditor_page(client: FinTrustApiClient) -> None:
    st.header("Auditor")
    st.subheader("Case audit log")
    with st.form("audit_case"):
        case_id = st.text_input("Case ID", placeholder="BFS-FRD-1001")
        loaded = st.form_submit_button("Load audit log", width="stretch")
    if loaded:
        result = client.case_audit(case_id)
        if result.ok and isinstance(result.body, list):
            st.dataframe(
                result.body,
                width="stretch",
                hide_index=True,
                alt="Append-only audit events for the selected case",
            )
        _show_result(result, "Audit log")

    st.subheader("Audit integrity")
    if st.button("Verify audit chain", width="stretch"):
        result = client.verify_audit()
        if result.ok and result.body.get("chain_valid"):
            st.success("Audit chain verification: PASS")
        else:
            st.error("Audit chain verification: FAIL")
        with st.expander("Details"):
            st.json(result.body)


def _card(title: str, value: str) -> None:
    with st.container(border=True):
        st.caption(title)
        _badge(value)


def _badge(value: str) -> None:
    color = STATUS_COLORS.get(value, "blue")
    st.badge(_label(value), color=color)


def _label(value: Any) -> str:
    return str(value or "Unknown").replace("_", " ").title()


def _short_time(value: Any) -> str:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).strftime(
            "%Y-%m-%d %H:%M"
        )
    except ValueError:
        return str(value or "")


def _show_result(result: ApiResult, success_title: str) -> None:
    if result.ok:
        st.success(success_title)
    else:
        _api_error(result)
    if result.body is not None:
        with st.expander("Details"):
            st.json(result.body)


def _api_error(result: ApiResult, fallback: str = "The request could not be completed.") -> None:
    detail = ""
    if isinstance(result.body, dict):
        detail = str(result.body.get("detail", ""))
    if result.status_code == 503 or "unavailable" in detail.lower():
        st.error("The API is not running. Start it with ./run.sh api.")
    elif result.status_code in {401, 403}:
        st.error("This demo user does not have permission for that action.")
    elif result.status_code == 404:
        st.error("The requested case was not found.")
    elif result.status_code == 409:
        st.warning("That case already exists.")
    else:
        st.error(detail or fallback)


if __name__ == "__main__":
    main()
