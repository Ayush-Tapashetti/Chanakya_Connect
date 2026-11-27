"""The social network as a graph held in memory.

G(V, E):
  * V  = users                       -> dict user_id -> User  (+ username hash index)
  * E  = accepted connections        -> UNDIRECTED edges stored as adjacency lists
         (dict user_id -> set of neighbour ids; each edge appears in both lists)
  * pending requests = DIRECTED edges sender -> receiver, kept as
         - incoming[receiver]: FIFO queue (deque) of Request, oldest first
         - outgoing[sender]  : set of receivers (O(1) duplicate check)

No self edges, no multiple edges: the state machine below refuses them.
No I/O, no clock: callers pass `now` (epoch ms).
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Set

from core.errors import (
    AlreadyConnected,
    DomainError,
    DuplicateRequest,
    DuplicateUsername,
    NoPendingRequest,
    NotConnected,
    SelfConnection,
    UnknownUser,
)
from core.models import Event, Relation, Request, SendOutcome, User

# ---------------------------------------------------------------------------
# State machine (pure). Keys are (state of pair as seen by the actor, event).
# Anything not listed is illegal and raises a named error.
# ---------------------------------------------------------------------------
_TRANSITIONS: dict[tuple[Relation, Event], Relation] = {
    (Relation.NONE, Event.SEND): Relation.PENDING_OUT,
    (Relation.PENDING_IN, Event.SEND): Relation.CONNECTED,  # crossing requests: auto-accept
    (Relation.PENDING_OUT, Event.CANCEL): Relation.NONE,
    (Relation.PENDING_IN, Event.ACCEPT): Relation.CONNECTED,
    (Relation.PENDING_IN, Event.REJECT): Relation.NONE,
    (Relation.CONNECTED, Event.REMOVE): Relation.NONE,
}


def _illegal(state: Relation, event: Event) -> DomainError:
    if event is Event.SEND:
        if state is Relation.SELF:
            return SelfConnection("You cannot connect with yourself.")
        if state is Relation.CONNECTED:
            return AlreadyConnected("You are already connected.")
        return DuplicateRequest("A request is already pending.")  # PENDING_OUT
    if event is Event.REMOVE:
        return NotConnected("You are not connected.")
    return NoPendingRequest("There is no such pending request.")


def next_relation(state: Relation, event: Event) -> Relation:
    """Return the new state, or raise the right DomainError if illegal."""
    try:
        return _TRANSITIONS[(state, event)]
    except KeyError:
        raise _illegal(state, event) from None


GraphSnapshot = tuple[
    tuple[User, ...],  # users sorted by id
    tuple[tuple[int, int], ...],  # edges (low, high) sorted
    tuple[tuple[int, tuple[tuple[int, int], ...]], ...],  # per receiver: (sender, ts) in queue order
]


class SocialGraph:
    def __init__(self) -> None:
        self._users: dict[int, User] = {}
        self._username_index: dict[str, int] = {}  # hash table: username -> id
        self._adj: dict[int, set[int]] = {}  # adjacency lists (set-based)
        self._incoming: dict[int, deque[Request]] = {}  # pending-request queues
        self._outgoing: dict[int, set[int]] = {}

    # ------------------------------------------------------------------ users
    def add_user(self, user: User) -> None:
        """Add a node. Username must already be normalised (lowercase)."""
        if user.user_id in self._users:
            raise ValueError(f"user id {user.user_id} already exists")
        if user.username in self._username_index:
            raise DuplicateUsername("That username is taken.")
        self._users[user.user_id] = user
        self._username_index[user.username] = user.user_id
        self._adj[user.user_id] = set()
        self._incoming[user.user_id] = deque()
        self._outgoing[user.user_id] = set()

    def update_user(self, user: User) -> None:
        """Replace profile data of an existing user (username cannot change)."""
        old = self.get_user(user.user_id)
        if old.username != user.username:
            raise ValueError("username cannot be changed")
        self._users[user.user_id] = user

    def has_user(self, user_id: int) -> bool:
        return user_id in self._users

    def get_user(self, user_id: int) -> User:
        try:
            return self._users[user_id]
        except KeyError:
            raise UnknownUser("No such user.") from None

    def find_by_username(self, raw: str) -> User | None:
        """O(1) hash lookup. Lenient on case/space so login and search can use it."""
        uid = self._username_index.get(raw.strip().lower())
        return None if uid is None else self._users[uid]

    def all_user_ids(self) -> Iterable[int]:
        return self._users.keys()

    def user_count(self) -> int:
        return len(self._users)

    # -------------------------------------------------------------- relations
    def relation(self, a: int, b: int) -> Relation:
        """State of the ordered pair (a, b) as seen by a. O(1)."""
        if a == b:
            return Relation.SELF
        if b in self._adj[a]:
            return Relation.CONNECTED
        if b in self._outgoing[a]:
            return Relation.PENDING_OUT
        if a in self._outgoing[b]:
            return Relation.PENDING_IN
        return Relation.NONE

    # --------------------------------------------------------- state changes
    def send_request(self, sender: int, receiver: int, now: int) -> SendOutcome:
        self.get_user(sender)
        self.get_user(receiver)
        new_state = next_relation(self.relation(sender, receiver), Event.SEND)
        if new_state is Relation.CONNECTED:
            # The receiver had already asked the sender: both want it, so connect.
            self._remove_request(sender=receiver, receiver=sender)
            self._add_edge(sender, receiver)
            return SendOutcome.AUTO_ACCEPTED
        self._incoming[receiver].append(Request(sender, receiver, now))
        self._outgoing[sender].add(receiver)
        return SendOutcome.SENT

    def accept_request(self, receiver: int, sender: int) -> None:
        self.get_user(receiver)
        self.get_user(sender)
        next_relation(self.relation(receiver, sender), Event.ACCEPT)
        self._remove_request(sender=sender, receiver=receiver)
        self._add_edge(sender, receiver)

    def reject_request(self, receiver: int, sender: int) -> None:
        self.get_user(receiver)
        self.get_user(sender)
        next_relation(self.relation(receiver, sender), Event.REJECT)
        self._remove_request(sender=sender, receiver=receiver)

    def cancel_request(self, sender: int, receiver: int) -> None:
        self.get_user(sender)
        self.get_user(receiver)
        next_relation(self.relation(sender, receiver), Event.CANCEL)
        self._remove_request(sender=sender, receiver=receiver)

    def remove_connection(self, a: int, b: int) -> None:
        self.get_user(a)
        self.get_user(b)
        next_relation(self.relation(a, b), Event.REMOVE)
        self._adj[a].discard(b)
        self._adj[b].discard(a)

    # ---------------------------------------------------------------- queries
    def neighbors(self, u: int) -> Set[int]:
        """Read-only view of u's adjacency list. Callers must not mutate it."""
        self.get_user(u)
        return self._adj[u]

    def degree(self, u: int) -> int:
        return len(self.neighbors(u))

    def connections(self, u: int) -> list[int]:
        return sorted(self.neighbors(u))

    def mutual_connections(self, a: int, b: int) -> list[int]:
        """Set intersection of the two adjacency lists, O(min(deg a, deg b))."""
        na, nb = self.neighbors(a), self.neighbors(b)
        if len(na) > len(nb):  # iterate over the smaller one
            na, nb = nb, na
        return sorted(x for x in na if x in nb)

    def pending_incoming(self, u: int) -> list[Request]:
        """Requests waiting for u to answer, oldest first (queue order)."""
        self.get_user(u)
        return list(self._incoming[u])

    def pending_outgoing(self, u: int) -> list[int]:
        self.get_user(u)
        return sorted(self._outgoing[u])

    # --------------------------------------------------- bulk load (startup)
    def restore_connection(self, a: int, b: int) -> None:
        """Re-create a stored edge when loading from storage."""
        self.get_user(a)
        self.get_user(b)
        if self.relation(a, b) is not Relation.NONE:
            raise ValueError(f"inconsistent stored data for pair ({a}, {b})")
        self._add_edge(a, b)

    def restore_request(self, req: Request) -> None:
        """Re-create a stored pending request (call in stored order)."""
        self.get_user(req.sender_id)
        self.get_user(req.receiver_id)
        if self.relation(req.sender_id, req.receiver_id) is not Relation.NONE:
            raise ValueError(f"inconsistent stored data for request {req}")
        self._incoming[req.receiver_id].append(req)
        self._outgoing[req.sender_id].add(req.receiver_id)

    # --------------------------------------------------------------- snapshot
    def snapshot(self) -> GraphSnapshot:
        """Canonical, comparable copy of the whole state (used to prove restarts)."""
        users = tuple(sorted(self._users.values(), key=lambda u: u.user_id))
        edges = tuple(sorted((a, b) for a, ns in self._adj.items() for b in ns if a < b))
        queues = tuple(
            (r, tuple((q.sender_id, q.created_at) for q in dq))
            for r, dq in sorted(self._incoming.items())
        )
        return users, edges, queues

    # -------------------------------------------------------------- internals
    def _add_edge(self, a: int, b: int) -> None:
        self._adj[a].add(b)  # undirected: store in both lists
        self._adj[b].add(a)

    def _remove_request(self, sender: int, receiver: int) -> None:
        """Remove from the receiver's queue (O(q)) and the sender's index (O(1))."""
        queue = self._incoming[receiver]
        for req in queue:
            if req.sender_id == sender:
                queue.remove(req)
                break  # stop right after mutating the deque
        self._outgoing[sender].discard(receiver)
