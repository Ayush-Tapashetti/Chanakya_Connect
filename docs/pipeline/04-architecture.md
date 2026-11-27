# 04 Architecture (FROZEN 2026-11-25, REVISED 2026-11-26: see the revision at the end)

## Stack

| Dimension | Choice | Why (requirement it serves) |
|---|---|---|
| Backend language | Python 3.11+ (tested on 3.12) | Hard limit: graph computations must run in Python on in-memory structures (01). |
| Web framework | Flask 3.1 with Jinja templates | Brief accepts Flask; server-rendered pages need no JS build, so AI help is confined to templates/CSS (01 AI-use limit). |
| Console interface | `cli.py` menu loop | Brief's guaranteed minimum; proves core is interface-independent (01). |
| Database engine | SQLite via stdlib `sqlite3` | Brief lists SQLite; zero setup; single file survives restarts (P0 persistence checks). |
| ORM | **None** | Brief: storage only keeps data, graph work is not done through DB queries. Raw SQL with parameters keeps the DB layer ~100 lines the team can explain. |
| Core data structures | stdlib only: `dict`, `set`, `collections.deque`, `heapq`, own `Trie` class | Each feature must sit on a justified data structure (03). |
| Password hashing | `hashlib.pbkdf2_hmac` (SHA-256), per-user 16-byte salt, 600,000 iterations, `hmac.compare_digest` | Brief suggests hashlib; PBKDF2 is in the stdlib so no extra dependency (P0-1). |
| Frontend language | Jinja + CSS, no JavaScript required | The matrix's strict-TypeScript rule is for JS front ends; no JS means it does not apply. Optional later: small inline JS for type-ahead calling `/search?q=`. |
| Styling | Hand-written CSS (single `static/style.css`) | No framework to learn; AI can generate it. |
| Tests / types | pytest, mypy | Core is pure, so tests need no mocks (Step 7). |

Matrix deviations recorded: React+Vite, FastAPI, SQLModel, PostgreSQL, Tailwind were all rejected (see Decisions log); the user's brief takes precedence over matrix defaults.

## Layering

```
Interface (web/ Flask routes + templates, cli.py)
        ↓ calls
Service (service/app_service.py: validate → persist → mutate memory, under one lock)
        ↓ calls                          ↓ calls
Core engine (core/, pure)         Storage (storage/, sqlite3)
```

Rules (arrows never point backwards):
- `core/` imports only the standard library and other `core/` modules. It never imports `flask`, `sqlite3`, `os.environ`, `time`, `random` or `storage/`. Enforced by `tests/test_purity.py` (parses imports with `ast`).
- `storage/` knows rows, not graph logic; it returns plain records.
- `service/` is the only place that touches both. Every mutation follows: (1) check rules against memory using core functions, (2) write to SQLite inside one transaction, (3) only then apply the change to memory. If step 2 fails, memory is unchanged. At startup `AppService.load()` reads all tables and rebuilds the graph, queues, post lists, indexes and trie.
- Interfaces never call `core/` mutation functions directly; they call the service. Read-only core calls (e.g. `shortest_path`) are fine through the service.
- One `threading.RLock` guards the service so concurrent requests cannot corrupt the in-memory state.

## Data flow & trust boundaries

```mermaid
flowchart LR
    B[Browser / Console] -->|HTTP form POST, cookie| W[Flask routes]
    W -->|plain args| S[AppService + RLock]
    S -->|pure calls| C[core engine: graph, BFS, heap, trie]
    S -->|parameterised SQL| D[(SQLite file)]
    D -->|load all at startup| S
    subgraph Trust boundary: untrusted input
      B
    end
    subgraph Process memory: source of truth for computation
      S
      C
    end
```

Trust boundary is between the browser and Flask. Everything arriving from it is validated by `core/validation.py` before use.

## Security & masking

- No third parties, no PII leaves the machine; masking is not needed.
- Passwords: never stored or logged in plain text; failed login returns one generic message (no "unknown user" vs "wrong password" difference).
- Sessions: Flask signed cookie holding `user_id`; `SECRET_KEY` from environment; `SESSION_COOKIE_HTTPONLY=True`, `SameSite=Lax`.
- All state changes are `POST` only. CSRF token per session checked in a `before_request` hook (about 15 lines); optional if time is short, `SameSite=Lax` already blocks most cross-site POSTs.
- XSS: Jinja autoescape stays on; no `|safe` on user content.
- SQL injection: parameterised queries only (`?` placeholders), never string formatting.
- Authorisation: every route derives the acting user from the session, never from a form field; delete-post checks ownership in the core.
- Errors: domain errors map to flash messages; unexpected errors show a generic page, no stack trace (`FLASK_DEBUG=0` outside development).
- Run as **one process only** (in-memory state is per process): `use_reloader=False`, no multi-worker server.

## Folder structure

```
chanakya-connect/
├── README.md                  # run instructions, design summary
├── requirements.txt           # runtime pins
├── requirements-dev.txt       # test/type pins
├── .env.example
├── .gitignore                 # data/, .env, __pycache__/
├── docs/pipeline/             # 01..04, STATUS.md (and later 07-verification.md)
├── core/                      # PURE engine (Step 5B)
│   ├── __init__.py
│   ├── errors.py              # domain error types
│   ├── models.py              # frozen dataclasses: User, Post, Request, Suggestion
│   ├── validation.py
│   ├── security.py            # hash_password, verify_password
│   ├── graph.py               # SocialGraph: adjacency sets, request queues, state machine
│   ├── traversal.py           # shortest_path, degree, suggest_people
│   ├── feed.py                # PostStore, build_feed (heap merge)
│   ├── trie.py                # Trie, index_user, search_users
│   └── invariants.py          # check_invariants
├── storage/                   # SQLite only (Step 5A, no ORM)
│   ├── schema.sql
│   ├── db.py                  # connect(), init_schema(), PRAGMA foreign_keys=ON
│   └── repository.py          # load_all(), insert_user(), insert_connection(), ...
├── service/
│   └── app_service.py         # orchestration + lock + now_ms() + os.urandom salts
├── config.py                  # reads env vars (outside core)
├── web/                       # Flask interface (Steps 5D/6, AI-assisted allowed)
│   ├── app.py                 # app factory, error handlers, CSRF hook
│   ├── routes.py              # auth, profile, connections, posts, search
│   ├── templates/             # base.html, feed.html, profile.html, network.html, search.html, ...
│   └── static/style.css
├── cli.py                     # console menu over AppService
├── scripts/
│   ├── seed_demo.py           # demo users/connections/posts
│   ├── bench.py               # differentiator: timing table
│   └── check_restart.py       # differentiator: restart equivalence
├── tests/
│   ├── test_security.py  test_graph.py  test_traversal.py
│   ├── test_feed.py      test_trie.py   test_invariants.py
│   ├── test_service_persistence.py      test_purity.py
└── data/                      # app.db lives here (git-ignored)
```

## Environment variables (see `.env.example`)

`SECRET_KEY`, `DATABASE_PATH`, `PBKDF2_ITERATIONS`, `HOST`, `PORT`, `FLASK_DEBUG`, `SEED_DEMO`. Read only in `config.py`; tests override them (lower PBKDF2 iterations for speed).

## Pinned dependencies (looked up from PyPI on 2026-11-25)

Runtime (`requirements.txt`):
- `Flask==3.1.3`
- `Werkzeug==3.1.9` (Flask's server/WSGI layer, pinned for reproducibility)
- `python-dotenv==1.2.4` (lets Flask load `.env`)

Dev (`requirements-dev.txt`, includes runtime):
- `pytest==9.2.0`
- `mypy==2.4.1`

Everything else (graph, heap, trie, hashing, SQLite, threading) is the Python standard library. Formatter/linter intentionally omitted to keep the toolchain minimal.

## Decisions log

- **Flask + Jinja instead of React/FastAPI:** the brief accepts Flask, there is no second language or build chain, and AI help stays confined to the UI as the brief allows. Rejected: React (needs a REST layer + TypeScript tooling for no marks).
- **Raw `sqlite3`, no ORM:** brief says storage only keeps data and graph work stays in memory; an ORM's relationship loading would blur that. Rejected: SQLModel (matrix default).
- **SQLite instead of PostgreSQL:** single local demo, zero setup, restart test is one file. Rejected: PostgreSQL (server to install for no benefit).
- **Write-through persistence, load-all at startup:** simplest model that satisfies "survives restart" and makes memory the computation source. Rejected: lazy loading (would put DB queries on the computation path).
- **Adjacency lists as `dict[int, set[int]]`:** O(1) edge test/removal and fast intersection. Rejected: `list[int]` (O(d) duplicate check and removal).
- **Pending requests as per-receiver `deque` + sender index:** FIFO inbox as the brief suggests; O(1) duplicate detection via the index.
- **Crossing requests auto-accept:** if A has a pending request to B and B sends one to A, both clearly want to connect, so the edge is created. Rejected: raising an error (confusing for users). *Confirm with the team.*
- **Feed excludes own posts:** brief says "posts from your connections". Own posts live on "My posts". *Easy to flip: add own id to the merge sources.*
- **Jaccard, not Katz, for suggestions:** fully explainable by hand and computed in one 2-hop pass. Katz stays an optional extension.
- **Removed requests are deleted, not archived:** no history requirement in the brief; fewer states to explain.
- **PBKDF2-SHA256 over bcrypt/argon2:** stdlib only, matches the brief's hashlib suggestion; iterations stored per user so they can be raised.
- **Single process + RLock:** in-memory state cannot be shared across worker processes; the lock makes request handling safe within one process.

---

## Revision 1 (2026-11-26): React front end, FastAPI API

Requested change: the front end is React and updates dynamically. The brief allows this ("If you use React, expose the core through a small REST API in Flask or FastAPI"). The Flask + Jinja reasons no longer apply, so these rows **supersede** the stack table above. Everything else (layering rule, core purity, SQLite write-through, hashing, single process + lock, folder layout for `core/ storage/ service/`) is unchanged.

| Dimension | Was | Now | Why |
|---|---|---|---|
| API | Flask routes + Jinja | **FastAPI 0.165 + Pydantic 2.14 + uvicorn 0.54** | Pydantic schemas give validation and a machine-readable contract (`docs/openapi.json`) that the React types are generated from; error envelope and DI are first-class |
| Sessions | Flask signed cookie | Starlette `SessionMiddleware` (itsdangerous 2.2) signed, HttpOnly, SameSite=Lax cookie | same idea, same trust model |
| CSRF | token hook (optional) | JSON-only mutations + SameSite=Lax + CORS allow-list (one origin) | a cross-site page cannot send a credentialed JSON request without a CORS preflight that this server refuses |
| Front end | Jinja, no JS | **React 19.1 + TypeScript 5.9 (strict) + Vite 8 + Tailwind 4 + React Router 7 + lucide-react** | as requested; matrix default |
| Data fetching | n/a | hand-written `useQuery`/`useMutation` (no TanStack Query) | small, explainable; adds polling, tab-focus refetch and key-prefix invalidation |
| Dynamic updates | n/a | polling (15-30 s, only while the tab is visible, exponential back-off on failure) + immediate refetch after every change + as-you-type search | simplest mechanism that needs no extra server code; SSE/WebSocket rejected as over-engineering for a class demo |
| Frontend tests | n/a | Vitest + Testing Library + jsdom | |
| Production | n/a | `npm run build`, then FastAPI serves `frontend/dist` at `/` (one process, one command) | |

Pinned (looked up 2026-11-26, each at least 14 days old): React 19.1.10, react-router-dom 7.18.5, Vite 8.3.8, @vitejs/plugin-react 6.3.0, Tailwind 4.3.5, lucide-react 1.72.0, **TypeScript 5.9.3** (TypeScript 7.0.2 exists but `openapi-typescript` 7.13 supports only 5.x), Vitest 5.1.0, Testing Library react 16.3.3 / dom 10.4.2 / jest-dom 7.0.1 / user-event 14.6.9, jsdom 31.0.0, openapi-typescript 7.13.0, fonts @fontsource-variable/bricolage-grotesque 5.3.0 and @fontsource/ibm-plex-sans 5.3.0 (self-hosted, so the app works offline).
Python: fastapi 0.165.0, starlette 1.10.0, pydantic 2.14.4, uvicorn 0.54.0, itsdangerous 2.2.0, python-dotenv 1.2.4 (dev: pytest 9.2.0, mypy 2.4.1, httpx 0.28.1). Flask and Werkzeug are no longer used.

New env vars: `FRONTEND_ORIGIN` (CORS allow-list), `FRONTEND_DIST`. Renamed: `FLASK_DEBUG` is now `APP_DEBUG`. Default port is now 8000.
