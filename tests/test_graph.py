import random

import pytest

from core.errors import (
    AlreadyConnected, DomainError, DuplicateRequest, DuplicateUsername, NoPendingRequest,
    NotConnected, SelfConnection, UnknownUser,
)
from core.graph import SocialGraph, next_relation
from core.invariants import check_invariants
from core.models import Event, Relation, SendOutcome
from tests.helpers import make_graph, make_user


def test_duplicate_username_and_lookup():
    g = SocialGraph()
    g.add_user(make_user(1, "asha"))
    with pytest.raises(DuplicateUsername):
        g.add_user(make_user(2, "asha"))
    assert g.find_by_username("  ASHA ").user_id == 1  # type: ignore[union-attr]
    assert g.find_by_username("nobody") is None


def test_send_accept_creates_one_undirected_edge():
    g = make_graph(2, [])
    assert g.send_request(1, 2, now=10) is SendOutcome.SENT
    assert g.relation(1, 2) is Relation.PENDING_OUT and g.relation(2, 1) is Relation.PENDING_IN
    assert g.connections(1) == [] and g.connections(2) == []
    g.accept_request(receiver=2, sender=1)
    assert g.connections(1) == [2] and g.connections(2) == [1]
    assert g.pending_incoming(2) == [] and g.pending_outgoing(1) == []
    assert check_invariants(g) == []


def test_illegal_requests():
    g = make_graph(3, [(1, 2)])
    with pytest.raises(SelfConnection):
        g.send_request(1, 1, 0)
    with pytest.raises(AlreadyConnected):
        g.send_request(1, 2, 0)
    g.send_request(1, 3, 0)
    with pytest.raises(DuplicateRequest):
        g.send_request(1, 3, 0)
    with pytest.raises(UnknownUser):
        g.send_request(1, 99, 0)


def test_reject_cancel_leave_no_trace():
    g = make_graph(3, [])
    g.send_request(1, 2, 0)
    g.reject_request(receiver=2, sender=1)
    g.send_request(1, 3, 0)
    g.cancel_request(sender=1, receiver=3)
    for u in (1, 2, 3):
        assert g.connections(u) == [] and g.pending_incoming(u) == [] and g.pending_outgoing(u) == []
    # only the receiver may accept; sender may not
    g.send_request(1, 2, 0)
    with pytest.raises(NoPendingRequest):
        g.accept_request(receiver=1, sender=2)
    with pytest.raises(NoPendingRequest):
        g.cancel_request(sender=2, receiver=1)


def test_crossing_requests_auto_accept():
    g = make_graph(2, [])
    g.send_request(1, 2, 0)
    assert g.send_request(2, 1, 5) is SendOutcome.AUTO_ACCEPTED
    assert g.connections(1) == [2] and g.pending_incoming(1) == [] and g.pending_incoming(2) == []
    assert check_invariants(g) == []


def test_remove_connection_is_symmetric():
    g = make_graph(2, [(1, 2)])
    g.remove_connection(2, 1)
    assert g.connections(1) == [] and g.connections(2) == []
    with pytest.raises(NotConnected):
        g.remove_connection(1, 2)


def test_requests_are_a_fifo_queue():
    g = make_graph(4, [])
    for s, ts in [(3, 1), (1, 2), (2, 3)]:
        g.send_request(s, 4, ts)
    assert [r.sender_id for r in g.pending_incoming(4)] == [3, 1, 2]  # arrival order
    g.reject_request(4, 1)  # remove from the middle
    assert [r.sender_id for r in g.pending_incoming(4)] == [3, 2]


def test_mutual_connections():
    g = make_graph(5, [(1, 3), (1, 4), (2, 3), (2, 4), (2, 5), (1, 5)])
    assert g.mutual_connections(1, 2) == [3, 4, 5]
    assert g.mutual_connections(2, 1) == [3, 4, 5]  # symmetric
    assert g.mutual_connections(3, 4) == [1, 2]
    assert g.mutual_connections(1, 3) == []  # 1-3 direct, but no shared neighbour


def test_transition_table_matches_documented_rules():
    assert next_relation(Relation.NONE, Event.SEND) is Relation.PENDING_OUT
    assert next_relation(Relation.CONNECTED, Event.REMOVE) is Relation.NONE
    with pytest.raises(DuplicateRequest):
        next_relation(Relation.PENDING_OUT, Event.SEND)


def test_random_operations_keep_invariants_and_match_a_simple_model():
    rng = random.Random(7)
    n = 8
    g = make_graph(n, [])
    edges: set[frozenset[int]] = set()
    pending: set[tuple[int, int]] = set()  # (sender, receiver)
    for step in range(1500):
        a, b = rng.randint(1, n), rng.randint(1, n)
        op = rng.choice(["send", "accept", "reject", "cancel", "remove"])
        try:
            if op == "send":
                out = g.send_request(a, b, step)
                if out is SendOutcome.SENT:
                    pending.add((a, b))
                else:
                    pending.discard((b, a))
                    edges.add(frozenset((a, b)))
            elif op == "accept":
                g.accept_request(a, b)
                pending.discard((b, a))
                edges.add(frozenset((a, b)))
            elif op == "reject":
                g.reject_request(a, b)
                pending.discard((b, a))
            elif op == "cancel":
                g.cancel_request(a, b)
                pending.discard((a, b))
            else:
                g.remove_connection(a, b)
                edges.discard(frozenset((a, b)))
        except DomainError:
            pass  # refused operations must leave state unchanged (checked below)
        assert check_invariants(g) == [], (step, op, a, b)

    _, snap_edges, _ = g.snapshot()
    assert {frozenset(e) for e in snap_edges} == edges
    assert {(r.sender_id, u) for u in range(1, n + 1) for r in g.pending_incoming(u)} == pending
