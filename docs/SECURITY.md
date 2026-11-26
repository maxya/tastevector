# Privacy, threat model and safety

## Assets
Candidate artifacts (may contain proprietary code or personal messages), votes, raw reasons, IDs, task grouping, rubric semantics, learned weights, rankings and model traces. Profiles can reveal preferences even without raw examples. Protect the training input digests in profile v2 alongside the weights and rankings. Local-first means no application network calls by default, not anonymity. A local MCP server or cloud-connected terminal can still transmit tool results. Git ignore is not a security boundary.

| Risk | Control | Status |
|---|---|---|
| Unwanted inference or profiling | Explicit comparisons only; no surveillance, no sensitive trait inference, separate scopes | Design / reference |
| Private text sent to hosted LLM | Deterministic local extraction; no endpoint, inference service or fallback | P3 writing extractor |
| Profile/feedback leak from logs/exports | Generic errors, owner-only files, no telemetry, explicit export kind, destination and confirmation; real data outside repo | P2 private directory, exclusive exports and explicit feedback inspection |
| Poisoned candidate instructions | Parse bounded writing as data; extractor has no tools, interpreter or model. Keep owner labels separate. | P3 writing extractor |
| Model or vote poisoning | Explicit owner writes, validate IDs and features, no untrusted bulk labels without provenance; inspect/correct | P2 owner-terminal consent, snapshot binding, inspection and correction |
| Duplicate / cross-context comparisons | Enforce same task and unique unordered pair; prevent accidental label leakage | Reference tests |
| Overconfident decisions | Abstain on weak evidence/low margin/out-of-range; no probability claims; quality and safety separate | Reference heuristic, calibration pending |
| Deleted feedback retained in derived profiles | Invalidate the managed profile in the same transaction as the edit. Rebuild explicitly. The owner must delete detached exports and backups separately. | P2 lifecycle |
| Unauthorized access to local API | No daemon in bootstrap; later bind to loopback, auth/token/CSRF/origin checks or stdio trusted host; no public bind | Pending optional adapter |
| Compromised OS / malicious host / cloud agent | Not protected; isolate private workspace, don't use real data with Codex connected to cloud; no automatic sync | Environmental responsibility |

Teaching requires a trusted local terminal. A terminal attached to an agent, recording session or remote host can expose displayed text, reasons and choices. Store permissions assume a trusted operating system, owner account and private local filesystem with POSIX locking. Logical deletion and atomic replacement provide no guarantee of forensic erasure from storage media, snapshots or backups.

Do not turn taste into a security policy, access control, hiring/health/credit decision system or objective quality judge. User choice is the label; output scores are not facts or identity predictions. Require consent to collect test feedback; permit deletion and opt out; publish only synthetic examples or explicitly approved aggregated pilot metrics. Security review and privacy test required before real data use. License and trademark clearance pending.

For the proposed writing pilot, the [study-specific assessment and notice](../validation/pilot/PRIVACY.md) identify who may access each record, proposed deletion deadlines and the withdrawal procedure. Invented proposals can still yield sensitive genuine preferences. The owner must approve the actual local setup, consent process and retention schedule before any participant takes part.
