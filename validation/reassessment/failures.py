"""Pair diagnostics for the frozen, bundled synthetic V1 evaluation."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from tastevector import pilot
from tastevector.core import dot, load, logistic_gradient, status, train, validate_data
from tastevector.extractor import WritingExtractor
from validation.method import benchmark


def diagnose(frozen, data, budgets):
    """Replay fixed prefixes and record every decisive test outcome."""
    by = validate_data(data)
    labels = pilot.observed_labels(data)
    order = benchmark.ordered_pairs(frozen, data, None, None, "random")
    held_pairs = pilot.candidate_pairs(data, frozen["holdout_tasks"])
    cases = []
    for budget in budgets:
        training, counts = benchmark.prefix(data, frozen, order, budget)
        model = train(training)
        nearest = pilot.nearest_predictor(training)
        differences = []
        for vote in training["votes"]:
            if vote["choice"] not in ("a", "b"):
                continue
            winner = by[vote[vote["choice"]]]["features"]
            loser = by[vote["b" if vote["choice"] == "a" else "a"]]["features"]
            differences.append([x - y for x, y in zip(winner, loser)])

        rows = []
        for a, b in held_pairs:
            choice = labels.get((a, b))
            if choice not in ("a", "b"):
                continue
            items = [by[a], by[b]]
            first, second = (item["features"] for item in items)
            delta = [x - y for x, y in zip(first, second)]
            gap = dot(model["weights"], first) - dot(model["weights"], second)
            nearest_sign, _ = nearest(delta)
            direction = {1: "a", -1: "b", 0: None, None: None}
            rows.append({
                "task_id": by[a]["task_id"],
                "pair": [a, b],
                "label": choice,
                "feature_delta": delta,
                "signed_score_gap": gap,
                "direction": direction[pilot.sign(gap)],
                "abstention_reason": status(model, items, abs(gap)),
                "outside_features": [name for name, x, y, (lo, hi)
                                     in zip(data["features"], first, second, model["ranges"])
                                     if min(x, y) < lo - 1e-9 or max(x, y) > hi + 1e-9],
                "generic_direction": direction[pilot.sign(sum(first) - sum(second))],
                "nearest_direction": direction[nearest_sign],
            })
        covered = [row for row in rows if row["abstention_reason"] is None]
        cases.append({
            **counts,
            "decisive_training_groups": model["tasks"],
            "training_ranges": dict(zip(data["features"], model["ranges"])),
            "weights": dict(zip(data["features"], model["weights"])),
            "training_gradient_max_abs": max(abs(g) for g in logistic_gradient(model["weights"], differences)),
            "heldout_decisive": len(rows),
            "directional_correct": sum(row["direction"] == row["label"] for row in rows),
            "returned": len(covered),
            "returned_correct": sum(row["direction"] == row["label"] for row in covered),
            "abstentions": dict(Counter(row["abstention_reason"] for row in rows
                                       if row["abstention_reason"] is not None)),
            "generic_correct": sum(row["generic_direction"] == row["label"] for row in rows),
            "nearest_correct": sum(row["nearest_direction"] == row["label"] for row in rows),
            "pairs": rows,
        })
    return {"training_tasks": frozen["train_tasks"], "holdout_tasks": frozen["holdout_tasks"],
            "cases": cases}


def numeric_conflicts(frozen, data):
    """Find observed opposing labels for identical pair differences on the fixture's 1/14 grid."""
    by = validate_data(data)
    order = benchmark.ordered_pairs(frozen, data, None, None, "random")
    training, _ = benchmark.prefix(data, frozen, order, 30)
    held_labels = pilot.observed_labels(data)
    train_labels = pilot.observed_labels(training)

    def delta(pair):
        return tuple(round((a - b) * 14) for a, b in
                     zip(by[pair[0]]["features"], by[pair[1]]["features"]))

    conflicts = []
    for held_pair in pilot.candidate_pairs(data, frozen["holdout_tasks"]):
        label = held_labels.get(held_pair)
        if label not in ("a", "b"):
            continue
        for train_pair, train_label in train_labels.items():
            other = delta(train_pair)
            if other == delta(held_pair) and train_label in ("a", "b") and label != train_label:
                conflicts.append({"held_pair": held_pair, "held_label": label, "train_pair": train_pair,
                                  "train_label": train_label, "delta_in_fourteenths": other})
    return conflicts


def main():
    numeric = benchmark.budget_fixture()
    frozen = pilot.freeze(pilot.unvoted(numeric), seed=17, holdout_tasks=4)
    numeric_report = diagnose(frozen, numeric, (5, 10, 20, 30, 40))
    numeric_report["opposing_linear_differences_at_30"] = numeric_conflicts(frozen, numeric)
    numeric_report["cross_split_candidate_collisions"] = [
        [first["id"], second["id"]]
        for first, second in combinations(numeric["candidates"], 2)
        if (first["task_id"] in frozen["holdout_tasks"]) != (second["task_id"] in frozen["holdout_tasks"])
        and first["features"] == second["features"]
    ]
    with TemporaryDirectory() as work:
        fixture = Path(work) / "writing"
        benchmark.synthetic_text(fixture)
        writing = load(fixture / "labelled.json")
        writing_frozen = load(fixture / "frozen.json")
        writing_report = diagnose(writing_frozen, writing, (5, 10, 20, 30, 40))
        writing_report["distinct_candidate_vectors"] = len({tuple(c["features"])
                                                             for c in writing["candidates"]})
        writing_by = validate_data(writing)
        all_tasks = writing_frozen["train_tasks"] + writing_frozen["holdout_tasks"]
        writing_report["within_task_vector_collision_count"] = sum(
            writing_by[a]["features"] == writing_by[b]["features"]
            for a, b in pilot.candidate_pairs(writing, all_tasks)
        )
    extract = WritingExtractor().extract
    semantic_pair = ["Prefer a local queue for new jobs.", "Prefer a cloud queue for new jobs."]
    correctness_pair = ["The meeting adds 4 and 3 seats for a total of 7 seats.",
                        "The meeting adds 4 and 3 seats for a total of 8 seats."]
    print(json.dumps({
        "evidence_kind": "synthetic",
        "numeric": numeric_report,
        "writing": writing_report,
        "collision_examples": [
            [{"text": text, "features": extract(text)} for text in pair]
            for pair in (semantic_pair, correctness_pair)
        ],
    }, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
