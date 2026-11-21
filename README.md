# KhujiFS

Local-first file search for Bangla, Banglish (romanized Bangla) and English, with a small benchmark that compares keyword, dense and hybrid retrieval, and a first attempt at Banglish transliteration.

> **Status: research prototype.** Indexing, keyword/dense/hybrid search, transliteration and the benchmark are implemented. Natural-language commands, file operations (move/copy/delete) and a UI are **planned, not built**.

## Why

People remember what a file is about, not what it is called, and they often type in a mix of scripts: `শিক্ষার গুরুত্ব`, `shikkhar gurutto`, or `importance of education`. This project measures how well common retrieval methods handle that, on a local corpus, without sending files to any cloud service.

## What is implemented

- [x] Folder scanner with SQLite metadata (incremental rescans, missing files marked, never erased)
- [x] Text extraction for PDF, TXT, MD, with chunking
- [x] SQLite FTS5 keyword search (BM25), with a tokenizer fixed to keep Bangla vowel signs inside words
- [x] Dense search with sentence-transformers and FAISS (two models compared)
- [x] Hybrid search with weighted Reciprocal Rank Fusion
- [x] Rule-based Banglish to Bangla transliteration, evaluated as a query transform
- [x] Benchmark: 60 queries, Recall@5, Recall@10, MRR, same-language vs cross-language
- [ ] Language-aware transliteration (only transliterate Banglish queries) (planned)
- [ ] Intent classifier and chat commands (planned)
- [ ] Safe move/copy/delete with preview, approval and undo (planned)
- [ ] Desktop UI (planned)

## Benchmark

**Corpus:** 46 files (15 English, 13 Bangla, 18 Banglish), mostly synthetic, a few public PDFs and own project READMEs. See `datasets/benchmark/corpus_manifest.csv`.

**Queries:** 60 queries over 15 topics, each written in four forms: English, Bangla, Banglish, and Banglish with deliberately different spellings (`shikkhar` vs `shikshar`, `vromon` vs `bhromon`). See `datasets/benchmark/queries.csv`.

**Same vs cross-language:** for each query, relevant files are split by the language of the file. *Same-language* means the file is in the query's language. *Cross-language* means the file covers the same topic in a different language. Banglish and its mixed English/Banglish files count as one family. Only queries that have at least one file of that kind are counted (`n`).

### Results without transliteration (all queries combined)

| Method | SAME Recall@5 | SAME MRR | CROSS Recall@5 | CROSS MRR |
|---|---|---|---|---|
| keyword (BM25) | 0.892 | 0.823 | 0.121 | 0.119 |
| dense, MiniLM-L12 multilingual | 0.757 | 0.657 | 0.284 | 0.296 |
| dense, multilingual-e5-small | 0.919 | 0.894 | **0.435** | **0.405** |
| hybrid (keyword + e5, RRF 1:1) | **0.932** | **0.918** | 0.294 | 0.246 |

(SAME: n = 37 queries. CROSS: n = 51 queries.)

### Effect of spelling variation (same-language, MRR)

| Method | Banglish | Banglish, varied spelling |
|---|---|---|
| keyword | 0.875 | 0.759 |
| dense, MiniLM | 0.733 | 0.532 |
| dense, e5 | 0.873 | 0.854 |
| hybrid | 0.929 | 0.917 |

### Hybrid weight sweep (e5, keyword : dense)

| Config | SAME MRR | CROSS MRR |
|---|---|---|
| keyword only | 0.823 | 0.119 |
| dense only | 0.894 | 0.405 |
| hybrid 1:1 | 0.918 | 0.246 |
| hybrid 1:2 | 0.914 | 0.272 |
| hybrid 1:3 | 0.900 | 0.272 |
| hybrid 1:5 | 0.900 | 0.279 |

Weights were evaluated on the same queries used for reporting, so this is a sensitivity analysis, not a tuned result. Differences of about 0.01 to 0.03 are within noise at this size.

### Banglish transliteration

A simple rule-based mapper converts Latin-letter queries to Bangla script (`shikkhar` becomes `শিক্ষার`). Two ways to use it were tested, applied to **every** query:

- **replace:** search only with the Bangla-script version of the query.
- **expand:** search with the original query followed by the Bangla-script version.

All queries combined (e5 and hybrid use multilingual-e5-small):

| Method | Translit | SAME Recall@5 | SAME MRR | CROSS Recall@5 | CROSS MRR |
|---|---|---|---|---|---|
| keyword | none | 0.892 | 0.823 | 0.121 | 0.119 |
| keyword | expand | 0.892 | 0.805 | 0.327 | 0.252 |
| dense (e5) | none | 0.919 | 0.894 | 0.435 | 0.405 |
| dense (e5) | replace | 0.676 | 0.593 | 0.536 | 0.484 |
| dense (e5) | expand | 0.865 | 0.837 | 0.575 | 0.474 |
| hybrid | none | 0.932 | 0.918 | 0.294 | 0.246 |
| hybrid | expand | 0.946 | 0.919 | 0.510 | 0.393 |

Cross-language MRR for Banglish queries only (the case this step targets):

| Method | Translit | Banglish | Banglish, varied spelling |
|---|---|---|---|
| dense (e5) | none | 0.056 | 0.010 |
| dense (e5) | replace | **0.619** | **0.391** |
| dense (e5) | expand | 0.251 | 0.079 |
| keyword | none | 0.014 | 0.000 |
| keyword | expand | 0.368 | 0.208 |
| hybrid | expand | 0.373 | 0.128 |

Side effects of `replace` on dense (e5), MRR:

| Query type | Setting | none | replace |
|---|---|---|---|
| English, cross-language | | 0.929 | 0.407 |
| Banglish, same-language | | 0.873 | 0.411 |
| Banglish varied spelling, same-language | | 0.854 | 0.583 |

The mapper also turns English words into nonsense Bangla (`software`, `class`, `team`), which explains the English drop. English same-language has n = 3, so ignore it.

**Known mapper errors** (not fixed on purpose, see Limitations): no distinction between `শ/ষ/স`, `ড/ড়/র`, `ণ/ন`; `krishi` becomes `ক্রিশি` instead of `কৃষি`; `porar` becomes `পরার` instead of `পড়ার`; `gurutto` becomes `গুরুত্ত` instead of `গুরুত্ব`.

## Findings

1. **Spelling variation hurts keyword search; e5 is much more robust.** On Banglish queries with varied spelling, same-language Recall@5 was 0.750 for keyword and 0.875 for e5.
2. **Crossing languages needs dense retrieval.** Keyword search scored near zero for cross-language Bangla and Banglish queries. e5 reached MRR 0.527 for cross-language Bangla queries.
3. **Hybrid helps within a language but hurts across languages.** RRF improved same-language MRR (0.894 to 0.918) but lowered cross-language MRR (0.405 to 0.246). Re-weighting did not fix this. A plausible reason is that keyword results for cross-language queries are noise that still enters the fused list; I did not test this directly.
4. **Even a crude transliterator helps Banglish a lot.** Without it, no method got above MRR 0.056 on Banglish to Bangla-script retrieval. With `replace`, e5 reached 0.619, and 0.391 for queries with varied spelling, despite many mapper errors.
5. **There is a trade-off, and no single best setting.** `replace` helps Banglish to Bangla-script retrieval but damages English queries and Banglish to Banglish retrieval. `expand` is safer for English and keeps same-language quality close to the baseline, but gives a smaller cross-language gain for Banglish. Hybrid with `expand` had the best same-language Recall@5 (0.946).
6. **Model choice matters.** multilingual-e5-small clearly beat paraphrase-multilingual-MiniLM-L12-v2 on this benchmark.

## Limitations

Please read these before relying on any number above.

- **Small and synthetic.** 60 queries, 46 files. Most files and all queries were written or generated by me or an AI assistant, so wording and style are more uniform than real user data. Real Banglish spelling is messier.
- **Relevance labels are unverified.** Labels were drafted from file topics, not from reading every file in full. Some labels may be wrong.
- **Small subgroups.** English same-language has n = 3 and should not be interpreted.
- **English cross-language is inflated.** Banglish files contain English words (`books`, `online class`), so some English queries match on words, not meaning.
- **Transliteration was applied to all queries.** In real use only Banglish queries should be converted. The English losses under `replace` come from this, not from the idea itself. Language-aware conversion is not implemented or tested yet.
- **The mapper was not tuned on these queries.** I saw its output on the benchmark queries but deliberately did not fix its rules afterwards, because that would inflate the results. If the rules are changed later, the new numbers must be reported as tuned.
- **Truncation.** Chunks are about 800 characters. The MiniLM model reads roughly 128 tokens, so the end of long chunks may be ignored.
- **Excluded files.** One PDF using a legacy Bijoy font (garbled text) and two scanned PDFs (no extractable text) were removed. OCR is not implemented.
- **No tuning of RRF constant or pool size.** Defaults were used (k = 60, pool = 30).
- **Single machine, CPU only.** Embedding 947 chunks took about 203 s (MiniLM) and 315 s (e5).

## Run it

Requires Python 3.11+.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .
pip install pytest pypdf fonttools sentence-transformers faiss-cpu numpy

# index a folder
python scripts\scan.py PATH\TO\FOLDER
python scripts\index.py

# build embeddings (first run downloads the model)
python scripts\build_embeddings.py --model intfloat/multilingual-e5-small

# search by keyword
python scripts\search.py "your query"

# benchmark (--translit none | replace | expand)
python scripts\run_benchmark.py --method keyword
python scripts\run_benchmark.py --method dense --model intfloat/multilingual-e5-small
python scripts\run_benchmark.py --method hybrid --model intfloat/multilingual-e5-small --translit expand
python scripts\sweep_weights.py

# inspect transliteration output
python scripts\translit_demo.py

pytest -v
```

The benchmark corpus files themselves are **not** included in this repository (some are third-party documents). The manifest lists each file with its language, topic and origin so the corpus can be rebuilt with similar material.

## Privacy

Everything runs locally. Files, the SQLite database and the FAISS indexes stay on your machine and are excluded from git. The only network access is the one-time model download from Hugging Face.

## Project layout
src/khujifs/
indexing/ scanner, extractors, chunker, indexer
memory/ SQLite schema and helpers
retrieval/ keyword (FTS5), dense (FAISS), hybrid (RRF), embedder
nlp/ rule-based Banglish transliteration
eval/ metrics, same/cross-language labels
scripts/ scan, index, search, build_embeddings, run_benchmark, sweep_weights, translit_demo
datasets/benchmark/ corpus manifest and queries
tests/ 39 tests

## Roadmap

1. Language-aware transliteration: detect Banglish queries and convert only those, then re-run the benchmark
2. Filename search and an intent classifier (search, locate, move, delete)
3. Move/copy with preview, explicit approval, logging and undo
4. Recycle Bin delete, only after the steps above are tested
5. Larger and more realistic benchmark, ideally with real user queries and verified labels
