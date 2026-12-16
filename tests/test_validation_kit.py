import contextlib
import copy
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tastevector.core import Invalid, canonical_digest, load, train
from validation.method.benchmark import audit
from validation.pilot import run as kit


MATERIAL = load(kit.MATERIAL)


class PilotKitTests(unittest.TestCase):
    def test_optional_session_only_defaults_when_absent(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            name = "training-session.json"
            self.assertIsNone(kit.read(work, name, None))
            kit.save(work, name, None)
            with self.assertRaisesRegex(Invalid, "kit_null_document"):
                kit.read(work, name, None)
            (work / name).unlink()
            (work / name).symlink_to(work / "missing")
            with self.assertRaisesRegex(Invalid, "private_file_permissions"):
                kit.read(work, name, None)

    def test_frozen_schedule_blinding_and_balance(self):
        prepared = kit.prepare(MATERIAL, "invented-1", 1, "synthetic", reviewed=True)
        frozen = prepared["frozen.json"]
        groups = set(frozen["holdout_tasks"])
        self.assertEqual(len(groups), 4)
        info = audit(frozen, prepared["manifest.json"], prepared["families.json"])
        self.assertEqual(info["cross_split_checks"], 1000)
        schedule = prepared["sessions.json"]["pairs"]
        self.assertEqual(len(schedule["training"]), 30)
        self.assertEqual(len(schedule["heldout"]), 24)
        self.assertTrue(all(row["task"] not in groups for row in schedule["training"]))
        self.assertTrue(all(row["task"] in groups for row in schedule["heldout"]))
        self.assertEqual(len({(row["a"], row["b"]) for row in schedule["training"]}), 30)
        for phase in ("training", "heldout"):
            rows = schedule[phase]
            self.assertEqual(sum(row["a"] == row["left"] for row in rows), len(rows) // 2)
        for original, repeated in zip((1, 4, 7), schedule["repeat"]):
            first = schedule["training"][original]
            self.assertEqual((first["a"], first["b"]), (repeated["a"], repeated["b"]))
            self.assertEqual((first["left"], first["right"]), (repeated["right"], repeated["left"]))
        plans = [kit.workflow_plan(MATERIAL, slot) for slot in range(1, 7)]
        sequences = {tuple(row["condition"] for row in plan) for plan in plans}
        self.assertEqual(len(sequences), 6)
        for period in range(3):
            self.assertTrue(all(sum(plan[period]["condition"] == name for plan in plans) == 2
                                for name in kit.CONDITIONS))
        with self.assertRaisesRegex(Invalid, "consent"):
            kit.prepare(MATERIAL, "invented-1", 1, "consented-pilot", reviewed=True)
        with self.assertRaisesRegex(Invalid, "review"):
            kit.prepare(MATERIAL, "invented-1", 1, "consented-pilot", consent=True)

    def call(self, *args, terminal=False):
        output = io.StringIO()
        output.isatty = lambda: terminal
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            return kit.main([str(arg) for arg in args])

    def run_pair_session(self, work, phase, choices):
        # Stub typed lines only. The code renders the actual materials and writes real private outputs.
        with patch("sys.stdin.isatty", return_value=True):
            with patch("builtins.input", side_effect=choices):
                self.assertEqual(self.call("pairs", work, phase, terminal=True), 0)

    def test_rehearsal_attestation_privacy_packet_and_report(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            work = base / "invented"
            preference = base / "style.json"
            kit.save(base, preference.name, {"version": 1, "text": "Prefer briefs with explicit next steps."})
            self.assertEqual(self.call("prepare", work, "--slot", 1, "--participant", "invented",
                                       "--practice-only", "--preference-file", preference), 0)
            self.assertEqual(work.stat().st_mode & 0o777, 0o700)
            self.assertTrue(all(path.stat().st_mode & 0o777 == 0o600 for path in work.iterdir()))
            self.assertEqual(self.call("pairs", work, "heldout"), 2)
            training = ["", *("a",) * 10, "", *("b",) * 10, "", *("tie",) * 9, "q"]
            self.run_pair_session(work, "training", training)
            self.assertEqual(self.call("profiles", work), 0)
            self.assertEqual(self.call("profiles", work), 0)
            plan = load(work / "sessions.json")
            frozen = load(work / "frozen.json")
            training_inputs = load(work / "training.json")
            training_inputs["candidates"] = [row for row in training_inputs["candidates"]
                                             if row["task_id"] in frozen["train_tasks"]]
            profile = load(work / "profile-final.json")
            self.assertEqual(profile, train(training_inputs))
            self.assertFalse((work / "profile-30.json").exists())
            (work / "profile-final.json").unlink()
            kit.save(work, "profile-final.json", train(dict(training_inputs, votes=[])))
            with patch.object(kit, "session") as session:
                self.assertEqual(self.call("pairs", work, "heldout"), 2)
                session.assert_not_called()
            (work / "profile-final.json").unlink()
            self.assertEqual(self.call("profiles", work), 0)
            heldout = ["", *("a",) * 11, "tie", "", *("b",) * 11, "skip"]
            self.run_pair_session(work, "heldout", heldout)
            self.run_pair_session(work, "repeat", ["", "a", "b", "skip"])

            ratings = load(work / "ratings-blank.json")
            ratings["ratings"][0]["scores"] = [0.5] * 4
            kit.save(work, "ratings-filled.json", ratings)
            for position, item in enumerate(plan["workflow"], 1):
                if item["condition"] == "personalized-prompt":
                    self.assertEqual(self.call("workflow-packet", work, "--period", position), 2)
                    task = next(task for task in MATERIAL["tasks"] if task["id"] == item["task"])
                    kit.save(work, f"prompt-order-{position}.json",
                             [row["id"] for row in reversed(task["candidates"])])
                self.assertEqual(self.call("workflow-packet", work, "--period", position), 0)
                packet = load(work / f"packet-{position}.json")
                self.assertEqual(set(packet), {"period", "task_prompt", "candidates"})
                self.assertTrue(all(set(row) == {"option", "text"} for row in packet["candidates"]))

            workflow = kit.workflow_template(plan)
            for row in workflow["assignments"]:
                row.update({"status": "completed", "selection_seconds": 10, "rework_seconds": 20,
                            "edit_turns": 1, "initial_checks": [True, False], "final_checks": [True, False],
                            "final_clarity": 4, "familiarity": 3})
            kit.save(work, "workflow-filled.json", workflow)
            self.assertEqual(self.call("report", work), 2)
            self.assertFalse((work / "labelled.json").exists())
            (work / "workflow-filled.json").unlink()
            for row in workflow["assignments"]:
                row["final_checks"] = [True, True]
            kit.save(work, "workflow-filled.json", workflow)
            profile_path = work / "profile-final.json"
            profile_path.unlink()
            kit.save(work, profile_path.name, train(dict(training_inputs, votes=[])))
            self.assertEqual(self.call("report", work), 2)
            self.assertFalse((work / "labelled.json").exists())
            profile_path.unlink()
            self.assertEqual(self.call("profiles", work), 0)
            packet_path = work / "packet-1.json"
            packet = load(packet_path)
            packet_path.unlink()
            kit.save(work, packet_path.name, dict(packet, task_prompt="A changed task prompt."))
            self.assertEqual(self.call("report", work), 2)
            self.assertFalse((work / "labelled.json").exists())
            packet_path.unlink()
            kit.save(work, packet_path.name, packet)
            source_path = work / "rating.json"
            source = load(source_path)
            substituted = copy.deepcopy(source)
            substituted["candidates"][0]["text"] = "An invented substitute proposal."
            filled_path = work / "ratings-filled.json"
            source_path.unlink()
            filled_path.unlink()
            kit.save(work, source_path.name, substituted)
            kit.save(work, filled_path.name, kit.ratings_template(substituted))
            self.assertEqual(self.call("report", work), 2)
            self.assertFalse((work / "labelled.json").exists())
            source_path.unlink()
            filled_path.unlink()
            kit.save(work, source_path.name, source)
            kit.save(work, filled_path.name, ratings)
            self.assertEqual(self.call("report", work), 0)
            self.assertEqual(self.call("report", work), 0)
            result = load(work / "participant-report.json")
            self.assertEqual(result["evidence_kind"], "synthetic")
            self.assertEqual(result["acquisition_attempts"], 30)
            self.assertFalse(result["training_completed"])
            self.assertEqual(result["decisive"], 20)
            self.assertEqual(result["heldout"]["decisive"], 22)
            self.assertEqual(result["consistency"]["matched"], 3)
            self.assertEqual(result["rubric"]["rated_candidates"], 1)
            budget = next(row for row in result["curves"] if row["comparison_budget"] == 30)
            self.assertEqual(budget["missing"], 1)
            self.assertEqual(budget["tastevector"]["decisive_pairs"], 22)
            expected_votes = [*load(work / "training-session.json")["answers"],
                              *load(work / "heldout-session.json")["answers"]]
            self.assertEqual(load(work / "labelled.json")["votes"], expected_votes)
            self.assertEqual(self.call("aggregate", "--out", base / "aggregate.json", work), 0)
            (work / "participant-report.json").unlink()
            result["curves"].append(result["curves"][0])
            kit.save(work, "participant-report.json", result)
            self.assertEqual(self.call("aggregate", "--out", base / "altered-aggregate.json", work), 2)
            self.assertFalse((base / "altered-aggregate.json").exists())

    def test_declined_instructions_keep_workflow_arm_unavailable(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp).resolve() / "invented"
            self.assertEqual(self.call("prepare", work, "--slot", 1, "--participant", "invented",
                                       "--practice-only"), 0)
            plan = load(work / "sessions.json")
            assignment = next(row for row in plan["workflow"] if row["condition"] == "personalized-prompt")
            task = next(row for row in MATERIAL["tasks"] if row["id"] == assignment["task"])
            period = assignment["period"]
            kit.save(work, f"prompt-order-{period}.json", [row["id"] for row in task["candidates"]])
            self.assertEqual(self.call("workflow-packet", work, "--period", period), 2)
            self.assertFalse((work / f"packet-{period}.json").exists())

    def test_prepare_creates_usable_private_directory_under_restrictive_umask(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp).resolve() / "invented"
            mask = os.umask(0o777)
            try:
                self.assertEqual(self.call("prepare", work, "--slot", 1, "--participant", "invented",
                                           "--practice-only"), 0)
            finally:
                os.umask(mask)
            self.assertEqual(work.stat().st_mode & 0o777, 0o700)

    def test_plan_drift_is_rejected_before_display(self):
        changes = (
            lambda plan: plan["pairs"]["training"][0].update(left="unexpected"),
            lambda plan: plan["pairs"]["heldout"].reverse(),
            lambda plan: plan["pairs"]["repeat"].reverse(),
            lambda plan: plan["workflow"].reverse(),
        )
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp).resolve() / "invented"
            self.assertEqual(self.call("prepare", work, "--slot", 2, "--participant", "invented",
                                       "--practice-only"), 0)
            original = load(work / "sessions.json")
            for mutate in changes:
                modified = copy.deepcopy(original)
                mutate(modified)
                (work / "sessions.json").unlink()
                kit.save(work, "sessions.json", modified)
                with patch.object(kit, "session") as session:
                    self.assertEqual(self.call("pairs", work, "training"), 2)
                    session.assert_not_called()
            wrong_phase = {"sessions_sha256": canonical_digest(original), "phase": "heldout",
                           "attempted": 0, "answers": [], "elapsed_seconds": 0}
            with self.assertRaisesRegex(Invalid, "session_plan"):
                kit.validate_session(original, "training", wrong_phase)

    def test_aggregate_separates_workflow_contrasts_and_censors_missing(self):
        people = []
        for slot in range(1, 6):
            raw = kit.prepare(MATERIAL, f"invented-{slot}", slot, "synthetic", reviewed=True)
            plan = raw["sessions.json"]
            template = kit.workflow_template(plan)
            for row in template["assignments"]:
                duration = {"ordinary": 50, "personalized-prompt": 10, "tastevector": 30}
                row.update(status="completed", selection_seconds=50, rework_seconds=duration[row["condition"]],
                           edit_turns=1, initial_checks=[True, True], final_checks=[True, True],
                           final_clarity=5, familiarity=1)
            people.append({"participant_id": f"invented-{slot}", "slot": slot, "evidence_kind": "synthetic",
                           "workflow": kit.workflow_metrics(plan, template), "questionnaire": kit.questionnaire_template(),
                           "curves": [], "training_completed": True, "teaching_seconds": 50})
        result = kit.aggregate(people)
        self.assertTrue(result["contrasts"]["ordinary"]["unchanged_20_percent_target_met"])
        self.assertAlmostEqual(result["contrasts"]["ordinary"]["median_time_reduction"], .2)
        self.assertAlmostEqual(result["contrasts"]["personalized-prompt"]["median_time_reduction"], -1/3)
        roster = {"version": 1, "slots": [{"slot": participant["slot"], "status": "retained",
                                          "participant_id": participant["participant_id"]} for participant in people]}
        roster["slots"].append({"slot": 6, "status": "withdrawn", "participant_id": None})
        result = kit.aggregate(people, roster)
        self.assertIsNone(result["contrasts"]["ordinary"]["unchanged_20_percent_target_met"])
        self.assertEqual(result["roster"], {"assigned": 6, "retained": 5, "missing": 0,
                                            "withdrawn": 1, "owner_roster_supplied": True})
