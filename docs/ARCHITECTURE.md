# Architecture and learning design

## System boundary
External agents generate candidate artifacts (outside TasteVector). User or local extractor represents each candidate using a fixed rubric. A human votes between two options for the same task. Local learner fits a domain-specific profile. Ranker evaluates new candidates and abstains when support is poor. It does not generate or send artifacts, decide high-stakes actions, or grant authority. Local service is optional later, not another agent framework.

```mermaid
flowchart LR
  A[Existing agents / local apps] --> C[Candidates within a task]
  C --> E[Versioned local rubric extractor]
  E --> F[Feature vectors]
  F --> U[Owner comparison UI]
  U -->|A / B / tie / skip| L[Local feedback store]
  L --> T[Regularized pairwise learner]
  T --> P[Private profile + provenance]
  F --> R[Ranking + abstention]
  P --> R
  R --> O[Local result / explicit owner choice]
  R -. low evidence .-> U
```

## Dataset v1
One dataset JSON, exact keys `version`, `scope`, `rubric_id`, `features`, `candidates`, `votes`. Scope and rubric ID are ASCII IDs; ordered features (1–16) are unique; feature values finite numbers 0..1. Candidate `{id,task_id,features:[...]}`; no raw text in reference dataset. IDs unique; task ID scopes comparisons. Vote `{a,b,choice}` where choice `a`, `b`, `tie`, `skip`; unordered pair unique, no cross-task votes. Limits 2000 candidates, 10000 votes, JSON 2 MiB. Reference rank input is a dataset with new candidates and no votes, same scope/rubric/features as profile. The teaching store binds each candidate to its task, features, extractor ID and optional display-text digest. Feedback records the presented order, choice, timestamps, source, consent and optional reason. Correction replaces the current label. A mutation invalidates the store’s derived profile until an explicit rebuild. An exported profile is a detached copy under the owner’s control.

## Model
For features x in [0,1]^d, utility u(x)=w·x. For a decisive preference winner i, loser j, d=x_i−x_j. Minimize mean log(1+exp(−w·d)) + λ||w||²/2. Reference: deterministic full-batch gradient descent (λ=.1, 500 iterations, step=.5), no intercept because it cancels. Ties/skips excluded; count reported. Positive/negative weights are associations under rubric, not causal preference explanations. Model learns only from differences within a task; no cross-task global rankings. Feature scaling must be frozen, local and stable. Validate finite model weights, counts, bounds and matching schema. No neural fine-tuning required. Training is not a proof of personalization.

## Abstention and feedback acquisition
Reference: require >=8 decisive comparisons and >=3 tasks; candidate group must have >=2 items; all candidate dimensions must be inside training feature range; top-two utility margin >=.15. Otherwise abstain with reason (no automatic decision). Heuristic, NOT confidence or calibrated probability. Uncertainty can be improved with task-group bootstrap / Laplace Hessian / calibration using real holdout tasks. Avoid reporting confidence until validated. `next` selects the closest-utility unseen pair within one task, deterministic tie-break; no claim of optimal active learning. Do not re-ask already voted pairs (including skip/tie) unless user explicitly clears them. Future phase add exposure balance and diversity, cap prompts per session; test against random comparisons.

## API / CLI
`train --data DATA --out PROFILE`: validates, fits, writes owner-only profile exclusively. `rank --profile PROFILE --data NEW --task TASK`: local ordered score list, abstain flag/reason, no raw content. `next --profile PROFILE --data DATA --task TASK`: next unvoted pair or null. `evaluate --data DATA`: leave-one-task-out accuracy and non-abstaining coverage with random-expected=.5 baseline; synthetic metrics illustrative; reference evaluation limited to 30 decisive task groups and 500 total votes to bound work. `make demo` exercises all. The local teaching commands and file formats are documented in [the implementation guide](IMPLEMENTATION.md). Local rank service optional after CLI adoption. MCP tool `rank_candidates` must be opt-in with an explicit disclosure policy, no raw history/weights and no writes by model. Agent receives score or preferred ID only if owner approves destination; even these leak preference information.

## Writing extraction

The deterministic writing extractor measures brevity, explicit structural markers, numeric detail and sentence length. Each candidate is scored independently against a frozen rubric. The resulting dataset v1 contains numeric vectors, task and candidate IDs. During teaching, the store binds the displayed text to the candidate snapshot. The extractor runs locally without a model, endpoint, prompt or tools. Reserve a new version when changing feature definitions. Human agreement and downstream predictive value need separate measurements.

## Persistence and portability

Training writes a version 2 profile with scope, rubric ID, ordered feature names, weights, ranges, training counts, algorithm version and settings, and SHA-256 provenance. The dataset digest covers the validated dataset. The candidate snapshot digest covers that same object with the `votes` key omitted. Both use compact, key-sorted ASCII-escaped JSON encoded as UTF-8. Array order and numeric representation after parsing contribute to the digests.

`rank` and `next` accept version 1 profiles and version 2 profiles without rewriting either. The training digests support provenance and reproducibility. Ranking still matches the scope, rubric ID and ordered feature names, since a new task has its own candidate snapshot. Keep profiles, scores and their digests private, and review local exports before sharing. TasteVector sends no telemetry.

## Rendered diagram

![Architecture](diagrams/architecture.svg)

Graphviz source: `diagrams/architecture.dot`; the Mermaid source above is also editable.

## Architectural suggestions and v3 evolution (2026-11-29 audit)

The local lifecycle, strict schema/provenance checks, and scientific honesty of the reassessment (`validation/reassessment/`) are strong. That reassessment also exposed two structural limits in the v1/v2 design: (1) four surface lexical features cannot capture substantive or context-dependent writing preferences, and (2) fixed-step gradient descent with an axis-aligned training bounding box produces brittle abstentions. Four targeted architectural upgrades address these root causes while keeping the runtime offline and stdlib-only:

1. **Context-conditioned utility model (Profile v3):**
   - Support optional discrete `context_tags` per task (e.g. `audience:exec`, `kind:runbook`) with hierarchical regularized weights `w_total = w_global + w_context` (shrinking context offsets toward `w_global` via L2) or explicit context × feature interactions.
   - Directly solves the opposite-winner failure mode identified in `validation/reassessment/FAILURES.md` without losing convexity or interpretability.
2. **Pluggable `RubricExtractor` registry + hybrid explicit-rule baseline:**
   - `RubricExtractor` is already defined as a `Protocol` in `tastevector/extractor.py`, but `extract_manifest()` and `validate_source()` hardcode `WritingExtractor`. Wire a versioned registry supporting:
     - `writing-lexical-v1` (current deterministic zero-dependency baseline)
     - `writing-rubric-local-v1` (opt-in local LLM rubric scorer via loopback Ollama/llama.cpp scoring 5–8 substantive dimensions — e.g. directness, requirement coverage, actionability, risk framing — at temperature 0 with content-hash caching)
   - Add an explicit-rule hybrid mode (`rules-only` vs `rules + learned weights`) in `evaluate` so TasteVector proves measurable lift over directly stated user rules.
3. **Exact Newton-Raphson / IRLS solver + Laplace uncertainty abstention:**
   - For `d <= 16` features, damped Newton-Raphson converges to machine precision in ~10 iterations in pure Python stdlib (replacing fixed 500-step GD) and yields the exact regularized Hessian `H`.
   - Replace the brittle axis-aligned `outside_training_range` box + raw `0.15` margin with directional uncertainty `σ(d) = sqrt(dᵀ H⁻¹ d)` for `d = x_i - x_j`, abstaining when `|w·d| - z·σ(d) <= 0`. This avoids false abstentions on harmless 1D extrapolations while catching genuinely unsupported directions inside the box.
4. **Uncertainty-aware active learning (`next_pair`) and optional decoupled export:**
   - Upgrade `next_pair` from minimum-margin-only to information-gain / BALD-style selection (high directional variance `σ(d)` + small margin `|w·d|`) with a per-session prompt cap to reduce labeling burden.
   - Keep TasteVector independent of sibling tools, with an optional user-approved summary export (e.g. concise human-readable style rules, never raw vote history) for downstream tools such as `memplane`.
