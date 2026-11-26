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
