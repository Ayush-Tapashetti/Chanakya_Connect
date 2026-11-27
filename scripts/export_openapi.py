"""Write the API contract to docs/openapi.json (the React app generates its types from it).

Usage: python scripts/export_openapi.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from service.app_service import AppService  # noqa: E402
from storage.db import connect, init_schema  # noqa: E402
from web.app import create_app  # noqa: E402


def main() -> None:
    conn = connect(":memory:")
    init_schema(conn)
    app = create_app(AppService(conn, pbkdf2_iterations=1000), secret_key="export-only")
    out = ROOT / "docs" / "openapi.json"
    out.write_text(json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
