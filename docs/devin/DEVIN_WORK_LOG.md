# Devin Work Log

## Phase 0 — Plan

Branch: `phase-0-plan`
Commit: `c1c53a7 Phase 0 plan for FinTrust capstone`

### What changed

- Created `.gitignore` before the first commit so `.env`, `.venv/`, `reference/`, Python artifacts, SQLite DBs, and Chroma data stay out of version control.
- Created `docs/PLAN.md` with the implementation plan, schemas, pinned dependencies, architecture, traceability draft, risks, and approval questions.
- Created `docs/evidence/test_results/phase-0-pytest.txt` to document Phase 0 verification; no application test suite existed yet.

### Commands and checks run

- `python3 --version` / `python3 -m pip --version`
- `git remote -v`, `git status --short --branch`, `git log`
- PyPI JSON API checks for proposed dependency versions
- Hugging Face model metadata check for `sentence-transformers/all-MiniLM-L6-v2`
- PyTorch CPU index check for `torch` CPU wheels
- `git diff --check`
- Secret-pattern search over newly added docs

### Test results

- No pytest suite existed in Phase 0.
- Phase 0 verification is recorded in `docs/evidence/test_results/phase-0-pytest.txt`.

### Issues found and fixed

- Fixed trailing whitespace in `docs/PLAN.md` after `git diff --check` flagged it.
- Initial push was blocked because GitHub authentication was unavailable; `GITHUB_PAT` from `.env` was then used without printing or storing it in the remote URL.
- `gh` was not installed; local GitHub CLI setup is being completed before Phase 1.
- Remote repository was empty; `main` was created from the Phase 0 commit and pushed as requested.

## Phase 1 — Foundation

Branch: `phase-1-foundation`
PR: https://github.com/uday-sv/fintrust-fraud-investigation/pull/1

### What changed

- Added pinned `requirements.txt`, `.env.example`, `pytest.ini`, `run.sh`, and `run.ps1`.
- Added application scaffold under `app/` with settings, enums, state machine, Pydantic schemas, persistence, LLM boundary, and a minimal `/health` endpoint.
- Added SQLite schema/repositories for cases, investigation results, analyst decisions, append-only audit events, and persistent daily LLM usage.
- Added SHA-256 audit hash chaining and SQLite triggers blocking `UPDATE`/`DELETE` on `audit_events`.
- Added deterministic `FakeLLM`, prompt-injection detection, Gemini adapter, retry/fallback logic, and persistent daily budget guard.
- Added four synthetic policy markdown documents and six shared fixture scenarios, including outage and prompt-injection cases.
- Added operational scripts for DB initialization, audit export, and repository security checks.
- Added unit tests for schemas, state transitions, repositories, fixtures, policy structure, audit immutability/hash verification, FakeLLM, Gemini fallback, and health endpoint.

### Commands and checks run

- `python3 -m venv .venv`
- `.venv/bin/python -m pip install -r requirements.txt`
- `.venv/bin/python -m pip check`
- Installed-package API introspection for `google-genai==3.11.1`, `langgraph==1.3.4`, `langgraph-checkpoint-sqlite==3.2.0`, `google-adk==2.17.1`, `chromadb==1.5.9`, `sentence-transformers==6.3.0`, and `torch==2.9.1+cpu`
- `python3 -m compileall -q app tests`
- `python3 scripts/verify_repo_security.py`
- `.venv/bin/python -m pytest`

### Test results

- `25 passed`
- Coverage: `90%`
- Evidence: `docs/evidence/test_results/phase-1-pytest.txt`

### Issues found and fixed

- Fixed missing explicit human-governance wording in two synthetic policy files after the policy-structure test flagged them.
- Refined the repository security scan so it detects actual refund/freeze actions without flagging prompt-injection detection strings.
- Confirmed `GITHUB_PAT` is used only through command-local credential/environment handling and is not present in `.git/config` or the remote URL.
- GitHub CLI was installed locally at `/home/ubuntu/.local/bin/gh`; repository read/PR operations authenticate via `GH_TOKEN`, but the token cannot change the repository default branch (HTTP 403 on repo administration).

## Phase 2 — API and human decision gate

Branch: `main`
Implementation commit: `dfba7bb Build Phase 2 API and human decision gate`

### What changed

- Added FastAPI routers for health, cases, investigation runs, reports, review queue, analyst decisions, case audit history, and audit-chain verification.
- Added `X-API-Key` authentication with customer, analyst, and auditor roles; customer keys are bound to a specific `customer_id`.
- Added role checks and customer isolation across case create/read, report, review queue, decision, and audit endpoints.
- Added analyst-only decision handling where `analyst_identity` comes from the authenticated key, never from the request body.
- Added transactional decision persistence: decision insert, case status update, and two audit events commit or roll back together.
- Added SQLite triggers blocking `UPDATE` and `DELETE` on `decisions`.
- Added `INVESTIGATION_FAILED -> INVESTIGATING` retry transition.
- Added safe exception handlers that return 401/403/404/409/422/501/500 without stack traces or secrets.
- Added API fixtures and tests for OpenAPI surface, validation, authentication, authorization, customer isolation, decision gate behavior, audit access, and immutable decisions.
- Added offline Gemini tests for retry, fallback model selection, daily budget exhaustion, and invalid JSON/schema retry.

### Commands and checks run

- `python3 -m compileall -q app tests`
- `.venv/bin/python -m pytest`
- `.venv/bin/python -m pytest | tee docs/evidence/test_results/phase-2-pytest.txt`
- `.venv/bin/python scripts/verify_repo_security.py`
- `git diff --check`

### Test results

- `46 passed`
- Coverage: `93%`
- Evidence: `docs/evidence/test_results/phase-2-pytest.txt`
- Security scan: passed

### Issues found and fixed

- Added `complaint_text` to the internal case detail response after an API test showed analysts were receiving only the customer-limited view.
- The implementation commit succeeded before the first push; pushing then required a one-off authenticated URL sourced from `.env`, leaving the PAT out of `.git/config` and the configured remote URL.
- GitHub's repository default branch still points to `phase-0-plan` because the PAT lacks repository administration rights; active work and pushes continue on `main`.

## Phase 3 — GenAI evidence layer

Branch: `main`
Implementation commit: `cdae959 Build Phase 3 GenAI evidence layer`

### What changed

- Added delimited, schema-validated complaint intake prompts and deterministic injection-flag merging.
- Added fallback intake extraction for LLM validation/unavailability failures without live API calls in tests.
- Added four allowlisted read-only tools: `get_transaction`, `get_device_auth_evidence`, `get_customer_history`, and `search_policy`.
- Added fixture-backed `OK`/`NOT_FOUND`/`UNAVAILABLE` tool responses with `source_id`, `evidence_id`, and generic error details.
- Added a tool outage simulator and registry argument validation.
- Added policy markdown chunking by numbered sections with document/version/section/chunk citations.
- Added Chroma `PersistentClient` policy retrieval using explicit embeddings, cosine distance, and `POLICY_RAG_MAX_DISTANCE` default `0.75`.
- Added policy abstention when no passage meets the threshold.
- Added deterministic `decide_route` shared routing with reason strings citing evidence IDs and policy citation IDs.
- Added shared investigation pipeline producing the normalized `InvestigationResult` in `PENDING_ANALYST_REVIEW`.
- Added deterministic report summary/narrative construction with a safe fallback.
- Added tests for tools, RAG, intake defense, read-only boundaries, and all six fixture scenarios.

### Commands and checks run

- `python3 -m compileall -q app tests`
- `.venv/bin/python -m pytest`
- `.venv/bin/python -m pytest | tee docs/evidence/test_results/phase-3-pytest.txt`
- `.venv/bin/python scripts/verify_repo_security.py`
- `git diff --check`
- Manual Chroma check with real `sentence-transformers/all-MiniLM-L6-v2`: relevant query distances `0.395`, `0.429`, `0.619`; unrelated query abstained.

### Test results

- `68 passed`
- Coverage: `93%`
- Evidence: `docs/evidence/test_results/phase-3-pytest.txt`
- Security scan: passed

### Issues found and fixed

- Fixed citation de-duplication because Pydantic citation models are not hashable.
- Strengthened the deterministic test embedder so unrelated text cannot collide with low-keyword policy chunks and bypass abstention.

## Phase 4 — LangGraph runtime

Branch: `main`
Implementation commit: `1c44865 Build Phase 4 LangGraph runtime`

### What changed

- Added the shared `InvestigationRuntime` protocol.
- Added `LangGraphRuntime` with typed `InvestigationState` and specialist nodes for intake, transaction/device evidence, risk/history, policy retrieval, deterministic routing, reporting, and human review.
- Added SQLite checkpointing through `SqliteSaver` using the separate `LANGGRAPH_CHECKPOINT_DB_PATH` database.
- Added an interrupt inside the `human_review` node; the graph remains pending until a valid `HumanReviewComplianceOutput` is supplied.
- Added analyst-decision resume through `RuntimeResumeService`, invoked only as the post-commit callback of the analyst decision endpoint.
- Added `InvestigationRuntimeFactory` using the shared tool registry, policy service, intake service, evidence service, and report service.
- Wired `POST /cases/{case_id}/investigate` to persist results, transition `CASE_CREATED`/`INVESTIGATION_FAILED -> INVESTIGATING -> PENDING_ANALYST_REVIEW`, and append start/complete audit events.
- Kept ADK explicitly `501 Not Implemented` until Phase 5 without changing case state.
- Split evidence collection into transaction/device and risk/history stages to match agent responsibilities.
- Added scenario tests for all six fixtures through LangGraph, checkpoint resume, API decision resume, failure retry, and runtime boundary scanning.

### Commands and checks run

- `python3 -m compileall -q app tests`
- `.venv/bin/python -m pytest`
- `.venv/bin/python -m pytest | tee docs/evidence/test_results/phase-4-pytest.txt`
- `.venv/bin/python scripts/verify_repo_security.py`
- `git diff --check`
- Direct `SqliteSaver`/interrupt smoke test for pending and resumed states

### Test results

- `78 passed`
- Coverage: `94%`
- Evidence: `docs/evidence/test_results/phase-4-pytest.txt`
- Security scan: passed

### Issues found and fixed

- Normalized runtime case input so both `CaseCreateRequest` and persisted `CaseRecord` payloads work in checkpointed state.
- Persisted investigation results after the completion audit event so `audit_event_ids` survive later report reads.
- Avoided eager `app.services` package imports that would have created a runtime/service circular dependency.
- Fixed a whitespace error caught by `git diff --check`.

## Phase 5 — Google ADK runtime and framework comparison

Branch: `main`
Implementation commit: `12bc44c Build Phase 5 Google ADK runtime`

### What changed

- Added `AdkRuntime` behind the shared `InvestigationRuntime` interface using Google ADK `Workflow`, `Runner`, `InMemorySessionService`, `Agent`, custom deterministic `BaseAgent` subclasses, and `FunctionTool` wrappers.
- Added specialist ADK stages for complaint intake, transaction/device evidence, risk/history, policy retrieval, deterministic routing, and reporting.
- Added offline `FakeAdkLlm` (`BaseLlm`) so ADK tests never call a live API.
- Wired `runtime=adk` through `InvestigationRuntimeFactory` and the existing investigation API while preserving `PENDING_ANALYST_REVIEW` and `HUMAN_ANALYST_REQUIRED`.
- Kept the human gate application-level for ADK: the workflow completes pending review and the existing analyst decision/state-machine path applies the decision externally.
- Added measured offline LLM call counters to the fake adapters and runtimes.
- Added all-six-fixture LangGraph/ADK parity tests covering schema validity, route/priority, citations or abstention, evidence outputs, gate status, event logs, and LLM call counts.
- Added `scripts/compare_runtimes.py` and generated `docs/FRAMEWORK_COMPARISON.md` plus `docs/FRAMEWORK_COMPARISON.json`.

### Commands and checks run

- Installed-package introspection for `google-adk==2.17.1` (`Workflow`, `BaseAgent`, `BaseLlm`, `FunctionTool`, `Runner`, session service, and event state deltas)
- `python3 -m compileall -q app tests`
- `.venv/bin/python scripts/compare_runtimes.py`
- `.venv/bin/python -m pytest --cov=app --cov-report=term-missing | tee docs/evidence/test_results/phase-5-pytest.txt`
- `.venv/bin/python scripts/verify_repo_security.py`
- `git diff --check`

### Test results

- `85 passed`
- Coverage: `94%`
- Evidence: `docs/evidence/test_results/phase-5-pytest.txt`
- Framework comparison: `docs/FRAMEWORK_COMPARISON.md` and `docs/FRAMEWORK_COMPARISON.json`
- Security scan: passed

### Issues found and fixed

- Used installed ADK 2.17.1 APIs directly because `SequentialAgent` is deprecated; the coordinator uses `Workflow` edges instead.
- Normalized persisted `CaseRecord` data to `CaseCreateRequest` fields inside ADK session state, matching the LangGraph fix from Phase 4.
- Adjusted the parity assertion to require matching route/priority, abstention status, and lead citation while allowing lower-ranked Chroma top-k passages to vary without changing behavior.
- Fixed `FakeLLM` call counting so a structured narrative call is counted once rather than once for JSON generation and again for its internal text helper.

## Phase 6 — Streamlit UI and optional MCP adapter

Branch: `main`
Implementation commits: `b5e5438 Build Phase 6 UI and MCP adapter`, `8f83861 Add approved Phase 6 live evidence`

### What changed

- Added `ui/streamlit_app.py` with customer, analyst, auditor, and runtime-comparison workspaces.
- Added `ui/api_client.py`, an HTTP-only client that sends `X-API-Key` and never accesses SQLite or Chroma directly.
- Customer UI supports case creation and own-case status lookup.
- Analyst UI supports review queue refresh, LangGraph/ADK investigation, report viewing, and analyst decision submission without a body-supplied analyst identity.
- Auditor UI supports case audit history and append-only hash-chain verification.
- Runtime-comparison UI can compare existing reports or create/run a fresh two-case pair using the same payload against both runtimes.
- Updated `run.sh` and `run.ps1` with `api` and `ui` modes; API remains the default.
- Added `API_BASE_URL` to `.env.example`.
- Added optional `app/mcp_server.py` FastMCP adapter exposing the same four read-only evidence tools with read-only/idempotent annotations.
- Added `GeminiAdkLlm` so live ADK intake uses the same Gemini retry, fallback, schema validation, and persistent daily budget guard as LangGraph.
- Added ADK native `output_schema` validation for `ComplaintIntakeOutput`.
- Added environment-driven LangSmith/LangChain tracing variables and `GOOGLE_API_KEY` propagation for ADK.
- Added `scripts/run_live_gemini_demo.py` to run one approved live case in isolated per-runtime databases and export normalized results, ADK events, audit verification, and LangSmith links.
- Ran the approved live `BFS-FRD-1001` investigation on both runtimes; both returned `PENDING_ANALYST_REVIEW`, `HUMAN_ANALYST_REQUIRED`, `HIGH`, and `ESCALATE_TO_FRAUD_INVESTIGATION` with valid audit chains.
- Saved live evidence under `docs/evidence/traces/`, including one LangSmith run URL and six ADK workflow events.
- Added offline tests for UI API calls, FastMCP tool registration/response envelopes, ADK Gemini delegation, and Gemini response-schema sanitization.

### Commands and checks run

- `python3 -m compileall -q app ui tests`
- `.venv/bin/python -m streamlit run ui/streamlit_app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true`
- `curl http://127.0.0.1:8501` returned HTTP `200`
- Installed-package introspection for `fastmcp==4.2.10` and LangSmith run APIs
- `models.list` verified configured Gemini model availability before the approved live run
- `.venv/bin/python scripts/run_live_gemini_demo.py --case-id BFS-FRD-1001`
- `.venv/bin/python -m pytest --cov=app --cov-report=term-missing | tee docs/evidence/test_results/phase-6-pytest.txt`
- `.venv/bin/python scripts/verify_repo_security.py`
- `git diff --check`

### Test results

- `93 passed`
- Coverage: `94%`
- Evidence: `docs/evidence/test_results/phase-6-pytest.txt`
- Live-run evidence: `docs/evidence/traces/live_bfs_frd_1001_summary.json` plus result, ADK-event, audit, and LangSmith JSON files
- Security scan: passed

### Issues found and fixed

- Normalized the FastMCP annotation assertion after installed FastMCP serialized MCP hint names as `read_only_hint`/`destructive_hint`.
- Split the Streamlit HTTP logic into `ui/api_client.py` so endpoint calls are testable without launching Streamlit.
- Normalized persisted `CaseRecord` data in `GeminiAdkLlm` after the first live ADK attempt exposed `status`, `created_at`, and `updated_at` in session payloads.
- Removed unsupported `additionalProperties` keys from Gemini response schemas because Gemini Developer API rejected them.
- Deduplicated identical primary/fallback model names to avoid redundant live calls.
- LangGraph live intake succeeded; its report narrative used deterministic fallback after Gemini retries, while ADK produced a live narrative. The summary records three LangGraph call attempts and two ADK calls.

## Phase 7 — Evidence endpoint and final evaluator documentation

Branch: `main`
Implementation commit: `b24b880 Complete Phase 7 evaluator documentation and evidence endpoint`

### What changed

- Added `GET /cases/{case_id}/evidence` for analyst and auditor roles, returning the persisted normalized evidence bundle, policy citations, audit IDs, and trace IDs without exposing raw complaint text or internal mutable tables.
- Added `CaseEvidenceResponse` schema and wired the UI HTTP client plus Streamlit evidence display.
- Added API and UI-client tests for the evidence endpoint and OpenAPI surface.
- Added `README.md` with participant name, business objectives, setup, endpoint map, stack, and documentation index.
- Added `docs/ARCHITECTURE.md` covering layers, component/agent responsibilities, the eight-step workflow, both runtimes, data stores, and safe failure behavior.
- Added `docs/TRACEABILITY.md` mapping every evaluator Step 1 requirement, scoring dimension, required scenario, and critical-failure protection to observable evidence.
- Added `docs/SECURITY_AND_GOVERNANCE.md` covering the authorization matrix, threat model, human-gate layers, audit controls, and residual limitations.
- Added `docs/DEMO_SCRIPT.md` with executable local API/UI, decision-gate, audit, parity, MCP, test, and live-trace walkthrough steps.
- Added `docs/devin/DEVIN_ENGINEERING_ASSIGNMENT.md` documenting the task, delivered scope, constraints, phase workflow, review model, and the outstanding GitHub default-branch administration item.
- Completed the evaluator self-check: all mandatory artifacts exist; runtime/tool/RAG code has no refund, freeze, or final-decision symbols; four approved tools and both runtimes remain covered by tests.

### Commands and checks run

- `python3 -m compileall -q app ui tests scripts`
- `.venv/bin/python -m pytest tests/api/test_cases_api.py tests/unit/test_ui_api_client.py -q`
- `.venv/bin/python -m pytest --cov=app --cov-report=term-missing | tee docs/evidence/test_results/phase-7-pytest.txt`
- `.venv/bin/python scripts/verify_repo_security.py`
- `git diff --check`
- Evaluator artifact existence and forbidden runtime-symbol self-check

### Test results

- `95 passed`
- Coverage: `94%`
- Evidence: `docs/evidence/test_results/phase-7-pytest.txt`
- Security scan: passed

### Issues found and fixed

- No blocking issue found in the final suite.
- The only known residual item is repository administration: GitHub's remote default branch still needs manual update to `main` because the available PAT receives HTTP 403 on that setting.
