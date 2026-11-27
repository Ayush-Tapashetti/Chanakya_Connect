"""Graph algorithms: BFS (degree + shortest chain) and 'people you may know'."""
from __future__ import annotations

import heapq
from collections import deque

from core.graph import SocialGraph
from core.models import Suggestion


def shortest_path(graph: SocialGraph, src: int, dst: int) -> list[int] | None:
    """Breadth-first search; returns [src, ..., dst] or None if not connected.

    BFS explores users in rings of increasing distance, so the first time we
    reach `dst` the chain is a shortest one. Neighbours are visited in ascending
    id order so the same graph always gives the same chain.
    Time O(V + E log d) (the log is the per-node sort), space O(V).
    """
    graph.get_user(src)
    graph.get_user(dst)
    if src == dst:
        return [src]
    parent: dict[int, int] = {}  # also serves as the 'visited' set (src is the root)
    queue: deque[int] = deque([src])
    visited = {src}
    while queue:
        current = queue.popleft()
        for nxt in sorted(graph.neighbors(current)):
            if nxt in visited:
                continue
            visited.add(nxt)
            parent[nxt] = current
            if nxt == dst:  # early exit: rebuild chain by walking parents back
                chain = [dst]
                while chain[-1] != src:
                    chain.append(parent[chain[-1]])
                chain.reverse()
                return chain
            queue.append(nxt)
    return None


def degree_of_connection(graph: SocialGraph, src: int, dst: int) -> int | None:
    """0 = same user, 1 = direct connection, 2 = friend of a friend, ... None = no path."""
    path = shortest_path(graph, src, dst)
    return None if path is None else len(path) - 1


def ordinal_label(degree: int | None) -> str:
    """1 -> '1st', 2 -> '2nd', 3 -> '3rd', 11 -> '11th', None -> 'Not connected'."""
    if degree is None:
        return "Not connected"
    if degree == 0:
        return "You"
    if 10 <= degree % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(degree % 10, "th")
    return f"{degree}{suffix}"


def suggest_people(graph: SocialGraph, u: int, k: int) -> list[Suggestion]:
    """Rank people u is not connected to by Jaccard similarity of neighbourhoods.

    jaccard(u, v) = |N(u) & N(v)| / |N(u) | N(v)|,  with |union| = |N(u)| + |N(v)| - mutual.
    Candidates are friends-of-friends, found in ONE pass: for each friend f of u,
    every neighbour w of f gets f recorded as a mutual connection.
    Order: jaccard desc, mutual count desc, user id asc (fully deterministic).
    If fewer than k candidates exist, pad with the best-connected remaining users
    so a brand-new user never sees an empty list.
    """
    graph.get_user(u)
    if k <= 0:
        return []
    mine = graph.neighbors(u)
    excluded: set[int] = {u}
    excluded.update(mine)
    excluded.update(graph.pending_outgoing(u))
    excluded.update(r.sender_id for r in graph.pending_incoming(u))

    mutuals: dict[int, list[int]] = {}
    for friend in sorted(mine):  # ascending, so each mutual list ends up ascending
        for w in graph.neighbors(friend):
            if w not in excluded:
                mutuals.setdefault(w, []).append(friend)

    scored: list[Suggestion] = []
    for w, shared in mutuals.items():
        m = len(shared)
        union = len(mine) + graph.degree(w) - m  # always >= 1 because m >= 1
        scored.append(
            Suggestion(w, m / union, m, tuple(shared),
                       f"{m} mutual connection{'s' if m != 1 else ''}", union)
        )
    top = heapq.nsmallest(k, scored, key=lambda s: (-s.jaccard, -s.mutual_count, s.user_id))

    if len(top) < k:  # cold-start fallback: most connected users not yet related to u
        taken = excluded.union(s.user_id for s in top)
        pool = (v for v in graph.all_user_ids() if v not in taken)
        popular = heapq.nsmallest(k - len(top), pool, key=lambda v: (-graph.degree(v), v))
        top.extend(Suggestion(v, 0.0, 0, (), "popular on campus") for v in popular)
    return top
