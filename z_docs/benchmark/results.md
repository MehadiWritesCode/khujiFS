# Benchmark results: retrieval

Metrics: Recall@5, Recall@10, MRR (see [methodology](../evaluation/methodology.md)). All queries combined.
Commands: `python scripts\run_benchmark.py --method keyword|dense|hybrid [--model ...]`.

## Methods without transliteration

| Method | SAME R@5 | SAME MRR | CROSS R@5 | CROSS MRR |
|---|---|---|---|---|
| keyword (BM25) | 0.892 | 0.823 | 0.121 | 0.119 |
| dense, MiniLM-L12 multilingual | 0.757 | 0.657 | 0.284 | 0.296 |
| dense, multilingual-e5-small | 0.919 | 0.894 | **0.435** | **0.405** |
| hybrid (keyword + e5, RRF 1:1) | **0.932** | **0.918** | 0.294 | 0.246 |

SAME n = 37, CROSS n = 51.

## Effect of spelling variation (same-language MRR, Banglish queries)

| Method | Banglish | Banglish, varied spelling |
|---|---|---|
| keyword | 0.875 | 0.759 |
| dense, MiniLM | 0.733 | 0.532 |
| dense, e5 | 0.873 | 0.854 |
| hybrid | 0.929 | 0.917 |

Keyword Recall@5 for varied spelling fell from 0.917 to 0.750; e5 stayed at 0.875.

## Cross-language MRR by query type (dense e5)

| Query language | MRR |
|---|---|
| English | 0.929 |
| Bangla | 0.527 |
| Banglish | 0.056 |
| Banglish, varied spelling | 0.010 |

## Hybrid weight sweep (e5, keyword : dense)

| Config | SAME MRR | CROSS MRR |
|---|---|---|
| keyword only | 0.823 | 0.119 |
| dense only | 0.894 | 0.405 |
| hybrid 1:1 | 0.918 | 0.246 |
| hybrid 1:2 | 0.914 | 0.272 |
| hybrid 1:3 | 0.900 | 0.272 |
| hybrid 1:5 | 0.900 | 0.279 |

The weights were evaluated on the same queries used for reporting: a sensitivity analysis, not a tuned result.

## Findings

1. Spelling variation hurts keyword search; e5 is much more robust.
2. Crossing languages needs dense retrieval; keyword search is near zero across languages.
3. Hybrid helps within a language but hurts across languages; re-weighting did not fix it.
4. Model choice matters: e5-small clearly beat MiniLM here.
5. No single best setting. "Best" means best on this benchmark, not in general.

Read [limitations](../evaluation/limitations.md) before relying on any number.
