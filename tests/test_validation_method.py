import copy
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from contextlib import redirect_stderr

from tastevector import pilot
from tastevector.core import Invalid, canonical_digest, load
from tastevector.extractor import EXTRACTOR_ID, extract_manifest
from tastevector.lifecycle import write_exclusive
from validation.method import benchmark as method


class ValidationMethodTests(unittest.TestCase):
    def setUp(self):
        self.source = {"version": 1, "extractor_id": EXTRACTOR_ID, "candidates": [
            {"id": "incident-a", "task_id": "incident", "text": "Draft incident notes with impact and owner."},
            {"id": "incident-b", "task_id": "incident", "text": "Report timestamps, customer effects, and mitigation."},
            {"id": "packing-a", "task_id": "packing", "text": "Group reference materials by shipment."},
            {"id": "packing-b", "task_id": "packing", "text": "Label each carton before you hand it off."},
            {"id": "search-a", "task_id": "search", "text": "Measure retrieval time on ten sample queries."},
            {"id": "search-b", "task_id": "search", "text": "Track ranking relevance for a controlled sample."},
        ]}
        self.families = {"version": 1, "adjudication_reviewed": True, "tasks": {
            "incident": {"family": "handover", "prompt": "Propose a reporting format for an outage."},
            "packing": {"family": "logistics", "prompt": "Describe how to organize a delivery."},
            "search": {"family": "retrieval", "prompt": "Suggest an evaluation for search behavior."},
        }}
        self.data, self.frozen = self.freeze(self.source)
        self.train_pairs = pilot.candidate_pairs(self.data, self.frozen["train_tasks"])
        self.held_pairs = pilot.candidate_pairs(self.data, self.frozen["holdout_tasks"])
        self.labelled = dict(self.data, votes=[{"a": a, "b": b, "choice": "a"}
                                               for a, b in self.train_pairs + self.held_pairs])
        self.schedule = {"version": 1, "freeze_sha256": canonical_digest(self.frozen),
                         "pairs": [{"a": a, "b": b} for a, b in self.train_pairs]}

    def freeze(self, source):
        data = extract_manifest(source)
        return data, pilot.freeze(data, seed=17, holdout_tasks=1, extractor_id=EXTRACTOR_ID,
                                  source=source, preference={"version": 1, "text": "Prefer illustrative limits."})

    def test_family_review_and_cross_split_duplicate_text(self):
        self.assertEqual(method.audit(self.frozen, self.source, self.families)["cross_split_checks"], 18)
        with self.assertRaisesRegex(Invalid, "validation_extractor_drift|pilot_extractor_mismatch"):
            method.audit(dict(self.frozen, extractor_id="invented-extractor"), self.source, self.families)
        families = copy.deepcopy(self.families)
        families["tasks"][self.frozen["holdout_tasks"][0]]["family"] = families["tasks"][self.frozen["train_tasks"][0]]["family"]
        with self.assertRaisesRegex(Invalid, "validation_related_family"):
            method.audit(self.frozen, self.source, families)
        for suffix, error in (("", "exact"), (" Tomorrow.", "near")):
            changed = copy.deepcopy(self.source)
            source_by_id = {row["id"]: row for row in changed["candidates"]}
            text = "Outline an intended migration, including access, review, rollback, staffing, monitoring, ownership, and communication."
            source_by_id[self.train_pairs[0][0]]["text"] = text
            source_by_id[self.held_pairs[0][0]]["text"] = text + suffix
            _, frozen = self.freeze(changed)
            with self.assertRaisesRegex(Invalid, "validation_cross_split_" + error + "_content"):
                method.audit(frozen, changed, self.families)

    def test_schedule_limits_attempts_and_rejects_heldout_pair(self):
        order = method.ordered_pairs(self.frozen, self.labelled, self.schedule, 1, "scheduled")
        report = method.numerical(self.frozen, self.labelled, order, "scheduled")
        self.assertEqual(report["heldout"]["decisive"], 1)
        self.assertEqual(report["curves"][0]["requests"], 1)
        self.assertFalse(report["curves"][0]["budget_reached"])
        self.assertEqual(report["curves"][-1]["comparison_budget"], 40)
        self.assertTrue(report["curves"][-1]["exploratory"])
        a, b = self.held_pairs[0]
        changed = dict(self.schedule, pairs=[{"a": a, "b": b}])
        with self.assertRaisesRegex(Invalid, "validation_schedule_pair"):
            method.ordered_pairs(self.frozen, self.labelled, changed, None, "scheduled")

    def test_real_40_request_replay_is_exploratory(self):
        data = {"version": 1, "scope": "sample", "rubric_id": "provided-v1", "features": ["detail"],
                "votes": [], "candidates": [
                    {"id": f"c{task}{candidate}", "task_id": f"task{task}", "features": [candidate / 3]}
                    for task in range(10) for candidate in range(4)]}
        frozen = pilot.freeze(data, seed=17, holdout_tasks=3)
        labelled = dict(data, votes=[{"a": a, "b": b, "choice": "a"}
                                     for a, b in pilot.candidate_pairs(data, frozen["train_tasks"] + frozen["holdout_tasks"])])
        order = method.ordered_pairs(frozen, labelled, None, None, "random")
        final = method.numerical(frozen, labelled, order, "random")["curves"][-1]
        self.assertEqual(final["requests"], 40)
        self.assertEqual(final["decisive"], 40)
        self.assertTrue(final["budget_reached"])
        self.assertTrue(final["exploratory"])

    def test_consented_schedule_requires_actual_attempts_and_rejects_future_votes(self):
        frozen = dict(self.frozen, evidence_kind="consented-pilot", consent_asserted=True)
        schedule = dict(self.schedule, freeze_sha256=canonical_digest(frozen))
        self.assertEqual(method.ordered_pairs(frozen, self.data, schedule, None, "scheduled", preregister=True),
                         self.train_pairs)
        with self.assertRaisesRegex(Invalid, "validation_explicit_attempted_count_required"):
            method.ordered_pairs(frozen, self.labelled, schedule, None, "scheduled")
        with self.assertRaisesRegex(Invalid, "validation_observed_outside_attempted_prefix"):
            method.ordered_pairs(frozen, self.labelled, schedule, 1, "scheduled")
        self.assertEqual(method.ordered_pairs(frozen, self.data, schedule, 0, "scheduled"), [])
        partial = dict(self.labelled, votes=self.labelled["votes"][:1] + self.labelled["votes"][-1:])
        order = method.ordered_pairs(frozen, partial, schedule, 2, "scheduled")
        _, counts = method.prefix(partial, frozen, order, 5)
        self.assertEqual((counts["requests"], counts["missing"], counts["decisive"]), (2, 1, 1))

    def test_matched_payloads_exclude_heldout_labels_and_score_side_mapping(self):
        bundle = method.make_requests(self.frozen, self.labelled, self.source, self.families,
                                      self.train_pairs, 5, "random")
        data = copy.deepcopy(self.labelled)
        data["votes"][-1]["choice"] = "b"
        self.assertEqual(bundle, method.make_requests(self.frozen, data, self.source, self.families,
                                                     self.train_pairs, 5, "random"))
        generic, instructions, feedback = [method.render(bundle, row) for row in bundle["requests"]]
        with self.assertRaisesRegex(Invalid, "validation_request_mode"):
            method.render(bundle, dict(bundle["requests"][0], mode="unknown"))
        self.assertEqual(generic["options"], instructions["options"])
        self.assertEqual(generic["options"], feedback["options"])
        self.assertNotIn("preference_instructions", generic)
        self.assertNotIn("feedback_examples", generic)
        self.assertNotIn("feedback_examples", instructions)
        self.assertNotIn("preference_instructions", feedback)
        self.assertEqual(len(feedback["feedback_examples"]), bundle["training_counts"]["decisive"])
        self.assertTrue(set(generic["options"].values()).isdisjoint(
            text for row in feedback["feedback_examples"] for text in row["options"].values()))
        request = bundle["requests"][0]
        result = {"request_id": request["id"], "prompt_sha256": request["prompt_sha256"], "status": "completed",
                  "response": "B" if request["swapped"] else "A", "latency_ms": 12,
                  "input_tokens": 100, "output_tokens": 1}
        observations = {"version": 1, "requests_sha256": canonical_digest(bundle), "run_kind": "local",
                        "model_id": "invented-smoke-record", "model_revision": "example",
                        "settings": {"seed": 17}, "evidence_kind": "synthetic-test", "observations": [result]}
        scores = method.score_observations(self.frozen, self.labelled, bundle, observations)["modes"]
        self.assertEqual(scores["generic"]["correct"], 1)
        self.assertEqual(scores["generic"]["wrong_nonabstained"], 0)
        self.assertEqual(scores["generic"]["measurements"]["latency_ms"]["median"], 12)
        self.assertEqual(scores["instructions"]["missing_predictions"], 1)
        result["prompt_sha256"] = "0" * 64
        with self.assertRaisesRegex(Invalid, "validation_prompt_drift"):
            method.score_observations(self.frozen, self.labelled, bundle, observations)

    def test_requests_cli_rejects_heldout_labels_before_writing(self):
        with TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            flags = []
            for name, value in (("freeze", self.frozen), ("manifest", self.source),
                                ("families", self.families), ("data", self.labelled)):
                path = base / name
                write_exclusive(path, value)
                flags.extend(("--" + name, str(path)))
            output = base / "requests"
            with redirect_stderr(io.StringIO()) as errors:
                code = method.main(["requests", *flags, "--budget", "5", "--out", str(output)])
            self.assertEqual(code, 2)
            self.assertIn("validation_requests_contain_heldout_labels", errors.getvalue())
            self.assertFalse(output.exists())

    def test_writing_fixture_cli_prepares_all_modes_and_audited_heldout_pairs(self):
        with TemporaryDirectory() as directory:
            work = Path(directory).resolve() / "fixture"
            self.assertEqual(method.main(["synthetic-text", "--out", str(work)]), 0)
            frozen = load(work / "frozen.json")
            training = load(work / "training.json")
            labelled = load(work / "labelled.json")
            groups = pilot.validate_data(training)
            self.assertTrue(all(groups[vote["a"]]["task_id"] in frozen["train_tasks"] for vote in training["votes"]))
            self.assertEqual(len(labelled["votes"]) - len(training["votes"]), 24)
            self.assertEqual(load(work / "audit.json")["cross_split_checks"], 1000)
            flags = []
            for name in ("freeze", "manifest", "families", "audit-record"):
                basename = {"freeze": "frozen", "audit-record": "audit"}.get(name, name)
                flags.extend(("--" + name, str(work / (basename + ".json"))))
            requests = work / "requests.json"
            self.assertEqual(method.main(["requests", *flags, "--data", str(work / "training.json"),
                                          "--budget", "20", "--out", str(requests)]), 0)
            bundle = pilot.load_document(requests)
            self.assertEqual(len(bundle["requests"]), 72)
            for index, request in enumerate(bundle["requests"][:3]):
                result = work / f"rendered-{index}.json"
                self.assertEqual(method.main(["render", "--requests", str(requests), "--id", request["id"],
                                              "--out", str(result)]), 0)
                self.assertEqual(canonical_digest(load(result)), request["prompt_sha256"])
            report = work / "report.json"
            self.assertEqual(method.main(["report", *flags, "--data", str(work / "labelled.json"),
                                          "--out", str(report)]), 0)
            self.assertEqual(load(report)["model_runs"], [])

    def test_declined_instructions_still_permits_matched_requests_and_scoring(self):
        with TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            frozen = dict(self.frozen, preference_text=None)
            training = dict(self.data, votes=self.labelled["votes"][:len(self.train_pairs)])
            flags = []
            for name, value in (("freeze", frozen), ("manifest", self.source), ("families", self.families),
                                ("data", training)):
                path = base / name
                write_exclusive(path, value)
                flags.extend(("--" + name, str(path)))
            requests = base / "requests"
            self.assertEqual(method.main(["requests", *flags, "--budget", "5", "--out", str(requests)]), 0)
            bundle = pilot.load_document(requests)
            generic, feedback = bundle["requests"]
            self.assertEqual([row["mode"] for row in bundle["requests"]], ["generic", "feedback"])
            self.assertEqual(generic["pair"], feedback["pair"])
            self.assertEqual(generic["options"], feedback["options"])
            observations = {"version": 1, "requests_sha256": canonical_digest(bundle), "run_kind": "local",
                            "model_id": "invented-smoke-record", "model_revision": "example",
                            "settings": {"seed": 17}, "evidence_kind": "synthetic-test", "observations": []}
            scores = method.score_observations(frozen, self.labelled, bundle, observations)["modes"]
            self.assertEqual({mode: stats["decisive_pairs"] for mode, stats in scores.items()},
                             {"generic": 1, "instructions": 1, "feedback": 1})
            self.assertEqual(scores["instructions"]["status"], "unavailable_missing_preference_instructions")
            self.assertIsNone(scores["instructions"]["accuracy"])
            self.assertEqual(scores["feedback"]["missing_predictions"], 1)

            forged = base / "forged"
            write_exclusive(forged, dict(bundle, requests=[dict(generic, mode="instructions")]))
            output = base / "prompt"
            with redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(method.main(["render", "--requests", str(forged), "--id", generic["id"],
                                              "--out", str(output)]), 2)
            self.assertIn("validation_preference_instructions_unavailable", errors.getvalue())
            self.assertFalse(output.exists())

    def test_consented_artifacts_require_private_reads_and_writes(self):
        with TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            frozen = dict(self.frozen, evidence_kind="consented-pilot", consent_asserted=True)
            data = dict(self.data, votes=self.labelled["votes"][:len(self.train_pairs)])
            schedule = dict(self.schedule, freeze_sha256=canonical_digest(frozen))
            flags = []
            for name, value in (("freeze", frozen), ("manifest", self.source), ("families", self.families),
                                ("data", data), ("schedule", schedule)):
                path = base / name
                write_exclusive(path, value)
                flags.extend(("--" + name, str(path)))
            identity = method.audit(frozen, self.source, self.families)
            write_exclusive(base / "audit", dict(identity, schedule_sha256=canonical_digest(schedule)))
            flags.extend(("--audit-record", str(base / "audit"), "--attempted", str(len(self.train_pairs))))
            wide = base / "shared"
            wide.mkdir(mode=0o755)
            wide.chmod(0o755)
            checkout = base / "checkout"
            checkout.mkdir(mode=0o700)
            (checkout / ".git").write_text("synthetic marker")
            for bad in (wide, checkout):
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(method.main(["requests", *flags, "--budget", "5",
                                                  "--out", str(bad / "requests")]), 2)
            requests = base / "requests"
            (base / "data").chmod(0o644)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(method.main(["requests", *flags, "--budget", "5", "--out", str(requests)]), 2)
            (base / "data").chmod(0o600)
            self.assertEqual(method.main(["requests", *flags, "--budget", "5", "--out", str(requests)]), 0)
            bundle = pilot.load_document(requests)
            self.assertEqual(bundle["evidence_kind"], "consented-pilot")
            self.assertFalse(bundle["eligible_for_external_synthetic_review"])
            render_flags = ["render", "--requests", str(requests), "--id", bundle["requests"][0]["id"]]
            for bad in (wide, checkout):
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(method.main([*render_flags, "--out", str(bad / "prompt")]), 2)
            self.assertEqual(method.main([*render_flags, "--out", str(base / "prompt")]), 0)
            requests.chmod(0o644)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(method.main([*render_flags, "--out", str(base / "unreadable-prompt")]), 2)

    def test_invalid_freeze_object_is_rejected_before_loading_other_inputs(self):
        with TemporaryDirectory() as directory:
            path = Path(directory).resolve() / "invalid.json"
            write_exclusive(path, [])
            with redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(method.main(["audit", "--freeze", str(path), "--manifest",
                                              "unused", "--families", "unused"]), 2)
            self.assertIn("pilot_freeze_keys", errors.getvalue())

    def test_consented_counterfactual_replay_cannot_generate_model_requests(self):
        with TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            frozen = dict(self.frozen, evidence_kind="consented-pilot", consent_asserted=True)
            data = dict(self.data, votes=self.labelled["votes"][:len(self.train_pairs)])
            identity = dict(method.audit(frozen, self.source, self.families), schedule_sha256=None)
            flags = []
            for name, value in (("freeze", frozen), ("manifest", self.source), ("families", self.families),
                                ("data", data), ("audit-record", identity)):
                path = base / name
                write_exclusive(path, value)
                flags.extend(("--" + name, str(path)))
            with redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(method.main(["requests", *flags, "--budget", "5",
                                              "--out", str(base / "requests")]), 2)
            self.assertIn("validation_schedule_required_for_pilot", errors.getvalue())
            self.assertFalse((base / "requests").exists())
            self.assertEqual(method.main(["report", *flags, "--out", str(base / "report")]), 0)
            self.assertEqual(load(base / "report")["strategy"], "random")
            with redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(method.main(["report", *flags, "--run", "requests", "observations",
                                              "--out", str(base / "with-runs")]), 2)
            self.assertIn("validation_schedule_required_for_pilot", errors.getvalue())
