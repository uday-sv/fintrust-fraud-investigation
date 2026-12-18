import ast
from pathlib import Path

FORBIDDEN_IMPORT_PARTS = {
    "app.services.decision_service",
    "app.persistence.repositories.CaseRepository.update_status",
    "decision",
}


def test_tools_and_rag_do_not_import_decision_or_persistence_write_paths():
    for package in (Path("app/tools"), Path("app/rag"), Path("app/runtime")):
        for path in package.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                else:
                    continue
                assert not any(
                    name in FORBIDDEN_IMPORT_PARTS or name.endswith("decision_service")
                    for name in names
                ), f"forbidden import in {path}: {names}"


def test_tool_modules_contain_no_sql_write_operations():
    for path in Path("app/tools").rglob("*.py"):
        text = path.read_text(encoding="utf-8").lower()
        for keyword in ("insert into", "update ", "delete from", "drop table"):
            assert keyword not in text, f"write SQL found in {path}"
