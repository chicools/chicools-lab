# AGENTS.md — software-engineering

- **repo_id:** `software-engineering`
- **Backend URL:** `http://127.0.0.1:8088`
- **Ontology:** `ontology.md` in this folder (agent root, outside `wiki/`)

## Session start

Call once at the start of every session:

```sh
curl "http://127.0.0.1:8088/raw/status?repo_id=software-engineering"
```

## Rules

- Always pass `repo_id=software-engineering` to the backend. Never mix repos.
- The backend is the source of truth for search, ingest, lint, ontology, and review. Do not traverse `wiki/` by hand to answer knowledge questions.
- **Never read another agent's folder.** Nothing under `agents/language/` (or any other agent) is in scope for this agent.
- `wiki/` is the Obsidian vault root: flat, no subfolders, every file a node. Links are adjacent nodes, tags are hubs, there is no hub file type.
- `ontology.md` is config, not knowledge — it lives outside `wiki/`.
- `reviews/dashboard.md` is generated from `reviews/state.json`. Never edit it by hand.
- No learning state (`confidence`, `last_reviewed`, …) belongs in note frontmatter; it lives in `reviews/state.json`.
