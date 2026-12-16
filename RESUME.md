# RESUME — TasteVector

**Public release recommendation on 2026-11-26: NO-GO.** The local Python package and executable are both named `tastevector`. The canonical checkout is on `main` at [maxya/tastevector](https://github.com/maxya/tastevector). The local engineering roadmap through P5 is implemented. Public release depends on the remaining human, platform and owner gates below.

The owner adopted the [MIT License](LICENSE). Local history cleanup is recorded in `4d7b3e5`. Verify the remote history and selected distribution contents before publication. The historical commit IDs below predate cleanup. The current local history records the P0–P5 checkpoint at `9e40217`, the validation handoff at `f07c585`, preregistration at `c34ac0c` and the reassessment implementation at `414572c`.

## Current decision after representation reassessment

**Retain the current implementation as a writing-style baseline and revise the broader personalization hypothesis.** The accepted engineering checkpoint is `57df6ad`. The next action is the [first private owner session](validation/reassessment/OWNER.md) using invented candidates and genuine choices on the owner's device. Read the unseen drafts and make a choice before inspecting scores. Keep this rehearsal separate from the formal pilot. Anyone familiar with the materials should disclose that exposure before being considered for the blinded pilot.

- [Frozen failure analysis](validation/reassessment/FAILURES.md). Numeric training and test tasks contain identical feature differences with opposite choices. All four held-out tasks share one context sign. At 30 requests all three withheld directions were wrong, yet the model still issued one wrong recommendation. At 40 it withheld five correct directions and one wrong direction. No writing extractor runs in this numeric fixture.
- [Isolated experiment](validation/reassessment/EXPERIMENT.md). Freeze commit `018b3e3` precedes scoring. At 12 comparisons the four lexical features returned two correct choices out of six subjective pairs and tied on four. A hand-specified recommendation attribute and context interaction returned five correct choices and missed a paraphrase. Oracle annotations resolved all six. No accuracy or labor benefit has been measured with people.
- [Architecture comparison and decision branches](validation/reassessment/ARCHITECTURE.md). If substantive differences recur, seek owner approval to compare a directly stated rule against learning a small number of explicit, context-aware attributes. Investigate paraphrases, unknowns and correctness as separate outcomes. Evidence of benefit over the simpler rule on new tasks would justify considering a production proposal.

Independent review of research commit `942e02b`: Sam passed failure analysis, architecture and the owner guide, and passed the experiment with its recorded orientation deviation. Sam independently fitted the original objective and checked both experiment budgets, reran the terminal walkthrough, and confirmed 109 tests and the demo passed. Every contextual target in the exploratory fixture appeared first. Always picking the first candidate would score 4/6 overall. Interpret the richer representation's result in light of that imbalance and the supplied context rule.

No approval for architectural changes, participant recruitment or providers follows from this work. The following P0–P5 and V1–V6 sections preserve earlier engineering and release gates.

## What works

- A bounded, deterministic extractor turns English technical proposals into four versioned numeric writing features. Anchored instructions, a blank blinded rating template and an agreement report support independent assessment.
- The terminal teaching workflow binds text to candidate snapshots, records explicit A/B/tie/skip choices within a task, randomizes sides and records consent and provenance. The owner can inspect, correct, delete, rebuild, rank and export. One locked atomic state update invalidates the managed profile on changes.
- The regularized pairwise learner ranks within a scope and rubric. It reports relative scores, optional feature contributions and reasons for abstention. Dataset v1 and profile v1/v2 interoperate. Profile exports and imports are detached private copies.
- Frozen group splits, randomized and low-margin learning curves, rubric and nearest-neighbor baselines, blinded prompt prediction imports, task-group bootstrap intervals and paired crossover reports support local evaluation. Human ratings, model outputs and workflow outcomes must be supplied independently.
- The Python runtime uses the standard library. It has no network adapter, model download, database service or telemetry. Package checks exercise the wheel and source installation outside the checkout.

## Accepted P0–P5 engineering record (checkpoint `3611cc1`)

| Phase | Commit | Independent reviewer result |
|---|---|---|
| P0–P1 supplied foundation | `3304d72` | Sam passed with a packaging observation. P5 resolved the missing sdist fixtures and docs. |
| P2 teaching and retention | `7753bfb` | PASS after fixes for checkout-root storage and export/import size compatibility. |
| P3 writing extraction | `c5c2b31` | PASS for local engineering and repeatability. Independent human rubric agreement remains open. |
| P4 pilot tooling | `3e8befc` | PASS WITH NONBLOCKING OBSERVATIONS. Canonical prompt validation was repaired, task-group uncertainty added and the per-pair blinding protocol clarified. |
| P5 local release work | `06f6dff` | PASS after correction-reason entry was made to fail closed on terminal echo-control failure. |

For the P0–P5 run, the configured grunt and sam roles used GPT-6.1 Sol. The implementation and independent review ran as separate agents. Per-phase commands, results and remediation are in [the build log](harness/build-log.md). [PLANS.md](PLANS.md) is the phase ledger.

## P0–P5 verification at the accepted checkpoint

Sam’s final whole-project verdict is **PASS for local engineering, BLOCKED for public release**. Requirements TE-01 through TE-05 passed local verification. TE-06 still needs independent human rubric agreement. TE-07 still needs an actual pilot and a workflow-benefit decision. TE-08 passed local CLI and package verification. Hosted execution, macOS and owner release gates are open. No material engineering finding remained after re-review.

The final suite passed **96 tests** and the demo on Linux x86-64 with CPython **3.11.18, 3.12.12, 3.13.17 and 3.14.10**. Sam independently repeated the minimum and newest runtimes. Grunt exercised the installed owner workflow with 12 invented proposals across three tasks, saved 16 comparisons, checked stale-profile rejection and contributions, imported an exported profile, and verified single and complete deletion. The final integration added wrapped side-by-side terminal presentation with labeled fallbacks; Sam verified 120-column, 80-column and Unicode paths through an actual PTY.

The audited release check passed from the selected source files, including extracted-sdist tests and installations from source and wheel. Both uv and pip offline installation paths were exercised. The repeated wheel and the wheel derived from the sdist matched SHA-256 `78fe4b80201d19017f6fc32de2535af3c3722c03f6bd01c4a0dd6894e409be94`. Repeated source archive bytes differed; their selected payload was checked against the source. All 57 tracked files matched the release manifest, and targeted name and credential-pattern scans found no matches. These checks provide engineering evidence, with a dedicated real-data privacy review still outstanding.

The toy six-task comparison yields 18/18 decisive predictions with full coverage. The separate harder four-task fixture yielded 8/12 correct, 5/12 covered and 2/5 correct among covered comparisons. These fixtures test ranking mechanics and failure handling. No participant result, measured workflow saving or calibrated confidence estimate exists.

## V1–V6 validation handoff

Sam independently passed the local benchmark, privacy assessment, pilot kit, platform rehearsal and proposed release materials. The V1–V6 grunt and sam runtime configurations both specify GPT-6.2 Sol, medium effort. Earlier role-description prose still names the previous generation. No product scoring code, accepted fixtures or release thresholds changed. Final remediation at `77ef7ea` keeps generic and equal-feedback judges available when someone declines a preference statement; the instruction-only score stays unavailable. All 109 tests and the demo passed under a private umask on Linux with CPython 3.11.18, 3.12.12, 3.13.17 and 3.14.10. Sam independently repeated the minimum and newest runtimes and the integrated platform rehearsal. Raw source archive bytes differed. The normalized source archives and wheels reproduced byte for byte on this toolchain.

| Package | Evidence and status |
|---|---|
| V1 / V4, `8373293` | Reproducible frozen task-group and comparison-budget scoring, cross-family screening, and physically separate blinded generic, instruction-only and equal-feedback judge requests. Refusals, missing predictions, abstentions and wrong returned predictions are distinguished. An actual local, inexpensive cloud or frontier judge has yet to be run. [Method and observed synthetic results](validation/method/RESULTS.md) |
| V2, `41b2333` | Sensitive data inventory, local access and storage boundaries, correction and withdrawal procedures, participant notice and proposed retention periods. The owner must approve the operating environment and complete the study notice before collection. [Privacy assessment](validation/pilot/PRIVACY.md) |
| V3, `02c9012` | Rehearsed on invented material, including five scripted slots. A frozen kit covers genuine training/held-out choices, repeat consistency, independent rubric ratings, three counterbalanced workflow conditions, effort, final quality, and individual/cohort reports with missingness. No participant was recruited. [Coordinator kit](validation/pilot/README.md) |
| V5 / V6, `8e105ec` | Audited normalized sdist and wheel verification, native macOS verification script exercised in Linux rehearsal, CI configuration review and draft release materials. Native macOS, hosted CI, name clearance and publication approval remain open. [Release candidate](validation/release/release-candidate.md) |

### Why release remains on hold

On the 30-attempt numeric stress fixture, TasteVector got 18 of 22 directions right, covered 19 and was right on 18 of those 19. Generic rubric ranking got 21/22 and nearest neighbor got 20/22. The separate invented writing case scored 23/24 directionally but covered 14/24, below 60%. Its artificial labels are derived from the same lexical features used by the learner. A documented pair of meaningfully different proposals maps to an identical feature vector. No synthetic result measures whether real preferences are stable, whether four writing features suffice, or whether labeling costs less than the rework it saves.

### Existing formal-pilot and release gates

1. Rehearse locally from the source root with `python3 -m unittest discover -s tests -p test_validation_kit.py`. Review the notice, study contact, withdrawal/expiry dates, offline device and eligibility. Freeze the accuracy interpretation, model/rubric settings, family audit and participant roster before observing outcomes.
2. Only after owner approval and individual opt-in, run the [participant and coordinator workflow](validation/pilot/README.md) with at least five independent participants. Aim for six to cover all six three-condition presentation orders. Keep individual preferences, profiles and assessments on the approved local setup. Report both overall and selective accuracy, coverage, comparison burden, quality failures, time savings and missingness.
3. Run an approved offline model with recorded identifier, prompts, responses, settings and available usage/timing. For a separate hosted synthetic-only comparison, obtain owner approval of the precise inputs, provider, cost and handling first. Neither a scripted output nor a participant label can replace an actual model judgment.
4. On an actual Mac with the build prerequisites already present, run `./validation/release/verify_macos.py` and retain the platform report. Obtain hosted matrix evidence through a separately authorized run. Record name clearance and verify inclusion of the owner-approved [MIT License](LICENSE) in release artifacts. Publication remains on hold.
5. Apply the existing [goals](GOALS.md) and document a release, pivot or hold decision. The 40-attempt row is exploratory. End-to-end generation using conventional personalized prompting is a separate experiment from reordering a fixed shortlist. Keep P6 and adapters deferred pending pilot evidence.

## Architectural audit update (2026-11-29)

Verified locally on Linux: `make test` (**109/109 tests pass**, `7.39s`) and `make demo` pass cleanly. Added post-reassessment architectural roadmap packages **R1–R4** (`R1` damped Newton-Raphson + Laplace uncertainty abstention, `R2` context-conditioned Profile v3, `R3` pluggable `RubricExtractor` registry + loopback local rubric scorer, `R4` explicit-rule hybrid benchmark) to [PLANS.md](PLANS.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and `ADR-010`–`ADR-012` in [docs/DECISIONS.md](docs/DECISIONS.md). All remain gated on the owner's first private session (`validation/reassessment/OWNER.md`) and explicit approval.

See the [roadmap](PLANS.md), [decision log](docs/DECISIONS.md) and [verification log](harness/build-log.md) for continuity.

## Local repair audit (2026-12-16)

The Linux suite grew from 109 to 122 tests. All 122 tests and the synthetic demo passed on CPython 3.12.12, 3.13.17 and 3.14.10. The repairs cover private file permissions, hidden reason entry, managed profile provenance, frozen pilot inputs, report integrity and source archive completeness. See the [build log](harness/build-log.md) for verification and limits.

Keep each pilot's source records and Python toolchain available through aggregation under the approved retention policy. Reports now require reproducible inputs. The next step remains the private owner session. Release, collection, external model execution and R1–R4 remain gated.
