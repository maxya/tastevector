#!/usr/bin/env python3
"""Verify a local TasteVector distribution on macOS. Requires Python 3.11+."""
import argparse
import errno
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import pty
import select
import signal
import stat
import subprocess
import sys
import tempfile
import time
import venv
import zlib

ROOT = Path(__file__).resolve().parents[2]
TASK = "synthetic-cache-proposal"


def require(condition, description):
    if not condition:
        raise RuntimeError(description)


def run(command, directory, environment, expected=0):
    result = subprocess.run(list(map(str, command)), cwd=directory, env=environment,
                            capture_output=True, text=True, timeout=240)
    require(result.returncode == expected,
            f"{command[0]} returned {result.returncode}: {result.stderr[-4000:]}")
    return result


def terminal(command, environment, exchanges):
    """Drive the installed CLI with a controlling terminal and prompt synchronization."""
    child, master = pty.fork()
    if child == 0:
        try:
            os.execve(command[0], command, environment)
        finally:
            os._exit(127)

    received = bytearray()
    position = 0
    deadline = time.monotonic() + 20
    waited = False

    def read_chunk():
        remaining = deadline - time.monotonic()
        require(remaining > 0 and select.select([master], [], [], remaining)[0],
                "Terminal check timed out")
        try:
            return os.read(master, 4096)
        except OSError as error:
            if error.errno == errno.EIO:
                return b""
            raise

    try:
        for prompt, reply in exchanges:
            while (match := received.find(prompt, position)) < 0:
                chunk = read_chunk()
                require(chunk, "Terminal exited before the expected prompt")
                received.extend(chunk)
            position = match + len(prompt)
            os.write(master, reply + b"\n")
        while chunk := read_chunk():
            received.extend(chunk)
        # The child may briefly remain alive after closing its terminal.
        while True:
            pid, status = os.waitpid(child, os.WNOHANG)
            if pid:
                waited = True
                require(os.waitstatus_to_exitcode(status) == 0, "Terminal command failed")
                return received.decode("utf-8")
            require(time.monotonic() < deadline, "Terminal process did not exit")
            time.sleep(0.01)
    finally:
        os.close(master)
        if not waited:
            try:
                os.kill(child, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(child, 0)


def exercise_teaching(executable, work, environment, source):
    cases = ((120, False), (80, False), (120, True))
    for columns, unicode in cases:
        case = work / f"terminal-{columns}-{unicode}"
        case.mkdir(mode=0o700)
        manifest = case / "writing.json"
        content = json.loads(source.read_text(encoding="utf-8"))
        if unicode:
            for candidate in content["candidates"]:
                candidate["text"] += " Résumé — café."
        manifest.write_text(json.dumps(content), encoding="utf-8")
        store = case / "store"
        data = case / "data.json"

        def cli(*args, expected=0):
            return run([executable, *args], case, environment, expected=expected)

        cli("extract", "--manifest", manifest, "--out", data)
        cli("ingest", "--store", store, "--data", data, "--manifest", manifest)
        # Use a real controlling terminal for compare and getpass. Override the
        # display width explicitly so CI terminal dimensions do not affect the case.
        tty_env = dict(environment, COLUMNS=str(columns), PYTHONUTF8="1")
        transcript = terminal([str(executable), "compare", "--store", str(store),
                               "--task", TASK, "--manifest", str(manifest),
                               "--consent", "--limit", "1"], tty_env,
                              [(b"Choice: ", b"A"), (b"Reason (optional): ", b"private synthetic note")])
        require("private synthetic note" not in transcript, "Comparison reason echoed")
        require((" | B [" in transcript) == (columns >= 100 and not unicode),
                "Unexpected terminal comparison layout")
        require(not unicode or "Résumé — café." in transcript, "Unicode display lost text")
        feedback = json.loads(cli("inspect", "--store", store, "--feedback").stdout)
        require(feedback["comparisons"] == 1 and feedback["decisive"] == 1,
                "Comparison outcome missing")
        item = feedback["feedback"][0]
        require(item["reason"] == "private synthetic note", "Comparison reason lost")
        require(item[item["choice"]] == item["display_order"][0],
                "Displayed A was recorded as the wrong candidate")

        cli("rebuild", "--store", store)
        ranked = json.loads(cli("rank", "--store", store, "--data", data,
                                "--task", TASK, "--explain").stdout)
        require(ranked["reason"] == "insufficient_feedback", "Expected cold-start abstention")
        profile = case / "exported.json"
        copied = case / "imported.json"
        cli("export", "--store", store, "--kind", "profile", "--out", profile, "--confirm")
        cli("import-profile", "--profile", profile, "--out", copied)
        require(profile.read_bytes() == copied.read_bytes(), "Profile round trip differs")
        require(all(stat.S_IMODE(path.stat().st_mode) == 0o600 for path in (profile, copied)),
                "Export and import must use mode 0600")
        require(stat.S_IMODE(store.stat().st_mode) == 0o700, "Store must use mode 0700")

        pair = ["--a", item["a"], "--b", item["b"]]
        transcript = terminal([str(executable), "correct", "--store", str(store), *pair,
                               "--choice", "tie", "--prompt-reason"], tty_env,
                              [(b"Reason (optional, hidden): ", b"invented private reason")])
        require("invented private reason" not in transcript, "Hidden input echoed")
        corrected = json.loads(cli("inspect", "--store", store, "--feedback").stdout)
        require(corrected["decisive"] == 0 and corrected["feedback"][0]["choice"] == "tie",
                "Correction did not replace the vote")
        stale = cli("rank", "--store", store, "--data", data, "--task", TASK, expected=2)
        require("profile_rebuild_required" in stale.stderr, "Stale profile remained rankable")
        cli("rebuild", "--store", store)
        cli("forget", "--store", store, *pair, "--confirm")
        retained = json.loads(cli("inspect", "--store", store).stdout)
        require(retained["comparisons"] == 0 and retained["profile_status"] == "rebuild_required",
                "Single deletion did not remove the comparison and invalidate the profile")
        cli("forget", "--store", store, "--all", "--confirm")
        require(not (store / "state.json").exists() and copied.exists(),
                "Managed deletion did not preserve the expected detached-copy boundary")
    return len(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--linux-rehearsal", action="store_true",
                        help="exercise shared verification on Linux and label it explicitly")
    args = parser.parse_args()
    system = platform.system()
    if system != "Darwin" and not (system == "Linux" and args.linux_rehearsal):
        parser.error("run on macOS, or pass --linux-rehearsal on Linux")
    if sys.version_info < (3, 11):
        parser.error("Python 3.11 or newer is required")
    if not __debug__:
        parser.error("verification requires Python assertions enabled")
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="tastevector-platform-") as temporary:
        work = Path(temporary).resolve()
        environment = dict(os.environ, PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
                           UV_OFFLINE="1", PYTHONUTF8="1")
        environment.pop("PYTHONPATH", None)
        environment.pop("PYTHONOPTIMIZE", None)
        tests = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                    ROOT, environment)
        print(next(line for line in tests.stderr.splitlines() if line.startswith("Ran ")))
        started = time.monotonic()
        demo = run([sys.executable, ROOT / "scripts/demo.py"], ROOT, environment)
        demo_seconds = time.monotonic() - started
        require("Synthetic demo passed." in demo.stdout, "Synthetic demo did not finish")
        require(demo_seconds < 60, "Synthetic demo exceeded the 60-second target")
        distribution = work / "distribution"
        packaging = run([sys.executable, ROOT / "scripts/verify_package.py", "--out",
                         distribution], ROOT, environment)
        package_report = json.loads(packaging.stdout)
        package_report.pop("retained_artifact_directory")

        virtual = work / "venv"
        venv.EnvBuilder(with_pip=True).create(virtual)
        python = virtual / "bin/python"
        wheel, = distribution.glob("*.whl")
        run([python, "-m", "pip", "--isolated", "install", "--no-index", "--no-deps", wheel],
            work, environment)
        smoke = run([python, ROOT / "scripts/installed_smoke.py", "--fixtures",
                     ROOT / "examples", "--environment", virtual], work, environment)
        print(smoke.stdout.strip())
        terminals = exercise_teaching(virtual / "bin/tastevector", work, environment,
                                      ROOT / "examples/writing.json")
        print(json.dumps({"platform": platform.platform(), "python": platform.python_version(),
                          "machine": platform.machine(),
                          "build_tools": {name: version(name) for name in ("build", "setuptools", "wheel")},
                          "zlib": zlib.ZLIB_RUNTIME_VERSION,
                          "mode": "macOS verification" if system == "Darwin" else "Linux rehearsal",
                          "terminal_cases_passed": terminals,
                          "demo_seconds": round(demo_seconds, 3),
                          "packaging": package_report}, indent=2))


if __name__ == "__main__":
    main()
