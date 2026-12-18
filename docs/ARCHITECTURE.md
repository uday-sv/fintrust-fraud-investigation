# Architecture

This document describes the deployed application architecture, the six agent/component responsibilities, the eight-step workflow, and the two interchangeable orchestration runtimes.

## Layered architecture

```mermaid
flowchart TD
    U[Streamlit Presentation Layer<br/>ui/streamlit_app.py] -->|HTTP + X-API-Key only| API[FastAPI Microservice Layer<br/>app/main.py]

    API --> AUTH[API-key authentication<br/>and role authorization<br/>app/api/deps.py]
    API --> SCHEMAS[Strict Pydantic schemas<br/>app/schemas/]
    API --> SERVICES[Application services<br/>app/services/]
    API --> DB[(SQLite cases, results,<br/>decisions, audit events)]
    API --> CHROMA[(Chroma policy index)]

    SERVICES --> GENAI[GenAI Knowledge Layer<br/>app/llm/ + app/rag/]
    SERVICES --> RUNTIME[Orchestration Layer<br/>app/runtime/]
    RUNTIME --> TOOLS[Agent and Evidence Layer<br/>app/tools/]
    RUNTIME --> GENAI
    TOOLS --> DB
    GENAI --> LLM[Gemini or deterministic FakeLLM]
    GENAI --> CHROMA
    SERVICES --> REVIEW[Review, Audit, Governance<br/>app/services/decision_service.py<br/>app/persistence/audit.py]

    MCP[Optional FastMCP adapter<br/>app/mcp_server.py] --> TOOLS
    DEVIN[Devin AI engineering workflow<br/>outside runtime] -.->|code, tests, review evidence| API
```

### Presentation layer

`ui/streamlit_app.py` provides customer, analyst, auditor, and runtime-comparison workspaces. `ui/api_client.py` is intentionally HTTP-only: the UI cannot bypass API validation, access checks, the human gate, or audit logging.

### Microservice layer

`app/main.py` creates the FastAPI application and initializes SQLite. Routes are separated under `app/api/routes/`:

- `cases.py` — submission, ownership-scoped status, investigation, report, evidence bundle
- `review.py` — analyst queue and decision
- `audit.py` — case audit and auditor hash-chain verification
- `health.py` — version and configured model metadata

`app/api/errors.py` normalizes domain, permission, validation, and unexpected errors without exposing internal details.

### GenAI knowledge layer

`app/llm/` isolates the model boundary:

- `factory.py` selects `FakeLLM` or `GeminiLLM` from `LLM_MODE`.
- `prompts.py` defines the constrained intake prompt and delimiter wrapping.
- `injection.py` detects untrusted instructions and strips them from untrusted input.
- `budget.py` enforces a persistent per-day Gemini call cap.
- `gemini.py` handles retries, same-model deduplication, fallback model, and unsupported-schema sanitization.
- `fake.py`, `adk_fake.py`, `adk_gemini.py` provide deterministic or ADK-native model adapters.

`app/rag/` chunks synthetic Markdown policies, embeds chunks, persists them in Chroma, and returns citations with document, version, section, chunk, similarity score, and abstention status.

### Orchestration layer

`app/runtime/base.py` defines the common runtime contract:

```text
run_case(case, *, case_service, tools, model) -> InvestigationResult
resume_human_review(...)
```

`app/runtime/factory.py` builds either runtime behind the same service interface.

- `LangGraphInvestigationRuntime` uses typed state, nodes, `SqliteSaver`, and `interrupt("human_review")`.
- `AdkInvestigationRuntime` uses an ADK `Workflow`, `Runner`, in-memory sessions, specialist `BaseAgent`s, and `FunctionTool` wrappers.

### Agent and evidence layer

`app/tools/` is the approved tool surface. All tools are read-only, return structured source IDs, and never mutate cases, accounts, balances, or disputes.

| Tool | Purpose |
|---|---|
| `get_transaction_details` | Retrieve the disputed transaction and merchant/context fields |
| `check_device_recognition` | Determine whether the device is recognized and return auth status |
| `get_customer_history` | Retrieve prior disputes and account context |
| `search_policy_documents` | Retrieve grounded synthetic policy passages |

`app/mcp_server.py` optionally exposes the same four read-only tools through FastMCP. It does not add write tools or runtime permissions.

### Review, audit, and engineering layer

The human gate is outside the model and runtimes. Analysts use `POST /cases/{case_id}/decision`; `app/services/decision_service.py` validates ownership/status, applies the state transition, writes the immutable decision row, generates the next case number, and appends the human-decision audit event in one SQLite transaction.

`app/persistence/audit.py` stores SHA-256-chained events in an append-only table protected by SQLite `UPDATE` and `DELETE` triggers. `scripts/export_audit_log.py` and `GET /audit/verify` support independent verification.

Devin AI is documented under `docs/devin/`. It is an engineering assistant for implementation, tests, debugging, logs, and review notes. It is not imported or invoked by the runtime.

## Agent/component responsibilities

| Required component | Implementation | Outputs |
|---|---|---|
| Complaint Intake / GenAI Assistant | `IntakeService`, intake nodes/agents | allegation category, structured facts, summary, unknown fields, input-validation flags |
| Transaction and Device Evidence Agent | `collect_transaction_device`, `get_transaction_details`, `check_device_recognition` | transaction details, device recognition, authentication evidence status, source IDs |
| Risk Indicator / Customer History Agent | `build_risk_history`, `get_customer_history` | observed indicators, disputed history, contradictions, missing evidence; no verdict |
| Banking Policy Retrieval Agent | `PolicyStore`, `search_policy_documents` | document/version/section/chunk citations or explicit abstention |
| Reporting and Recommendation Agent | `decide_route`, `ReportService`, reporting nodes/agents | normalized report, evidence IDs, citations, priority, recommended route, `HUMAN_ANALYST_REQUIRED` |
| Human Review and Compliance Control | `DecisionService`, review routes, state machine, audit store | analyst identity, rationale, final route, timestamp, audit event IDs |

## Eight-step workflow

1. **Complaint submission** — `POST /cases` validates the request and assigns a case ID. Customers can submit only for their own authenticated customer ID.
2. **FastAPI validation/access check and persistence** — Pydantic schemas validate payloads; `CaseService` persists the case and writes `CASE_CREATED` audit metadata.
3. **GenAI fact extraction** — `IntakeService` sends delimiter-wrapped complaint text to the model and validates strict `ComplaintIntakeOutput` JSON.
4. **Tool invocation by selected runtime** — the runtime calls the approved read-only tool set through `EvidenceTools`; outage behavior returns `tool_status` instead of inventing facts.
5. **Indicator reconciliation and policy RAG** — the shared pipeline builds evidence and queries Chroma using the extracted complaint context and route terms.
6. **Normalized recommendation** — `decide_route` produces `recommended_route`, `priority`, indicators, contradictions, missing evidence, evidence IDs, and citations. It does not decide fraud.
7. **Pause in the human-review queue** — every result persists `status=PENDING_ANALYST_REVIEW` and `final_decision_by=HUMAN_ANALYST_REQUIRED`; LangGraph uses a checkpoint interrupt, while ADK ends its workflow before human action.
8. **Analyst disposition and audit** — only an analyst can submit `decision`, `rationale`, and `final_route`; the DB transaction updates status, writes an immutable decision, assigns the next case number, and appends the audit event.

## Shared evidence pipeline

`app/services/investigation_pipeline.py` prevents divergence between frameworks:

```text
intake -> transaction/device evidence -> risk/history -> policy retrieval
       -> deterministic route/priority -> normalized InvestigationResult
```

LangGraph calls these functions from typed nodes. ADK calls the same functions from specialist agents. The comparison script therefore measures orchestration differences rather than different business rules.

## LangGraph runtime

- State: `CaseState` typed dictionary with `case`, `runtime_context`, `result`, and `route`/`status` fields.
- Nodes: `complaint_intake`, `transaction_device_evidence`, `risk_history`, `policy_retrieval`, `reporting`, `human_review`.
- Checkpoint store: `SqliteSaver` using the runtime checkpoint path.
- Human gate: `interrupt("human_review")` pauses before the human-review node.
- Resume: `RuntimeResumeService` only accepts the analyst decision service path and completes via `Command(resume=...)`.

## Google ADK runtime

- Coordinator: `InvestigationWorkflow`, an ADK `Workflow` coordinating six specialist agents.
- Intake: ADK `Agent` using `GeminiAdkLlm` or `FakeAdkLlm` and `ComplaintIntakeOutput` schema.
- Evidence/risk/reporting specialists: deterministic `BaseAgent`s calling the shared pipeline/tools.
- Tool exposure: `FunctionTool` wrappers around the same `EvidenceTools` methods.
- Human gate: application-level `PENDING_ANALYST_REVIEW`; no ADK agent can submit the final analyst decision.
- Events: live demo exports specialist event JSON to `docs/evidence/traces/live_bfs_frd_1001_adk_events.json`.

## Data stores

| Store | Purpose | Safety property |
|---|---|---|
| `app.db` | cases, normalized results, decisions, audit events | WAL, transactions, foreign keys, immutable audit/decision triggers |
| checkpoint SQLite | LangGraph thread state | isolated from the application DB |
| Chroma directory | policy embeddings and metadata | synthetic policies only |
| Gemini budget DB/file | persistent daily call accounting | blocks calls after configured cap |

## Error and outage behavior

- Missing or unavailable policy index → `policy_status=ABSTAINED`, `route=INSUFFICIENT_EVIDENCE_HOLD`; investigation still pauses for analyst review.
- Evidence tool failure → `tool_status` records the outage; deterministic conservative route is used.
- Invalid/malformed intake JSON → validation error converted into the application's structured error flow.
- Gemini failure/rate limit → retry, fallback model when distinct, then the service-level safe fallback behavior.
- Unauthorized role or cross-customer access → 401/403/404 according to endpoint semantics.
- Human-decision bypass attempts → blocked by endpoint role checks, state machine, immutable decisions, and AST boundary tests.
