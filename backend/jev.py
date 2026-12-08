"""JEV retrieval.

TODO Future: This is local scorer stub, not real Jev API. See GitHub Issue [Future] Real Jev API integration.

Round 1 offers the domains from wiki/index.md as options. A beam search
then walks adjacent nodes (links) hop by hop. Constants are fixed by spec:

  beam width 2, min_prob_to_keep 0.15, margin_to_keep_both 0.15,
  max_hops 3, max_notes 5.

Gap rule: if the top probability is low AND close to random (uniform over
the Round 1 options) AND the margin over the runner-up is small, return
status "gap" with empty candidates plus best_match, and do not run more
hops. The frontend asks the user whether they want an internet search.
This module never searches the internet automatically.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from graph import Vault

BEAM_WIDTH = 2
MIN_PROB_TO_KEEP = 0.15
MARGIN_TO_KEEP_BOTH = 0.15
MAX_HOPS = 3
MAX_NOTES = 5

# "Low" top probability for the gap rule.
LOW_TOP_PROB = 0.35
# How close to the uniform-random probability counts as "close to random".
RANDOM_EPSILON = 0.10

_WORD_RE = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


def load_api_key(env_file) -> str | None:
    """JEV_API_KEY from the environment or backend/.env — never config.yml."""
    import os
    from pathlib import Path

    key = os.environ.get("JEV_API_KEY")
    if key:
        return key
    path = Path(env_file)
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line.startswith("JEV_API_KEY="):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                return value or None
    return None


def _score_nodes(vault: Vault, query: str) -> dict[str, float]:
    """Score every node against the query (term overlap; JEV pluggable)."""
    q = Counter(_tokens(query))
    synonyms = _synonyms(vault)
    for token in list(q):
        for alias in synonyms.get(token, []):
            q[alias] += q[token]
    corpus = vault.search_text()
    scores: dict[str, float] = {}
    for slug, text in corpus.items():
        doc = Counter(_tokens(text))
        overlap = sum(min(q[t], doc[t]) for t in q)
        # Title/alias hits weigh more than body hits.
        node = vault.get(slug)
        bonus = 0.0
        if node is not None:
            title_tokens = set(_tokens(node.title)) | set(_tokens(" ".join(node.aliases)))
            bonus = 2.0 * len(set(q) & title_tokens)
        scores[slug] = overlap + bonus
    return scores


def _synonyms(vault: Vault) -> dict[str, list[str]]:
    """Bidirectional synonym map from ontology.md, keyed by lowercase token."""
    from pathlib import Path

    from graph import parse_ontology

    raw = parse_ontology(Path(vault.ontology_path)).get("synonyms", {})
    out: dict[str, list[str]] = {}
    for left, right in raw.items():
        for a, b in ((left, right), (right, left)):
            key = " ".join(_tokens(a))
            val = " ".join(_tokens(b))
            if key and val:
                out.setdefault(key, []).append(val)
    return out


def _softmax(scores: dict[str, float]) -> dict[str, float]:
    if not scores:
        return {}
    peak = max(scores.values())
    exps = {k: math.exp(v - peak) for k, v in scores.items()}
    total = sum(exps.values()) or 1.0
    return {k: v / total for k, v in exps.items()}


def round1_options(vault: Vault) -> list[str]:
    """Round 1 options come from index.md domains."""
    return vault.domains()


def _ranked(probs: dict[str, float]) -> list[tuple[str, float]]:
    return sorted(probs.items(), key=lambda kv: kv[1], reverse=True)


def is_gap(top_prob: float, second_prob: float, n_options: int) -> bool:
    """Gap iff top is low AND close to random AND margin is small."""
    if n_options <= 0:
        return True
    random_prob = 1.0 / n_options
    low = top_prob < LOW_TOP_PROB
    close_to_random = abs(top_prob - random_prob) <= RANDOM_EPSILON
    margin = top_prob - second_prob
    small_margin = margin < MARGIN_TO_KEEP_BOTH
    return low and close_to_random and small_margin


def search(vault: Vault, query: str) -> dict:
    """Beam search from the index domains. Returns gap or ok payload."""
    options = round1_options(vault)
    scores = _score_nodes(vault, query)
    probs = _softmax(scores)

    ranked = _ranked(probs)
    if not ranked:
        return {"status": "gap", "repo_id": vault.repo_id, "query": query,
                "candidates": [], "best_match": None}

    top_slug, top_prob = ranked[0]
    second_prob = ranked[1][1] if len(ranked) > 1 else 0.0

    if is_gap(top_prob, second_prob, max(len(options), len(ranked))):
        best = vault.get(top_slug)
        return {
            "status": "gap",
            "repo_id": vault.repo_id,
            "query": query,
            "candidates": [],
            "best_match": best.to_dict() if best else {"slug": top_slug},
            "top_prob": round(top_prob, 4),
            "note": "Low confidence and close to random; frontend should ask "
                    "the user whether to search the internet. No automatic "
                    "internet search was performed.",
        }

    # Beam: keep up to BEAM_WIDTH frontier nodes per hop, drop nodes below
    # MIN_PROB_TO_KEEP, keep both branches only when their gap is within
    # MARGIN_TO_KEEP_BOTH, walk adjacent nodes for up to MAX_HOPS hops.
    frontier = [slug for slug, p in ranked if p >= MIN_PROB_TO_KEEP][:BEAM_WIDTH]
    if len(frontier) == 2:
        gap12 = probs[frontier[0]] - probs[frontier[1]]
        if gap12 >= MARGIN_TO_KEEP_BOTH:
            frontier = frontier[:1]
    if not frontier and ranked:
        frontier = [ranked[0][0]]

    visited: dict[str, float] = {slug: probs.get(slug, 0.0) for slug in frontier}
    current = list(frontier)
    for _hop in range(MAX_HOPS):
        nxt: list[str] = []
        for slug in current:
            for nb in vault.neighbours(slug):
                if nb.slug not in visited:
                    visited[nb.slug] = probs.get(nb.slug, 0.0)
                    nxt.append(nb.slug)
        if not nxt:
            break
        nxt.sort(key=lambda s: visited[s], reverse=True)
        current = [s for s in nxt if visited[s] >= MIN_PROB_TO_KEEP][:BEAM_WIDTH] or nxt[:1]

    ordered = sorted(visited.items(), key=lambda kv: kv[1], reverse=True)[:MAX_NOTES]
    candidates = []
    for slug, p in ordered:
        node = vault.get(slug)
        if node is not None:
            entry = node.to_dict()
            entry["prob"] = round(p, 4)
            candidates.append(entry)
    return {"status": "ok", "repo_id": vault.repo_id, "query": query,
            "options": options, "candidates": candidates}
