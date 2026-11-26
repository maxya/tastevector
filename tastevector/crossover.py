"""Frozen local crossover assignments and descriptive paired workflow metrics."""
from statistics import median

from .core import MAX_JSON, canonical_digest, ident, keys, load, num, require
from .lifecycle import write_exclusive

PROTOCOL = "fresh-task-crossover-v1"
CONDITIONS = ("ordinary", "personalized")
MEASUREMENTS = ("selection_seconds", "rework_seconds", "edit_turns", "quality_failures")


def digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def validate_source(source):
    keys(source, ("version", "evidence_kind", "consent_asserted", "participants"), "crossover_source_keys")
    require(type(source["version"]) is int and source["version"] == 1, "crossover_version")
    require(source["evidence_kind"] in ("synthetic", "consented-pilot"), "crossover_evidence_kind")
    require(type(source["consent_asserted"]) is bool and
            (source["evidence_kind"] == "synthetic" or source["consent_asserted"]),
            "crossover_consent_assertion_required")
    participants = source["participants"]
    require(type(participants) is list and 1 <= len(participants) <= 100,
            "crossover_participant_count")
    seen = set()
    for participant in participants:
        keys(participant, ("id", "tasks"), "crossover_participant_keys")
        require(ident(participant["id"]) and participant["id"] not in seen,
                "crossover_participant_id")
        seen.add(participant["id"])
        tasks = participant["tasks"]
        require(type(tasks) is list and len(tasks) == 2, "crossover_task_pair")
        task_ids = set()
        snapshots = set()
        for task in tasks:
            keys(task, ("id", "snapshot_sha256"), "crossover_task_keys")
            require(ident(task["id"]) and task["id"] not in task_ids, "crossover_task_id")
            require(digest(task["snapshot_sha256"]), "crossover_task_snapshot")
            require(task["snapshot_sha256"] not in snapshots, "crossover_duplicate_snapshot")
            task_ids.add(task["id"])
            snapshots.add(task["snapshot_sha256"])


def make_plan(source, seed):
    """Assign both fresh tasks once, balancing first condition across participants."""
    validate_source(source)
    require(type(seed) is int and 0 <= seed < 2**32, "crossover_seed")
    source_hash = canonical_digest(source)
    participants = sorted(
        source["participants"],
        key=lambda row: canonical_digest([PROTOCOL, seed, row["id"]]),
    )
    assignments = []
    for index, participant in enumerate(participants):
        offset = int(canonical_digest([PROTOCOL, seed, "first-condition"]), 16) % 2
        conditions = CONDITIONS if (index + offset) % 2 == 0 else tuple(reversed(CONDITIONS))
        tasks = sorted(participant["tasks"], key=lambda task: canonical_digest(
            [PROTOCOL, seed, participant["id"], task["id"], task["snapshot_sha256"]]))
        for period, (condition, task) in enumerate(zip(conditions, tasks), start=1):
            assignment = {"participant_id": participant["id"], "period": period,
                          "condition": condition, "task_id": task["id"],
                          "snapshot_sha256": task["snapshot_sha256"]}
            assignment["assignment_id"] = canonical_digest([PROTOCOL, seed, source_hash, assignment])
            assignments.append(assignment)
    plan = {"version": 1, "protocol_id": PROTOCOL, "seed": seed, "source": source,
            "assignments": assignments}
    return dict(plan, plan_sha256=canonical_digest(plan))


def validate_plan(plan):
    keys(plan, ("version", "protocol_id", "seed", "source", "assignments", "plan_sha256"),
         "crossover_plan_keys")
    expected = make_plan(plan["source"], plan["seed"])
    require(canonical_digest(plan) == canonical_digest(expected), "crossover_plan_mismatch")
    return plan


def validate_outcomes(plan, outcomes):
    keys(outcomes, ("version", "plan_sha256", "observations"), "crossover_outcome_keys")
    require(type(outcomes["version"]) is int and outcomes["version"] == 1, "crossover_version")
    require(outcomes["plan_sha256"] == plan["plan_sha256"], "crossover_outcome_plan")
    observations = outcomes["observations"]
    require(type(observations) is list and len(observations) <= len(plan["assignments"]),
            "crossover_observation_count")
    assignment_ids = {row["assignment_id"] for row in plan["assignments"]}
    by = {}
    for row in observations:
        keys(row, ("assignment_id", "status", *MEASUREMENTS), "crossover_observation_keys")
        require(type(row["assignment_id"]) is str and row["assignment_id"] in assignment_ids
                and row["assignment_id"] not in by, "crossover_assignment_id")
        require(row["status"] in ("completed", "incomplete", "missing"), "crossover_status")
        if row["status"] == "missing":
            require(all(row[key] is None for key in MEASUREMENTS), "crossover_missing_measurements")
        else:
            for key in ("selection_seconds", "rework_seconds"):
                require(num(row[key]) and 0 <= row[key] <= 86400, "crossover_seconds")
            for key in ("edit_turns", "quality_failures"):
                require(type(row[key]) is int and 0 <= row[key] <= 1000, "crossover_count")
            require(row["status"] != "completed" or
                    row["selection_seconds"] + row["rework_seconds"] >= 0.001,
                    "crossover_completed_time")
        by[row["assignment_id"]] = row
    return by


def analyze(plan, outcomes):
    """Report every assignment, including absent and explicitly missing observations."""
    validate_plan(plan)
    by = validate_outcomes(plan, outcomes)
    conditions = {
        name: {"assigned": 0, "completed": 0, "incomplete": 0, "missing": 0,
               "observed": 0, "quality_failures": 0, "attempts_with_quality_failure": 0}
        for name in CONDITIONS
    }
    per_participant = {}
    for assignment in plan["assignments"]:
        condition = assignment["condition"]
        aggregate = conditions[condition]
        aggregate["assigned"] += 1
        observation = by.get(assignment["assignment_id"])
        status = observation["status"] if observation else "missing"
        aggregate[status] += 1
        value = dict(assignment, status=status, total_seconds=None,
                     selection_seconds=None, rework_seconds=None, edit_turns=None,
                     quality_failures=None)
        if status != "missing":
            value.update({key: observation[key] for key in MEASUREMENTS})
            value["total_seconds"] = observation["selection_seconds"] + observation["rework_seconds"]
            aggregate["observed"] += 1
            aggregate["quality_failures"] += observation["quality_failures"]
            aggregate["attempts_with_quality_failure"] += observation["quality_failures"] > 0
        per_participant.setdefault(assignment["participant_id"], {})[condition] = value

    participants = []
    savings = []
    for participant_id, pair in sorted(per_participant.items()):
        complete = all(pair[name]["status"] == "completed" for name in CONDITIONS)
        reduction = None
        if complete:
            ordinary_time = pair["ordinary"]["total_seconds"]
            reduction = (ordinary_time - pair["personalized"]["total_seconds"]) / ordinary_time
            savings.append(reduction)
        participants.append({"participant_id": participant_id, "conditions": pair,
                             "paired_completed": complete, "time_reduction_fraction": reduction})

    total_participants = len(participants)
    all_observed = all(row["missing"] == 0 for row in conditions.values())
    all_completed = len(savings) == total_participants
    failure_increase = (conditions["personalized"]["quality_failures"] >
                        conditions["ordinary"]["quality_failures"]) if all_observed else None
    median_reduction = median(savings) if savings else None
    eligible = all_completed and total_participants >= 5
    return {
        "version": 1, "protocol_id": PROTOCOL, "plan_sha256": plan["plan_sha256"],
        "evidence_kind": plan["source"]["evidence_kind"],
        "consent_asserted": plan["source"]["consent_asserted"],
        "human_authorship_consent_and_procedure_verified": False,
        "participants": total_participants, "completed_pairs": len(savings),
        "incomplete_or_missing_pairs": total_participants - len(savings),
        "conditions": conditions, "per_participant": participants,
        "median_time_reduction_fraction": median_reduction,
        "quality_failures_increased": failure_increase,
        "numerical_target_assessable": eligible,
        "numerical_workflow_target_met": (
            median_reduction >= 0.2 - 1e-12 and failure_increase is False) if eligible else None,
        "limitations": [
            "Time reductions describe participants with two completed tasks.",
            "Missing and incomplete assignments prevent a favorable target assessment.",
            "Task matching, freshness, consent, timing and human authorship require external verification.",
            "The report provides descriptive pilot measurements without a population inference.",
        ],
    }


def register_commands(subparsers):
    for name in ("crossover-plan", "crossover-report"):
        command = subparsers.add_parser(name)
        command.add_argument("--out", required=True)
        if name == "crossover-plan":
            command.add_argument("--source", required=True)
            command.add_argument("--seed", required=True, type=int)
        else:
            command.add_argument("--plan", required=True)
            command.add_argument("--outcomes", required=True)


def run_command(args):
    if args.cmd == "crossover-plan":
        result = make_plan(load(args.source), args.seed)
    else:
        require(args.cmd == "crossover-report", "crossover_command")
        result = analyze(load(args.plan), load(args.outcomes))
    write_exclusive(args.out, result, max_bytes=MAX_JSON)
    return {"written": True, "message": "Local crossover output written. Treat it as private."}
