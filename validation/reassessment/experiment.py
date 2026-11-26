"""Preregistered offline ablation against the frozen TasteVector learner."""
from collections import Counter
import json
from pathlib import Path
import re

from tastevector.core import dot, load, status, train
from tastevector.extractor import FEATURES, WritingExtractor
from tastevector.pilot import nearest_predictor

FIXTURE = Path(__file__).with_name("fixtures.json")
LEARNED = ("lexical", "recommendation", "recommendation-context", "oracle")
BUDGETS = (3, 12)
DIRECTION = {"local": 0.0, "hosted": 1.0, "none": 0.5}
CONTEXT = {"solo": "stand-alone workstation", "shared": "shared team service"}
FEATURE_SET = {
    "lexical": FEATURES,
    "recommendation": (*FEATURES, "hosted_preference_input"),
    "recommendation-context": (*FEATURES, "hosted_preference_input", "context_hosted_interaction"),
}
FEATURE_SET["oracle"] = FEATURE_SET["recommendation-context"]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def checked_pairs():
    document = load(FIXTURE)
    check(document["version"] == 1, "unexpected fixture version")
    rows = document["pairs"]
    expected = {
        "train": {"substance": 4, "style": 4, "context": 4},
        "test": {"substance": 2, "style": 2, "context": 2, "quality": 2},
    }
    for split, counts in expected.items():
        check(Counter(row["case"] for row in rows if row["split"] == split) == counts,
              "unexpected split counts")
    check(len(rows) == len({row["id"] for row in rows}) == 20, "non-unique task families")
    candidates = [candidate["id"] for row in rows for candidate in row["candidates"]]
    check(len(candidates) == len(set(candidates)) == 40, "non-unique candidates")
    for row in rows:
        check(len(row["candidates"]) == 2 and row["preferred_style_choice"] in ("a", "b"),
              "unexpected pair shape")
    for split in expected:
        contexts = Counter(row["context"] for row in rows
                           if row["split"] == split and row["case"] == "context")
        count = expected[split]["context"] // 2
        check(contexts == {"solo": count, "shared": count}, "context imbalance")
    return rows


def phrase_direction(text):
    matches = [value for phrase, value in (("local queue", 0.0), ("hosted queue", 1.0))
               if phrase in text.casefold()]
    return matches[0] if len(matches) == 1 else 0.5


def prompt_context(prompt):
    matches = [key for key, phrase in CONTEXT.items() if phrase in prompt.casefold()]
    return matches[0] if len(matches) == 1 else "unmarked"


def candidate_vector(method, candidate, task):
    features = WritingExtractor().extract(candidate["text"])
    if method == "lexical":
        return features
    if method == "oracle":
        recommendation = DIRECTION[candidate["direction"]]
        context = task["context"]
    else:
        recommendation = phrase_direction(candidate["text"])
        context = prompt_context(task["prompt"])
    features.append(recommendation)
    if method in ("recommendation-context", "oracle"):
        interaction = {"solo": 1 - recommendation, "shared": recommendation, "unmarked": 0.5}
        features.append(interaction[context])
    return features


def candidates(row, method):
    return [{"id": candidate["id"], "task_id": row["id"],
             "features": candidate_vector(method, candidate, row)} for candidate in row["candidates"]]


def training(rows, method):
    return {
        "version": 1, "scope": "synthetic-ablation", "rubric_id": f"experiment-{method}",
        "features": list(FEATURE_SET[method]),
        "candidates": [candidate for row in rows for candidate in candidates(row, method)],
        "votes": [{"a": row["candidates"][0]["id"], "b": row["candidates"][1]["id"],
                   "choice": row["preferred_style_choice"]} for row in rows],
    }


def score_direction(difference):
    return (difference > 0) - (difference < 0)


def apply(profile, items):
    if len(items) < 2:
        return None, status(profile, items, 0), None
    difference = dot(profile["weights"], items[0]["features"]) - dot(profile["weights"], items[1]["features"])
    raw = score_direction(difference)
    return raw, status(profile, items, abs(difference)), abs(difference)


def decision(items, raw):
    if raw:
        return items[0 if raw > 0 else 1]["id"]
    return None


def expected_id(row):
    return row["candidates"][0 if row["preferred_style_choice"] == "a" else 1]["id"]


def subject_row(row, method, profile, nearest):
    representation = method if method in LEARNED else "lexical"
    items = candidates(row, representation)
    first, second = [item["features"] for item in items]
    if method in LEARNED:
        raw, reason, margin = apply(profile, items)
    elif method == "uniform":
        delta = sum(first) - sum(second)
        raw = score_direction(delta)
        reason, margin = ("tie" if raw == 0 else None), abs(delta)
    else:
        raw, covered = nearest([a - b for a, b in zip(first, second)])
        reason, margin = (None if covered else "tie_or_no_training"), None
    return {
        "task": row["id"], "case": row["case"], "expected": expected_id(row),
        "direction": decision(items, raw),
        "returned": decision(items, raw) if reason is None else None,
        "reason": reason, "margin": margin, "vector_collision": first == second,
    }


def quality_row(row, method, profile):
    items = candidates(row, method)
    raw, before, _ = apply(profile, items)
    preferred = decision(items, raw)
    required_total = sum(row["operands"])
    eligible = []
    for item, original in zip(items, row["candidates"]):
        totals = re.findall(r"\bTotal:\s*(\d+)\.", original["text"])
        if len(totals) == 1 and int(totals[0]) == required_total:
            eligible.append(item)
    screened_raw, after, _ = apply(profile, eligible)
    screened = decision(eligible, screened_raw)
    wrong = expected_id(row)
    return {
        "task": row["id"], "raw_direction_favors_wrong_draft": preferred == wrong,
        "returned_wrong_before_screen": preferred == wrong and before is None,
        "before_reason": before, "eligible": [item["id"] for item in eligible],
        "returned_wrong_after_screen": screened == wrong and after is None,
        "after_reason": after,
    }


def counts(rows):
    total = len(rows)
    directional = sum(row["direction"] == row["expected"] for row in rows)
    covered = sum(row["returned"] is not None for row in rows)
    correct = sum(row["returned"] == row["expected"] for row in rows)
    return {
        "pairs": total, "directional_correct": directional, "covered": covered,
        "covered_correct": correct, "wrong_returned": covered - correct,
        "directional_accuracy": directional / total if total else None,
        "coverage": covered / total if total else None,
        "selective_accuracy": correct / covered if covered else None,
        "vector_collisions": sum(row["vector_collision"] for row in rows),
        "abstention_reasons": dict(Counter(row["reason"] for row in rows if row["reason"] is not None)),
    }


def evaluate(rows):
    learning = [row for row in rows if row["split"] == "train"]
    heldout = [row for row in rows if row["split"] == "test" and row["case"] != "quality"]
    quality = [row for row in rows if row["case"] == "quality"]
    curves = {}
    for budget in BUDGETS:
        nearest = nearest_predictor(training(learning[:budget], "lexical"))
        methods = {}
        for method in (*LEARNED, "uniform", "nearest"):
            profile = train(training(learning[:budget], method)) if method in LEARNED else None
            comparisons = [subject_row(row, method, profile, nearest) for row in heldout]
            methods[method] = {
                "all": counts(comparisons),
                "cases": {case: counts([row for row in comparisons if row["case"] == case])
                          for case in ("substance", "style", "context")},
                "pairs": comparisons,
            }
            if profile is not None:
                methods[method]["quality_checks"] = [quality_row(row, method, profile) for row in quality]
        subset = {row["task"] for row in methods["lexical"]["pairs"] if row["returned"] is not None}
        for method in ("uniform", "nearest"):
            methods[method]["on_lexical_covered"] = counts(
                [row for row in methods[method]["pairs"] if row["task"] in subset])
        methods["random-expected"] = {
            "pairs": len(heldout), "expected_accuracy": 0.5, "expected_coverage": 1.0,
            "on_lexical_covered_pairs": len(subset),
            "expected_accuracy_on_lexical_covered": 0.5 if subset else None,
        }
        curves[str(budget)] = methods

    misses = sorted(candidate["id"] for row in rows if row["case"] in ("substance", "context")
                    for candidate in row["candidates"] if phrase_direction(candidate["text"]) == 0.5)
    return {"evidence_kind": "synthetic-exploratory", "phrase_detection_misses": misses, "curves": curves}


def reversed_pairs(rows):
    return [dict(row, candidates=list(reversed(row["candidates"])),
                 preferred_style_choice="b" if row["preferred_style_choice"] == "a" else "a") for row in rows]


def main():
    rows = checked_pairs()
    result = evaluate(rows)
    swapped = evaluate(reversed_pairs(rows))
    check(result == swapped, "pair orientations changed results")
    print(json.dumps(dict(result, orientation_check_passed=True), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
