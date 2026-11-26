# Verification log

## Phase 0 — handoff creation (2026-11-25)
Reference implementation and synthetic fixtures prepared. Actual execution results are appended after checks. No real data, remote provider, security audit, publication or CI runner execution has been performed.

Observed on Linux x86_64, Python 3.13.5: `bash bootstrap.sh` exit 0, 15 unit test methods pass (with additional subcases), two opposing synthetic profiles rank brief vs elaborate first, next pair selected; toy leave-one-task-out 18/18, 18/18 coverage. Synthetic groups intentionally repeat feature patterns; this is only a mechanical smoke test, not generalization or actual user accuracy. See `phase-00-verification.txt`. No model inference, real feedback, network or macOS CI tested. Owner acceptance pending.

## Phase 0.1 — TasteVector rename (2026-11-26)

- Preflight on Linux with Python 3.14.10 passed `make test` (15 tests) and `make demo`. Git was initialized on `main` with no commits and no origin configured.
- Renamed product, Python package, distribution, console command, imports, documentation and diagrams. No project-specific environment variables existed. Preserved the numeric and JSON behavior, MVP requirement IDs and external research citations. ADR-006 records the owner-approved identity.
- `git remote get-url origin` and `git remote get-url --push origin` both returned `https://github.com/maxya/tastevector` after setting the local Git config. No contact with the destination was needed.
- `make test` (15 tests), `make demo`, `bash bootstrap.sh`, `bash -n bootstrap.sh`, and `python3 -m compileall -q .` passed. The synthetic demo output matched the pre-rename baseline byte for byte. A wheel built with local setuptools and installed using `uv pip install --offline --no-index --no-deps` exposed `tastevector`. The installed CLI passed `train`, `rank`, `next`, and `evaluate` from outside the checkout.
- Checked project paths and file contents, including Python bytecode. Removing inherited bytecode and rerunning the checks cleared the remaining cache hits.
- Sam independently passed the rename review, including use of a pre-rename synthetic profile, diagram regeneration, unchanged fixtures and citations, and installed CLI verification. No material findings remained.
- Hosted CI, macOS and release checks remain pending. Next phase is P1 learning hardening.

## P1 — Learning hardening (2026-11-26)

- Added repository Draft 7 schemas for dataset v1 and profiles v1 and v2. The runtime enforces input limits, strict parsing and cross-field constraints. Training writes profile v2 with algorithm metadata and input fingerprints. The CLI still reads profiles produced before P1 for ranking and next-pair selection.
- `make test` and `bash bootstrap.sh` passed all 27 tests on Linux / Python 3.14.10. `make demo`, `bash -n bootstrap.sh`, and `python3 -m compileall -q .` passed. The offline wheel installed in a temporary virtual environment and passed all four CLI commands. Offline Draft 7 smoke checks passed with the locally available validator.
- The reference demo output matched the Phase 0 output byte for byte. A pre-P1 v1 profile and a v2 profile fitted on the same synthetic data gave identical rank and next-pair results. The independent gradient and scalar optimum checks passed.
- The harder four-task synthetic fixture yielded 8/12 correct, 5/12 covered and 2/5 correct among covered comparisons. Tests verify removal of the held-out task’s candidates and votes before fitting. Single-task input now counts decisive comparisons in the denominator even when training is impossible.
- Sam independently passed P1. In a single local comparison at 2,000 candidates, 10,000 decisive votes and 16 features, the P1 fit returned weights identical to the Phase 0.1 fit. The single-run timings were 10.330 seconds for Phase 0.1 and 10.516 seconds for P1. These checks use synthetic data and establish no real-user benefit or calibration.
- Hosted CI, macOS, independent privacy review and real-user validation remain pending. P2 is the next approval boundary.

## Full-roadmap preflight (2026-11-26)

On `main`, only README, Git ignore rules and hosted CI configuration were tracked at `dac346b`. Confirmed the canonical origin locally. Recorded the supplied P0–P1 files in local commit `3304d72` after inspection. On Linux / Python 3.14.10, `make test` passed 27 tests, `make demo` ranked brief and elaborate first under the two opposing synthetic profiles and `bash bootstrap.sh` completed. The toy result was 18/18 with full coverage.

Sam independently checked a clean archive of that commit, built the sdist and wheel, installed the wheel offline, ran all four installed CLI commands outside the checkout and checked profile mode 0600. Verdict: PASS WITH NONBLOCKING OBSERVATIONS. The initial sdist omitted files needed for its tests and documented demo. Carry this finding to P5 packaging. The installed grunt and sam roles run GPT-6.1 Sol.

## P2 — Local teaching

grunt implemented the private store, comparison and lifecycle commands and tests. Sam exercised an actual PTY comparison, confirmed detached export and deletion behavior and initially failed two medium findings. Checkout roots could receive state, and indentation could make a valid dataset export exceed the 2 MiB reader limit. The fixes check the destination itself and use compact bounded exports. Sam reproduced a successful 1,800,103-byte export/load roundtrip, confirmed oversize rejection occurs before creating the file and checked directory fsync after full deletion. Final verdict PASS. Integration ran `make test` (47 passed), `make demo` (passed) and `git diff --check`. Next P3.

## P3 — Writing extraction

Grunt implemented four frozen lexical features, a text manifest, source-matching ingestion, numerical rank portability and content-bound blind rating tools. The supplied illustrative fixture covers two of three proposals and explicitly identifies scores as synthetic. Sam independently tested extraction repeatability, interactive teaching through a PTY, rebuilding, unseen-task abstention, rubric anchors and null denominators. Verdict PASS for local engineering on the final 58-test tree. Integration passed `make test`, `make demo` and `git diff --check`. Also reran P2's 47 tests on Linux Python 3.12.12 and 3.13.17. The human agreement gate stays open. P4 work proceeds only on the independent pilot tooling and protocol.

## P4 — Pilot tooling and protocol

Two grunt work packages implemented frozen splits and baseline replay, and a separate fresh-task crossover. Tests exercise deterministic acquisition before revealing labels, missing/tie/skip handling, source identity, incomplete budgets and crossover quality failures. Sam found a medium canonical-context defect where Python equality accepted a type-changed training version. Remediation hashes the actual reconstructed context and shared source texts. Pair-level intervals were replaced with whole-task bootstrap intervals. Integration corrected exact-threshold handling, plan type checks and documented the distinction between a transfer bundle and the blinded per-pair model request. Sam independently exercised the 2,353,123-byte prompt import and a five-participant invented crossover at exactly 20%. Final verdict PASS WITH NONBLOCKING OBSERVATIONS for engineering. `make test` passed 82 tests, `make demo`, compileall and diff checks passed. The local synthetic split smoke had three held-out tasks and nine decisive held-out pairs; larger training budgets were explicitly unreached. Human agreement, participant outcomes, the actual external local-model baseline and usefulness decision remain pending.

## P5 — Local interchange and packaging

Grunt implemented private profile import, ranking explanations and CLI help. A second grunt work package fixed missing sdist assets with an explicit 57-file source manifest and offline archive/install checks. Sam identified hidden reason entry could fall back to visible input. The correction aborts on terminal-control failure. Sam verified via PTY that the command returns 2 with unchanged feedback. Integration passed `make test` (94), `make demo` and `make package-check` on Linux/Python 3.14.10. CPython 3.11.18 was provisioned into /tmp to run the minimum-version suite and demo locally; both passed. Sam independently retained and inspected both distributions, installed the wheel, and verified v1/v2 private profile interchange. Verdict PASS. Wheel SHA-256 `1bd7187466beef1044b0a5a09feefc59b81c1d80c3a0fbd8e5cad9b78e34eea8` matched the repeated and sdist-derived wheel. Raw sdist bytes differed; selected payload matched. The timed Linux demo took 0.392 s in one run. Hosted runners and macOS were not exercised. A public name lookup is recorded in LICENSE-NOTES.md. No package publication or license grant.
