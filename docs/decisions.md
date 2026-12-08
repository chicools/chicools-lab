# Decisions

## 1. Flat vault, ontology outside

`wiki/` is the Obsidian vault root and stays flat — no subfolders, no deep tree. `ontology.md` sits at the agent root, outside the vault, because it is config, not knowledge. `wiki/index.md` stays inside as the root node.

## 2. Links are edges, tags are hubs

There is no hub file type. Every file is a node; `[[links]]` connect adjacent nodes and tags act as hubs. This keeps the graph uniform for `backend/graph.py` and for JEV traversal.

## 3. Private raw + reviews, committed wiki

`agents/*/raw/` and `agents/*/reviews/` are gitignored and local only. `wiki/` is committed. Ingestion crosses the boundary once, via the backend; review state never enters note frontmatter.

## 4. Backend is the single source of truth

Agents never read a vault (their own or another's) as knowledge, and the root coordinator never reads `agents/*/wiki/` at all. All reads go through the backend with an explicit `repo_id`; repos are never mixed (`backend/tests/test_isolation.py`).

## 5. Local-only server, env-only secrets

The backend binds `127.0.0.1:8088`, never `0.0.0.0`. `JEV_API_KEY` comes from the environment or `backend/.env`; `config.yml` only carries `host`, `port`, and the `repos` mapping.

## 6. Gaps are answered, not papered over

When JEV's top probability is low, close to random, and barely ahead, the backend returns `status: gap` with `best_match` instead of weak candidates. The frontend asks the user about internet search; the backend never auto-searches.
