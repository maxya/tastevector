# TasteVector

**Teach your AI what you like once.** Experimental local personal preference evaluator for ranking candidates produced by any agent. Learn from explicit comparisons, own your data, and abstain when the evidence is weak. The model is a tiny regularized feature-based pairwise learner, not a trained foundation model or validated real-world taste predictor.

Repository https://github.com/maxya/tastevector. Python package and CLI executable `tastevector`.

## Quick start (no API key or model download)

```sh
make test
make demo
```

Or `python3 -m unittest discover -s tests -v` and `python3 scripts/demo.py`. Python 3.11+, no runtime dependencies. The demo uses invented numeric features and scripted comparisons; opposite synthetic profiles rank the same unseen alternatives differently. It also shows next-pair selection and grouped evaluation. The synthetic benchmark is deliberately simple and is not evidence of real-user accuracy. For interactive feedback collection, use the local teaching commands in [the implementation guide](docs/IMPLEMENTATION.md#p2-local-teaching). To extract features from the three bundled synthetic proposals, run the following from the checkout with a fresh destination. The extracted dataset can be used with the teaching commands.

```sh
python3 -m tastevector.cli extract --manifest examples/writing.json --out /tmp/tastevector-synthetic-writing.json
```

[Writing rubric and independent rating procedure](docs/WRITING-RUBRIC.md). Scores/profile data are private; do not run real data through a cloud-connected agent.

The CLI is available through `python3 -m tastevector.cli --help`, or `tastevector --help` after an optional package install.

## Continue with Codex
Read [RESUME.md](RESUME.md), [AGENTS.md](AGENTS.md), [GOALS.md](GOALS.md), [PLANS.md](PLANS.md), and [PROMPTS.md](PROMPTS.md). The docs folder includes full MVP requirements, architecture, security, evaluation, research and implementation guide. See PLANS.md and RESUME.md for the next phase. The owner approved the TasteVector identity. License approval remains pending before publication.
