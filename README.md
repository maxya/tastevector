# TasteVector

**Teach your AI what you like once.** Experimental local personal preference evaluator for ranking candidates produced by any agent. Learn from explicit comparisons, own your data, and abstain when the evidence is weak. The model is a tiny regularized feature-based pairwise learner, not a trained foundation model or validated real-world taste predictor.

Repository https://github.com/maxya/tastevector. Python package and CLI executable `tastevector`.

## Try the synthetic demo

From the project directory on Linux or macOS with Python 3.11 or newer:

```sh
make test
make demo
python3 -m tastevector.cli --help
```

The demo trains two opposing profiles from invented comparisons. One ranks the brief proposal first and one prefers the elaborate proposal. It also prints a next comparison and a grouped evaluation. The results demonstrate the mechanics on synthetic data. Participant accuracy and time savings are still unmeasured.

## Teach a local writing profile

In a trusted terminal, these commands start a session using three invented technical proposals. The temporary directory holds the numeric dataset and private teaching store. Run the commands from the checkout in the same shell.

```sh
work=$(mktemp -d)
work=$(cd "$work" && pwd -P)
python3 -m tastevector.cli extract --manifest examples/writing.json --out "$work/candidates.json"
python3 -m tastevector.cli ingest --store "$work/store" --data "$work/candidates.json" --manifest examples/writing.json
python3 -m tastevector.cli compare --store "$work/store" --task synthetic-cache-proposal --manifest examples/writing.json --consent
python3 -m tastevector.cli rebuild --store "$work/store"
python3 -m tastevector.cli rank --store "$work/store" --data "$work/candidates.json" --task synthetic-cache-proposal --explain
```

With feedback from just one task, ranking abstains with `insufficient_feedback`. Each score is a relative utility. A separate host or human must check whether a proposal meets its technical requirements. The session stores numeric features, content digests and explicit feedback. Input manifests, exports and backups remain under the owner's control. Use only synthetic inputs in cloud-connected agent sessions.

Install the local CLI and verify the distribution using the [release guide](docs/RELEASE.md). The [teaching guide](docs/IMPLEMENTATION.md) covers review, correction, deletion and profile interchange. See the [writing rubric](docs/WRITING-RUBRIC.md) for feature anchors and the [evaluation protocol](docs/EVALUATION.md) for pilot requirements.

## Continue with Codex
Read [RESUME.md](RESUME.md), [AGENTS.md](AGENTS.md), [GOALS.md](GOALS.md), [PLANS.md](PLANS.md), and [PROMPTS.md](PROMPTS.md). The docs folder includes full MVP requirements, architecture, security, evaluation, research and implementation guide. See PLANS.md and RESUME.md for the next phase. The owner approved the TasteVector identity. License approval remains pending before publication.
