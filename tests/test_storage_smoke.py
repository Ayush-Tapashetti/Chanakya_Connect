"""5A smoke test: config loads, DB initialises, one row per entity round-trips,
and the database itself enforces its constraints."""
import sqlite3

import pytest

import storage.repository as repo
from config import Config, ConfigError
from storage.db import connect, init_schema


def fresh() -> sqlite3.Connection:
    conn = connect(":memory:")
    init_schema(conn)
    return conn


def add_user(conn: sqlite3.Connection, username: str = "asha") -> int:
    with conn:
        return repo.insert_user(
            conn, username=username, pw_salt=b"s" * 16, pw_hash=b"h" * 32, pw_iterations=1000,
            name="Asha", programme="CSE", year=2, bio="", skills=("Python", "C++"), created_at=5,
        )


def test_config_from_env_and_validation():
    c = Config.from_env({"SECRET_KEY": "k", "PORT": "8000", "SEED_DEMO": "1"})
    assert (c.secret_key, c.port, c.seed_demo, c.debug, c.pbkdf2_iterations) == ("k", 8000, True, False, 600_000)
    assert Config.from_env({}).secret_key is None  # no built-in secret
    with pytest.raises(ConfigError):
        Config.from_env({}, require_secret=True)
    with pytest.raises(ConfigError):
        Config.from_env({"SECRET_KEY": "change-me"}, require_secret=True)
    with pytest.raises(ConfigError):
        Config.from_env({"PORT": "abc"})
    with pytest.raises(ConfigError):
        Config.from_env({"PBKDF2_ITERATIONS": "10"})


def test_round_trip_one_row_per_entity():
    conn = fresh()
    a, b = add_user(conn, "asha"), add_user(conn, "ravi")
    with conn:
        repo.insert_connection(conn, a, b, 7)
        repo.insert_post(conn, a, "hello", 8)
    c = add_user(conn, "meera")
    with conn:
        repo.insert_request(conn, c, a, 9)
    data = repo.load_all(conn)
    assert [u.username for u in data.users] == ["asha", "ravi", "meera"]
    assert data.users[0].skills == ("Python", "C++") and data.users[0].pw_hash == b"h" * 32
    assert (data.connections[0].user_low, data.connections[0].user_high) == (a, b)
    assert (data.requests[0].sender_id, data.requests[0].receiver_id) == (c, a)
    assert data.posts[0].body == "hello"


def test_constraints_are_enforced():
    conn = fresh()
    a, b = add_user(conn, "asha"), add_user(conn, "ravi")
    with pytest.raises(sqlite3.IntegrityError):
        add_user(conn, "asha")  # unique username
    with pytest.raises(sqlite3.IntegrityError), conn:
        repo.insert_connection(conn, b, a, 1)  # low must be < high
    with pytest.raises(sqlite3.IntegrityError), conn:
        repo.insert_request(conn, a, a, 1)  # no self request
    with pytest.raises(sqlite3.IntegrityError), conn:
        repo.insert_post(conn, 999, "orphan", 1)  # foreign key
    with conn:
        repo.insert_connection(conn, a, b, 1)
    with pytest.raises(sqlite3.IntegrityError), conn:
        repo.insert_connection(conn, a, b, 2)  # no duplicate edge


def test_cascade_delete_and_id_not_reused():
    conn = fresh()
    a, b = add_user(conn, "asha"), add_user(conn, "ravi")
    with conn:
        repo.insert_connection(conn, a, b, 1)
        pid = repo.insert_post(conn, a, "x", 1)
        conn.execute("DELETE FROM users WHERE user_id=?", (a,))
    data = repo.load_all(conn)
    assert data.connections == [] and data.posts == []
    with conn:
        assert repo.insert_post(conn, b, "y", 2) > pid  # AUTOINCREMENT never reuses ids


def test_transaction_rolls_back_together():
    conn = fresh()
    a = add_user(conn, "asha")
    with pytest.raises(sqlite3.IntegrityError), conn:
        repo.insert_post(conn, a, "kept?", 1)
        repo.insert_post(conn, 999, "bad", 2)  # fails -> first insert undone too
    assert repo.load_all(conn).posts == []
