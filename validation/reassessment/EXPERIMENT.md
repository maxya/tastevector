# Synthetic experiment results

The fixture and protocol were recorded at `018b3e3` before scoring (now `c34ac0c` in the cleaned history). The experiment uses invented writing, constructed choices, and the existing learner and decision rules. Six held-out pairs measure subjective preference. The other two test arithmetic eligibility. [Preregistration](PREREGISTRATION.md) · [Fixture](fixtures.json)

## Reproduce

Run from the repository root on Python 3.11 or later. Two executions on Linux with CPython 3.14.10 matched byte for byte. The runner also reversed all pair orientations and remapped their choices, then verified equality of canonical decisions, margins, and abstention reasons.

```sh
trial=$(mktemp -d)
python3 -m validation.reassessment.experiment > "$trial/result.json"
python3 -m validation.reassessment.experiment > "$trial/repeat.json"
cmp "$trial/result.json" "$trial/repeat.json"
shasum -a 256 "$trial/result.json"
```

The CPython 3.14.10 report SHA-256 was `09a936423bc5d02c27891ac5ae46188440097f591034059bd5e741020b16d0f1`. CPython 3.11.18 reproduced all overall and case counts with different report bytes due to floating-point margins. [Runner](experiment.py)

## Results at 12 training comparisons

| Method | Correct direction | Coverage | Correct among returned | Wrong returned | Exact input collisions |
|---|---:|---:|---:|---:|---:|
| Frozen lexical | 2/6 | 2/6 | 2/2 | 0 | 4 |
| Uniform lexical sum | 2/6 | 2/6 | 2/2 | 0 | 4 |
| Lexical nearest neighbor | 2/6 | 2/6 | 2/2 | 0 | 4 |
| Phrase recommendation | 4/6 | 5/6 | 4/5 | 1 | 1 |
| Phrase recommendation and context interaction | 5/6 | 5/6 | 5/5 | 0 | 1 |
| Oracle recommendation and context interaction | 6/6 | 6/6 | 6/6 | 0 | 0 |
| Random analytic expectation | 50% | 100% | 50% | 3 expected | — |

Both lexical baselines got 2/2 on the same two pairs that the lexical learner covered. Those pairs used bullets and prose to express equivalent instructions. All learned alternatives also covered both. The four other pairs had identical lexical vectors within each pair. The lexical learner assigned zero margins and abstained on all four. The `zine-layout` alternatives both measured `[0.9775, 0.0, 0.0, 0.225]` even though they recommended local and hosted queues respectively.

The phrase rule recovered one of two substance pairs. It missed both `trail-signs` candidates because they described a machine or provider queue. That pair still collided. Only the oracle annotation resolved both substance pairs. The added context interaction recovered both context choices. Recommendation alone had the same raw margin, about 0.638, for both contexts and returned the local recommendation in both. That choice was wrong in the shared-service context.

With three training pairs the production support check returned `insufficient_feedback` on all six held-out pairs for all four learned representations. Raw directional correctness ranged from 2/6 for lexical to 5/6 for oracle. In this short prefix the standalone context had one example and the shared context had none. The uniform and nearest-neighbor baselines used their own rules and each returned the two correct style choices.

## Recorded orientation deviation

The fixture alternates which side shows the local recommendation or the structured presentation. That also alternates the target answer in the substance, style, and quality cases. In the context cases the preference target reverses when the local recommendation switches sides. Those two flips cancel, so the target is A in all four training context pairs and both held-out context pairs. This is a deviation from balancing the preferred side within every case. Always selecting the first item would score 2/2 on the context subgroup and 4/6 on the subjective held-out set. The learner and both lexical baselines use vectors or signed differences without a slot or ID feature. The scoring runner reverses every pair and its label and checks that canonical choices, margins and abstention reasons agree. This check covers the fixed methods. It does not make the fixture suitable as a position-controlled evaluation of other judges. The context interaction deliberately codes the hypothesized reversal direction (`1 - hosted` for stand-alone and `hosted` for shared). Its result measures the value of that supplied inductive bias on this constructed task, with the learned coefficient controlling how much the interaction influences ranking.

## Objective correctness control

In both arithmetic examples all learned raw scores favored the structured draft that gave an incorrect sum. At 12 training comparisons the frozen range check already abstained before screening, so the unscreened model emitted zero wrong selections. The external integer check independently retained the correct draft in each task. Only one candidate remained and the ranker returned `too_few_candidates`. Fitting preference weights did not perform the arithmetic check.

## What this experiment establishes

The collision is structural for the current feature map. Changing the learner cannot separate two identical vectors. An attribute can recover information about a recommendation, while a prompt-derived interaction allows the same attribute to reverse direction across contexts. The effect here depends on exact phrase matches and explicitly signaled task contexts. It shows a measurable representational capability under controlled inputs. The fixture's repeated templates, two pairs per case, synthetic labels, missed paraphrase, and marked contexts limit external validity. Oracle annotation measures an opportunity when the attribute is known and provides no estimate of actual semantic extraction quality. The approval decision should depend on actual owner judgments, extracted-attribute accuracy and cost on unseen phrasing, and whether the richer representation improves end-to-end decisions without violating the hard eligibility boundary.
