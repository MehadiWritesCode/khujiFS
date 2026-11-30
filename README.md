# KhujiFS

Local-first file search for Bangla, Banglish (romanized Bangla) and English.
It indexes folders you choose, finds files by keyword or by meaning, and lets you
move, copy or delete them only after a preview and explicit confirmation.

> **Status: research prototype.** Everything runs on your machine; nothing is uploaded.
> The only network access is the one-time download of the embedding model.

## 📄 License

[![License: AGPL v3](https://img.shields.io/badge/License-AGPLv3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)

Copyright © 2026 **Md. Mehadi Hasan**.

khujiFS is licensed under the [GNU Affero General Public License v3.0](./LICENSE) (AGPL-3.0-only), with additional attribution and naming terms under Section 7 of the AGPL-3.0. See the [NOTICE.md](./NOTICE.md) file for details.

## Created by **Md. Mehadi Hasan**.

## Features

- Folder scanner with SQLite metadata (incremental re-scans, missing files marked, never erased)
- Text extraction for PDF, TXT and Markdown, with chunking
- Keyword search (SQLite FTS5 / BM25), filename search, dense search (e5 + FAISS), hybrid search (RRF)
- Banglish to Bangla transliteration with a language detector, so romanized queries can reach Bangla-script files
- Rule-based intent classifier (search, locate, move, copy, delete)
- Safe file operations: preview, policy checks, single-use approval token, audit log, undo for moves, Recycle Bin delete
- Interfaces: command-line chat, local web UI, desktop window
- A 60-query benchmark that compares the retrieval methods

## Quick start

Requires Python 3.11+ (developed on Windows).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .
pip install pytest pypdf fonttools sentence-transformers faiss-cpu numpy send2trash fastapi uvicorn httpx pywebview

# tell the tool which folder to index (once), then open the app
python scripts\fileop.py scan D:\path\to\a_test_folder
python scripts\desktop.py
```

The apps use `sandbox.db` by default. Use a throwaway folder first: delete, move and copy work on real files.
See [z_docs/guides/usage.md](z_docs/guides/usage.md) for hybrid search, `--auto-build` and your own database.

## Headline results

Dense e5 is best across languages, hybrid is best within a language, and a crude transliterator
raises Banglish-to-Bangla retrieval from near zero to MRR 0.647 (dense) and 0.744 (hybrid).
All numbers come from a small synthetic benchmark (60 queries, 46 files): treat them as indications, not proof.
Details and caveats: [z_docs/benchmark/results.md](z_docs/benchmark/results.md) and
[z_docs/evaluation/limitations.md](z_docs/evaluation/limitations.md).

## Documentation

All documentation is in [z_docs/](z_docs/README.md):

| Topic      | Files                                                                                                                                                                                                        |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Overview   | [architecture](z_docs/overview/architecture.md), [data model](z_docs/overview/data-model.md)                                                                                                                 |
| Indexing   | [indexing](z_docs/indexing/indexing.md)                                                                                                                                                                      |
| Search     | [keyword and filename](z_docs/search/keyword-and-filename.md), [dense](z_docs/search/dense.md), [hybrid](z_docs/search/hybrid.md)                                                                            |
| NLP        | [transliteration](z_docs/nlp/transliteration.md), [language detection](z_docs/nlp/language-detection.md), [intent](z_docs/nlp/intent.md)                                                                     |
| Operations | [safe operations](z_docs/operations/safe-operations.md), [chat and UI](z_docs/operations/chat-and-ui.md)                                                                                                     |
| Benchmark  | [dataset](z_docs/benchmark/dataset.md), [results](z_docs/benchmark/results.md), [transliteration results](z_docs/benchmark/transliteration-results.md), [intent results](z_docs/benchmark/intent-results.md) |
| Evaluation | [methodology](z_docs/evaluation/methodology.md), [errors](z_docs/evaluation/errors.md), [limitations](z_docs/evaluation/limitations.md)                                                                      |
| Guides     | [setup](z_docs/guides/setup.md), [usage](z_docs/guides/usage.md), [testing](z_docs/guides/testing.md)                                                                                                        |

## Privacy

Files, SQLite databases and FAISS indexes stay on your machine and are excluded from git.
The web server listens on `127.0.0.1` only and has no login.

## AI assistance

The idea, research questions, evaluation design and decisions are the author's. Most of the code,
the first drafts of the corpus files, queries and relevance labels were produced with an AI assistant (Claude),
then run, tested and adjusted by the author. The corpus also contains a few public third-party PDFs
and three of the author's own project READMEs (see the manifest).

## Project layout

```
src/khujifs/   indexing, memory, retrieval, nlp, policy, ops, chat, web, eval
scripts/       command-line tools (scan, search, benchmark, chat, serve, desktop, ...)
datasets/      benchmark corpus manifest and queries, intent commands
tests/         automated tests
z_docs/        documentation
```
