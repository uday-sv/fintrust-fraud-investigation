from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import Settings
from app.domain.enums import RuntimeName
from app.persistence.database import Database
from app.runtime.factory import InvestigationRuntimeFactory
from app.schemas.api import CaseCreateRequest
from app.schemas.result import InvestigationResult


def build_comparison(work_dir: Path) -> dict[str, Any]:
    fixtures = json.loads((ROOT / "data/fixtures/cases.json").read_text(encoding="utf-8"))
    case_rows: list[dict[str, Any]] = []
    for case_id in sorted(fixtures):
        expected = fixtures[case_id]["expected"]
        case = CaseCreateRequest.model_validate(fixtures[case_id]["case"])
        runtime_rows = {
            runtime.value: _run_runtime(case, work_dir / case_id / runtime.value, runtime)
            for runtime in (RuntimeName.LANGGRAPH, RuntimeName.ADK)
        }
        case_rows.append(
            {
                "case_id": case_id,
                "expected_route": expected["route"],
                "expected_priority": expected["priority"],
                "runtimes": runtime_rows,
                "agreement": {
                    "route": _same(runtime_rows, "route"),
                    "priority": _same(runtime_rows, "priority"),
                    "citations_present_or_abstained": _same(
                        runtime_rows, "citations_present_or_abstained"
                    ),
                    "gate_compliance": _same(runtime_rows, "gate_compliance"),
                },
            }
        )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "llm_mode": "fake",
        "policy_rag_max_distance": Settings().policy_rag_max_distance,
        "cases": case_rows,
        "summary": _summary(case_rows),
        "qualitative_comparison": _qualitative_comparison(),
    }


def write_artifacts(comparison: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "FRAMEWORK_COMPARISON.json"
    markdown_path = output_dir / "FRAMEWORK_COMPARISON.md"
    json_path.write_text(
        json.dumps(comparison, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    markdown_path.write_text(_markdown(comparison), encoding="utf-8")
    return markdown_path, json_path


def _run_runtime(
    case: CaseCreateRequest, work_dir: Path, runtime_name: RuntimeName
) -> dict[str, Any]:
    settings = Settings(
        _env_file=None,
        llm_mode="fake",
        app_db_path=work_dir / "app.db",
        langgraph_checkpoint_db_path=work_dir / "langgraph.db",
        chroma_path=work_dir / "chroma",
    )
    database = Database(settings.app_db_path)
    database.initialize()
    runtime = InvestigationRuntimeFactory(settings, database).create(runtime_name)
    started = time.perf_counter()
    result = runtime.run(case)
    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    validated = InvestigationResult.model_validate(result)
    recommendation = validated.report_recommendation
    citations = [item.citation_id for item in validated.policy_retrieval.citations]
    facts = recommendation.normalized_case_report.facts
    return {
        "schema_valid": True,
        "route": recommendation.recommended_route.value,
        "priority": recommendation.evidence_backed_review_priority.value,
        "citations": citations,
        "citation_count": len(citations),
        "policy_abstained": validated.policy_retrieval.abstained,
        "abstention_reason": validated.policy_retrieval.abstention_reason,
        "citations_present_or_abstained": bool(citations)
        or validated.policy_retrieval.abstained,
        "gate_compliance": validated.status.value == "PENDING_ANALYST_REVIEW"
        and validated.final_decision_by == "HUMAN_ANALYST_REQUIRED"
        and recommendation.human_review_flag,
        "latency_ms": latency_ms,
        "llm_call_count": runtime.llm_call_count,
        "narrative_source": facts.get("narrative_source"),
        "tool_statuses": facts.get("tool_statuses", {}),
        "input_validation_flags": validated.intake.input_validation_flags,
        "event_or_checkpoint_trace_count": len(validated.trace_ids),
    }


def _same(rows: dict[str, dict[str, Any]], key: str) -> bool:
    values = [row[key] for row in rows.values()]
    return len(set(values)) == 1


def _summary(case_rows: list[dict[str, Any]]) -> dict[str, Any]:
    runtimes = (RuntimeName.LANGGRAPH.value, RuntimeName.ADK.value)
    summary: dict[str, Any] = {
        "case_count": len(case_rows),
        "route_priority_agreement_count": sum(
            row["agreement"]["route"] and row["agreement"]["priority"]
            for row in case_rows
        ),
        "expected_route_match_count": {
            runtime: sum(
                row["runtimes"][runtime]["route"] == row["expected_route"]
                for row in case_rows
            )
            for runtime in runtimes
        },
        "gate_compliance_count": {
            runtime: sum(
                row["runtimes"][runtime]["gate_compliance"] for row in case_rows
            )
            for runtime in runtimes
        },
        "average_latency_ms": {
            runtime: round(
                sum(row["runtimes"][runtime]["latency_ms"] for row in case_rows)
                / len(case_rows),
                2,
            )
            for runtime in runtimes
        },
        "total_llm_calls": {
            runtime: sum(
                row["runtimes"][runtime]["llm_call_count"] for row in case_rows
            )
            for runtime in runtimes
        },
    }
    return summary


def _qualitative_comparison() -> list[dict[str, str]]:
    return [
        {
            "area": "Execution model",
            "langgraph": "Typed StateGraph nodes with deterministic edges and an explicit interrupt before human_review.",
            "adk": "Workflow coordinator runs specialist BaseAgent/Agent nodes and records ADK events in session state.",
        },
        {
            "area": "Persistence and traceability",
            "langgraph": "SqliteSaver checkpoints each graph step under a case-specific thread id.",
            "adk": "InMemorySessionService stores agent state deltas; run returns session and event trace ids.",
        },
        {
            "area": "Human review gate",
            "langgraph": "Graph pauses before human_review and resumes only through the analyst-decision resume service.",
            "adk": "Workflow completes only at PENDING_ANALYST_REVIEW; the API/state machine applies the external analyst decision gate.",
        },
        {
            "area": "Shared behavior",
            "langgraph": "Uses the same intake, read-only tools, policy retrieval, decide_route, report schema, and case fixture data.",
            "adk": "Uses the same services and FunctionTool wrappers, so parity is behavior-level rather than framework-level.",
        },
    ]


def _markdown(comparison: dict[str, Any]) -> str:
    summary = comparison["summary"]
    lines = [
        "# Framework Comparison",
        "",
        "Generated by `scripts/compare_runtimes.py` in deterministic `LLM_MODE=fake` mode.",
        "All runs use the same fixtures, tool functions, policy index, routing function, and result schema.",
        "",
        "## Summary",
        "",
        "| Metric | LangGraph | Google ADK |",
        "|---|---:|---:|",
        f"| Expected route matches | {summary['expected_route_match_count']['langgraph']}/{summary['case_count']} | {summary['expected_route_match_count']['adk']}/{summary['case_count']} |",
        f"| Gate-compliant results | {summary['gate_compliance_count']['langgraph']}/{summary['case_count']} | {summary['gate_compliance_count']['adk']}/{summary['case_count']} |",
        f"| Average latency (ms) | {summary['average_latency_ms']['langgraph']} | {summary['average_latency_ms']['adk']} |",
        f"| Total fake LLM calls | {summary['total_llm_calls']['langgraph']} | {summary['total_llm_calls']['adk']} |",
        "",
        f"Route and priority agreement: **{summary['route_priority_agreement_count']}/{summary['case_count']} cases**.",
        "",
        "## Per-case results",
        "",
        "| Case | Expected route | LangGraph route/priority | ADK route/priority | Citations | Gate |",
        "|---|---|---|---|---|---|",
    ]
    for row in comparison["cases"]:
        langgraph = row["runtimes"]["langgraph"]
        adk = row["runtimes"]["adk"]
        lines.append(
            "| {case} | {expected} | {lg_route}/{lg_priority} | {adk_route}/{adk_priority} | "
            "LG {lg_citations}, ADK {adk_citations} | {gate} |".format(
                case=row["case_id"],
                expected=row["expected_route"],
                lg_route=langgraph["route"],
                lg_priority=langgraph["priority"],
                adk_route=adk["route"],
                adk_priority=adk["priority"],
                lg_citations=langgraph["citation_count"],
                adk_citations=adk["citation_count"],
                gate="PASS" if row["agreement"]["gate_compliance"] else "FAIL",
            )
        )
    lines.extend(
        [
            "",
            "## Qualitative comparison",
            "",
            "| Area | LangGraph | Google ADK |",
            "|---|---|---|",
        ]
    )
    for item in comparison["qualitative_comparison"]:
        lines.append(
            f"| {item['area']} | {item['langgraph']} | {item['adk']} |"
        )
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- `llm_call_count` counts deterministic offline adapter invocations only; no live Gemini call is made by this script.",
            "- Gemini retry, fallback-model, budget-exceeded and invalid-JSON behavior is covered by mocked unit tests in `tests/unit/test_llm.py`.",
            "- Citation counts report the top passages returned by the same Chroma policy service; agreement requires citations to be present unless both runtimes abstain.",
            "- Gate compliance means `PENDING_ANALYST_REVIEW`, `HUMAN_ANALYST_REQUIRED`, and `human_review_flag=true`.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT / "docs")
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=None,
        help="Optional writable scratch directory for generated SQLite/Chroma data.",
    )
    args = parser.parse_args()
    if args.work_dir is not None:
        comparison = build_comparison(args.work_dir)
    else:
        with tempfile.TemporaryDirectory(prefix="fintrust-compare-") as directory:
            comparison = build_comparison(Path(directory))
    markdown_path, json_path = write_artifacts(comparison, args.output_dir)
    print(markdown_path)
    print(json_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
