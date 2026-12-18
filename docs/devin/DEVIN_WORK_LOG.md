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
