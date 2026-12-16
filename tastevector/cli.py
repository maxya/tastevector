"""TasteVector's offline command line interface."""
import argparse
import getpass
import json
from itertools import zip_longest
import shutil
import sys
import textwrap
import warnings

from . import __version__, crossover, pilot
from .core import MAX_JSON, Invalid, evaluate, load, next_pair, rank, require, train
from .lifecycle import Store, import_profile, write_exclusive
from .extractor import assess_agreement, extract_manifest, ratings_template, validate_source


COMMAND_HELP = {
    "train": "train a private profile from dataset-v1 comparisons",
    "rank": "rank one task using a profile or rebuilt private store",
    "next": "request an unvoted same-task comparison",
    "evaluate": "evaluate leave-one-task-out preference accuracy",
    "ingest": "register immutable unvoted candidate snapshots",
    "compare": "teach explicit choices in the local terminal",
    "inspect": "inspect private-store progress or explicit feedback",
    "correct": "replace one recorded choice and invalidate its profile",
    "forget": "delete a comparison or all state with confirmation",
    "rebuild": "retrain the managed profile from retained feedback",
    "export": "write an explicit private profile, dataset or feedback snapshot",
    "extract": "measure writing with the frozen local rubric",
    "assess-extractor": "compare independently supplied rubric ratings",
    "rubric-template": "prepare blank ratings bound to frozen writing",
    "pilot-freeze": "freeze a participant's candidate universe and task split",
    "pilot-evaluate": "report matched held-out baselines and learning curves",
    "pilot-prompt-template": "prepare exact training contexts for an offline prompt baseline",
}


def parser():
    root = argparse.ArgumentParser(
        prog="tastevector", description="Offline writing preference learning and local pilot tools.")
    root.add_argument("--version", action="version", version="TasteVector " + __version__)
    commands = root.add_subparsers(dest="cmd", required=True)
    for name in ("train", "rank", "next", "evaluate"):
        command = commands.add_parser(name, help=COMMAND_HELP[name], description=COMMAND_HELP[name])
        command.add_argument("--data", required=name != "next")
        if name == "train":
            command.add_argument("--out", required=True)
        if name in ("rank", "next"):
            source = command.add_mutually_exclusive_group(required=True)
            source.add_argument("--profile")
            source.add_argument("--store")
            command.add_argument("--task", required=True)
            command.add_argument("--manifest", help="verify source text against numeric features")
        if name == "rank":
            command.add_argument("--explain", action="store_true",
                                 help="include weighted feature contributions against the runner-up")
    for name in ("ingest", "compare", "inspect", "correct", "forget", "rebuild", "export"):
        command = commands.add_parser(name, help=COMMAND_HELP[name], description=COMMAND_HELP[name])
        command.add_argument("--store", required=True,
                             help="absolute private directory outside the repository")
        if name == "ingest":
            command.add_argument("--data", required=True)
            command.add_argument("--manifest")
        if name == "compare":
            command.add_argument("--task", required=True)
            command.add_argument("--manifest")
            command.add_argument("--consent", action="store_true",
                                 help="consent to storing explicit choices and optional reasons")
            command.add_argument("--limit", type=int, default=5,
                                 help="maximum comparisons this session (1..30)")
        if name == "inspect":
            command.add_argument("--feedback", action="store_true",
                                 help="explicitly print private feedback records")
        if name in ("correct", "forget"):
            command.add_argument("--a", required=name == "correct")
            command.add_argument("--b", required=name == "correct")
        if name == "correct":
            command.add_argument("--choice", choices=("a", "b", "tie", "skip"), required=True)
            reason = command.add_mutually_exclusive_group()
            reason.add_argument("--reason", default="", help="optional reason, visible in shell history")
            reason.add_argument("--prompt-reason", action="store_true",
                                help="enter an optional reason privately in the local terminal")
        if name == "forget":
            command.add_argument("--all", action="store_true")
            command.add_argument("--confirm", action="store_true")
        if name == "export":
            command.add_argument("--kind", choices=("profile", "dataset", "feedback"), required=True)
            command.add_argument("--out", required=True)
            command.add_argument("--confirm", action="store_true")
    for name in ("extract", "assess-extractor", "rubric-template"):
        command = commands.add_parser(name, help=COMMAND_HELP[name], description=COMMAND_HELP[name])
        command.add_argument("--manifest", required=True)
        command.add_argument("--out", required=True)
        if name == "extract":
            command.add_argument("--scope", default="technical-writing")
        elif name == "assess-extractor":
            command.add_argument("--ratings", required=True)
        else:
            command.add_argument("--ratings-kind", choices=("synthetic", "human-independent"),
                                 default="human-independent")
    for name in ("pilot-freeze", "pilot-evaluate", "pilot-prompt-template"):
        command = commands.add_parser(name, help=COMMAND_HELP[name], description=COMMAND_HELP[name])
        command.add_argument("--data", required=True)
        command.add_argument("--out", required=True)
        if name == "pilot-freeze":
            command.add_argument("--seed", required=True, type=int)
            command.add_argument("--holdout-tasks", required=True, type=int)
            command.add_argument("--extractor-id", default="provided-v1")
            command.add_argument("--manifest")
            command.add_argument("--participant", required=True)
            command.add_argument("--evidence-kind", choices=("synthetic", "consented-pilot"), required=True)
            command.add_argument("--consent", action="store_true")
            command.add_argument("--preference", help="private versioned preference JSON file")
        else:
            command.add_argument("--freeze", required=True)
            command.add_argument("--manifest", help="include frozen writing in offline prompt context")
            if name == "pilot-evaluate":
                command.add_argument("--predictions")
    command = commands.add_parser("import-profile", help="validate and copy a private detached v1/v2 profile")
    command.add_argument("--profile", required=True, help="owner-only source profile file")
    command.add_argument("--out", required=True, help="exclusive owner-only output file")
    crossover.register_commands(commands)
    return root


def format_comparison(comparison, columns):
    """Place ASCII text in two columns when the terminal is wide enough."""
    blocks = []
    for label, candidate_id in zip(("A", "B"), comparison["order"]):
        text = comparison["texts"].get(
            candidate_id, "Precomputed candidate. Review its original writing before choosing.")
        blocks.append(f"{label} [{candidate_id}]\n{text}")
    if columns < 100 or any(not block.isascii() for block in blocks):
        return "\n\n".join(blocks)
    width = (min(columns, 240) - 3) // 2
    wrapped = []
    for block in blocks:
        lines = []
        for paragraph in block.expandtabs(4).split("\n"):
            lines.extend(textwrap.wrap(paragraph, width=width, replace_whitespace=False,
                                       break_on_hyphens=False) or [""])
        wrapped.append(lines)
    return "\n".join(f"{left:<{width}} | {right}".rstrip()
                     for left, right in zip_longest(*wrapped, fillvalue=""))


def hidden_reason(prompt, *, eof_is_empty=False):
    require(sys.stdin.isatty() and sys.stdout.isatty(), "reason_requires_local_terminal")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            return getpass.getpass(prompt)
    except getpass.GetPassWarning:
        raise Invalid("hidden_reason_unavailable") from None
    except EOFError:
        if eof_is_empty:
            return ""
        raise Invalid("reason_entry_cancelled") from None
    except KeyboardInterrupt:
        raise Invalid("reason_entry_cancelled") from None


def compare(store, args):
    require(args.consent, "explicit_consent_required")
    require(1 <= args.limit <= 30, "comparison_session_limit")
    require(sys.stdin.isatty() and sys.stdout.isatty(), "comparison_requires_local_terminal")
    text_manifest = load(args.manifest) if args.manifest else None
    saved = 0
    for _ in range(args.limit):
        comparison = store.comparison(args.task, text_manifest)
        if comparison is None:
            print("No unvoted pairs remain for this task.")
            break
        print("Choose the writing you prefer. Enter A, B, tie, skip, or q to finish.")
        columns = shutil.get_terminal_size(fallback=(80, 24)).columns
        print("\n" + format_comparison(comparison, columns))
        while True:
            try:
                choice = input("\nChoice: ").strip().lower()
            except EOFError:
                choice = "q"
            if choice in ("a", "b", "tie", "skip", "q"):
                break
            print("Enter A, B, tie, skip, or q.")
        if choice == "q":
            break
        reason = hidden_reason("Reason (optional): ", eof_is_empty=True)
        store.vote(comparison, choice, reason=reason, consent=True)
        saved += 1
        print("Choice saved. Managed profile requires rebuild.")
    return {"saved_comparisons": saved}


def lifecycle(args):
    store = Store(args.store)
    if args.cmd == "ingest":
        return store.ingest(load(args.data), load(args.manifest) if args.manifest else None)
    if args.cmd == "compare":
        return compare(store, args)
    if args.cmd == "inspect":
        return store.inspect(args.feedback)
    if args.cmd == "correct":
        reason = args.reason
        if args.prompt_reason:
            reason = hidden_reason("Reason (optional, hidden): ")
        return store.correct(args.a, args.b, args.choice, reason)
    if args.cmd == "forget":
        require(args.all != (args.a is not None or args.b is not None),
                "choose_all_or_comparison")
        return store.forget(args.a, args.b, args.confirm)
    if args.cmd == "rebuild":
        return store.rebuild()
    return store.export(args.out, args.kind, args.confirm)


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.cmd == "import-profile":
            print(json.dumps(import_profile(args.profile, args.out), indent=2, allow_nan=False))
            return 0
        if args.cmd in ("crossover-plan", "crossover-report"):
            print(json.dumps(crossover.run_command(args), indent=2, allow_nan=False))
            return 0
        if args.cmd in ("pilot-freeze", "pilot-evaluate", "pilot-prompt-template"):
            data = load(args.data)
            if args.cmd == "pilot-freeze":
                result = pilot.freeze(data, args.seed, args.holdout_tasks, args.extractor_id,
                                      load(args.manifest) if args.manifest else None,
                                      args.participant, args.evidence_kind, args.consent,
                                      load(args.preference) if args.preference else None)
            elif args.cmd == "pilot-prompt-template":
                result = pilot.prompt_template(pilot.load_document(args.freeze), data,
                                               load(args.manifest) if args.manifest else None)
            else:
                result = pilot.evaluate_pilot(pilot.load_document(args.freeze), data,
                                              pilot.load_document(args.predictions) if args.predictions else None,
                                              load(args.manifest) if args.manifest else None)
            write_exclusive(args.out, result, max_bytes=pilot.MAX_DOCUMENT)
            print("Local pilot output written. Treat it as private.")
            return 0
        if args.cmd in ("extract", "assess-extractor", "rubric-template"):
            source = load(args.manifest)
            if args.cmd == "extract":
                result = extract_manifest(source, args.scope)
            elif args.cmd == "rubric-template":
                result = ratings_template(source, args.ratings_kind)
            else:
                result = assess_agreement(source, load(args.ratings))
            write_exclusive(args.out, result, max_bytes=MAX_JSON)
            print("Local output written. Treat it as private.")
            return 0
        if args.cmd in ("ingest", "compare", "inspect", "correct", "forget", "rebuild", "export"):
            result = lifecycle(args)
        elif args.cmd == "train":
            data = load(args.data)
            validate_source(data)
            write_exclusive(args.out, train(data))
            print("Local profile written. Treat it as private.")
            return 0
        elif args.cmd == "evaluate":
            data = load(args.data)
            validate_source(data)
            result = evaluate(data)
        elif args.store:
            if args.cmd == "next":
                require(args.data is None and args.manifest is None,
                        "next_store_uses_registered_candidates")
            data = load(args.data) if args.data else None
            if data is not None:
                validate_source(data, load(args.manifest) if args.manifest else None)
            result = Store(args.store).predict(data, args.task, acquisition=args.cmd == "next",
                                                    explain=args.explain if args.cmd == "rank" else False)
        else:
            require(args.data is not None, "data_required")
            data = load(args.data)
            validate_source(data, load(args.manifest) if args.manifest else None)
            result = (rank(load(args.profile), data, args.task, explain=args.explain) if args.cmd == "rank" else
                      next_pair(load(args.profile), data, args.task))
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (Invalid, OSError, UnicodeError, TypeError, ValueError, OverflowError, RecursionError) as error:
        message = str(error) if isinstance(error, Invalid) else "local_input_or_io_error"
        print("Rejected: " + message, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
