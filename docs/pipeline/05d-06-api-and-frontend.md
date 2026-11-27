# 5D / 6A / 6B / 6C: API, client, shell and pages

## API contract (5D). Exported to `docs/openapi.json` by `python scripts/export_openapi.py`

All paths are under `/api`. Every error uses one envelope: `{"error": {"code", "message", "details": [{"field","message"}]}}`.
The acting user always comes from the signed session cookie, never from a request field.

| Feature | Method and path | Success | Domain errors (status, code) |
|---|---|---|---|
| P0-1 | POST `/auth/signup` | 201 User, logs in | 409 duplicate_username, 422 invalid_username / weak_password / invalid_profile / validation_error |
| P0-1 | POST `/auth/login` | 200 User | 401 auth_failed (same message for unknown user and wrong password) |
| P0-1 | POST `/auth/logout` | 204 | |
| P0-1 | GET `/auth/me` | 200 User | 401 not_authenticated |
| P0-1 | GET `/users/{id}` | 200 ProfileView (user, relation to you, connection_count) | 404 unknown_user |
| P0-1 | PUT `/users/me` | 200 User | 422 invalid_profile |
| P0-5 | GET `/search?q=&limit=` (limit 1-20) | 200 SearchHit[] (user + relation) | |
| P0-2 | GET `/connections`, GET `/connections/mutual/{id}` | 200 UserSummary[] | 404 unknown_user |
| P0-2 | DELETE `/connections/{id}` | 204 | 404 not_connected |
| P0-2 | GET `/requests/incoming` (oldest first), GET `/requests/outgoing` | 200 | |
| P0-2 | POST `/requests` {receiver_id} | 201 {outcome: sent or auto_accepted, relation} | 400 self_connection, 409 duplicate_request / already_connected, 404 unknown_user |
| P0-2 | POST `/requests/{sender}/accept`, `/reject` | 200 {relation} | 404 no_pending_request |
| P0-2 | DELETE `/requests/{receiver}` (cancel) | 204 | 404 no_pending_request |
| P0-3 | GET `/network/path/{id}` | 200 {degree, label, chain} (degree null = not connected) | 404 unknown_user |
| P0-3 | GET `/network/suggestions?limit=` (1-30) | 200 Suggestion[] with jaccard, mutual_count, union_size, mutual[] | |
| P0-4 | POST `/posts` | 201 Post | 422 invalid_post |
| P0-4 | DELETE `/posts/{id}` | 204 | 403 not_post_author, 404 unknown_post |
| P0-4 | GET `/posts/mine`, GET `/feed?limit=&before_ts=&before_id=` (limit 1-50) | 200 / FeedPage {posts, next_cursor} | 422 invalid_cursor |
| meta | GET `/health` | 200 {status: ok} | |

Other: 422 validation_error (shape problems, with per-field details), 404 not_found (unknown route), 500 internal_error (no details leaked).
Routers import only `web.*`, never `core`, `storage` or `sqlite3` (checked by grep); each handler calls exactly one service method.

## Frontend structure (6A/6B)

`frontend/src`: `types/` (generated + aliases), `lib/api.ts` (the only `fetch`; ApiError / NetworkError / timeout / abort), `hooks/useApi.ts` (useQuery, useMutation, invalidate), `hooks/useFeed.ts` (live feed merge), `hooks/useAuth.tsx`, `components/` (shell, state primitives, error boundary, status banner, search box, feature components), `components/ui/` (Button, Field, Alert, Avatar, Badge), `pages/`.
Regenerate types after any API change: `python scripts/export_openapi.py` then `cd frontend && npm run gen:types`.

## Page inventory (6C)

| P0 feature | Route | Page | API used |
|---|---|---|---|
| P0-1 Accounts | `/login`, `/signup` | AuthPage | signup, login, logout, me |
| P0-1 Profiles | `/u/:id`, `/me` | ProfilePage (view, edit own) | getProfile, updateProfile |
| P0-2 Connections | `/network` | NetworkPage (Connections, Requests) plus buttons on profiles, search results, suggestions | listConnections, incoming/outgoingRequests, send/accept/reject/cancelRequest, removeConnection, listMutual |
| P0-3 Intelligence | `/u/:id` (chain), `/discover` (suggestions) | ProfilePage, DiscoverPage | getPath, getSuggestions |
| P0-4 Posts and feed | `/` | FeedPage (composer, Home feed, My posts) | createPost, deletePost, myPosts, getFeed |
| P0-5 Search | header box, `/search?q=` | SearchBox, SearchPage | search |
| Differentiator: explainable ranking | `/discover` and the feed side rail | SuggestionCard, "How is this ranked?" | getSuggestions |

## What updates by itself

| Thing | How |
|---|---|
| Pending-request badge in the header | polled every 15 s |
| Home feed | first page polled every 20 s; older pages kept without gaps; deleted posts and removed connections disappear (`mergeFirstPage`, unit-tested) |
| Connections, requests, profile, path, suggestions | polled 15-30 s |
| Search suggestions | as you type (200 ms debounce, previous request cancelled) |
| After Connect / Accept / Decline / Cancel / Remove | button state changes from the server reply at once, then every dependent list refetches |
| Tab regains focus | all visible queries refetch |
| Server down or browser offline | banner appears; polling backs off; pages keep showing the last data |

## Verification

| Check | Result |
|---|---|
| Python: pytest | 65 passed |
| Python: mypy --strict (core, storage, service, web, config, run) | clean |
| core purity script and import-scan test | pass |
| Frontend: `tsc --noEmit` (strict, noUncheckedIndexedAccess) | clean |
| Frontend: Vitest | 55 passed (API client, hooks, forms, feed merge, pages) |
| `npm run build` | OK, 276 KB JS (87 KB gzip) |
| One process serving UI + API over HTTP: `/`, deep link `/network`, assets, fonts, JSON 404 on `/api/nope`, no path traversal, login, search, send request, path, feed, **restart then the request is still there** | pass |
| Real browser walkthrough of the acceptance checks | **not done** (no browser in the build environment): page behaviour is covered by component tests with a mocked server; do one manual pass with `SEED_DEMO=1` before the demo |
