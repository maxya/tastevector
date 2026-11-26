# RESUME — TasteVector

**Release decision on 2026-11-26: hold.** The local Python package and executable are both named `tastevector`. The canonical checkout is on `main` at [maxya/tastevector](https://github.com/maxya/tastevector). The local engineering roadmap through P5 is implemented. Public release depends on the remaining human, platform and owner gates below.

## What works

- A bounded, deterministic extractor turns English technical proposals into four versioned numeric writing features. Anchored instructions, a blank blinded rating template and an agreement report support independent assessment.
- The terminal teaching workflow binds text to candidate snapshots, records explicit A/B/tie/skip choices within a task, randomizes sides and records consent and provenance. The owner can inspect, correct, delete, rebuild, rank and export. One locked atomic state update invalidates the managed profile on changes.
- The regularized pairwise learner ranks within a scope and rubric. It reports relative scores, optional feature contributions and reasons for abstention. Dataset v1 and profile v1/v2 interoperate. Profile exports and imports are detached private copies.
- Frozen group splits, randomized and low-margin learning curves, rubric and nearest-neighbor baselines, blinded prompt prediction imports, task-group bootstrap intervals and paired crossover reports support local evaluation. Human ratings, model outputs and workflow outcomes must be supplied independently.
- The Python runtime uses the standard library. It has no network adapter, model download, database service or telemetry. Package checks exercise the wheel and source installation outside the checkout.

## Engineering record

| Phase | Commit | Independent reviewer result |
|---|---|---|
| P0–P1 supplied foundation | `3304d72` | Sam passed with a packaging observation. P5 resolved the missing sdist fixtures and docs. |
| P2 teaching and retention | `7753bfb` | PASS after fixes for checkout-root storage and export/import size compatibility. |
| P3 writing extraction | `c5c2b31` | PASS for local engineering and repeatability. Independent human rubric agreement remains open. |
| P4 pilot tooling | `3e8befc` | PASS WITH NONBLOCKING OBSERVATIONS. Canonical prompt validation was repaired, task-group uncertainty added and the per-pair blinding protocol clarified. |
| P5 local release work | `06f6dff` | PASS after correction-reason entry was made to fail closed on terminal echo-control failure. |

The main agent integrated the work. The available configured grunt and sam roles used GPT-6.1 Sol. The implementation and independent review ran as separate agents. Per-phase commands, results and remediation are in [the build log](harness/build-log.md). [PLANS.md](PLANS.md) is the phase ledger.

## Verification

Sam’s final whole-project verdict is **PASS for local engineering, BLOCKED for public release**. Requirements TE-01 through TE-05 passed local verification. TE-06 still needs independent human rubric agreement. TE-07 still needs an actual pilot and a workflow-benefit decision. TE-08 passed local CLI and package verification. Hosted execution, macOS and owner release gates are open. No material engineering finding remained after re-review.

The final suite passed **96 tests** and the demo on Linux x86-64 with CPython **3.11.18, 3.12.12, 3.13.17 and 3.14.10**. Sam independently repeated the minimum and newest runtimes. Grunt exercised the installed owner workflow with 12 invented proposals across three tasks, saved 16 comparisons, checked stale-profile rejection and contributions, imported an exported profile, and verified single and complete deletion. The final integration added wrapped side-by-side terminal presentation with labeled fallbacks; Sam verified 120-column, 80-column and Unicode paths through an actual PTY.

The audited release check passed from the selected source files, including extracted-sdist tests and installations from source and wheel. Both uv and pip offline installation paths were exercised. The repeated wheel and the wheel derived from the sdist matched SHA-256 `78fe4b80201d19017f6fc32de2535af3c3722c03f6bd01c4a0dd6894e409be94`. Repeated source archive bytes differed; their selected payload was checked against the source. All 57 tracked files matched the release manifest, and targeted name and credential-pattern scans found no matches. These checks provide engineering evidence, with a dedicated real-data privacy review still outstanding.

The toy six-task comparison yields 18/18 decisive predictions with full coverage. The separate harder four-task fixture yielded 8/12 correct, 5/12 covered and 2/5 correct among covered comparisons. These fixtures test ranking mechanics and failure handling. No participant result, measured workflow saving or calibrated confidence estimate exists.

## Continue from this checkpoint

1. Confirm a trusted isolated local environment, complete the security/privacy review for the intended pilot and agree on consent, retention, withdrawal and export handling. Keep private data outside Git and outside cloud-connected agent sessions. Logical deletion covers the managed store. The owner controls detached copies, terminal logs and backups.
2. Collect independent blinded rubric scores using the [rubric protocol](docs/WRITING-RUBRIC.md). Inspect feature agreement and decide whether to freeze this rubric for a real pilot.
3. With at least five consenting participants, run the [frozen pilot](docs/PILOT-CLI.md) and [fresh-task crossover](docs/CROSSOVER.md) as specified in [the evaluation protocol](docs/EVALUATION.md). Measure the actual explicit-prompt baseline. Resolve the distinction between overall and selective accuracy before viewing outcomes. Check accuracy, coverage, comparison burden, quality failures and median rework-time reduction against [GOALS.md](GOALS.md). Record proceed, pivot or insufficient evidence.
4. Obtain macOS and hosted Linux/macOS CI evidence, complete name clearance, approve a license and copyright attribution, then make the owner release decision. No license, publication, external deployment or push occurred in this run.
5. Reproduce the local evidence from the checkout with `make test`, `make demo`, `bash bootstrap.sh` and `make package-check`. Use the [release guide](docs/RELEASE.md) for installation and artifact retention. The hosted workflow is configured separately from locally executed checks.

If pilot evidence supports further work, prioritize abstention calibration and preference drift on fresh task groups. Local-model adapters, MCP, vision and P6 domain extensions require separately approved scope.
