# Local workflow crossover

The local commands freeze fresh-task assignments and calculate paired selection and rework times. Use invented fixtures in agent sessions. Obtain consent and a privacy review before collecting actual measurements on the owner's machine. Keep enrollment, identity mappings and consent separately from opaque participant IDs. Use the same IDs as the ranking pilot when linking reports.

    python3 -m tastevector.cli crossover-plan --source crossover-source.json --seed 42 --out frozen-crossover.json
    python3 -m tastevector.cli crossover-report --plan frozen-crossover.json --outcomes crossover-outcomes.json --out crossover-report.json

Every output is an exclusive mode-0600 local write. Existing destinations are preserved. Inputs and outputs are bounded to 2 MiB. Standard output carries a generic status. Treat assignments, times and reports as private.

## Freeze assignments

Before observations, prepare two comparable fresh tasks per participant. Freeze each prompt, candidate set, candidate order and acceptance checklist. Independently check hard requirements. Keep artifacts locally and record each exact snapshot's SHA-256 digest. For JSON artifacts, use canonical JSON encoding as defined in the architecture documentation. The coordinator verifies digests against retained artifacts, task freshness and comparability.

The source has this version-1 shape.

    {
      "version": 1,
      "evidence_kind": "synthetic",
      "consent_asserted": false,
      "participants": [
        {
          "id": "p01",
          "tasks": [
            {"id": "fresh-a", "snapshot_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
            {"id": "fresh-b", "snapshot_sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}
          ]
        }
      ]
    }

The hashes above are illustrative. Generate actual digests for retained artifacts. Use evidence_kind consented-pilot for actual participant measurements under the approved procedure and explicitly set consent_asserted to true. Synthetic sources use evidence_kind synthetic and may set consent_asserted to false. The consent field must be a JSON boolean. The evidence label and consent assertion match the ranking pilot contract. Both are operator assertions. The tool cannot verify authorship, consent or the procedure.

The source accepts 1–100 participants, each with two distinct task IDs and distinct snapshot hashes. All IDs use the project's ASCII identifier contract. Tasks may be reused across participants. Each participant sees each of their tasks once. Freshness relative to training, previous evaluations and related prompts requires coordinator checks.

The seed is an integer from 0 through 4,294,967,295. Protocol fresh-task-crossover-v1 orders participants by SHA-256 of protocol, seed and participant ID, then alternates ordinary-first and personalized-first. The seed also determines which sequence receives an odd enrollment. Sequence counts differ by at most one. A separate hash of participant and task identity assigns tasks to periods. Freeze the seed and source before collecting outcomes. Choosing a seed after inspecting outcomes invalidates the procedure.

The plan contains source, protocol, seed and two assignments per participant. Each assignment has an opaque assignment ID, participant ID, period, condition, task ID and snapshot digest. A digest binds the complete plan. Reporting reconstructs assignments and rejects a mismatching plan. Preserve the plan independently before collection. Hashes detect mismatched files and cannot establish creation time.

## Collect outcomes

Use the same interface and acceptance checklist in both conditions. Follow frozen presentation periods. Start timing on presentation. Record initial selection time, subsequent rework time, edit turns and hard-quality failures. Use status completed when the participant reaches an accepted result. Record a stopped or unsuccessful attempt as incomplete, retaining elapsed time, edits and failures.

The version-1 outcomes shape uses actual plan digest and assignment IDs.

    {
      "version": 1,
      "plan_sha256": "the actual 64-character plan digest",
      "observations": [
        {
          "assignment_id": "the actual assignment ID",
          "status": "completed",
          "selection_seconds": 35,
          "rework_seconds": 20,
          "edit_turns": 2,
          "quality_failures": 0
        }
      ]
    }

Each assignment has at most one observation. Unknown or repeated assignments and incorrect plan digests are rejected. Both timing fields must be finite numbers from 0 to 86,400 seconds. A completed attempt requires total time of at least 0.001 seconds. Use millisecond resolution or coarser. Edit turns and quality failures are integers from 0 to 1,000. Include measured zeros explicitly.

An unobserved assignment may be omitted or recorded with status missing and all four measurements set to JSON null. Missing measurements have their own denominator. Keep reasons for missed or incomplete sessions separately under the retention policy. Supply actual measurements for every completed or incomplete attempt.

## Report interpretation

Every assigned participant and condition appears in the report. Counts include assigned, observed, completed, incomplete and missing attempts by condition, quality-failure totals and attempts with failures. Incomplete-attempt failures remain in these totals. Each participant retains both timing components, total time, edit turns, failures and assignment identity.

For participants completing both tasks, time reduction equals ordinary total minus personalized total, divided by ordinary total. The report includes each paired reduction and its median. Negative reduction means the personalized condition took longer. Missing and incomplete pairs contribute no paired reduction and remain visible in counts.

Quality-failure increase compares all observed failure counts only when every assignment was observed. Otherwise the result is null. The numerical workflow target is assessable only when at least five participants complete both tasks and all assignments are complete. It requires median reduction of at least 0.2 and no increase in failures. Decimal arithmetic uses an absolute tolerance of 1e-12 at the reduction threshold. Any missing or incomplete assignment yields a null target result. A synthetic fixture can satisfy this arithmetic while retaining its synthetic evidence label.

The report always sets human_authorship_consent_and_procedure_verified to false. Independent evidence is required for human validity, task matching, timing, blinding and consent. These descriptive pilot measurements provide no population inference. The broader MVP gate also requires held-out ranking and baseline comparisons.

## Operator worksheet for the full pilot

Keep this worksheet with the private pilot records on the owner's machine. Populate one record per participant and evaluation condition. Use opaque IDs consistent with the ranking freeze and crossover source. The fields below describe operator records. The crossover JSON parser accepts its documented fields only.

| Record | Fields to freeze or observe |
|---|---|
| Enrollment | Participant ID, consent-record reference, consent date, retention deadline, withdrawal route and approved aggregate-sharing scope. Store the identity mapping separately. |
| Frozen condition | Scope, rubric and extractor IDs, model/profile digest, candidate manifest and split digests, baseline versions, acquisition strategy, label budget, seed, fixed acceptance criterion and local environment. |
| Acquisition session | Session ID, participant ID, monotonic start/end times, candidate snapshot/pair IDs, request and response counts, decisive/tie/skip/missing counts, active time, interruptions and stopping reason. |
| First usable profile | Predeclared operational criterion, qualifying validation event or censoring reason, attempted requests, saved responses, decisive labels and elapsed active seconds at the endpoint. |
| Held-out top choice | Frozen task/snapshot ID, saved model prediction and abstention status, independent participant best-candidate ID or tie/skip, collection order and exclusion reason if any. |
| Corrections | Incremental counts of corrections, decisive-to-opposite-decisive reversals and distinct affected pairs. Inspect the prior and replacement label locally at correction time if these counts are needed. |
| Repeat extraction | Exact source digest, extractor/runtime version, repeat/run ID, output-vector digest, candidate count, monotonic duration, cold/warm designation and mismatch count. |
| Follow-up | Planned and actual date, attendance, frozen profile/rubric references, new task snapshots, labels and coverage/correctness denominators, procedure changes and retention/withdrawal status. |
| Crossover execution | Frozen assignment ID, presentation period, condition, task snapshot, acceptance check, both timing components, edit turns, quality failures, incomplete/missing status and intervention reason. |

Use a local monotonic clock for durations. Record the clock's resolution and the timing boundaries before collection. Distinguish active participant time from wall-clock time including breaks, and preserve both when the procedure needs them. Include loading and ranker latency in the workflow condition when users experience it. Record operator interventions and pauses consistently in both conditions. Never subtract inconvenient time retrospectively.

Define the first-usable criterion before observing results. One possible operational criterion requires the existing learner's support thresholds and a non-abstained ranking on a separately reserved same-scope validation task that passes the host's hard checks. The coordinator must justify this criterion for the intended workflow. Keep final holdout labels unavailable during fitting, stopping and criterion selection. Report the exact criterion alongside the results. Operational usability and held-out predictive usefulness are separate measurements.

### Metric calculations

**Top-1 agreement.** Ask the participant to select the single best candidate for the full held-out set independently after saving the model's prediction. Pairwise labels cannot supply this choice. Let N be sets with a valid independently observed unique best, H the sets whose saved predicted best matches it, C the sets on which the model produced an accepted choice, and HC the correct choices among those C sets. Report H/N, C/N and HC/C, with null for a zero denominator. Model abstentions and score ties contribute to N and cannot count as a hit. Report independently observed human ties, skips, missing judgments, hard-quality exclusions and their reasons separately. A human tie has no unique best under this metric. Freeze any alternative set-valued agreement metric before collection.

**Time and comparisons to first usable profile.** Count every requested comparison up to the first qualifying event, including ties, skips and unanswered requests. Also report saved responses and decisive labels, since 30 decisive labels may require more than 30 requests. Start active timing at the predeclared session boundary and include fitting and ranking waits the participant experiences. Participants who stop, withdraw or reach the fixed budget without qualifying are right-censored at their actual observed time and request count. Report enrolled and observed counts, event count, censoring reasons, every participant's endpoint/censoring value and the median among achieved events labeled as such. Do not substitute a budget limit for an event. A median time for the full cohort needs an appropriate censored-data analysis. If that analysis is absent, report the full-cohort median as unavailable.

**Corrections and reversals.** A correction event changes one saved response. A reversal is a correction from a decisive preference for candidate A to a decisive preference for candidate B on the same frozen pair, or vice versa, regardless of display order. Tie-to-win and skip-to-win changes count as corrections and have separate transition counts. Report correction events, reversed decisive events and distinct affected pairs. For a reversal rate, use reversed events divided by correction events whose previous response was decisive, and state that denominator. Repeated changes on one pair can yield multiple events. The store retains a correction count and the current label, so its current snapshot alone cannot reconstruct earlier reversal counts. Collect incremental aggregate counts at correction time under the approved procedure. Follow the owner's deletion and withdrawal policy for those records.

**Extractor repeatability.** Freeze source, rubric, extractor/runtime version and output encoding. Compare each rerun with the initial result for the same candidate. Report exact-vector matches divided by candidate-rerun comparisons, mismatch candidates, and maximum absolute feature deviation. Include candidate and rerun counts, failures and missing outputs. Compare feature vectors independently of unrelated timestamps or randomized presentation fields. This metric is distinct from agreement with independent human rubric ratings. For the latter use the blank-template procedure and its rated/missing denominators.

**Latency.** Record extraction, fitting and ranking wall durations independently with a monotonic clock, input sizes and environment. Report completed-run count, failures, median and range for each operation. Separate fresh-process cold starts from repeated warm execution. Preserve failed or timed-out run counts and configured limits. Collect larger samples before reporting high percentiles. Report participant workflow time separately from microbenchmarks.

**Drift.** At the predeclared follow-up, reuse the frozen profile, rubric and procedure on comparable fresh tasks. Freeze these new candidates before collecting their labels. Report elapsed days, attendance and initial/follow-up task and decisive-label counts. Calculate accuracy and coverage separately at each time point and report their differences with denominators. A decline on different tasks may reflect task difficulty or sample variation. It cannot by itself isolate a change in personal preference. Record deliberate preference changes separately if volunteered. An updated profile is a new condition. Evaluate its fresh holdout independently and keep labels used for updating out of that holdout.

### Worked synthetic worksheet

All counts and durations in this section are invented arithmetic examples. They are independent of actual program results and human pilot evidence.

- A top-1 session contains 10 candidate sets. One set has a human tie and one has no submitted judgment, leaving N = 8 unique-best sets. The model makes accepted choices on C = 6 sets and matches H = HC = 5. Agreement is 5/8 = 62.5%, coverage is 6/8 = 75%, and agreement conditional on a choice is 5/6, approximately 83.3%. The two model abstentions stay in N. Report the human tie and missing judgment as 1/10 each.
- Five participants begin teaching. Three satisfy the frozen operational criterion after 8, 12 and 20 requests and 60, 90 and 150 active seconds. Two are censored after 30 requests/240 seconds and 15 requests/100 seconds. The event proportion is 3/5, the median among achieved events is 12 requests and 90 seconds, and the full-cohort median is unavailable without censored-data analysis. Record all five endpoints, including the budget and withdrawal reasons for the two censorings.
- In 20 saved responses, six correction events affect four distinct pairs. Four events replace a previously decisive response, and three of those reverse its direction. Report six correction events, four corrected pairs out of 20, three reversed events, and a reversal rate of 3/4 = 75% among corrections with a prior decisive response. A reversal count of three does not establish three distinct reversed pairs.
- Three candidates are extracted once and rerun three times each. Nine candidate-rerun comparisons all match their initial vectors, yielding 9/9 exact agreement and zero maximum feature deviation. Three completed cold-process extraction timings of 120, 100 and 110 ms give a median of 110 ms and range 100–120 ms. These invented values establish no project latency.
- An initial frozen-profile evaluation has 8/10 correct decisive comparisons, 6/10 covered and 5/6 correct among covered pairs. At a seven-day follow-up on fresh tasks it has 6/12 correct, 6/12 covered and 4/6 correct among covered pairs. Accuracy changes from 80% to 50%, coverage from 60% to 50%, and selective accuracy from about 83.3% to 66.7%. Report those denominator changes, follow-up attendance and task differences before interpreting drift.
- Five completed crossover pairs have ordinary totals of 100, 120, 80, 200 and 100 seconds and personalized totals of 80, 90, 88, 150 and 70 seconds. Paired reductions are 20%, 25%, -10%, 25% and 30%, with median 25%. Two quality failures across five attempts in each condition give an unchanged failure count. The numerical target is satisfied for this synthetic complete worksheet. If one participant instead has a missing or incomplete condition, retain the observed attempt and failure counts, report four completed pairs, calculate their descriptive median and leave target assessment unavailable.
