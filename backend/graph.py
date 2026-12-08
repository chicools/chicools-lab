"""Graph over one agent's flat wiki/ vault.

wiki/ is the Obsidian vault root, flat, no subfolders. Every file is a
node. Links ([[wikilinks]]) are adjacent nodes. Tags are hubs — there is
no hub file type. index.md inside wiki/ is the root node listing domains.
"""

from __future__ import annotations

import re
from pathlib import Path

_LINK_RE = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
_TAG_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9/_-]*")


def slugify(text: str) -> str:
    """Topic slug from content: lowercase, hyphens, alnum only."""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "untitled"


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Parse the small YAML subset used by vault notes (no PyYAML needed)."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    block = text[3:end]
    body = text[end + 4 :].lstrip("\n")
    meta: dict = {}
    current_key: str | None = None
    for raw in block.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith((" ", "\t", "-")) and current_key:
            item = line.strip().lstrip("-").strip().strip('"').strip("'")
            if item:
                meta.setdefault(current_key, []).append(item)
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            current_key = key.strip()
            value = value.strip()
            if value.startswith("[") and value.endswith("]"):
                inner = value[1:-1].strip()
                meta[current_key] = (
                    [v.strip().strip('"').strip("'") for v in inner.split(",") if v.strip()]
                    if inner
                    else []
                )
            elif value:
                meta[current_key] = value.strip('"').strip("'")
            else:
                meta[current_key] = []
    return meta, body


def _as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    return [str(value)]


class Node:
    def __init__(self, path: Path, meta: dict, body: str) -> None:
        self.path = path
        self.slug = path.stem
        self.title = str(meta.get("title") or self.slug)
        self.summary = str(meta.get("summary") or "")
        self.tags = _as_list(meta.get("tags"))
        self.aliases = _as_list(meta.get("aliases"))
        self.body = body
        # Adjacent nodes via wikilinks.
        self.links = [slugify(m) for m in _LINK_RE.findall(body)]
        # Also honour links that appear only in frontmatter-adjacent text.
        self.meta = meta

    def to_dict(self) -> dict:
        return {
            "slug": self.slug,
            "title": self.title,
            "summary": self.summary,
            "tags": self.tags,
            "aliases": self.aliases,
            "links": self.links,
        }


class Vault:
    """One repo's vault. Instances never share nodes across repos."""

    def __init__(self, repo_id: str, agent_dir: Path) -> None:
        self.repo_id = repo_id
        self.agent_dir = agent_dir
        self.wiki_dir = agent_dir / "wiki"
        self.ontology_path = agent_dir / "ontology.md"
        self._nodes: dict[str, Node] = {}
        self.reload()

    def reload(self) -> None:
        self._nodes = {}
        if not self.wiki_dir.is_dir():
            return
        for path in sorted(self.wiki_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(text)
            node = Node(path, meta, body)
            self._nodes[node.slug] = node

    @property
    def nodes(self) -> dict[str, Node]:
        return self._nodes

    def get(self, slug: str) -> Node | None:
        return self._nodes.get(slugify(slug))

    def domains(self) -> list[str]:
        """Round 1 options: domains listed by wiki/index.md.

        Primary source is the index node's tags and body bullets; if the
        index is missing, fall back to ontology domains.
        """
        index = self._nodes.get("index")
        if index is not None:
            found: list[str] = []
            # Only list items under a "## Domains" heading are Round 1 options.
            in_domains = False
            for line in index.body.splitlines():
                stripped = line.strip()
                if stripped.startswith("## "):
                    in_domains = "domain" in stripped.lower()
                    continue
                if stripped.startswith("#"):
                    in_domains = False
                    continue
                if not in_domains or not stripped.startswith(("-", "*")):
                    continue
                item = stripped.lstrip("-*").strip()
                if not item:
                    continue
                link = _LINK_RE.search(item)
                found.append(slugify(link.group(1)) if link else slugify(item.split("—")[0].split(":")[0]))
            # De-duplicate, preserve order.
            seen: set[str] = set()
            unique = [d for d in found if not (d in seen or seen.add(d))]
            if unique:
                return unique
        return ontology_domains(self.ontology_path)

    def neighbours(self, slug: str) -> list[Node]:
        node = self.get(slug)
        if node is None:
            return []
        out: list[Node] = []
        for link in node.links:
            target = self._nodes.get(link)
            if target is not None and target.slug != node.slug:
                out.append(target)
        # Reverse edges count too: links are adjacent nodes either way.
        for other in self._nodes.values():
            if other.slug != node.slug and node.slug in other.links and other not in out:
                out.append(other)
        return out

    def search_text(self) -> dict[str, str]:
        return {
            slug: f"{n.title} {n.summary} {' '.join(n.tags)} {' '.join(n.aliases)} {n.body}"
            for slug, n in self._nodes.items()
        }


def ontology_domains(ontology_path: Path) -> list[str]:
    if not ontology_path.is_file():
        return []
    text = ontology_path.read_text(encoding="utf-8", errors="replace")
    domains: list[str] = []
    in_domains = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("## "):
            in_domains = "domain" in stripped.lower()
            continue
        if in_domains and stripped.startswith("-"):
            item = stripped.lstrip("-").strip()
            if item:
                domains.append(slugify(item.split("—")[0].split(":")[0].strip()))
    return domains


def parse_ontology(ontology_path: Path) -> dict:
    """Parse ontology.md (config, outside wiki/) into a dict."""
    result: dict = {"domains": [], "node_types": [], "relations": [], "synonyms": {}}
    if not ontology_path.is_file():
        return result
    text = ontology_path.read_text(encoding="utf-8", errors="replace")
    section = None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            low = stripped.lower()
            if "domain" in low:
                section = "domains"
            elif "node type" in low or "node_types" in low:
                section = "node_types"
            elif "relation" in low:
                section = "relations"
            elif "synonym" in low:
                section = "synonyms"
            else:
                section = None
            continue
        if not stripped.startswith("-") or section is None:
            continue
        item = stripped.lstrip("-").strip()
        if not item:
            continue
        if section == "synonyms":
            # e.g. "Rate Limiting = Throttling"
            if "=" in item:
                left, _, right = item.partition("=")
                result["synonyms"][left.strip()] = right.strip()
        else:
            result[section].append(item.split("—")[0].split(":")[0].strip())
    return result


def lint_vault(vault: Vault) -> list[dict]:
    """Structural lint: flat vault, links resolve, no learning state."""
    issues: list[dict] = []
    if vault.wiki_dir.is_dir():
        for sub in vault.wiki_dir.iterdir():
            if sub.is_dir():
                issues.append({"type": "subfolder", "path": sub.name,
                               "message": "wiki/ must be flat, no subfolders"})
    learning_keys = {"confidence", "last_reviewed", "review_after", "reviews_count", "last_gaps"}
    for node in vault.nodes.values():
        leaked = learning_keys & set(node.meta.keys())
        if leaked:
            issues.append({"type": "learning_state_in_frontmatter", "node": node.slug,
                           "keys": sorted(leaked),
                           "message": "no learning state in frontmatter; state lives in reviews/state.json"})
        for link in node.links:
            if link not in vault.nodes:
                issues.append({"type": "broken_link", "node": node.slug, "link": link,
                               "message": f"[[{link}]] does not resolve to a node"})
    return issues
