"""Synthetic profile interchange and optional score explanations."""
import copy
import getpass
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tastevector import __version__
from tastevector.cli import main
from tastevector.core import (Invalid, load, rank, train, validate_portable_profile)
from tastevector.lifecycle import Store, import_profile, write_exclusive

ROOT = Path(__file__).resolve().parents[1]


class TestPortability(unittest.TestCase):
    def setUp(self):
        self.data = load(ROOT / "examples/feedback.json")
        self.new = load(ROOT / "examples/candidates.json")
        self.profile = train(self.data)

    def v1(self):
        profile = copy.deepcopy(self.profile)
        profile["version"] = 1
        del profile["algorithm"]
        del profile["provenance"]
        return profile

    def test_standalone_profile_contract_rejects_malformed_fields(self):
        self.assertEqual(validate_portable_profile(self.profile), self.profile)
        self.assertEqual(validate_portable_profile(self.v1()), self.v1())
        for replacement in ({"version": True}, {"version": 3}, {"scope": "invalid scope"},
                            {"rubric_id": True}, {"features": []}, {"features": ["duplicate", "duplicate"]},
                            {"features": ["bad feature"]}, {"weights": [True] * 4},
                            {"tasks": True}, {"extra": "unknown field"}):
            with self.subTest(replacement=replacement), self.assertRaises(Invalid):
                validate_portable_profile(dict(self.profile, **replacement))
        with self.assertRaises(Invalid):
            validate_portable_profile([])

    def test_v1_v2_import_roundtrip_and_rank_compatibility(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            for profile in (self.v1(), self.profile):
                version = profile["version"]
                source, destination = directory / f"v{version}.json", directory / f"copy-v{version}.json"
                write_exclusive(source, profile)
                result = import_profile(source, destination)
                self.assertEqual(result["imported_version"], version)
                self.assertFalse(result["managed_store"])
                self.assertEqual(load(destination), profile)
                self.assertEqual(destination.stat().st_mode & 0o777, 0o600)
                self.assertEqual(rank(load(destination), self.new, "unseen"),
                                 rank(self.profile, self.new, "unseen"))
                with self.assertRaises(FileExistsError):
                    import_profile(source, destination)

    def test_import_rejects_public_symlink_and_invalid_source_before_writing(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            source, destination = directory / "source.json", directory / "out.json"
            write_exclusive(source, self.profile)
            source.chmod(0o644)
            with self.assertRaisesRegex(Invalid, "permissions"):
                import_profile(source, destination)
            self.assertFalse(destination.exists())
            source.chmod(0o600)
            link = directory / "link.json"
            link.symlink_to(source)
            with self.assertRaisesRegex(Invalid, "permissions"):
                import_profile(link, destination)
            source.write_text('{"version":2,"version":2}')
            with self.assertRaisesRegex(Invalid, "duplicate_key"):
                import_profile(source, destination)
            self.assertFalse(destination.exists())

    def test_export_import_is_detached_from_managed_store(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            store = Store(directory / "store")
            store.ingest(self.new)
            pair = store.comparison("unseen")
            store.vote(pair, "a", consent=True)
            store.rebuild()
            source, detached = directory / "export.json", directory / "import.json"
            store.export(source, "profile", confirm=True)
            import_profile(source, detached)
            imported = load(detached)
            store.correct(pair["pair"]["a"], pair["pair"]["b"], "b")
            self.assertEqual(load(detached), imported)
            self.assertEqual(store.inspect()["profile_status"], "rebuild_required")
            with self.assertRaisesRegex(Invalid, "rebuild_required"):
                store.predict(self.new, "unseen")
            self.assertTrue(rank(imported, self.new, "unseen")["abstain"])

    def test_optional_explanation_matches_score_gap_and_preserves_default(self):
        original = rank(self.profile, self.new, "unseen")
        explained = rank(self.profile, self.new, "unseen", explain=True)
        explanation = explained.pop("explanation")
        self.assertEqual(explained, original)
        self.assertEqual(explanation["top_scored_id"], original["ranking"][0]["id"])
        self.assertEqual(explanation["runner_up_id"], original["ranking"][1]["id"])
        self.assertEqual(explanation["preferred_id"], original["preferred_id"])
        self.assertFalse(explanation["abstain"])
        self.assertAlmostEqual(sum(row["contribution"] for row in explanation["contributions"]),
                               explanation["score_difference"], places=14)
        by = {candidate["id"]: candidate for candidate in self.new["candidates"]}
        for index, row in enumerate(explanation["contributions"]):
            self.assertEqual(row["feature"], self.profile["features"][index])
            self.assertEqual(row["contribution"], self.profile["weights"][index] * (
                by[explanation["top_scored_id"]]["features"][index] -
                by[explanation["runner_up_id"]]["features"][index]))

    def test_abstention_tie_and_single_candidate_explanations(self):
        cold = train(dict(self.data, votes=[]))
        explanation = rank(cold, self.new, "unseen", explain=True)["explanation"]
        self.assertTrue(explanation["abstain"])
        self.assertIsNone(explanation["preferred_id"])
        self.assertEqual(explanation["reason"], "insufficient_feedback")
        self.assertEqual(explanation["score_difference"], 0)
        single = dict(self.new, candidates=self.new["candidates"][:1])
        explanation = rank(self.profile, single, "unseen", explain=True)["explanation"]
        self.assertTrue(explanation["abstain"])
        self.assertIsNone(explanation["preferred_id"])
        self.assertIsNone(explanation["runner_up_id"])
        self.assertIsNone(explanation["score_difference"])
        self.assertEqual(explanation["contributions"], [])
        self.assertEqual(explanation["reason"], "too_few_candidates")

    def test_cli_import_and_rank_explain(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            source, destination = directory / "source.json", directory / "imported.json"
            write_exclusive(source, self.profile)
            output = io.StringIO()
            with patch("sys.stdout", output):
                self.assertEqual(main(["import-profile", "--profile", str(source), "--out", str(destination)]), 0)
            self.assertNotIn("weights", output.getvalue())
            output = io.StringIO()
            with patch("sys.stdout", output):
                self.assertEqual(main(["rank", "--profile", str(destination), "--data", str(ROOT / "examples/candidates.json"),
                                       "--task", "unseen", "--explain"]), 0)
            self.assertIn("explanation", json.loads(output.getvalue()))

    def test_cli_version_and_help(self):
        for flags in (["--version"], ["--help"], ["rank", "--help"]):
            output = io.StringIO()
            with patch("sys.stdout", output), self.assertRaises(SystemExit) as caught:
                main(flags)
            self.assertEqual(caught.exception.code, 0)
            if flags == ["--version"]:
                self.assertEqual(output.getvalue().strip(), "TasteVector " + __version__)
            elif flags == ["--help"]:
                self.assertIn("import-profile", output.getvalue())
                self.assertIn("teach explicit choices", output.getvalue())
            else:
                self.assertIn("--explain", output.getvalue())

    def test_hidden_correction_reason_is_recorded_without_printing(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            store = Store(directory / "store")
            store.ingest(self.new)
            pair = store.comparison("unseen")
            store.vote(pair, "a", consent=True)
            output, errors = io.StringIO(), io.StringIO()
            flags = ["correct", "--store", str(store.path), "--a", pair["pair"]["a"],
                     "--b", pair["pair"]["b"], "--choice", "tie", "--prompt-reason"]
            with patch("sys.stdout", output), patch("sys.stderr", errors), \
                    patch("sys.stdin.isatty", return_value=True), patch.object(output, "isatty", return_value=True), \
                    patch("getpass.getpass", return_value="synthetic private reason"):
                self.assertEqual(main(flags), 0)
            self.assertNotIn("synthetic private reason", output.getvalue() + errors.getvalue())
            self.assertEqual(store.inspect(feedback=True)["feedback"][0]["reason"], "synthetic private reason")
            with patch("sys.stdout", io.StringIO()), patch("sys.stderr", io.StringIO()):
                self.assertEqual(main(flags), 2)

    def test_cancelled_hidden_reason_preserves_feedback(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = Store(Path(temporary).resolve() / "store")
            store.ingest(self.new)
            comparison = store.comparison("unseen")
            store.vote(comparison, "a", consent=True)
            before = store.inspect(feedback=True)
            output = io.StringIO()
            with patch("sys.stdout", output), patch("sys.stderr", io.StringIO()), \
                    patch("sys.stdin.isatty", return_value=True), patch.object(output, "isatty", return_value=True), \
                    patch("getpass.getpass", side_effect=EOFError):
                self.assertEqual(main([
                    "correct", "--store", str(store.path), "--a", comparison["pair"]["a"],
                    "--b", comparison["pair"]["b"], "--choice", "b", "--prompt-reason"]), 2)
            self.assertEqual(before, store.inspect(feedback=True))

    def test_store_ranking_explanation_matches_detached_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = Store(Path(temporary).resolve() / "store")
            store.ingest(self.new)
            comparison = store.comparison("unseen")
            store.vote(comparison, "a", consent=True)
            store.rebuild()
            with store.locked():
                profile = store.read()["profile"]
            self.assertEqual(store.predict(self.new, "unseen", explain=True),
                             rank(profile, self.new, "unseen", explain=True))

    def test_hidden_reason_aborts_before_echo_fallback_reads_input(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = Store(Path(temporary).resolve() / "store")
            store.ingest(self.new)
            comparison = store.comparison("unseen")
            store.vote(comparison, "a", consent=True)
            before = store.inspect(feedback=True)
            output, errors = io.StringIO(), io.StringIO()
            def unavailable_hidden_input(prompt):
                return getpass.fallback_getpass(prompt, stream=io.StringIO())
            with patch("sys.stdout", output), patch("sys.stderr", errors), \
                    patch("sys.stdin.isatty", return_value=True), patch.object(output, "isatty", return_value=True), \
                    patch("getpass.getpass", side_effect=unavailable_hidden_input), \
                    patch("getpass._raw_input", side_effect=AssertionError("echoed input read")) as reader:
                self.assertEqual(main([
                    "correct", "--store", str(store.path), "--a", comparison["pair"]["a"],
                    "--b", comparison["pair"]["b"], "--choice", "b", "--prompt-reason"]), 2)
            reader.assert_not_called()
            self.assertIn("hidden_reason_unavailable", errors.getvalue())
            self.assertEqual(before, store.inspect(feedback=True))
