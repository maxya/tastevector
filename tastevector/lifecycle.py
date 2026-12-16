"""Explicit local feedback, with one atomic state file and advisory locking."""
import copy
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
import re
from pathlib import Path
import secrets
import stat
import tempfile

from .content import manifest, plain_text
from .extractor import validate_source
from .core import (Invalid, MAX_JSON, candidate_digest, canonical_digest, ident, keys,
                   next_pair, rank, require, train, validate_data, validate_profile,
                   load, validate_portable_profile)

MAX_STATE = 8 * MAX_JSON
CHOICES = ("a", "b", "tie", "skip")


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def snapshot(candidate, extractor_id, text):
    return canonical_digest({"candidate": candidate, "extractor_id": extractor_id,
                             "text_sha256": canonical_digest(text) if text is not None else None})


def private_file(path):
    metadata = path.lstat()
    require(stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.getuid()
            and stat.S_IMODE(metadata.st_mode) == 0o600 and metadata.st_nlink == 1,
            "private_file_permissions")


def is_checkout(path):
    marker = path / ".git"
    return marker.is_file() or (marker / "HEAD").is_file()


def check_location(path):
    require(path.is_absolute(), "store_absolute_path_required")
    try:
        resolved = path.resolve()
    except RuntimeError:
        raise Invalid("store_symlink_or_relative_component") from None
    require(resolved == path and not any(p.is_symlink() for p in (path, *path.parents)),
            "store_symlink_or_relative_component")
    for ancestor in (path, *path.parents):
        require(not is_checkout(ancestor), "store_outside_repository_required")
    roots = [Path(__file__).resolve().parents[1], Path.cwd()]
    for root in roots:
        for ancestor in (root, *root.parents):
            if is_checkout(ancestor):
                require(not path.is_relative_to(ancestor), "store_outside_repository_required")
                break


def validate_state(state):
    keys(state, ("version", "generation", "revision", "dataset", "snapshots", "feedback", "profile"),
         "store_keys")
    require(type(state["version"]) is int and state["version"] == 1,
            "store_version")
    require(type(state["revision"]) is int and state["revision"] >= 1, "store_revision")
    require(type(state["generation"]) is str and len(state["generation"]) == 32 and
            all(c in "0123456789abcdef" for c in state["generation"]), "store_generation")
    by = validate_data(state["dataset"])
    require(type(state["snapshots"]) is dict and set(state["snapshots"]) == set(by),
            "store_snapshots")
    for candidate_id, entry in state["snapshots"].items():
        keys(entry, ("extractor_id", "text_sha256", "snapshot_id"), "snapshot_keys")
        require(ident(entry["extractor_id"]), "extractor_id")
        text_hash = entry["text_sha256"]
        require(text_hash is None or (type(text_hash) is str and len(text_hash) == 64
                and all(c in "0123456789abcdef" for c in text_hash)), "text_hash")
        expected = canonical_digest({"candidate": by[candidate_id],
                                     "extractor_id": entry["extractor_id"],
                                     "text_sha256": text_hash})
        require(entry["snapshot_id"] == expected, "snapshot_mismatch")
    require(type(state["feedback"]) is list and
            len(state["feedback"]) == len(state["dataset"]["votes"]), "store_feedback")
    for vote, record in zip(state["dataset"]["votes"], state["feedback"]):
        keys(record, ("a", "b", "choice", "task_id", "snapshot_a", "snapshot_b",
                      "display_order", "created_at", "updated_at", "source", "consent",
                      "reason", "corrections"), "feedback_keys")
        require(all(record[key] == vote[key] for key in ("a", "b", "choice")),
                "feedback_vote_mismatch")
        require(record["task_id"] == by[vote["a"]]["task_id"] and
                record["snapshot_a"] == state["snapshots"][vote["a"]]["snapshot_id"] and
                record["snapshot_b"] == state["snapshots"][vote["b"]]["snapshot_id"],
                "feedback_snapshot_mismatch")
        require(type(record["display_order"]) is list and
                len(record["display_order"]) == 2 and
                all(ident(candidate_id) for candidate_id in record["display_order"]) and
                sorted(record["display_order"]) == sorted((vote["a"], vote["b"])),
                "feedback_order")
        require(record["source"] == "owner-terminal" and record["consent"] is True,
                "feedback_consent")
        require(type(record["corrections"]) is int and record["corrections"] >= 0,
                "feedback_corrections")
        plain_text(record["reason"], 1000, "feedback_reason")
        for name in ("created_at", "updated_at"):
            plain_text(record[name], 64, "feedback_time")
            try:
                require(datetime.fromisoformat(record[name]).tzinfo is not None,
                        "feedback_time")
            except ValueError:
                raise Invalid("feedback_time") from None
    if state["profile"] is not None:
        validate_profile(state["profile"], state["dataset"])
        require(state["profile"]["version"] == 2 and
                state["profile"]["provenance"]["dataset_sha256"] ==
                canonical_digest(state["dataset"]) and
                state["profile"]["provenance"]["candidates_sha256"] ==
                candidate_digest(state["dataset"]), "stale_profile")
    return state


class Store:
    """A dedicated private directory. All readers and writers take the same lock."""

    def __init__(self, path):
        self.path = Path(path)
        check_location(self.path)

    @contextmanager
    def locked(self, create=False):
        if create:
            try:
                self.path.mkdir(mode=0o700)
            except FileExistsError:
                pass
            else:
                self.path.chmod(0o700, follow_symlinks=False)
        metadata = self.path.lstat()
        require(stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == os.getuid() and
                stat.S_IMODE(metadata.st_mode) == 0o700, "private_store_permissions")
        lock_path = self.path / "lock"
        flags = os.O_RDWR | os.O_NOFOLLOW
        try:
            fd = os.open(lock_path, flags | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            fd = os.open(lock_path, flags)
            created = False
        else:
            created = True
        try:
            if created:
                os.fchmod(fd, 0o600)
            private_file(lock_path)
            fcntl.flock(fd, fcntl.LOCK_EX)
            for pending in self.path.glob(".pending-*"):
                if re.fullmatch(r"\.pending-[0-9a-f]{32}-[a-z0-9_]{8}", pending.name):
                    private_file(pending)
                    pending.unlink()
            yield
        finally:
            os.close(fd)

    def read(self):
        path = self.path / "state.json"
        private_file(path)
        with path.open("rb") as stream:
            raw = stream.read(MAX_STATE + 1)
        require(len(raw) <= MAX_STATE, "store_size_limit")
        from .core import pairs, bad_constant
        try:
            state = json.loads(raw, object_pairs_hook=pairs, parse_constant=bad_constant)
        except (ValueError, UnicodeError, RecursionError, OverflowError):
            raise Invalid("invalid_store_json") from None
        return validate_state(state)

    def write(self, state):
        validate_state(state)
        raw = json.dumps(state, indent=2, allow_nan=False).encode("utf-8") + b"\n"
        require(len(raw) <= MAX_STATE, "store_size_limit")
        fd, temporary = tempfile.mkstemp(prefix=".pending-" + state["generation"] + "-", dir=self.path)
        try:
            with os.fdopen(fd, "wb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path / "state.json")
            directory = os.open(self.path, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def ingest(self, data, text_manifest=None):
        validate_source(data, text_manifest, require_source=True)
        require(not data["votes"], "ingest_requires_unvoted_candidates")
        texts = manifest(text_manifest, data) if text_manifest is not None else {}
        extractor = text_manifest["extractor_id"] if text_manifest is not None else "provided-v1"
        with self.locked(create=True):
            state_path = self.path / "state.json"
            if state_path.exists() or state_path.is_symlink():
                state = self.read()
                require(all(state["dataset"][key] == data[key]
                            for key in ("scope", "rubric_id", "features")), "store_scope_mismatch")
            else:
                state = {"version": 1, "generation": secrets.token_hex(16), "revision": 0, "dataset": dict(copy.deepcopy(data), candidates=[]),
                         "snapshots": {}, "feedback": [], "profile": None}
            require(all(entry["extractor_id"] == extractor
                        for entry in state["snapshots"].values()), "store_extractor_mismatch")
            by = {c["id"]: c for c in state["dataset"]["candidates"]}
            added = 0
            for candidate in data["candidates"]:
                candidate_id = candidate["id"]
                text = texts.get(candidate_id)
                entry = {"extractor_id": extractor,
                         "text_sha256": canonical_digest(text) if text is not None else None,
                         "snapshot_id": snapshot(candidate, extractor, text)}
                if candidate_id in by:
                    require(by[candidate_id] == candidate and
                            state["snapshots"][candidate_id] == entry, "candidate_snapshot_changed")
                else:
                    state["dataset"]["candidates"].append(copy.deepcopy(candidate))
                    state["snapshots"][candidate_id] = entry
                    added += 1
            if added:
                state["revision"] += 1
                state["profile"] = None
                self.write(state)
            return {"added_candidates": added, "revision": state["revision"]}

    def inspect(self, feedback=False):
        with self.locked():
            state = self.read()
            votes = state["dataset"]["votes"]
            result = {"version": state["version"], "revision": state["revision"],
                      "candidates": len(state["dataset"]["candidates"]),
                      "comparisons": len(votes),
                      "decisive": sum(v["choice"] in ("a", "b") for v in votes),
                      "profile_status": "ready" if state["profile"] else "rebuild_required"}
            if feedback:
                result["feedback"] = state["feedback"]
            return result

    def comparison(self, task, text_manifest=None):
        with self.locked():
            state = self.read()
            dataset = state["dataset"]
            pair = next_pair(state["profile"] or train(dataset), dataset, task)["pair"]
            if pair is None:
                return None
            texts = {}
            if text_manifest is not None:
                require(type(text_manifest) is dict and
                        type(text_manifest.get("candidates")) is list, "manifest_candidates")
                requested = {item.get("id") for item in text_manifest["candidates"]
                             if type(item) is dict and type(item.get("id")) is str}
                display_data = dict(dataset, candidates=[candidate for candidate in dataset["candidates"]
                                                        if candidate["id"] in requested])
                texts = manifest(text_manifest, display_data)
            for candidate in dataset["candidates"]:
                if candidate["id"] not in (pair["a"], pair["b"]):
                    continue
                entry = state["snapshots"][candidate["id"]]
                require(candidate["id"] not in texts or entry["text_sha256"] is not None,
                        "unbound_display_text")
                if entry["text_sha256"] is not None:
                    require(candidate["id"] in texts and
                            snapshot(candidate, text_manifest["extractor_id"], texts[candidate["id"]]) ==
                            entry["snapshot_id"], "display_snapshot_mismatch")
            order = [pair["a"], pair["b"]]
            if secrets.randbelow(2):
                order.reverse()
            return {"generation": state["generation"], "revision": state["revision"], "task_id": task, "order": order,
                    "texts": texts, "pair": pair}

    def vote(self, comparison, choice, reason="", consent=False):
        require(consent is True, "explicit_consent_required")
        require(choice in CHOICES, "vote_choice")
        plain_text(reason, 1000, "feedback_reason")
        with self.locked():
            state = self.read()
            require(state["revision"] == comparison["revision"] and
                    state["generation"] == comparison["generation"], "comparison_stale_retry")
            pair = comparison["pair"]
            by = {c["id"]: c for c in state["dataset"]["candidates"]}
            require(set(pair) == {"a", "b"} and pair["a"] != pair["b"] and
                    pair["a"] in by and pair["b"] in by, "comparison_pair")
            require(by[pair["a"]]["task_id"] == comparison["task_id"] ==
                    by[pair["b"]]["task_id"], "comparison_task")
            require(sorted(comparison["order"]) == sorted(pair.values()), "comparison_order")
            mapped = choice
            if choice in ("a", "b"):
                selected = comparison["order"][0 if choice == "a" else 1]
                mapped = "a" if selected == pair["a"] else "b"
            vote = dict(pair, choice=mapped)
            now = timestamp()
            record = dict(vote, task_id=comparison["task_id"],
                          snapshot_a=state["snapshots"][pair["a"]]["snapshot_id"],
                          snapshot_b=state["snapshots"][pair["b"]]["snapshot_id"],
                          display_order=comparison["order"], created_at=now, updated_at=now,
                          source="owner-terminal", consent=True, reason=reason, corrections=0)
            state["dataset"]["votes"].append(vote)
            state["feedback"].append(record)
            state["revision"] += 1
            state["profile"] = None
            self.write(state)
            return {"saved": True, "revision": state["revision"]}

    def correct(self, a, b, choice, reason=""):
        require(choice in CHOICES, "vote_choice")
        plain_text(reason, 1000, "feedback_reason")
        with self.locked():
            state = self.read()
            index = find_vote(state, a, b)
            vote = state["dataset"]["votes"][index]
            mapped = choice
            if (a, b) != (vote["a"], vote["b"]) and choice in ("a", "b"):
                mapped = "b" if choice == "a" else "a"
            vote["choice"] = mapped
            record = state["feedback"][index]
            record.update(choice=mapped, reason=reason, updated_at=timestamp(),
                          corrections=record["corrections"] + 1)
            state["revision"] += 1
            state["profile"] = None
            self.write(state)
            return {"corrected": True, "revision": state["revision"]}

    def forget(self, a=None, b=None, confirm=False):
        require(confirm is True, "delete_confirmation_required")
        require((a is None) == (b is None), "forget_pair_required")
        with self.locked():
            state = self.read()
            if a is None:
                removed = len(state["feedback"])
                # Drop text hashes and snapshots with all candidate features by deleting state.
                (self.path / "state.json").unlink()
                directory = os.open(self.path, os.O_RDONLY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
                return {"forgotten_comparisons": removed, "store_empty": True}
            index = find_vote(state, a, b)
            del state["dataset"]["votes"][index]
            del state["feedback"][index]
            state["revision"] += 1
            state["profile"] = None
            self.write(state)
            return {"forgotten_comparisons": 1, "revision": state["revision"]}

    def rebuild(self):
        with self.locked():
            state = self.read()
            state["profile"] = train(state["dataset"])
            self.write(state)
            return {"profile_status": "ready", "revision": state["revision"]}

    def predict(self, data, task, acquisition=False, explain=False):
        with self.locked():
            state = self.read()
            require(state["profile"] is not None, "profile_rebuild_required")
            if acquisition:
                return next_pair(state["profile"], state["dataset"], task)
            return rank(state["profile"], data, task, explain=explain)

    def export(self, destination, kind, confirm=False):
        require(confirm is True, "export_confirmation_required")
        require(kind in ("profile", "dataset", "feedback"), "export_kind")
        with self.locked():
            state = self.read()
            value = state[kind] if kind != "dataset" else state["dataset"]
            require(value is not None, "profile_rebuild_required")
            write_exclusive(destination, value, max_bytes=MAX_JSON if kind == "dataset" else None)
            return {"exported": kind, "destination": str(destination),
                    "warning": "Private snapshot. Owner must remove exported copies after correction or deletion."}


def find_vote(state, a, b):
    require(ident(a) and ident(b) and a != b, "vote_id")
    for index, vote in enumerate(state["dataset"]["votes"]):
        if {a, b} == {vote["a"], vote["b"]}:
            return index
    raise Invalid("unknown_comparison")


def write_exclusive(path, value, max_bytes=None):
    settings = {"separators": (",", ":")} if max_bytes is not None else {"indent": 2}
    raw = json.dumps(value, allow_nan=False, **settings).encode("utf-8") + b"\n"
    require(max_bytes is None or len(raw) <= max_bytes, "export_dataset_size_limit")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        os.unlink(path)
        raise


def import_profile(source, destination):
    """Copy a validated owner-only profile as an explicit detached snapshot."""
    private_file(Path(source))
    profile = validate_portable_profile(load(source))
    write_exclusive(destination, profile)
    return {"imported_version": profile["version"], "managed_store": False,
            "warning": "Private detached snapshot. Owner controls deletion and retraining."}
