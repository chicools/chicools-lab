# Architecture

## Layout

```
chicools-lab/
  README.md  CHANGELOG.md  .gitignore
  backend/    server.py  jev.py  graph.py  review.py  config.yml  tests/
  agents/
    software-engineering/   AGENTS.md  ontology.md  wiki/  raw/  reviews/
    language/               AGENTS.md  ontology.md  wiki/  raw/  reviews/
  docs/       README.md  architecture.md  decisions.md  use-cases/
```

## Vault model

- `wiki/` is the Obsidian vault root: **flat, no subfolders**. Every file is a node.
- **Links are adjacent nodes** (`[[wikilinks]]`). **Tags are hubs.** There is no hub file type.
- `ontology.md` is **outside** `wiki/`, at the agent root. It is config, not knowledge: domains, node types, relations, synonyms.
- `index.md` is **inside** `wiki/`: the root node listing domains. JEV Round 1 reads its options from here.
- `wiki/` is committed. `raw/` and `reviews/` are gitignored — private, local only.

## Backend

Single HTTP server on `127.0.0.1:8088`, never `0.0.0.0` (`backend/server.py`). The backend is the source of truth; agents never read a vault as knowledge.

| Endpoint | Method | Purpose |
|---|---|---|
| `/search` | POST | JEV retrieval over one repo |
| `/review/next` | GET | Next problem-first, name-blind review item |
| `/ingest` | POST | Turn a `raw/` drop into a vault note |
| `/raw/status` | GET | Unprocessed vs processed raw files + ledger |
| `/lint` | POST | Vault lint (flatness, links, frontmatter) |
| `/ontology` | GET | Parsed `ontology.md` for a repo |

Every request includes `repo_id` (e.g. `software-engineering`, `language`). Repos are never mixed; isolation is tested in `backend/tests/test_isolation.py`.

`JEV_API_KEY` comes from the environment or `backend/.env`, never from `config.yml`. `config.yml` holds only `host`, `port`, and the `repos` mapping.

## JEV retrieval (`backend/jev.py`)

- Round 1 options come from the domains listed in `wiki/index.md`.
- Beam search over adjacent nodes with fixed constants: beam width **2**, `min_prob_to_keep` **0.15**, `margin_to_keep_both` **0.15**, `max_hops` **3**, `max_notes` **5**.
- **Gap rule:** if the top probability is low **and** close to random (uniform over the Round 1 options) **and** the margin over the runner-up is small, return `status: gap` with empty `candidates` plus `best_match`, and run no more hops. The frontend then asks the user whether they want an internet search. The backend never searches the internet automatically.

## Review (`backend/review.py`)

Problem-first, name-blind, learning by doing: the learner gets a problem, not the note's name. Per-note state in `reviews/state.json`:

`confidence`, `last_reviewed`, `review_after`, `reviews_count`, `last_gaps`

`review_after` is a soft earliest date, not a deadline. `reviews/dashboard.md` is generated from `state.json` by the backend — never edit it by hand. No learning state lives in note frontmatter.

## Raw lifecycle (`raw/processed.json`)

`raw/processed.json` maps `hash → {raw_filename, hash, processed_date, output_note, status}`. On successful ingest the raw file moves to `raw/processed/`. The incoming filename may be a dummy and is ignored for naming: the output note name is the topic slug extracted from the content.

## Agents

Per-agent only in MVP, no coordinator. Open `agents/<id>/` directly as the workspace. Per-agent `AGENTS.md` states `repo_id`, backend URL, ontology location, calls `GET /raw/status` once at session start, and forbids reading other agents' folders. A future coordinator, if built, would be a separate agent in `agents/coordinator/` with no wiki — see Decision 7 in [decisions.md](decisions.md).
