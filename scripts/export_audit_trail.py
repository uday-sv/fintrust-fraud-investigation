import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.persistence.audit import AuditStore
from app.persistence.database import Database


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("case_id")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    settings = get_settings()
    store = AuditStore(Database(settings.app_db_path))
    events = [event.model_dump(mode="json") for event in store.list_events(args.case_id)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(events, indent=2), encoding="utf-8")
    print(f"wrote {len(events)} audit events to {args.output}")


if __name__ == "__main__":
    main()
