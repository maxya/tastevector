# Offline pilot commands

The pilot tools freeze candidate identities and task groups, replay acquisition against explicit reference comparisons, and report matched held-out metrics. They process one opaque participant ID per frozen plan. They make no network or model calls. Every output is an exclusive owner-only local file. Dataset and source-manifest input remains limited to 2 MiB. Pilot plans, prompt transfers and reports have a separate 16 MiB bound because a transfer includes several training conditions. The pilot accepts 2–30 task groups with 2–4 candidates each, at most 120 candidates and 180 possible same-task pairs.

The operator must keep consent, enrollment, retention decisions, source identity and quality screening records separately. Use `--evidence-kind consented-pilot --consent` only for an enrolled consenting participant and their explicit choices. The consent flag records an assertion by the operator. The software cannot verify authorship, enrollment or the time at which a freeze was created. All included tests use synthetic data. Real materials stay outside Git and cloud-connected agent sessions.

## Freeze before collecting labels

Prepare dataset v1 with zero votes, stable task IDs, frozen features and candidate snapshots. Give near-duplicate prompts and variants the same task group. Review semantic duplicate leakage manually. For extracted writing, supply the original manifest and its extractor ID. The reserved `writing-lexical-v1` extractor requires the `technical-writing-lexical-v1` rubric, its ordered features and a manifest digest in the frozen plan. For precomputed numeric features, supply the actual versioned extractor ID or `provided-v1`.

Optionally create a private preference description file before labels are collected.

```json
{"version": 1, "text": "Prefer short proposals with concrete operating limits."}
```

The preference text is bounded to 2,000 characters. Supply it through a file using `--preference`. Its contents become part of the frozen plan and every effective prompt digest. An omitted description is reported explicitly.

```sh
python3 -m tastevector.cli pilot-freeze --data /private/candidates.json --manifest /private/texts.json --extractor-id writing-lexical-v1 --seed 17 --holdout-tasks 3 --participant opaque-07 --evidence-kind consented-pilot --consent --preference /private/preference.json --out /private/frozen.json
```

The plan stores the zero-vote numeric dataset, its digest, extractor and source-manifest identities, participant ID, preference text, seed and disjoint train/holdout task lists. The same seed and candidate dataset reproduce the partition. The candidate dataset digest includes array order and exact numeric representation. Retain the plan unchanged while collecting explicit comparisons. A zero-vote input alone cannot establish that the operator had never seen labels.

For the actual pilot, reserve at least three held-out tasks and enough decisive held-out comparisons per participant. The implementation permits smaller splits for mechanical checks and reports insufficient groups for uncertainty estimation.

## Frozen evaluation and label budgets

Record comparisons in the same dataset-v1 candidate universe. The private teaching store can export a dataset after explicit capture. Pilot evaluation requires its complete candidate universe and feature order to match the frozen input exactly. Correction is allowed in the label file. Any candidate, task, rubric, feature or candidate-order change requires a new plan.

```sh
python3 -m tastevector.cli pilot-evaluate --freeze /private/frozen.json --data /private/labelled.json --out /private/report.json
```

The two acquisition strategies are seeded random order and smallest current pair-score margin, with deterministic ID tie-breaking. Each selects from all same-task pairs in the frozen training groups before consulting the selected pair's label. A missing reference label is recorded as missing. Ties and skips are acquired and retained. They contribute no decisive training label. Selected pairs are never re-requested within the replay.

Training conditions target 5, 10, 20 and 30 decisive labels. Each reports requests, acquired labels, decisive labels, ties, skips, missing labels and whether the requested budget was reached. Requests include unanswered pairs and acquired labels include ties and skips. Every row reports `within_30_comparison_cap` using total requests. Thirty decisive labels can require more than thirty comparisons. Unreached budgets retain the available training state and are explicitly marked. They provide no evidence of reaching the target.

Replay measures acquisition mechanics on an existing reference label pool. A complete pool supports retrospective strategy comparisons. Missing labels and counterfactual human behavior limit those comparisons. Actual labeling burden, changes of mind and elapsed time require a prospective human study.

All methods use the same frozen held-out candidate pairs at every budget. Only decisive held-out reference labels enter accuracy denominators. Held-out ties, skips and missing labels are counted separately. Held-out candidates and labels never enter fitting or acquisition. Changing held-out choices leaves the entire training and prompt-template sequence unchanged.

## Baselines and abstention

The report contains the following methods.

- `personalized` uses the existing deterministic learner and its frozen support, margin and range abstention rules.
- `generic-rubric-mean` ranks by the uniform positive mean of the numeric rubric dimensions. It abstains on a score tie. This simple generic rubric baseline has no user-specific training requirement.
- `nearest-neighbor` finds the closest observed decisive training feature difference. Both orientations are represented. Equally close neighbors vote, and a tied vote or absent decisive example produces abstention.
- `random-expected` reports analytic expected accuracy of 0.5 with full expected coverage on decisive held-out pairs. No random prediction run is represented by that expectation.
- `explicit-local-prompt` uses separately imported predictions for the exact training condition. Missing imports remain missing. Explicit abstentions and tied predictions have separate counters.

The same method-specific abstention rule is kept across budgets and strategies. The report supplies unconditional directional accuracy and selective accuracy alongside coverage. Raw directional correctness can be counted even when the personalized support rule abstains. Missing and tied directions count as incorrect in unconditional accuracy. Abstained predictions contribute no selective numerator or denominator. Zero denominators yield null ratios.

Per-task summaries retain every held-out task's numerators and denominators. With at least three task groups containing decisive labels, uncertainty uses 1,000 seeded bootstrap resamples of whole task groups and empirical 2.5th/97.5th percentiles. A selective interval uses only resamples with nonzero coverage and reports that count. With fewer groups, intervals are null and status is `too_few_task_groups`. These are descriptive intervals for a small observed task set. Participant-level or longitudinal generalization requires the actual human study. The analytic random expectation has no sampled interval.

## Offline explicit preference prompt

Generate a separate prompt transfer after labels exist, using the frozen plan and the same replay as evaluation. Supply the frozen source manifest to include the actual proposal text.

```sh
python3 -m tastevector.cli pilot-prompt-template --freeze /private/frozen.json --data /private/labelled.json --manifest /private/texts.json --out /private/prompt-transfer.json
```

The transfer stores proposal texts once in top-level `proposal_texts`. Every condition contains its exact training dataset with observed choices, unlabeled held-out pairs, the predeclared preference description, and the shared-text digest. No held-out choice is included. Without `--manifest`, the transfer is explicitly a feature-only prompt baseline. The full text-plus-examples baseline remains pending in that case. Proposal texts must match the frozen manifest digest.

For each condition, reconstruct the coordinator’s input bundle as the JSON object below. The coordinator renders one blinded request per pair from this bundle using the procedure below. Its SHA-256 identity is the canonical compact key-sorted ASCII-escaped UTF-8 JSON digest, identical to the project's other canonical digests.

```json
{"context": "the condition's context object", "proposal_texts": "the transfer's shared proposal_texts array or null"}
```

The transfer is a canonical input bundle. A separately operated local renderer must select one held-out pair, randomize its displayed sides, hide generator identity, and map the returned A/B choice back to the transfer’s canonical `a`/`b`. Sending the whole canonical pair list as one batch provides no evidence of blinded presentation. Keep each condition isolated from other budgets, strategies and held-out labels.

Run each rendered prompt through an offline local model with no tools or cloud fallback. Record the renderer name and version, side-order seed and mappings, exact rendered prompt hashes, model file hash, local model identifier, seed and temperature in operator records. The provenance field `prompt_sha256` binds the canonical input bundle reconstructed by the evaluator. Rendered-request hashes and renderer records separately establish how that bundle was presented. The CLI provides no model adapter or blinded renderer. Genuine model execution, presentation and all settings remain the operator’s responsibility.

Fill each applicable condition's `predictions` using `a`, `b`, `tie`, `abstain` or null. Omitted pairs and conditions remain missing. Retain the generated context, training digest, prompt digest and participant binding unchanged. Replace its null provenance with the following shape.

```json
{
  "kind": "local-model",
  "execution": "local-offline",
  "model_id": "local-model-slug",
  "model_sha256": "64 lowercase hexadecimal digits from the model file",
  "prompt_sha256": "the condition's generated effective prompt digest",
  "temperature": 0.0,
  "seed": 0
}
```

Synthetic fixtures may use kind `synthetic`. Such predictions are rejected for `consented-pilot` plans. Supplied provenance is validated and retained, while the report explicitly states that execution and provenance have not been independently verified. Never label invented predictions as a human or model result.

```sh
python3 -m tastevector.cli pilot-evaluate --freeze /private/frozen.json --data /private/labelled.json --manifest /private/texts.json --predictions /private/completed-prompt-transfer.json --out /private/report-with-baseline.json
```

Supply the same manifest when importing a transfer that contains proposal texts. The evaluator reconstructs each effective context and recomputes its canonical digest, including JSON numeric types. It rejects stale training examples, edited contexts, another participant's plan, unknown pairs, duplicates, unsupported settings and predictions without provenance.

## Reproduce a synthetic mechanical check

The following commands use the bundled invented feedback and generate a separate zero-vote candidate input. The temporary directory and files contain synthetic data only.

```sh
mkdir -m 700 /tmp/tastevector-pilot-synthetic
python3 - <<'PY'
from tastevector.core import load
from tastevector.lifecycle import write_exclusive
synthetic = load('examples/feedback.json')
write_exclusive('/tmp/tastevector-pilot-synthetic/candidates.json', dict(synthetic, votes=[]))
PY
python3 -m tastevector.cli pilot-freeze --data /tmp/tastevector-pilot-synthetic/candidates.json --seed 17 --holdout-tasks 2 --participant synthetic-user --evidence-kind synthetic --out /tmp/tastevector-pilot-synthetic/frozen.json
python3 -m tastevector.cli pilot-prompt-template --freeze /tmp/tastevector-pilot-synthetic/frozen.json --data examples/feedback.json --out /tmp/tastevector-pilot-synthetic/prompts.json
python3 -m tastevector.cli pilot-evaluate --freeze /tmp/tastevector-pilot-synthetic/frozen.json --data examples/feedback.json --out /tmp/tastevector-pilot-synthetic/report.json
```

This small dataset leaves higher budgets unreached and the explicit prompt baseline missing. `make test` exercises synthetic imported predictions, condition binding, held-out isolation, label accounting, large text transfers and grouped uncertainty. These mechanical checks establish no human benefit or model-baseline result.

## Read the release gates

Report both pairwise directional accuracy and selective accuracy. GOALS.md's pairwise target and EVALUATION.md's selective target require an explicit owner interpretation for the real pilot. The tooling grants no automatic GO verdict. Assess every enrolled participant's held-out results, coverage, total comparison burden, strongest practical baseline, quality failures and crossover rework time. The separate crossover commands operate on fresh tasks and recorded human outcomes. Real participant recruitment, consent review, baseline execution, rubric validity and measured workflow benefit remain external acceptance requirements.
