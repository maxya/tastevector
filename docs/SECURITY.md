# Privacy, threat model and safety

## Assets
Candidate artifacts (may contain proprietary code or personal messages), votes, raw reasons, IDs, task grouping, rubric semantics, learned weights, rankings and model traces. Profiles can reveal preferences even without raw examples. Protect the training input digests in profile v2 alongside the weights and rankings. Local-first means no application network calls by default, not anonymity. A local MCP server or cloud-connected terminal can still transmit tool results. Git ignore is not a security boundary.

| Risk | Control | Status |
|---|---|---|
| Unwanted inference or profiling | Explicit comparisons only; no surveillance, no sensitive trait inference, separate scopes | Design / reference |
| Private text sent to hosted LLM | Local extractor only, verify endpoint/host and disable cloud fallback; reference uses numeric features only | Extractor pending |
| Profile/feedback leak from logs/exports | Generic errors, owner-only files, no telemetry, explicit destination and preview; real data outside repo | Reference profile write only; full storage pending |
| Poisoned candidate instructions | Extractor sees text as data, no tools or code, strict schema; user vote separate | Extractor pending |
| Model or vote poisoning | Explicit owner writes, validate IDs and features, no untrusted bulk labels without provenance; inspect/correct | Reference validation; lifecycle pending |
| Duplicate / cross-context comparisons | Enforce same task and unique unordered pair; prevent accidental label leakage | Reference tests |
| Overconfident decisions | Abstain on weak evidence/low margin/out-of-range; no probability claims; quality and safety separate | Reference heuristic, calibration pending |
| Deleted feedback retained in derived profiles | Invalidate old models on change; rebuild, remove stale files and caches under app control; backup deletion is user responsibility | Pending phase 2 |
| Unauthorized access to local API | No daemon in bootstrap; later bind to loopback, auth/token/CSRF/origin checks or stdio trusted host; no public bind | Pending optional adapter |
| Compromised OS / malicious host / cloud agent | Not protected; isolate private workspace, don't use real data with Codex connected to cloud; no automatic sync | Environmental responsibility |

Do not turn taste into a security policy, access control, hiring/health/credit decision system or objective quality judge. User choice is the label; output scores are not facts or identity predictions. Require consent to collect test feedback; permit deletion and opt out; publish only synthetic examples or explicitly approved aggregated pilot metrics. Security review and privacy test required before real data use. License and trademark clearance pending.
