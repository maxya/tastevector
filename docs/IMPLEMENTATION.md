# Implementation guide

Python 3.11+ stdlib. `make test` and `make demo`; optional editable install as usual (build dependency may need download). Code in `tastevector/core.py` and `tastevector/cli.py`. `examples/` synthetic, `scripts/demo.py` exercises reference, `tests/` verifies behavior. No actual local model installed or called. No network calls in reference. Keep model independent from feature extraction and transport.

## P1 contracts and checks

- The repository includes Draft 7 schemas for [dataset v1](../schemas/dataset-v1.schema.json), [profile v1](../schemas/profile-v1.schema.json) and [profile v2](../schemas/profile-v2.schema.json). The Python loader and validators also enforce strict JSON, bounded input bytes, exact identifier matching, integer token types, vector lengths tied to the rubric, ordered ranges, and relationships between candidates, votes and tasks.
- Training writes profile v2. The ranking and next-pair commands can read both versions. See [Architecture](ARCHITECTURE.md#persistence-and-portability) for the training fingerprint and compatibility contract.
- Use `make test` for the numerical checks, conformance fixtures and grouped holdout cases. The synthetic holdouts exercise task isolation and abstention. Real holdouts are required to calibrate uncertainty.

## P2 local teaching

The local state format is version 1. `ingest` accepts a validated dataset v1 with an empty votes list, then merges immutable candidate snapshots. Existing candidate IDs must retain their task, features, extractor ID and text hash. Scope, ordered features, rubric and extractor ID stay fixed within a store. Unsupported state versions are rejected without rewriting data.

Choose an absolute store directory outside every Git checkout. Its immediate parent must exist. TasteVector creates the store with mode 0700 and state and lock files with mode 0600. Existing store paths, files and permissions are checked. All cooperating readers and writers use an advisory lock. Changes write and fsync a temporary state, atomically replace the state, then fsync the directory. Abandoned temporary states are removed under the lock on the next operation.

```sh
python3 -m tastevector.cli ingest --store /absolute/private-parent/writing --data candidates.json --manifest texts.json
python3 -m tastevector.cli compare --store /absolute/private-parent/writing --task task-1 --manifest texts.json --consent --limit 5
python3 -m tastevector.cli inspect --store /absolute/private-parent/writing
python3 -m tastevector.cli inspect --store /absolute/private-parent/writing --feedback
python3 -m tastevector.cli rebuild --store /absolute/private-parent/writing
python3 -m tastevector.cli rank --store /absolute/private-parent/writing --data unseen.json --task unseen-task
python3 -m tastevector.cli next --store /absolute/private-parent/writing --task task-1
python3 -m tastevector.cli correct --store /absolute/private-parent/writing --a candidate-1 --b candidate-2 --choice b --reason 'Updated choice'
python3 -m tastevector.cli forget --store /absolute/private-parent/writing --a candidate-1 --b candidate-2 --confirm
python3 -m tastevector.cli export --store /absolute/private-parent/writing --kind profile --out /absolute/private-parent/profile.json --confirm
python3 -m tastevector.cli forget --store /absolute/private-parent/writing --all --confirm
```

`compare` requires an interactive terminal, consent and a session limit of 1–30 comparisons. It prints labeled A/B alternatives, randomizes side order and accepts A/B/tie/skip/q. Terminals at least 100 columns wide show ASCII text in wrapped side-by-side columns. Narrow terminals and text with non-ASCII display widths use labeled stacked alternatives. Reasons are optional, bounded and entered with terminal echo disabled. If the terminal cannot hide the reason or you press Ctrl-C at that prompt, the current comparison remains unsaved. An EOF ends the session or leaves the reason empty. A concurrent store mutation rejects an old comparison and asks the owner to retry. Every recorded choice includes task, candidate snapshot hashes, original display order, timestamps, explicit consent and source `owner-terminal`. Corrections retain the original time and increment a correction count while replacing the previous reason and label. Tie and skip pairs stay recorded and are excluded from learning and future pair requests.

An optional text manifest has the following shape. Every candidate in an ingested dataset must appear once. A comparison manifest may cover a single previously ingested task. Text is bounded to 20,000 characters per candidate and control characters that could change terminal behavior are rejected.

```json
{
  "version": 1,
  "extractor_id": "provided-v1",
  "candidates": [
    {"id": "candidate-1", "task_id": "task-1", "text": "Synthetic proposal one."},
    {"id": "candidate-2", "task_id": "task-1", "text": "Synthetic proposal two."}
  ]
}
```

The store retains text hashes and numeric features. The text manifest stays at its explicit local source and is verified before display. Numeric-only candidates can be taught after manually reviewing their original writing. Supplying new display text for an unregistered snapshot is rejected. Snapshot hashes use the canonical SHA-256 JSON encoding documented for profile v2. Profile and feedback exports are private, exclusive destination writes with mode 0600 and explicit confirmation. Existing destinations are preserved. Dataset exports use compact JSON and must fit the dataset loader’s 2 MiB limit. A larger accumulated dataset is rejected before creating the destination with `export_dataset_size_limit`.

All candidate and feedback mutations atomically clear the managed profile. `rank --store`, `next --store` and profile export require `rebuild` afterward. Rebuild is deterministic for the same retained dataset. `forget --all --confirm` removes the state, including candidates, text hashes, reasons and the managed profile. It leaves an empty directory and lock file. A new store generation rejects comparisons issued before a complete deletion.

Exports are independent owner-managed snapshots. The owner must remove old exports, original manifests, terminal history, filesystem snapshots and backups after correction or deletion. Automatic invalidation covers the profile embedded in the store. Filesystem deletion does not provide secure erasure. Use synthetic fixtures in agent sessions and hosted CI. Run real comparisons in an isolated local terminal after the privacy gate.

## P3 deterministic writing extraction

`extract` accepts manifest v1 with extractor ID `writing-lexical-v1`, producing dataset v1 with rubric `technical-writing-lexical-v1` and the ordered features `brevity`, `marked_structure`, `numeric_detail`, `sentence_length`. The [writing rubric](WRITING-RUBRIC.md) defines the formulas, anchors, intended use and human agreement procedure. The stdlib `RubricExtractor` protocol supports a single implemented `WritingExtractor`.

```sh
python3 -m tastevector.cli extract --manifest examples/writing.json --out /absolute/private-parent/features.json
python3 -m tastevector.cli ingest --store /absolute/private-parent/writing --data /absolute/private-parent/features.json --manifest examples/writing.json
python3 -m tastevector.cli compare --store /absolute/private-parent/writing --task synthetic-cache-proposal --manifest examples/writing.json --consent
python3 -m tastevector.cli rebuild --store /absolute/private-parent/writing
python3 -m tastevector.cli rank --store /absolute/private-parent/writing --data /absolute/private-parent/features.json --manifest examples/writing.json --task synthetic-cache-proposal
```

Each candidate is measured independently, using its text and frozen rubric. Extraction performs no network, model, tool or cache operations. Empty, numeric-only, oversized or terminal-control text is rejected. The fixed tokenizer requires at least one ASCII word containing a letter. Bounds and limitations are documented with the rubric. The three bundled proposals are invented and support a cold-start workflow demonstration.

Ingestion under the reserved writing rubric requires the original manifest and recomputes its features. It rejects mismatched rubric, extractor, feature order or vectors before creating the store. Ranking accepts portable numeric datasets. When `--manifest` is supplied to `rank`, it verifies source vectors. `next --store` uses registered candidates and rejects extra data or manifest arguments. Original `train`, `rank`, `next` and `evaluate` commands retain their numeric contracts.

Extraction, ratings templates and assessment reports are written exclusively to owner-only files. Output contains a generic success message. Existing destinations are preserved, and dataset-sized output is checked before file creation.

```sh
python3 -m tastevector.cli rubric-template --manifest examples/writing.json --out /absolute/private-parent/ratings.json
python3 -m tastevector.cli assess-extractor --manifest examples/writing.json --ratings /absolute/private-parent/ratings.json --out /absolute/private-parent/agreement.json
python3 -m tastevector.cli assess-extractor --manifest examples/writing.json --ratings examples/writing-ratings-synthetic.json --out /absolute/private-parent/synthetic-agreement.json
```

The ratings template binds the exact manifest digest and randomizes its candidate order while leaving all scores null. A rater reads the frozen candidate texts and public anchors independently, fills one complete score vector for each rated candidate, and leaves skipped candidates null. The assessor rejects ratings for changed content, unknown IDs, duplicate IDs, unsupported versions and invalid score vectors. It reports candidate and rating denominators, missing ratings, per-feature absolute error and the fraction within 0.1. The report retains the supplied ratings kind and states that authorship and independence are unverified. Bundled ratings are explicitly synthetic. Human agreement and practical feature validity remain external acceptance gates.

## P4 pilot

The [pilot CLI guide](PILOT-CLI.md) describes the frozen task split, replay budgets and baseline prediction files. The [crossover guide](CROSSOVER.md) covers randomized fresh-task assignments and paired analysis. Follow the [evaluation protocol](EVALUATION.md) for consent, separate hard-quality checks, labeling and interpretation. Operator-supplied assertions cannot establish consent, authorship or independence. The project has no participant results.

## P5 profile interchange and ranking explanations

`import-profile` accepts an explicit existing profile v1 or v2 file and copies it to an exclusive private destination. The source must be owned by the current user, a regular file with mode 0600 and one hard link. Symlinks are rejected. Strict JSON parsing and whole-profile validation check the version, exact keys, scope/rubric identifiers, ordered feature names, numeric bounds, ranges, counts and v2 algorithm/provenance fields before creating output. The destination has mode 0600. Existing destinations are preserved. The profile's version and data are retained.

```sh
python3 -m tastevector.cli export --store /absolute/private-parent/writing --kind profile --out /absolute/private-parent/exported-profile.json --confirm
python3 -m tastevector.cli import-profile --profile /absolute/private-parent/exported-profile.json --out /absolute/private-parent/imported-profile.json
python3 -m tastevector.cli rank --profile /absolute/private-parent/imported-profile.json --data unseen.json --task unseen-task
python3 -m tastevector.cli rank --profile /absolute/private-parent/imported-profile.json --data unseen.json --task unseen-task --explain
python3 -m tastevector.cli --version
```

Imported profiles are detached owner-managed snapshots. Import creates a separate profile file, and managed stores continue to require rebuilding from their own retained feedback. Corrections and deletion invalidate the managed profile. Remove detached copies and backups explicitly when they become stale. V2 input digests describe the original training data and provide no proof of authorship, consent or current feedback ownership.

`rank --explain` adds an `explanation` object while the default JSON contract stays stable. It compares the two highest-scored candidates and reports each ordered feature's weight, values and signed contribution `weight * (top_value - runner_up_value)`. Their sum matches the score difference within floating-point rounding. The explanation repeats the actual abstention state, reason and preferred ID. An abstained result retains a null preferred ID. A single candidate has no runner-up, no score difference and an empty contribution list. Associations describe the learned numeric model, and the owner makes the final choice.

Library callers can use `validate_portable_profile(profile)` from `tastevector.core` for standalone validation, `rank(profile, data, task, explain=True)` for contributions, and `import_profile(source, destination)` from `tastevector.lifecycle` for checked private copying. `Store.predict(data, task, explain=True)` provides the same explanation from a rebuilt managed profile. Ranking still validates matching scope, rubric and feature order, and retains the established scoring and abstention thresholds.

For correction reasons, `--prompt-reason` reads an optional hidden reason from the local terminal. It requires an interactive terminal and leaves feedback untouched if input is cancelled or the terminal cannot disable echo. Existing `--reason` remains available for scripted synthetic work and is visible in command history and process arguments. The two options are mutually exclusive.

```sh
python3 -m tastevector.cli correct --store /absolute/private-parent/writing --a candidate-1 --b candidate-2 --choice b --prompt-reason
```

Each subcommand's `--help` describes its operation and options. `--version` reports the installed package version.

## P5 release gates

The TasteVector identity is owner-approved. The owner selected the [MIT License](../LICENSE). Publication requires separate owner approval. A public release also requires platform checks and pilot evidence.

## Codex workflow reference

[OpenAI: Iterating Development Workflows with Codex (Aug 3, 2026)](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex) describes durable project instructions and phase-specific evidence. This repository uses [AGENTS.md](../AGENTS.md) for project instructions, [GOALS.md](../GOALS.md) for outcomes, and [PLANS.md](../PLANS.md) for phase gates.
