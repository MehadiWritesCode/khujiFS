# Hybrid search

Keyword and dense rankings are fused with weighted Reciprocal Rank Fusion (RRF). Only ranks are used,
never raw scores, so BM25 and cosine similarity need no common scale.

```
score(file) = sum over lists of  weight / (k + rank)        with k = 60
```

A file that is high in both lists wins. Each list is read to depth 30. Keyword snippets are kept for display.

## When it helps and when it hurts

- Within a language, hybrid was the best method (SAME MRR 0.918 vs 0.894 for dense and 0.823 for keyword).
- Across languages, hybrid was worse than dense alone (CROSS MRR 0.246 vs 0.405). A plausible reason is that
  the keyword list is mostly noise for cross-language queries and RRF lets it push good dense results down.
  This explanation was not tested directly.
- Re-weighting toward dense (1:2, 1:3, 1:5) raised CROSS MRR only to 0.272 to 0.279 and lowered SAME MRR slightly.

The RRF constant (60) and the list depth (30) were not tuned.
Sweep table: [results](../benchmark/results.md). Script: `scripts/sweep_weights.py`.

## In the chat and UI

`--search hybrid` enables it. If the index is missing or out of date the tools fall back to keyword search and say so.
Hybrid only changes content search; targets of delete, move and copy never come from it.
