# TasteVector release candidate

Proposed release notes for owner review. The artifact version remains 0.0.1 pending a release decision.

TasteVector is an offline terminal tool for ranking alternatives for one technical-writing task. Teach a private profile through comparisons, then inspect an ordering and the weighted features that distinguish the leading alternatives. When the preference evidence is weak or the candidates are outside the profile's observed ranges, TasteVector abstains.

## Features

- Compare two proposals locally with randomized sides. Record a choice, tie, or skip. Review, correct, and delete feedback. Rebuild after changes.
- Extract four deterministic lexical features from versioned writing manifests. Use the blind rubric workflow to evaluate agreement with independent human ratings.
- Rank alternatives within a task and compatible rubric. Review relative scores and optional contributions against the runner-up.
- Export and import detached, owner-only v1 and v2 profile files. Review the content before sharing an export.
- Run frozen holdout, baseline, learning-curve and crossover analyses locally with supplied evidence.

## Limits and privacy

The writing rubric is designed for English technical proposals and uses simple lexical measurements. Relative utilities are uncalibrated. Check correctness, security and task requirements before relying on a preference ranking. The two-profile demo uses invented comparison histories. Human preference accuracy, learning effort and workflow benefit await participant evidence.

Candidate text and optional reasons may be sensitive. Profile weights, counts and ranges can reveal what an owner favored and how much feedback informed the model. Use a private terminal and filesystem. Keep stores and exports out of synchronization folders and repositories. A managed deletion removes state under TasteVector's control. Detached profiles, terminal transcripts, source manifests and snapshots require independent retention and deletion. Current CLI workflows run offline and include no telemetry. [Privacy model](../../docs/SECURITY.md)

## Platform evidence

| Platform | Intended version range | Observed evidence | Outstanding |
|---|---|---|---|
| Linux x86-64 | CPython 3.11+ | At accepted checkpoint `3611cc1`, automated tests and demo passed on 3.11.18, 3.12.12, 3.13.17 and 3.14.10. V5 local verification updates are in the build log. | Hosted matrix run at the release commit. |
| macOS | CPython 3.11+ | Verification script and hosted jobs prepared. | Actual supported-version and architecture coverage, PTY behavior, demo timing, and packaging on macOS. |
| Other systems | Outside the initial platform scope | Unverified. | Separate assessment if added to scope. |

For an offline installation from a reviewed wheel, use `python -m pip install --no-index --no-deps /path/to/wheel.whl` from a fresh virtual environment. Source installation needs provisioned build tooling. [Installation and packaging](../../docs/RELEASE.md)

## Decisions and release checklist

On 2026-11-26, the canonical GitHub repository was listed and the exact TasteVector project name returned HTTP 404 on PyPI. Those observations were limited to that date. Name clearance still requires the review below.

- [x] Adopt the owner-approved [MIT License](../../LICENSE) and declare it in package metadata.
- [ ] Review provenance and third-party notices for code, documentation, samples and redistributed components in the final candidate.
- [ ] Decide intended distribution jurisdictions and goods or services. Check identical and confusingly similar names in applicable trademark and business registries, relevant software packages and repositories, and common-law uses. Record the date, databases, queries and results. Assign responsibility for resolving confusing matches and obtain owner clearance before release.
- [ ] Approve the participant privacy notice, retention and withdrawal procedures. Obtain opt-in before collection, then assess agreement against independently collected human rubric ratings.
- [ ] Review five or more consented participant outcomes, actual matched baselines, and crossover evidence against the predeclared goals. Document a release, revision, or stop decision. [Pilot targets](../../GOALS.md)
- [ ] Run the standalone macOS verifier on actual hardware and observe the authorized hosted matrix at the release commit. Record OS, architecture, Python, toolchain, elapsed time and result.
- [ ] Run the offline packaging check on the exact release sources. Check archive payloads for private material or credentials, retain artifact digests, and verify fresh installs. Include only approved synthetic samples.
- [ ] Approve the final README, notes, package metadata, platform statements and publication separately. Update the declared package version through the normal release process before preparing public artifacts.
