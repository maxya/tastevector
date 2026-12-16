"""Local pilot kit operator commands. Run on a trusted terminal."""
import argparse
from itertools import combinations, permutations
import os
from pathlib import Path
import random
import stat
from statistics import mean, median
import sys
import time

from tastevector.core import MAX_JSON, Invalid, canonical_digest, ident, load, num, rank, require, train
from tastevector.extractor import assess_agreement, extract_manifest, ratings_template
from tastevector.lifecycle import check_location, private_file, write_exclusive
from tastevector.pilot import freeze
from validation.method.benchmark import audit, numerical, ordered_pairs

MATERIAL = Path(__file__).with_name("materials.json")
SPLIT_SEED = 271828
ASSIGNMENT_SEED = 314159
CONDITIONS = ("ordinary", "personalized-prompt", "tastevector")
PHASES = ("training", "heldout", "repeat")
CHOICES = ("a", "b", "tie", "skip")
CHECKPOINTS = (5, 10, 20, 30)


def material_tasks(material, purpose):
    return [task for task in material["tasks"] if task["purpose"] == purpose]


def manifest_for(tasks):
    return {
        "version": 1,
        "extractor_id": "writing-lexical-v1",
        "candidates": [dict(candidate, task_id=task["id"])
                       for task in tasks for candidate in task["candidates"]],
    }


def schedule(material, frozen, slot):
    tasks = {task["id"]: task for task in material_tasks(material, "ranking")}
    rng = random.Random(SPLIT_SEED + slot)
    intervals = {}
    for task in tasks.values():
        pairs = list(combinations(sorted(candidate["id"] for candidate in task["candidates"]), 2))
        rng.shuffle(pairs)
        intervals[task["id"]] = pairs

    def order_round(task_ids, number):
        task_ids = list(task_ids)
        rng.shuffle(task_ids)
        return [(task_id, *intervals[task_id][number]) for task_id in task_ids]

    def with_sides(entries, offset):
        rows = []
        for index, (task_id, first, second) in enumerate(entries, start=offset):
            left, right = (first, second) if index % 2 else (second, first)
            rows.append({"task": task_id, "a": first, "b": second, "left": left, "right": right})
        return rows

    training = with_sides([row for index in range(3)
                           for row in order_round(frozen["train_tasks"], index)], slot)
    heldout = with_sides([row for index in range(6)
                          for row in order_round(frozen["holdout_tasks"], index)], slot + 1)
    repeat = [dict(training[index], left=training[index]["right"], right=training[index]["left"])
              for index in (1, 4, 7)]
    return {"training": training, "heldout": heldout, "repeat": repeat}


def workflow_plan(material, slot):
    """Cycle through all six permutations of the three workflow conditions."""
    orders = list(permutations(CONDITIONS))
    random.Random(ASSIGNMENT_SEED).shuffle(orders)
    sequence = orders[(slot - 1) % len(orders)]
    tasks = material_tasks(material, "crossover")
    # Reverse the period order on alternate blocks of six.
    if (slot - 1) // len(orders) % 2:
        tasks.reverse()
    return [{"period": period, "task": task["id"], "condition": condition,
             "task_sha256": canonical_digest(task)}
            for period, (task, condition) in enumerate(zip(tasks, sequence), 1)]


def prepare(material, participant, slot, kind, preference=None, reviewed=False, consent=False):
    require(ident(participant), "participant_id")
    require(type(slot) is int and 1 <= slot <= 100, "participant_slot")
    require(kind == "synthetic" or (kind == "consented-pilot" and consent and reviewed),
            "kit_requires_consent_and_review")
    tasks = material_tasks(material, "ranking")
    require(all(len(task["candidates"]) == 4 for task in tasks) and len(tasks) == 14
            and len(material_tasks(material, "crossover")) == 3, "kit_material_shape")
    source = manifest_for(tasks)
    frozen = freeze(extract_manifest(source), SPLIT_SEED, 4, source["extractor_id"], source,
                    participant, kind, consent, preference)
    rows = schedule(material, frozen, slot)
    return {
        "manifest.json": source,
        "families.json": {"version": 1, "adjudication_reviewed": reviewed, "tasks": {
            task["id"]: {"family": task["family"], "prompt": task["prompt"]} for task in tasks}},
        "frozen.json": frozen,
        "schedule.json": {"version": 1, "freeze_sha256": canonical_digest(frozen),
                          "pairs": [{"a": row["a"], "b": row["b"]} for row in rows["training"]]},
        "sessions.json": {"version": 1, "participant_id": participant, "slot": slot,
                          "evidence_kind": kind, "material_sha256": canonical_digest(material),
                          "freeze_sha256": canonical_digest(frozen), "pairs": rows,
                          "workflow": workflow_plan(material, slot)},
    }


def session(mode, plan, tasks):
    """Explicitly collect one set of choices in a terminal."""
    require(sys.stdin.isatty() and sys.stdout.isatty(), "pilot_requires_local_terminal")
    answers = []
    schedule_rows = plan["pairs"][mode]
    attempted = 0
    print("Choose A, B, tie, skip, or q to end this session. Press Enter to start.")
    input()
    started = time.monotonic()
    paused = 0
    for index, row in enumerate(schedule_rows, 1):
        if (mode == "training" and index in (11, 21)) or (mode == "heldout" and index == 13):
            pause_start = time.monotonic()
            try:
                resume = input("Take a short break. Press Enter to continue or q to stop. ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                resume = "q"
            paused += time.monotonic() - pause_start
            if resume == "q":
                break
        task = tasks[row["task"]]
        texts = {candidate["id"]: candidate["text"] for candidate in task["candidates"]}
        print(f"\n{mode.capitalize()} {index}/{len(schedule_rows)}\n{task['prompt']}")
        print(f"\nA\n{texts[row['left']]}\n\nB\n{texts[row['right']]}")
        attempted = index
        while True:
            try:
                value = input("\nChoice [A/B/tie/skip/q]: ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                value = "q"
            if value in (*CHOICES, "q"):
                break
        if value == "q":
            break
        if value in ("a", "b"):
            selected = row["left" if value == "a" else "right"]
            value = "a" if selected == row["a"] else "b"
        answers.append({"a": row["a"], "b": row["b"], "choice": value})
    return {"sessions_sha256": canonical_digest(plan), "phase": mode, "attempted": attempted,
            "answers": answers, "elapsed_seconds": round(time.monotonic() - started - paused, 3)}


def validate_session(plan, mode, record):
    if record is None:
        return []
    fields = {"answers", "elapsed_seconds", "attempted", "phase", "sessions_sha256"}
    require(type(record) is dict and set(record) == fields, "kit_session_keys")
    require(record["sessions_sha256"] == canonical_digest(plan) and record["phase"] == mode,
            "kit_session_plan")
    rows = plan["pairs"][mode]
    elapsed = record["elapsed_seconds"]
    require(num(elapsed) and 0 <= elapsed <= 86400, "kit_session_seconds")
    values = record["answers"]
    attempted = record["attempted"]
    require(type(values) is list and type(attempted) is int and
            len(values) <= attempted <= min(len(rows), len(values) + 1), "kit_session_count")
    for row, value in zip(rows, values):
        require(type(value) is dict and set(value) == {"a", "b", "choice"}, "kit_choice_keys")
        require((value["a"], value["b"]) == (row["a"], row["b"]) and value["choice"] in CHOICES,
                "kit_choice_schedule_mismatch")
    return values


def consistency(training, repeated):
    references = {(row["a"], row["b"]): row["choice"] for row in training}
    observed = [(references[(row["a"], row["b"])], row["choice"]) for row in repeated
                if (row["a"], row["b"]) in references]
    decisive = [(first, second) for first, second in observed if first in ("a", "b") and second in ("a", "b")]
    return {"planned": 3, "matched": len(observed), "same_choice": sum(a == b for a, b in observed),
            "both_decisive": len(decisive), "decisive_reversals": sum(a != b for a, b in decisive),
            "changes_involving_tie_or_skip": sum(a != b and (a in ("tie", "skip") or b in ("tie", "skip"))
                                                for a, b in observed)}


def questionnaire_template():
    return dict.fromkeys(("instructions_clear", "teaching_effort", "willing_to_teach_again",
                          "felt_your_taste_was_reflected", "training_task_familiarity",
                          "workflow_task_familiarity", "fatigue", "noticed_repeated_comparison",
                          "remembered_previous_choice", "would_use_next_week"))


def workflow_template(plan):
    return {"sessions_sha256": canonical_digest(plan), "assignments": [
        dict(assignment, status="missing", selection_seconds=None, rework_seconds=None, edit_turns=None,
             initial_checks=None, final_checks=None, final_clarity=None, familiarity=None)
        for assignment in plan["workflow"]]}


def workflow_metrics(plan, results):
    by_condition = {}
    expected = workflow_template(plan)
    require(type(results) is dict and set(results) == set(expected)
            and results["sessions_sha256"] == expected["sessions_sha256"], "kit_workflow_plan")
    rows = results["assignments"]
    require(type(rows) is list and len(rows) == len(expected["assignments"]), "kit_workflow_count")
    for before, row in zip(expected["assignments"], rows):
        require(type(row) is dict and set(row) == set(before)
                and all(row[key] == before[key] for key in plan["workflow"][0]), "kit_workflow_assignment")
        require(row["status"] in ("missing", "incomplete", "completed"), "kit_workflow_status")
        measures = ("selection_seconds", "rework_seconds", "edit_turns", "initial_checks",
                    "final_checks", "final_clarity", "familiarity")
        if row["status"] == "missing":
            require(all(row[key] is None for key in measures), "kit_missing_workflow_metrics")
        else:
            for key in ("selection_seconds", "rework_seconds"):
                require(num(row[key]) and 0 <= row[key] <= 86400, "kit_workflow_time")
            require(type(row["edit_turns"]) is int and 0 <= row["edit_turns"] <= 1000, "kit_workflow_turns")
            for key in ("initial_checks", "final_checks"):
                checks = row[key]
                require((checks is None and row["status"] == "incomplete") or
                        (type(checks) is list and len(checks) == 2 and
                         all(type(check) is bool for check in checks)), "kit_quality_checks")
            require(row["final_clarity"] is None or
                    (type(row["final_clarity"]) is int and 1 <= row["final_clarity"] <= 5),
                    "kit_final_clarity")
            require(row["familiarity"] is None or
                    (type(row["familiarity"]) is int and 1 <= row["familiarity"] <= 5),
                    "kit_familiarity")
            if row["status"] == "completed":
                require(row["selection_seconds"] + row["rework_seconds"] >= 0.001
                        and all(row["final_checks"])
                        and row["final_clarity"] is not None, "kit_completed_task")
        enriched = dict(row, total_seconds=None, initial_failures=None, final_failures=None)
        if row["status"] != "missing":
            enriched["total_seconds"] = row["selection_seconds"] + row["rework_seconds"]
        for stage in ("initial", "final"):
            checks = row[f"{stage}_checks"]
            if checks is not None:
                enriched[f"{stage}_failures"] = checks.count(False)
        by_condition[row["condition"]] = enriched
    return by_condition


def aggregate(people, roster=None):
    require(bool(people), "kit_no_reports")
    require(len({person["participant_id"] for person in people}) == len(people)
            and len({person["slot"] for person in people}) == len(people), "kit_duplicate_participant")
    evidence = {person["evidence_kind"] for person in people}
    require(len(evidence) == 1, "kit_mixed_evidence")
    assigned = len(people)
    missing = withdrawn = 0
    if roster is not None:
        require(type(roster) is dict and set(roster) == {"version", "slots"}
                and type(roster["version"]) is int and roster["version"] == 1
                and type(roster["slots"]) is list and 1 <= len(roster["slots"]) <= 100,
                "kit_roster_contract")
        retained = {person["slot"]: person["participant_id"] for person in people}
        seen = set()
        for row in roster["slots"]:
            require(type(row) is dict and set(row) == {"slot", "status", "participant_id"}
                    and type(row["slot"]) is int and 1 <= row["slot"] <= 100 and row["slot"] not in seen,
                    "kit_roster_slot")
            seen.add(row["slot"])
            status = row["status"]
            if status == "retained":
                require(row["slot"] in retained and retained.pop(row["slot"]) == row["participant_id"],
                        "kit_roster_report_mismatch")
            else:
                require(status in ("missing", "withdrawn") and row["participant_id"] is None,
                        "kit_roster_status")
                missing += status == "missing"
                withdrawn += status == "withdrawn"
        require(not retained, "kit_roster_missing_slots")
        assigned = len(seen)
    contrasts = {}
    for control in ("ordinary", "personalized-prompt"):
        decreases = []
        pairs = []
        for person in people:
            observed = person["workflow"]
            reference = observed[control]
            proposed = observed["tastevector"]
            decrease = None
            if reference["status"] == proposed["status"] == "completed":
                decrease = (reference["total_seconds"] - proposed["total_seconds"]) / reference["total_seconds"]
                decreases.append(decrease)
            pairs.append({"participant_id": person["participant_id"], "reduction": decrease})
        contrasts[control] = {"paired_completed": len(decreases), "assigned": assigned,
                              "median_time_reduction": median(decreases) if decreases else None,
                              "pairs": pairs}
    conditions = {}
    for condition in CONDITIONS:
        rows = [person["workflow"][condition] for person in people]
        scored = [row for row in rows if row["final_failures"] is not None]
        initial = [row for row in rows if row["initial_failures"] is not None]
        clarity = [row["final_clarity"] for row in rows if row["final_clarity"] is not None]
        conditions[condition] = {"completed": sum(row["status"] == "completed" for row in rows),
                                 "incomplete": sum(row["status"] == "incomplete" for row in rows),
                                 "missing": sum(row["status"] == "missing" for row in rows),
                                 "initial_scored": len(initial),
                                 "initial_failed_checks": sum(row["initial_failures"] for row in initial),
                                 "initial_outputs_with_failure": sum(row["initial_failures"] > 0 for row in initial),
                                 "final_scored": len(scored),
                                 "final_failed_checks": sum(row["final_failures"] for row in scored),
                                 "final_outputs_with_failure": sum(row["final_failures"] > 0 for row in scored),
                                 "final_clarity_scored": len(clarity),
                                 "median_final_clarity": median(clarity) if clarity else None}
    gate = contrasts["ordinary"]
    complete = gate["paired_completed"] == assigned >= 5
    gate["unchanged_20_percent_target_met"] = (
        gate["median_time_reduction"] >= 0.2 - 1e-12
        and conditions["tastevector"]["initial_failed_checks"] <= conditions["ordinary"]["initial_failed_checks"]
        and conditions["tastevector"]["final_failed_checks"] <= conditions["ordinary"]["final_failed_checks"]
    ) if complete else None
    questionnaires = {}
    for item in questionnaire_template():
        answers = [person["questionnaire"][item] for person in people if person["questionnaire"][item] is not None]
        questionnaires[item] = {"answered": len(answers),
                                "counts": {str(value): answers.count(value) for value in set(answers)}}
    coverage_by_budget = []
    for budget in (*CHECKPOINTS, 40):
        records = [row for person in people for row in person["curves"]
                   if row["comparison_budget"] == budget and row["budget_reached"]]
        averages = {}
        for key in ("accuracy", "coverage", "selective_accuracy"):
            values = [row["tastevector"][key] for row in records if row["tastevector"][key] is not None]
            averages[key] = {"participants": len(values), "mean": mean(values) if values else None}
        coverage_by_budget.append({"comparison_budget": budget, "reached": len(records),
                                   "assigned": assigned, "tastevector_participant_means": averages})
    teaching_times = [person["teaching_seconds"] for person in people if person["training_completed"]]
    return {"version": 1, "evidence_kind": evidence.pop(), "people": people, "contrasts": contrasts,
            "conditions": conditions, "questionnaire_summary": questionnaires,
            "roster": {"assigned": assigned, "retained": len(people), "missing": missing,
                       "withdrawn": withdrawn, "owner_roster_supplied": roster is not None},
            "curve_summary": coverage_by_budget,
            "completed_training_time_records": len(teaching_times),
            "median_completed_training_seconds": median(teaching_times) if teaching_times else None}


def private_directory(path):
    check_location(path)
    metadata = path.lstat()
    require(stat.S_ISDIR(metadata.st_mode) and metadata.st_uid == os.getuid()
            and stat.S_IMODE(metadata.st_mode) == 0o700, "kit_private_directory")


REQUIRED = object()


def read(work, name, default=REQUIRED):
    path = work / name
    try:
        private_file(path)
    except FileNotFoundError:
        if default is REQUIRED:
            raise
        return default
    document = load(path)
    require(document is not None, "kit_null_document")
    return document


def save(work, name, value):
    write_exclusive(work / name, value, max_bytes=MAX_JSON)


def save_derived(work, name, value):
    """Permit an interrupted multi-file operation to retry exact derived output."""
    try:
        save(work, name, value)
    except FileExistsError:
        require(canonical_digest(read(work, name)) == canonical_digest(value), "kit_existing_output")


def verified_schedule(work, plan, frozen, material):
    families = read(work, "families.json")
    preference = frozen["preference_text"]
    expected = prepare(material, frozen["participant_id"], plan["slot"], frozen["evidence_kind"],
                       None if preference is None else {"version": 1, "text": preference},
                       families["adjudication_reviewed"], frozen["consent_asserted"])
    require(canonical_digest(plan) == canonical_digest(expected["sessions.json"])
            and canonical_digest(frozen) == canonical_digest(expected["frozen.json"]),
            "kit_plan_drift")
    require(canonical_digest(families) == canonical_digest(expected["families.json"]), "kit_family_drift")
    identity = audit(frozen, read(work, "manifest.json"), families)
    pairs = read(work, "schedule.json")
    identity["schedule_sha256"] = canonical_digest(pairs)
    require(canonical_digest(pairs) == canonical_digest(expected["schedule.json"]), "kit_schedule_drift")
    if plan["evidence_kind"] == "consented-pilot":
        require(canonical_digest(read(work, "audit.json")) == canonical_digest(identity), "kit_audit_drift")
    return pairs


def verified_training(work, plan, frozen):
    data = read(work, "training.json")
    votes = validate_session(plan, "training", read(work, "training-session.json"))
    require(canonical_digest(data) == canonical_digest(dict(frozen["dataset"], votes=votes)),
            "kit_freeze_drift")
    return dict(data, candidates=[row for row in data["candidates"]
                                 if row["task_id"] in frozen["train_tasks"]])


def build_profiles(work, plan, material):
    frozen = read(work, "frozen.json")
    verified_schedule(work, plan, frozen, material)
    training = verified_training(work, plan, frozen)
    votes = training["votes"]
    save_derived(work, "profile-final.json", train(training))
    for count in CHECKPOINTS:
        if len(votes) >= count:
            save_derived(work, f"profile-{count}.json", train(dict(training, votes=votes[:count])))


def verified_final_profile(work, plan, frozen):
    profile = read(work, "profile-final.json")
    expected = train(verified_training(work, plan, frozen))
    require(canonical_digest(profile) == canonical_digest(expected), "kit_profile_drift")
    return profile


def workflow_packet(task, assignment, slot, profile=None, prompt_order=None):
    require(assignment["task_sha256"] == canonical_digest(task), "kit_assignment_drift")
    by_id = {candidate["id"]: candidate for candidate in task["candidates"]}
    order = sorted(by_id)
    random.Random(f"{ASSIGNMENT_SEED}-{slot}-{task['id']}").shuffle(order)
    condition = assignment["condition"]
    reason = None
    if condition == "personalized-prompt":
        require(type(prompt_order) is list and all(ident(value) for value in prompt_order)
                and sorted(prompt_order) == sorted(order), "kit_prompt_order_unavailable_or_invalid")
        order = prompt_order
    if condition == "tastevector":
        data = extract_manifest(manifest_for([task]))
        ranked = rank(profile, data, task["id"])
        reason = ranked["reason"]
        if not ranked["abstain"]:
            order = [item["id"] for item in ranked["ranking"]]
    packet = {"period": assignment["period"], "task_prompt": task["prompt"],
              "candidates": [{"option": index, "text": by_id[candidate]["text"]}
                             for index, candidate in enumerate(order, 1)]}
    record = {"assignment": assignment, "candidate_order": order, "packet_sha256": canonical_digest(packet),
              "tastevector_abstention_reason": reason}
    return packet, record


def planned_workflow_packet(work, plan, frozen, material, assignment):
    task = next(task for task in material["tasks"] if task["id"] == assignment["task"])
    condition = assignment["condition"]
    profile = None
    prompt_order = None
    if condition == "tastevector":
        profile = verified_final_profile(work, plan, frozen)
    elif condition == "personalized-prompt":
        require(bool(frozen["preference_text"]), "kit_preference_instructions_unavailable")
        prompt_order = read(work, f"prompt-order-{assignment['period']}.json")
    return workflow_packet(task, assignment, plan["slot"], profile, prompt_order)


def participant_report(work, plan, material):
    frozen = read(work, "frozen.json")
    schedule = verified_schedule(work, plan, frozen, material)
    pairs = plan["pairs"]
    records = {mode: read(work, mode + "-session.json", None) for mode in PHASES}
    votes = {mode: validate_session(plan, mode, records[mode]) for mode in PHASES}
    require(records["repeat"] is None or records["heldout"] is not None, "kit_repeat_requires_heldout")
    if records["heldout"] is not None or records["repeat"] is not None:
        verified_final_profile(work, plan, frozen)
    labelled = dict(frozen["dataset"], votes=votes["training"] + votes["heldout"])
    worksheet = read(work, "workflow-filled.json", workflow_template(plan))
    questionnaire = read(work, "questionnaire-filled.json", questionnaire_template())
    require(type(questionnaire) is dict and set(questionnaire) == set(questionnaire_template()),
            "kit_questionnaire_keys")
    for item, value in questionnaire.items():
        allowed = ("yes", "no", "unsure") if item in (
            "noticed_repeated_comparison", "remembered_previous_choice", "would_use_next_week") else range(1, 6)
        require(value is None or (type(value) in (str, int) and value in allowed), "kit_questionnaire_value")
    attempted = records["training"]["attempted"] if records["training"] is not None else 0
    order = ordered_pairs(frozen, labelled, schedule, attempted, "scheduled")
    benchmark = numerical(frozen, labelled, order, "scheduled")
    curves = []
    for row in benchmark["curves"]:
        selected = {key: row[key] for key in ("comparison_budget", "budget_reached", "requests",
                                              "decisive", "ties", "skips", "missing")}
        selected["tastevector"] = {key: row["methods"]["tastevector"][key] for key in
                                   ("correct", "decisive_pairs", "nonabstained", "nonabstained_correct",
                                    "wrong_nonabstained", "accuracy", "coverage", "selective_accuracy")}
        curves.append(selected)
    ratings = read(work, "ratings-filled.json", None)
    rubric_result = None
    if ratings is not None:
        source = read(work, "rating.json")
        require(canonical_digest(source) == canonical_digest(manifest_for(material_tasks(material, "rating"))),
                "kit_rating_material_drift")
        rubric_result = assess_agreement(source, ratings)
        require(rubric_result["ratings_kind"] ==
                ("synthetic" if plan["evidence_kind"] == "synthetic" else "human-independent"),
                "kit_rubric_kind")
    workflow = workflow_metrics(plan, worksheet)
    for assignment in plan["workflow"]:
        if workflow[assignment["condition"]]["status"] == "missing":
            continue
        period = assignment["period"]
        expected, key = planned_workflow_packet(work, plan, frozen, material, assignment)
        require(canonical_digest(read(work, f"packet-{period}.json")) == canonical_digest(expected)
                and canonical_digest(read(work, f"packet-{period}-private-key.json")) == canonical_digest(key),
                "kit_workflow_packet_drift")
    result = {
        "participant_id": plan["participant_id"], "slot": plan["slot"], "evidence_kind": plan["evidence_kind"],
        "teaching_seconds": records["training"]["elapsed_seconds"] if records["training"] else None,
        "training_completed": len(votes["training"]) == len(pairs["training"]),
        "acquisition_attempts": attempted,
        "decisive": sum(row["choice"] in ("a", "b") for row in votes["training"]),
        "heldout_observed": len(votes["heldout"]), "heldout_planned": len(pairs["heldout"]),
        "consistency": consistency(votes["training"], votes["repeat"]),
        "heldout": benchmark["heldout"], "curves": curves, "rubric": rubric_result,
        "workflow": workflow, "questionnaire": questionnaire,
    }
    return labelled, result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    prep = subs.add_parser("prepare")
    prep.add_argument("work", type=Path)
    prep.add_argument("--participant", required=True)
    prep.add_argument("--slot", type=int, required=True)
    prep.add_argument("--consent", action="store_true")
    prep.add_argument("--family-reviewed", action="store_true")
    prep.add_argument("--practice-only", action="store_true", help="write synthetic rehearsal artifacts")
    prep.add_argument("--preference-file", type=Path, help="private 0600 versioned preference JSON")
    collect = subs.add_parser("pairs")
    collect.add_argument("work", type=Path)
    collect.add_argument("phase", choices=PHASES)
    profiles = subs.add_parser("profiles")
    profiles.add_argument("work", type=Path)
    packet = subs.add_parser("workflow-packet")
    packet.add_argument("work", type=Path)
    packet.add_argument("--period", type=int, choices=(1, 2, 3), required=True)
    finish = subs.add_parser("report")
    finish.add_argument("work", type=Path)
    summary = subs.add_parser("aggregate")
    summary.add_argument("--out", type=Path, required=True)
    summary.add_argument("--roster", type=Path)
    summary.add_argument("work", type=Path, nargs="+")
    args = parser.parse_args(argv)
    try:
        material = load(MATERIAL)
        if args.command == "aggregate":
            for work in args.work:
                private_directory(work)
            roster = None
            if args.roster:
                private_directory(args.roster.parent)
                roster = read(args.roster.parent, args.roster.name)
            people = []
            for work in args.work:
                recorded = read(work, "participant-report.json")
                _, expected = participant_report(work, read(work, "sessions.json"), material)
                require(canonical_digest(recorded) == canonical_digest(expected), "kit_report_drift")
                people.append(expected)
            require(roster is not None or all(row["evidence_kind"] == "synthetic" for row in people),
                    "kit_roster_required_for_pilot")
            results = aggregate(people, roster)
            private_directory(args.out.parent)
            save(args.out.parent, args.out.name, results)
            return 0

        if args.command == "prepare":
            check_location(args.work)
            preference = None
            if args.preference_file:
                private_directory(args.preference_file.parent)
                private_file(args.preference_file)
                preference = load(args.preference_file)
            files = prepare(material, args.participant, args.slot,
                            "synthetic" if args.practice_only else "consented-pilot",
                            preference, args.family_reviewed or args.practice_only, args.consent)
            args.work.mkdir(mode=0o700)
            args.work.chmod(0o700)
            private_directory(args.work)
            for name, document in files.items():
                save(args.work, name, document)
            plan = files["sessions.json"]
            save(args.work, "questionnaire-blank.json", questionnaire_template())
            save(args.work, "workflow-blank.json", workflow_template(plan))
            for purpose in ("practice", "rating", "crossover"):
                save(args.work, f"{purpose}.json", manifest_for(material_tasks(material, purpose)))
            save(args.work, "ratings-blank.json", ratings_template(
                read(args.work, "rating.json"), "synthetic" if args.practice_only else "human-independent"))
            return 0

        private_directory(args.work)
        plan = read(args.work, "sessions.json")
        require(plan["material_sha256"] == canonical_digest(material), "kit_material_drift")
        if args.command == "pairs":
            phase = args.phase
            name = phase + "-session.json"
            frozen = read(args.work, "frozen.json")
            verified_schedule(args.work, plan, frozen, material)
            if phase in ("heldout", "repeat"):
                verified_final_profile(args.work, plan, frozen)
            if phase == "repeat":
                heldout = read(args.work, "heldout-session.json")
                require(heldout is not None, "kit_repeat_requires_heldout")
                validate_session(plan, "heldout", heldout)
            data = read(args.work, name, None)
            if data is None:
                data = session(phase, plan, {task["id"]: task for task in material["tasks"]})
                save(args.work, name, data)
            else:
                validate_session(plan, phase, data)
            if phase == "training":
                save_derived(args.work, "training.json", dict(frozen["dataset"], votes=data["answers"]))
        elif args.command == "profiles":
            build_profiles(args.work, plan, material)
        elif args.command == "workflow-packet":
            frozen = read(args.work, "frozen.json")
            verified_schedule(args.work, plan, frozen, material)
            assignment = plan["workflow"][args.period - 1]
            payload, record = planned_workflow_packet(work=args.work, plan=plan, frozen=frozen,
                                                      material=material, assignment=assignment)
            save_derived(args.work, f"packet-{args.period}.json", payload)
            save_derived(args.work, f"packet-{args.period}-private-key.json", record)
        else:
            labelled, result = participant_report(args.work, plan, material)
            save_derived(args.work, "labelled.json", labelled)
            save_derived(args.work, "participant-report.json", result)
        return 0
    except (Invalid, OSError, KeyError, TypeError, ValueError, OverflowError, RecursionError,
            EOFError, KeyboardInterrupt):
        print("Pilot input or local operation rejected. Review the operator guide.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
