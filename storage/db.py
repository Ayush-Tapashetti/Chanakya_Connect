"""SQLite connection and schema set-up (standard library only, no ORM)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(path: str) -> sqlite3.Connection:
    """Open (and create) the database. ':memory:' gives a throw-away DB for tests."""
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: Flask may use several threads; the service layer's
    # lock guarantees only one of them touches the connection at a time.
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite ignores foreign keys unless asked
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Create tables if they do not exist (safe to call on every start)."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
