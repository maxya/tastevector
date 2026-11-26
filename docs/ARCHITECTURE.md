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
One dataset JSON, exact keys `version`, `scope`, `rubric_id`, `features`, `candidates`, `votes`. Scope and rubric ID are ASCII IDs; ordered features (1–16) are unique; feature values finite numbers 0..1. Candidate `{id,task_id,features:[...]}`; no raw text in reference dataset. IDs unique; task ID scopes comparisons. Vote `{a,b,choice}` where choice `a`, `b`, `tie`, `skip`; unordered pair unique, no cross-task votes. Limits 2000 candidates, 10000 votes, JSON 2 MiB. Reference rank input is a dataset with new candidates and no votes, same scope/rubric/features as profile. Real MVP persists original candidate snapshot hashes, timestamp, label source, feature extractor version, feature schema and optional explicit reason; keep raw text optional and local. Correction replaces current label with provenance; deletion rebuilds model and removes stale exports. Use JSON initially; migrate to SQLite only after UX requires it.

## Model
For features x in [0,1]^d, utility u(x)=w·x. For a decisive preference winner i, loser j, d=x_i−x_j. Minimize mean log(1+exp(−w·d)) + λ||w||²/2. Reference: deterministic full-batch gradient descent (λ=.1, 500 iterations, step=.5), no intercept because it cancels. Ties/skips excluded; count reported. Positive/negative weights are associations under rubric, not causal preference explanations. Model learns only from differences within a task; no cross-task global rankings. Feature scaling must be frozen, local and stable. Validate finite model weights, counts, bounds and matching schema. No neural fine-tuning required. Training is not a proof of personalization.

## Abstention and feedback acquisition
Reference: require >=8 decisive comparisons and >=3 tasks; candidate group must have >=2 items; all candidate dimensions must be inside training feature range; top-two utility margin >=.15. Otherwise abstain with reason (no automatic decision). Heuristic, NOT confidence or calibrated probability. Uncertainty can be improved with task-group bootstrap / Laplace Hessian / calibration using real holdout tasks. Avoid reporting confidence until validated. `next` selects the closest-utility unseen pair within one task, deterministic tie-break; no claim of optimal active learning. Do not re-ask already voted pairs (including skip/tie) unless user explicitly clears them. Future phase add exposure balance and diversity, cap prompts per session; test against random comparisons.

## API / CLI
`train --data DATA --out PROFILE`: validates, fits, writes owner-only profile exclusively. `rank --profile PROFILE --data NEW --task TASK`: local ordered score list, abstain flag/reason, no raw content. `next --profile PROFILE --data DATA --task TASK`: next unvoted pair or null. `evaluate --data DATA`: leave-one-task-out accuracy and non-abstaining coverage with random-expected=.5 baseline; synthetic metrics illustrative; reference evaluation limited to 30 decisive task groups and 500 total votes to bound work. `make demo` exercises all. Future MVP commands: `extract` local rubric evaluation; `compare` shows real texts locally and records choices; `correct`, `forget`, `export` explicit and owner controlled; `profile inspect`; `evaluate --split frozen.json`. Local rank service optional after CLI adoption. MCP tool `rank_candidates` must be opt-in with an explicit disclosure policy, no raw history/weights and no writes by model. Agent receives score or preferred ID only if owner approves destination; even these leak preference information.

## Extractor design (next phase)
First domain technical writing. Proposed rubric: concision, structural clarity, evidence specificity, complexity tolerance; these describe measurable characteristics rather than generic correctness. Define each with anchored examples and scoring ranges, not vague adjectives. Use local deterministic length/format features first, optionally local LLM features with a fixed prompt, pinned model/hash/settings, schema output, no tools/network. Score individual candidates, not preferred-vs-rejected pairs, to avoid label leakage. Validate 0..1, reject malformed output, preserve version provenance. Compare extractor against human anchored scores and repeatability before using it. Do not assume vision/image rubric transfer; create distinct scope and separate evaluation later.

## Persistence and portability

Training writes a version 2 profile with scope, rubric ID, ordered feature names, weights, ranges, training counts, algorithm version and settings, and SHA-256 provenance. The dataset digest covers the validated dataset. The candidate snapshot digest covers that same object with the `votes` key omitted. Both use compact, key-sorted ASCII-escaped JSON encoded as UTF-8. Array order and numeric representation after parsing contribute to the digests.

`rank` and `next` accept version 1 profiles and version 2 profiles without rewriting either. The training digests support provenance and reproducibility. Ranking still matches the scope, rubric ID and ordered feature names, since a new task has its own candidate snapshot. Keep profiles, scores and their digests private, and review local exports before sharing. TasteVector sends no telemetry.

## Rendered diagram

![Architecture](diagrams/architecture.svg)

Graphviz source: `diagrams/architecture.dot`; the Mermaid source above is also editable.
