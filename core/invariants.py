"""Self-check for the graph rules. An empty result means the state is healthy."""
from __future__ import annotations

from core.graph import SocialGraph


def check_invariants(graph: SocialGraph) -> list[str]:
    problems: list[str] = []
    ids = set(graph.all_user_ids())

    for u in ids:
        user = graph.get_user(u)
        found = graph.find_by_username(user.username)
        if found is None or found.user_id != u:
            problems.append(f"username index broken for user {u}")

        for v in graph.neighbors(u):
            if v == u:
                problems.append(f"self edge at {u}")
            elif v not in ids:
                problems.append(f"edge {u}-{v} points to unknown user")
            elif u not in graph.neighbors(v):
                problems.append(f"edge {u}-{v} is not symmetric")

        for req in graph.pending_incoming(u):
            s = req.sender_id
            if req.receiver_id != u:
                problems.append(f"request {req} stored in wrong queue {u}")
            if s not in ids:
                problems.append(f"request from unknown user {s}")
                continue
            if s == u:
                problems.append(f"self request at {u}")
            if u not in graph.pending_outgoing(s):
                problems.append(f"request {s}->{u} missing from outgoing index")
            if u in graph.neighbors(s):
                problems.append(f"{s} and {u} are connected AND pending")
            if s in graph.pending_outgoing(u):
                problems.append(f"requests pending in both directions {s}<->{u}")

        queued = {r.sender_id for r in graph.pending_incoming(u)}
        if len(queued) != len(graph.pending_incoming(u)):
            problems.append(f"duplicate pending request in queue of {u}")
        for r in graph.pending_outgoing(u):
            if r not in ids:
                problems.append(f"outgoing request to unknown user {r}")
            elif u not in {q.sender_id for q in graph.pending_incoming(r)}:
                problems.append(f"outgoing {u}->{r} missing from incoming queue")
    return problems
