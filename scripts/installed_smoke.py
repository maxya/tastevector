"""Synthetic acceptance commands for an installed wheel or source installation."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    if not __debug__:
        raise RuntimeError("Installed acceptance requires Python assertions enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", required=True, type=Path)
    parser.add_argument("--environment", required=True, type=Path)
    args = parser.parse_args()
    fixtures = args.fixtures.resolve()
    environment = args.environment.resolve()
    import tastevector
    if not Path(tastevector.__file__).resolve().is_relative_to(environment):
        raise RuntimeError("Acceptance imported TasteVector outside the target environment")
    executable = environment / "bin" / "tastevector"

    def command(*items, expected=0):
        result = subprocess.run([str(executable), *map(str, items)], text=True,
                                capture_output=True, cwd=Path.cwd(), check=False)
        if result.returncode != expected:
            raise RuntimeError(f"Installed command failed: {items[0]} ({result.returncode})")
        return result.stdout

    with tempfile.TemporaryDirectory(prefix="tastevector-installed-") as directory:
        work = Path(directory).resolve()
        profile = work / "profile.json"
        other = work / "other.json"
        command("--help")
        assert command("--version").strip() == f"TasteVector {tastevector.__version__}"
        command("train", "--data", fixtures / "feedback.json", "--out", profile)
        command("train", "--data", fixtures / "opposite-feedback.json", "--out", other)
        for path, preferred in ((profile, "brief"), (other, "elaborate")):
            result = json.loads(command("rank", "--profile", path, "--data",
                                        fixtures / "candidates.json", "--task", "unseen"))
            assert result["preferred_id"] == preferred
            assert result["abstain"] is False
        imported = work / "imported.json"
        command("import-profile", "--profile", profile, "--out", imported)
        assert imported.read_bytes() == profile.read_bytes()
        explained = json.loads(command("rank", "--profile", imported, "--data",
                                        fixtures / "candidates.json", "--task", "unseen", "--explain"))
        assert explained["preferred_id"] == "brief"
        explanation = explained["explanation"]
        assert abs(sum(row["contribution"] for row in explanation["contributions"]) -
                   explanation["score_difference"]) < 1e-12
        assert profile.stat().st_mode & 0o777 == 0o600
        pair = json.loads(command("next", "--profile", profile, "--data",
                                 fixtures / "candidates.json", "--task", "unseen"))
        assert pair["pair"] is not None
        evaluation = json.loads(command("evaluate", "--data", fixtures / "feedback.json"))
        assert evaluation["correct"] == 18
        assert evaluation["nonabstained"] == 18
        data = work / "writing.json"
        command("extract", "--manifest", fixtures / "writing.json", "--out", data)
        store = work / "store"
        command("ingest", "--store", store, "--data", data, "--manifest",
                fixtures / "writing.json")
        command("rebuild", "--store", store)
        result = json.loads(command("rank", "--store", store, "--data", data, "--task",
                                    "synthetic-cache-proposal"))
        assert result["abstain"] is True
        assert result["reason"] == "insufficient_feedback"
        command("train", "--data", fixtures / "feedback.json", "--out", profile, expected=2)
        assert os.stat(profile).st_mode & 0o777 == 0o600
        command("forget", "--store", store, "--all", "--confirm")
        assert not (store / "state.json").exists()
    print("Installed synthetic acceptance passed.")


if __name__ == "__main__":
    main()
