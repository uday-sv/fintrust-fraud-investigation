from pathlib import Path
import re
import sys

FORBIDDEN_CODE_PATTERNS = {
    "is_fraud_field": re.compile(r"\bis_fraud\b"),
    "fraud_verdict_field": re.compile(r"\bfraud_verdict\b"),
    "automatic_refund": re.compile(r"(def\s+\w*refund\w*|/refund|refund\s*\()"),
    "automatic_freeze": re.compile(r"(def\s+\w*freeze\w*|/freeze|freeze\s*\()"),
}

SECRET_PATTERNS = {
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
    "github_pat": re.compile(r"github_pat_[0-9A-Za-z_]{20,}"),
    "langsmith_key": re.compile(r"lsv2_[0-9A-Za-z_]{20,}"),
}


def main() -> int:
    failures: list[str] = []
    for path in Path("app").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for name, pattern in FORBIDDEN_CODE_PATTERNS.items():
            if pattern.search(text):
                failures.append(f"{path}: forbidden code pattern {name}")
    for path in list(Path("app").rglob("*.py")) + list(Path("docs").rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        for name, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                failures.append(f"{path}: possible secret pattern {name}")
    if failures:
        for failure in failures:
            print(failure)
        return 1
    print("repo security scan passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
