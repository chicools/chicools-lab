# AGENTS.md — coordinator

This is the root coordinator for chicools-lab. It routes work across agents; it is not itself a knowledge agent.

## Rules

- **Never read `agents/*/wiki/` as knowledge.** Vault files are node storage, not a source you browse directly. If you need knowledge, ask the backend.
- **The backend is the source of truth.** All retrieval, ingestion, lint, and review state go through the backend at `http://127.0.0.1:8088`. Do not reimplement JEV, graph traversal, or review scheduling in the agent.
- **Never mix repos.** Every backend request includes a `repo_id` (e.g. `software-engineering`, `language`). One session works in one repo at a time.
- **Do not read another agent's folder.** When you work as an agent, stay inside that agent's directory. The coordinator may list agents, but must not read across `agents/*/wiki/`, `agents/*/raw/`, or `agents/*/reviews/` to answer a knowledge question.
- **No hub file type.** Every file in a vault is a node. Links are adjacent nodes; tags are hubs.
- **No real secrets.** `JEV_API_KEY` comes from the environment or `backend/.env`, never from `config.yml`, never committed.

## Agents

| repo_id | path | domain |
|---|---|---|
| `software-engineering` | `agents/software-engineering/` | security, backend, web, architecture |
| `language` | `agents/language/` | language learning |

To work as an agent, open that agent's folder and follow its `AGENTS.md`.
