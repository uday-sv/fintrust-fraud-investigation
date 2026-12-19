# FinTrust Banking Fraud Investigation

Participant: **Uday Suggula** (individual submission)

A production-style, human-governed investigation system for disputed banking transactions. It accepts a customer complaint, extracts structured facts with an LLM, gathers read-only evidence, grounds the review in synthetic policy citations, recommends a review route, and pauses for a mandatory analyst decision.

The system never issues refunds, freezes accounts, or makes a final fraud verdict. Every investigation result ends in `PENDING_ANALYST_REVIEW` with `final_decision_by="HUMAN_ANALYST_REQUIRED"`.

## Business problem and objectives

Fraud and dispute teams often collect transaction, device, customer-history, and policy evidence across disconnected tools. Manual preparation is slow and inconsistent. This project demonstrates how GenAI and agentic orchestration can accelerate analyst preparation while preserving banking controls.

Objectives implemented:

- Accelerate complaint intake and evidence collection.
- Produce policy-grounded, explainable route recommendations.
- Use four approved read-only evidence tools.
- Compare LangGraph and Google ADK on the same normalized interface and fixtures.
- Enforce a mandatory human decision gate at the API, state-machine, and database layers.
- Keep an append-only, hash-chained audit trail.
- Use Devin AI as an engineering assistant outside the runtime decision path.

## Technology stack

- Python 3.12, FastAPI, Pydantic, SQLite
- Streamlit presentation layer over HTTP only
- LangGraph `StateGraph` + `SqliteSaver` checkpoints + human-review interrupt
- Google ADK `Workflow`, `Runner`, `BaseAgent`, `Agent`, `FunctionTool`
- Gemini via `google-genai`; deterministic `FakeLLM`/`FakeAdkLlm` for offline tests
- Chroma `PersistentClient` + `sentence-transformers/all-MiniLM-L6-v2`
- Optional FastMCP read-only tool adapter
- pytest + coverage, LangSmith tracing, append-only SQLite audit events

## Quickstart

```bash
cp .env.example .env
./run.sh api
```

In another terminal:

```bash
./run.sh ui
```

Open `http://127.0.0.1:8501` and sign in with a local demo user. The UI maps each demo login to the matching internal API key and never displays the key.

PowerShell equivalents:

```powershell
./run.ps1 -Mode api
./run.ps1 -Mode ui
```

The UI defaults to `API_BASE_URL=http://127.0.0.1:8000`. It sends only `X-API-Key` over HTTP and never connects to SQLite or Chroma directly.

## Local demo credentials

Use these local-only UI demo users:

- Customer: `CUST-1024` / PIN `1234`
- Analyst: `analyst1` / `Analyst@123`
- Auditor: `auditor1` / `Auditor@123`

The UI supplies the matching demo API key internally. For direct `curl` checks, `API_KEYS_JSON` in `.env.example` still defines `demo-customer-key`, `demo-analyst-key`, and `demo-auditor-key`. Do not use these credentials outside local development.

## API overview

| Endpoint | Role |
|---|---|
| `GET /health` | unauthenticated health/metadata |
| `POST /cases` | customer or analyst |
| `GET /cases` | customer only sees their own cases; analyst/auditor see all |
| `GET /cases/{case_id}` | analyst/auditor; customer only for their own case |
| `POST /cases/{case_id}/investigate?runtime=langgraph\|adk` | analyst |
| `GET /cases/{case_id}/report` | analyst, auditor |
| `GET /cases/{case_id}/evidence` | analyst, auditor |
| `GET /review-queue` | analyst |
| `POST /cases/{case_id}/decision` | analyst only |
| `GET /cases/{case_id}/audit` | analyst, auditor |
| `GET /audit/verify` | auditor |

Analyst identity is derived only from the authenticated API key. The decision body contains `decision`, `rationale`, and `final_route`; body-supplied analyst IDs are rejected.

## Run tests

All automated tests are offline and use deterministic fake LLM adapters:

```bash
.venv/bin/python -m pytest --cov=app --cov-report=term-missing
```

Latest evidence: `docs/evidence/test_results/phase-7-pytest.txt` after the final Phase 7 run.

## Runtimes

Both implementations satisfy the shared `InvestigationRuntime` interface and return one `InvestigationResult` schema.

- **LangGraph:** typed state, deterministic nodes, SQLite checkpoints, and an interrupt before `human_review`. Resume occurs only through the analyst-decision path.
- **Google ADK:** `Workflow` coordinator with specialist agents, session-state events, `FunctionTool` wrappers, and an application-level human gate.
- **Routing:** both use the same deterministic `decide_route(evidence)` function.
- **Parity:** all six fixtures run through both runtimes in `tests/scenarios/test_runtime_parity.py`.

## Live LLM mode

`LLM_MODE=fake` is the required default for tests and local offline development. Live mode uses Gemini only for:

1. complaint intake extraction, and
2. report narrative summarization.

Routing, priority, evidence collection, and the human gate remain deterministic code. Live calls use `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`, retry/fallback, schema validation, and a persistent daily call budget (`GEMINI_MAX_CALLS_PER_DAY`).

Approved live evidence for `BFS-FRD-1001` is in `docs/evidence/traces/`.

## Documentation

- Implementation plan: `docs/PLAN.md`
- Architecture and workflow: `docs/ARCHITECTURE.md`
- Evaluator traceability: `docs/TRACEABILITY.md`
- Runtime comparison: `docs/FRAMEWORK_COMPARISON.md` and `docs/FRAMEWORK_COMPARISON.json`
- Security and governance: `docs/SECURITY_AND_GOVERNANCE.md`
- Live walkthrough: `docs/DEMO_SCRIPT.md`
- Devin assignment: `docs/devin/DEVIN_ENGINEERING_ASSIGNMENT.md`
- Devin work log: `docs/devin/DEVIN_WORK_LOG.md`
- Review log: `docs/devin/REVIEW_LOG.md`
- Test evidence: `docs/evidence/test_results/`
- Live traces: `docs/evidence/traces/`
