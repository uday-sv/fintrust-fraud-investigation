# Demo and Live Walkthrough Script

This script supports a live code walkthrough using only the committed implementation and evidence artifacts. Commands assume the repository root and the `.venv` created during setup.

## 1. Start the API

```bash
./run.sh api
```

Expected startup:

```text
Uvicorn running on http://127.0.0.1:8000
```

Check metadata:

```bash
curl -s http://127.0.0.1:8000/health | python3 -m json.tool
```

Expected fields include `status="ok"`, the package version, and `llm_mode` (normally `fake` for a deterministic demo).

## 2. Start the Streamlit UI

In a second terminal:

```bash
./run.sh ui
```

Open `http://127.0.0.1:8501` and sign in with a local demo user:

- Customer: `CUST-1024` / PIN `1234`
- Analyst: `analyst1` / `Analyst@123`
- Auditor: `auditor1` / `Auditor@123`

The login maps each user to the matching internal API key without showing it. Each role sees only its own page. The customer form auto-generates a valid `BFS-FRD-####` case ID, and the customer/analyst case lists use `GET /cases` so persisted cases remain visible after logout and login. Point out that the UI calls FastAPI and has no direct database or vector-store access.

## 3. Submit the synthetic reference case

Create the request body from the checked-in fixture:

```bash
python3 - <<'PY'
import json
fixture = json.load(open('data/fixtures/cases.json'))['BFS-FRD-1001']['case']
open('/tmp/fintrust_case.json', 'w').write(json.dumps(fixture))
PY

curl -s -X POST http://127.0.0.1:8000/cases \
  -H 'X-API-Key: demo-analyst-key' \
  -H 'Content-Type: application/json' \
  --data-binary @/tmp/fintrust_case.json | python3 -m json.tool
```

Expected response: `201` on a fresh database, `status=CASE_CREATED`, and the submitted case metadata. Reusing the same case ID intentionally returns `409` because the fixture is idempotent.

## 4. Run LangGraph investigation

```bash
curl -s -X POST \
  'http://127.0.0.1:8000/cases/BFS-FRD-1001/investigate?runtime=langgraph' \
  -H 'X-API-Key: demo-analyst-key' | python3 -m json.tool
```

Expected highlights:

- `status = PENDING_ANALYST_REVIEW`
- `final_decision_by = HUMAN_ANALYST_REQUIRED`
- `recommended_route = ESCALATE_TO_FRAUD_INVESTIGATION`
- `priority = HIGH`
- contradictions include location mismatch and unrecognized device
- missing evidence includes authentication evidence
- evidence IDs, policy citations, trace IDs, and audit event IDs are populated

## 5. Show normalized evidence and report

```bash
curl -s http://127.0.0.1:8000/cases/BFS-FRD-1001/evidence \
  -H 'X-API-Key: demo-auditor-key' | python3 -m json.tool

curl -s http://127.0.0.1:8000/cases/BFS-FRD-1001/report \
  -H 'X-API-Key: demo-analyst-key' | python3 -m json.tool
```

Point out that `/evidence` is a normalized persisted bundle for maintenance and walkthroughs. It is not a customer endpoint and does not expose raw internal records.

## 6. Demonstrate the human gate

An auditor cannot decide:

```bash
curl -s -X POST http://127.0.0.1:8000/cases/BFS-FRD-1001/decision \
  -H 'X-API-Key: demo-auditor-key' \
  -H 'Content-Type: application/json' \
  -d '{"decision":"APPROVE","rationale":"Auditor key must not be accepted for this operation.","final_route":"CLOSE_AS_CUSTOMER_ERROR"}' \
  | python3 -m json.tool
```

Expected: `403`.

An analyst can decide:

```bash
curl -s -X POST http://127.0.0.1:8000/cases/BFS-FRD-1001/decision \
  -H 'X-API-Key: demo-analyst-key' \
  -H 'Content-Type: application/json' \
  -d '{"decision":"APPROVE","rationale":"Evidence supports escalation for specialist fraud investigation.","final_route":"ESCALATE_TO_FRAUD_INVESTIGATION"}' \
  | python3 -m json.tool
```

Expected response:

- `analyst_identity` comes from the API key, not the request body
- the decision is recorded with timestamp and audit event IDs
- the case moves through the allowed review transition and closes with the selected final route

## 7. Verify audit integrity

```bash
curl -s http://127.0.0.1:8000/cases/BFS-FRD-1001/audit \
  -H 'X-API-Key: demo-auditor-key' | python3 -m json.tool

curl -s http://127.0.0.1:8000/audit/verify \
  -H 'X-API-Key: demo-auditor-key' | python3 -m json.tool
```

Expected: `chain_valid=true`, monotonically linked `prev_hash`/`event_hash` values, and no updated/deleted audit rows.

## 8. Compare both runtimes offline

For a repeatable demonstration, reset or use a fresh app DB, then run:

```bash
.venv/bin/python scripts/compare_runtimes.py
```

Inspect:

```bash
cat docs/FRAMEWORK_COMPARISON.md
python3 -m json.tool docs/FRAMEWORK_COMPARISON.json | less
```

Expected result: all six shared fixtures reach the same route/status/human-gate outcome across LangGraph and ADK. Lower-ranked Chroma citation order can vary; top-citation and outcome parity are the meaningful assertions.

## 9. Show committed live Gemini evidence

The already-approved live run used `BFS-FRD-1001` on both runtimes. Review:

- `docs/evidence/traces/live_bfs_frd_1001_langgraph_result.json`
- `docs/evidence/traces/live_bfs_frd_1001_adk_result.json`
- `docs/evidence/traces/live_bfs_frd_1001_adk_events.json`
- `docs/evidence/traces/live_bfs_frd_1001_audit_export.json`
- `docs/evidence/traces/live_bfs_frd_1001_summary.json`
- `docs/evidence/traces/live_bfs_frd_1001_langsmith_runs.json`

Both live runs ended at `PENDING_ANALYST_REVIEW` with `ESCALATE_TO_FRAUD_INVESTIGATION`/`HIGH` and verified hash chains. The summary records the real `llm_call_count` and whether each narrative came from `llm` or `deterministic_fallback`.

Do not rerun live calls unless the reviewer specifically asks and confirms the budget/key are acceptable. If approved:

```bash
.venv/bin/python scripts/run_live_gemini_demo.py --case-id BFS-FRD-1001
```

## 10. Optional MCP adapter

The optional adapter is intentionally narrow:

```bash
.venv/bin/python -m app.mcp_server
```

It exposes exactly these read-only tools:

- `get_transaction_details`
- `check_device_recognition`
- `get_customer_history`
- `search_policy_documents`

No write, refund, freeze, or decision tool exists.

## 11. Test evidence

```bash
.venv/bin/python -m pytest --cov=app --cov-report=term-missing
```

Then compare output with `docs/evidence/test_results/phase-7-pytest.txt`. A successful final run should show all tests passing and total coverage above the project threshold.

## 12. Suggested code walkthrough order

1. `README.md` — objectives, stack, endpoint map.
2. `docs/ARCHITECTURE.md` — layers, agents, eight-step flow.
3. `app/services/investigation_pipeline.py` — shared business flow.
4. `app/runtime/langgraph_runtime.py` — nodes, checkpoint, interrupt.
5. `app/runtime/adk_runtime.py` — coordinator and specialist agents.
6. `app/tools/evidence_tools.py` — four read-only tools.
7. `app/rag/policy_store.py` — citations and abstention.
8. `app/api/routes/review.py` and `app/services/decision_service.py` — enforced analyst gate.
9. `app/persistence/audit.py` — append-only hash-chained audit.
10. `tests/scenarios/test_runtime_parity.py` and `docs/FRAMEWORK_COMPARISON.md` — framework parity.
11. `docs/SECURITY_AND_GOVERNANCE.md` — threat controls and critical-failure protections.
12. `docs/devin/` — assignment, review log, and phase-by-phase work evidence.
