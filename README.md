# chicools-lab

Personal agents monorepo — one backend, many small agents, each with its own private knowledge vault.

## What chicools-lab is

`chicools` is named after **Chi**, my daughter. *Cool* is the vibe. This repo is a fresh start for the solo AI era: instead of one giant assistant that knows a little about everything, chicools-lab is a lab of focused personal agents, each owning one domain, one vault, and one `repo_id`, all served by a single local backend.

Each agent under `agents/` is isolated:

- `agents/<id>/wiki/` — the Obsidian vault root. Flat, no subfolders. Every file is a node; links are adjacent nodes, tags are hubs.
- `agents/<id>/ontology.md` — config at the agent root, outside the vault. It defines domains, node types, relations, and synonyms for that agent.
- `agents/<id>/raw/` — unprocessed drops (private, gitignored, local only).
- `agents/<id>/reviews/` — spaced review state (private, gitignored, local only).
- `agents/<id>/AGENTS.md` — how an agent session should behave.

The backend in `backend/` is the single source of truth for retrieval, ingestion, lint, and review scheduling. Agents do not read each other's vaults. No coordinator in MVP, open agents/<id>/ directly as workspace and follow its AGENTS.md

## How to run the backend

```sh
cp backend/.env.example backend/.env   # then set JEV_API_KEY in backend/.env
cd backend && ./run.sh
```

Or directly:

```sh
cd backend && python server.py
```

The server listens on `http://127.0.0.1:8088` only (never `0.0.0.0`). `JEV_API_KEY` is read from the environment or from `backend/.env`; it is never stored in `config.yml`. `config.yml` holds only `host`, `port`, and the `repos` mapping from `repo_id` to agent directory.

Health check:

```sh
curl "http://127.0.0.1:8088/raw/status?repo_id=software-engineering"
```

## How to start an agent

1. Start the backend (above).
2. Open the agent folder, e.g. `agents/software-engineering/`, as your workspace and read its `AGENTS.md`.
3. At the start of the session, call `GET /raw/status?repo_id=<id>` once to see what is unprocessed.
4. Use the backend for every knowledge question:

   ```sh
   curl -X POST http://127.0.0.1:8088/search \
     -H 'Content-Type: application/json' \
     -d '{"repo_id": "software-engineering", "query": "rate limiting"}'
   ```

   Always pass `repo_id`. Repos are never mixed.

## How to add knowledge

1. Drop the source file into `agents/<id>/raw/` (any dummy filename is fine — it is ignored).
2. Ingest it:

   ```sh
   curl -X POST http://127.0.0.1:8088/ingest \
     -H 'Content-Type: application/json' \
     -d '{"repo_id": "software-engineering", "raw_filename": "drop.pdf"}'
   ```

   On success the raw file is moved to `raw/processed/`, `raw/processed.json` records `hash → raw_filename, hash, processed_date, output_note, status`, and the output note name comes from the topic slug extracted from the content — never from the dummy filename.
3. The new note lands flat in `agents/<id>/wiki/`, follows the ontology (node types, relations, tags), and links to its neighbours.
4. Lint before committing:

   ```sh
   curl -X POST http://127.0.0.1:8088/lint \
     -H 'Content-Type: application/json' \
     -d '{"repo_id": "software-engineering"}'
   ```

`wiki/` is committed. `raw/` and `reviews/` are gitignored and stay local.

## How to review

Review is problem-first, name-blind, learning by doing: you get a problem, not the name of the note, and you learn by solving it.

```sh
curl "http://127.0.0.1:8088/review/next?repo_id=software-engineering"
```

State lives in `agents/<id>/reviews/state.json` with `confidence`, `last_reviewed`, `review_after`, `reviews_count`, and `last_gaps` per note. `review_after` is a soft earliest date — not a deadline; reviewing earlier or later is fine. `reviews/dashboard.md` is generated from `state.json` by the backend — never edit it by hand.

## Layout

```
chicools-lab/
  README.md  CHANGELOG.md  .gitignore
  backend/          # HTTP server on 127.0.0.1:8088, JEV retrieval, review engine
  agents/
    software-engineering/
    language/
  docs/
```

See [docs/architecture.md](docs/architecture.md) for the full architecture.
