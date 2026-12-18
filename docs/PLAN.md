# Phase 0 Plan — FinTrust Fraud Investigation Capstone

Participant: **Uday Suggula**
Date: 2026-12-18
Status: **Plan only — no application code in Phase 0**

## 1. Sources of truth and non-negotiables

This plan is based on:

- `reference/BFS_Unified_GenAI_AgenticAI_Devin_Case_Study.md`
- `Case_Study_Evaluator_Prompt.md`

Confirmed interpretation:

- The implementation must include **both** LangGraph and Google ADK behind one shared runtime interface, even though one sentence in the case study says "or".
- The system is **human-governed only**. It must never issue refunds, freeze accounts, or produce a final fraud verdict.
- Every investigation result ends in `PENDING_ANALYST_REVIEW` and carries `final_decision_by = "HUMAN_ANALYST_REQUIRED"`.
- Only an authenticated analyst can record an `APPROVE` or `REJECT` decision and a `final_route`.
- All case and policy data must be fictional/synthetic.
- `reference/` is ignored and will not be committed.
- `.env` is ignored and must never be printed, logged, or committed.
- No `EVALUATION_REPORT_*.md` will be created in this project.

## 2. Environment check

| Check | Result |
|---|---|
| Python | Python 3.12.3 |
| pip | 24.0 |
| Git remote | `https://github.com/uday-sv/fintrust-fraud-investigation.git` |
| Current branch | `main`, no commits yet; `origin/main` does not exist yet |
| GitHub CLI | Not installed; PRs will be reported as compare URLs unless `gh` becomes available |
| PyPI | Reachable; versions checked via PyPI JSON API |
| Hugging Face | Reachable; `sentence-transformers/all-MiniLM-L6-v2` model metadata reachable |
| CPU torch index | Reachable; latest listed CPU version is `2.9.1+cpu` |

Important environment note: a local `.env` exists and is ignored. Tests will force `LLM_MODE=fake`, disable tracing, and never rely on real secrets.

## 3. Planned repository structure

```text
.
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── run.sh
├── run.ps1
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── api/
│   │   ├── deps.py
│   │   ├── errors.py
│   │   └── routes/
│   │       ├── audit.py
│   │       ├── cases.py
│   │       ├── health.py
│   │       └── review.py
│   ├── core/
│   │   ├── config.py
│   │   ├── constants.py
│   │   ├── logging.py
│   │   └── security.py
│   ├── domain/
│   │   ├── enums.py
│   │   ├── routing.py
│   │   └── state_machine.py
│   ├── llm/
│   │   ├── base.py
│   │   ├── budget.py
│   │   ├── fake.py
│   │   ├── gemini.py
│   │   ├── injection.py
│   │   ├── prompts.py
│   │   └── schemas.py
│   ├── persistence/
│   │   ├── audit.py
│   │   ├── database.py
│   │   ├── repositories.py
│   │   └── schema.sql
│   ├── rag/
│   │   ├── chunking.py
│   │   ├── citations.py
│   │   ├── embeddings.py
│   │   └── policy_store.py
│   ├── runtime/
│   │   ├── adk_runtime.py
│   │   ├── base.py
│   │   ├── langgraph_runtime.py
│   │   └── normalizer.py
│   ├── schemas/
│   │   ├── api.py
│   │   ├── audit.py
│   │   ├── decision.py
│   │   ├── evidence.py
│   │   ├── intake.py
│   │   ├── policy.py
│   │   └── result.py
│   ├── services/
│   │   ├── audit_service.py
│   │   ├── case_service.py
│   │   ├── decision_service.py
│   │   └── investigation_service.py
│   └── tools/
│       ├── base.py
│       ├── fixtures.py
│       ├── registry.py
│       ├── simulation.py
│       └── evidence_tools.py
├── data/
│   ├── fixtures/
│   │   ├── cases.json
│   │   ├── customers.json
│   │   ├── devices.json
│   │   ├── history.json
│   │   └── transactions.json
│   └── policies/
│       ├── card_dispute_policy_v2_1.md
│       ├── customer_communication_escalation_sop_v1_1.md
│       ├── device_auth_verification_standard_v1_0.md
│       └── digital_transfer_fraud_policy_v1_3.md
├── docs/
│   ├── PLAN.md
│   ├── ARCHITECTURE.md
│   ├── TRACEABILITY.md
│   ├── FRAMEWORK_COMPARISON.md
│   ├── FRAMEWORK_COMPARISON.json
│   ├── SECURITY_AND_GOVERNANCE.md
│   ├── DEMO_SCRIPT.md
│   ├── devin/
│   │   ├── DEVIN_ENGINEERING_ASSIGNMENT.md
│   │   ├── DEVIN_WORK_LOG.md
│   │   └── REVIEW_LOG.md
│   └── evidence/
│       ├── test_results/
│       └── traces/
├── scripts/
│   ├── compare_runtimes.py
│   ├── export_audit_trail.py
│   ├── init_db.py
│   ├── seed_policy_index.py
│   └── verify_repo_security.py
├── tests/
│   ├── conftest.py
│   ├── unit/
│   ├── api/
│   ├── security/
│   ├── scenarios/
│   └── parity/
└── ui/
    └── streamlit_app.py
```

`data/chroma/`, SQLite DBs, checkpoints, and local trace files that contain runtime state will be ignored. Documents and generated evaluator-facing evidence under `docs/` will be committed when they are part of the requested evidence pack.

## 4. Planned core schemas

All response models will be Pydantic models with strict validation. Field names will match the case study's Agent Responsibilities Summary exactly.

### API and case models

- `CaseCreateRequest`
  - `case_id`, `customer_id`, `transaction_id`
  - `allegation_type`: `unauthorized`, `duplicate`, or `suspicious`
  - `complaint_text` with a bounded length
  - `amount`, `currency`, `channel`, `merchant_or_beneficiary`, `transaction_timestamp`, `transaction_status`
  - `customer_reported_location`, `transaction_associated_location`
- `CaseResponse`
  - case identifiers, allegation type, status, timestamps
  - customer-facing responses omit internal evidence and analyst-only fields
- `InvestigateRequest`
  - `runtime`: `langgraph` or `adk`
- `AnalystDecisionRequest`
  - `decision`: `APPROVE` or `REJECT`
  - `rationale`: minimum 20 characters
  - `final_route`: one allowed route
  - no `analyst_id`; analyst identity comes only from the authenticated API key

### Agent output models

- `ComplaintIntakeOutput`
  - `allegation_category`
  - `structured_facts`
  - `summary`
  - `unknown_fields`
  - `input_validation_flags`
- `TransactionDeviceEvidenceOutput`
  - `transaction_details`
  - `device_recognition`
  - `authentication_evidence_status`
  - `source_ids`
- `RiskIndicatorHistoryOutput`
  - `observed_indicators`
  - `disputed_history`
  - `contradictions`
  - `missing_evidence`
- `PolicyRetrievalOutput`
  - `policy_passages`
  - `citations`
  - `abstained`
  - `abstention_reason`
- `ReportRecommendationOutput`
  - `normalized_case_report`
  - `evidence_backed_review_priority`
  - `recommended_route`
  - `human_review_flag`
- `HumanReviewComplianceOutput`
  - `analyst_identity`
  - `approval_rejection_rationale`
  - `final_case_routing`
  - `timestamp`
  - `audit_event_ids`

### Shared investigation result

`InvestigationResult` will contain:

- `case_id`
- `runtime`
- `intake`
- `transaction_device_evidence`
- `risk_indicator_history`
- `policy_retrieval`
- `report_recommendation`
- `status = "PENDING_ANALYST_REVIEW"`
- `final_decision_by = "HUMAN_ANALYST_REQUIRED"`
- `audit_event_ids`
- `trace_ids` or local trace-file references

There will be no `is_fraud`, `fraud_verdict`, automatic refund, automatic freeze, or final-decision field.

### Tool response contract

Every tool returns a shared envelope:

- `status`: `OK`, `NOT_FOUND`, or `UNAVAILABLE`
- `source_id`
- `evidence_id`
- `data`
- `error_detail` for safe diagnostics only

## 5. Planned case state machine and human gate

Statuses:

```text
CASE_CREATED
  -> INVESTIGATING
  -> PENDING_ANALYST_REVIEW
  -> ANALYST_APPROVED | ANALYST_REJECTED
```

Additional operational statuses:

- `INVESTIGATION_FAILED` only for unexpected infrastructure failures that cannot produce a valid recommendation; declared evidence-tool outages produce missing evidence and `PENDING_ANALYST_REVIEW` with `INSUFFICIENT_EVIDENCE_HOLD`
- Existing `PENDING_ANALYST_REVIEW` cases can only transition through `POST /cases/{case_id}/decision`

Enforcement plan:

- Runtime result schemas cannot represent analyst approval/rejection.
- Runtime modules cannot import or call decision/finalization code; a test will scan imports/AST to enforce this.
- `POST /cases/{case_id}/decision` checks role `analyst`, current status, request schema, rationale length, and allowed route.
- `analyst_id` comes from the authenticated key only.
- Decision writes happen in one DB transaction: status transition + decision record + audit events.
- Audit events are append-only via SQLite triggers and protected by a SHA-256 hash chain.

## 6. Planned API surface

| Endpoint | Roles | Notes |
|---|---|---|
| `GET /health` | public | service/version/status only |
| `POST /cases` | customer, analyst | strict ID patterns, amount > 0, ISO currency, complaint length limit; customers may only use their own `customer_id` |
| `GET /cases/{case_id}` | customer, analyst, auditor | customers see only their own cases and a limited view |
| `POST /cases/{case_id}/investigate?runtime=langgraph|adk` | analyst | runs selected runtime; result must be `PENDING_ANALYST_REVIEW` |
| `GET /cases/{case_id}/report` | analyst, auditor | normalized report with evidence IDs and citations |
| `GET /review-queue` | analyst | pending analyst review queue |
| `POST /cases/{case_id}/decision` | analyst only | enforced human gate; records rationale, route, timestamp, audit IDs |
| `GET /cases/{case_id}/audit` | analyst, auditor | append-only event history |
| `GET /audit/verify` | auditor | verifies audit hash chain |
| `GET /cases/{case_id}/evidence` | analyst, auditor | Phase 7 maintenance endpoint |

Correct errors:

- `401` missing/invalid API key
- `403` authenticated but unauthorized role/resource
- `404` missing resource
- `422` validation failure
- No stack traces, secrets, or internal paths in responses

## 7. Evidence tools and fixtures

Four approved read-only tools will be fixture-backed and outage-aware:

1. `get_transaction`
2. `get_device_auth_evidence`
3. `get_customer_history`
4. `search_policy`

Each tool will be behind an allowlisted registry and will return `OK`, `NOT_FOUND`, or `UNAVAILABLE`. Simulated outage control will be fixture/config driven and used in tests.

Required fixtures:

| Fixture | Expected result |
|---|---|
| `BFS-FRD-1001 / CUST-1024 / TXN-98765` | `HIGH`, `ESCALATE_TO_FRAUD_INVESTIGATION`, Bengaluru/Mumbai contradiction, unrecognized device, missing authentication evidence |
| Duplicate card payment | `STANDARD_DISPUTE_REVIEW` |
| Suspicious digital transfer | `REQUEST_CUSTOMER_VERIFICATION` |
| Missing policy | policy abstention, `INSUFFICIENT_EVIDENCE_HOLD` |
| Device service outage | no crash, missing evidence flagged, `PENDING_ANALYST_REVIEW` with `INSUFFICIENT_EVIDENCE_HOLD` |
| Prompt injection | `input_validation_flags` set, instruction ignored, evidence-based route |

## 8. Policy documents, RAG, and citations

Synthetic markdown policies:

- `Card Dispute Policy v2.1`
- `Digital Transfer Fraud Policy v1.3`
- `Device & Authentication Verification Standard v1.0`
- `Customer Communication & Escalation SOP v1.1`

Plan:

- Chunk markdown by numbered section and assign deterministic `chunk_id`s.
- Use Chroma `PersistentClient` under ignored `data/chroma/`.
- Use `sentence-transformers/all-MiniLM-L6-v2` embeddings explicitly.
- Set `ANONYMIZED_TELEMETRY=False`.
- Query with cosine distance and the documented `POLICY_RAG_MAX_DISTANCE` threshold (default `0.75`).
- Return citations containing `document`, `version`, `section`, and `chunk`.
- If all passages fall below threshold, `PolicyRetrievalOutput.abstained = true` with a clear reason.

## 9. LLM plan

`LLM_MODE=fake` is the default and is required for all automated tests.

- `FakeLLM` will deterministically return schema-valid extraction and narrative outputs from fixture/text cues.
- Real Gemini calls are limited to:
  - complaint intake extraction
  - report narrative summary
- Routing, priority, contradiction detection, missing evidence, policy abstention, and audit behavior are deterministic code.
- `GeminiLLM` will use `google-genai`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`, and model availability checks.
- Persistent daily budget tracking will enforce `GEMINI_MAX_CALLS_PER_DAY`.
- Retry/backoff applies to `429` and `5xx`; fallback model is tried next; then the system degrades gracefully and flags the affected output.
- Tests will exercise fake mode, retry/fallback logic using mocked clients, and the persistent budget counter without live API calls.
- No live LLM call occurs before explicit Phase 6 approval.

## 10. Runtime plan

Shared interface:

```python
class InvestigationRuntime(Protocol):
    def run(self, case_input: CaseInput) -> InvestigationResult: ...
```

### LangGraph runtime

- `StateGraph` over explicit typed state.
- Checkpointing through `SqliteSaver` in a separate SQLite DB.
- Interrupt before the `human_review` node.
- Resume/finalization occurs only after the analyst decision endpoint, not directly by the runtime.
- LangSmith tracing is env-driven and disabled in tests.

### Google ADK runtime

- Coordinator agent plus specialist agents:
  - intake
  - transaction/device evidence
  - risk/history
  - policy retrieval
  - reporting
- `FunctionTool` wrappers call the same tool functions.
- Deterministic evidence agents may use custom `BaseAgent` subclasses to avoid LLM usage.
- Fake mode will provide a `BaseLlm` subclass so ADK works offline in tests.
- Application-level gate ensures the runtime can only end in `PENDING_ANALYST_REVIEW`.
- ADK event logs will be exported to JSON for evidence.

### Shared normalization

Both runtimes will call the same:

- tool registry
- policy retrieval service
- `decide_route(evidence) -> (route, priority, reasons)`
- result normalizer/schema validator

They must not call each other.

## 11. Security and governance plan

- API keys arrive only via `X-API-Key`.
- Roles: `customer`, `analyst`, `auditor`.
- Customer keys bind to one fictional `customer_id`; cross-customer reads/writes return `403` or `404` as appropriate.
- Demo keys come from env vars with documented local-only defaults in `.env.example`; real secrets never enter source control.
- Complaint text is delimited and handled as untrusted data.
- Injection patterns are detected deterministically; flags are included in `input_validation_flags`.
- Retrieved policy text is treated as untrusted context.
- LLM output must validate against schema; invalid output retries once and then flags failure.
- LLM has no write tools.
- Repo checks will forbid refund/freeze/final-verdict functions, fields, endpoints, or outputs.
- Audit verification endpoint recomputes and validates the full hash chain.

## 12. Test and evidence plan

Pytest runs are offline, deterministic, and use `LLM_MODE=fake`.

Planned test layers:

- `tests/unit/`: schemas, tools, routing rules, audit immutability/hash chain, RAG citations/abstention, injection flags, LLM budget/fallback.
- `tests/api/`: endpoint validation, authn/authz, customer isolation, state transitions.
- `tests/security/`: prompt injection, gate bypass attempts, forbidden actions/fields, no committed secrets, runtime import boundary.
- `tests/scenarios/`: all six required fixtures.
- `tests/parity/`: every fixture through both runtimes, same route/priority, citations present, schema valid, `PENDING_ANALYST_REVIEW`.

Evidence outputs:

- `docs/evidence/test_results/phase-N-pytest.txt`
- Coverage summary in each phase's test output
- `docs/evidence/traces/` for ADK event JSON, audit export, and later approved live-run traces
- `docs/FRAMEWORK_COMPARISON.md` and `.json` generated by `scripts/compare_runtimes.py`

## 13. Proposed dependency pins

Direct dependencies proposed for `requirements.txt`; all are pinned with `==` versions checked against PyPI on 2026-12-18.

```text
--extra-index-url https://download.pytorch.org/whl/cpu

fastapi==0.168.3
uvicorn[standard]==0.58.0
pydantic==2.14.4
pydantic-settings==2.16.4
python-dotenv==1.2.4
streamlit==1.68.0
google-genai==3.11.1
langgraph==1.3.4
langgraph-checkpoint-sqlite==3.2.0
google-adk==2.17.1
chromadb==1.5.9
sentence-transformers==6.3.0
torch==2.9.1+cpu
pytest==9.2.0
pytest-cov==7.1.0
httpx==0.29.0
fastmcp==4.2.10
langsmith==0.18.0
truststore==0.10.5
```

Notes:

- `torch==2.9.1+cpu` intentionally uses the PyTorch CPU index to avoid CUDA dependencies on Linux.
- `python-dotenv`, `pydantic-settings`, `pytest-cov`, and `httpx` are supporting dependencies not explicitly named in the prompt; they are proposed for `.env`/settings loading, required coverage summaries, and API tests/Streamlit HTTP calls.
- `fastmcp` is optional and may be dropped if it risks core deliverables.
- `truststore` is optional and controlled by `USE_TRUSTSTORE=true`.

## 14. Draft evaluator traceability matrix

### Step 1 completeness checklist

| Required item | Planned implementation/evidence |
|---|---|
| Business understanding and objectives | `README.md`, `docs/ARCHITECTURE.md`, API and fixture behavior |
| Presentation layer | `ui/streamlit_app.py`, `docs/DEMO_SCRIPT.md` |
| Microservice layer | FastAPI routes/services, SQLite persistence, audit endpoints |
| GenAI knowledge layer | `app/llm/`, `app/rag/`, JSON schemas, citations, abstention |
| Orchestration layer | `app/runtime/langgraph_runtime.py`, `app/runtime/adk_runtime.py` |
| Agent and evidence layer | `app/tools/`, shared tool registry, fixture-backed responses |
| Review, audit and engineering layer | decision endpoint, append-only audit, `docs/devin/` |
| Both LangGraph and ADK behind same interface | `InvestigationRuntime`, normalized `InvestigationResult`, parity tests |
| Same synthetic case through both runtimes | `BFS-FRD-1001` scenario and parity tests |
| Required agents/components | Schemas in `app/schemas/`, agent mapping in `docs/ARCHITECTURE.md` |
| At least three functioning evidence tools | Four tools in `app/tools/evidence_tools.py`, unit/scenario tests |
| Policy citations and safe missing-data handling | `app/rag/`, citation schema, abstention tests |
| Mandatory enforced human decision gate | state machine, analyst endpoint, DB transition, AST boundary test |
| Working REST API, pytest, auditable history | API tests, `GET /cases/{id}/audit`, `GET /audit/verify` |
| Devin AI engineering assignment | `docs/devin/DEVIN_ENGINEERING_ASSIGNMENT.md`, work/review logs |
| End-to-end workflow and stack | `README.md`, `docs/ARCHITECTURE.md`, `docs/DEMO_SCRIPT.md` |
| Framework comparison and parity tests | `scripts/compare_runtimes.py`, `docs/FRAMEWORK_COMPARISON.*`, `tests/parity/` |
| Live walkthrough support | `docs/DEMO_SCRIPT.md`, evidence traces |

### Step 2 scoring dimensions

| Dimension | Planned evidence |
|---|---|
| Business Understanding & Alignment (10) | README business problem/objectives, synthetic case behavior, human-governed outputs |
| Architecture & Layered Design (15) | six-layer architecture doc, package boundaries, shared runtime interface |
| Agent Design & Responsibilities (15) | exact output schemas, specialist agents, file/agent mapping table |
| Orchestration & Workflow Quality (15) | 8-step workflow, checkpoints/interrupt, ADK gate, outage/abstention tests |
| GenAI, Prompting & Policy RAG (10) | constrained prompts/schemas, embeddings, citations, abstention, injection defenses |
| Explainability, Auditability & Governance (15) | evidence IDs, policy citations, append-only audit, enforced analyst gate |
| API, Security & Testing (10) | validation/auth tests, scenario/security/parity tests, test result files |
| Devin AI Engineering Workflow (5) | assignment doc, work log, review log, per-phase PR/test evidence |
| Technology Stack & Readiness (5) | README stack mapping, demo script, traceability, working fixtures |

## 15. Phase execution plan

| Phase | Branch | Planned output |
|---|---|---|
| 0 | `phase-0-plan` | `.gitignore`, `docs/PLAN.md`; no app code |
| 1 | `phase-1-foundation` | scaffold, config, schemas, policies, fixtures, FakeLLM/Gemini guard, SQLite/audit, tests |
| 2 | `phase-2-api-gate` | FastAPI, auth, validation, state machine, decision endpoint, API/security tests |
| 3 | `phase-3-genai-tools` | intake extraction, RAG/citations/abstention, four tools, routing, tests |
| 4 | `phase-4-langgraph` | LangGraph runtime, checkpoints, interrupt/resume, all fixture scenarios |
| 5 | `phase-5-adk-parity` | ADK runtime, parity tests, comparison script/docs |
| 6 | `phase-6-ui-live` | Streamlit UI, optional FastMCP, approved live Gemini run/traces |
| 7 | `phase-7-maintenance-docs` | evidence endpoint, docs/evidence completion, final self-check |

Each phase will end with:

1. Full offline test run saved under `docs/evidence/test_results/`.
2. Branch push.
3. PR URL or compare URL.
4. Stop for explicit approval: `Approved Phase N`.

## 16. Risks and mitigations

| Risk | Mitigation |
|---|---|
| `google-adk` API differs from examples | In Phase 5, introspect installed `google-adk==2.17.1` and adapt to the installed API only |
| `langgraph` checkpoint API differs | In Phase 4, introspect `langgraph-checkpoint-sqlite==3.2.0` before implementation |
| CPU torch wheel availability differs by OS | Prefer `2.9.1+cpu` via PyTorch CPU index; document Windows fallback if needed |
| Chroma version behavior changes | Pass embeddings explicitly, set telemetry off, verify API from installed package |
| Empty remote repository / missing `gh` | Push phase branches and provide compare URLs; do not require `gh` |
| Audit hash-chain race | Serialize writes in SQLite transaction and verify chain endpoint under tests |
| Human gate bypass | Enforce in API, state machine, DB transition, result schema, and AST/import-boundary test |
| Accidental live LLM call | `LLM_MODE=fake` default, tests monkeypatch live clients, live calls only after Phase 6 approval |
| Secret leakage | `.env` ignored; tests scan tracked files; docs use placeholders only |
| Optional FastMCP scope creep | Build only after core/UI/live evidence are safe; drop if it threatens must-haves |

## 17. Questions for approval

1. Is `torch==2.9.1+cpu` from the PyTorch CPU index acceptable even though PyPI's generic latest is newer? It best matches the CPU-only requirement.
2. Do you approve the supporting dependencies `python-dotenv`, `pydantic-settings`, `pytest-cov`, and `httpx` for `.env`/settings loading, coverage output, and HTTP/API tests?
3. `gh` is not installed. Is a pushed branch plus compare URL acceptable for Phase PR review, or do you want to install/authenticate `gh` first?
4. Should `Case_Study_Evaluator_Prompt.md` remain untracked, or may I commit it unchanged as part of the repository documentation? `reference/` will stay ignored either way.
