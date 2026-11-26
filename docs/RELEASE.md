# Local installation and release verification

TasteVector requires Python 3.11+ on macOS or Linux and has no runtime dependencies. The package remains experimental. A license decision, human evaluation, external platform checks and owner release approval are outstanding release gates.

## Source installation

Create a virtual environment from the reviewed checkout or an extracted source archive. Provision the build prerequisites in that environment, then install locally.

    python3 -m venv .venv
    .venv/bin/python -m pip install "setuptools>=68" wheel
    .venv/bin/python -m pip install --no-build-isolation --no-deps .
    .venv/bin/tastevector --help

Provisioning build prerequisites may download packages. For an offline machine, provide reviewed local wheels and use pip's --no-index and --find-links options. Installation from an existing TasteVector wheel needs no build backend and uses the following command with the actual artifact path.

    .venv/bin/python -m pip install --no-index --no-deps /absolute/path/tastevector-0.0.1-py3-none-any.whl

The source archive includes the tests, synthetic examples, schemas, documentation, Makefile and demo script. Run make test and make demo from its extracted directory. The wheel contains runtime modules and distribution metadata. Keep the source archive alongside the wheel when using the checkout-oriented examples or documentation.

## Audited packaging check

The local checker needs already installed build, setuptools and wheel packages. It uses uv when available, with an isolated temporary cache, or pip from the created virtual environments. The verification itself runs with package-index access disabled.

    make package-check

The checker reads only the explicit files listed in MANIFEST.in and stages them in a temporary directory. It rejects symlinks in every source path component and exercises an invented parent-symlink rejection. It injects additional invented unlisted package and fixture files into an intermediate source copy, then confirms those files cannot enter the selected build. It builds the source archive and wheel twice with SOURCE_DATE_EPOCH fixed to 946684800, inspects archive membership and content, rebuilds a wheel from the extracted source archive, and compares wheel bytes. It runs the complete tests and demo from the extracted source archive.

A second stage installs the wheel into a fresh isolated virtual environment and installs the extracted source into another fresh environment with preinstalled system build tools available. Both installed CLIs run outside the checkout. The installed acceptance script verifies opposing synthetic preferences, imported-profile compatibility, contribution arithmetic, abstention, extraction, store ingestion/rebuild/deletion, malformed overwrite rejection and private profile permissions. The source installation environment exposes system packages solely to provide its offline build backend. The wheel installation environment has no system packages.

To retain the exact validated wheel and source archive locally, use a fresh destination directory with an existing parent. Copying occurs after all checks pass.

    python3 scripts/verify_package.py --out /absolute/existing-parent/tastevector-validated

The checker prints actual SHA-256 digests and byte-comparison results. Identical repeated wheel bytes and an identical source-derived wheel establish reproducibility for the observed toolchain and selected inputs. The source archive comparison is reported separately. Build metadata timestamps may change source archive bytes. Use the actual printed result when describing reproducibility. The check provides no claim for other Python, setuptools or wheel versions.

MANIFEST.in is an explicit selection for the audited path. A raw setuptools build directly in a dirty checkout can discover additional matching Python sources or defaults. Use the staged checker before approving artifacts and inspect its selected paths after adding files. Explicit selection protects archive membership. Review the selected source contents independently for private information before any owner-approved distribution.

## Platform checks and release approval

The hosted workflow configures Linux and macOS on Python 3.11 and 3.13. It runs the tests, demo, compile checks and package check after installing its build tools. Configuring the workflow does not establish a hosted pass. Local verification records must identify the actual operating system and Python versions used.

Before a public release, obtain and record the license choice and copyright owner, name clearance, the mandatory consented pilot and rubric evidence, independent privacy/security acceptance, hosted platform results and explicit owner release approval. Update release metadata and include the approved full license text only after that decision.

TasteVector runs as a local CLI. It has no deployment service or default network path. A trusted terminal and private filesystem remain part of the operating boundary. Keep actual participant text, profiles, feedback, measurements, terminal records and exports outside repositories and cloud-connected agent workspaces. Detached exports and backups require owner-managed retention and deletion.
