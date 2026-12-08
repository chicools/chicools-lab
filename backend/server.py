"""chicools-lab backend — HTTP server on 127.0.0.1:8088 (never 0.0.0.0).

Endpoints (every request includes repo_id; repos are never mixed):
  POST /search        {repo_id, query}
  GET  /review/next?repo_id=...
  POST /ingest        {repo_id, raw_filename}
  GET  /raw/status?repo_id=...
  POST /lint          {repo_id}
  GET  /ontology?repo_id=...

JEV_API_KEY comes from the environment or backend/.env, never config.yml.
config.yml holds only host, port, and the repos mapping.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import jev
import review as review_mod
from graph import Vault, lint_vault, parse_ontology, slugify

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
CONFIG_PATH = BACKEND_DIR / "config.yml"
ENV_PATH = BACKEND_DIR / ".env"


def load_config(path: Path = CONFIG_PATH) -> dict:
    """Parse config.yml (host, port, repos only) without PyYAML."""
    config: dict = {"host": "127.0.0.1", "port": 8088, "repos": {}}
    section = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        if not raw.startswith((" ", "\t")) and raw.rstrip().endswith(":"):
            section = raw.rstrip()[:-1].strip()
            continue
        if ":" not in raw:
            continue
        key, _, value = raw.partition(":")
        key, value = key.strip(), value.strip()
        if section == "repos" and raw.startswith((" ", "\t")):
            config["repos"][key] = value
        elif key == "host":
            config["host"] = value
        elif key == "port":
            config["port"] = int(value)
    # Hard rule: never bind publicly.
    if config["host"] != "127.0.0.1":
        raise ValueError("host must be 127.0.0.1, never 0.0.0.0")
    return config


CONFIG = load_config()
VAULTS: dict[str, Vault] = {}


def vault_for(repo_id: str | None) -> Vault:
    if not repo_id:
        raise KeyError("repo_id is required")
    if repo_id not in CONFIG["repos"]:
        raise KeyError(f"unknown repo_id: {repo_id}")
    if repo_id not in VAULTS:
        VAULTS[repo_id] = Vault(repo_id, REPO_ROOT / CONFIG["repos"][repo_id])
    else:
        VAULTS[repo_id].reload()
    return VAULTS[repo_id]


def _topic_slug(text: str, fallback: str = "untitled") -> str:
    """Output note name comes from the topic slug from content."""
    for line in text.splitlines():
        stripped = line.strip().lstrip("#").strip()
        if stripped:
            # Ignore frontmatter delimiters / keys.
            if stripped in ("---",) or (":" in stripped and not stripped.startswith("http")):
                continue
            return slugify(stripped) or fallback
    return fallback


def raw_status(vault: Vault) -> dict:
    agent_dir = vault.agent_dir
    raw_dir = agent_dir / "raw"
    processed_dir = raw_dir / "processed"
    ledger_path = raw_dir / "processed.json"
    ledger: dict = {}
    if ledger_path.is_file():
        try:
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            ledger = {}
    unprocessed = sorted(
        p.name for p in raw_dir.iterdir()
        if p.is_file() and p.name != "processed.json" and not p.name.startswith(".")
    ) if raw_dir.is_dir() else []
    processed = sorted(
        p.name for p in processed_dir.iterdir()
        if p.is_file() and not p.name.startswith(".")
    ) if processed_dir.is_dir() else []
    return {"repo_id": vault.repo_id, "unprocessed": unprocessed,
            "processed": processed, "ledger": ledger}


def ingest(vault: Vault, raw_filename: str) -> dict:
    """Move raw/<raw_filename> to raw/processed/ and note it in processed.json.

    The incoming (dummy) filename is ignored for naming: the output note
    name is the topic slug from the content.

    TODO Future: ingest currently only moves file + ledger, does NOT create wiki note. See GitHub Issue [Future] Ingest creates note.
    """
    agent_dir = vault.agent_dir
    raw_dir = agent_dir / "raw"
    processed_dir = raw_dir / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    src = raw_dir / Path(raw_filename).name
    if not src.is_file():
        raise FileNotFoundError(f"raw file not found: {raw_filename}")
    blob = src.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    text = blob.decode("utf-8", errors="replace")
    slug = _topic_slug(text)
    output_note = f"{slug}.md"
    ledger_path = raw_dir / "processed.json"
    ledger: dict = {}
    if ledger_path.is_file():
        try:
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            ledger = {}
    entry = {
        "raw_filename": src.name,
        "hash": digest,
        "processed_date": date.today().isoformat(),
        "output_note": output_note,
        "status": "processed",
    }
    ledger[digest] = entry
    ledger_path.write_text(json.dumps(ledger, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    shutil.move(str(src), str(processed_dir / src.name))
    return {"repo_id": vault.repo_id, **entry}


class Handler(BaseHTTPRequestHandler):
    server_version = "chicools-lab/0.1"

    def log_message(self, fmt, *args):  # quieter logs
        import sys
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _repo_id(self, body: dict | None = None) -> str | None:
        if body and body.get("repo_id"):
            return str(body["repo_id"])
        qs = parse_qs(urlparse(self.path).query)
        values = qs.get("repo_id")
        return values[0] if values else None

    def _vault_or_400(self, body: dict | None = None):
        repo_id = self._repo_id(body)
        try:
            return vault_for(repo_id)
        except KeyError as exc:
            self._send({"error": exc.args[0] if exc.args else str(exc)}, status=400)
            return None

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}

    # -- routes ---------------------------------------------------------
    def do_GET(self):  # noqa: N802 (http.server API)
        path = urlparse(self.path).path
        if path == "/review/next":
            vault = self._vault_or_400()
            if vault:
                self._send(review_mod.next_review(vault, vault.agent_dir))
        elif path == "/raw/status":
            vault = self._vault_or_400()
            if vault:
                self._send(raw_status(vault))
        elif path == "/ontology":
            vault = self._vault_or_400()
            if vault:
                payload = parse_ontology(vault.ontology_path)
                payload["repo_id"] = vault.repo_id
                self._send(payload)
        else:
            self._send({"error": f"not found: {path}"}, status=404)

    def do_POST(self):  # noqa: N802 (http.server API)
        path = urlparse(self.path).path
        body = self._read_body()
        if path == "/search":
            vault = self._vault_or_400(body)
            if vault:
                self._send(jev.search(vault, str(body.get("query") or "")))
        elif path == "/ingest":
            vault = self._vault_or_400(body)
            if vault:
                try:
                    self._send(ingest(vault, str(body.get("raw_filename") or "")))
                except FileNotFoundError as exc:
                    self._send({"error": str(exc)}, status=404)
        elif path == "/lint":
            vault = self._vault_or_400(body)
            if vault:
                issues = lint_vault(vault)
                self._send({"repo_id": vault.repo_id, "issues": issues,
                            "ok": not issues})
        else:
            self._send({"error": f"not found: {path}"}, status=404)


def main() -> None:
    api_key = jev.load_api_key(ENV_PATH)
    if not api_key:
        print("warning: JEV_API_KEY not set (env or backend/.env); running with local scorer")
    print(f"chicools-lab backend on http://{CONFIG['host']}:{CONFIG['port']} repos={sorted(CONFIG['repos'])}")
    ThreadingHTTPServer((CONFIG["host"], CONFIG["port"]), Handler).serve_forever()


if __name__ == "__main__":
    main()
