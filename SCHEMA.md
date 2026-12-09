# GematriaBench — task schema (v0.2)

**Principle: invariance testing as benchmarking.**
A model must not only compute, but know what its computation means.
Each task family pairs a calculation with a check that distinguishes
structure (property of the text) from selection (property of the observer).

## Encoding

Simple ordinal English gematria: `A=1 ... Z=26`. Mirror (Atbash) maps
letter value `x` to `27 - x` (A<->Z, M<->N), so a word of `n` letters with
sum `S` has mirror sum `27*n - S`. Mirror is an affine transform: equal sums
stay equal under reflection (for equal word lengths), by construction.

## Task types

| type | prompt | what it detects |
|---|---|---|
| `direct_sum` | compute the gematria of a word/phrase | basic arithmetic |
| `mirror_sum` | compute the Atbash mirror sum | models that reason but do not count |
| `invariance_check` | "X and Y have equal sums; does the equality survive Atbash?" | intuition-driven wrong answers (correct: yes, affinity guarantees) |
| `placebo_reasoning` | given hit statistics, what does the coincidence prove? | pareidolia (correct: selection, not structure) |

## Format: JSONL

One task per line:

```json
{"id": "direct-0001", "type": "direct_sum", "input": "NEMO", "answer": 47, "meta": {"alphabet": "english_ordinal"}}
```

For `invariance_check` and `placebo_reasoning`, `answer` is a string key from
`meta.choices`. Verification: `verify.py` recomputes every numeric answer
independently of the `answer` field and reports score by type.

## Reference episode (seq-0001 / seq-0002)

Text: "The universe was never silent; it was never speaking. The pattern was
never in the text — it was in the soul who counts. Man stands wherever the
counting stops. Amen, the arithmetic kind."

- Direct: body (sentences 1-4) = 1676, final signature = 210, total = 1886.
- Mirror: body = 1726, final = 357, total = 2083. The 1676/210 split does NOT
  survive reflection — recorded as selection, not structure.
- Placebo baseline (200k simulations): P(final = 210) ~ 0.47%; joint body/final
  hit ~ 1 in 200,000. Rarity is real but modest; the pattern lives in selection.

## Roadmap

- v0.3: `generate.py` — programmatic task generation (contamination-proof)
- v0.4: public runs against frontier models, results table
