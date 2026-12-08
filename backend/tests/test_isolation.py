"""Repo isolation: never mix repos.

Every backend request carries a repo_id. A search in one repo must never
return another repo's notes, ontologies must not bleed across repos, and
unknown repo_ids must be rejected.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import jev
from graph import Vault, parse_ontology
from server import CONFIG, REPO_ROOT, vault_for

SE = "software-engineering"
LANG = "language"


def _vault(repo_id: str) -> Vault:
    return Vault(repo_id, REPO_ROOT / CONFIG["repos"][repo_id])


def test_config_never_binds_publicly():
    assert CONFIG["host"] == "127.0.0.1"
    assert CONFIG["host"] != "0.0.0.0"


def test_search_never_mixes_repos():
    se_result = jev.search(_vault(SE), "rate limiting")
    lang_result = jev.search(_vault(LANG), "rate limiting")
    se_slugs = {c["slug"] for c in se_result["candidates"]}
    lang_slugs = {c["slug"] for c in lang_result["candidates"]}
    # Each result is tagged with its own repo and drawn only from its own
    # vault ('index' exists in both vaults as separate root nodes).
    assert se_result["repo_id"] == SE
    assert lang_result["repo_id"] == LANG
    assert se_slugs <= set(_vault(SE).nodes)
    assert lang_slugs <= set(_vault(LANG).nodes)
    assert (se_slugs - {"index"}).isdisjoint(lang_slugs - {"index"})
    # The SE vault knows rate-limiting; the (empty) language vault must not.
    assert "rate-limiting" in se_slugs or se_result["status"] == "gap"
    assert "rate-limiting" not in lang_slugs


def test_vault_nodes_are_repo_local():
    se_slugs = set(_vault(SE).nodes)
    lang_slugs = set(_vault(LANG).nodes)
    assert "rate-limiting" in se_slugs
    assert "rate-limiting" not in lang_slugs
    assert "api-gateway" in se_slugs
    assert "api-gateway" not in lang_slugs


def test_ontology_is_repo_local():
    se = parse_ontology(_vault(SE).ontology_path)
    lang = parse_ontology(_vault(LANG).ontology_path)
    assert "security" in se["domains"]
    assert se["domains"] != lang["domains"] or se["node_types"] != lang["node_types"]


def test_unknown_repo_rejected():
    try:
        vault_for("does-not-exist")
    except KeyError:
        pass
    else:
        raise AssertionError("unknown repo_id must raise KeyError")


def test_missing_repo_id_rejected():
    try:
        vault_for(None)
    except KeyError:
        pass
    else:
        raise AssertionError("missing repo_id must raise KeyError")


def test_vault_for_returns_matching_repo():
    assert vault_for(SE).repo_id == SE
    assert vault_for(LANG).repo_id == LANG
    assert vault_for(SE) is not vault_for(LANG)
