from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.api.deps import Principal
from app.core.config import Settings
from app.domain.enums import Role, RuntimeName
from app.persistence.audit import AuditStore
from app.persistence.database import Database
from app.schemas.api import CaseCreateRequest
from app.services.case_service import CaseService
from app.services.investigation_service import InvestigationService


def run_live_demo(case_id: str, work_dir: Path) -> dict[str, Any]:
    base_settings = Settings()
    if base_settings.llm_mode != "live":
        base_settings = base_settings.model_copy(update={"llm_mode": "live"})
    fixtures = json.loads((ROOT / "data/fixtures/cases.json").read_text())
    case = CaseCreateRequest.model_validate(fixtures[case_id]["case"])
    results: dict[str, Any] = {}
    started_at = datetime.now(timezone.utc) - timedelta(seconds=5)

    for runtime in (RuntimeName.LANGGRAPH, RuntimeName.ADK):
        runtime_dir = work_dir / runtime.value
        settings = base_settings.model_copy(
            update={
                "app_db_path": runtime_dir / "app.db",
                "langgraph_checkpoint_db_path": runtime_dir / "checkpoints.db",
                "chroma_path": runtime_dir / "chroma",
            }
        )
        database = Database(settings.app_db_path)
        database.initialize()
        CaseService(database).create_case(
            case,
            Principal(identity="live-demo-analyst", role=Role.ANALYST),
        )
        service = InvestigationService(database, settings=settings)
        result = service.run_investigation(case.case_id, runtime)
        audit = AuditStore(database)
        results[runtime.value] = {
            "result": result.model_dump(mode="json"),
            "audit_events": [
                event.model_dump(mode="json")
                for event in audit.list_events(case.case_id)
            ],
            "audit_verification": audit.verify().model_dump(mode="json"),
            "llm_call_count": service.last_runtime.llm_call_count,
            "adk_events": getattr(service.last_runtime, "event_log", {}).get(
                case.case_id, []
            ),
        }

    results["langsmith"] = _langsmith_runs(base_settings, started_at)
    return results


def write_live_artifacts(
    results: dict[str, Any], case_id: str, output_dir: Path
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = f"live_{case_id.lower().replace('-', '_')}"
    artifacts = {
        "langgraph_result": output_dir / f"{prefix}_langgraph_result.json",
        "adk_result": output_dir / f"{prefix}_adk_result.json",
        "adk_events": output_dir / f"{prefix}_adk_events.json",
        "audit_export": output_dir / f"{prefix}_audit_export.json",
        "langsmith_runs": output_dir / f"{prefix}_langsmith_runs.json",
        "summary": output_dir / f"{prefix}_summary.json",
    }
    _write_json(
        artifacts["langgraph_result"], results[RuntimeName.LANGGRAPH.value]["result"]
    )
    _write_json(artifacts["adk_result"], results[RuntimeName.ADK.value]["result"])
    _write_json(
        artifacts["adk_events"], results[RuntimeName.ADK.value]["adk_events"]
    )
    _write_json(
        artifacts["audit_export"],
        {
            runtime: {
                "events": data["audit_events"],
                "verification": data["audit_verification"],
            }
            for runtime, data in results.items()
            if runtime in {item.value for item in RuntimeName}
        },
    )
    _write_json(artifacts["langsmith_runs"], results["langsmith"])
    _write_json(
        artifacts["summary"],
        {
            "case_id": case_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "runtimes": {
                runtime: {
                    "route": results[runtime]["result"]["report_recommendation"][
                        "recommended_route"
                    ],
                    "priority": results[runtime]["result"]["report_recommendation"][
                        "evidence_backed_review_priority"
                    ],
                    "status": results[runtime]["result"]["status"],
                    "llm_call_count": results[runtime]["llm_call_count"],
                    "narrative_source": results[runtime]["result"][
                        "report_recommendation"
                    ]["normalized_case_report"]["facts"]["narrative_source"],
                    "audit_valid": results[runtime]["audit_verification"]["valid"],
                }
                for runtime in (RuntimeName.LANGGRAPH.value, RuntimeName.ADK.value)
            },
            "langsmith_run_count": len(results["langsmith"].get("runs", [])),
        },
    )
    return artifacts


def _langsmith_runs(settings: Settings, start_time: datetime) -> dict[str, Any]:
    if not settings.langsmith_tracing:
        return {"enabled": False, "runs": []}
    try:
        from langsmith import Client

        time.sleep(2)
        client = Client()
        runs = []
        for run in client.list_runs(
            project_name=settings.langsmith_project,
            start_time=start_time,
            is_root=True,
            limit=10,
        ):
            runs.append(
                {
                    "id": str(run.id),
                    "name": run.name,
                    "status": run.status,
                    "url": client.get_run_url(
                        run=run, project_name=settings.langsmith_project
                    ),
                }
            )
        return {"enabled": True, "project": settings.langsmith_project, "runs": runs}
    except Exception as exc:
        return {
            "enabled": True,
            "project": settings.langsmith_project,
            "runs": [],
            "error": f"{type(exc).__name__}: {exc}",
        }


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case-id", default="BFS-FRD-1001")
    parser.add_argument(
        "--output-dir", type=Path, default=ROOT / "docs/evidence/traces"
    )
    parser.add_argument("--work-dir", type=Path, default=None)
    args = parser.parse_args()
    if args.work_dir is not None:
        results = run_live_demo(args.case_id, args.work_dir)
    else:
        with tempfile.TemporaryDirectory(prefix="fintrust-live-") as directory:
            results = run_live_demo(args.case_id, Path(directory))
    artifacts = write_live_artifacts(results, args.case_id, args.output_dir)
    for name, path in artifacts.items():
        print(f"{name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
