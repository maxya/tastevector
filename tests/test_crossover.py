import argparse
import copy
import json
from pathlib import Path
import tempfile
import unittest

from tastevector.core import Invalid, canonical_digest, load
from tastevector.crossover import (analyze, make_plan, register_commands,
                                   run_command, validate_plan)


def source(count=6):
    return {
        "version": 1, "evidence_kind": "synthetic", "consent_asserted": False,
        "participants": [
            {"id": f"p{index}", "tasks": [
                {"id": f"fresh-{index}-{task}",
                 "snapshot_sha256": canonical_digest(["synthetic", index, task])}
                for task in range(2)]}
            for index in range(count)],
    }


def outcomes(plan):
    return {
        "version": 1, "plan_sha256": plan["plan_sha256"],
        "observations": [
            {"assignment_id": row["assignment_id"], "status": "completed",
             "selection_seconds": 70 if row["condition"] == "ordinary" else 40,
             "rework_seconds": 30 if row["condition"] == "ordinary" else 10,
             "edit_turns": 1, "quality_failures": 0}
            for row in plan["assignments"]],
    }


class TestCrossover(unittest.TestCase):
    def test_balanced_frozen_reproducible_assignments(self):
        original = source()
        plan = make_plan(original, 81)
        self.assertEqual(plan, make_plan(copy.deepcopy(original), 81))
        self.assertNotEqual(plan, make_plan(original, 82))
        first = [row["condition"] for row in plan["assignments"] if row["period"] == 1]
        self.assertEqual(first.count("ordinary"), 3)
        self.assertEqual(first.count("personalized"), 3)
        for participant in original["participants"]:
            rows = [row for row in plan["assignments"] if row["participant_id"] == participant["id"]]
            self.assertEqual({row["condition"] for row in rows}, {"ordinary", "personalized"})
            self.assertEqual({row["task_id"] for row in rows},
                             {task["id"] for task in participant["tasks"]})
        self.assertEqual(len({row["assignment_id"] for row in plan["assignments"]}), 12)
        self.assertEqual(validate_plan(plan), plan)

    def test_paired_time_and_quality_arithmetic(self):
        plan = make_plan(source(), 8)
        data = outcomes(plan)
        report = analyze(plan, data)
        self.assertEqual(report["completed_pairs"], 6)
        self.assertEqual(report["median_time_reduction_fraction"], 0.5)
        self.assertTrue(report["numerical_workflow_target_met"])
        self.assertFalse(report["human_authorship_consent_and_procedure_verified"])
        self.assertEqual(report["conditions"]["ordinary"]["observed"], 6)
        self.assertEqual(report["conditions"]["personalized"]["quality_failures"], 0)
        personalized = next(row for row in data["observations"] if
                            next(a for a in plan["assignments"]
                                 if a["assignment_id"] == row["assignment_id"])["condition"] == "personalized")
        personalized["quality_failures"] = 1
        report = analyze(plan, data)
        self.assertTrue(report["quality_failures_increased"])
        self.assertFalse(report["numerical_workflow_target_met"])

    def test_missing_and_incomplete_have_visible_denominators(self):
        plan = make_plan(source(), 8)
        data = outcomes(plan)
        omitted = data["observations"].pop()
        data["observations"][0]["status"] = "incomplete"
        data["observations"][0]["quality_failures"] = 2
        report = analyze(plan, data)
        self.assertEqual(report["completed_pairs"], 4)
        self.assertEqual(report["incomplete_or_missing_pairs"], 2)
        self.assertEqual(sum(row["missing"] for row in report["conditions"].values()), 1)
        self.assertEqual(sum(row["incomplete"] for row in report["conditions"].values()), 1)
        self.assertEqual(sum(row["quality_failures"] for row in report["conditions"].values()), 2)
        self.assertIsNone(report["quality_failures_increased"])
        self.assertIsNone(report["numerical_workflow_target_met"])
        data["observations"].append(dict(omitted, status="missing",
                                         selection_seconds=None, rework_seconds=None,
                                         edit_turns=None, quality_failures=None))
        self.assertEqual(analyze(plan, data), report)
        empty = analyze(plan, dict(data, observations=[]))
        self.assertIsNone(empty["median_time_reduction_fraction"])
        self.assertEqual(empty["completed_pairs"], 0)

    def test_negative_time_reduction_and_small_samples(self):
        plan = make_plan(source(1), 0)
        data = outcomes(plan)
        for row in data["observations"]:
            row["selection_seconds"] = 200 if next(a for a in plan["assignments"] if
                a["assignment_id"] == row["assignment_id"])["condition"] == "personalized" else 50
            row["rework_seconds"] = 0
        report = analyze(plan, data)
        self.assertEqual(report["median_time_reduction_fraction"], -3)
        self.assertIsNone(report["numerical_workflow_target_met"])

    def test_reject_tampered_plan_duplicate_or_wrong_observations(self):
        plan = make_plan(source(), 8)
        for change in ("version", "plan_sha256", "seed", "assignments"):
            modified = copy.deepcopy(plan)
            if change == "version":
                modified[change] = True
            elif change == "assignments":
                modified[change][0]["condition"] = "changed"
            else:
                modified[change] = 9
            with self.subTest(change=change), self.assertRaises(Invalid):
                analyze(modified, outcomes(plan))
        data = outcomes(plan)
        invalid = [
            dict(data, plan_sha256="0" * 64),
            dict(data, observations=[data["observations"][0]] * 2),
            dict(data, observations=[dict(data["observations"][0], assignment_id="unknown")]),
        ]
        for value in invalid:
            with self.assertRaises(Invalid):
                analyze(plan, value)

    def test_measurements_strict_types_bounds_and_missing_values(self):
        plan = make_plan(source(), 0)
        data = outcomes(plan)
        for key, value in [("selection_seconds", True), ("selection_seconds", float("nan")),
                           ("rework_seconds", -1), ("rework_seconds", 86401),
                           ("edit_turns", 1.5), ("quality_failures", True),
                           ("quality_failures", 1001), ("status", "complete")]:
            changed = copy.deepcopy(data)
            changed["observations"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(Invalid):
                analyze(plan, changed)
        changed = copy.deepcopy(data)
        changed["observations"][0].update(selection_seconds=0, rework_seconds=0)
        with self.assertRaisesRegex(Invalid, "completed_time"):
            analyze(plan, changed)
        changed["observations"][0]["status"] = "missing"
        with self.assertRaisesRegex(Invalid, "missing_measurements"):
            analyze(plan, changed)

    def test_input_contracts(self):
        original = source()
        bad = []
        for key, value in [("version", True), ("evidence_kind", "consented"),
                           ("participants", []), ("participants", source(101)["participants"])]:
            bad.append(dict(original, **{key: value}))
        bad.append(dict(original, participants=[original["participants"][0]] * 2))
        duplicate_task = copy.deepcopy(original)
        duplicate_task["participants"][0]["tasks"][1] = duplicate_task["participants"][0]["tasks"][0]
        bad.append(duplicate_task)
        duplicate_snapshot = copy.deepcopy(original)
        duplicate_snapshot["participants"][0]["tasks"][1]["snapshot_sha256"] = duplicate_snapshot["participants"][0]["tasks"][0]["snapshot_sha256"]
        bad.append(duplicate_snapshot)
        bad_hash = copy.deepcopy(original)
        bad_hash["participants"][0]["tasks"][0]["snapshot_sha256"] = "g" * 64
        bad.append(bad_hash)
        for item in bad:
            with self.assertRaises(Invalid):
                make_plan(item, 0)
        for seed in (True, -1, 2**32, "3"):
            with self.assertRaises(Invalid):
                make_plan(original, seed)

    def test_exact_threshold_tiny_times_and_odd_sequence_balance(self):
        plan = make_plan(source(), 8)
        data = outcomes(plan)
        for assignment, row in zip(plan["assignments"], data["observations"]):
            row["selection_seconds"] = 100 if assignment["condition"] == "ordinary" else 80
            row["rework_seconds"] = 0
        self.assertTrue(analyze(plan, data)["numerical_workflow_target_met"])
        data["observations"][0].update(selection_seconds=1e-300, rework_seconds=0)
        with self.assertRaisesRegex(Invalid, "completed_time"):
            analyze(plan, data)
        sequences = set()
        for seed in range(10):
            odd_plan = make_plan(source(5), seed)
            first = [row["condition"] for row in odd_plan["assignments"] if row["period"] == 1]
            self.assertEqual(abs(first.count("ordinary") - first.count("personalized")), 1)
            sequences.add(max(set(first), key=first.count))
        self.assertEqual(sequences, {"ordinary", "personalized"})
        modified = copy.deepcopy(plan)
        modified["assignments"][0]["period"] = True
        with self.assertRaisesRegex(Invalid, "plan_mismatch"):
            analyze(modified, outcomes(plan))

    def test_consent_assertion_distinct_from_verification(self):
        real_source = dict(source(), evidence_kind="consented-pilot")
        with self.assertRaisesRegex(Invalid, "consent_assertion"):
            make_plan(real_source, 1)
        plan = make_plan(dict(real_source, consent_asserted=True), 1)
        report = analyze(plan, outcomes(plan))
        self.assertEqual(report["evidence_kind"], "consented-pilot")
        self.assertTrue(report["consent_asserted"])
        self.assertFalse(report["human_authorship_consent_and_procedure_verified"])
        with self.assertRaisesRegex(Invalid, "consent_assertion"):
            make_plan(dict(source(), consent_asserted=1), 1)
        with self.assertRaisesRegex(Invalid, "evidence_kind"):
            make_plan(dict(source(), evidence_kind="human"), 1)

    def test_registered_commands_private_exclusive_outputs(self):
        parser = argparse.ArgumentParser()
        register_commands(parser.add_subparsers(dest="cmd", required=True))
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            input_path = directory / "source.json"
            input_path.write_text(json.dumps(source()))
            plan_path = directory / "plan.json"
            args = parser.parse_args(["crossover-plan", "--source", str(input_path),
                                      "--seed", "9", "--out", str(plan_path)])
            status = run_command(args)
            self.assertEqual(status["written"], True)
            self.assertNotIn("participants", status)
            self.assertEqual(plan_path.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                run_command(args)
            data_path = directory / "outcomes.json"
            data_path.write_text(json.dumps(outcomes(load(plan_path))))
            report_path = directory / "report.json"
            args = parser.parse_args(["crossover-report", "--plan", str(plan_path),
                                      "--outcomes", str(data_path), "--out", str(report_path)])
            self.assertTrue(run_command(args)["written"])
            self.assertEqual(load(report_path)["completed_pairs"], 6)
            self.assertEqual(report_path.stat().st_mode & 0o777, 0o600)
