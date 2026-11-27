"""Prefix search for users (trie).

Every user is indexed under several lowercase keys: the username, the whole
name, and each word of the name. A query matches a user if it is a prefix of
ANY of those keys ("asha", "rao", "asha r" all find "Asha Rao").
"""
from __future__ import annotations

from core.graph import SocialGraph
from core.models import User


class _Node:
    __slots__ = ("children", "ids")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.ids: set[int] = set()  # users whose key ends exactly at this node


class Trie:
    def __init__(self) -> None:
        self._root = _Node()

    def insert(self, key: str, user_id: int) -> None:
        """O(len(key))."""
        node = self._root
        for ch in key:
            node = node.children.setdefault(ch, _Node())
        node.ids.add(user_id)

    def remove(self, key: str, user_id: int) -> None:
        """Remove and prune now-empty branches. O(len(key))."""
        path: list[tuple[_Node, str]] = []  # (parent, char) from the root down
        node = self._root
        for ch in key:
            child = node.children.get(ch)
            if child is None:
                return  # key was never inserted
            path.append((node, ch))
            node = child
        node.ids.discard(user_id)
        for parent, ch in reversed(path):  # walk back up deleting empty nodes
            child = parent.children[ch]
            if child.ids or child.children:
                break
            del parent.children[ch]

    def search_prefix(self, prefix: str, limit: int) -> list[int]:
        """User ids with a key starting with `prefix`, in key order, de-duplicated.

        Walk down the prefix (O(len(prefix))), then depth-first through the
        subtree visiting children alphabetically, stopping as soon as `limit`
        ids are found, so a one-letter prefix does not scan every user.
        """
        node = self._root
        for ch in prefix:
            nxt = node.children.get(ch)
            if nxt is None:
                return []
            node = nxt
        found: list[int] = []
        seen: set[int] = set()
        stack = [node]
        while stack and len(found) < limit:
            current = stack.pop()
            for uid in sorted(current.ids):
                if uid not in seen:
                    seen.add(uid)
                    found.append(uid)
                    if len(found) >= limit:
                        break
            # push in reverse so the alphabetically smallest child is popped first
            for ch in sorted(current.children, reverse=True):
                stack.append(current.children[ch])
        return found


def _keys(user: User) -> set[str]:
    name = user.name.lower()
    return {user.username, name, *name.split()}


def index_user(trie: Trie, user: User) -> None:
    for key in _keys(user):
        trie.insert(key, user.user_id)


def unindex_user(trie: Trie, user: User) -> None:
    for key in _keys(user):
        trie.remove(key, user.user_id)


def search_users(trie: Trie, graph: SocialGraph, query: str, limit: int) -> list[int]:
    """Case-insensitive prefix search. An exact username match is listed first."""
    q = query.strip().lower()
    if not q or limit <= 0:
        return []
    results: list[int] = []
    exact = graph.find_by_username(q)
    if exact is not None:
        results.append(exact.user_id)
    for uid in trie.search_prefix(q, limit + 1):  # +1 so dropping the exact hit still fills
        if uid not in results:
            results.append(uid)
    return results[:limit]
