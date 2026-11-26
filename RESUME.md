# RESUME — TasteVector

**As of 2026-11-26.** TasteVector is the local Python package and CLI. The canonical repository is https://github.com/maxya/tastevector on branch `main`. Local implementation through the approved MVP is authorized.

## Vision and decision
Portable local personal judgment, learned from explicit comparisons and used to rank candidate artifacts from any agent. Scope: writing variants, not universal preferences. Algorithm (feature-based pairwise learning) is established; the product/UX/interoperability hypothesis needs real validation. Recent research warns that reward ranking does not guarantee downstream user benefit; compare prompt-based personalization and measure rework. The owner approved the TasteVector identity in ADR-006. License approval remains pending.

## Implemented / tested
- Phase 0.1 moved the Python package, metadata, CLI and project docs to TasteVector. Local `origin` resolves to `https://github.com/maxya/tastevector` for fetch and push. No obsolete name in repository paths or content. Tests, bootstrap, byte-for-byte demo comparison, offline wheel installation and Sam review passed on Linux / Python 3.14.10. See `harness/build-log.md`.
- P1 added Draft 7 schemas, versioned algorithm settings and input digests in profile v2, v1 profile compatibility, and independent numerical and grouped-holdout tests. All 27 tests and the bootstrap passed on Linux / Python 3.14.10. See `harness/build-log.md`.
- Python 3.11+ stdlib CLI `train`, `rank`, `next`, `evaluate`. Strict dataset/profile validation, feature-based regularized pairwise logistic learner, scope and same-task checks, tie/skip handling, range/margin/support abstention, unvoted pair selection, leave-one-task-out metrics.
- Synthetic feedback sets for opposing profiles and unseen candidates; no text extraction or model calls. `bash bootstrap.sh` on Linux / Python 3.13.5 passed 15 unit test methods and demo. Opposing profiles prefer brief vs elaborate. Toy held-out 18/18 at full coverage is only a mechanical smoke test on repeated synthetic patterns, NOT real-user accuracy. See `harness/phase-00-verification.txt`.
- Docs, editable diagrams, CI config, test gates, Codex prompts. Actual macOS/CI runs not performed.

## Current checkpoint

The supplied source through P1 is tracked in `3304d72`. Its 27 tests and demo passed again from a clean archive. Sam independently built and installed the wheel and exercised all four original CLI commands. The sdist lacked the fixtures and scripts required for reproduction, a P5 packaging item.

P2 adds an owner-only local store with candidate snapshot binding, explicit terminal comparisons, consent and randomized presentation, inspection, correction, deletion, deterministic rebuild, managed ranking and explicit export. Portable exports, original inputs and backups require owner-managed deletion.

Sam passed P2 after verifying checkout-root rejection and an export/load roundtrip near the dataset limit. All 47 tests and the demo passed. P2 commit `7753bfb`.

P3 adds local technical-writing extraction, a frozen anchored rubric, blank snapshot-bound ratings templates and an agreement report with missing-rating denominators. Sam passed the local engineering gate including a PTY workflow and byte-identical extractions. Integration passed 58 tests and the synthetic demo. No human agreement has been measured. P3 commit `c5c2b31`.

P4 implements task-partitioned pilot replay, four baseline comparisons including an external prompt-prediction import, task-group bootstrap intervals and a randomized crossover plan/report. Sam passed local engineering with a protocol wording observation. The guide now identifies the batch as a coordinator bundle and specifies one randomized blinded request per pair. All 82 tests and demo passed. No participant or model results were collected. P4 commit `3e8befc`.

P5 adds complete v1/v2 profile import, opt-in per-feature rank explanations, hidden correction-reason entry and an offline audited source/wheel build. Sam passed the local gate after grunt fixed hidden-input fallback. The final P5 tree passed 94 tests and installed acceptance. Repeated wheel builds and the wheel built from the sdist matched byte for byte. Raw sdists differed. Next is the independent whole-project release-readiness audit.

## Continuation

Follow the execution ledger in [PLANS.md](PLANS.md) and the command evidence in [the build log](harness/build-log.md). Use only invented fixtures in agent sessions. Human rubric ratings, a consented pilot, security/privacy clearance for real data, macOS and hosted CI, name clearance, licensing and owner release approval are outstanding.
