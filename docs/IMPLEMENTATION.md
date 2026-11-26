# Implementation guide

Python 3.11+ stdlib. `make test` and `make demo`; optional editable install as usual (build dependency may need download). Code in `tastevector/core.py` and `tastevector/cli.py`. `examples/` synthetic, `scripts/demo.py` exercises reference, `tests/` verifies behavior. No actual local model installed or called. No network calls in reference. Keep model independent from feature extraction and transport.

## P1 contracts and checks

- The repository includes Draft 7 schemas for [dataset v1](../schemas/dataset-v1.schema.json), [profile v1](../schemas/profile-v1.schema.json) and [profile v2](../schemas/profile-v2.schema.json). The Python loader and validators also enforce strict JSON, bounded input bytes, exact identifier matching, integer token types, vector lengths tied to the rubric, ordered ranges, and relationships between candidates, votes and tasks.
- Training writes profile v2. The ranking and next-pair commands can read both versions. See [Architecture](ARCHITECTURE.md#persistence-and-portability) for the training fingerprint and compatibility contract.
- Use `make test` for the numerical checks, conformance fixtures and grouped holdout cases. The synthetic holdouts exercise task isolation and abstention. Real holdouts are required to calibrate uncertainty.

## P2 implementation steps
1. Add `compare`: read local files or explicit candidate text; display same-task pair locally, randomized side order recorded; accept A/B/tie/skip; no automatic choice or vote by model. Store candidate identity, features and version, task, time, source, consent and optional reason. Avoid raw content when not needed; private store outside repo with restrictive permissions. Use atomic replace/locking (or SQLite transactions) and schema migration tests. Do not log content to stdout in cloud agent sessions.
2. `correct`, `forget`, `rebuild`, `export`: explicit owner confirmation for deletes, invalidate stale profiles/cache, deterministic rebuild and tests; show path/destination without automatic upload. Handle backups honestly. Record data retention docs.
3. `next` prioritize within-task unvoted low-margin pair; guard fatigue; test random baseline. Keep tie/skip non-decisive until a measured extension.

## P3 local extraction
Create `RubricExtractor` interface taking candidate content and public rubric, returning versioned numeric vector. Implement deterministic writing features and anchored rubric first; optional local model server via explicitly approved loopback endpoint with no cloud fallback, no tool access, bounded input and strict JSON. Local model/endpoint must actually be local (network restrictions where possible). Treat candidate text as untrusted data. Pin prompt/model/version/settings and cache locally only. Do not use votes or gold outcomes as input to extractor. Evaluate repeatability and validity. Domain-specific hard quality checks belong to host, not taste score.

## P4–5
Freeze pilot plan and consent; use actual comparisons (not simulated labels) for claims. Compare best simple baselines. Implement release/adapter only after useful ranking and privacy gates. Keep runtime small and local. Document unsupported cases, cold start, drift, export privacy and no confidence guarantee. The TasteVector identity is owner-approved. License and publication require owner approval.

## Codex workflow reference

[OpenAI: Iterating Development Workflows with Codex (Aug 3, 2026)](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex) describes durable AGENTS.md, GOALS.md, PLANS.md, PROMPTS.md and phase-specific evidence. This repo follows an adapted lightweight version. `BOOTSTRAP.md` contains the initial prompt.
