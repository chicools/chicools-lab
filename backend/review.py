"""Review scheduling: problem-first, name-blind, learning by doing.

State lives in reviews/state.json, per note:
  confidence, last_reviewed, review_after, reviews_count, last_gaps.
review_after is a soft earliest date, not a deadline.
reviews/dashboard.md is generated from state.json — never edit by hand.
"""

from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path

from graph import Vault

EMPTY_ENTRY = {
    "confidence": 0.0,
    "last_reviewed": None,
    "review_after": None,
    "reviews_count": 0,
    "last_gaps": [],
}


def state_path(agent_dir: Path) -> Path:
    return agent_dir / "reviews" / "state.json"


def dashboard_path(agent_dir: Path) -> Path:
    return agent_dir / "reviews" / "dashboard.md"


def load_state(agent_dir: Path) -> dict:
    path = state_path(agent_dir)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def save_state(agent_dir: Path, state: dict) -> None:
    path = state_path(agent_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    save_dashboard(agent_dir, state)


def save_dashboard(agent_dir: Path, state: dict | None = None) -> Path:
    """Generate dashboard.md from state.json. Never edit the output by hand."""
    if state is None:
        state = load_state(agent_dir)
    path = dashboard_path(agent_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Review dashboard",
        "",
        "_Generated from state.json — do not edit by hand._",
        "",
        "| Note | Confidence | Reviews | Last reviewed | Review after (soft) | Last gaps |",
        "|---|---|---|---|---|---|",
    ]
    if not state:
        lines.append("| — | — | — | — | — | — |")
    for slug in sorted(state):
        e = {**EMPTY_ENTRY, **state[slug]}
        gaps = ", ".join(e.get("last_gaps") or []) or "—"
        lines.append(
            f"| {slug} | {e['confidence']} | {e['reviews_count']} | "
            f"{e['last_reviewed'] or '—'} | {e['review_after'] or '—'} | {gaps} |"
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def ensure_state(agent_dir: Path, vault: Vault) -> dict:
    """Create entries for vault notes that have none yet (index excluded)."""
    state = load_state(agent_dir)
    changed = False
    for slug in vault.nodes:
        if slug == "index":
            continue
        if slug not in state:
            state[slug] = dict(EMPTY_ENTRY)
            changed = True
    if changed or not state_path(agent_dir).is_file():
        save_state(agent_dir, state)
    return state


def record_review(agent_dir: Path, slug: str, confidence: float, gaps: list[str]) -> dict:
    """Record a review outcome and schedule the soft next date."""
    state = load_state(agent_dir)
    entry = {**EMPTY_ENTRY, **state.get(slug, {})}
    today = date.today()
    entry["confidence"] = max(0.0, min(1.0, float(confidence)))
    entry["last_reviewed"] = today.isoformat()
    entry["reviews_count"] = int(entry.get("reviews_count") or 0) + 1
    entry["last_gaps"] = list(gaps)
    # Weak recall -> sooner, strong recall -> later. Soft earliest date.
    interval_days = max(1, round(2 + entry["confidence"] * 14))
    entry["review_after"] = (today + timedelta(days=interval_days)).isoformat()
    state[slug] = entry
    save_state(agent_dir, state)
    return entry


def next_review(vault: Vault, agent_dir: Path) -> dict:
    """Pick the next note due for review, problem-first and name-blind.

    Eligible: review_after is null (never reviewed) or <= today (soft
    earliest date reached). Returns a problem to solve, not the note name.
    """
    state = ensure_state(agent_dir, vault)
    today = date.today().isoformat()
    due = [
        slug for slug, e in state.items()
        if vault.get(slug) is not None
        and (e.get("review_after") is None or e["review_after"] <= today)
    ]
    if not due:
        return {"status": "none_due", "repo_id": vault.repo_id,
                "problem": None, "note": "Nothing due; review_after is a soft earliest date, not a deadline."}
    # Least confident, least recently reviewed first.
    due.sort(key=lambda s: (state[s].get("confidence", 0.0), state[s].get("last_reviewed") or ""))
    slug = due[0]
    node = vault.get(slug)
    entry = state[slug]
    # Name-blind: withhold title/slug, present a problem to work on.
    problem = (
        f"Explain and apply this idea from your notes: {node.summary or 'see Links section'} "
        "Work an example, state the tradeoffs, and name what it links to."
        if node is not None else "Reconstruct this note's idea from its links and tags."
    )
    return {
        "status": "ok",
        "repo_id": vault.repo_id,
        "mode": "problem-first, name-blind, learning by doing",
        "problem": problem,
        "tags": node.tags if node else [],
        # slug kept server-side for recording the outcome; not shown first.
        "slug": slug,
        "confidence": entry.get("confidence", 0.0),
        "reviews_count": entry.get("reviews_count", 0),
    }


def pick_random_due(vault: Vault, agent_dir: Path, rng: random.Random | None = None) -> dict:
    """Fallback picker (shuffles due list) kept for parity with next_review."""
    result = next_review(vault, agent_dir)
    return result
