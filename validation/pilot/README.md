# TasteVector pilot kit for the local coordinator

The kit tests preference prediction and draft selection on invented, low-stakes English writing. Reserve at least five independent consenting people and aim for six completed participants to balance all six workflow orders. Use only the participant-facing instructions during sessions. V1 numerical/model scoring uses the same frozen families and comparison schedule. [Participant guide](PARTICIPANT.md) · [Privacy notice, consent and retention](PRIVACY.md) · [Evaluation and model baseline workflow](../method/README.md)

## Install and rehearse

Use CPython 3.11+ and a trusted local terminal. From the audited source archive or checkout, install the verified wheel in a fresh virtual environment without reaching a package index. Install tools remain separate from the pilot’s offline runtime. The companion kit runs from the source root with the installed interpreter.

```sh
umask 077
venue=$(mktemp -d)
venue=$(cd "$venue" && pwd -P)
python3 -m venv "$venue/venv"
py="$venue/venv/bin/python"
tv="$venue/venv/bin/tastevector"
"$py" -m pip install --no-index --no-deps /absolute/path/tastevector-0.0.1-py3-none-any.whl
"$tv" --version
"$tv" --help
python3 -m unittest discover -s tests -p test_validation_kit.py
```

The focused test suite rehearses all phases on invented answers and outcomes. Alternatively set `p="$venue/dry-run"` and run the prepare command below with `--participant rehearsal --slot 1 --practice-only` instead of the consent and review flags. Preserve the synthetic evidence designation. Counterbalanced assignments, task feasibility and privacy protections still need verification on the actual study devices before collection.

## Approve and freeze the study

1. Obtain the owner’s approval before recruitment or collection. Complete the privacy notice, confirm the retention dates and contact, and record opt-in locally under an opaque study code. Assign slots before seeing outcomes. Use consecutive slots starting at 1. Freeze expected enrollment and record pauses, withdrawals, missing participants and replacements without dropping earlier slots. Record which acceptance interpretation the owner chose for the historical overall and selective accuracy wording before viewing outcomes. Report both. [Evaluation targets](../../GOALS.md).
2. Inspect every task and proposal in `materials.json` with a second person. Confirm two hard checks per task, age-appropriate invented content, no near-duplicate family across prediction splits, and no overlap with held-out, crossover, practice or rating tasks. Keep joint style patterns under review as a limitation. Use the same candidate set, extractor, tasks and held-out pair pool across all comparison methods. The kit uses a fresh study-specific split seed, 271828, over 14 novel task groups. It preserves the existing reference fixtures and splits. The same four test groups are held out for every participant. Never exchange the roles of task groups in response to outcomes.
3. Capture one or two sentences of general writing preferences before showing any scored task. This is an opt-in study input and a control for conventional personalized prompting. Use an owner-only file named by a neutral code with shape `{"version":1,"text":"participant's brief general writing preferences"}`. Omit it only if the participant declines. Never improvise their preference description or reuse it outside the study. The instruction-only comparison is unavailable without this input.
4. Reserve a private mode-0700 study root outside Git and sync, and create each participant working directory by running prepare. Use a fresh absolute path under the trusted root. For each participant, set `id` to the opaque code, `slot` to the preassigned integer, `preference` to the preparation file and `p` to the new directory. Protect the prepared plan including its seed, schedule and source hashes. Have the second reviewer approve the family check before passing the assertion.

```sh
"$py" -m validation.pilot.run prepare "$p" --participant "$id" --slot "$slot" \
  --preference-file "$preference" --consent --family-reviewed
audit_args() {
  "$py" -m validation.method.benchmark "$1" --freeze "$p/frozen.json" \
    --manifest "$p/manifest.json" --families "$p/families.json" --schedule "$p/schedule.json" \
    "${@:2}"
}
audit_args audit --out "$p/audit.json"
```

The function above requires Bash or Zsh. The audit rejects reused exact and similar content across declared groups. It relies on human family adjudication to catch paraphrasing and shared task origin. The kit verifies the full deterministic session plan including A/B orientation, holdout, repeats and workflow assignment before use. Keep the audit and session plan before the participant begins. If the audit raises a discrepancy, resolve and refreeze before collecting any labels or preserve the earlier dataset as a separate study.

## Run the participant sessions

Use the same terminal and instructions across people when practical. The coordinator operates commands without showing candidate identifiers, output paths, predicted scores, prior labels or workflow condition. Record familiarity before workflow periods and allow comparable rest breaks. Use the questionnaire to record fatigue and familiarity. Avoid participants observing one another.

1. Introduce the CLI with a practice-only store. After a sample choice, optionally show inspection, correction and deletion. Practice choices stay outside the experiment and can be deleted immediately. Use the sample IDs printed by `inspect --feedback` if practising correction of a choice. No analysis code reads the practice store.

```sh
"$tv" extract --manifest "$p/practice.json" --out "$p/practice-data.json"
"$tv" ingest --store "$p/practice-store" --data "$p/practice-data.json" --manifest "$p/practice.json"
"$tv" compare --store "$p/practice-store" --manifest "$p/practice.json" --task seed-packet --limit 1 --consent
"$tv" inspect --store "$p/practice-store"
"$tv" forget --store "$p/practice-store" --all --confirm
```

2. Ask the participant to compare the teaching candidates in chronological order. There are three blocks of ten, with one pair per training task in each block. Canonical sides are balanced across each session, and task/pair order varies by slot. The CLI records active elapsed time outside scheduled breaks and counts an unanswered displayed pair as an attempted request on quit. Responses include equal and skipped choices. A missing session has no elapsed measurement. Run profiles before opening holdout. Archive the immutable profile digests and request outputs.

```sh
"$py" -m validation.pilot.run pairs "$p" training
"$py" -m validation.pilot.run profiles "$p"
```

If a session stops early, use the actual `attempted` field from `training-session.json` for `--attempted`. Unreached budgets remain unreached. Do not recreate a new attempt for the same person after looking at their results. The kit writes a 30-comparison maximum. A 40-comparison extension in V1 is exploratory and uses a separate prospective protocol. The existing 30-comparison target remains intact.

```sh
attempted=$("$py" -c 'import json,sys; print(json.load(open(sys.argv[1]))["attempted"])' "$p/training-session.json")
```

3. Before opening held-out labels, freeze matched model predictions on the same training evidence and held-out pairs, if an approved offline model is available. Use `training.json`, which contains no held-out labels, and record prompts/settings/request times. For every planned budget call the V1 requests command with `--audit-record "$p/audit.json" --attempted N --data "$p/training.json" --budget B --out "$p/requests-B.json"`. Use the attached V1 guide for rendering generic, explicit-instruction and equivalent-prior-feedback requests in isolated local model sessions. Preserve incomplete datasets and unavailable models as such.

```sh
"$py" -m validation.pilot.run pairs "$p" heldout
"$py" -m validation.pilot.run pairs "$p" repeat
```

4. Collect labels on all 24 held-out pairs if possible. The participant sees task prompts and drafts, with no answers or scores. The three reversed-side repeats come from early training pairs and occur only after intervening tasks. Explain generally that repeats may occur without disclosing pair IDs or any expectation of consistency. Repeated results are never used for fitting, held-out accuracy or profile thresholds. Report agreement among paired responses, decisive reversals among pairs decisive twice, and changes involving tie/skip. No practice or rating exercise contributes choices to training.
5. Give the participant the `rating.json` text for the distinct rating task, the anchored rubric and `ratings-blank.json`. Show texts one at a time in the blank template’s randomized order. Withhold the extracted features, other participants’ ratings and preference labels. Ask each person to work independently. Save their four scores in that feature order to `ratings-filled.json`; leave unscored examples at null. A later local report invokes the extractor agreement scorer and preserves rated/missing denominators and mean absolute errors. [Writing rubric and anchors](../../docs/WRITING-RUBRIC.md).

## Workflow comparison

This primary crossover tests **ordering the same shortlist**. Ordinary presents a frozen seeded permutation, the conventional personalized-prompt condition orders the same drafts using the participant’s predeclared style instruction in an approved offline model, and TasteVector orders those drafts using the final training-only profile. On TasteVector abstention, retain the ordinary order and record the abstention. Freeze task constraints, orderer model/settings, max one ordering attempt per condition-task, response token limit and time budget before collection. Compare one read-only ordering request with one TasteVector ranking call. Keep generic and evidence-example AI conditions in V1 predictive scoring.

All participants receive the three matched, fresh distribution-check tasks, each once. Slot assignment rotates through all six condition permutations, with the order of tasks reversed for each second block of six. Six complete participants give two observations per condition in each period. With five, report the imbalance and avoid population claims. Each arm occupies each period and task equally in a full block. All arms show exactly four candidate texts with neutral A–D or 1–4 labels in the same interface. Blind participants and quality assessors to the ordering method. Ask for a familiarity rating per period. Keep reviews of failures descriptive and check whether fatigue, familiarity, period or task differences could account for the outcome.

For the conventional arm, the coordinator uses the task prompt and all four candidate texts with opaque labels, the participant’s permitted predeclared style instruction, and the same hard constraints. Do not provide held-out labels, locked numeric scores or any examples in this instruction-only arm. In a fresh offline model context, ask the model to return a complete preference-ordered permutation without changing the drafts. Fix the model/build, prompt, candidate input order, max tokens and timeout in advance. Record the exact request/response, durations and available token usage in the participant’s local inventory. If the permitted model is unavailable, the instruction missing, the output malformed or the request exceeds the budget, mark the arm missing. Do not substitute another ordering. Additional offline learned-example baselines use the V1 approved evidence procedure and are distinct from this conventional arm.

For each period read the coordinator-only `sessions.json`. For a conventional arm map the model’s opaque output back to actual candidate IDs and save the JSON array as `prompt-order-N.json`, substituting the period number. Run the following for each period with complete inputs. Give the participant only `packet-N.json`. Keep its private key file with the assessment records.

```sh
"$py" -m validation.pilot.run workflow-packet "$p" --period "$period"
```

If the owner later compares **end-to-end prompting**, preregister a separate fresh-task experiment. Give the offline generator the same task requirements, model build, count of drafts, per-draft token limit, retry and time budgets. The ordinary and TasteVector arms receive a generic generator’s locked set, with TasteVector reordering it. The prompt arm receives the same number of newly generated drafts under the approved style instruction, without additional preference examples or edits before handoff. Hold out these new task families from every earlier step. Apply the same blinded assessment and timing boundaries, with model generation/order latency and tokens recorded separately. Report end-to-end and matched-shortlist effects separately. This kit supplies no generator and records no comparison if an approved model does not run.

### Timing and scoring

Before each period freeze the same time cap, layout, revision tools and instructions. Plan a short rest between periods. The coordinator starts a local stopwatch when the packet becomes visible. Record seconds to initial selection and additional seconds to the submitted final text or stop. Retain both initial/final texts in the local study folder for the designated assessor, anonymized by task and neutral stage label without order or condition. The participant stops by submitting the final draft or marking the exercise incomplete. An independent condition-blind assessor checks the initial and final text against the two requirements in the source and rates final clarity from 1 (hard to understand) to 5 (clear enough to act on directly). Record edit turns as submitted successive versions. A completed result must pass both final hard checks. A failed capped or abandoned result is incomplete and carries any observed time and failures.

Copy the blank workflow form to `workflow-filled.json`. For each assignment set status, selection/rework seconds, edit turns, two ordered Boolean values for initial/final checks, final clarity and a 1–5 familiarity value. An incomplete record can omit a check array or clarity if no corresponding draft exists. An unavailable condition retains the missing row and null fields. Keep a local note of why a row was incomplete or missing. Never time or score a synthetic substitute. Copy the blank questionnaire to `questionnaire-filled.json` and enter the participant’s responses or null for declined questions.

## Report and delete

```sh
"$py" -m validation.pilot.run report "$p"
audit_args report --audit-record "$p/audit.json" --attempted "$attempted" \
  --data "$p/labelled.json" --out "$p/method-score.json"
```

Keep the training session, final profile, workflow packets, private keys and applicable prompt orders with the session records through aggregation. The report verifies each observed workflow against the assigned packet and checks the final profile against training data. Use the same Python runtime throughout the study because numeric rounding can vary by version. Aggregation recomputes participant results and rejects stale reports. Apply the study retention and withdrawal rules to all copies.

The participant report contains teaching and coverage counts, right/wrong non-abstaining decisions, learning checkpoints, rubric agreement, preference reversals and paired rework/quality records. The method report provides matched numerical baselines and optional verified model observations. Use its repeatable `--run BUNDLE OBSERVATIONS` option with completed V1 request/response files. The two files share the frozen split and scheduled prefix. Report each participant’s reached budgets and decisive held-out denominator. Show individual overall accuracy, selective accuracy, coverage, incorrect emitted selections and unavailable baselines. Task bootstrap intervals describe the observed benchmark tasks. Record actual teaching time separately from optional rests. A stopped session has a censored duration and count. Mark the comparison budget when an individual first meets the prespecified accuracy and coverage targets on blinded scores, then report the reached count and right-censored remainder. This is a descriptive time-to-usable proxy, not an instruction to look at holdout while teaching.

Before aggregating, create a private owner roster `{"version":1,"slots":[{"slot":1,"status":"retained","participant_id":"opaque-code"},{"slot":2,"status":"withdrawn","participant_id":null}]}`. Include each enrolled slot. Mark an absent report missing, or withdrawn after deleting that person’s individual files. Use null participant_id for missing and withdrawn. Set `study` to the existing private study root. Pass every retained participant directory, omitting withdrawn directories.

```sh
"$py" -m validation.pilot.run aggregate --roster "$study/roster.json" \
  --out "$study/aggregate.json" "$study/P01" "$study/P02" "$study/P03" "$study/P04" "$study/P05"
```

The aggregate contains retained per-person outcomes, assigned/missing/withdrawn counts, comparable budgets, equal-participant means with denominators, census of complete and incomplete workflow periods, both paired median time contrasts, hard-check failures and affected-output counts for each condition, and clarity and questionnaire summaries. Inspect direction, spread and missingness across all people. Count coverage and incorrect non-abstentions explicitly. The original ordinary-control threshold is at least 20% median time reduction without increased failures and at least five completed pairs. Review the separate conventional-prompt contrast against actual matched model evidence. Any incomplete original-control period preserves a missingness distinction and leaves the automated gate unset. Separately review teaching burden, cancellations, declined responses, likely order/familiarity effects and cross-participant variation. Do not infer population effects from a five-person pilot. [Project thresholds and stop rules](../../GOALS.md).

When a participant withdraws, follow the inventory and deadlines from their notice. Delete practice store data with the confirmed `forget` command, remove exported and detached derivatives, revise the private roster and rebuild unpublished aggregates without the person. If regenerating a report after a supported correction or withdrawal, inventory and remove the superseded analytical output under owner control. The kit’s exclusive writes leave existing outputs in place. [Withdrawal, retention and copy handling](PRIVACY.md).

If a participant flags a misrecorded choice before scoring, record the affected pair and its correction locally. Make the corrected version explicit. If predictions and prompts have already been locked, keep the correction separate from the primary frozen analysis and report a separately labelled sensitivity analysis or remove that participant’s evidence at their request. Never silently replace a historical preference or repeat a held-out choice to improve the result. Remove superseded individual outputs according to the approved retention policy.
