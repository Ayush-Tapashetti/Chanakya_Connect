# 03 Domain & Schema

Stack-neutral notation with typed pseudo-signatures. Step 4 fixes the stack (Python + SQLite). Every entity and function below traces to a P0 item in `02-scope.md`; P1 additions are listed at the end and do not change P0 structures.

Conventions
- IDs: integers (`user_id`, `post_id`), assigned by SQLite autoincrement and never reused.
- Time: integer **epoch milliseconds (UTC)**. The core never reads the clock; callers pass `now_ms`.
- Usernames are stored lowercase; display uses the stored form.
- **SQLite is storage only.** At startup everything is loaded into the in-memory structures below; all graph logic runs on those.

## Entities (persistent, SQLite)

### User
| Field | Type | Null | Notes |
|---|---|---|---|
| user_id | INTEGER | no | PK, autoincrement |
| username | TEXT | no | UNIQUE, lowercase, 3-20 chars, `[a-z0-9_]` |
| pw_salt | BLOB | no | 16 random bytes per user |
| pw_hash | BLOB | no | PBKDF2-HMAC-SHA256 output (32 bytes) |
| pw_iterations | INTEGER | no | stored so the cost can be raised later |
| name | TEXT | no | 1-60 chars |
| programme | TEXT | no | e.g. "B.Tech CSE (AI)" |
| year | INTEGER | no | 1-4 |
| bio | TEXT | no | default "", max 280 chars |
| skills | TEXT | no | JSON array of strings, max 15 skills, each max 30 chars |
| created_at | INTEGER | no | epoch ms |

Indexes: only PK and `UNIQUE(username)`. *Query served:* the constraint is a safety net behind the in-memory hash table; the DB is never queried by username at run time (full table load at startup).

### Connection (accepted, undirected edge)
| Field | Type | Null | Notes |
|---|---|---|---|
| user_low | INTEGER | no | FK → User, ON DELETE CASCADE |
| user_high | INTEGER | no | FK → User, ON DELETE CASCADE |
| created_at | INTEGER | no | epoch ms |

Constraints: `PRIMARY KEY (user_low, user_high)`, `CHECK (user_low < user_high)`. The canonical ordering makes one undirected edge exactly one row, and forbids self edges and duplicate edges in the data itself. Indexes: PK only (full load at startup).

### ConnectionRequest (pending, directed edge)
| Field | Type | Null | Notes |
|---|---|---|---|
| sender_id | INTEGER | no | FK → User, ON DELETE CASCADE |
| receiver_id | INTEGER | no | FK → User, ON DELETE CASCADE |
| created_at | INTEGER | no | epoch ms; defines queue order |

Constraints: `PRIMARY KEY (sender_id, receiver_id)`, `CHECK (sender_id <> receiver_id)`. A row exists **only while pending**; accept, reject and cancel delete it (no history kept).

### Post
| Field | Type | Null | Notes |
|---|---|---|---|
| post_id | INTEGER | no | PK, autoincrement (increases with time) |
| author_id | INTEGER | no | FK → User, ON DELETE CASCADE |
| body | TEXT | no | 1-1000 chars after trim |
| created_at | INTEGER | no | epoch ms |

Indexes: PK only. Load query is `SELECT ... ORDER BY post_id`, which is already time order.

```mermaid
erDiagram
    USER ||--o{ POST : writes
    USER ||--o{ CONNECTION : "is endpoint of (low/high)"
    USER ||--o{ CONNECTION_REQUEST : "sends / receives"
    USER {
        int user_id PK
        text username UK
        blob pw_salt
        blob pw_hash
        int pw_iterations
        text name
        text programme
        int year
        text bio
        text skills
        int created_at
    }
    CONNECTION {
        int user_low PK
        int user_high PK
        int created_at
    }
    CONNECTION_REQUEST {
        int sender_id PK
        int receiver_id PK
        int created_at
    }
    POST {
        int post_id PK
        int author_id FK
        text body
        int created_at
    }
```

## In-memory structures (the core engine; this is what the 30 marks are about)

| Structure | Python form | Holds | Why this choice |
|---|---|---|---|
| User table | `dict[int, User]` | user_id → profile | O(1) lookup by id |
| Username index (hash table) | `dict[str, int]` | username → user_id | O(1) login and uniqueness check |
| Network (adjacency lists) | `dict[int, set[int]]` | user_id → neighbour ids | Undirected: every edge stored in both lists. A set gives O(1) duplicate-edge check and O(1) removal; plain lists would make both O(d). Iteration is still list-like, and mutual connections become a set intersection. |
| Incoming requests (queues) | `dict[int, deque[Request]]` | receiver → FIFO of pending requests (oldest first) | Requests are served in arrival order; append and popleft are O(1). Cancel/accept/reject removes from the middle in O(q) where q is that user's inbox size (small). |
| Outgoing index | `dict[int, set[int]]` | sender → receivers with a pending request | O(1) duplicate and "do I have a pending request" checks, and lists "requests I sent" |
| Posts by author | `dict[int, list[Post]]` | author → posts in increasing time order | Append is O(1) because new posts are always newest; the newest post is the last element |
| Post index | `dict[int, Post]` | post_id → post | O(1) delete/ownership check |
| Name trie | `Trie` | lowercase username and each lowercase word of the name → user ids | Prefix search in O(\|prefix\| + nodes visited), independent of number of users |

## Relationship state machine

State of an **ordered pair (A, B)** as seen by A. All of it is derived from the structures above; there is no separate status field.

| State | Meaning | Detected by |
|---|---|---|
| SELF | A == B | `a == b` |
| NONE | no relationship | none of the below |
| PENDING_OUT | A has sent B a request | `b in outgoing[a]` |
| PENDING_IN | B has sent A a request | `a in outgoing[b]` |
| CONNECTED | accepted | `b in adj[a]` |

| From | Event (actor) | Guard | To | Side effect |
|---|---|---|---|---|
| NONE | send (A→B) | users exist, A≠B | PENDING_OUT | append to `incoming[B]`, add to `outgoing[A]` |
| PENDING_IN | send (A→B) | crossing requests | CONNECTED | **auto-accept**: remove B's request, add edge A–B (design decision, see 04) |
| PENDING_OUT | cancel (A) | A is the sender | NONE | remove from `incoming[B]` and `outgoing[A]` |
| PENDING_IN | accept (A) | A is the receiver | CONNECTED | remove request, add A to adj[B] and B to adj[A] |
| PENDING_IN | reject (A) | A is the receiver | NONE | remove request |
| CONNECTED | remove (either) | edge exists | NONE | remove from both adjacency sets |

Illegal (raise a named domain error): send when SELF, CONNECTED or PENDING_OUT; accept/reject when not PENDING_IN; cancel when not PENDING_OUT; remove when not CONNECTED.

```mermaid
stateDiagram-v2
    [*] --> NONE
    NONE --> PENDING_OUT: send
    PENDING_OUT --> NONE: cancel
    PENDING_OUT --> NONE: reject (by receiver)
    PENDING_OUT --> CONNECTED: accept (by receiver)
    NONE --> PENDING_IN: other side sends
    PENDING_IN --> CONNECTED: accept
    PENDING_IN --> NONE: reject
    PENDING_IN --> CONNECTED: send (crossing, auto-accept)
    CONNECTED --> NONE: remove
```

Pure transition function: `next_relation(state, event) -> state | RelationError`, used by the graph methods so illegal moves cannot be expressed.

## Domain function contracts (implemented in Step 5B, tested in Step 7)

No HTTP objects, no DB, no environment reads, no clock, no randomness (salts and timestamps are parameters). Errors are the domain errors listed at the end. Notation: `U = UserId (int)`, `Ms = int`.

### Security and validation (`core/security.py`, `core/validation.py`)
- `hash_password(password: str, salt: bytes, iterations: int) -> bytes`: PBKDF2-HMAC-SHA256, 32-byte output. Deterministic for the same inputs (password strength is checked separately by `validate_password`).
- `verify_password(password: str, salt: bytes, iterations: int, expected: bytes) -> bool`: recompute and compare with `hmac.compare_digest` (constant time).
- `normalize_username(raw: str) -> str`: trim, lowercase; raises `InvalidUsername` unless 3-20 chars of `[a-z0-9_]`.
- `validate_password(raw: str) -> None`: min 8 chars, max 128; raises `WeakPassword`.
- `validate_profile(name, programme, year, bio, skills) -> Profile`: trims, enforces the lengths above, `year` in 1..4, skills de-duplicated case-insensitively preserving first spelling; raises `InvalidProfile` naming the field.
- `validate_post_body(raw: str) -> str`: trim, 1..1000 chars; raises `InvalidPost`.

### Graph and requests (`core/graph.py`; class `SocialGraph`, no I/O)
- `add_user(user: User) -> None`: creates empty adjacency/queue entries; raises `DuplicateUsername`.
- `relation(a: U, b: U) -> Relation`: derived state per the table above. O(1).
- `send_request(sender: U, receiver: U, now: Ms) -> SendOutcome`: returns `SENT` or `AUTO_ACCEPTED`. Raises `UnknownUser`, `SelfConnection`, `AlreadyConnected`, `DuplicateRequest`.
- `accept_request(receiver: U, sender: U) -> None`, `reject_request(receiver: U, sender: U) -> None`, `cancel_request(sender: U, receiver: U) -> None`: raise `NoPendingRequest` / `UnknownUser`.
- `remove_connection(a: U, b: U) -> None`: raises `NotConnected`.
- `connections(u: U) -> list[U]`: sorted by user_id for deterministic output.
- `pending_incoming(u: U) -> list[Request]` (FIFO), `pending_outgoing(u: U) -> list[U]`.
- `mutual_connections(a: U, b: U) -> list[U]`: `adj[a] ∩ adj[b]`, iterating the smaller set; sorted. Invariant: result ⊆ both neighbour sets; symmetric in (a, b); excludes a and b.

### Traversal and suggestions (`core/traversal.py`)
- `shortest_path(graph, src: U, dst: U) -> list[U] | None`: BFS with parent pointers and early exit; returns `[src, ..., dst]`, `[src]` when equal, `None` if no path. Ties between equal-length paths are broken by visiting neighbours in ascending id order, so the chain is deterministic.
- `degree_of_connection(graph, src, dst) -> int | None`: `len(path) - 1`, `0` for same user, `None` if not connected. `ordinal_label(d) -> str`: 1→"1st", 2→"2nd", 3→"3rd", n→"n-th", None→"Not connected".
- `suggest_people(graph, u: U, k: int) -> list[Suggestion]` where `Suggestion = (user_id, jaccard, mutual_count, mutual_ids, reason)`.
  - Candidates: all friends-of-friends of u. Count mutuals by iterating each friend's neighbours (`counts[w] += 1`), skipping u, current connections, and anyone with a pending request in either direction.
  - Score: `jaccard = |N(u) ∩ N(v)| / |N(u) ∪ N(v)|`, with `|union| = |N(u)| + |N(v)| - mutual`. Empty union scores 0.
  - Order: jaccard desc, then mutual_count desc, then user_id asc. Top k via `heapq.nsmallest` on a negated key.
  - Fallback when fewer than k candidates: pad with the highest-degree users not already connected/pending/excluded (`reason = "popular on campus"`, score 0), so new users are not shown an empty list.
  - Invariants: never returns u, a connection, or a pending-request user; scores are in [0, 1]; same input gives same output.

### Feed (`core/feed.py`)
- `build_feed(graph, posts: PostStore, u: U, limit: int, before: (Ms, int) | None = None) -> list[Post]`: k-way merge using a heap. For each connection with posts, push a cursor at that author's newest post keyed `(-created_at, -post_id)`; pop the smallest key, emit, push that author's next older post; stop after `limit`. Own posts excluded. `before` is a `(created_at, post_id)` cursor for "load more". Invariant: output strictly decreasing by `(created_at, post_id)`; equals brute-force "concatenate then sort descending".
- `PostStore.add(author: U, body: str, now: Ms, post_id: int) -> Post`, `PostStore.delete(requester: U, post_id: int) -> Post` (raises `UnknownPost`, `NotPostAuthor`), `PostStore.by_author(u: U) -> list[Post]` (newest first).

### Search (`core/trie.py`)
- `Trie.insert(key: str, user_id: U) -> None`, `Trie.remove(key: str, user_id: U) -> None`, `Trie.search_prefix(prefix: str, limit: int) -> list[U]`.
- `index_user(trie, user)` inserts the username, the whole lowercased name and every whitespace-separated word of it; `unindex_user` removes them (used on name change).
- `search_users(trie, graph, query: str, limit: int) -> list[U]`: normalise to lowercase and trim; empty query returns `[]`; results de-duplicated; ordering: exact username match first, then by matching key ascending (depth-first through the trie visiting children alphabetically, stopping at `limit`). Invariant: result set equals brute-force "any key starts with query".

### Integrity (`core/invariants.py`)
- `check_invariants(graph) -> list[str]`: returns violation messages (empty = healthy). Checks: adjacency is symmetric; no `u in adj[u]`; no pending pair where users are also connected; no pending in both directions; every id in any structure exists in the user table; `incoming` and `outgoing` agree.

### Domain errors (named types, no HTTP codes)
`DomainError` base → `InvalidUsername`, `WeakPassword`, `InvalidProfile`, `InvalidPost`, `DuplicateUsername`, `UnknownUser`, `AuthFailed`, `SelfConnection`, `AlreadyConnected`, `DuplicateRequest`, `NoPendingRequest`, `NotConnected`, `UnknownPost`, `NotPostAuthor`.

## Complexity summary (V users, E edges, d(u) degree)

| Operation | Structure / algorithm | Time |
|---|---|---|
| Login lookup | hash table | O(1) + PBKDF2 cost |
| Send request / duplicate check | sets + queue append | O(1) |
| Accept / reject / cancel | queue removal | O(q), q = inbox size |
| Remove connection | adjacency sets | O(1) |
| Mutual connections | set intersection | O(min(d(a), d(b))) |
| Degree and chain | BFS | O(V + E log d) worst case (neighbours visited in sorted order for deterministic chains), early exit |
| People you may know | 2-hop count + Jaccard + heap top-k | O(Σ d(f) over friends f + C log k), C = candidates |
| Home feed (L posts, K connections) | heap k-way merge | O(K + L log K) |
| Prefix search | trie | O(\|p\| + nodes visited) |
| Startup load | read all tables, rebuild structures | O(V + E + P) |

## P1 reservations (do not alter P0 structures)

- Notification: `notifications(notif_id, user_id, kind, payload, created_at, read)` + per-user `deque`.
- Like/Comment: `likes(post_id, user_id)` PK pair; `comments(comment_id, post_id, author_id, parent_id NULL, body, created_at)`; in memory `dict[post_id, set[user]]` and a children map for the reply tree.
- Communities: computed on demand from the graph (connected components), nothing persisted.

## Traceability

| Feature | Entities | Structures | Functions |
|---|---|---|---|
| P0-1 Accounts & profiles | User | user table, username hash index | `hash_password`, `verify_password`, `normalize_username`, `validate_password`, `validate_profile`, `add_user` |
| P0-2 Connections | Connection, ConnectionRequest | adjacency sets, request queues, outgoing index | `relation`, `send_request`, `accept_request`, `reject_request`, `cancel_request`, `remove_connection`, `connections`, `pending_*`, `mutual_connections`, `check_invariants` |
| P0-3 Network intelligence | (derived) | adjacency sets, BFS queue | `shortest_path`, `degree_of_connection`, `ordinal_label`, `suggest_people` |
| P0-4 Posts & feed | Post | per-author lists, post index, merge heap | `validate_post_body`, `PostStore.*`, `build_feed` |
| P0-5 Search | User (name, username) | trie | `Trie.*`, `index_user`, `unindex_user`, `search_users` |
| Persistence (cross-cutting) | all | snapshot rebuilt at startup | storage layer (Step 5A) + `scripts/check_restart.py` |
| Differentiators | n/a | n/a | `check_invariants`, `suggest_people` (explanations), `scripts/bench.py` |
