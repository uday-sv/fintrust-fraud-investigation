# Security and Governance

This document describes the controls that keep the investigation system read-only for AI components, human-governed for consequential decisions, and auditable end to end.

## Governance principle

The application is an analyst-preparation and routing system, not an automated decisioning system.

Guaranteed prohibitions:

- no automatic refund endpoint, field, service, tool, or runtime action
- no automatic account-freeze endpoint, field, service, tool, or runtime action
- no final fraud verdict from an AI component
- no analyst identity accepted from request bodies
- no customer-facing internal evidence endpoint

Every `InvestigationResult` is schema-validated with:

- `status=PENDING_ANALYST_REVIEW`
- `final_decision_by=HUMAN_ANALYST_REQUIRED`
- recommended route/priority only

The human decision is stored in the immutable `decisions` table and includes authenticated analyst identity, decision, rationale, final route, timestamp, and linked case/audit IDs.

## Authentication and authorization

Authentication uses the `X-API-Key` header and `API_KEYS_JSON`. Unknown keys receive a generic 401 response. The UI stores the key only in local Streamlit session state and sends it to FastAPI.

| Endpoint | Customer | Analyst | Auditor |
|---|---:|---:|---:|
| `GET /health` | yes | yes | yes |
| `POST /cases` | own customer ID only | yes | no |
| `GET /cases/{id}` | own cases only | yes | yes |
| `POST /cases/{id}/investigate` | no | yes | no |
| `GET /cases/{id}/report` | no | yes | yes |
| `GET /cases/{id}/evidence` | no | yes | yes |
| `GET /review-queue` | no | yes | no |
| `POST /cases/{id}/decision` | no | yes | no |
| `GET /cases/{id}/audit` | no | yes | yes |
| `GET /audit/verify` | no | no | yes |

Security tests cover unknown keys, cross-customer reads, analyst-only operations, role mismatch, and body-supplied identity rejection.

## Threat model and controls

| Threat | Control | Evidence |
|---|---|---|
| Unknown or malformed credential | Generic 401, no key details echoed | `test_api_rejects_unknown_key_without_details` |
| Customer accesses another customer's case | Ownership check and 404 semantics | `test_customer_isolation_is_enforced_on_case_reads` |
| Customer/analyst role bypass | Role checks in dependencies and endpoint tests | `test_analyst_only_gate_cannot_be_bypassed_by_role_or_body` |
| Analyst impersonation in JSON | Decision schema has no analyst field; `Principal` comes only from key | `test_decision_rejects_body_supplied_analyst_identity` |
| Decision replay or status bypass | State machine requires `PENDING_ANALYST_REVIEW`; immutable decision rows | `test_decision_requires_pending_review_status`; `test_decisions_are_immutable` |
| Audit tampering | SQLite `UPDATE`/`DELETE` triggers and SHA-256 `prev_hash` chain | `test_audit_events_hash_chain_and_immutability`; `/audit/verify` |
| Model performs a final action | Model only supplies intake/narrative; deterministic routing; no action fields | `test_public_schemas_do_not_define_forbidden_final_decision_fields` |
| Prompt injection in complaint text | Delimiters, instruction detection, input-validation flags, safe normalization | `test_intake_prompt_delimits_complaint_as_untrusted_data`; `test_fake_intake_extracts_flags_without_following_injected_instruction` |
| Retrieved policy text tries to direct actions | Policy docs treated as citation data; tools/rag forbidden from decision/write imports by AST tests | `test_tools_and_rag_do_not_import_decision_or_persistence_write_paths` |
| Tool mutates state | Approved registry is read-only; tool source has no SQL write operations | `test_registry_is_limited_to_approved_read_only_tools`; `test_tool_modules_contain_no_sql_write_operations` |
| Model returns invalid/malicious JSON | Strict Pydantic validation and one schema retry; deterministic invalid-output handling | `test_gemini_schema_validation_retries_once`; `test_gemini_invalid_json_raises_after_schema_retry` |
| Live LLM outage or rate limit | Retries, distinct fallback model, and deterministic narrative fallback where configured | `test_gemini_retries_and_falls_back_to_fallback_model`; live summary records narrative source |
| Uncontrolled LLM spend/calls | Persistent daily budget blocks calls before request | `test_daily_budget_guard_is_persistent`; `test_gemini_budget_exceeded_blocks_requester` |
| Missing evidence leads to guessing | `missing_evidence`, conservative `INSUFFICIENT_EVIDENCE_HOLD`, policy abstention | Outage and missing-policy scenario tests |
| UI bypasses API controls | HTTP-only client; no DB/Chroma connection in UI | `tests/unit/test_ui_api_client.py` |
| Secrets committed or logged | `.env`/reference ignores, `scripts/verify_repo_security.py`, token sourced only in shell | Phase checks in `docs/devin/DEVIN_WORK_LOG.md` |

## Human-gate enforcement points

The gate is protected at multiple independent layers:

1. **Runtime:** LangGraph interrupts before `human_review`; ADK workflow ends at `PENDING_ANALYST_REVIEW`.
2. **Service:** `DecisionService` accepts only an authenticated analyst principal and a pending case.
3. **State machine:** only legal transitions are permitted; pending review can move to `ANALYST_REVIEW`, then `CLOSED`.
4. **Persistence:** the decision insert, status transition, next case number, and audit append run in one transaction.
5. **Immutability:** decision and audit records cannot be updated or deleted.
6. **Tests:** API, state-machine, checkpoint, and static boundary tests cover the controls.

## Audit and traceability

`AuditStore` computes each event hash from canonical event content plus `prev_hash`. The first event uses `GENESIS`. Verification recomputes hashes and reports `chain_valid`, event count, and first/last hash.

Audit events include actor type/ID, action, case ID, timestamp, details, and hashes. Runtime details avoid raw secrets and full model prompts. The approved live-run artifacts include an exported audit file and a LangSmith run link.

## Data protection

- All bank data is synthetic fixture data.
- `reference/` and `.env` are ignored and not committed.
- Customer-facing case views expose less detail than analyst/auditor views.
- Evidence endpoints return normalized persisted evidence, not unbounded raw records.
- Secrets are read from the environment and never printed by scripts or tests.
- `.env.example` contains only local demo keys and no real credentials.

## Safe failure behavior

- Policy missing/below threshold: abstain, cite no fabricated passage, hold for analyst.
- Tool unavailable: return `UNAVAILABLE` in `tool_status`, preserve case, hold pending review.
- Invalid intake extraction: retry once then raise/record validation failure through the service path.
- Investigation runtime failure: case may transition to `INVESTIGATION_FAILED`; legal retry is `INVESTIGATION_FAILED -> INVESTIGATING -> PENDING_ANALYST_REVIEW`.
- Audit write failure: transaction rolls back rather than producing a partial status/decision.

## Residual limitations

- API keys are demo-grade for local evaluation; production would use an identity provider, secret store, TLS, rotation, and rate limits.
- The generated LangSmith URL depends on the configured project/workspace and may require an authenticated LangSmith session to view.
- Chroma approximate nearest-neighbor results can vary in lower-ranked passage order; tests assert meaningful parity (route, gate, citation presence, top citation) rather than brittle rank order.
