# Use case: search documents

Goal: answer a question from one agent's vault via JEV retrieval.

## Steps

1. Search with an explicit `repo_id`:

   ```sh
   curl -X POST http://127.0.0.1:8088/search \
     -H 'Content-Type: application/json' \
     -d '{"repo_id": "software-engineering", "query": "how does rate limiting protect the gateway?"}'
   ```

2. Retrieval runs as follows (`backend/jev.py`):
   - **Round 1:** options are the domains from `wiki/index.md`.
   - Beam search over adjacent nodes (links): beam width 2, `min_prob_to_keep` 0.15, `margin_to_keep_both` 0.15, up to 3 hops, at most 5 notes.

3. Two outcomes:
   - **`status: ok`** — `candidates` holds up to 5 notes with probabilities. Answer from these notes.
   - **`status: gap`** — the top probability was low, close to random, and barely ahead of the runner-up. `candidates` is empty and `best_match` names the closest note. The frontend asks the user whether they want an internet search. The backend does not search the internet automatically — do not silently widen the search.

## Notes

- One `repo_id` per request; results from other repos are never mixed in.
- To review what you found, use `GET /review/next?repo_id=...` (problem-first, name-blind).
