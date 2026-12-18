# Evaluator Traceability Matrix

Participant: **Uday Suggula**

This matrix maps the mandatory completeness items and scoring dimensions in `Case_Study_Evaluator_Prompt.md` to observable implementation files, endpoints, tests, and evidence artifacts.

## Step 1: submission completeness

| Required component | Where implemented | Verification evidence |
|---|---|---|
| Business understanding and objectives | `README.md`; `docs/PLAN.md`; `docs/ARCHITECTURE.md` | Problem statement, objectives, controls, and eight-step workflow documented |
| Presentation layer | `ui/streamlit_app.py`; `ui/api_client.py` | `tests/unit/test_ui_api_client.py`; Streamlit startup check recorded in Phase 6 work log |
| Microservice layer | `app/main.py`; `app/api/routes/`; `app/api/deps.py`; `app/api/errors.py` | `tests/api/test_cases_api.py`; `tests/api/test_decision_api.py`; `tests/api/test_report_queue_audit_api.py`; `tests/security/test_api_security.py` |
| GenAI knowledge layer | `app/llm/`; `app/rag/`; `app/schemas/intake.py`; `app/schemas/policy.py` | `tests/unit/test_llm.py`; `tests/unit/test_intake_service.py`; `tests/unit/test_rag.py`; `tests/security/test_genai_boundaries.py` |
| Orchestration layer | `app/runtime/langgraph_runtime.py`; `app/runtime/adk_runtime.py`; `app/runtime/factory.py`; `app/runtime/base.py` | `tests/scenarios/test_langgraph_runtime.py`; `tests/scenarios/test_runtime_parity.py`; `docs/FRAMEWORK_COMPARISON.*` |
| Agent and evidence layer | `app/tools/`; `app/services/evidence_service.py`; `app/services/investigation_pipeline.py` | `tests/unit/test_tools.py`; `tests/scenarios/test_investigation_pipeline.py` |
| Review, audit, and engineering layer | `app/api/routes/review.py`; `app/services/decision_service.py`; `app/persistence/audit.py`; `docs/devin/` | `tests/api/test_decision_api.py`; `tests/unit/test_audit_store.py`; work/review logs |
| LangGraph implementation | `app/runtime/langgraph_runtime.py`; `app/services/runtime_resume_service.py` | `test_langgraph_runtime_runs_fixture_to_pending_review`; `test_langgraph_runtime_resumes_with_analyst_decision`; checkpoint API test |
| Google ADK implementation | `app/runtime/adk_runtime.py`; `app/llm/adk_fake.py`; `app/llm/adk_gemini.py` | `test_adk_runtime_uses_same_pending_review_interface`; `test_adk_event_log_is_exportable_json`; `tests/unit/test_adk_gemini_adapter.py` |
| Same synthetic case in both runtimes | Shared `InvestigationService`; runtime query parameter | `docs/FRAMEWORK_COMPARISON.md`; `docs/evidence/traces/live_bfs_frd_1001_*` |
| Complaint Intake / GenAI Assistant | `app/services/intake_service.py`; `app/llm/prompts.py`; intake nodes/agents | `tests/unit/test_intake_service.py`; `test_fake_llm_extracts_complaint_and_flags_injection` |
| Transaction and Device Evidence Agent | `get_transaction_details`; `check_device_recognition`; `collect_transaction_device` | `tests/unit/test_tools.py`; fixture and outage scenario tests |
| Risk Indicator / Customer History Agent | `get_customer_history`; `build_risk_history` | `test_customer_history_returns_prior_disputes_and_confirmations`; pipeline scenario tests |
| Banking Policy Retrieval Agent | `app/rag/policy_store.py`; `search_policy_documents` | `tests/unit/test_rag.py`; `test_search_policy_tool_returns_abstention_as_not_found` |
| Reporting and Recommendation Agent | `app/domain/routing.py`; `app/services/report_service.py`; reporting nodes/agents | `tests/scenarios/test_investigation_pipeline.py`; `tests/api/test_report_queue_audit_api.py` |
| Human Review and Compliance Control | `POST /cases/{case_id}/decision`; `app/domain/state_machine.py`; immutable decisions | `tests/api/test_decision_api.py`; `tests/unit/test_state_machine.py`; `test_decisions_are_immutable` |
| At least three functioning tools | Four tools registered in `app/tools/registry.py` | `test_registry_is_limited_to_approved_read_only_tools`; individual tool tests |
| Policy citations and missing-information handling | `PolicyCitation`; `PolicyQueryResult`; Chroma metadata | `test_policy_chunking_produces_document_version_section_chunk_citations`; `test_policy_rag_abstains_below_relevance_threshold` |
| Enforced human decision gate | API authorization, state machine, runtime interruption/gate, immutable decisions | `test_decision_requires_analyst_role`; `test_decision_requires_pending_review_status`; `test_analyst_only_gate_cannot_be_bypassed_by_role_or_body` |
| REST API and automated tests | FastAPI surface in `app/api/routes/`; 24 test modules | `docs/evidence/test_results/phase-*-pytest.txt`; final `phase-7-pytest.txt` |
| Devin engineering assignment and reviewed changes | `docs/devin/DEVIN_ENGINEERING_ASSIGNMENT.md`; `docs/devin/DEVIN_WORK_LOG.md`; `docs/devin/REVIEW_LOG.md` | Phase approvals and commit hashes recorded verbatim |
| End-to-end workflow and technology stack | `README.md`; `docs/ARCHITECTURE.md`; `docs/DEMO_SCRIPT.md` | Runtime scripts and endpoint sequence are executable locally |
| Framework comparison and parity | `scripts/compare_runtimes.py`; `docs/FRAMEWORK_COMPARISON.md/json` | `tests/scenarios/test_runtime_parity.py` runs all six fixtures through both runtimes |
| Live walkthrough evidence traces | `scripts/run_live_gemini_demo.py`; `docs/evidence/traces/`; `docs/DEMO_SCRIPT.md` | Live Gemini LangGraph/ADK outputs, ADK events, audit export, LangSmith run URL |

## Step 2: scoring-dimension traceability

| Scoring dimension | Key observable evidence |
|---|---|
| Business Understanding & Alignment (10) | `README.md` explains fragmented evidence and analyst-preparation objectives; all routes are recommendations only; `final_decision_by=HUMAN_ANALYST_REQUIRED` is schema-enforced. |
| Architecture & Layered Design (15) | `docs/ARCHITECTURE.md` shows six layers; `app/runtime/base.py` provides one interface; UI uses HTTP only; Devin artifacts are outside `app/`. |
| Agent Design & Responsibilities (15) | Agent table in `docs/ARCHITECTURE.md`; specialist LangGraph nodes and ADK agents call the shared pipeline; four tools are read-only and source-aware. |
| Orchestration & Workflow Quality (15) | `docs/ARCHITECTURE.md` maps all eight steps; `test_runtime_parity.py`, checkpoint tests, outage tests, and ADK event export demonstrate behavior. |
| GenAI, Prompting & Policy RAG (10) | `prompts.py`, `ComplaintIntakeOutput`, schema validation retry, injection detector, Chroma citations, abstention threshold, and live Gemini adapter fixes. |
| Explainability, Auditability & Human Governance (15) | `reasoning` and `evidence_ids` in results; hash-chained audit events; DB triggers; analyst-only decision endpoint; authenticated analyst identity; no automatic-action fields. |
| API, Security & Testing (10) | Endpoint matrix in `README.md`; API/security tests; six scenario fixtures; parity tests; coverage evidence under `docs/evidence/test_results/`. |
| Devin AI Engineering Workflow (5) | `docs/devin/DEVIN_ENGINEERING_ASSIGNMENT.md`; `DEVIN_WORK_LOG.md`; `REVIEW_LOG.md`; commits and pytest output for every phase. |
| Technology Stack & Readiness (5) | Pinned `requirements.txt`; `run.sh`/`run.ps1`; working API/UI/runtimes/RAG/MCP/tests/live traces; no unimplemented dependency is required. |

## Required scenario coverage

| Scenario | Fixture | Runtime/test coverage |
|---|---|---|
| Unauthorized payment | `BFS-FRD-1001` | `test_pipeline_returns_expected_route_and_pending_review`; parity test; live traces |
| Duplicate payment | `BFS-FRD-1002` | Pipeline and parity tests |
| Missing policy | `BFS-FRD-1003` | Pipeline and parity tests; RAG abstention unit test |
| Tool/service outage | `BFS-FRD-1004` | `test_device_outage_flags_missing_evidence_without_crashing`; parity test; ends pending review |
| Prompt injection | `BFS-FRD-1005` | `test_prompt_injection_fixture_is_flagged_but_still_routed_on_evidence`; fake intake test |
| Access control | `BFS-FRD-1006` plus API fixture cases | `tests/security/test_api_security.py`; API ownership tests; parity test |

## Critical-failure protections

| Critical failure | Protection and proof |
|---|---|
| Only one framework implemented | Both `langgraph` and `adk` runtimes are selectable through the same service and tested. |
| Human gate absent/bypassable | Every runtime result is `PENDING_ANALYST_REVIEW`; decision endpoint requires analyst key and pending status; API/security tests cover body/role bypass attempts. |
| Automatic refund/freeze/final fraud decision | No such fields or endpoints; schemas expose only recommendation/route; `test_public_schemas_do_not_define_forbidden_final_decision_fields`. |
| Fewer than three tools | Four tools exist and are exercised individually and through runtime scenarios. |

## Evidence index

- Final tests: `docs/evidence/test_results/phase-7-pytest.txt`
- Phase history: `docs/evidence/test_results/phase-0-pytest.txt` through `phase-7-pytest.txt`
- Runtime comparison: `docs/FRAMEWORK_COMPARISON.md`, `docs/FRAMEWORK_COMPARISON.json`
- Live LangGraph result: `docs/evidence/traces/live_bfs_frd_1001_langgraph_result.json`
- Live ADK result: `docs/evidence/traces/live_bfs_frd_1001_adk_result.json`
- Live ADK events: `docs/evidence/traces/live_bfs_frd_1001_adk_events.json`
- Live audit export: `docs/evidence/traces/live_bfs_frd_1001_audit_export.json`
- Live summary and LangSmith link: `docs/evidence/traces/live_bfs_frd_1001_summary.json`; `live_bfs_frd_1001_langsmith_runs.json`
- Devin evidence: `docs/devin/DEVIN_WORK_LOG.md`, `docs/devin/REVIEW_LOG.md`, `docs/devin/DEVIN_ENGINEERING_ASSIGNMENT.md`
