# Chanakya Connect

A campus networking and project-sharing web application for **Chanakya University** students, built with an in-memory **Data Structures & Algorithms (DSA)** core engine, a **FastAPI** backend, SQLite persistence, and a **React + TypeScript** frontend.

---

## Key Features (Core P0 Scope)

* **Accounts & Profiles**
  * Sign up with a unique username and password, log in, log out, and view/update student profiles (name, programme, year, bio, skills).
  * Passwords are hashed before storage using Python's `hashlib`—never stored in plain text.
* **Graph Connections & Discovery**
  * Model users as vertices $V$, accepted connections as undirected edges $E$, and pending connection requests as directed edges (no self-loops or duplicate edges).
  * Send, accept, reject, and cancel connection requests; remove existing connections; inspect mutual connections.
  * Compute connection degree (1st, 2nd, 3rd+) and a shortest connection chain via Breadth-First Search (BFS).
  * Rank "People You May Know" suggestions in memory using graph neighborhood similarity.
* **Posts & Home Feed**
  * Create, view, and delete project/technical text posts.
  * Build a reverse-chronological home feed of posts from connections using in-memory data structures.
* **Prefix Search**
  * Live search for users by name or username as you type using a Trie.
* **Persistence & Layered Architecture**
  * Data persists across restarts via SQLite (`storage/schema.sql`, `storage/repository.py`).
  * Storage acts strictly as a persistence layer; all graph traversals, suggestions, search, and feed logic execute in memory inside `core/`.

---

## Project Structure

```text
chanakya-connect/
├── core/                 # Pure in-memory DSA engine (graph, traversal, trie, feed, invariants, security)
├── service/              # Application orchestration & demo seeding (app_service.py, demo_data.py)
├── storage/              # SQLite connection & repository layer (schema.sql, db.py, repository.py)
├── web/                  # FastAPI routers, schemas, dependencies, error handlers, and serializers
├── frontend/             # React + TypeScript + Vite client & Vitest test suite
├── tests/                # Pytest suite covering core DSA, purity, invariants, API, and persistence
├── scripts/              # Utility scripts (e.g., OpenAPI export)
├── config.py             # Application configuration
└── run.py                # Backend entry point
```

---

## Data Structures & Complexity Summary

| Module / Feature | Data Structure / Algorithm | Complexity & Notes |
| :--- | :--- | :--- |
| Social Graph (`core/graph.py`, `core/invariants.py`) | Adjacency List + Set/Dict Lookups | $O(1)$ average edge checks; undirected accepted edges, directed pending edges, no self/parallel edges |
| Degrees, Shortest Path & Suggestions (`core/traversal.py`) | Breadth-First Search (BFS) + Similarity Scoring | $O(V + E)$ traversal for shortest chain/degree; ranks non-connected candidates via neighborhood overlap |
| Prefix Search (`core/trie.py`) | Prefix Tree (Trie) | $O(L)$ insertion and prefix lookup for query length $L$; supports live type-ahead search |
| Connection Feed (`core/feed.py`) | Heap / Ordered Merge | $O(N \log K)$ or $O(N \log N)$ in-memory chronological merge of posts from connected users |
| Auth Hashing (`core/security.py`) | Cryptographic Hash (`hashlib`) | Salted password hashing prior to repository persistence |

---

## Getting Started

### Prerequisites

* Python 3.10+ and `pip`
* Node.js (`npm`) for the frontend

### 1. Backend Setup & Run

```bash
cd chanakya-connect
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

### 2. Frontend Setup & Run

```bash
cd chanakya-connect/frontend
cp .env.example .env
npm install
npm run dev
```

### 3. Running Tests & Type Checks

```bash
# From project root (with virtual environment active)
pytest
mypy core service storage web

# Frontend tests
cd frontend
npm test
```

### Resetting Local Storage / Database

To clear local SQLite data and start fresh:

```bash
# Stop running servers first, then from the project root:
rm -f *.db *.db-wal *.db-shm data/*.db data/*.db-wal data/*.db-shm
python run.py
```

*(Note: Check `config.py` and `.env` if auto-seeding of demo accounts is enabled on startup.)*

---

## GitHub Contribution Workflow

Teams of up to 4 members can collaborate using feature branches and pull requests:

1. **Sync `main` before starting work:**
   ```bash
   git checkout main
   git pull origin main
   ```
2. **Create a scoped feature/fix branch:**
   ```bash
   git checkout -b feat/<short-description>
   ```
   Suggested ownership areas for clean parallel work:
   * **DSA Core & Tests (`core/`, `tests/`):** Graph/traversal/trie/feed logic, complexity docstrings, and unit/invariant tests.
   * **API & Persistence (`web/`, `service/`, `storage/`):** FastAPI endpoints, Pydantic schemas, and SQLite repository queries.
   * **Frontend UI (`frontend/src/`):** Pages, reusable components, API hooks, and Vitest suites.
3. **Keep `core/` pure:** Do not import `storage` or `web` modules inside `core/`; verify with `pytest tests/test_purity.py`.
4. **Protect secrets and local DB artifacts:** Never commit `.env` or local `.db` files; rely on `.env.example` and `.gitignore`.
5. **Open a Pull Request:** Run `pytest`, `mypy`, and `npm test` before pushing, and ensure every contributor can explain the code they submit during individual evaluation and viva.

---

## Academic Context

* **Course:** Data Structures and Algorithms (III Semester, B.Tech., 2026–27)
* **Institution:** School of Engineering, Chanakya University, Bangalore
* **Submission Guidelines:** Per course rules, AI tools may assist with development/UI, and each team member is individually accountable for explaining the architecture, data structures, and implementation during viva evaluation.
