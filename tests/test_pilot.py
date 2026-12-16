"""Synthetic pilot mechanics. No human or model results are supplied here."""
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tastevector.cli import main
from tastevector.extractor import EXTRACTOR_ID, extract_manifest
from tastevector.core import Invalid, canonical_digest, load, train
from tastevector.pilot import (BUDGETS, MAX_DOCUMENT, load_document, candidate_pairs, evaluate_pilot, freeze, metrics,
                               nearest_predictor, prompt_template, replay, validate_freeze)


def synthetic_data(tasks=8, candidates=3):
    data = {"version": 1, "scope": "synthetic-writing", "rubric_id": "synthetic-v1",
            "features": ["synthetic-length"], "candidates": [], "votes": []}
    for task in range(tasks):
        rows = [{"id": f"t{task:02d}-{i}", "task_id": f"t{task:02d}",
                 "features": [i / (candidates - 1)]} for i in range(candidates)]
        data["candidates"].extend(rows)
        for i, first in enumerate(rows):
            for second in rows[i + 1:]:
                data["votes"].append({"a": first["id"], "b": second["id"], "choice": "b"})
    return data


class TestPilot(unittest.TestCase):
    def setUp(self):
        self.data = synthetic_data()
        self.frozen = freeze(dict(self.data, votes=[]), seed=17, holdout_tasks=2,
                             participant_id="synthetic-participant")

    def test_freeze_precedes_labels_and_pins_seeded_groups(self):
        with self.assertRaisesRegex(Invalid, "before_labels"):
            freeze(self.data, holdout_tasks=2)
        self.assertEqual(self.frozen, freeze(dict(self.data, votes=[]), seed=17, holdout_tasks=2,
                                            participant_id="synthetic-participant"))
        self.assertFalse(set(self.frozen["train_tasks"]) & set(self.frozen["holdout_tasks"]))
        validate_freeze(self.frozen, self.data)
        bad = copy.deepcopy(self.frozen)
        bad["train_tasks"][0] = bad["holdout_tasks"][0]
        with self.assertRaisesRegex(Invalid, "partition"):
            validate_freeze(bad, self.data)
        bad_data = copy.deepcopy(self.data)
        bad_data["candidates"][0]["features"] = [0.1]
        with self.assertRaisesRegex(Invalid, "drift"):
            validate_freeze(self.frozen, bad_data)

    def test_writing_extractor_requires_matching_rubric_and_frozen_manifest(self):
        with self.assertRaisesRegex(Invalid, "pilot_extractor_mismatch"):
            freeze(self.frozen["dataset"], extractor_id=EXTRACTOR_ID)
        with self.assertRaisesRegex(Invalid, "pilot_extractor_mismatch"):
            validate_freeze(dict(self.frozen, extractor_id=EXTRACTOR_ID), self.data)
        source = {"version": 1, "extractor_id": EXTRACTOR_ID, "candidates": [
            {"id": c["id"], "task_id": c["task_id"], "text": "Invented proposal."}
            for c in self.data["candidates"]]}
        data = extract_manifest(source)
        frozen = freeze(data, extractor_id=EXTRACTOR_ID, source=source)
        validate_freeze(frozen, data)
        with self.assertRaisesRegex(Invalid, "pilot_provenance_digest"):
            validate_freeze(dict(frozen, manifest_sha256=None), data)
        with self.assertRaisesRegex(Invalid, "pilot_extractor_mismatch"):
            validate_freeze(dict(frozen, extractor_id="provided-v1"), data)

    def test_prompt_rejects_substituted_custom_extractor(self):
        data = self.frozen["dataset"]
        source = {"version": 1, "extractor_id": "provided-v1", "candidates": [
            {"id": c["id"], "task_id": c["task_id"], "text": "Invented proposal."}
            for c in data["candidates"]]}
        frozen = freeze(data, source=source)
        with self.assertRaisesRegex(Invalid, "pilot_extractor_mismatch"):
            prompt_template(dict(frozen, extractor_id="other-v1"), data, source)

    def test_boundaries_and_explicit_consent(self):
        for seed in (True, -1, 2**32):
            with self.assertRaisesRegex(Invalid, "pilot_seed"):
                freeze(dict(self.data, votes=[]), seed=seed, holdout_tasks=2)
        for count in (0, True, 8):
            with self.assertRaisesRegex(Invalid, "holdout_tasks"):
                freeze(dict(self.data, votes=[]), holdout_tasks=count)
        with self.assertRaisesRegex(Invalid, "consent"):
            freeze(dict(self.data, votes=[]), holdout_tasks=2, evidence_kind="consented-pilot")
        frozen = freeze(dict(self.data, votes=[]), holdout_tasks=2,
                        evidence_kind="consented-pilot", consent=True, participant_id="opaque-7")
        self.assertTrue(frozen["consent_asserted"])
        with self.assertRaisesRegex(Invalid, "pilot_task_limits"):
            freeze(dict(synthetic_data(tasks=31), votes=[]), holdout_tasks=2)
        with self.assertRaisesRegex(Invalid, "pilot_task_limits"):
            freeze(dict(synthetic_data(candidates=5), votes=[]), holdout_tasks=2)

    def test_replay_never_fits_heldout_and_ignores_unrevealed_labels(self):
        calls = []
        def record(training):
            calls.append(copy.deepcopy(training))
            return train(training)
        with patch("tastevector.pilot.train", side_effect=record):
            first = prompt_template(self.frozen, self.data)
        for training in calls:
            self.assertTrue(all(candidate["task_id"] in self.frozen["train_tasks"]
                                for candidate in training["candidates"]))
        changed = copy.deepcopy(self.data)
        by = {c["id"]: c for c in changed["candidates"]}
        for vote in changed["votes"]:
            if by[vote["a"]]["task_id"] in self.frozen["holdout_tasks"]:
                vote["choice"] = "a"
        self.assertEqual(first, prompt_template(self.frozen, changed))
        held_ids = {c["id"] for c in self.data["candidates"]
                    if c["task_id"] in self.frozen["holdout_tasks"]}
        for condition in first["conditions"]:
            self.assertFalse(any(v["a"] in held_ids or v["b"] in held_ids
                                 for v in condition["context"]["training"]["votes"]))

    def test_selection_does_not_skip_ties_skips_or_unlabeled_pairs(self):
        for strategy in ("low-margin", "random"):
            original = replay(self.frozen, self.data, strategy)
            first_pair = original[0]["acquisition"][0]
            for replacement in ("tie", "skip", None):
                changed = copy.deepcopy(self.data)
                for index, vote in enumerate(changed["votes"]):
                    if (vote["a"], vote["b"]) == (first_pair["a"], first_pair["b"]):
                        if replacement is None:
                            del changed["votes"][index]
                        else:
                            vote["choice"] = replacement
                        break
                replayed = replay(self.frozen, changed, strategy)
                acquired = replayed[0]["acquisition"][0]
                self.assertEqual((acquired["a"], acquired["b"]), (first_pair["a"], first_pair["b"]))
                self.assertEqual(acquired["choice"], replacement)
                counter = "missing" if replacement is None else "ties" if replacement == "tie" else "skips"
                self.assertEqual(replayed[0][counter], 1)
                self.assertGreater(replayed[0]["requests"], replayed[0]["decisive"])

    def test_metrics_and_identical_heldout_denominators(self):
        report = evaluate_pilot(self.frozen, self.data)
        self.assertEqual(len(report["curves"]), 8)
        self.assertEqual({row["budget"] for row in report["curves"]}, set(BUDGETS))
        self.assertEqual(report["heldout"]["decisive"], 6)
        for row in report["curves"]:
            self.assertEqual({method["decisive_pairs"] for method in row["methods"].values()}, {6})
            self.assertEqual(row["methods"]["random-expected"]["accuracy"], 0.5)
            personalized = row["methods"]["personalized"]
            self.assertEqual(sum(task["decisive_pairs"] for task in personalized["per_task"]), 6)
            self.assertEqual(personalized["grouped_uncertainty"]["status"], "too_few_task_groups")
            self.assertEqual(row["methods"]["explicit-local-prompt"]["missing_predictions"], 6)
            self.assertEqual(row["methods"]["explicit-local-prompt"]["coverage"], 0)
            self.assertEqual(row["requests"], row["acquired"] + row["missing"])
        last = report["curves"][3]
        self.assertFalse(last["budget_reached"])
        self.assertEqual(last["decisive"], 18)
        zero = metrics([], {}, lambda pair: (0, False))
        self.assertIsNone(zero["accuracy"])
        self.assertIsNone(zero["selective_accuracy"])
        mixed = metrics([("x", "y"), ("q", "r")],
                        {("x", "y"): "a", ("q", "r"): "b"},
                        lambda pair: (1, pair == ("x", "y")))
        self.assertEqual(mixed["accuracy"], 0.5)
        self.assertEqual(mixed["coverage"], 0.5)
        self.assertEqual(mixed["selective_accuracy"], 1.0)

    def test_total_attempts_are_distinct_from_decisive_budget(self):
        data = synthetic_data(tasks=14)
        frozen = freeze(dict(data, votes=[]), holdout_tasks=2)
        training_tasks = set(frozen["train_tasks"])
        by = {c["id"]: c for c in data["candidates"]}
        changed = 0
        for vote in data["votes"]:
            if by[vote["a"]]["task_id"] in training_tasks and changed < 6:
                vote["choice"] = "tie"
                changed += 1
        final = evaluate_pilot(frozen, data)["curves"][3]
        self.assertTrue(final["budget_reached"])
        self.assertEqual(final["decisive"], 30)
        self.assertEqual(final["requests"], 36)
        self.assertFalse(final["within_30_comparison_cap"])

    def test_nearest_orientation_and_conflicting_tie(self):
        training = {"candidates": [{"id": "high", "features": [1]}, {"id": "low", "features": [0]}],
                    "votes": [{"a": "high", "b": "low", "choice": "a"}]}
        predict = nearest_predictor(training)
        self.assertEqual(predict([1]), (1, True))
        self.assertEqual(predict([-1]), (-1, True))
        self.assertEqual(predict([0]), (0, False))
        self.assertEqual(nearest_predictor(dict(training, votes=[]))([1]), (None, False))

    def predictions(self, frozen=None):
        template = prompt_template(frozen or self.frozen, self.data)
        condition = template["conditions"][0]
        condition["provenance"] = {
            "kind": "synthetic", "execution": "local-offline", "model_id": "synthetic-fixture",
            "model_sha256": "a" * 64, "prompt_sha256": condition["prompt_sha256"],
            "temperature": 0.0, "seed": 0}
        condition["predictions"][0]["choice"] = "b"
        condition["predictions"][1]["choice"] = "abstain"
        condition["predictions"][2]["choice"] = "tie"
        template["conditions"] = [condition]
        return template

    def test_prompt_import_binds_exact_condition_and_counts_missing(self):
        predictions = self.predictions()
        report = evaluate_pilot(self.frozen, self.data, predictions)
        explicit = report["curves"][0]["methods"]["explicit-local-prompt"]
        self.assertEqual(explicit["correct"], 1)
        self.assertEqual(explicit["nonabstained"], 1)
        self.assertEqual(explicit["explicit_abstentions"], 1)
        self.assertEqual(explicit["tied_predictions"], 1)
        self.assertEqual(explicit["missing_predictions"], 3)
        for key in ("training_sha256", "prompt_sha256"):
            bad = copy.deepcopy(predictions)
            bad["conditions"][0][key] = "b" * 64
            with self.assertRaisesRegex(Invalid, "provenance"):
                evaluate_pilot(self.frozen, self.data, bad)
        bad = copy.deepcopy(predictions)
        bad["conditions"][0]["provenance"] = None
        with self.assertRaisesRegex(Invalid, "provenance_required"):
            evaluate_pilot(self.frozen, self.data, bad)
        bad = copy.deepcopy(predictions)
        bad["conditions"][0]["predictions"][0]["a"] = "training-id"
        with self.assertRaisesRegex(Invalid, "prompt_pair"):
            evaluate_pilot(self.frozen, self.data, bad)

    def test_participant_preference_source_and_human_prediction_boundaries(self):
        source = {"version": 1, "extractor_id": "provided-v1", "candidates": [
            {"id": candidate["id"], "task_id": candidate["task_id"], "text": "Synthetic proposal " + candidate["id"]}
            for candidate in self.data["candidates"]]}
        frozen = freeze(dict(self.data, votes=[]), seed=17, holdout_tasks=2, source=source,
                        preference={"version": 1, "text": "Prefer numeric detail."})
        template = prompt_template(frozen, self.data, source)
        self.assertEqual(template["conditions"][0]["context"]["predeclared_preference"], "Prefer numeric detail.")
        self.assertEqual(template["proposal_texts"], source["candidates"])
        changed_source = copy.deepcopy(source)
        changed_source["candidates"][0]["text"] += " Changed."
        with self.assertRaisesRegex(Invalid, "source_snapshot"):
            prompt_template(frozen, self.data, changed_source)
        other = copy.deepcopy(self.frozen)
        other["participant_id"] = "another-participant"
        self.assertNotEqual(prompt_template(other, self.data)["conditions"][0]["training_sha256"],
                            prompt_template(self.frozen, self.data)["conditions"][0]["training_sha256"])
        human = freeze(dict(self.data, votes=[]), seed=17, holdout_tasks=2,
                       evidence_kind="consented-pilot", consent=True, participant_id="opaque-pilot")
        with self.assertRaisesRegex(Invalid, "synthetic_predictions_for_human"):
            evaluate_pilot(human, self.data, self.predictions(human))

    def test_heldout_tie_skip_missing_accounting(self):
        changed = copy.deepcopy(self.data)
        held_pairs = candidate_pairs(changed, self.frozen["holdout_tasks"])
        replacements = dict(zip(held_pairs[:3], ("tie", "skip", None)))
        changed["votes"] = [dict(vote, choice=replacements.get((vote["a"], vote["b"]), vote["choice"]))
                            for vote in changed["votes"]
                            if replacements.get((vote["a"], vote["b"]), vote["choice"]) is not None]
        result = evaluate_pilot(self.frozen, changed)
        self.assertEqual(result["heldout"], {"tasks": 2, "candidate_pairs": 6,
                                             "decisive": 3, "ties": 1, "skips": 1, "missing": 1})

    def test_cli_freeze_template_report_are_private_and_offline(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            unlabelled_path, labelled_path = directory / "candidates.json", directory / "labels.json"
            unlabelled_path.write_text(json.dumps(dict(self.data, votes=[])))
            labelled_path.write_text(json.dumps(self.data))
            frozen_path, template_path, report_path = (directory / name for name in ("freeze.json", "template.json", "report.json"))
            output, errors = io.StringIO(), io.StringIO()
            with patch("sys.stdout", output), patch("sys.stderr", errors), \
                    patch("socket.socket", side_effect=AssertionError("network attempted")):
                self.assertEqual(main(["pilot-freeze", "--data", str(unlabelled_path), "--out", str(frozen_path),
                                       "--seed", "17", "--holdout-tasks", "2", "--participant", "synthetic-participant",
                                       "--evidence-kind", "synthetic"]), 0)
                self.assertEqual(main(["pilot-prompt-template", "--freeze", str(frozen_path), "--data", str(labelled_path),
                                       "--out", str(template_path)]), 0)
                self.assertEqual(main(["pilot-evaluate", "--freeze", str(frozen_path), "--data", str(labelled_path),
                                       "--out", str(report_path)]), 0)
            for path in (frozen_path, template_path, report_path):
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                self.assertIsInstance(load(path), dict)
            self.assertNotIn("synthetic-participant", output.getvalue())
            self.assertEqual(load(report_path)["evidence_kind"], "synthetic")
            self.assertEqual(load(frozen_path), self.frozen)

    def test_prompt_context_boolean_integer_mutation_rejected(self):
        predictions = self.predictions()
        predictions["conditions"][0]["context"]["training"]["version"] = True
        with self.assertRaisesRegex(Invalid, "prompt_training_provenance"):
            evaluate_pilot(self.frozen, self.data, predictions)

    def test_large_prompt_texts_are_shared_and_roundtrip(self):
        data = synthetic_data(tasks=25, candidates=4)
        data["features"] = ["feature-" + str(index) for index in range(16)]
        for candidate in data["candidates"]:
            candidate["features"] = [0.1234567890123456] * 16
        text = ("Synthetic writing. " * 1100)[:19900]
        source = {"version": 1, "extractor_id": "provided-v1", "candidates": [
            {"id": candidate["id"], "task_id": candidate["task_id"], "text": text}
            for candidate in data["candidates"]]}
        self.assertLess(len(json.dumps(source).encode()), 2 * 1024 * 1024)
        frozen = freeze(dict(data, votes=[]), holdout_tasks=3, source=source)
        template = prompt_template(frozen, data, source)
        self.assertEqual(len(template["proposal_texts"]), 100)
        self.assertTrue(all("proposal_texts" not in condition["context"]
                            for condition in template["conditions"]))
        from tastevector.lifecycle import write_exclusive
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "large-prompt.json"
            write_exclusive(path, template, max_bytes=MAX_DOCUMENT)
            self.assertGreater(path.stat().st_size, 2 * 1024 * 1024)
            self.assertEqual(load_document(path), template)
        first = template["conditions"][0]
        self.assertEqual(first["prompt_sha256"], canonical_digest({
            "context": first["context"], "proposal_texts": template["proposal_texts"]}))

    def test_group_bootstrap_resamples_tasks_and_is_reproducible(self):
        frozen = freeze(dict(self.data, votes=[]), seed=17, holdout_tasks=3)
        first = evaluate_pilot(frozen, self.data)
        second = evaluate_pilot(frozen, self.data)
        self.assertEqual(first, second)
        method = first["curves"][0]["methods"]["personalized"]
        self.assertEqual(len(method["per_task"]), 3)
        self.assertEqual(method["grouped_uncertainty"]["task_groups"], 3)
        self.assertEqual(method["grouped_uncertainty"]["replicates"], 1000)
        self.assertEqual(method["grouped_uncertainty"]["status"], "descriptive")
        self.assertEqual(method["grouped_uncertainty"]["coverage_95"], [0.0, 0.0])
        self.assertIsNone(method["grouped_uncertainty"]["selective_accuracy_95"])
