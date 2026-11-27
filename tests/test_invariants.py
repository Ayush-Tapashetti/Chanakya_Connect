from core.invariants import check_invariants
from tests.helpers import make_graph


def test_healthy_graph():
    g = make_graph(4, [(1, 2), (2, 3)])
    g.send_request(1, 4, 0)
    assert check_invariants(g) == []


def test_detects_asymmetric_edge_self_edge_and_conflicts():
    g = make_graph(3, [])
    g._adj[1].add(2)  # one-sided edge
    assert any("not symmetric" in p for p in check_invariants(g))
    g = make_graph(3, [])
    g._adj[1].add(1)
    assert any("self edge" in p for p in check_invariants(g))
    g = make_graph(3, [(1, 2)])
    g.send_request(1, 3, 0)
    g._adj[1].add(3)
    g._adj[3].add(1)  # connected AND pending
    assert any("connected AND pending" in p for p in check_invariants(g))
    g = make_graph(3, [])
    g.send_request(1, 2, 0)
    g._outgoing[1].discard(2)  # indexes disagree
    assert any("outgoing index" in p for p in check_invariants(g))
