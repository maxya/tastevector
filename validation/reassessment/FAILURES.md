# Failure analysis of the frozen TasteVector evaluation

TasteVector’s three numeric stress weaknesses are a missing task-dependent interaction, limited evidence early in teaching, and a fixed acceptance rule that suppresses small score gaps. The existing writing rehearsal isolates the last two. Separately, exact writing-vector collisions demonstrate substantive information that the lexical representation discards.

Run the analysis from the source root using the frozen V1 seed, task groups and acquisition order. The output contains every decisive held-out pair, its signed A-minus-B score gap, recorded label, baseline directions, and the first applicable abstention reason. This is the benchmark’s pair-level procedure. A full CLI ranking checks all candidates in the selected task and the gap between its first two options. The maximum absolute fitted gradient checks for obvious incomplete optimization. The reported SHA-256 is from CPython 3.14.10 on Linux.

```sh
python3 -m validation.reassessment.failures > /tmp/tastevector-failures.json
sha256sum /tmp/tastevector-failures.json
```

Observed diagnostic SHA-256: `9f2eea150b42403142b21ff083baad9848318fa25ac451b9d1e0cceba67c04e0`. These are synthetic controls. The existing product targets and splits are unchanged. See [the V1 results](../method/RESULTS.md) and [the frozen goal thresholds](../../GOALS.md).

## Numeric stress

The four held-out tasks have 24 pairs, including one tie and one skip. These two labels are excluded from the 22 decisive accuracy and coverage denominators. The generic uniform rubric gets 21/22 at each prefix. Nearest neighbor scores 20/22 at 30 attempts with full coverage. At 40 it gets 18/22 directionally, with 20/22 coverage and 18/20 selective accuracy.

| Attempted | Decisive training labels / tasks | Correct direction | Returned | Correct among returned | Reason for abstaining |
| ---: | ---: | ---: | ---: | ---: | --- |
| 5 | 3 / 3 | 15/22 | 0/22 | — | 22 insufficient feedback |
| 10 | 7 / 6 | 17/22 | 0/22 | — | 22 insufficient feedback |
| 20 | 14 / 9 | 18/22 | 17/22 | 16/17 | 5 low margin |
| 30 | 22 / 10 | 18/22 | 19/22 | 18/19 | 3 low margin |
| 40, exploratory | 31 / 10 | 20/22 | 16/22 | 15/16 | 6 low margin |

At 30 attempts the four wrong directions are as follows. A positive gap favors A. Generic ranking gets all four right. Nearest neighbor gets three right. Nearest neighbor also misses one of the model’s correct accepted predictions, `t07-c2` over `t07-c3`.

| Held-out A, B | Label | A minus B | Disposition | Nearest neighbor |
| --- | --- | ---: | --- | --- |
| `t03-c0`, `t03-c3` | A | −0.08658 | Abstains | B |
| `t07-c0`, `t07-c2` | B | +0.00248 | Abstains | B |
| `t10-c0`, `t10-c3` | B | +0.16821 | Wrong return | B |
| `t13-c1`, `t13-c3` | B | +0.00248 | Abstains | B |

The same wrong pair is still accepted at 40, with its wrong gap growing to +0.23918. Five of six abstentions now suppress correct directions. At 30, the model’s structure term favors A by about +0.187 and its negative detail weight also favors A by about +0.118. Brevity favors B by about −0.137. Both 30 and 40 have the same observed ranges, `[1/14, 13/14]` in each dimension, and no range rejections. The fitted gradient at both prefixes has maximum absolute component below `2e-16`, so incomplete numerical optimization does not explain these outcomes. A score gap is a relative utility difference. It carries no calibrated probability of agreement.

**Representation and learner.** The fixture directly supplies three features. It generates utility as `0.7 × structure + 0.4 × brevity + sign × detail × brevity`. The sign flips when the task index is a multiple of four. The fitted model uses one linear weight vector for all tasks. Its inputs carry no explicit sign or interaction term. Two decisive pairs in the 30-attempt prefix impose opposite directions on the same intended feature difference as held-out labels on the fixture’s fourteenth grid.

- `t03-c0` versus `t03-c3` has delta `(7, 4, −2)/14` and label A. The observed training pair `t04-c0` versus `t04-c3` has the same delta and label B.
- `t07-c2` versus `t07-c3` has delta `(11, −3, 8)/14` and label A. The observed training pair `t04-c0` versus `t04-c1` has the same delta and label B.

In exact arithmetic, a fixed linear score must assign each matching difference the same direction. Fitting more of these observations cannot satisfy both constraints. Adding a product feature can express a global interaction. Its reversal would still require observable context or a different conditional rule. A nonlinear method might infer fixture correlations with context, which would need independent testing for transfer.

**Sampling and split.** Ties and skips reduce evidence without implying an opposite preference. The frozen held-out groups `t03`, `t07`, `t10` and `t13` all use the positive interaction. The four negative contexts `t00`, `t04`, `t08` and `t12` all enter the training split. This split cannot assess transfer to a held-out negative context. The four `t00` training candidate vectors also recur exactly in `t13`. Task and vote identities stay disjoint, but candidate representation is not novel across those two tasks. The favorable context mix for a positive generic rubric and the recurring vectors limit interpretation of both comparator wins. The result measures this fixture under this split. It neither isolates the effect of evidence count from task mix nor identifies a universally superior learner.

## Invented writing

All 56 synthetic candidates have `numeric_detail = 0.2`. That feature cannot identify a weight from pair differences here. The labels use a known fixed combination of the four extracted features, so these held-out scores test sample efficiency for a shared feature model. On this fixture they cannot measure semantic loss.

| Attempted | Correct direction | Returned | Correct among returned | Reason for abstaining |
| ---: | ---: | ---: | ---: | --- |
| 5 | 23/24 | 0/24 | — | 24 insufficient feedback |
| 10 | 23/24 | 2/24 | 2/2 | 12 outside training range, 10 low margin |
| 20 | 23/24 | 13/24 | 13/13 | 11 low margin |
| 30 | 23/24 | 14/24 | 14/14 | 10 low margin |
| 40, exploratory | 23/24 | 14/24 | 14/14 | 10 low margin |

At ten attempts every reported range rejection concerns sentence length. At thirty the only incorrect direction is `v02-m` versus `v02-q` in `library-cart`. The label favors A, while a gap of −0.00251 favors B before abstention. Both discuss the same three-shift cart trial and rollback, with different framing and procedural detail. The frozen label weights give the brevity advantage more influence over this pair than the learner’s fitted weights do. At thirty the nearest-neighbor baseline gets 24/24 and the uniform rubric gets 13/24. There are no exact same-task candidate-vector collisions among the 84 pairs in this writing fixture. Its 56 candidates produce 34 distinct vectors overall.

### What identical vectors hide

- “Prefer a local queue for new jobs.” and “Prefer a cloud queue for new jobs.” both yield `[0.9825, 0.0, 0.0, 0.175]`. The recommendation differs. Both can be acceptable if the task permits either deployment choice.
- “The meeting adds 4 and 3 seats for a total of 7 seats.” and the same sentence with a total of 8 seats both yield `[0.9675, 0.0, 0.6, 0.325]`. The first meets the arithmetic constraint. Correctness belongs in the host’s independent evaluation, ahead of subjective choice. A weight change cannot reliably reject the incorrect total.

For a pair with identical `x`, any shared scorer operating solely on `x` in a fixed task gives identical utilities. In the current pairwise learner, even a decisive vote on such a pair contributes a zero feature difference and no directional training gradient. This still counts toward decisive support, so the support threshold measures observed choices and groups, rather than independently informative comparisons. It may influence abstention behavior without widening what can be represented. The four lexical dimensions count and clip surface properties. They omit claims, negation, constraints, recommendation semantics and task purpose. Their value remains measurable for preferences about presentation among independently qualified proposals.
