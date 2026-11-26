# MVP specification — 0.1 target

## Core experience
1. Choose a writing scope and small versioned rubric. Load three alternative technical proposals for the same task (from any model, or manually written). Local extractor creates features without sending data to a cloud service.
2. Compare alternatives side-by-side in a simple local terminal UI first. Choose A, B, tie, skip; optionally state reason. Record explicit vote and task/rubric/extractor provenance. User sees progress and can undo/correct/delete. Comparisons are only within one task.
3. Train after enough feedback, rank unseen task candidates. Show an abstention reason when uncertain, list ordering and contribution summary. User makes the final choice and can teach with a new comparison. Hard validation (correctness, security, constraints) is done by host/application separately before taste ranking.
4. Export/import a profile locally; delete all or specific feedback and rebuild, invalidate stale profile. No unattended external action. When cloud integration is chosen, only approved candidate IDs/scores are returned; do not expose the training set.

| ID | Requirement | Acceptance | Phase |
|---|---|---|---|
| TE-01 | Versioned scope/rubric/candidates | Strict validation; consistent feature version; reject cross-task pair | 0/1 |
| TE-02 | Deterministic learner | Learns direction on synthetic known preference; L2 regularization; no tie/skip as vote | 0/1 |
| TE-03 | Ranking/abstention | Same-task only, out-of-range/low support/low margin abstain; no fake probabilities | 0/1 |
| TE-04 | Ask next comparison | Deterministic unvoted within-task pair; skip/tie respected | 0/1 |
| TE-05 | Feedback lifecycle | Local compare UI, append provenance, correct/delete/retrain, owner-only storage | 2 |
| TE-06 | Feature extraction | Local writing rubric, versioned deterministic and/or local LLM, quality checks; reject cloud fallback | 3 |
| TE-07 | Generalization and workflow pilot | Group-split metrics, coverage and baselines, crossover rework time | 4 |
| TE-08 | Integration and packaging | Small CLI/API contract and optional local adapter, zero telemetry, release checks | 5 |

P2 adds private interactive teaching. P3 extracts deterministic features from English technical writing. P4 provides pilot assignments, baselines and analysis. The implementation ledger in [PLANS.md](../PLANS.md) records which gates have passed. The first pilot must use real user choices (with consent) stored outside the repo, and report aggregate metrics with consent. No feedback uploaded to provider. No high-stakes decision domain.

## Product decisions
Do not use vision or image generation for MVP; test text first (lower friction, easier comparisons). A successful profile must outperform prompt examples or save time. Add image ranking only as separate domain if pilot demand warrants. Avoid generic score dashboard. Demonstrate learning with 2 different user profiles preferring different technically acceptable outputs. A tie/skip is valid feedback; not all preferences are stable or learnable. A single global taste weight vector across life domains is explicitly out of scope.
