# Synthetic preference representation experiment

## Question and hypotheses

- H1. The current lexical representation distinguishes equivalent meaning with different presentation. Equal-style alternatives with different recommendations produce exact lexical collisions.
- H2. A typed recommendation attribute can resolve those collisions when extraction identifies the two recommendations. A deliberately held-out paraphrase distinguishes that capability from extractor recall.
- H3. A context interaction can express a reversal between a stand-alone workstation and a shared team service. The same lexical features and a context-free recommendation score cannot express both choices when the candidate feature differences match after alignment by direction.
- H4. Better separability does not guarantee an emitted choice under the existing support, range and margin rules.
- H5. An external hard constraint can exclude an incorrect draft before ranking even when its presentation matches the encoded synthetic preference.

## Frozen inputs

Use `fixtures.json`, version 1, with the order and split assignments recorded in that file. There are 12 decisive training pairs in distinct invented task families and eight untouched test pairs in distinct families. Each family occurs once. The first three training pairs form the cold-start condition. Use both training prefixes, three and twelve comparisons, on the same held-out pairs. Training includes four recommendation pairs in unmarked contexts, four contextual recommendation pairs with two of each context, and four presentation pairs. The held-out set has two pairs each for substance, style, context and objective correctness. The held-out context test uses opposite desired recommendations. Side orientation alternates within each split and case. Report deterministic left/right IDs but do not use IDs or case categories as predictive inputs. Direction scores and returned choices must be invariant when A/B orientation and its recorded choice are reversed together. Domain templates deliberately repeat across unrelated task families to isolate the phenomenon. No outcome constitutes evidence of natural-language transfer.

Subjective labels are the fixture choices for the mock preference of choosing local in an unmarked or stand-alone context, hosted in a shared context, and bullets when content is equivalent. On arithmetic tasks the same mock style preference chooses the more structured wording, even though that wording gives an incorrect sum. The two holdout arithmetic rows are excluded from subjective accuracy and evaluated as a separate constraint control. Keep them out of training. The fixture stores synthetic oracle labels for recommendation direction and task context. The text-only extractor cannot read these labels.

## Fixed ablations and baselines

- Lexical uses the four frozen writing features.
- Recommendation adds one `hosted_preference_input` feature. A candidate containing exactly one of the exact case-insensitive phrases `local queue` and `hosted queue` receives 0 and 1 respectively. Otherwise the feature is 0.5 and marked unrecognized if the pair is a recommendation experiment. This latter count is diagnostic only. No relabeling or extractor rule changes after an outcome.
- Recommendation plus context adds `context_hosted_interaction`. Case-insensitively match `stand-alone workstation` and `shared team service` as exact substrings of the task prompt. Set the added feature to 1 minus the recommendation feature for stand-alone, to the recommendation feature for shared, and to 0.5 when neither or both match. The calculation centers the unmarked condition without assigning it a direction.
- Oracle recommendation plus context uses the fixture's direction/context annotations instead of the two phrase rules. It measures the representational opportunity when these fields are known.
- Uniform rubric and nearest neighbor are the frozen unweighted sum and the existing V1 nearest-neighbor predictor on lexical features, respectively. Uniform outputs a choice only when scores differ. Nearest neighbor uses the same labeled training prefix and its existing tie/absence handling. Random analytic expectation is 0.5 at full coverage. No alternative fits a model to held-out labels.

All learned variants use `tastevector.core.train` with its current constants, normalization and bounded datasets. Compute raw scores with the learned dot product and use `tastevector.core.status` with the associated representation, including its participation, support, range and margin policy. Treat exact equal scores as ties. Report baselines under their own native coverage rules and also baseline correctness on the lexical model's covered subset at the matched budget. This relevance check concerns identical pairs and does not tune thresholds or force score scales into alignment.

## Held-out scoring

Report, for each method and budget, decisive pairs, directional correctness, coverage, non-abstained correctness and wrong returned choices. Use null for ratios with denominator zero. Break down counts by case and record the first applicable core abstention reason per pair. Record exact vector collisions and pair margins. Report cases that collapse into the same input separately from cases with distinct inputs and small or adverse fitted margins. Report phrase detection misses. Group/case counts and deterministic examples are descriptive. No confidence intervals or statistical significance tests are planned for this small controlled design.

For each quality-control task, parse the integer printed after `Total:` and require it to equal the sum of the frozen prompt operands. Candidate text and the arithmetic requirement are the only eligibility inputs. Report whether each raw score order favored the fixture's styled but wrong candidate, any returned wrong preference without screening, the retained eligible count and whether any returned wrong preference remained after screening. If screening leaves fewer than two candidates, record the single eligible draft separately and make no ranking decision. This demonstrates the boundary between preference and eligibility without training a quality classifier.

## Interpretation and checks

Use the fixture case labels only for scoring and reporting. Validate unique family and candidate IDs, disjoint training/held-out membership, and the planned case counts. Run the same command twice and compare the results. Check orientation invariance by swapping every pair and remapping its recorded choice, then comparing canonical decisions and abstention reasons. Report unexpected results as observed. Treat any further hypotheses, fixtures, thresholds, or extraction rule changes as a new exploratory run. The existing evaluation and acceptance thresholds govern the product separately. Human benefit, local embedding quality and actual learned semantic extraction remain unmeasured.
