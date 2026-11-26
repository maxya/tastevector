# TasteVector — goals and problem statement

**One-line promise:** Teach your AI what you like once, then use that personal judgment to rank results from any AI or application.

## Problem
Models can remember instructions, but users often cannot articulate their taste as rules. They repeatedly reject architecture choices, designs, articles and recommendations for nuanced reasons. Generic reward models optimize population quality; a preference file is a static description, not an experimentally validated decision function. Personalizing a model per vendor is expensive and nonportable. The missing product is a small local evaluator whose owner teaches it by making comparisons, owns the feedback and can measure how much rework it removes.

## User and first job
Developers and creators generating several plausible variants for one task. First domain: written technical proposals or copy, using interpretable rubric features. User compares alternatives from the same task; later a ranking engine chooses or asks when uncertain. Do not start with photos, ecommerce recommendation, political preferences, employee hiring or high-stakes decisions. Use one private profile per domain; do not infer sensitive identity traits.

## Goals
1. Learn an individual, domain-specific ranking function from explicit pairwise feedback, not a population judge. Ties and skips are stored but not treated as wins.
2. Provide an offline, auditable ranker that can generalize to unseen tasks through versioned rubric features. No model training infrastructure, mandatory cloud provider or background surveillance.
3. Let the user correct, delete or rebuild a profile; retain feedback provenance and feature version. Do not export raw content or feedback automatically.
4. Return evidence and explicit abstention, not fake confidence. Scores are relative utility, not probability that a user will like something. Hard quality/safety requirements are separate from taste and cannot be overridden by it.
5. Allow existing apps or agents to generate candidates; eventually offer CLI, local API and optional MCP adapter. A profile is a portable user-owned capability, not a replacement for agent memory or a fine-tuning service.

## Non-goals
Train a frontier LLM, infer preferences from browsing history or personal conversations, universal user modeling, a centralized recommendation service, social graph, personalization of high-stakes decisions, objective truth validation, automatic action/purchase, sharing taste across users, or guaranteeing prediction on unseen domains.

## MVP gate (proposed, not achieved)
- On held-out task groups, report preference ranking performance, coverage and accuracy conditional on non-abstention. Target >=75% pairwise accuracy at >=60% coverage for each of at least five consenting users after <=30 comparisons per profile. Report uncertainty, denominators and failures; 5 users is pilot evidence only.
- Compare with random, global quality/rubric mean, explicit preference prompt with examples, and a simple nearest-neighbor baseline; require meaningful gain over best practical baseline or measurable workflow benefit.
- In a randomized crossover, personalized ranking reduces explicit user selection/rework time vs ordinary candidate ordering by >=20% median without increasing quality failures. Use actual human judgments, not synthetic labels for user-benefit claims.
- User can review, correct and delete feedback and rebuild; private files never transmitted by default; no hidden telemetry.
- Demo in under 60 seconds on macOS/Linux using only synthetic data. TasteVector identity approved. License and publication require owner approval.
