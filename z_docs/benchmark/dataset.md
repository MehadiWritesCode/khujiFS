# Benchmark dataset

## Corpus

46 files in `D:\Workspace\khujifs_corpus` (outside the repository): 15 English, 13 Bangla, 18 Banglish
(including mixed English-Banglish files). Most files are synthetic, written with AI assistance;
`doc01` to `doc08` are public third-party PDFs; `doc10` to `doc12` are the author's own project READMEs.
The corpus files are not in this repository. `datasets/benchmark/corpus_manifest.csv` lists file, language, topic,
format and origin so a similar corpus can be rebuilt.

Excluded: one PDF in a legacy Bijoy font (garbled text), two scanned PDFs (no text), one duplicate PDF.

## Queries

`datasets/benchmark/queries.csv`: 60 queries over 15 topics. Each topic is written four ways:
English, Bangla, Banglish, and Banglish with deliberately different spellings (`shikkhar` / `shikshar`, `vromon` / `bhromon`).
Several relevant files per query are normal (the same topic exists in more than one language).

## Labels

Relevant files were drafted from file topics, not from reading every file in full. They are unverified.

## Same-language vs cross-language

Relevant files are split by file language. *Same-language*: the file is in the query's language.
*Cross-language*: the same topic in a different language. Banglish and mixed files are one family.
Only queries with at least one relevant file of that kind are counted (n = 37 same-language, 51 cross-language).

## Intent commands

`datasets/intent/commands.csv` (96, development) and `commands_heldout.csv` (40, held-out). Both written with AI assistance.

## Optional second dataset

`scripts/make_corpus_v2.py` and `scripts/label_helper.py` can generate a second AI-written draft set (24 files, 36 queries)
and help verify labels by hand. No results from it are reported.
