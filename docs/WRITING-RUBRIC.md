# Writing rubric version 1

The frozen rubric ID is `technical-writing-lexical-v1`. Its extractor ID is `writing-lexical-v1`. The ordered feature vector is `brevity`, `marked_structure`, `numeric_detail`, `sentence_length`. Changes to tokenization, formulas, bounds or feature order require a new rubric and extractor identity. Use separate stores for incompatible versions.

These measurements describe visible properties of English technical proposals. Preference weights learn which properties an owner chooses among technically acceptable alternatives. The host application or human separately checks factual accuracy, security, task constraints and writing quality.

## Tokenization and bounds

A word is a contiguous ASCII letter or digit sequence, optionally joined internally by an apostrophe, curly apostrophe or hyphen. Markdown markers and punctuation separate tokens. Decimal numbers contribute separate word tokens around punctuation, while the numeric-detail matcher below recognizes a decimal as one numeric token. All calculations use the original text. No normalization, translation or external knowledge is applied.

Each candidate must contain at least one ASCII token with a letter and at most 20,000 characters. Newlines and tabs are allowed. Other Unicode control and format characters, including terminal escape and bidirectional controls, are rejected. Candidate count is 1–2,000 and the input JSON is limited to 2 MiB. Mixed scripts and accented words receive partial ASCII token counts. Use this rubric for English prose and assess that limitation in the pilot.

## Features and anchors

| Feature | Exact formula | Anchors |
|---|---|---|
| `brevity` | `max(0, 1 - word_count / 400)` | 40 words gives 0.9, 200 gives 0.5, 400 or more gives 0. |
| `marked_structure` | `min(1, marked_line_count / 4)` | No marked line gives 0, two give 0.5, four or more give 1. |
| `numeric_detail` | `min(1, numeric_token_count / 5)` | No numeric token gives 0, one gives 0.2, five or more give 1. |
| `sentence_length` | `min(1, word_count / sentence_count / 40)` | Average 10 words gives 0.25, 20 gives 0.5, 40 or more gives 1. |

A marked line starts with optional whitespace followed by one of the following markers and at least one whitespace character.

- One to six `#` characters.
- One of `-`, `*`, `+`.
- Digits followed by `.` or `)`.

A numeric token contains digits with optional internal decimal points or commas and has no ASCII letter or digit immediately before or after it. `30 seconds` contributes one numeric token. `30ms` contributes none. Numbered list markers also contribute numeric tokens. Repeated numbers count repeatedly. This is a count of numeric surface detail, with no verification of evidentiary value.

Sentence boundaries occur at one or more `.`, `!` or `?` characters followed by whitespace or end of text. Only resulting pieces containing word tokens count as sentences. At least one sentence is used. An internal decimal point followed by a digit creates no boundary. Abbreviations followed by whitespace can create additional boundaries. Newlines alone create no boundary.

For the text below there are ten words, three sentence pieces, two marked lines and three numeric tokens. Its vector is `[0.975, 0.5, 0.6, 0.08333333333333334]`.

```text
Ship in 2 weeks.
- Add 3 tests.
- Measure 4 runs.
```

Markup can be added mechanically and numbers can be invented. These features may correlate poorly with an owner's preferences or with quality. The pilot must measure that relationship. Cold start and range abstention continue to apply after extraction.

## Independent rating procedure

1. Select consented English writing in the intended scope, assign neutral candidate IDs, remove generator identities, and freeze the manifest before ratings. Keep private materials outside Git and cloud-connected agent sessions.
2. Run `rubric-template --manifest SOURCE --out RATINGS`. The private output records the SHA-256 digest of canonical manifest JSON and a shuffled candidate list. Array order and exact text contribute to the digest. Keep the frozen source with the ratings.
3. Give the rater the source texts, this rubric and the blank template. Withhold extracted vectors and preference labels until rating is finished. Ask the rater to apply the anchors independently. Replace each rated candidate's null `scores` with four finite numbers in the frozen feature order. Leave skipped candidates null or omit them. Record consent, recruitment and blinding procedures separately under owner control.
4. Run `assess-extractor --manifest SOURCE --ratings RATINGS --out REPORT`. Changed source content or ordering requires a new template and ratings. All four dimensions must be present for a rated candidate.
5. Examine mean absolute error and agreement within 0.1 separately for every feature. Report the candidate count, rated count and missing count. A zero denominator yields null metrics. Inspect disagreement sources before deciding whether the rubric is useful. Repeat with newly collected tasks and raters when appropriate.

A template uses the following shape. The command fills the actual source digest and every candidate ID.

```json
{
  "version": 1,
  "rubric_id": "technical-writing-lexical-v1",
  "manifest_sha256": "the digest generated from the frozen manifest",
  "ratings_kind": "human-independent",
  "ratings": [
    {"id": "candidate-1", "scores": null}
  ]
}
```

The tool checks content identity, score validity and arithmetic. Human authorship, consent, blinding and independence require documented human procedures. The supplied `examples/writing-ratings-synthetic.json` contains invented illustrative scores for two proposals and a missing third rating. Its assessment exercises the workflow and provides no human agreement evidence.
