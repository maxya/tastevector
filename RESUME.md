# RESUME — TasteVector

**As of 2026-11-26 · Phase 0.1 rename and P1 learning hardening passed local verification and independent review.**

## Vision and decision
Portable local personal judgment, learned from explicit comparisons and used to rank candidate artifacts from any agent. Scope: writing variants, not universal preferences. Algorithm (feature-based pairwise learning) is established; the product/UX/interoperability hypothesis needs real validation. Recent research warns that reward ranking does not guarantee downstream user benefit; compare prompt-based personalization and measure rework. The owner approved the TasteVector identity in ADR-006. License approval remains pending.

## Implemented / tested
- Phase 0.1 moved the Python package, metadata, CLI and project docs to TasteVector. Local `origin` resolves to `https://github.com/maxya/tastevector` for fetch and push. No obsolete name in repository paths or content. Tests, bootstrap, byte-for-byte demo comparison, offline wheel installation and Sam review passed on Linux / Python 3.14.10. See `harness/build-log.md`.
- P1 added Draft 7 schemas, versioned algorithm settings and input digests in profile v2, v1 profile compatibility, and independent numerical and grouped-holdout tests. All 27 tests and the bootstrap passed on Linux / Python 3.14.10. See `harness/build-log.md`.
- Python 3.11+ stdlib CLI `train`, `rank`, `next`, `evaluate`. Strict dataset/profile validation, feature-based regularized pairwise logistic learner, scope and same-task checks, tie/skip handling, range/margin/support abstention, unvoted pair selection, leave-one-task-out metrics.
- Synthetic feedback sets for opposing profiles and unseen candidates; no text extraction or model calls. `bash bootstrap.sh` on Linux / Python 3.13.5 passed 15 unit test methods and demo. Opposing profiles prefer brief vs elaborate. Toy held-out 18/18 at full coverage is only a mechanical smoke test on repeated synthetic patterns, NOT real-user accuracy. See `harness/phase-00-verification.txt`.
- Docs, editable diagrams, CI config, test gates, Codex prompts. Actual macOS/CI runs not performed.

## Not implemented / blockers
Interactive teaching UI, actual text rubric/extractor, feedback-store provenance and safe correction/deletion/rebuild, stale-profile invalidation, confidence calibration, feature validity testing, real held-out tasks/consenting users and crossover trial, optional adapter, license approval, independent privacy review. Heuristic abstention is not calibrated uncertainty. Printed rankings and profiles can reveal private taste; no real data in cloud-connected agent sessions. No evidence of product demand yet.

## Next session
Follow `AGENTS.md` and the phase gates in `PLANS.md`. P2 is next after approval. Scope includes the local comparison loop, owner-only feedback storage, correction, deletion, profile rebuild and stale-profile invalidation.

## Owner decisions
Approve the license, first writing use case, local extractor model or deterministic rubric, pilot consent/retention. Default: keep stdlib until demonstrated user value. No external pushes/deployment or real private data in Codex. Timing estimates are hypotheses, not commitments.
