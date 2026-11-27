# 01 Problem & Guardrails

Source: *Mini-Project, Data Structures and Algorithms*, Chanakya University School of Engineering, III Sem B.Tech 2026-27 (due 27-11-2026, 100 marks: Core engine & DSA 30, Implementation 20, Report 10, Understanding & Viva 40).

Working app name (free to change): **Chanakya Connect**

## Problem

Chanakya University students need a place to share projects and technical ideas and to find and connect with peers, because their network is informal and hard to navigate, so the app lets them build a connection graph, read a feed from their connections, search for people and get "people you may know" suggestions, producing a working campus network whose graph computations run on in-memory data structures.

## Personas & deployment

- **Student (primary):** B.Tech student with basic web skills. Opens the app to post a project idea, check the feed, accept requests, look someone up or see how they are linked to a person.
- **Evaluator (secondary, drives design):** Faculty examiner who runs the app locally, restarts it to check persistence, and asks in the viva why each data structure was chosen and what its complexity is. Anything not explainable is a liability.
- **Deployment:** Desktop browser against a single local Flask process on one machine (offline, no cloud). A console menu over the same core engine is the guaranteed minimum interface.

## Deterministic vs model

There is no language model in this product. Every capability is deterministic code, and ranking ("people you may know") is a deterministic heuristic with a fixed tie-break, so the same data always gives the same output.

| Capability | Owner (code / model) | Fallback if model fails |
|---|---|---|
| Password hashing and verification | code (hashlib PBKDF2) | n/a |
| Input validation (username, profile, post body) | code | n/a |
| Connection lifecycle (send/accept/reject/cancel/remove) | code (adjacency lists + queues) | n/a |
| Mutual connections | code (set intersection) | n/a |
| Degree of connection and shortest chain | code (BFS) | n/a |
| People you may know | code (2-hop candidates + Jaccard) | n/a (heuristic is already deterministic) |
| Home feed ordering | code (heap k-way merge) | n/a |
| Prefix search and suggestions | code (trie) | n/a |
| Persistence and restart recovery | code (SQLite write-through, load at startup) | n/a |

## Hard limits

- [hard] All graph computations (suggestions, degrees, paths, feed, search) run in Python on in-memory structures. The database only stores and reloads data.
- [hard] Network model: each user is a node; an accepted connection is an undirected edge; a pending request is a directed edge sender→receiver until accepted or rejected. No self edges, no multiple edges.
- [hard] Network stored using adjacency lists.
- [hard] Passwords stored only as salted hashes, never plain text.
- [hard] Data survives an app restart.
- [hard] Core engine (data structures and algorithms) is separate from the interface; the same functions serve console and web.
- [hard] Every team member can explain every line they submit; comments in code; brief design description; report on the standard template; one report per team plus GitHub repo link.
- [hard] Submission date 27-11-2026 (two days from drafting). Scope must be buildable in that time.
- [hard] AI tools are permitted "for the user interface" per the brief. Core engine code is written and understood by the team. *(Interpretation to confirm with the instructor.)*
- [soft] Standard library first; minimal third-party dependencies.
- [soft] Responsive enough for a demo with a few thousand synthetic users (all main operations should feel instant).
- [soft] Server-rendered pages, no JavaScript build step.

## Assumptions

- Team size is not yet known; work is split by module so each member owns explainable parts (evaluation is per student).
- One server process, one machine; concurrent requests are serialized by a lock.
- Usernames are case-insensitive and unique (stored lowercase).
- No email, password reset or account deletion in scope.
- "Remove an existing connection" is symmetric: either side can remove, and it deletes the single undirected edge.
