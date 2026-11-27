"""Application service: the only layer that combines core engine + storage.

Every change follows the same three steps, all under one lock:
  1. CHECK   the rule against in-memory state using pure core functions
  2. PERSIST in one SQLite transaction (`with conn:` -> all-or-nothing)
  3. APPLY   the change to the in-memory structures
If step 2 fails, memory was never touched, so memory and disk cannot disagree.
At startup `load()` rebuilds every in-memory structure from SQLite.

The outside world enters only through three injectable pieces, so tests can
replace them: the clock, the random-byte source, and the database connection.
"""
from __future__ import annotations

import os
import sqlite3
import threading
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

import storage.repository as repo
from core.errors import AuthFailed, DuplicateUsername, NotPostAuthor
from core.feed import PostStore, build_feed
from core.graph import SocialGraph, next_relation
from core.invariants import check_invariants
from core.models import Event, Post, Relation, Request, SendOutcome, Suggestion, User
from core.security import hash_password, verify_password
from core.traversal import degree_of_connection, ordinal_label, shortest_path, suggest_people
from core.trie import Trie, index_user, search_users, unindex_user
from core.validation import (
    normalize_username,
    validate_password,
    validate_post_body,
    validate_profile,
)

Clock = Callable[[], int]
RandomBytes = Callable[[int], bytes]

_SALT_BYTES = 16


def system_clock_ms() -> int:
    return int(time.time() * 1000)


class StorageCorruption(RuntimeError):
    """Stored data breaks the graph rules; refuse to start rather than guess."""


@dataclass(frozen=True)
class Credentials:
    salt: bytes
    pw_hash: bytes
    iterations: int


class AppService:
    def __init__(
        self,
        conn: sqlite3.Connection,
        *,
        clock: Clock = system_clock_ms,
        random_bytes: RandomBytes = os.urandom,
        pbkdf2_iterations: int = 600_000,
    ) -> None:
        self._conn = conn
        self._clock = clock
        self._random_bytes = random_bytes
        self._iterations = pbkdf2_iterations
        self._lock = threading.RLock()  # one request at a time touches memory + DB

        self.graph = SocialGraph()
        self.posts = PostStore()
        self.trie = Trie()
        self._creds: dict[int, Credentials] = {}
        self._last_ts = 0  # newest timestamp used; keeps time from going backwards
        self.load()

    # ---------------------------------------------------------------- startup
    def load(self) -> None:
        """Rebuild all in-memory structures from SQLite (called once at start)."""
        with self._lock:
            data = repo.load_all(self._conn)
            for row in data.users:
                user = User(row.user_id, row.username, row.name, row.programme, row.year,
                            row.bio, row.skills, row.created_at)
                self.graph.add_user(user)
                index_user(self.trie, user)
                self._creds[row.user_id] = Credentials(row.pw_salt, row.pw_hash, row.pw_iterations)
            for c in data.connections:
                self.graph.restore_connection(c.user_low, c.user_high)
            for r in data.requests:
                self.graph.restore_request(Request(r.sender_id, r.receiver_id, r.created_at))
            for p in data.posts:
                self.posts.add(p.author_id, p.body, p.created_at, p.post_id)

            stamps = [u.created_at for u in data.users]
            stamps += [c.created_at for c in data.connections]
            stamps += [r.created_at for r in data.requests]
            stamps += [p.created_at for p in data.posts]
            self._last_ts = max(stamps, default=0)

            problems = check_invariants(self.graph)
            if problems:
                raise StorageCorruption("; ".join(problems[:5]))

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _now(self) -> int:
        """Clock reading that never goes backwards (post ordering relies on this)."""
        self._last_ts = max(self._clock(), self._last_ts)
        return self._last_ts

    # --------------------------------------------------------------- accounts
    def sign_up(
        self, username: str, password: str, name: str, programme: str, year: int,
        bio: str = "", skills: Iterable[str] = (),
    ) -> User:
        uname = normalize_username(username)
        validate_password(password)
        profile = validate_profile(name, programme, year, bio, skills)
        with self._lock:
            if self.graph.find_by_username(uname) is not None:
                raise DuplicateUsername("That username is taken.")
            salt = self._random_bytes(_SALT_BYTES)
            pw_hash = hash_password(password, salt, self._iterations)
            now = self._now()
            try:
                with self._conn:
                    user_id = repo.insert_user(
                        self._conn, username=uname, pw_salt=salt, pw_hash=pw_hash,
                        pw_iterations=self._iterations, name=profile.name,
                        programme=profile.programme, year=profile.year, bio=profile.bio,
                        skills=profile.skills, created_at=now,
                    )
            except sqlite3.IntegrityError as exc:  # UNIQUE safety net
                raise DuplicateUsername("That username is taken.") from exc
            user = User(user_id, uname, profile.name, profile.programme, profile.year,
                        profile.bio, profile.skills, now)
            self.graph.add_user(user)
            index_user(self.trie, user)
            self._creds[user_id] = Credentials(salt, pw_hash, self._iterations)
            return user

    def login(self, username: str, password: str) -> User:
        """Return the user or raise AuthFailed (same error for every failure)."""
        with self._lock:
            user = self.graph.find_by_username(username)
            if user is None:
                # do the same amount of hashing work so timing does not reveal
                # whether the username exists
                hash_password(password, b"\x00" * _SALT_BYTES, self._iterations)
                raise AuthFailed("Wrong username or password.")
            c = self._creds[user.user_id]
            if not verify_password(password, c.salt, c.iterations, c.pw_hash):
                raise AuthFailed("Wrong username or password.")
            return user

    def get_user(self, user_id: int) -> User:
        with self._lock:
            return self.graph.get_user(user_id)

    def get_user_by_username(self, username: str) -> User | None:
        with self._lock:
            return self.graph.find_by_username(username)

    def update_profile(
        self, user_id: int, name: str, programme: str, year: int, bio: str,
        skills: Iterable[str],
    ) -> User:
        profile = validate_profile(name, programme, year, bio, skills)
        with self._lock:
            old = self.graph.get_user(user_id)
            with self._conn:
                repo.update_user_profile(
                    self._conn, user_id, name=profile.name, programme=profile.programme,
                    year=profile.year, bio=profile.bio, skills=profile.skills,
                )
            new = old.with_profile(profile)
            unindex_user(self.trie, old)  # old name words must stop matching
            index_user(self.trie, new)
            self.graph.update_user(new)
            return new

    def search(self, query: str, limit: int = 8) -> list[User]:
        with self._lock:
            ids = search_users(self.trie, self.graph, query, limit)
            return [self.graph.get_user(i) for i in ids]

    def search_for(self, viewer: int, query: str, limit: int = 8) -> list[tuple[User, Relation]]:
        """Search results annotated with the viewer's relation to each hit."""
        with self._lock:
            self.graph.get_user(viewer)
            ids = search_users(self.trie, self.graph, query, limit)
            return [(self.graph.get_user(i), self.graph.relation(viewer, i)) for i in ids]

    # ------------------------------------------------------------ connections
    def connection_count(self, u: int) -> int:
        with self._lock:
            return self.graph.degree(u)

    def relation(self, a: int, b: int) -> Relation:
        with self._lock:
            self.graph.get_user(a)
            self.graph.get_user(b)
            return self.graph.relation(a, b)

    def send_request(self, sender: int, receiver: int) -> SendOutcome:
        with self._lock:
            self.graph.get_user(sender)
            self.graph.get_user(receiver)
            new_state = next_relation(self.graph.relation(sender, receiver), Event.SEND)  # CHECK
            now = self._now()
            with self._conn:  # PERSIST
                if new_state is Relation.CONNECTED:  # crossing requests
                    repo.delete_request(self._conn, receiver, sender)
                    repo.insert_connection(self._conn, min(sender, receiver), max(sender, receiver), now)
                else:
                    repo.insert_request(self._conn, sender, receiver, now)
            return self.graph.send_request(sender, receiver, now)  # APPLY

    def accept_request(self, receiver: int, sender: int) -> None:
        with self._lock:
            self.graph.get_user(receiver)
            self.graph.get_user(sender)
            next_relation(self.graph.relation(receiver, sender), Event.ACCEPT)
            now = self._now()
            with self._conn:
                repo.delete_request(self._conn, sender, receiver)
                repo.insert_connection(self._conn, min(sender, receiver), max(sender, receiver), now)
            self.graph.accept_request(receiver, sender)

    def reject_request(self, receiver: int, sender: int) -> None:
        with self._lock:
            self.graph.get_user(receiver)
            self.graph.get_user(sender)
            next_relation(self.graph.relation(receiver, sender), Event.REJECT)
            with self._conn:
                repo.delete_request(self._conn, sender, receiver)
            self.graph.reject_request(receiver, sender)

    def cancel_request(self, sender: int, receiver: int) -> None:
        with self._lock:
            self.graph.get_user(sender)
            self.graph.get_user(receiver)
            next_relation(self.graph.relation(sender, receiver), Event.CANCEL)
            with self._conn:
                repo.delete_request(self._conn, sender, receiver)
            self.graph.cancel_request(sender, receiver)

    def remove_connection(self, a: int, b: int) -> None:
        with self._lock:
            self.graph.get_user(a)
            self.graph.get_user(b)
            next_relation(self.graph.relation(a, b), Event.REMOVE)
            with self._conn:
                repo.delete_connection(self._conn, min(a, b), max(a, b))
            self.graph.remove_connection(a, b)

    def connections_of(self, u: int) -> list[User]:
        with self._lock:
            return [self.graph.get_user(i) for i in self.graph.connections(u)]

    def mutual_with(self, a: int, b: int) -> list[User]:
        with self._lock:
            return [self.graph.get_user(i) for i in self.graph.mutual_connections(a, b)]

    def incoming_requests(self, u: int) -> list[tuple[User, int]]:
        """(sender, created_at) pairs, oldest first."""
        with self._lock:
            return [(self.graph.get_user(r.sender_id), r.created_at)
                    for r in self.graph.pending_incoming(u)]

    def outgoing_requests(self, u: int) -> list[User]:
        with self._lock:
            return [self.graph.get_user(i) for i in self.graph.pending_outgoing(u)]

    # ------------------------------------------------------ network analytics
    def suggestions(self, u: int, k: int = 10) -> list[Suggestion]:
        with self._lock:
            return suggest_people(self.graph, u, k)

    def degree_between(self, a: int, b: int) -> tuple[int | None, str]:
        with self._lock:
            d = degree_of_connection(self.graph, a, b)
            return d, ordinal_label(d)

    def connection_path(self, a: int, b: int) -> tuple[int | None, str, list[User] | None]:
        """Degree, its label and the chain, from ONE breadth-first search."""
        with self._lock:
            path = shortest_path(self.graph, a, b)
            degree = None if path is None else len(path) - 1
            chain = None if path is None else [self.graph.get_user(i) for i in path]
            return degree, ordinal_label(degree), chain

    def chain_between(self, a: int, b: int) -> list[User] | None:
        with self._lock:
            path = shortest_path(self.graph, a, b)
            return None if path is None else [self.graph.get_user(i) for i in path]

    # ------------------------------------------------------------------ posts
    def create_post(self, author: int, body: str) -> Post:
        text = validate_post_body(body)
        with self._lock:
            self.graph.get_user(author)
            now = self._now()
            with self._conn:
                post_id = repo.insert_post(self._conn, author, text, now)
            return self.posts.add(author, text, now, post_id)

    def delete_post(self, requester: int, post_id: int) -> None:
        with self._lock:
            post = self.posts.get(post_id)  # raises UnknownPost
            if post.author_id != requester:
                raise NotPostAuthor("You can only delete your own posts.")
            with self._conn:
                repo.delete_post(self._conn, post_id)
            self.posts.delete(requester, post_id)

    def my_posts(self, u: int) -> list[Post]:
        with self._lock:
            self.graph.get_user(u)
            return self.posts.by_author(u)

    def feed(self, u: int, limit: int = 20, before: tuple[int, int] | None = None) -> list[Post]:
        with self._lock:
            return build_feed(self.graph, self.posts, u, limit, before)

    def feed_page(
        self, u: int, limit: int = 20, before: tuple[int, int] | None = None
    ) -> tuple[list[Post], bool]:
        """One page of the feed plus whether older posts exist (asks for limit+1)."""
        with self._lock:
            posts = build_feed(self.graph, self.posts, u, limit + 1, before)
            return posts[:limit], len(posts) > limit

    # ------------------------------------------------------------ diagnostics
    def snapshot(self) -> tuple[Any, ...]:
        """Whole in-memory state in comparable form (restart-equivalence checks)."""
        with self._lock:
            creds = tuple(sorted((uid, c.salt, c.pw_hash, c.iterations)
                                 for uid, c in self._creds.items()))
            return (self.graph.snapshot(), self.posts.snapshot(), creds)

    def invariant_problems(self) -> list[str]:
        with self._lock:
            return check_invariants(self.graph)
