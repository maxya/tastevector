"""Offline source/wheel checks using only explicitly selected public source files."""
import argparse
from email.parser import BytesParser
import gzip
import hashlib
from importlib.metadata import version
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import venv
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LICENSE_FILE = "LICENSE"
WHEEL_LICENSE_FILE = f"licenses/{LICENSE_FILE}"
METADATA = {"PKG-INFO", "setup.cfg", "tastevector.egg-info/PKG-INFO",
            "tastevector.egg-info/SOURCES.txt", "tastevector.egg-info/dependency_links.txt",
            "tastevector.egg-info/entry_points.txt", "tastevector.egg-info/top_level.txt"}
WHEEL_METADATA = {"METADATA", "WHEEL", "entry_points.txt", "top_level.txt", "RECORD",
                  WHEEL_LICENSE_FILE}
BUILD_EPOCH = 946684800
EXECUTABLE_SOURCES = {"validation/release/verify_macos.py"}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def public_file(root, name):
    target = root / name
    require(target.resolve() == target, f"Public source path uses a symlink: {name}")
    require(target.is_file(), f"Missing public source file: {name}")
    return target


def source_paths():
    paths = []
    for line in public_file(ROOT, "MANIFEST.in").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        require(line.startswith("include "), "Manifest must use explicit include entries")
        name = line.removeprefix("include ")
        path = Path(name)
        require(not path.is_absolute() and ".." not in path.parts and
                not any(char in name for char in "*?[]"), "Manifest path must be explicit and local")
        require(name not in paths, "Manifest has duplicate paths")
        public_file(ROOT, name)
        paths.append(name)
    require(LICENSE_FILE in paths, "Manifest must include the license file")
    # Check the staged documentation against the same explicit allowlist.
    for name in paths:
        if name.endswith(".md"):
            content = public_file(ROOT, name).read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)#]+)", content):
                if ":" not in link:
                    target = os.path.normpath(Path(name).parent / link)
                    require(target in paths, f"Missing source archive link in {name}: {link}")
    return paths


def copy_source(destination, paths, source_root=ROOT):
    destination.mkdir()
    for name in paths:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(public_file(source_root, name), target)
        target.chmod(0o755 if name in EXECUTABLE_SOURCES else 0o644)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, cwd, environment):
    result = subprocess.run(list(map(str, command)), cwd=cwd, env=environment,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"Verification command failed ({result.returncode}): {command[0]}\n"
                           + result.stdout[-3000:])


def only_file(directory, pattern):
    paths = list(directory.glob(pattern))
    require(len(paths) == 1, "Expected exactly one build artifact")
    return paths[0]


def require_license_metadata(metadata, distribution):
    require(metadata.get_all("License-Expression") == ["MIT"],
            f"Expected one MIT SPDX license expression in {distribution}")
    require(metadata.get_all("License-File") == [LICENSE_FILE],
            f"Expected one {LICENSE_FILE} reference in {distribution}")


def inspect_source(archive, destination, selected):
    with tarfile.open(archive) as stream:
        members = stream.getmembers()
        require(len({member.name for member in members}) == len(members), "Duplicate source archive path")
        prefix = Path(members[0].name).parts[0]
        files = {}
        for member in members:
            path = Path(member.name)
            require(path.parts[0] == prefix and not path.is_absolute() and ".." not in path.parts,
                    "Unsafe archive path")
            if member.isdir():
                continue
            require(member.isfile(), "Source archive contains a non-regular file")
            relative = path.relative_to(prefix).as_posix()
            require(relative in selected or relative in METADATA,
                    f"Unexpected source archive file: {relative}")
            files[relative] = member
        require(set(selected).issubset(files), "Source archive omitted selected public assets")
        for name in selected:
            require(stream.extractfile(files[name]).read() == (ROOT / name).read_bytes(),
                    f"Source archive content differs: {name}")
        for name in ("PKG-INFO", "tastevector.egg-info/PKG-INFO"):
            require(name in files, f"Source archive omitted {name}")
            metadata = BytesParser().parsebytes(stream.extractfile(files[name]).read())
            require_license_metadata(metadata, f"source archive {name}")
        # Every path and member type has been checked before local extraction.
        for member in members:
            target = destination / member.name
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(stream.extractfile(member).read())
                target.chmod(member.mode & 0o777)
    return destination / prefix


def normalize_sdist(source, destination):
    """Archive an audited source tree with fixed portable metadata."""
    paths = [source, *sorted(source.rglob("*"))]
    with destination.open("xb") as output:
        with gzip.GzipFile(fileobj=output, filename="", mode="wb", mtime=BUILD_EPOCH) as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as archive:
                for path in paths:
                    member = tarfile.TarInfo(path.relative_to(source.parent).as_posix())
                    member.mtime = BUILD_EPOCH
                    if path.is_dir():
                        member.type = tarfile.DIRTYPE
                        member.mode = 0o755
                        archive.addfile(member)
                    else:
                        relative = path.relative_to(source).as_posix()
                        member.mode = 0o755 if relative in EXECUTABLE_SOURCES else 0o644
                        member.size = path.stat().st_size
                        with path.open("rb") as stream:
                            archive.addfile(member, stream)


def inspect_wheel(archive, selected):
    modules = {name for name in selected if name.startswith("tastevector/") and name.endswith(".py")}
    with zipfile.ZipFile(archive) as stream:
        found = set()
        require(len(set(stream.namelist())) == len(stream.namelist()), "Duplicate wheel path")
        metadata_paths = [name for name in stream.namelist() if name.endswith(".dist-info/METADATA")]
        require(len(metadata_paths) == 1, "Expected one wheel metadata record")
        metadata_directory = metadata_paths[0].removesuffix("/METADATA")
        require(metadata_directory.startswith("tastevector-") and "/" not in metadata_directory,
                "Unexpected wheel metadata directory")
        for name in stream.namelist():
            if name in modules:
                require(stream.read(name) == (ROOT / name).read_bytes(), "Wheel module differs")
                found.add(name)
            else:
                directory, _, relative = name.partition("/")
                require(directory == metadata_directory and relative in WHEEL_METADATA,
                        f"Unexpected wheel file: {name}")
        require(found == modules, "Wheel omitted a runtime module")
        metadata = BytesParser().parsebytes(stream.read(metadata_paths[0]))
        require(metadata.get_all("Requires-Dist") is None, "Unexpected runtime dependency")
        require(metadata["Name"] == "tastevector", "Unexpected wheel identity")
        require_license_metadata(metadata, "wheel metadata")
        license_path = f"{metadata_directory}/{WHEEL_LICENSE_FILE}"
        require(license_path in stream.namelist(), "Wheel omitted the license file")
        require(stream.read(license_path) == (ROOT / LICENSE_FILE).read_bytes(),
                "Wheel license content differs")


def install_and_check(work, source, wheel, environment):
    uv = shutil.which("uv")
    for kind, artifact in (("wheel", wheel), ("source", source)):
        directory = work / f"venv-{kind}"
        # Keep both installs isolated from the base Python. The source build
        # temporarily sees only the invoking interpreter's own build-tool
        # directories: an outer developer venv may differ from its base.
        source_install = kind == "source"
        venv.EnvBuilder(with_pip=uv is None and not source_install).create(directory)
        python = directory / "bin" / "python"
        build_paths_file = None
        if source_install:
            child_site = Path(subprocess.check_output(
                [python, "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
                cwd=work, env=environment, text=True).strip()).resolve()
            require(child_site.is_relative_to(directory), "Source venv site-packages escaped")
            build_paths = sorted({str(Path(sysconfig.get_path(key)).resolve())
                                  for key in ("purelib", "platlib")})
            require(all("\n" not in path and "\r" not in path for path in build_paths),
                    "Invalid build-tool path")
            build_paths_file = child_site / "_tastevector_build_tools.pth"
            build_paths_file.write_text("".join(path + "\n" for path in build_paths),
                                        encoding="utf-8")
        try:
            if source_install:
                run([python, "-c",
                     "import setuptools, sys; "
                     "sys.exit(0 if setuptools.__version__ == sys.argv[1] "
                     "else 'Source venv did not import the audited setuptools version')",
                     version("setuptools")], work, environment)
            if uv:
                command = [uv, "--offline", "pip", "install", "--python", python,
                           "--no-index", "--no-deps", "--no-build-isolation", artifact]
            else:
                command = [python, "-m", "pip", "install", "--no-index", "--no-deps",
                           "--no-build-isolation", artifact]
            run(command, work, environment)
        finally:
            if build_paths_file is not None:
                build_paths_file.unlink()
        run([python, source / "scripts" / "installed_smoke.py", "--fixtures",
             source / "examples", "--environment", directory], work, environment)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path,
                        help="retain validated artifacts in a fresh output directory")
    args = parser.parse_args()
    destination = args.out.absolute() if args.out else None
    if destination is not None:
        require(not destination.exists() and destination.parent.is_dir() and
                destination.parent.resolve() == destination.parent,
                "Output needs a fresh directory with an existing canonical parent")
    # The backend copies generated egg-info file modes into its wheel.
    # Build with a known mask inside the private temporary directory.
    os.umask(0o022)
    selected = source_paths()
    with tempfile.TemporaryDirectory(prefix="tastevector-package-") as temporary:
        work = Path(temporary).resolve()
        environment = dict(os.environ, SOURCE_DATE_EPOCH=str(BUILD_EPOCH),
                           UV_CACHE_DIR=str(work / "uv-cache"), UV_NO_PROGRESS="1",
                           PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
                           PYTHONDONTWRITEBYTECODE="1")
        environment.pop("PYTHONPATH", None)
        environment.pop("PYTHONOPTIMIZE", None)
        probe = work / "selection-probe"
        copy_source(probe, selected)
        (probe / "tastevector" / "synthetic_private.py").write_text("PRIVATE_SYNTHETIC_SENTINEL = True\n")
        (probe / "tests" / "fixtures" / "synthetic-private.json").write_text('{"synthetic": true}\n')
        symlink_probe = work / "symlink-probe"
        symlink_probe.mkdir()
        (symlink_probe / "docs").symlink_to(probe / "docs", target_is_directory=True)
        try:
            public_file(symlink_probe, "docs/RELEASE.md")
        except RuntimeError:
            pass
        else:
            raise RuntimeError("Parent symlink source selection was accepted")
        wheels = []
        raw_sdists = []
        sdists = []
        for index in range(2):
            source = work / f"source-{index}"
            copy_source(source, selected, source_root=probe)
            output = work / f"output-{index}"
            run([sys.executable, "-m", "build", "--no-isolation", "--sdist", "--wheel",
                 "--outdir", output, source], work, environment)
            wheels.append(only_file(output, "*.whl"))
            raw_sdist = only_file(output, "*.tar.gz")
            raw_sdists.append(raw_sdist)
            inspect_wheel(wheels[-1], selected)
            source_tree = inspect_source(raw_sdist, work / f"raw-source-{index}", selected)
            normalized = work / f"normalized-{index}"
            normalized.mkdir()
            sdist = normalized / raw_sdist.name
            normalize_sdist(source_tree, sdist)
            sdists.append(sdist)
        require(wheels[0].read_bytes() == wheels[1].read_bytes(),
                "Repeated wheel builds differ")
        require(sdists[0].read_bytes() == sdists[1].read_bytes(),
                "Repeated normalized source archives differ")
        extracted = inspect_source(sdists[0], work / "unpacked", selected)
        derived = work / "derived"
        run([sys.executable, "-m", "build", "--no-isolation", "--wheel", "--outdir",
             derived, extracted], work, environment)
        derived_wheel = only_file(derived, "*.whl")
        require(wheels[0].read_bytes() == derived_wheel.read_bytes(),
                "Source archive wheel differs from clean-source wheel")
        run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            extracted, environment)
        run([sys.executable, "scripts/demo.py"], extracted, environment)
        install_and_check(work, extracted, wheels[0], environment)
        if destination is not None:
            destination.mkdir(mode=0o755)
            created = []
            try:
                for artifact in (wheels[0], sdists[0]):
                    target = destination / artifact.name
                    with target.open("xb") as stream:
                        created.append(target)
                        stream.write(artifact.read_bytes())
                        stream.flush()
                        os.fsync(stream.fileno())
            except BaseException:
                for target in created:
                    target.unlink()
                destination.rmdir()
                raise
        print(json.dumps({
            "retained_artifact_directory": str(destination) if destination else None,
            "status": "passed", "selected_source_files": len(selected),
            "wheel_sha256": sha256(wheels[0]),
            "repeated_wheel_bytes_identical": True,
            "unlisted_synthetic_files_excluded": True,
            "parent_symlink_source_rejected": True,
            "sdist_derived_wheel_bytes_identical": True,
            "repeated_raw_sdist_bytes_identical": raw_sdists[0].read_bytes() == raw_sdists[1].read_bytes(),
            "repeated_sdist_bytes_identical": True,
            "sdist_sha256": sha256(sdists[0]),
            "source_install_build_tools": "invoking Python build tools, removed before smoke tests",
            "runtime_dependencies": 0,
        }, indent=2))


if __name__ == "__main__":
    main()
