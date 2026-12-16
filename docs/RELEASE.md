# Local installation and release verification

TasteVector targets Python 3.11+ on Linux and macOS and has no runtime dependencies. Local tests have passed on Linux x86-64. macOS execution is pending. The package remains experimental. TasteVector uses the [MIT License](../LICENSE). Human evaluation, external platform checks and owner release approval remain outstanding.

## Source installation

Create a virtual environment from the reviewed checkout or an extracted source archive. Provision the build prerequisites in that environment, then install locally.

    python3 -m venv .venv
    .venv/bin/python -m pip install "setuptools>=84.1.0" wheel
    .venv/bin/python -m pip install --no-index --no-build-isolation --no-deps .
    .venv/bin/tastevector --help

Provisioning build prerequisites may download packages. For an offline machine, provide reviewed local wheels and use pip's --no-index and --find-links options. Installation from an existing TasteVector wheel needs no build backend and uses the following command with the actual artifact path.

    .venv/bin/python -m pip install --no-index --no-deps /absolute/path/tastevector-0.0.1-py3-none-any.whl

The source archive includes the tests, synthetic examples, schemas, documentation, Makefile and demo script. Run make test and make demo from its extracted directory. The wheel contains runtime modules and distribution metadata. Keep the source archive alongside the wheel when using the checkout-oriented examples or documentation.

## Audited packaging check

The local checker needs already installed build, setuptools 84.1.0 or newer, and wheel packages. It uses uv when available, with an isolated temporary cache, or pip from the created virtual environments. The verification itself runs with package-index access disabled.

    make package-check

The checker reads only the explicit files listed in MANIFEST.in and stages them in a temporary directory. It checks local Markdown links against the source selection, including the reassessment guides and synthetic reproduction files. It rejects symlinks in every source path component and exercises an invented parent-symlink rejection. It injects additional invented unlisted package and fixture files into an intermediate source copy, then confirms those files cannot enter the selected build. It builds raw source archives and wheels twice with SOURCE_DATE_EPOCH fixed to 946684800. After auditing both raw source archives against the selected files, it writes each audited tree into a source archive with fixed tar and gzip metadata. It compares both normalized source archives, rebuilds a wheel from the extracted normalized archive, and compares wheel bytes. It runs the complete tests and demo from that extracted release archive.

A second stage installs the wheel into a fresh isolated virtual environment and installs the extracted source into another fresh environment with preinstalled system build tools available. Both installed CLIs run outside the checkout. The installed acceptance script verifies opposing synthetic preferences, imported-profile compatibility, contribution arithmetic, abstention, extraction, store ingestion/rebuild/deletion, malformed overwrite rejection and private profile permissions. The source installation environment exposes system packages solely to provide its offline build backend. The wheel installation environment has no system packages.

To retain the exact validated wheel and source archive locally, use a fresh destination directory with an existing parent. Copying occurs after all checks pass.

    python3 scripts/verify_package.py --out /absolute/existing-parent/tastevector-validated

The checker prints SHA-256 digests and byte-comparison results for artifacts built from the selected inputs. Raw setuptools archives can contain the host's uid and gid, tar member timestamps and a gzip header timestamp from the build clock. The checker builds inside a private temporary directory with a fixed umask. The normalized archive uses sorted member paths, fixed modes and timestamps, numeric owner and group zero, and a gzip header without an original filename. The raw comparison is reported as `repeated_raw_sdist_bytes_identical`. `repeated_sdist_bytes_identical` refers to the normalized artifact that the checker installs and retains. These results describe the tested Python, setuptools, wheel and compression toolchain. Re-run the checks for a different toolchain.

MANIFEST.in is an explicit selection for the audited path. A raw setuptools build directly in a dirty checkout can discover additional matching Python sources or defaults. Use the staged checker before approving artifacts and inspect its selected paths after adding files. Explicit selection protects archive membership. Review the selected source contents independently for private information before any owner-approved distribution.

## Platform checks and release approval

The hosted workflow configures Linux and macOS on Python 3.11 and 3.13. It runs the tests, demo, compile checks and package check after installing its build tools. Configuring the workflow does not establish a hosted pass. Local verification records must identify the actual operating system and Python versions used.

For a standalone macOS check, provision Python 3.11 or newer with the project's build tools before using the script. From a reviewed checkout or a source archive containing the validation scripts, run:

    ./validation/release/verify_macos.py

The script builds and verifies the audited artifacts, uses a clean virtual environment and offline wheel install, runs automated and installed CLI checks, and exercises wide, narrow and Unicode teaching in real pseudoterminals. It checks correction, profile round trips and permissions, both forms of deletion, and the 60-second demo target. Pass `--linux-rehearsal` for the same local workflow on Linux. That flag records a Linux result. Keep the terminal summary with the platform record, including machine architecture and independently provisioned tool versions. [Platform evidence and release checklist](../validation/release/release-candidate.md)

Before a public release, verify that the distribution includes the MIT notice. Obtain and record name clearance, the mandatory consented pilot and rubric evidence, independent privacy/security acceptance, hosted platform results and explicit owner release approval.

TasteVector runs as a local CLI. It has no deployment service or default network path. A trusted terminal and private filesystem remain part of the operating boundary. Keep actual participant text, profiles, feedback, measurements, terminal records and exports outside repositories and cloud-connected agent workspaces. Detached exports and backups require owner-managed retention and deletion.
