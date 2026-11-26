"""Bounded display text and the version 1 writing manifest."""
import unicodedata

from .core import ident, keys, require


def plain_text(value, limit, code):
    require(type(value) is str and len(value) <= limit, code)
    require(all(ch in "\n\t" or not unicodedata.category(ch).startswith("C")
                for ch in value), code)
    return value


def manifest(value, data):
    """Validate external display text without persisting raw content."""
    keys(value, ("version", "extractor_id", "candidates"), "manifest_keys")
    require(type(value["version"]) is int and value["version"] == 1,
            "manifest_version")
    require(ident(value["extractor_id"]), "extractor_id")
    require(type(value["candidates"]) is list, "manifest_candidates")
    candidates = {c["id"]: c for c in data["candidates"]}
    texts = {}
    for item in value["candidates"]:
        keys(item, ("id", "task_id", "text"), "manifest_candidate_keys")
        require(ident(item["id"]) and item["id"] in candidates and
                item["id"] not in texts, "manifest_id")
        require(item["task_id"] == candidates[item["id"]]["task_id"],
                "manifest_task")
        texts[item["id"]] = plain_text(item["text"], 20000, "candidate_text")
    require(set(texts) == set(candidates), "manifest_coverage")
    return texts
