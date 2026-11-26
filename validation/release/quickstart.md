# Try TasteVector with invented proposals

TasteVector ranks alternatives for one writing task using preferences you teach it. This walkthrough uses bundled synthetic material and takes place in a local terminal.

## Install the local wheel

From the TasteVector source directory, create a Python 3.11+ virtual environment and install the reviewed wheel. Substitute its actual local path if you stored it outside `dist/`. The wheel has no runtime dependencies.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps dist/tastevector-0.0.1-py3-none-any.whl
.venv/bin/tastevector --version
```

If you have only the source checkout, run `python3 -m tastevector.cli --help` from its root or build a checked wheel with already provisioned build tools. See [local installation and packaging](../../docs/RELEASE.md).

## See the same candidates ranked two ways

```sh
make demo
```

The demo trains two profiles from invented comparison histories and ranks the same unseen task for both. One history favors brevity and selects `brief`. The other favors elaboration and selects `elaborate`. The command also demonstrates next-pair selection and grouped evaluation. Its intentionally simple fixtures demonstrate ranking behavior. Their results provide no evidence of how accurately TasteVector will learn a person's preferences.

## Teach one task

Use a trusted local terminal. The next commands extract four writing features from three invented cache proposals, register their snapshots, and let you choose between them. The temporary directory path is resolved so it works with the private store's canonical-path requirement.

```sh
work=$(mktemp -d)
work=$(cd "$work" && pwd -P)
tv="$PWD/.venv/bin/tastevector"
"$tv" extract --manifest examples/writing.json --out "$work/candidates.json"
"$tv" ingest --store "$work/store" --data "$work/candidates.json" --manifest examples/writing.json
"$tv" compare --store "$work/store" --task synthetic-cache-proposal --manifest examples/writing.json --consent --limit 3
"$tv" inspect --store "$work/store"
"$tv" rebuild --store "$work/store"
"$tv" rank --store "$work/store" --data "$work/candidates.json" --task synthetic-cache-proposal --explain
```

Choose `A`, `B`, `tie`, or `skip` for each pair. Type `q` to finish early. The optional reason can stay blank. One task gives too little evidence for a recommendation and yields `insufficient_feedback`. The explanation shows which features contributed to the order of the two highest-scored proposals. You make the final choice after checking whether a proposal satisfies the task.

## Inspect, correct, and delete

`inspect --feedback` prints private comparison details to your terminal. Use the recorded candidate IDs with `correct --a ID --b ID --choice a` to select the first named candidate, or select `b`, `tie`, or `skip`. Include `--store "$work/store"`. The next ranking requires a rebuild after a correction or deletion.

To remove the teaching records and managed profile after the exercise:

```sh
"$tv" forget --store "$work/store" --all --confirm
```

That command removes managed state. The temporary folder, extracted dataset, detached exports, original inputs, terminal history, and backups have independent lifecycles. See [the teaching guide](../../docs/IMPLEMENTATION.md) for individual deletion and portable profiles, and [the privacy model](../../docs/SECURITY.md) for operating boundaries.
