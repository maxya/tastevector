# TasteVector

Rank technical-writing alternatives using a preference profile you teach through local comparisons. TasteVector can show the writing features that contributed to a ranking and abstain when it has too little evidence to recommend a proposal.

## Two preferences, one set of proposals

From the source directory with Python 3.11 or newer:

```sh
make demo
```

The demo fits two profiles from invented feedback and gives both the same unseen alternatives.

| Synthetic comparison history | First-ranked proposal |
|---|---|
| Favors concise proposals | `brief` |
| Favors elaborate proposals | `elaborate` |

The example demonstrates the ranking mechanics. Human preference accuracy and time savings are still unmeasured. For installation, a comparison session, and cleanup, follow the [quick-start tutorial](validation/release/quickstart.md).

## What you can do

- Extract four interpretable writing features and compare two proposals for the same task in your terminal.
- Choose A or B, record a tie, or skip a pair. Inspect, correct, or delete feedback and rebuild the profile.
- Rank another task within the same rubric. Review relative scores, abstention reasons, and optional feature contributions.
- Move a private profile through explicit local export and import. Follow the [teaching guide](docs/IMPLEMENTATION.md) for formats and commands.

The writing extractor uses a deterministic English-language rubric. TasteVector learns which measured characteristics you tend to prefer. Verify task requirements and quality independently. [Writing rubric](docs/WRITING-RUBRIC.md)

## Install and run locally

TasteVector has no runtime dependencies beyond Python's standard library. Local installation and workflow checks have passed on Linux x86-64. macOS verification and the hosted release checks are pending. [Installation and verified platforms](docs/RELEASE.md)

The CLI runs offline. Candidate IDs, feedback and learned weights can reveal preferences. Use a trusted terminal and store the files outside Git and shared folders. Deleting managed state leaves detached exports and backups under your control. [Privacy model](docs/SECURITY.md)

## Project status

Experimental release candidate at [maxya/tastevector](https://github.com/maxya/tastevector). Independent human validation, name clearance and owner publication approval are pending. Build evidence and current gates are in the [handoff](RESUME.md) and [roadmap](PLANS.md).

## License

TasteVector is licensed under the [MIT License](LICENSE).
