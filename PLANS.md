# Implementation roadmap

Proposed 5–8 weeks part-time for a focused 0.1 if gates pass. Phase 0 is supplied. Phase 0.1 verifies the canonical project identity before development resumes. Keep scope to technical writing until actual usefulness is established.

| Phase | Work packages / dependencies | Gate / evidence |
|---|---|---|
| P0 Foundation (delivered proof) | Versioned data, strict validation, pairwise learner, rank/abstain, next pair, grouped evaluation, synthetic examples, docs | `make test`, `make demo`; actual evidence; owner review pending |
| P0.1 Project rename (verified locally) | Migrate product, repository, Python package and CLI identity to TasteVector | Check configured origin, scan names, verify package and CLI, run offline bootstrap and CI commands, and resolve independent review findings |
| P1 Harden learning (verified locally, 2026-11-26) | JSON schemas, conformance vectors, test numerical stability, contradictory votes, drift, range handling; independent reference tests, model version provenance | Deterministic gold, holdout no leakage, abstention cases and independent review pass |
| P2 Teach loop (3–6 sessions) | Local terminal compare UI, explicit feedback storage, stable task grouping and snapshot IDs, correction/delete/rebuild/export, permissions and provenance; no remote calls | Owner can teach, inspect, correct/delete and rebuild; tie/skip retained; stale profiles invalidated; tests |
| P3 Extractor (3–6 sessions) | Anchor rubric, deterministic writing features, optional local LLM, extractor version, reproducibility and quality check; no fallback | Human rubric agreement and repeatability measured; data not sent to external endpoint; no arbitrary tool use |
| P4 Pilot (4–8 sessions + volunteers) | Freeze group splits, random/prompt/generic/nearest baselines; learning curves, active vs random comparisons, crossover rework/time | GOALS.md targets or documented pivot; consent and privacy gates. No fabricated users/results. |
| P5 Public release (2–4 sessions) | Name clearance, license decision, UX polish, local CLI contract, import/export, optional local adapter only if needed, docs and synthetic demo | Clean macOS/Linux CI, review, license, private data scan, reproducible evidence, owner release approval |
| P6 Later (separate approval) | Vision rubric, domain-specific profile packs, learned extractor calibration, safe opt-in MCP ID/score, alternative models | Each new scope validated; no centralized user profile store or default sharing |

## Integration order
First user workflow is a local shortlist of generated proposals. CLI takes candidate features, ranks, returns local result. Only after useful compare loop, support file input and local model extractor. Prefer a tiny adapter to existing agent workflows instead of building a new orchestrator. A future MCP tool must explicitly disclose even ranking outputs to cloud host; no raw history. If users cannot articulate rubrics, experiment with local learned features only after deterministic baseline.

## Launch hypothesis
30-second demo: show two people making different choices among same good outputs, train two profiles, then rank an unseen task differently; both can abstain. No external service. Publish documented synthetic demonstration and consented pilot aggregate metrics, emphasize not a mind-reader. Initial targets 10 repeat users and 100 GitHub stars; no forecast. Track teach-to-use conversion, repeated rankings, feedback burden, outside integrations and actual user time savings. Don't build marketplace or SaaS before usefulness.
