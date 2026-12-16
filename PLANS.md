# Implementation roadmap

## Product validation following the accepted checkpoint

The owner accepted P0–P5 at `3611cc1`. This work reuses that implementation, its splits and its decision thresholds. Only synthetic data may be used in agent sessions. The owner selected MIT. Collection, external inference and publication have separate owner gates.

| Phase | Local work package | Evidence required to close the product or release gate |
|---|---|---|
| V1 | Reproducible frozen evaluation, matched evidence budgets, related-task screening, behavioral and workflow measures | Blinded held-out participant results and baseline comparisons with denominators |
| V2 | Trace sensitive data from collection to deletion, assess protections and prepare notice, consent and retention proposal | Owner approval for the actual operator, machine, retention period and collection procedure |
| V3 | Rehearse the participant kit on invented writing using local files, quality checks, counterbalancing and individual/aggregate reporting | At least five independent consenting participants and observed outcomes |
| V4 | Prepare blinded generic, explicit-instruction and matched-example model conditions and a reproducible run record | Actual authorized model execution with recorded responses and settings |
| V5 | Verify local installs, investigate archive reproducibility, provide a standalone macOS acceptance script and review CI | Observed native macOS and hosted matrix runs |
| V6 | Prepare prospective public materials and decide whether the available evidence justifies release | Name clearance, verification of the MIT notice, acceptance of the evidence and explicit owner release approval |

**Validation disposition:** Sam passed all six local preparation packages. V1 numerical evidence is recorded, V2 needs owner approval of the actual study setup, V3 needs independent participants, V4 needs actual model execution, V5 needs native macOS and hosted runs, and V6 needs name clearance and a new release decision. The present public release recommendation is NO-GO. The [handoff](RESUME.md) and [build log](harness/build-log.md) identify commits, commands and review findings.

## Execution ledger (2026-11-26)

The owner authorized local implementation through P5 and a separate release-readiness review. The main agent integrates, grunt implements and Sam independently reviews each change. Each local gate includes the full tests, synthetic demo, diff inspection and a local commit. Real participants, hosted runs and publication have separate gates.

| Phase | Implementation package and acceptance evidence | Dependency / status |
|---|---|---|
| P0–P1 | Re-run tests, demo and bootstrap, preserve supplied source as a reviewable Git baseline | Verified locally at `3304d72` |
| P2 | Implement compare, inspect, correct, forget, rebuild and explicit export in the CLI and private store. Exercise owner permissions, consent, provenance, interrupted updates and stale profile handling with synthetic fixtures. | Accepted locally, Sam PASS, 47 tests |
| P3 | Connect a bounded offline writing extractor to the teaching workflow, document feature anchors, exercise stable snapshots, deterministic scores and independent human agreement measurement. | Local engineering PASS, 58 tests. Human agreement and practical validity pending. |
| P4 | Provide frozen group partitions, identical held-out pairs across baselines, budgeted active/random learning curves and a counterbalanced crossover protocol with outcome reporting. Test the mechanics on invented data. | Local engineering passed with observations, 82 tests. Participant evidence, agreed retention and an actual model baseline are outstanding. |
| P5 | Verify the CLI, local profile interchange and clean source/wheel installation, document limitations, run synthetic demo and release checks. | Local engineering PASS. Hosted matrix, name clearance and owner release approval remain outstanding. |
| Final | Independent whole-project review, installed CLI workflows, negative tests and privacy checks, review Git contents and reconcile each MVP requirement against evidence. | Final independent local PASS, 96 tests on four Linux Python versions. Public release BLOCKED on outstanding external gates. |

Proposed 5–8 weeks part-time for a focused 0.1 if gates pass. Phase 0 is supplied. Phase 0.1 verifies the canonical project identity before development resumes. Keep scope to technical writing until actual usefulness is established.

| Phase | Work packages / dependencies | Gate / evidence |
|---|---|---|
| P0 Foundation (delivered proof) | Versioned data, strict validation, pairwise learner, rank/abstain, next pair, grouped evaluation, synthetic examples, docs | `make test`, `make demo`; actual evidence; owner review pending |
| P0.1 Project rename (verified locally) | Migrate product, repository, Python package and CLI identity to TasteVector | Check configured origin, scan names, verify package and CLI, run offline bootstrap and CI commands, and resolve independent review findings |
| P1 Harden learning (verified locally, 2026-11-26) | JSON schemas, conformance vectors, test numerical stability, contradictory votes, drift, range handling; independent reference tests, model version provenance | Deterministic gold, holdout no leakage, abstention cases and independent review pass |
| P2 Teach loop (accepted locally) | Local terminal compare UI, explicit feedback storage, stable task grouping and snapshot IDs, correction/delete/rebuild/export, permissions and provenance; no remote calls | Owner can teach, inspect, correct/delete and rebuild; tie/skip retained; stale profiles invalidated; tests |
| P3 Extractor (local engineering passed; human gate open) | Anchor rubric, deterministic writing features, optional local LLM, extractor version, reproducibility and quality check; no fallback | Human rubric agreement and repeatability measured; data not sent to external endpoint; no arbitrary tool use |
| P4 Pilot (tooling verified; participants pending) | Freeze group splits, random/prompt/generic/nearest baselines; learning curves, active vs random comparisons, crossover rework/time | GOALS.md targets or documented pivot; consent and privacy gates. No fabricated users/results. |
| P5 Public release (local packaging verified; release on hold) | Name clearance, MIT license inclusion, UX polish, local CLI contract, import/export, optional local adapter only if needed, docs and synthetic demo | Clean macOS/Linux CI, review, license, private data scan, reproducible evidence, owner release approval |
| P6 Later (separate approval) | Vision rubric, domain-specific profile packs, learned extractor calibration, safe opt-in MCP ID/score, alternative models | Each new scope validated; no centralized user profile store or default sharing |

## Integration order
First user workflow is a local shortlist of generated proposals. CLI takes candidate features, ranks, returns local result. Only after useful compare loop, support file input and local model extractor. Prefer a tiny adapter to existing agent workflows instead of building a new orchestrator. A future MCP tool must explicitly disclose even ranking outputs to cloud host; no raw history. If users cannot articulate rubrics, experiment with local learned features only after deterministic baseline.

## Launch hypothesis
30-second demo: show two people making different choices among same good outputs, train two profiles, then rank an unseen task differently; both can abstain. No external service. Publish documented synthetic demonstration and consented pilot aggregate metrics, emphasize not a mind-reader. Initial targets 10 repeat users and 100 GitHub stars; no forecast. Track teach-to-use conversion, repeated rankings, feedback burden, outside integrations and actual user time savings. Don't build marketplace or SaaS before usefulness.

## Architectural improvements roadmap (2026-11-29 audit)

Pending the owner's first private session (`validation/reassessment/OWNER.md`) and explicit approval to evolve beyond the `writing-lexical-v1` baseline, sequence the representation and learner upgrades in order:

| Package | Scope | Acceptance gate |
|---|---|---|
| R1 Newton/IRLS + Laplace abstention | Replace 500-step GD in `tastevector/core.py` with damped Newton-Raphson; expose Hessian `H⁻¹` for directional uncertainty `σ(d)` abstention and `next_pair` acquisition | Matches/improves convex optimum to `1e-10`; improves selective accuracy/coverage on frozen holdouts without false box-edge abstentions |
| R2 Context-conditioned Profile v3 | Add optional task `context_tags` and hierarchical `w_global + w_context` weights (keeping v1/v2 backward compatibility) | Resolves opposite-winner contextual tasks in `validation/reassessment/FAILURES.md` with strict schema/provenance tests |
| R3 Pluggable `RubricExtractor` registry | Decouple `extract_manifest`/`validate_source` from hardcoded `WritingExtractor`; add opt-in loopback `writing-rubric-local-v1` scorer with content-hash caching | Offline deterministic replay tests pass; zero external network egress by default |
| R4 Explicit-rule hybrid benchmark | Compare `explicit rules` vs `learned weights` vs `rules + learned weights` on unseen tasks and human-labeled comparisons | Measured accuracy and rework-time lift over rules-only baseline before any production/MCP release |
