import copy
from concurrent.futures import ThreadPoolExecutor
import getpass
import io
import json
import os
import stat
from itertools import combinations, islice
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tastevector.cli import format_comparison, main
from tastevector.core import Invalid, load, train
from tastevector.lifecycle import Store, validate_state

ROOT = Path(__file__).resolve().parents[1]


class TestLifecycle(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name).resolve()
        self.store = Store(self.directory / "feedback")
        self.data = load(ROOT / "examples/candidates.json")
        self.texts = {"version": 1, "extractor_id": "synthetic-v1",
                      "candidates": [dict(id=c["id"], task_id=c["task_id"],
                                          text="Synthetic writing " + c["id"])
                                     for c in self.data["candidates"]]}
        self.store.ingest(self.data, self.texts)

    def vote(self, choice="a"):
        comparison = self.store.comparison("unseen", self.texts)
        self.store.vote(comparison, choice, consent=True)
        return comparison

    def state(self):
        with self.store.locked():
            return self.store.read()

    def test_lifecycle_rebuild_correction_forget(self):
        comparison = self.vote()
        self.store.rebuild()
        first = self.state()["profile"]
        self.assertEqual(first, train(self.state()["dataset"]))
        self.store.rebuild()
        self.assertEqual(first, self.state()["profile"])
        pair = comparison["pair"]
        self.store.correct(pair["b"], pair["a"], "a", "Changed my choice")
        self.assertIsNone(self.state()["profile"])
        self.assertEqual(self.state()["feedback"][0]["corrections"], 1)
        self.assertEqual(self.state()["dataset"]["votes"][0]["choice"], "b")
        with self.assertRaisesRegex(Invalid, "rebuild"):
            self.store.predict(self.data, "unseen")
        with self.assertRaisesRegex(Invalid, "confirmation"):
            self.store.forget(pair["a"], pair["b"])
        self.store.forget(pair["a"], pair["b"], confirm=True)
        self.assertEqual(self.store.inspect()["comparisons"], 0)
        self.store.forget(confirm=True)
        self.assertFalse((self.store.path / "state.json").exists())

    def test_tie_skip_side_order_and_provenance(self):
        for choice in ("tie", "skip"):
            self.vote(choice)
        state = self.state()
        self.assertEqual([v["choice"] for v in state["dataset"]["votes"]], ["tie", "skip"])
        self.assertEqual(train(state["dataset"])["decisive_votes"], 0)
        self.assertEqual(state["feedback"][0]["source"], "owner-terminal")
        self.assertTrue(state["feedback"][0]["consent"])
        self.assertNotIn("Synthetic writing", json.dumps(state))
        self.assertNotEqual(state["feedback"][0]["display_order"],
                            state["feedback"][1]["display_order"])
        comparison = self.store.comparison("unseen", self.texts)
        comparison["order"] = [comparison["pair"]["b"], comparison["pair"]["a"]]
        self.store.vote(comparison, "a", consent=True)
        self.assertEqual(self.state()["dataset"]["votes"][-1]["choice"], "b")
        self.assertIsNone(self.store.comparison("unseen", self.texts))

    def test_stale_comparison_duplicate_and_consent(self):
        comparison = self.store.comparison("unseen", self.texts)
        with self.assertRaisesRegex(Invalid, "consent"):
            self.store.vote(comparison, "a")
        self.store.vote(comparison, "a", consent=True)
        with self.assertRaisesRegex(Invalid, "stale"):
            self.store.vote(comparison, "a", consent=True)
        comparison = self.store.comparison("unseen", self.texts)
        comparison["pair"] = {"a": "brief", "b": "brief"}
        with self.assertRaises(Invalid):
            self.store.vote(comparison, "a", consent=True)

    def test_snapshots_and_input_boundaries(self):
        changed = copy.deepcopy(self.texts)
        changed["candidates"][0]["text"] = "Changed writing"
        with self.assertRaisesRegex(Invalid, "snapshot"):
            self.store.ingest(self.data, changed)
        with self.assertRaisesRegex(Invalid, "snapshot"):
            self.store.comparison("unseen", changed)
        with self.assertRaisesRegex(Invalid, "snapshot"):
            self.store.comparison("unseen")
        bad = copy.deepcopy(self.texts)
        bad["candidates"][0]["text"] = "\x1b[31mterminal escape"
        with self.assertRaisesRegex(Invalid, "candidate_text"):
            self.store.ingest(self.data, bad)
        with self.assertRaisesRegex(Invalid, "feedback_reason"):
            self.store.vote(self.store.comparison("unseen", self.texts), "a",
                            reason="x" * 1001, consent=True)
        bad_data = copy.deepcopy(self.data)
        bad_data["votes"] = [{"a": "brief", "b": "middle", "choice": "a"}]
        with self.assertRaisesRegex(Invalid, "unvoted"):
            self.store.ingest(bad_data)

    def test_private_paths_and_permissions(self):
        self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.store.path / "state.json").stat().st_mode & 0o777, 0o600)
        checkout = self.directory / "synthetic-checkout"
        checkout.mkdir()
        (checkout / ".git").mkdir()
        (checkout / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
        with self.assertRaisesRegex(Invalid, "outside_repository"):
            Store(checkout / "private" / "forbidden")
        link = self.directory / "link"
        link.symlink_to(self.store.path, target_is_directory=True)
        with self.assertRaisesRegex(Invalid, "symlink"):
            Store(link)
        loop = self.directory / "loop"
        loop.symlink_to(loop, target_is_directory=True)
        with self.assertRaisesRegex(Invalid, "symlink"):
            Store(loop)
        os.chmod(self.store.path / "state.json", 0o644)
        with self.assertRaisesRegex(Invalid, "permissions"):
            self.store.inspect()

    def test_new_private_paths_have_exact_modes_under_restrictive_umask(self):
        store = Store(self.directory / "restrictive")
        export = self.directory / "profile.json"
        previous = os.umask(0o777)
        try:
            store.ingest(self.data, self.texts)
            store.rebuild()
            store.export(export, "profile", confirm=True)
        finally:
            os.umask(previous)
        self.assertEqual(stat.S_IMODE(store.path.stat().st_mode), 0o700)
        for path in (store.path / "lock", store.path / "state.json", export):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(store.inspect()["profile_status"], "ready")

    def test_ingest_leaves_existing_store_and_lock_modes_unchanged(self):
        self.store.path.chmod(0o755)
        with self.assertRaisesRegex(Invalid, "private_store_permissions"):
            self.store.ingest(self.data, self.texts)
        self.assertEqual(stat.S_IMODE(self.store.path.stat().st_mode), 0o755)
        self.store.path.chmod(0o700)
        lock = self.store.path / "lock"
        lock.chmod(0o644)
        with self.assertRaisesRegex(Invalid, "private_file_permissions"):
            self.store.ingest(self.data, self.texts)
        self.assertEqual(stat.S_IMODE(lock.stat().st_mode), 0o644)

    def test_atomic_failure_preserves_state_and_profile(self):
        self.vote()
        self.store.rebuild()
        before = (self.store.path / "state.json").read_bytes()
        comparison = self.store.comparison("unseen", self.texts)
        with patch("tastevector.lifecycle.os.replace", side_effect=OSError("synthetic failure")):
            with self.assertRaises(OSError):
                self.store.vote(comparison, "skip", consent=True)
        self.assertEqual(before, (self.store.path / "state.json").read_bytes())
        self.assertEqual(list(self.store.path.glob(".pending-*")), [])

    def test_ingest_preserves_dangling_state_symlink(self):
        store = Store(self.directory / "other")
        store.path.mkdir(mode=0o700)
        path = store.path / "state.json"
        path.symlink_to(self.directory / "missing.json")
        with self.assertRaisesRegex(Invalid, "private_file_permissions"):
            store.ingest(self.data, self.texts)
        self.assertTrue(path.is_symlink())

    def test_store_validation_migration_and_profile_tamper(self):
        state = self.state()
        state["version"] = 2
        with self.assertRaisesRegex(Invalid, "store_version"):
            validate_state(state)
        state = self.state()
        state["snapshots"]["brief"]["snapshot_id"] = "0" * 64
        with self.assertRaisesRegex(Invalid, "snapshot"):
            validate_state(state)
        self.vote()
        state = self.state()
        state["feedback"][0]["display_order"] = ["brief", None]
        with self.assertRaisesRegex(Invalid, "feedback_order"):
            validate_state(state)
        self.store.rebuild()
        for key in ("dataset_sha256", "candidates_sha256"):
            with self.subTest(digest=key):
                state = self.state()
                state["profile"]["provenance"][key] = "0" * 64
                with self.assertRaisesRegex(Invalid, "stale_profile"):
                    validate_state(state)

    def test_export_is_exclusive_private_and_explicit(self):
        path = self.directory / "profile.json"
        with self.assertRaisesRegex(Invalid, "confirmation"):
            self.store.export(path, "profile")
        self.store.rebuild()
        self.store.export(path, "profile", confirm=True)
        self.assertEqual(load(path), self.state()["profile"])
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            self.store.export(path, "profile", confirm=True)
        self.assertNotIn("feedback", self.store.inspect())

    def test_cli_terminal_teach_and_followup(self):
        manifest_path = self.directory / "texts.json"
        manifest_path.write_text(json.dumps(self.texts))
        output = io.StringIO()
        with patch("sys.stdin.isatty", return_value=True), patch("sys.stdout", output), \
                patch.object(output, "isatty", return_value=True), \
                patch("builtins.input", side_effect=["invalid", "tie"]), \
                patch("getpass.getpass", return_value="synthetic reason"):
            code = main(["compare", "--store", str(self.store.path), "--task", "unseen",
                         "--manifest", str(manifest_path), "--consent", "--limit", "1"])
        self.assertEqual(code, 0)
        self.assertIn("Synthetic writing", output.getvalue())
        self.assertEqual(self.store.inspect()["comparisons"], 1)
        self.assertNotIn("synthetic reason", output.getvalue())
        self.assertEqual(self.store.inspect(feedback=True)["feedback"][0]["reason"], "synthetic reason")
        with patch("sys.stdout", io.StringIO()):
            self.assertEqual(main(["rebuild", "--store", str(self.store.path)]), 0)
            self.assertEqual(main(["next", "--store", str(self.store.path), "--task", "unseen"]), 0)
            self.assertEqual(main(["forget", "--store", str(self.store.path), "--all", "--confirm"]), 0)

    def test_cli_compare_aborts_when_echo_cannot_be_disabled(self):
        manifest_path = self.directory / "texts.json"
        manifest_path.write_text(json.dumps(self.texts))
        output, errors = io.StringIO(), io.StringIO()
        with patch("sys.stdin.isatty", return_value=True), patch("sys.stdout", output), \
                patch.object(output, "isatty", return_value=True), patch("sys.stderr", errors), \
                patch("builtins.input", side_effect=["a"]), \
                patch("getpass.getpass", side_effect=getpass.GetPassWarning):
            code = main(["compare", "--store", str(self.store.path), "--task", "unseen",
                         "--manifest", str(manifest_path), "--consent", "--limit", "1"])
        self.assertEqual(code, 2)
        self.assertIn("hidden_reason_unavailable", errors.getvalue())
        self.assertEqual(self.store.inspect()["comparisons"], 0)

    def test_cli_rejects_nonterminal_without_printing_text(self):
        output, errors = io.StringIO(), io.StringIO()
        with patch("sys.stdout", output), patch("sys.stderr", errors):
            code = main(["compare", "--store", str(self.store.path), "--task", "unseen", "--consent"])
        self.assertEqual(code, 2)
        self.assertNotIn("Synthetic writing", output.getvalue())
        self.assertIn("terminal", errors.getvalue())

    def test_ingest_tasks_and_manifest_subset(self):
        second = copy.deepcopy(self.data)
        second_texts = copy.deepcopy(self.texts)
        for candidate in second["candidates"]:
            candidate["id"] += "-second"
            candidate["task_id"] = "second"
        for candidate in second_texts["candidates"]:
            candidate["id"] += "-second"
            candidate["task_id"] = "second"
        self.store.ingest(second, second_texts)
        self.assertEqual(self.store.inspect()["candidates"], 6)
        self.assertIsNotNone(self.store.comparison("unseen", self.texts))
        self.assertIsNotNone(self.store.comparison("second", second_texts))
        self.store.rebuild()
        more = copy.deepcopy(second)
        more_texts = copy.deepcopy(second_texts)
        more_texts["extractor_id"] = "other-v1"
        with self.assertRaisesRegex(Invalid, "extractor_mismatch"):
            self.store.ingest(more, more_texts)

    def test_numeric_candidates_reject_unregistered_display_text(self):
        store = Store(self.directory / "numeric")
        store.ingest(self.data)
        with self.assertRaisesRegex(Invalid, "unbound_display_text"):
            store.comparison("unseen", self.texts)

    def test_delete_reingest_invalidates_old_comparison(self):
        comparison = self.store.comparison("unseen", self.texts)
        self.store.forget(confirm=True)
        self.store.ingest(self.data, self.texts)
        with self.assertRaisesRegex(Invalid, "stale"):
            self.store.vote(comparison, "a", consent=True)

    def test_abandoned_transaction_removed_before_forget(self):
        pending = self.store.path / (".pending-" + self.state()["generation"] + "-12345678")
        pending.write_text("synthetic private stale state")
        pending.chmod(0o600)
        unrelated = self.store.path / ".pending-not-ours"
        unrelated.write_text("unrelated synthetic file")
        self.store.forget(confirm=True)
        self.assertTrue(unrelated.exists())
        self.assertFalse(pending.exists())

    def test_concurrent_ingest_serializes_and_preserves_both_tasks(self):
        def ingest_task(suffix):
            data = copy.deepcopy(self.data)
            texts = copy.deepcopy(self.texts)
            for candidate in data["candidates"]:
                candidate["id"] += suffix
                candidate["task_id"] += suffix
            for candidate in texts["candidates"]:
                candidate["id"] += suffix
                candidate["task_id"] += suffix
            return self.store.ingest(data, texts)
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(ingest_task, ("-one", "-two")))
        self.assertEqual([r["added_candidates"] for r in results], [3, 3])
        self.assertEqual(self.store.inspect()["candidates"], 9)

    def test_store_inside_other_git_checkout_rejected(self):
        checkout = self.directory / "other-checkout"
        checkout.mkdir()
        (checkout / ".git").mkdir()
        (checkout / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
        with self.assertRaisesRegex(Invalid, "outside_repository"):
            Store(checkout / "private")

    def test_cli_rank_ingest_correct_export_and_safe_errors(self):
        data_path = self.directory / "data.json"
        data_path.write_text(json.dumps(self.data))
        manifest_path = self.directory / "manifest.json"
        manifest_path.write_text(json.dumps(self.texts))
        comparison = self.vote("a")
        pair = comparison["pair"]
        output, errors = io.StringIO(), io.StringIO()
        with patch("sys.stdout", output), patch("sys.stderr", errors):
            self.assertEqual(main(["ingest", "--store", str(self.store.path),
                                   "--data", str(data_path), "--manifest", str(manifest_path)]), 0)
            self.assertEqual(main(["correct", "--store", str(self.store.path), "--a", pair["a"],
                                   "--b", pair["b"], "--choice", "skip"]), 0)
            self.assertEqual(main(["rank", "--store", str(self.store.path), "--data", str(data_path),
                                   "--task", "unseen"]), 2)
            self.assertEqual(main(["rebuild", "--store", str(self.store.path)]), 0)
            self.assertEqual(main(["rank", "--store", str(self.store.path), "--data", str(data_path),
                                   "--task", "unseen"]), 0)
            self.assertEqual(main(["export", "--store", str(self.store.path), "--kind", "dataset",
                                   "--out", str(self.directory / "export.json"), "--confirm"]), 0)
        self.assertIn("profile_rebuild_required", errors.getvalue())
        self.assertNotIn("Synthetic writing", errors.getvalue())
        self.assertEqual(load(self.directory / "export.json")["votes"][0]["choice"], "skip")

    def test_store_cannot_be_checkout_root(self):
        checkout = self.directory / "checkout-root"
        checkout.mkdir(mode=0o700)
        (checkout / ".git").mkdir()
        (checkout / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
        with self.assertRaisesRegex(Invalid, "outside_repository"):
            Store(checkout)
        worktree = self.directory / "worktree-root"
        worktree.mkdir(mode=0o700)
        (worktree / ".git").write_text("gitdir: /synthetic/other.git\n")
        with self.assertRaisesRegex(Invalid, "outside_repository"):
            Store(worktree)

    def test_forget_all_fsyncs_directory_after_unlink(self):
        observed = []
        original_fsync = os.fsync
        def check_fsync(fd):
            observed.append((stat.S_ISDIR(os.fstat(fd).st_mode),
                             (self.store.path / "state.json").exists()))
            return original_fsync(fd)
        with patch("tastevector.lifecycle.os.fsync", side_effect=check_fsync):
            self.store.forget(confirm=True)
        self.assertEqual(observed, [(True, False)])

    def test_oversized_dataset_export_rejected_before_file_creation(self):
        data = copy.deepcopy(self.data)
        data["features"] = ["feature-" + str(i) for i in range(16)]
        data["candidates"] = [
            {"id": "candidate-" + str(i).zfill(54), "task_id": "synthetic-task",
             "features": [0.1234567890123456] * 16}
            for i in range(2000)]
        store = Store(self.directory / "large-store")
        store.ingest(data)
        with store.locked():
            state = store.read()
            for first, second in islice(combinations(data["candidates"], 2), 10000):
                vote = {"a": first["id"], "b": second["id"], "choice": "skip"}
                state["dataset"]["votes"].append(vote)
                state["feedback"].append(dict(
                    vote, task_id="synthetic-task",
                    snapshot_a=state["snapshots"][first["id"]]["snapshot_id"],
                    snapshot_b=state["snapshots"][second["id"]]["snapshot_id"],
                    display_order=[first["id"], second["id"]],
                    created_at="2026-11-26T00:00:00+00:00", updated_at="2026-11-26T00:00:00+00:00",
                    source="owner-terminal", consent=True, reason="", corrections=0))
            store.write(state)
        destination = self.directory / "oversized.json"
        with self.assertRaisesRegex(Invalid, "export_dataset_size_limit"):
            store.export(destination, "dataset", confirm=True)
        self.assertFalse(destination.exists())

    def test_wide_terminal_formats_separate_wrapped_columns(self):
        comparison = {"order": ["right-id", "left-id"],
                      "texts": {"right-id": "Right proposal " + "longtoken" * 30,
                                "left-id": "Left proposal.\n- Keep this item."}}
        rendered = format_comparison(comparison, 120)
        lines = rendered.splitlines()
        self.assertEqual([part.strip() for part in lines[0].split(" | ")],
                         ["A [right-id]", "B [left-id]"])
        self.assertTrue(all(len(line) <= 120 for line in lines))
        left = " ".join(line.split(" | ")[0].strip() for line in lines)
        right = " ".join(line.split(" | ", 1)[1] if " | " in line else "" for line in lines)
        self.assertIn("Right proposal", left)
        self.assertNotIn("Left proposal", left)
        self.assertIn("Left proposal.", right)
        self.assertNotIn("Right proposal", right)
        self.assertIn("- Keep this item.", right)

    def test_narrow_and_complex_width_comparisons_stay_labeled(self):
        comparison = {"order": ["first", "second"],
                      "texts": {"first": "Short first proposal.", "second": "Short second proposal."}}
        stacked = format_comparison(comparison, 80)
        self.assertEqual(stacked, "A [first]\nShort first proposal.\n\nB [second]\nShort second proposal.")
        comparison["texts"]["first"] = "Proposal with a wide character 界."
        self.assertEqual(format_comparison(comparison, 120),
                         "A [first]\nProposal with a wide character 界.\n\nB [second]\nShort second proposal.")
