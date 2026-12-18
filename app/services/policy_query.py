import json
from pathlib import Path

from app.schemas.api import CaseCreateRequest, CaseRecord


def policy_query_for_case(
    case: CaseCreateRequest | CaseRecord, fixture_dir: str | Path
) -> str:
    fixture_path = Path(fixture_dir) / "cases.json"
    if fixture_path.exists():
        fixtures = json.loads(fixture_path.read_text(encoding="utf-8"))
        query = fixtures.get(case.case_id, {}).get("policy_query")
        if query:
            return query
    return f"{case.allegation_type.value} {case.channel} dispute: {case.complaint_text}"
