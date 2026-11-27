# 02 Scope

The brief makes all six parts mandatory ("your app must support all of the following"). To respect the five-feature P0 cap, Parts 1-4 are grouped into five features, and Parts 5 (Persistence) and 6 (Interface) are **cross-cutting requirements** that every P0 feature must satisfy; each acceptance check below includes the restart check where relevant.

## P0 (max 5)

| ID | Feature (brief part) | Persona | Acceptance check |
|---|---|---|---|
| P0-1 | **Accounts & profiles** (Part 1): sign up with unique username + password, log in, log out, hashed passwords, profile (name, programme, year, bio, skills) viewable by others, editable by owner | Student | (a) Duplicate username (any letter case) is rejected. (b) Stored password column never equals or contains the plain text; two users with the same password have different hashes (salt). (c) Wrong password fails, right password succeeds. (d) Another user can open the profile and see all five fields. (e) After restart, login still works. |
| P0-2 | **Connections** (Part 2): send, accept, reject, cancel, remove; list my connections; list mutual connections with another user; adjacency-list graph; pending requests as queues | Student | (a) Self request, duplicate request and request to an existing connection are rejected. (b) Accept creates one undirected edge visible from both users; reject and cancel leave no edge and no pending entry. (c) Remove deletes the edge for both users. (d) Mutual list of A and B equals the intersection of their neighbour sets. (e) Graph invariants hold after any random sequence of operations (symmetric, no self loops, no overlap between pending and connected). (f) Graph and pending queues are identical after restart. |
| P0-3 | **Network intelligence** (Part 2): degree of connection (1st/2nd/3rd...), one shortest chain between two users, "people you may know" ranked by Jaccard coefficient | Student | (a) On a hand-built graph, degree and chain match the expected values, including "not connected". (b) Chain length equals degree and every consecutive pair in the chain is an edge. (c) Suggestions exclude self, existing connections and users with a pending request either way. (d) Ranking matches hand-computed Jaccard scores with the documented tie-break. (e) A user with zero connections still gets a non-empty fallback list when other users exist. |
| P0-4 | **Posts & home feed** (Part 3): create text post, view own posts, delete own post, home feed from connections, newest first | Student | (a) Empty or over-length post is rejected. (b) A user can delete only their own post. (c) Feed contains exactly the posts of current connections (not own, not strangers), strictly newest first, and equals a brute-force "collect all then sort" result on random data. (d) After removing a connection, that person's posts leave the feed. (e) Posts survive restart in the same order. |
| P0-5 | **Search** (Part 4): search users by name or username with prefix suggestions as you type | Student | (a) Prefix of a username or of any word in a name returns that user. (b) Search is case-insensitive. (c) Result set equals a brute-force `startswith` scan on random data. (d) Changing a name updates results (old name no longer matches). (e) Trie is rebuilt correctly after restart. |

Cross-cutting (checked inside the P0 items above): **Persistence** (SQLite, load into memory at startup, write-through on every change) and **Interface** (Flask web app plus console menu, both calling the same core/service functions).

## P1 (deferred until every P0 works end to end, in this order)

1. **Notifications** for connection requests (and later likes/comments): per-user FIFO queue, mark-read. Cheap and reuses the queue idea.
2. **Likes and comments with replies:** comments stored as a tree (parent pointer + children lists); like set per post for O(1) toggle.
3. **Trending posts among connections:** top-k by score (likes + comments, time-decayed) using a heap over the feed window.
4. **Groups / communities** of closely connected students: connected components via BFS (or union-find), shown on the profile.
5. **Undo / back navigation** with a stack (undo last connection action in the console menu).

## Differentiators

| Name | Why it matters here | How it is demonstrated |
|---|---|---|
| **Complexity-annotated engine + benchmark** | 30 marks are for core engine and DSA usage and 40 for the viva; showing measured behaviour proves the structure choices instead of just claiming them | `scripts/bench.py` generates N synthetic users and random edges (N = 1k, 5k, 20k), times BFS, suggestions, feed and trie search, and prints a table next to the documented Big-O. Same table goes in the report. |
| **Explainable "people you may know"** | Turns a black-box ranking into something the examiner can verify by hand | Each suggestion shows its Jaccard score, the mutual-connection count and the actual mutual names ("2 mutual: Asha, Ravi"). A "why this order" panel shows the formula with the numbers filled in. |
| **Invariant checker + restart-equivalence test** | Persistence is only believable if the rebuilt in-memory graph is provably the same as before the restart; the graph rules (undirected, no self or multi edges) are also checked, not assumed | `core/invariants.py::check_invariants()` plus `scripts/check_restart.py`: seeds data, applies random operations, snapshots memory, reloads from SQLite into a fresh engine, asserts equal state and zero invariant violations. Also runs inside pytest. |

## Cut list

- **Image posts:** needs file storage and upload handling and adds no new data-structure idea; revisit only if everything else is done.
- **Direct messages / chat:** out of brief, large surface area.
- **Email verification, password reset, OAuth, account deletion:** security extras beyond the brief; password hashing already covers the requirement.
- **React/SPA front end and a REST API layer:** the brief accepts Flask; skipping it saves a build chain and a second language.
- **ORM and database-side graph queries:** the brief requires computations in Python memory; an ORM would blur that line and add code nobody needs to explain.
- **Katz score / weighted path counting:** Jaccard is enough and fully explainable; Katz is an optional extension if time remains.
- **Multi-process deployment, caching layers, Redis:** in-memory state is per process by design.
- **Any LLM or external API:** nothing in the brief needs one.
