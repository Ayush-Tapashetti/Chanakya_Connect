"""Shared builders for tests."""
from __future__ import annotations

from core.graph import SocialGraph
from core.models import User


def make_user(uid: int, username: str | None = None, name: str | None = None) -> User:
    return User(uid, username or f"user{uid}", name or f"Name {uid}", "B.Tech CSE", 3, "", (), 0)


def make_graph(n: int, edges: list[tuple[int, int]]) -> SocialGraph:
    """Users 1..n, with the given accepted edges."""
    g = SocialGraph()
    for i in range(1, n + 1):
        g.add_user(make_user(i))
    for a, b in edges:
        g.restore_connection(a, b)
    return g
