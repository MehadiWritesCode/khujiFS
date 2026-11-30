# Evaluation methodology

## Metrics

- **Recall@K**: fraction of the relevant files found in the top K results (K = 5 and 10).
- **MRR**: mean of 1 / rank of the first relevant file (0 if none is retrieved).
- Results are reported separately for SAME-language and CROSS-language relevant files, per query type and for all queries.

Code: `src/khujifs/eval/metrics.py`, `labels.py`; runner: `scripts/run_benchmark.py` (`--debug` shows each query).

## Procedure

1. Scan and index the corpus into `khujifs.db`; build the e5 index.
2. Run each method (keyword, dense, hybrid) on the 60 queries, optionally with a transliteration mode.
3. Compare tables. Weights and modes were compared on the same queries used for reporting.

Environment: one Windows laptop, CPU only, Python 3.12, SQLite 3.49.

## Rules followed to keep the results honest

- The Bangla tokenizer fix was made before measuring Bangla results.
- The transliteration mapper, language detector and intent rules were not edited after seeing their benchmark output.
- Results that contradicted expectations were kept (hybrid worse across languages; weight tuning did not help).
- Dev and held-out sets are reported separately for intent.

Weaknesses of the procedure are listed in [limitations](limitations.md).
