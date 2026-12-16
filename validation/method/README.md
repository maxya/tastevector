# TasteVector validation benchmark

Run the validation commands from the source checkout with Python 3.11 or newer. They use the existing learner, abstention rules, nearest-neighbor predictor, task-group bootstrap and frozen pilot split. The validation commands use local files and make no model or network calls. Keep pilot data outside cloud-connected sessions. Frozen plans, all consented-participant inputs and outputs, and rendered request inputs and outputs require an owner-only `0700` parent outside Git. Use physical paths, such as a work directory resolved by `pwd -P`. Protected input files must be owner-only, single-link regular files with mode `0600`. The original TasteVector CLI's caller-selected output paths and other synthetic benchmark outputs use exclusive `0600` files. Their placement remains the operator's responsibility.

## Freeze and audit before collecting labels

Use the pilot kit’s candidate manifest, family declarations and schedule. Each task entry has a stable family ID and the exact task prompt. The family file uses this shape.

```json
{
  "version": 1,
  "adjudication_reviewed": true,
  "tasks": {
    "sample-task": {"family": "sample-family", "prompt": "Write a short release handoff."}
  }
}
```

Two people review the materials before outcome collection. The author groups variations of the same underlying task, including shared source passages and paraphrased prompts. A second reviewer checks prompts and variants for relations across the proposed split, generator hints, matching hard requirements and alternate solutions. They record their findings separately before asserting `adjudication_reviewed`. Candidate identifiers alone do not demonstrate distinct content. The audit compares normalized cross-split prompts and variants for exact matches and rejects character-normalized token-trigram Jaccard similarity of 0.80 or higher. This fixed screen catches some rewrites. The manual review covers semantic near-duplicates. A known related family or flagged text crossing the split invalidates that dataset for this study. Resolve clashes before labeling or retain the frozen benchmark as disputed. Preserve all existing frozen assignments and record any newly preregistered experiment separately.

Use the kit to prepare the canonical zero-vote freeze and schedule. The freeze binds candidate data, extraction version, source text identity, split, seed and the participant’s instructions collected before exposure. The schedule is a list of unique canonical training pair IDs in planned presentation order.

```sh
python3 -m validation.method.benchmark audit --freeze "$work/frozen.json" \
  --manifest "$manifest" --families "$families" --schedule "$work/schedule.json" \
  --out "$work/audit.json"
```

Use the same audit record in later commands. It binds the exact task prompts, family declarations, frozen split and schedule. Keep the record independently from later result files. The digest confirms consistency with the preserved record. It cannot establish when the record was created or who reviewed it.

## Capture and score

Retain the same eligible candidate universe in both training-only and labeled dataset-v1 files. Do not include held-out choices in the training-only file. Keep training and held-out labels physically separate until all rankings and model observations are frozen. Predictions use only the prefix for their condition. Provide the fixed, chronological schedule and explicitly set `--attempted` for scheduled consented records. Use zero if presentation never began. For an interrupted session, count every pair actually presented, including an unanswered one. An explicit skip is a recorded response. Scheduled evaluation rejects observations outside the attempted prefix.

```sh
python3 -m validation.method.benchmark report --freeze "$work/frozen.json" \
  --manifest "$manifest" --families "$families" --schedule "$work/schedule.json" \
  --audit-record "$work/audit.json" --data "$work/labelled.json" \
  --attempted 30 --out "$work/benchmark-report.json"
```

The report uses total comparison prefixes at 5, 10, 20 and 30. A separate 40-request row is exploratory and can run only when that schedule or the retrospective random pair pool supports it. Each row counts actual requests, decisive answers, ties, skips and missing answers. An unreached count shows the inherited current state and provides no evidence at the requested count. At a 30-request study cap, a participant with 24 decisive choices and six ties or skips still spent all 30 requests. The original `pilot-evaluate` continues to report retrospective 5, 10, 20 and 30 **decisive-label** budgets. Its requested-pairs counts can exceed those numbers. Preserve that output as a separate analysis. For offline replay, omit the schedule and choose `--strategy random` or `--strategy low-margin`. The latter follows the original learner’s acquisition trace through its last 30-decisive condition, with a request-prefix cap and no exploratory 40 row. Offline request counts model replay and cannot substitute for observed teaching effort.

The statistical comparisons use identical decisive held-out pairs for TasteVector, a uniform generic rubric score, nearest training preference by feature difference, and the analytic random expectation. The latter is 0.5 with no sampled outcomes. Report held-out ties, skips and missing labels separately. Report accuracy, eligibility to predict and uncertainty at each budget.

- Directional accuracy = correct raw direction / decisive held-out labels. TasteVector can have a correct raw direction while its abstention rule withholds a recommendation. Missing and tied model outputs provide no correct direction.
- Coverage = non-abstained decisive observations / decisive held-out labels. Selective accuracy uses only that covered subset. If a denominator is zero, the ratio is null.
- Wrong non-abstained = covered minus covered correct. This is the operational measure for incorrect confident predictions. Scores and answer tokens provide no calibrated confidence magnitude. Report the count and fraction among covered pairs, and retain reason codes or observation statuses for failures.
- Learning efficiency compares prefixes and elapsed teaching time. Report original comparison attempts separately from deliberately repeated consistency checks. The scheduled analysis measures actual exposure. Keep replay learning curves labeled as counterfactual.
- Generalization relies on unseen task groups. Report per-task counts alongside whole-task bootstrap intervals. Intervals use 1,000 seeded resamples when there are at least three decisive task groups. With few tasks the interval is descriptive. Compare methods on the same held-out labels and report coverage with any gain. Within-participant pairs and repeated tasks are dependent. Report individual participant outcomes, then summarize participants with denominators and ranges. Keep all eligible collected outcome rows, including weak fits. Avoid a population significance claim with five participants.
- For consistency, use prespecified repeated pairs in a separate log, after intervening tasks and with order hidden or reversed. Same-choice rate uses jointly observed repeats. Decisive reversal rate counts opposite canonical choices among repeats with two decisive labels. Count decisive-to-tie, decisive-to-skip and missing separately. Repeated answers stay out of fitting and held-out scoring. Log genuine corrections separately with timing. A cycle of decisive choices across three variants may indicate a context-sensitive preference. It is distinct from a reversal of the same pair.
- For teaching effort, record training attempts, active teaching seconds, setup seconds, interruptions, stops and perceived effort. Record time to the first usable predeclared profile and the count of participants who do not reach it. Collect selection and rework time, edit turns, acceptance, checks failed, and final output quality using the crossover’s blinded same-task criteria. Report incomplete outcomes and quality failures with denominators.

Apply the existing [success thresholds](../../GOALS.md) and [evaluation protocol](../../docs/EVALUATION.md). They currently refer to pairwise and selective accuracy respectively. Report both and have the owner resolve the interpretation before seeing participant outcomes. Keep the 75% accuracy, 60% coverage, at most 30 comparisons and 20% median time-reduction targets intact. In particular, a favorable 40-request row cannot satisfy that release gate. Preserve the original ordinary-order crossover and record any extra explicit-prompt comparator as its own contrast. A 20% improvement in completed-case time cannot hide incomplete cases or increased quality failures.

## Matched model baselines

Before observing held-out labels, select the evaluator and fix its exact version, settings and prompt serialization. Run the following conditions with the **same** model, same displayed pair, orientation, task text and response contract. Separate fresh contexts keep other requests and personalization state out of the prediction. For each model tier, repeat the same protocol and retain actual identifiers.

| Condition | Preference evidence |
|---|---|
| Generic AI judge | No individual preference instructions or examples. Judge broad task suitability among prequalified candidates. |
| Explicit personalized instructions | Only the participant’s short frozen self-description, if supplied. Record the effort spent writing it. |
| Equivalent feedback | Only the exact decisive training observations used by the matched TasteVector prefix, as proposal pairs and displayed labels. The model sees proposal text and task prompts. TasteVector receives the same answers as numeric features. This compares the performance of realistic methods with equivalent label exposure, while the representations and prior training differ. |

The candidate set and adjudicated hard requirements must match across conditions. Use the same frozen style and training budgets for any repeated baseline run. Do not tune prompts, exclude difficult pairs, or grant model evidence from outside the approved prefix. Sampled controls and analysis planned after inspection must be identified as exploratory.

If a participant declines the self-description, the bundle still includes generic and matched-feedback requests. It omits instruction-only requests. The report identifies that mode as `unavailable_missing_preference_instructions`, retains the common decisive held-out denominator and leaves its accuracy and coverage null. Record the missing comparator and limit comparisons to available modes.

Create the request bundle with the training-only dataset. Generating requests or scoring model runs for a consented pilot requires the frozen schedule and actual attempted count. Retrospective replay remains available for numerical analysis. The bundle contains private coordinator fields and must stay local.

```sh
python3 -m validation.method.benchmark requests --freeze "$work/frozen.json" \
  --manifest "$manifest" --families "$families" --schedule "$work/schedule.json" \
  --audit-record "$work/audit.json" --data "$work/training.json" \
  --attempted 30 --budget 20 --out "$work/requests-20.json"

python3 -m validation.method.benchmark render --requests "$work/requests-20.json" \
  --id REQUEST_ID_FROM_BUNDLE --out "$work/rendered-request.json"
```

Submit only the individual rendered JSON payload in a fresh context, with no tools, web access, memory, or prior conversation. Its exact submitted text and the canonical prompt hash both belong in the private evaluation record. The renderer hides internal IDs, reuses the same sides across conditions and exports no held-out label. Preserve request order or preregister a shuffled order across model conditions. Keep side mapping with the coordinator. An identity digest is a consistency check and does not prove execution or the model revision.

- For a locally available model, use a reviewed offline engine and already provisioned weights. Verify model file SHA-256, exact engine version and offline settings. Use a default prompt template only if versioned and applied identically in every condition. Disable remote fallback and prompt logging. Feed the rendered JSON as one evaluation input.
- For a frontier hosted model, select an approved endpoint with a specific published model ID and record the response’s reported effective model version or fingerprint when available. Use a fresh stateless request and record settings, administrative retention terms, token counts and end-to-end latency. Execute only after owner approval on explicitly approved synthetic-only payloads.
- For an inexpensive hosted model, use a separately approved endpoint, actual published model ID and revision, and the same settings and logging procedure. Freeze budget and model selection before scoring or comparing costs. Use explicitly approved synthetic-only payloads. A missing category remains unavailable.

The project does not supply providers or endpoints. Externally approved executions may use the observation format below for fully synthetic controls. Candidate text may be invented while participant choices are real personal data. Keep all such participant runs local under this protocol. Additional consent would be needed before any future participant transfer.

Write one observation document per model run and training prefix. Record only one preregistered result per request. Use null for unavailable measurements. Omit never-attempted rows. Captured refusals, timeouts, and errors can include the provider’s response text after removing credentials and transport metadata. Keep exact judge responses, prompt digests, concrete settings, wall-clock latency in milliseconds, and input/output token counts when available. Keep transport metadata, engine build, model artifact digest and request serialization in a separate local run ledger. Credentials never belong in the ledger. Record settings with at least the decoding behavior and output limit, plus seed and temperature whenever supported. A different seed or prompt is a different run. JSON field examples below are templates.

```json
{
  "version": 1,
  "requests_sha256": "canonical digest of the full request bundle",
  "run_kind": "local",
  "model_id": "exact model identifier",
  "model_revision": "effective revision or model artifact hash",
  "settings": {"temperature": 0, "seed": 17, "max_output_tokens": 8},
  "evidence_kind": "model-run",
  "observations": [
    {
      "request_id": "value from bundle",
      "prompt_sha256": "value from request",
      "status": "completed",
      "response": "A",
      "latency_ms": null,
      "input_tokens": null,
      "output_tokens": null
    }
  ]
}
```

Obtain the request bundle’s canonical digest with `python3 -c 'from tastevector import pilot; from tastevector.core import canonical_digest; import sys; print(canonical_digest(pilot.load_document(sys.argv[1])))' "$work/requests-20.json"`. Allowed observation statuses are `completed`, `refused`, `timeout` and `error`. Exact response tokens are `A`, `B`, `TIE` and `ABSTAIN` after trimming whitespace. Anything else is counted as malformed. The validation script has no fallback answer. Deliberately invented scorer exercises use `synthetic-test`. The scorer rejects this evidence type for a participant’s run.

Freeze the observation ledger before joining to labels. Add `--run "$work/requests-20.json" "$work/observations-20.json"` to `report`. Repeat the flag for additional tiers or budgets. The evaluator reproduces the exact training prefix, payloads and bundle and rejects a mismatch. It reports missing or unavailable outcomes using the same decisive held-out denominator, along with per-mode measurement coverage. A partial or unavailable model run cannot establish an advantage over that baseline.

## Run the synthetic benchmark

```sh
work=$(mktemp -d)
python3 -m validation.method.benchmark synthetic --out "$work/report.json"
```

The repository fixtures exercise numerical mechanics. The toy cases use a common candidate universe with opposite constructed preference labels. The harder fixture uses the existing grouped scenarios, and a separate deterministic numeric stress case adds nonstationary interactions, ties and skips. Retain historical fixture and split evidence. Keep synthetic model-run outputs apart from human pilot evidence. See the [observed results](RESULTS.md).

## Rehearse a model comparison on invented writing

The synthetic text command reads only the checked-in invented writing. It freezes the same four held-out task groups as the human pilot, audits their families, and labels preferences by a fixed weighted sum of the extracted features. It creates a fresh private directory with the manifest, families, freeze, audit, training-only and scored datasets. This creates mechanical ground truth for a model run. A future approved model may be evaluated against it as a synthetic benchmark.

```sh
trial=$(mktemp -d)
trial=$(cd "$trial" && pwd -P)
work="$trial/fictional-text"
python3 -m validation.method.benchmark synthetic-text --out "$work"
python3 -m validation.method.benchmark requests --freeze "$work/frozen.json" \
  --manifest "$work/manifest.json" --families "$work/families.json" \
  --audit-record "$work/audit.json" --data "$work/training.json" --budget 20 \
  --out "$work/requests.json"
python3 - "$work/requests.json" <<'PY'
import sys
from tastevector.pilot import load_document
for request in load_document(sys.argv[1])["requests"][:3]:
    print(request["mode"], request["id"])
PY
python3 -m validation.method.benchmark render --requests "$work/requests.json" \
  --id REQUEST_ID_FROM_LIST --out "$work/request.json"
python3 -m validation.method.benchmark report --freeze "$work/frozen.json" \
  --manifest "$work/manifest.json" --families "$work/families.json" \
  --audit-record "$work/audit.json" --data "$work/labelled.json" \
  --out "$work/no-model-report.json"
```

Repeat `render` with separate destinations for all three conditions and all frozen pairs. The report above keeps model runs absent. For a repro using deliberately invented responses, the test suite constructs an explicit `synthetic-test` observation, verifies orientation mapping and checks that unobserved pairs remain missing. For actual approved model execution, use `model-run` observations and pass the request and observation files with `--run`. The output retains the source evidence kind and model execution records independently.
