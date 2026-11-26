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

`compare` requires an interactive terminal, consent and a session limit of 1–30 comparisons. It prints labeled A/B alternatives, randomizes side order and accepts A/B/tie/skip/q. Reasons are optional and bounded. An EOF ends the session or leaves the reason empty. A concurrent store mutation rejects an old comparison and asks the owner to retry. Every recorded choice includes task, candidate snapshot hashes, original display order, timestamps, explicit consent and source `owner-terminal`. Corrections retain the original time and increment a correction count while replacing the previous reason and label. Tie and skip pairs stay recorded and are excluded from learning and future pair requests.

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

## P3 local extraction
Create `RubricExtractor` interface taking candidate content and public rubric, returning versioned numeric vector. Implement deterministic writing features and anchored rubric first; optional local model server via explicitly approved loopback endpoint with no cloud fallback, no tool access, bounded input and strict JSON. Local model/endpoint must actually be local (network restrictions where possible). Treat candidate text as untrusted data. Pin prompt/model/version/settings and cache locally only. Do not use votes or gold outcomes as input to extractor. Evaluate repeatability and validity. Domain-specific hard quality checks belong to host, not taste score.

## P4–5
Freeze pilot plan and consent; use actual comparisons (not simulated labels) for claims. Compare best simple baselines. Implement release/adapter only after useful ranking and privacy gates. Keep runtime small and local. Document unsupported cases, cold start, drift, export privacy and no confidence guarantee. The TasteVector identity is owner-approved. License and publication require owner approval.

## Codex workflow reference

[OpenAI: Iterating Development Workflows with Codex (Aug 3, 2026)](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex) describes durable AGENTS.md, GOALS.md, PLANS.md, PROMPTS.md and phase-specific evidence. This repo follows an adapted lightweight version. `BOOTSTRAP.md` contains the initial prompt.
