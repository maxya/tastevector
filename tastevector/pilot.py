"""Offline, bounded pilot mechanics using frozen task groups and explicit labels."""
import copy
import json
from pathlib import Path
from itertools import combinations
import random

from .content import plain_text
from .core import (DIGEST, MAX_JSON, Invalid, bad_constant, pairs, canonical_digest, dot, ident, keys, num, require,
                   status, train, validate_data)
from .extractor import EXTRACTOR_ID, RUBRIC_ID, validate_source

BUDGETS = (5, 10, 20, 30)
STRATEGIES = ("low-margin", "random")
MAX_TASKS = 30
MAX_CANDIDATES = 120
MAX_DOCUMENT = 8 * MAX_JSON


def load_document(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_DOCUMENT + 1)
    require(len(raw) <= MAX_DOCUMENT, "pilot_document_size_limit")
    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad_constant)
    except (ValueError, UnicodeError, RecursionError, OverflowError):
        raise Invalid("invalid_pilot_json") from None


def candidate_groups(data):
    validate_data(data)
    require(len(data["candidates"]) <= MAX_CANDIDATES, "pilot_candidate_limit")
    groups = {}
    for candidate in data["candidates"]:
        groups.setdefault(candidate["task_id"], []).append(candidate)
    require(2 <= len(groups) <= MAX_TASKS and
            all(2 <= len(items) <= 4 for items in groups.values()), "pilot_task_limits")
    return groups


def candidate_pairs(data, tasks):
    groups = candidate_groups(data)
    return [(first["id"], second["id"])
            for task in sorted(tasks)
            for first, second in combinations(sorted(groups[task], key=lambda c: c["id"]), 2)]


def unvoted(data):
    return dict(data, votes=[])


def digest_string(value):
    return type(value) is str and DIGEST.fullmatch(value) is not None


def freeze(data, seed=0, holdout_tasks=3, extractor_id="provided-v1", source=None,
           participant_id="synthetic-user", evidence_kind="synthetic", consent=False, preference=None):
    groups = candidate_groups(data)
    require(not data["votes"], "freeze_before_labels_required")
    require(type(seed) is int and 0 <= seed <= 2**32 - 1, "pilot_seed")
    require(type(holdout_tasks) is int and 1 <= holdout_tasks < len(groups), "pilot_holdout_tasks")
    require(ident(extractor_id) and ident(participant_id), "pilot_identity")
    require(evidence_kind in ("synthetic", "consented-pilot"), "pilot_evidence_kind")
    validate_source(data, source, require_source=True)
    require((extractor_id == EXTRACTOR_ID) == (data["rubric_id"] == RUBRIC_ID),
            "pilot_extractor_mismatch")
    if source is not None:
        require(source["extractor_id"] == extractor_id, "pilot_extractor_mismatch")
    require(type(consent) is bool and (evidence_kind == "synthetic" or consent),
            "pilot_consent_assertion_required")
    preference_text = None
    if preference is not None:
        keys(preference, ("version", "text"), "pilot_preference_keys")
        require(type(preference["version"]) is int and preference["version"] == 1, "pilot_preference_version")
        preference_text = plain_text(preference["text"], 2000, "pilot_preference_text")
        require(bool(preference_text.strip()), "pilot_preference_text")
    tasks = sorted(groups)
    random.Random(seed).shuffle(tasks)
    held = sorted(tasks[:holdout_tasks])
    training = sorted(tasks[holdout_tasks:])
    return {"version": 1, "dataset": copy.deepcopy(data),
            "dataset_sha256": canonical_digest(data), "extractor_id": extractor_id,
            "manifest_sha256": canonical_digest(source) if source is not None else None,
            "seed": seed, "train_tasks": training, "holdout_tasks": held,
            "participant_id": participant_id, "evidence_kind": evidence_kind,
            "consent_asserted": consent, "preference_text": preference_text}


def validate_freeze(frozen, data):
    keys(frozen, ("version", "dataset", "dataset_sha256", "extractor_id", "manifest_sha256",
                  "seed", "train_tasks", "holdout_tasks", "participant_id", "evidence_kind",
                  "consent_asserted", "preference_text"), "pilot_freeze_keys")
    require(type(frozen["version"]) is int and frozen["version"] == 1, "pilot_freeze_version")
    groups = candidate_groups(frozen["dataset"])
    require(not frozen["dataset"]["votes"], "freeze_before_labels_required")
    require(type(frozen["seed"]) is int and 0 <= frozen["seed"] <= 2**32 - 1, "pilot_seed")
    require(ident(frozen["extractor_id"]) and ident(frozen["participant_id"]), "pilot_identity")
    require(frozen["evidence_kind"] in ("synthetic", "consented-pilot"), "pilot_evidence_kind")
    require(frozen["manifest_sha256"] is None or digest_string(frozen["manifest_sha256"]),
            "pilot_provenance_digest")
    validate_source(frozen["dataset"])
    writing = frozen["dataset"]["rubric_id"] == RUBRIC_ID
    require((frozen["extractor_id"] == EXTRACTOR_ID) == writing, "pilot_extractor_mismatch")
    require(not writing or frozen["manifest_sha256"] is not None, "pilot_provenance_digest")
    require(type(frozen["consent_asserted"]) is bool and
            (frozen["evidence_kind"] == "synthetic" or frozen["consent_asserted"]),
            "pilot_consent_assertion_required")
    if frozen["preference_text"] is not None:
        plain_text(frozen["preference_text"], 2000, "pilot_preference_text")
        require(bool(frozen["preference_text"].strip()), "pilot_preference_text")
    train_tasks, held_tasks = frozen["train_tasks"], frozen["holdout_tasks"]
    require(type(train_tasks) is list and type(held_tasks) is list and train_tasks and held_tasks and
            all(ident(task) for task in train_tasks + held_tasks) and
            len(set(train_tasks + held_tasks)) == len(train_tasks + held_tasks) and
            set(train_tasks + held_tasks) == set(groups), "pilot_task_partition")
    tasks = sorted(groups)
    random.Random(frozen["seed"]).shuffle(tasks)
    require(held_tasks == sorted(tasks[:len(held_tasks)]) and
            train_tasks == sorted(tasks[len(held_tasks):]), "pilot_seeded_partition")
    require(frozen["dataset_sha256"] == canonical_digest(frozen["dataset"]), "pilot_freeze_digest")
    candidate_groups(data)
    require(frozen["dataset_sha256"] == canonical_digest(unvoted(data)), "pilot_candidate_drift")
    return frozen


def observed_labels(data):
    labels = {}
    for vote in data["votes"]:
        pair = tuple(sorted((vote["a"], vote["b"])))
        choice = vote["choice"]
        if choice in ("a", "b"):
            winner = vote[vote["choice"]]
            choice = "a" if winner == pair[0] else "b"
        labels[pair] = choice
    return labels


def replay(frozen, data, strategy):
    """Select from candidate pairs before revealing the selected reference label."""
    require(strategy in STRATEGIES, "pilot_strategy")
    tasks = set(frozen["train_tasks"])
    training = dict(data, candidates=[copy.deepcopy(c) for c in data["candidates"]
                                     if c["task_id"] in tasks], votes=[])
    pool = candidate_pairs(data, tasks)
    labels = observed_labels(data)
    random.Random(frozen["seed"]).shuffle(pool)
    records = []
    conditions = []
    decisive = 0
    profile = train(training)
    by = {candidate["id"]: candidate for candidate in training["candidates"]}
    for budget in BUDGETS:
        while decisive < budget and pool:
            if strategy == "low-margin":
                pair = min(pool, key=lambda pair: (
                    abs(dot(profile["weights"], by[pair[0]]["features"]) -
                        dot(profile["weights"], by[pair[1]]["features"])), pair))
                pool.remove(pair)
            else:
                pair = pool.pop()
            # No label is consulted until acquisition has chosen its pair.
            choice = labels.get(pair)
            records.append({"a": pair[0], "b": pair[1], "choice": choice})
            if choice is not None:
                training["votes"].append({"a": pair[0], "b": pair[1], "choice": choice})
                decisive += choice in ("a", "b")
                profile = train(training)
        conditions.append({"strategy": strategy, "budget": budget,
                           "budget_reached": decisive == budget,
                           "requests": len(records), "acquired": len(training["votes"]),
                           "decisive": decisive,
                           "ties": sum(v["choice"] == "tie" for v in records),
                           "skips": sum(v["choice"] == "skip" for v in records),
                           "missing": sum(v["choice"] is None for v in records),
                           "training_sha256": canonical_digest({"participant_id": frozen["participant_id"],
                                                                "training": training}),
                           "training": copy.deepcopy(training), "profile": profile,
                           "acquisition": copy.deepcopy(records)})
    return conditions


def metrics(pairs, labels, predict):
    decisive_pairs = [pair for pair in pairs if labels.get(pair) in ("a", "b")]
    correct = covered = covered_correct = tied = missing = abstained = 0
    for pair in decisive_pairs:
        direction, accepted = predict(pair)
        target = 1 if labels[pair] == "a" else -1
        hit = direction == target
        correct += hit
        covered += bool(accepted)
        covered_correct += bool(accepted and hit)
        tied += direction == 0
        missing += direction is None
        abstained += direction == "abstain"
    total = len(decisive_pairs)
    return {"decisive_pairs": total, "correct": correct,
            "nonabstained": covered, "nonabstained_correct": covered_correct,
            "tied_predictions": tied, "missing_predictions": missing, "explicit_abstentions": abstained,
            "accuracy": correct / total if total else None,
            "coverage": covered / total if total else None,
            "selective_accuracy": covered_correct / covered if covered else None}


def grouped_metrics(pairs, labels, predict, by, tasks, seed):
    overall = metrics(pairs, labels, predict)
    per_task = [dict(task_id=task, **metrics(
        [pair for pair in pairs if by[pair[0]]["task_id"] == task], labels, predict))
        for task in sorted(tasks)]
    groups = [row for row in per_task if row["decisive_pairs"]]
    uncertainty = {"method": "task-group percentile bootstrap", "task_groups": len(groups),
                   "replicates": 0, "status": "too_few_task_groups",
                   "accuracy_95": None, "coverage_95": None, "selective_accuracy_95": None}
    if len(groups) >= 3:
        rng = random.Random(seed)
        draws = {"accuracy": [], "coverage": [], "selective_accuracy": []}
        for _ in range(1000):
            sampled = [rng.choice(groups) for _ in groups]
            total = sum(row["decisive_pairs"] for row in sampled)
            covered = sum(row["nonabstained"] for row in sampled)
            draws["accuracy"].append(sum(row["correct"] for row in sampled) / total)
            draws["coverage"].append(covered / total)
            if covered:
                draws["selective_accuracy"].append(sum(row["nonabstained_correct"] for row in sampled) / covered)
        uncertainty.update(status="descriptive", replicates=1000)
        for name, values in draws.items():
            ordered = sorted(values)
            uncertainty[name + "_95"] = ([ordered[int(0.025 * (len(ordered) - 1))],
                                           ordered[int(0.975 * (len(ordered) - 1))]] if ordered else None)
        uncertainty["selective_replicates_with_coverage"] = len(draws["selective_accuracy"])
    overall["per_task"] = per_task
    overall["grouped_uncertainty"] = uncertainty
    return overall


def sign(value):
    return 1 if value > 0 else -1 if value < 0 else 0


def nearest_predictor(training):
    by = {candidate["id"]: candidate for candidate in training["candidates"]}
    references = []
    for vote in training["votes"]:
        if vote["choice"] not in ("a", "b"):
            continue
        difference = [a - b for a, b in zip(by[vote["a"]]["features"], by[vote["b"]]["features"])]
        label = 1 if vote["choice"] == "a" else -1
        references.extend(((difference, label), ([-value for value in difference], -label)))

    def predict(difference):
        if not references:
            return None, False
        distances = [(sum((x - y) ** 2 for x, y in zip(difference, vector)), label)
                     for vector, label in references]
        minimum = min(distance for distance, _ in distances)
        direction = sign(sum(label for distance, label in distances if abs(distance - minimum) <= 1e-12))
        return direction, direction != 0
    return predict


def prompt_condition(frozen, condition, proposal_texts):
    by = {candidate["id"]: candidate for candidate in frozen["dataset"]["candidates"]}
    holdout = [{"a": a, "b": b, "features_a": by[a]["features"], "features_b": by[b]["features"]}
               for a, b in candidate_pairs(frozen["dataset"], frozen["holdout_tasks"])]
    return {"instruction": "Use only supplied training comparisons to predict this owner's held-out preferences. Return a, b, tie or abstain for each pair.",
            "participant_id": frozen["participant_id"],
            "predeclared_preference": frozen["preference_text"],
            "proposal_texts_sha256": canonical_digest(proposal_texts),
            "scope": frozen["dataset"]["scope"], "rubric_id": frozen["dataset"]["rubric_id"],
            "features": frozen["dataset"]["features"], "training": condition["training"],
            "holdout_pairs": holdout}


def build_prompt_template(frozen, curves, source=None):
    if source is not None:
        require(frozen["manifest_sha256"] == canonical_digest(source), "pilot_source_snapshot_mismatch")
        validate_source(frozen["dataset"], source)
        require(source["extractor_id"] == frozen["extractor_id"], "pilot_extractor_mismatch")
    proposal_texts = copy.deepcopy(source["candidates"]) if source is not None else None
    conditions = []
    for strategy in STRATEGIES:
        for condition in curves[strategy]:
            context = prompt_condition(frozen, condition, proposal_texts)
            conditions.append({"strategy": strategy, "budget": condition["budget"],
                               "training_sha256": condition["training_sha256"],
                               "prompt_sha256": canonical_digest({"context": context, "proposal_texts": proposal_texts}),
                               "context": context,
                               "provenance": None,
                               "predictions": [{"a": pair["a"], "b": pair["b"], "choice": None}
                                               for pair in context["holdout_pairs"]]})
    return {"version": 1, "freeze_sha256": canonical_digest(frozen),
            "proposal_texts": proposal_texts, "conditions": conditions}


def prompt_template(frozen, data, source=None):
    validate_freeze(frozen, data)
    curves = {strategy: replay(frozen, data, strategy) for strategy in STRATEGIES}
    return build_prompt_template(frozen, curves, source)


def imported_predictions(document, template):
    if document is None:
        return {}
    keys(document, ("version", "freeze_sha256", "proposal_texts", "conditions"), "prompt_import_keys")
    require(type(document["version"]) is int and document["version"] == 1,
            "prompt_import_version")
    require(document["freeze_sha256"] == template["freeze_sha256"], "prompt_freeze_mismatch")
    require(document["proposal_texts"] == template["proposal_texts"], "prompt_source_mismatch")
    require(type(document["conditions"]) is list and len(document["conditions"]) <= 8,
            "prompt_condition_limit")
    expected = {(condition["strategy"], condition["budget"]): condition for condition in template["conditions"]}
    result = {}
    for condition in document["conditions"]:
        keys(condition, ("strategy", "budget", "training_sha256", "prompt_sha256", "context",
                         "provenance", "predictions"), "prompt_condition_keys")
        require(type(condition["strategy"]) is str and type(condition["budget"]) is int,
                "prompt_condition_identity")
        key = (condition["strategy"], condition["budget"])
        require(key in expected and key not in result, "prompt_condition_identity")
        reference = expected[key]
        effective_sha256 = canonical_digest({"context": condition["context"],
                                             "proposal_texts": document["proposal_texts"]})
        require(effective_sha256 == condition["prompt_sha256"] == reference["prompt_sha256"] and
                condition["training_sha256"] == reference["training_sha256"],
                "prompt_training_provenance")
        provenance = condition["provenance"]
        if provenance is not None:
            keys(provenance, ("kind", "execution", "model_id", "model_sha256", "prompt_sha256",
                              "temperature", "seed"), "prompt_provenance_keys")
            require(provenance["kind"] in ("synthetic", "local-model") and
                    provenance["execution"] == "local-offline" and ident(provenance["model_id"]) and
                    digest_string(provenance["model_sha256"]) and
                    provenance["prompt_sha256"] == reference["prompt_sha256"] and
                    num(provenance["temperature"]) and 0 <= provenance["temperature"] <= 2 and
                    type(provenance["seed"]) is int and 0 <= provenance["seed"] <= 2**32 - 1,
                    "prompt_provenance")
        allowed = {(row["a"], row["b"]) for row in reference["predictions"]}
        require(type(condition["predictions"]) is list and len(condition["predictions"]) <= len(allowed),
                "prompt_predictions_limit")
        predictions = {}
        for row in condition["predictions"]:
            keys(row, ("a", "b", "choice"), "prompt_prediction_keys")
            require(ident(row["a"]) and ident(row["b"]), "prompt_pair")
            pair = (row["a"], row["b"])
            require(pair in allowed and pair not in predictions, "prompt_pair")
            require(row["choice"] in (None, "a", "b", "tie", "abstain"), "prompt_choice")
            require(row["choice"] is None or provenance is not None, "prompt_provenance_required")
            predictions[pair] = row["choice"]
        result[key] = {"predictions": predictions, "provenance": provenance}
    return result


def evaluate_pilot(frozen, data, predictions=None, source=None):
    validate_freeze(frozen, data)
    conditions = {strategy: replay(frozen, data, strategy) for strategy in STRATEGIES}
    template = build_prompt_template(frozen, conditions, source)
    imported = imported_predictions(predictions, template)
    if frozen["evidence_kind"] == "consented-pilot":
        require(all(condition["provenance"] is None or
                    condition["provenance"]["kind"] != "synthetic"
                    for condition in imported.values()), "synthetic_predictions_for_human_pilot")
    by = {candidate["id"]: candidate for candidate in data["candidates"]}
    held_pairs = candidate_pairs(data, frozen["holdout_tasks"])
    labels = observed_labels(data)
    rows = []
    for strategy, curve in conditions.items():
        for condition in curve:
            profile = condition["profile"]
            def personalized(pair):
                items = [by[pair[0]], by[pair[1]]]
                difference = dot(profile["weights"], items[0]["features"]) - dot(profile["weights"], items[1]["features"])
                return sign(difference), status(profile, items, abs(difference)) is None
            def generic(pair):
                difference = sum(by[pair[0]]["features"]) - sum(by[pair[1]]["features"])
                return sign(difference), difference != 0
            nearest = nearest_predictor(condition["training"])
            def neighbor(pair):
                return nearest([a - b for a, b in zip(by[pair[0]]["features"], by[pair[1]]["features"])])
            imported_condition = imported.get((strategy, condition["budget"]), {})
            choices = imported_condition.get("predictions", {})
            def explicit(pair):
                choice = choices.get(pair)
                direction = {"a": 1, "b": -1, "tie": 0, "abstain": "abstain", None: None}[choice]
                return direction, choice in ("a", "b")
            total = sum(labels.get(pair) in ("a", "b") for pair in held_pairs)
            row = {key: value for key, value in condition.items() if key not in ("training", "profile")}
            def summarize(predict):
                return grouped_metrics(held_pairs, labels, predict, by, frozen["holdout_tasks"], frozen["seed"])
            row["within_30_comparison_cap"] = condition["requests"] <= 30
            row["methods"] = {
                "personalized": summarize(personalized),
                "generic-rubric-mean": summarize(generic),
                "nearest-neighbor": summarize(neighbor),
                "explicit-local-prompt": dict(summarize(explicit),
                                              provenance=imported_condition.get("provenance"),
                                              model_execution_and_provenance_verified=False),
                "random-expected": {"decisive_pairs": total, "expected_correct": total * 0.5,
                                    "accuracy": 0.5 if total else None,
                                    "coverage": 1.0 if total else None,
                                    "selective_accuracy": 0.5 if total else None,
                                    "uncertainty": "analytic expectation; sampled predictions unavailable"}}
            rows.append(row)
    return {"version": 1, "freeze_sha256": canonical_digest(frozen),
            "participant_id": frozen["participant_id"], "evidence_kind": frozen["evidence_kind"],
            "consent_asserted": frozen["consent_asserted"],
            "participant_authorship_and_prior_freezing_verified": False,
            "preference_description_supplied": frozen["preference_text"] is not None,
            "prompt_input": "text-and-features" if source is not None else "features-only",
            "heldout_pairs_sha256": canonical_digest(held_pairs),
            "heldout": {"tasks": len(frozen["holdout_tasks"]), "candidate_pairs": len(held_pairs),
                        "decisive": sum(labels.get(pair) in ("a", "b") for pair in held_pairs),
                        "ties": sum(labels.get(pair) == "tie" for pair in held_pairs),
                        "skips": sum(labels.get(pair) == "skip" for pair in held_pairs),
                        "missing": sum(pair not in labels for pair in held_pairs)},
            "curves": rows}
