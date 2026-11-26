# First owner session

Use a trusted local terminal from the TasteVector checkout with Python 3.11 or newer. This is a personal trial of the current writing rubric. It uses invented proposals from the existing material, with three teaching tasks and two separate unseen tasks. TasteVector stores your choices in a private temporary directory. Read the requirements before comparing the writing and keep any notes there too.

## Set up and observe cold-start abstention

Run this in Bash or Zsh. The snippet selects the concise, checklist and expanded versions already present in each chosen task. It keeps unseen candidates out of the teaching manifest and store.

```sh
umask 077
work=$(mktemp -d)
work=$(cd "$work" && pwd -P)
tv() { python3 -m tastevector.cli "$@"; }

python3 - "$work" <<'PY'
import json
from pathlib import Path
import sys

work = Path(sys.argv[1])
source = json.loads(Path("validation/pilot/materials.json").read_text())
tasks = {task["id"]: task for task in source["tasks"]}
for name, ids in (
    ("teach", ("pantry-labels", "library-cart", "garden-water")),
    ("unseen", ("meeting-captions", "bike-rack")),
):
    manifest = {
        "version": 1,
        "extractor_id": "writing-lexical-v1",
        "candidates": [
            dict(candidate, task_id=task_id)
            for task_id in ids
            for candidate in tasks[task_id]["candidates"][:3]
        ],
    }
    (work / f"{name}.json").write_text(json.dumps(manifest), encoding="utf-8")
PY

tv extract --manifest "$work/teach.json" --out "$work/teach-data.json"
tv extract --manifest "$work/unseen.json" --out "$work/unseen-data.json"
tv ingest --store "$work/store" --data "$work/teach-data.json" --manifest "$work/teach.json"
tv rebuild --store "$work/store"
tv rank --store "$work/store" --data "$work/teach-data.json" --task pantry-labels --explain
```

The fresh profile returns `insufficient_feedback` and a null `preferred_id`. It can still show a score ordering. Treat that ordering as a diagnostic when `abstain` is true.

## Teach up to nine choices

For each pair, choose the version you would actually use. Choose `tie` if either is equally suitable or `skip` if you cannot judge. Press Enter to leave the optional reason blank. The displayed sides can change between comparisons.

```sh
printf '%s\n' 'Pantry: label the next 12 deliveries and handle unreadable dates.'
tv compare --store "$work/store" --manifest "$work/teach.json" --task pantry-labels --limit 3 --consent

printf '%s\n' 'Reading room: try a returns cart for 3 shifts, keep the walkway clear, and state when to move the cart back.'
tv compare --store "$work/store" --manifest "$work/teach.json" --task library-cart --limit 3 --consent

printf '%s\n' 'Garden club: check 6 beds in the morning, keep a paper log, and handle already-wet beds.'
tv compare --store "$work/store" --manifest "$work/teach.json" --task garden-water --limit 3 --consent

tv inspect --store "$work/store"
tv rebuild --store "$work/store"
```

The support check requires at least eight decisive choices across three tasks. Keep genuine ties and skips even if they leave the profile below that threshold.

## Rank work you have never taught

Read the meeting-caption drafts and choose one privately before seeing the scores.

```sh
python3 - "$work/unseen.json" <<'PY'
import json
from pathlib import Path
import sys

source = json.loads(Path(sys.argv[1]).read_text())
print("Trial live captions for 2 meetings. Assign a visibility checker and say what to do if captions disappear.")
for item in source["candidates"]:
    if item["task_id"] == "meeting-captions":
        print(f'\n{item["id"]}\n{item["text"]}')
PY

tv rank --store "$work/store" --data "$work/unseen-data.json" --task meeting-captions --explain
tv rank --store "$work/store" --data "$work/unseen-data.json" --task bike-rack --explain
```

Compare `preferred_id` with your independent choice. If the model abstains, check `reason`. The bike-rack checklist has feature values outside the teaching candidates’ ranges. Once there is enough feedback, ranking that task should abstain with `outside_training_range`. The meeting-caption task may still abstain if the decisive examples leave gaps in the observed ranges or the top two scores are close.

In `explanation.contributions`, a positive value moves the highest-scored draft ahead of the runner-up on that feature. Ask yourself whether the important difference was presentation, substance, or whether a draft actually met the task requirements. Judge requirements yourself before using the ranking. The score describes learned preferences over four measured writing features.

## Correct and rebuild

Inspect the saved records. Copy the exact `a` and `b` IDs for a pair you want to revise. The `choice` in a correction refers to these IDs in command order. For example, `--choice b` selects `b_id`. If you want to try a temporary correction, note the original choice privately and restore it afterward.

```sh
tv inspect --store "$work/store" --feedback
printf '%s\n' 'Enter the two saved candidate IDs and the new choice, separated by spaces.'
read -r a_id b_id revised_choice
tv correct --store "$work/store" --a "$a_id" --b "$b_id" --choice "$revised_choice"
if tv rank --store "$work/store" --data "$work/unseen-data.json" --task meeting-captions --explain; then
    printf '%s\n' 'Unexpected result: the rank command accepted the stale profile.'
fi
tv rebuild --store "$work/store"
tv rank --store "$work/store" --data "$work/unseen-data.json" --task meeting-captions --explain
```

Enter the two candidate IDs and `a`, `b`, `tie`, or `skip` on the line read by `read`. The first rank after the correction should report `profile_rebuild_required`. After rebuilding, check the new result and whether the change matches what you meant to teach.

## End the session

Decide whether the recommendation or abstention helped you choose. If you disagreed, note whether the explanation captured why. Keep a private note of the effort to give nine comparisons and whether the workflow would save you time on another comparable task. These observations are for your own decision about what to investigate next.

```sh
tv forget --store "$work/store" --all --confirm
```

The command removes managed state. You can remove the temporary directory after reviewing any notes you kept. Manage terminal scrollback and any copies separately. [Storage and teaching commands](../../docs/IMPLEMENTATION.md#p2-local-teaching)
