# Benchmark results: transliteration

Method background: [transliteration](../nlp/transliteration.md), [language detection](../nlp/language-detection.md).
e5 and hybrid use multilingual-e5-small. All queries combined.

## All queries

| Method | Translit | SAME R@5 | SAME MRR | CROSS R@5 | CROSS MRR |
|---|---|---|---|---|---|
| keyword | none | 0.892 | 0.823 | 0.121 | 0.119 |
| keyword | expand (all) | 0.892 | 0.805 | 0.327 | 0.252 |
| dense (e5) | none | 0.919 | 0.894 | 0.435 | 0.405 |
| dense (e5) | replace (all) | 0.676 | 0.593 | 0.536 | 0.484 |
| dense (e5) | expand (all) | 0.865 | 0.837 | 0.575 | 0.474 |
| dense (e5) | auto-replace | 0.784 | 0.683 | **0.660** | **0.617** |
| hybrid | none | 0.932 | 0.918 | 0.294 | 0.246 |
| hybrid | expand (all) | 0.946 | 0.919 | 0.510 | 0.393 |
| hybrid | auto-replace | 0.784 | 0.591 | 0.559 | 0.492 |
| hybrid | auto-expand | **0.946** | **0.921** | 0.500 | 0.362 |

## Banglish queries only, cross-language MRR

| Method | Translit | Banglish | Banglish, varied spelling |
|---|---|---|---|
| dense (e5) | none | 0.056 | 0.010 |
| dense (e5) | replace (all) | 0.619 | 0.391 |
| dense (e5) | auto-replace | 0.647 | 0.391 |
| dense (e5) | expand (all) | 0.251 | 0.079 |
| keyword | none | 0.014 | 0.000 |
| keyword | expand (all) | 0.368 | 0.208 |
| hybrid | auto-expand | 0.401 | 0.128 |
| hybrid | auto-replace | **0.744** | 0.405 |

## Effect of language detection on English queries (dense e5, MRR)

| Query type | none | replace (all) | auto-replace |
|---|---|---|---|
| English, cross-language | 0.929 | 0.407 | 0.869 |
| English, same-language (n = 3) | 0.778 | 0.000 | 0.778 |

## Cost of replace on Banglish queries against Banglish files (same-language MRR)

| Method | none | auto-replace |
|---|---|---|
| dense (e5), Banglish | 0.873 | 0.495 |
| hybrid, Banglish | 0.929 | 0.359 |

## Findings

1. Even a crude transliterator helps a lot: Banglish to Bangla-script MRR rose from 0.056 to 0.647 (dense) and 0.744 (hybrid).
2. Converting every query damages English queries (0.929 to 0.407); detecting Banglish first restores it (0.869).
3. Trade-off: `replace` gives the largest cross-language gain but lowers Banglish-to-Banglish retrieval;
   hybrid with `auto-expand` keeps same-language quality (0.921) with a smaller cross-language gain (0.246 to 0.362).
4. The mapper and detector were not tuned on these queries; all numbers are untuned baselines.
