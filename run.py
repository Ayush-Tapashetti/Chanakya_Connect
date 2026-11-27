"""Start the whole app: python run.py   (one process; in-memory state is per process)."""
from __future__ import annotations

from pathlib import Path

import uvicorn

from config import load_config
from service.app_service import AppService
from service.demo_data import seed_database
from storage.db import connect, init_schema
from web.app import create_app


def main() -> None:
    cfg = load_config(require_secret=True)
    assert cfg.secret_key is not None  # guaranteed by require_secret
    conn = connect(cfg.database_path)
    init_schema(conn)
    if cfg.seed_demo:
        seed_database(conn, cfg.pbkdf2_iterations)  # no-op unless the database is empty
    service = AppService(conn, pbkdf2_iterations=cfg.pbkdf2_iterations)  # loads all data into memory
    app = create_app(service, secret_key=cfg.secret_key, frontend_origin=cfg.frontend_origin,
                     frontend_dist=Path(cfg.frontend_dist))
    uvicorn.run(app, host=cfg.host, port=cfg.port, log_level="debug" if cfg.debug else "info")


if __name__ == "__main__":
    main()
