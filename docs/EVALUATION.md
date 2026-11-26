# Evaluation protocol

## Reference verification (synthetic only)
Synthetic task groups vary concision/structure/evidence/complexity features and a scripted utility preference. Verify direction, deterministic fit, rank unseen same-scope candidates, compare opposing profiles, abstain low support / low margin / range mismatch, reject invalid numbers, duplicates, cross-task votes, scope drift; ties/skips ignored in fit. Synthetic held-out accuracy shows algorithm mechanics only, not actual user preference. Unit tests and demo record actual outputs.

Leave-one-task-out evaluation removes every candidate and vote belonging to the held-out task. When that leaves no training candidates, its decisive pairs still count in the denominator, with zero correct predictions and zero coverage.

## Pilot design (P4)
Recruit >=5 consenting users (not employees' confidential tasks). Each chooses one writing scope and 10–15 tasks with 2–4 plausible responses meeting independent hard quality checks. Freeze rubric/extractor/version and candidate sets before labels. Split by task ID (never same prompt/task or near-duplicate variants across train/test); reserve >=10 decisive held-out comparisons across >=3 tasks per user if feasible. Train with 5, 10, 20, 30 decisive comparisons; keep holdout fixed. Counterbalance presentation order and blind generator identity. Include ties/skips and report rates; do not force preference. For temporal drift repeat after one week with fresh tasks. Labeling budget is part of outcome; no sharing raw data.

## Baselines
Random expected pairwise accuracy 50%; global rubric mean or generic evaluator (only consented local model); explicit short preference prompt + same number of examples, local where possible; nearest-neighbor based on same features. Compare on identical candidate sets and hard-quality constraints. Do not tune on held-out tasks. If cloud prompt baseline is tested, use only synthetic/public content and consenting explicitly approved feedback; report mismatch in privacy constraints.

## Metrics
- Pairwise accuracy: correct predicted order / decisive held-out comparisons; tied model scores count as no prediction; report unconditional accuracy (ties incorrect) and coverage.
- Selective accuracy: correct non-abstained predictions / non-abstained decisive pairs. Coverage = non-abstained / decisive pairs. Report null if denominator zero. Use same abstention policy across pilot (calibrate only on separate validation groups). Report per-user and aggregate distributions; no overstated statistical certainty with 5 users.
- Top-1 choice agreement for held-out candidate sets with actual user-selected best; pairwise votes alone may not define a best.
- Median comparisons and seconds to first usable profile; corrections and reversals; extractor stability; latency; user preference drift.
- Crossover: compare ordinary ordering vs learned ranking on randomized fresh tasks; measure time to choose acceptable output, edit/rework turns, and quality failures; report users and denominators. Target >=20% median time savings, no increase in quality failures.

## Gates and pivot
GOALS.md targets guide decision, not guarantees. If fewer than 60% predictions covered or <75% selective accuracy at <=30 comparisons, revisit rubric or use prompt examples; if learned system cannot beat simpler baseline or save workflow time, stop/pivot. No claims about personalized generation based on ranking alone. Feature-based active learning experiment: random vs low-margin/diverse pair selection at same label budget; user burden counted. Test domain transfer only after domain success. Any data exposure or deletion failure blocks real data use.

## Running the pilot on an owner's machine

**Prerequisites.** Obtain a privacy review for the intended local workflow, approve the retention period and withdrawal procedure, and obtain each participant's voluntary consent before collecting labels or timings. Explain what will be stored (including free-text reasons), who can see it, when it will be deleted, and whether any aggregates may be shared. Keep the consent record separate from opaque participant IDs. An owner can withdraw a participant's data from the store, working files and unpublished reports. Explain any limits of deletion once a consented aggregate is published. Use invented technical writing tasks until the privacy gate passes.

1. One coordinator checks all variants against the same hard task requirements, removes generator cues and groups repeated or paraphrased prompts under the same task ID. Freeze the candidate set, feature rubric and extraction version before recording choices. Save the split once and keep it fixed. A second person checks for near-duplicate task leakage before the first rating.
2. Obtain explicit, blinded same-task A/B/tie/skip labels. Keep the held-out labels separate from acquisition and fitting. Record attempted comparisons, decisive labels, ties, skips and elapsed time. Collect the participant's actual top choice separately if measuring top-1 agreement. Pair votes alone do not establish a top choice for a set.
3. For the explicit-prompt baseline, fix the local inference method, prompt, model/version and decoding settings before viewing held-out labels. Use the same training examples and budget as the learner for each comparison condition. Present only the two held-out alternatives with randomized sides. Save the local predictor's A/B/abstain output before scoring. Report an unavailable baseline if there is no approved local inference method. Never use the participant as a proxy for the prompt model.
4. For the workflow crossover, randomly assign initial order by participant, counterbalance ordinary-first and personalized-first assignments across participants, and randomize two comparable **fresh** tasks to the two conditions. Blind the evaluator to the ordering method. Give the participant the same interface, acceptance checklist and time limits for both conditions. Measure from presentation to an accepted result, including rework. Record failures and incomplete attempts even if the participant stops early. Never show the same task twice to the same participant. Record actual time, edit turns, task acceptance, quality failures and any intervention.
5. Report counts and reasons for exclusions and missing observations. Present paired within-participant reductions in time, their median, and quality failures with denominators by condition. Report both overall and selective pairwise accuracy, abstention coverage, baseline performance and the distribution by participant. Repeated labels from the same person or task are correlated. Use group-level variability when reporting uncertainty. A tiny pilot cannot establish a population estimate.
6. Apply the predeclared GOALS.md thresholds and record the decision as proceed, pivot or insufficient evidence. Never combine synthetic runs with participant results. Aggregate sharing requires separate consent.

A one-week follow-up on fresh tasks can probe drift. Record attendance and changes to rubric or procedure. A changed extractor or rubric starts a new evaluation condition.

## A limit a pilot should test

Two invented proposals, “Prefer a local queue for new jobs.” and “Prefer a cloud queue for new jobs.”, each produce the exact vector `[0.9825, 0.0, 0.0, 0.175]` under `technical-writing-lexical-v1`. Reproduce this from the checkout:

```sh
python3 - <<'PY'
from tastevector.extractor import WritingExtractor
extract = WritingExtractor().extract
for option in ("local", "cloud"):
    print(extract(f"Prefer a {option} queue for new jobs."))
PY
```

Any profile using these four features assigns the two proposals identical utility. More votes cannot teach this rubric to distinguish these alternatives. An application can exclude an option that violates a hard requirement before ranking. If both options meet requirements and a participant consistently distinguishes them, record the feature collision and the abstention. Keep that pair in the predeclared evaluation denominator whenever the participant casts a decisive vote. Count collisions separately from changing preferences and from wrong non-abstained predictions.

## Validation kit

The [benchmark guide](../validation/method/README.md) defines the frozen comparison budgets and judge conditions. The [synthetic results](../validation/method/RESULTS.md) record the observed numerical benchmarks. The [coordinator kit](../validation/pilot/README.md) covers independent ratings, teaching, blinded held-out choices, timing, quality checks and withdrawal. Retain method-specific denominators and disclose missing model and participant outcomes in the release decision.

For a reported head-to-head difference, use the same participant, training prefix, held-out pairs and hard-quality screen for both methods. For overall accuracy the percentage-point difference is 100 times the difference in correct counts divided by the shared decisive-pair count. Report each method’s coverage and wrong returned choices as well. Selective accuracies may use different subsets. Preserve groups in uncertainty estimates, and show individual outcomes alongside any participant-level summary. Five participants support an exploratory decision. Missing comparator predictions block a superiority claim.
