"""Frozen, local measurements of technical writing, independent of preferences."""
import re
import secrets
from typing import Protocol

from .content import manifest, plain_text
from .core import (canonical_digest, ident, keys, require, validate_data, vector)

EXTRACTOR_ID = "writing-lexical-v1"
RUBRIC_ID = "technical-writing-lexical-v1"
FEATURES = ("brevity", "marked_structure", "numeric_detail", "sentence_length")
WORD = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")
NUMBER = re.compile(r"(?<![A-Za-z0-9])\d+(?:[.,]\d+)*(?![A-Za-z0-9])")
MARKED_LINE = re.compile(r"^\s*(?:#{1,6}\s+|[-*+]\s+|\d+[.)]\s+)")
SENTENCE_END = re.compile(r"[.!?]+(?:\s+|$)")


class RubricExtractor(Protocol):
    def extract(self, text: str, rubric_id: str) -> list[float]:
        """Return a vector for one candidate and a frozen public rubric."""
        ...


class WritingExtractor:
    extractor_id = EXTRACTOR_ID

    def extract(self, text: str, rubric_id: str = RUBRIC_ID) -> list[float]:
        require(rubric_id == RUBRIC_ID, "unsupported_writing_rubric")
        plain_text(text, 20000, "candidate_text")
        words = WORD.findall(text)
        require(bool(words) and any(re.search(r"[A-Za-z]", word) for word in words),
                "writing_requires_english_words")
        nonempty_sentences = [part for part in SENTENCE_END.split(text) if WORD.search(part)]
        sentence_count = max(1, len(nonempty_sentences))
        marked_lines = sum(bool(MARKED_LINE.match(line)) for line in text.splitlines())
        measurements = [
            max(0.0, 1.0 - len(words) / 400.0),
            min(1.0, marked_lines / 4.0),
            min(1.0, len(NUMBER.findall(text)) / 5.0),
            min(1.0, len(words) / sentence_count / 40.0),
        ]
        return vector(measurements, len(FEATURES))


def extract_manifest(source, scope="technical-writing"):
    """Produce dataset v1 using only each candidate's text and the fixed rubric."""
    keys(source, ("version", "extractor_id", "candidates"), "manifest_keys")
    require(source["extractor_id"] == EXTRACTOR_ID, "writing_extractor_version")
    require(ident(scope), "scope")
    require(type(source["candidates"]) is list and 1 <= len(source["candidates"]) <= 2000,
            "candidate_count")
    candidates = []
    for item in source["candidates"]:
        keys(item, ("id", "task_id", "text"), "manifest_candidate_keys")
        candidates.append({"id": item["id"], "task_id": item["task_id"],
                           "features": [0.0] * len(FEATURES)})
    data = {"version": 1, "scope": scope, "rubric_id": RUBRIC_ID,
            "features": list(FEATURES), "candidates": candidates, "votes": []}
    validate_data(data)
    texts = manifest(source, data)
    extractor = WritingExtractor()
    for candidate in candidates:
        candidate["features"] = extractor.extract(texts[candidate["id"]])
    validate_data(data)
    return data


def validate_source(data, source=None, require_source=False):
    """Check the reserved contract, and verify supplied text against its vector."""
    validate_data(data)
    reserved_rubric = data["rubric_id"] == RUBRIC_ID
    reserved_extractor = type(source) is dict and source.get("extractor_id") == EXTRACTOR_ID
    if not (reserved_rubric or reserved_extractor):
        if source is not None:
            manifest(source, data)
        return
    require(reserved_rubric and data["features"] == list(FEATURES),
            "writing_rubric_contract")
    if source is None:
        require(not require_source, "writing_source_manifest_required")
        return
    require(reserved_extractor, "writing_extractor_version")
    expected = extract_manifest(source, data["scope"])
    require({candidate["id"]: candidate for candidate in expected["candidates"]} ==
            {candidate["id"]: candidate for candidate in data["candidates"]},
            "writing_vector_source_mismatch")


def assess_agreement(source, ratings):
    """Compare external anchored scores with measurements, reporting denominators."""
    data = extract_manifest(source)
    keys(ratings, ("version", "rubric_id", "manifest_sha256", "ratings_kind", "ratings"), "ratings_keys")
    require(type(ratings["version"]) is int and ratings["version"] == 1, "ratings_version")
    require(ratings["rubric_id"] == RUBRIC_ID, "ratings_rubric")
    require(ratings["manifest_sha256"] == canonical_digest(source), "ratings_snapshot_mismatch")
    require(ratings["ratings_kind"] in ("synthetic", "human-independent"), "ratings_kind")
    require(type(ratings["ratings"]) is list and len(ratings["ratings"]) <= 2000,
            "ratings_count")
    by = {candidate["id"]: candidate["features"] for candidate in data["candidates"]}
    errors = [[] for _ in FEATURES]
    seen = set()
    listed = set()
    for rating in ratings["ratings"]:
        keys(rating, ("id", "scores"), "rating_keys")
        candidate_id = rating["id"]
        require(ident(candidate_id) and candidate_id in by and candidate_id not in listed,
                "rating_candidate")
        listed.add(candidate_id)
        if rating["scores"] is None:
            continue
        scores = vector(rating["scores"], len(FEATURES))
        seen.add(candidate_id)
        for index, (actual, expected) in enumerate(zip(scores, by[candidate_id])):
            errors[index].append(abs(actual - expected))
    count = len(seen)
    return {
        "version": 1, "extractor_id": EXTRACTOR_ID, "rubric_id": RUBRIC_ID,
        "manifest_sha256": canonical_digest(source),
        "ratings_kind": ratings["ratings_kind"],
        "rating_authorship_and_independence_verified": False,
        "absolute_error_tolerance": 0.1,
        "candidates": len(by), "rated_candidates": count, "unrated_candidates": len(by) - count,
        "features": [
            {"name": name, "ratings": count,
             "mean_absolute_error": sum(values) / count if count else None,
             "within_tolerance": sum(error <= 0.1 + 1e-12 for error in values),
             "within_tolerance_fraction": sum(error <= 0.1 + 1e-12 for error in values) / count if count else None}
            for name, values in zip(FEATURES, errors)
        ],
    }


def ratings_template(source, ratings_kind="human-independent"):
    """Freeze content identity and leave all external scores blank."""
    data = extract_manifest(source)
    require(ratings_kind in ("synthetic", "human-independent"), "ratings_kind")
    rows = [{"id": candidate["id"], "scores": None} for candidate in data["candidates"]]
    secrets.SystemRandom().shuffle(rows)
    return {"version": 1, "rubric_id": RUBRIC_ID,
            "manifest_sha256": canonical_digest(source),
            "ratings_kind": ratings_kind, "ratings": rows}
