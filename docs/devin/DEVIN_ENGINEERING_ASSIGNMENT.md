# Devin AI Engineering Assignment

Participant: **Uday Suggula**

This document records the task given to Devin AI, the implementation scope, constraints, review workflow, and evidence that Devin was used as an engineering assistant rather than as part of the runtime decision path.

## Task definition

Build an end-to-end synthetic banking fraud/dispute investigation system for FinTrust Bank using FastAPI, Streamlit, GenAI, LangGraph, Google ADK, RAG, approved read-only tools, a mandatory human decision gate, immutable audit history, automated tests, and reviewable Devin evidence.

The reference case is `BFS-FRD-1001 / CUST-1024 / TXN-98765`: a disputed ₹45,000 online card payment with a Bengaluru/Mumbai location contradiction, unrecognized device, and unconfirmed authentication evidence.

## Scope delivered

- FastAPI REST API with strict validation, API-key authentication, and role-based authorization
- Streamlit customer, analyst, auditor, and runtime-comparison workspaces over HTTP only
- Strict Pydantic schemas for case input, intake output, evidence, policy citations, reports, decisions, audit, and results
- Four synthetic policy documents with metadata and chunkable sections
- Four approved read-only evidence tools:
  - transaction details
  - device recognition/authentication status
  - customer history
  - policy retrieval
- Chroma + `all-MiniLM-L6-v2` RAG with document/version/section/chunk citations and abstention
- Prompt-injection detection and strict complaint-intake JSON validation
- Gemini adapter with retries, fallback model, schema retry, persistent daily call budget, and live ADK adapter
- Deterministic offline LLM adapters for all automated tests
- Shared deterministic investigation pipeline
- LangGraph runtime with typed state, specialist nodes, SQLite checkpoints, and human-review interrupt
- Google ADK runtime with a workflow coordinator, specialist agents, session-state events, and application-level gate
- Mandatory analyst decision endpoint, state-machine enforcement, immutable decisions, and transactional audit writes
- Append-only SHA-256 hash-chained audit events with verification endpoint
- Optional FastMCP adapter exposing only the same read-only evidence tools
- Runtime comparison artifacts and parity tests
- Approved live Gemini evidence for `BFS-FRD-1001` on both runtimes
- Final evaluator-facing documentation and demo walkthrough

## Constraints and guardrails

- Work only on synthetic training data; no real customer data.
- Never commit `.env`, `reference/`, database files, checkpoints, Chroma data, virtual environments, caches, or secrets.
- Never print `GITHUB_PAT`, `GOOGLE_API_KEY`, or other secret values in terminal output or committed files.
- Keep Devin outside the runtime decision path.
- Do not implement refunds, freezes, or final automated fraud decisions.
- Use only the approved read-only tool surface inside AI/orchestration components.
- Preserve human governance: every investigation must pause at `PENDING_ANALYST_REVIEW`.
- Prefer deterministic tests and no live model calls unless explicitly approved.
- Maintain test evidence under `docs/evidence/test_results/`.
- Run security and whitespace checks before phase commits.

## Devin workflow history

| Phase | Work completed | Verification |
|---|---|---|
| 0 | Source review, dependency/package checks, `.gitignore`, implementation plan | `phase-0-pytest.txt`; plan approved by participant |
| 1 | Scaffold, schemas, fixtures, policies, persistence, audit store, LLM boundary, health endpoint | 25 tests, 90% coverage; PR #1 merged |
| 2 | FastAPI routes, auth/RBAC, case/review/audit endpoints, transactional decisions | 46 tests, 93% coverage; direct-to-`main` workflow approved |
| 3 | Intake service, injection handling, tools, Chroma RAG, routing, six-scenario pipeline | 68 tests, 93% coverage |
| 4 | LangGraph runtime, checkpointing, interrupt/resume, report persistence | 78 tests |
| 5 | Google ADK runtime, parity tests, framework comparison, measured fake-LLM calls | 85 tests, 94% coverage |
| 6 | Streamlit UI, HTTP client, run scripts, optional FastMCP adapter, approved live Gemini run | 93 tests, 94% coverage; live traces and audit export committed |
| 7 | Evidence endpoint, evaluator-facing docs, final verification and self-review | Final `phase-7-pytest.txt` and commit recorded in logs |

## Review model

Initial workflow:

- Phase 0 was approved explicitly.
- Phase 1 was delivered as PR #1 and merged into `main`.

Simplified approved workflow from Phase 2 onward:

- Devin worked directly on `main`.
- After each phase: run full tests, save pytest evidence, commit and push, update `DEVIN_WORK_LOG.md` and `REVIEW_LOG.md`, then continue.
- Stop only for unrecoverable test failures, required decisions, or the Phase 6 live Gemini run.

The participant explicitly approved the Phase 6 live Gemini run before it was executed.

## Review evidence

- Assignment/task tracking: `docs/devin/DEVIN_ENGINEERING_ASSIGNMENT.md`
- Phase-by-phase commits/tests: `docs/devin/DEVIN_WORK_LOG.md`
- Verbatim participant approvals and corrections: `docs/devin/REVIEW_LOG.md`
- Test outputs: `docs/evidence/test_results/phase-*-pytest.txt`
- Framework comparison: `docs/FRAMEWORK_COMPARISON.md`, `docs/FRAMEWORK_COMPARISON.json`
- Live traces: `docs/evidence/traces/`
- Security scan: `scripts/verify_repo_security.py`

## Devin outside the runtime

Devin is not imported, called, or represented in `app/` runtime code. It contributed code changes, tests, debugging, evidence generation, and documentation. Runtime decisions are made only by deterministic application code plus the authorized analyst decision path; model output is constrained to intake extraction and report narrative preparation.

## Outstanding administrative item

The local `main` branch is the integration branch and all implementation is pushed there. GitHub initially treated `phase-0-plan` as the repository default branch because the remote was empty when first pushed. The available `GITHUB_PAT` can push and manage normal repo operations, but GitHub returned HTTP 403 when attempting to update the repository default branch. Change the default branch to `main` in repository settings if the token/account cannot grant Administration permission.
