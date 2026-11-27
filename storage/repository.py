"""Plain SQL reads and writes. No business rules here.

Write functions do NOT commit: the service wraps one or more of them in
`with conn:` so related changes succeed or fail together (a transaction).
All SQL uses ? placeholders (never string formatting) to prevent injection.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class UserRow:
    user_id: int
    username: str
    pw_salt: bytes
    pw_hash: bytes
    pw_iterations: int
    name: str
    programme: str
    year: int
    bio: str
    skills: tuple[str, ...]
    created_at: int


@dataclass(frozen=True)
class ConnectionRow:
    user_low: int
    user_high: int
    created_at: int


@dataclass(frozen=True)
class RequestRow:
    sender_id: int
    receiver_id: int
    created_at: int


@dataclass(frozen=True)
class PostRow:
    post_id: int
    author_id: int
    body: str
    created_at: int


@dataclass(frozen=True)
class StoredData:
    users: list[UserRow]
    connections: list[ConnectionRow]
    requests: list[RequestRow]
    posts: list[PostRow]


# ------------------------------------------------------------------- reading
def load_all(conn: sqlite3.Connection) -> StoredData:
    """Read every table once (startup). Order matters for rebuilding structures."""
    users = [
        UserRow(
            r["user_id"], r["username"], bytes(r["pw_salt"]), bytes(r["pw_hash"]),
            r["pw_iterations"], r["name"], r["programme"], r["year"], r["bio"],
            tuple(json.loads(r["skills"])), r["created_at"],
        )
        for r in conn.execute("SELECT * FROM users ORDER BY user_id")
    ]
    connections = [
        ConnectionRow(r["user_low"], r["user_high"], r["created_at"])
        for r in conn.execute("SELECT * FROM connections ORDER BY created_at, user_low, user_high")
    ]
    # rowid = insertion order, so requests with equal timestamps keep queue order
    requests = [
        RequestRow(r["sender_id"], r["receiver_id"], r["created_at"])
        for r in conn.execute("SELECT * FROM connection_requests ORDER BY created_at, rowid")
    ]
    # post_id only grows, so ordering by it is time order
    posts = [
        PostRow(r["post_id"], r["author_id"], r["body"], r["created_at"])
        for r in conn.execute("SELECT * FROM posts ORDER BY post_id")
    ]
    return StoredData(users, connections, requests, posts)


# ------------------------------------------------------------------- writing
def insert_user(
    conn: sqlite3.Connection, *, username: str, pw_salt: bytes, pw_hash: bytes,
    pw_iterations: int, name: str, programme: str, year: int, bio: str,
    skills: tuple[str, ...], created_at: int,
) -> int:
    cur = conn.execute(
        "INSERT INTO users (username, pw_salt, pw_hash, pw_iterations, name, programme,"
        " year, bio, skills, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (username, pw_salt, pw_hash, pw_iterations, name, programme, year, bio,
         json.dumps(list(skills)), created_at),
    )
    assert cur.lastrowid is not None
    return cur.lastrowid


def update_user_profile(
    conn: sqlite3.Connection, user_id: int, *, name: str, programme: str, year: int,
    bio: str, skills: tuple[str, ...],
) -> None:
    conn.execute(
        "UPDATE users SET name=?, programme=?, year=?, bio=?, skills=? WHERE user_id=?",
        (name, programme, year, bio, json.dumps(list(skills)), user_id),
    )


def insert_connection(conn: sqlite3.Connection, user_low: int, user_high: int, created_at: int) -> None:
    conn.execute(
        "INSERT INTO connections (user_low, user_high, created_at) VALUES (?,?,?)",
        (user_low, user_high, created_at),
    )


def delete_connection(conn: sqlite3.Connection, user_low: int, user_high: int) -> None:
    conn.execute(
        "DELETE FROM connections WHERE user_low=? AND user_high=?", (user_low, user_high)
    )


def insert_request(conn: sqlite3.Connection, sender_id: int, receiver_id: int, created_at: int) -> None:
    conn.execute(
        "INSERT INTO connection_requests (sender_id, receiver_id, created_at) VALUES (?,?,?)",
        (sender_id, receiver_id, created_at),
    )


def delete_request(conn: sqlite3.Connection, sender_id: int, receiver_id: int) -> None:
    conn.execute(
        "DELETE FROM connection_requests WHERE sender_id=? AND receiver_id=?",
        (sender_id, receiver_id),
    )


def insert_post(conn: sqlite3.Connection, author_id: int, body: str, created_at: int) -> int:
    cur = conn.execute(
        "INSERT INTO posts (author_id, body, created_at) VALUES (?,?,?)",
        (author_id, body, created_at),
    )
    assert cur.lastrowid is not None
    return cur.lastrowid


def delete_post(conn: sqlite3.Connection, post_id: int) -> None:
    conn.execute("DELETE FROM posts WHERE post_id=?", (post_id,))
