# Architecture decision log

| ID | Decision | Status | Reason / reconsider when |
|---|---|---|---|
| ADR-001 | Python 3.11+ standard library bootstrap | Proposed / used in reference | Runs on macOS/Linux without a model or package install; revisit only on benchmark evidence. |
| ADR-002 | Single repository, CLI-first, no database service | Proposed / used | Reduce adoption friction; add persistence/API only after proving the core. |
| ADR-003 | No telemetry, cloud account or mandatory MCP | Proposed / used | User control and low friction. MCP is an optional adapter, never an alternate safety boundary. |
| ADR-004 | MIT License | Accepted by owner | Include the full [license](../LICENSE) in source and wheel distributions. Publication requires separate approval. |
| ADR-005 | Keep fixtures synthetic, private work outside repository | Accepted for this bootstrap | Cloud-connected coding agents and CI may expose private artifacts. |
| ADR-006 | Canonical identity TasteVector | Accepted by owner, 2026-11-26 | Product TasteVector, repository https://github.com/maxya/tastevector, directory/package/CLI `tastevector`. The former working name referred to this same project. Phase 0.1 migrates identity before further roadmap work. Existing MVP requirement IDs remain stable. Data and profile schema versions and behavior are preserved. External research names and citations retain their original identity. License and release approval remain separate owner decisions. |
| ADR-007 | Version training provenance separately from feedback | Implemented in P1 | New training writes profile v2 with algorithm settings and SHA-256 digests. Dataset v1 remains the feedback contract. Ranking and next-pair selection continue to read valid v1 profiles without a rewrite. Digests describe training input and stay private with the profile. |
| ADR-008 | Keep feedback and its derived profile in a single private, versioned local JSON store | Implemented in P2 | An advisory lock serializes updates. Atomic replacement commits the vote and invalidation together. Detached exports require separate deletion by their owner. |
| ADR-009 | Separate a synthetic mechanics check, an actual model judgment and a consented human outcome in every validation decision | Adopted for V1–V6 | A repeatable simulated vote can exercise the scorer. Only independently recorded model outputs measure a model baseline. Only genuine participant choices and timed rework can support the product hypothesis. Preserve original splits, denominators and the 30-comparison release cap. |
