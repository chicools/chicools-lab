# Decisions

## 1. Flat vault, ontology outside

`wiki/` is the Obsidian vault root and stays flat — no subfolders, no deep tree. `ontology.md` sits at the agent root, outside the vault, because it is config, not knowledge. `wiki/index.md` stays inside as the root node.

## 2. Links are edges, tags are hubs

There is no hub file type. Every file is a node; `[[links]]` connect adjacent nodes and tags act as hubs. This keeps the graph uniform for `backend/graph.py` and for JEV traversal.

## 3. Private raw + reviews, committed wiki

`agents/*/raw/` and `agents/*/reviews/` are gitignored and local only. `wiki/` is committed. Ingestion crosses the boundary once, via the backend; review state never enters note frontmatter.

## 4. Backend is the single source of truth

Agents never read a vault (their own or another's) as knowledge. All reads go through the backend with an explicit `repo_id`; repos are never mixed (`backend/tests/test_isolation.py`).

## 5. Local-only server, env-only secrets

The backend binds `127.0.0.1:8088`, never `0.0.0.0`. `JEV_API_KEY` comes from the environment or `backend/.env`; `config.yml` only carries `host`, `port`, and the `repos` mapping.

## 6. Gaps are answered, not papered over

When JEV's top probability is low, close to random, and barely ahead, the backend returns `status: gap` with `best_match` instead of weak candidates. The frontend asks the user about internet search; the backend never auto-searches.

## 7. No coordinator in MVP — idea, not a task

The MVP has only two agents — `software-engineering` and `language` — and the user knows which one they want, so manual routing is fine. A coordinator agent was drafted at the repo root, but it is removed for now and this decision records why.

The draft tried to wear two hats at once: router and knowledge agent. It claimed to route work and "not itself be a knowledge agent", yet also told the user to ask the backend when they need knowledge. That contradiction was never resolved, and the design was never refined: we have not decided how routing would work in Muse (subagents?) versus Meta AI chat (a single session switching hats?), whether a coordinator may call the backend for knowledge or only after switching, how to pick a `repo_id` for an ambiguous query, how to combine multi-domain work without mixing repos in one request, or how isolation would be enforced if one component could call any repo. Those questions need investigation from the user before anything is built.

So the coordinator is an idea for now, not a task. Ideas that need refinement live in GitHub Discussions — our backlog for features that need the user's input first. Issues are the backlog for features that are ready to build. A Discussion is not an Issue, and this one should not be converted until the open questions are settled.

Nothing in the MVP depends on a coordinator for safety: each agent's `AGENTS.md` already forbids reading another agent's folder and requires exactly one `repo_id`, and the backend accepts only one repo per request. Isolation holds without a router.

Coordinator future design: separate agent in agents/coordinator/, no wiki, only routing + meta. To be decided after investigation in Discussion.
