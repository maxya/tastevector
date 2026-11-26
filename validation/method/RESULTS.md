# Synthetic benchmark results

The offline validation run used the accepted learner and numerical baselines with CPython 3.14.10 on Linux x86-64. The fixed-seed replay used seed 17, three held-out task groups for the opposing cases, two for the existing harder fixture and four for the numeric stress case. The corresponding report also contains the original decisive-budget pilot results. These are engineered preference rules, with no human measurements.

```sh
work=$(mktemp -d)
python3 -m validation.method.benchmark synthetic --out "$work/report.json"
sha256sum "$work/report.json"
```

The observed report SHA-256 was `2e79682677b54cf1b3ed557db692300bb7bfbcaa30d8da8c993ddf275b8a9a68`.

| Fixture | Requests / decisive training | Directional | Coverage | Selective | Wrong covered | Generic rubric | Nearest neighbor |
|---|---:|---:|---:|---:|---:|---:|---:|
| Opposing A | 5 / 5 | 9/9 | 0/9 | — | 0 | 9/9 | 9/9 |
| Opposing A | 9 / 9 | 9/9 | 9/9 | 9/9 | 0 | 9/9 | 9/9 |
| Opposing B | 5 / 5 | 9/9 | 0/9 | — | 0 | 0/9 | 9/9 |
| Opposing B | 9 / 9 | 9/9 | 9/9 | 9/9 | 0 | 0/9 | 9/9 |
| Existing harder fixture | 5 / 5 | 1/6 | 0/6 | — | 0 | 4/6 | 1/6 |
| Existing harder fixture | 6 / 6 | 3/6 | 0/6 | — | 0 | 4/6 | 2/6 |
| Numeric budget stress | 5 / 3 | 15/22 | 0/22 | — | 0 | 21/22 | 15/22 |
| Numeric budget stress | 10 / 7 | 17/22 | 0/22 | — | 0 | 21/22 | 15/22 |
| Numeric budget stress | 20 / 14 | 18/22 | 17/22 | 16/17 | 1 | 21/22 | 15/22 |
| Numeric budget stress | 30 / 22 | 18/22 | 19/22 | 18/19 | 1 | 21/22 | 20/22 |
| Numeric budget stress, exploratory | 40 / 31 | 20/22 | 16/22 | 15/16 | 1 | 21/22 | 18/22 |

The 9- and 6-request rows exhaust the available training pools before the next requested count. The opposing tasks reuse deliberately repeated numerical patterns. The harder fixture has too few training groups to meet the learner’s support rule and too few held-out groups for grouped intervals. The stress case generates 56 candidates in 14 distinct numeric task groups. Its 24 held-out pairs include one tie and one skip. Of its 40 training requests, five were ties and four were skips.

In the stress replay, 40 requests increased raw directional accuracy from 18/22 to 20/22 relative to 30 requests and reduced coverage from 19/22 to 16/22. The generic rubric had 21/22 correct at both counts. The constructed rule favors several positive rubric dimensions, which can benefit the uniform score. Across fixtures, the matched results exercise cold start, preference reversal, inconsistent preferences and range-based abstention. They provide no measurement of human learning efficiency, teaching burden, rework time, final quality, or superiority to a model baseline.

## Model execution status

The synthetic writing rehearsal audited 1,000 cross-split text comparisons across ten training and four held-out tasks. At 20 requests it rendered 72 blinded requests for the three model conditions over 24 held-out pairs. One deliberately invented `synthetic-test` outcome produced one valid and 23 missing generic-judge responses. No model ran. At 30 requests the constructed labels gave TasteVector 23/24 directional accuracy, 14/24 coverage, and 14/14 selective accuracy. Coverage remained below the 60% gate even in this controlled rehearsal whose label rule shares the learner’s features.

The evaluation environment had no `ollama`, `llama-cli`, `llama-run`, `llamafile`, `lmstudio`, `mlc_llm`, or `koboldcpp` executable on PATH. Python import discovery found none of `llama_cpp`, `transformers`, `torch`, `mlx_lm`, or `ctransformers`. The checkout contained no GGUF, SafeTensors or ONNX model files. The inventory was limited to executable lookup, import metadata, and public repository file names. Actual local, frontier, and inexpensive hosted runs remain pending. Focused tests exercise the request and scoring machinery with explicitly invented observations. No such observation is a model result.
