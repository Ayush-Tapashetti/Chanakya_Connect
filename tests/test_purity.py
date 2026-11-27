"""core/ must stay pure: no web, DB, environment, clock or randomness imports."""
import ast
import pathlib

FORBIDDEN = {"flask", "werkzeug", "sqlite3", "os", "sys", "time", "random", "secrets", "socket",
             "requests", "urllib", "http", "datetime", "storage", "service", "web", "config"}
CORE = pathlib.Path(__file__).resolve().parent.parent / "core"


def test_core_imports_are_pure():
    offenders = []
    for path in CORE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            offenders += [f"{path.name}: {n}" for n in names if n.split(".")[0] in FORBIDDEN]
    assert offenders == []
