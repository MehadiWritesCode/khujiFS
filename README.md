# KhujiFS

Local-first file search for Bangla, Banglish (romanized Bangla) and English.
It indexes folders you choose, finds files by keyword or by meaning, and lets you
create, move, copy or delete files only after a preview and explicit confirmation.

> **Status: research prototype.** Everything runs on your machine; nothing is uploaded.
> The only network access is the one-time download of the embedding model.

## Features

- Folder scanner with SQLite metadata (incremental re-scans, missing files marked, never erased)
- Text extraction for PDF, TXT and Markdown, with chunking
- Keyword search (FTS5 / BM25), filename search, dense search (e5 + FAISS), hybrid search (RRF)
- Banglish to Bangla transliteration with a language detector
- Rule-based intent classifier: search, locate, move, copy, delete, create
- Safe file operations: preview, policy checks, single-use approval token, audit log, undo for moves and creates, Recycle Bin delete
- Delete, move and copy can also target files by topic ("delete the files about X"): the tool shows a list of guesses and you pick, nothing is chosen for you
- Interfaces: command-line chat, desktop window, local web page
- A 60-query benchmark comparing the retrieval methods

## Setup

Requires Python 3.11+ (developed on Windows 11, Python 3.12).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .
pip install pytest pypdf fonttools sentence-transformers faiss-cpu numpy send2trash fastapi uvicorn httpx pywebview
```

If activation is blocked: `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`.
The desktop window needs Microsoft Edge WebView2 (normally present on Windows 11).

## Run it locally

> **Use a throwaway folder first.** Delete, move, copy and create act on real files
> (delete goes to the Recycle Bin). The apps use `sandbox.db` by default.

### 1. Tell the tool which folder to index (once per folder)

```powershell
python scripts\fileop.py scan D:\path\to\your_folder
```

The folder is remembered. Text is read and indexed automatically when an app starts,
and every known folder is re-scanned then, so files you add later are found after a restart.
Scan more folders by running the command again with another path.

For your own folders use a separate database (`--db` goes before `scan`):

```powershell
python scripts\fileop.py --db real.db scan D:\path\to\your_folder
```

### 2. Chat in the terminal

```powershell
python scripts\chat.py
python scripts\chat.py --db real.db
```

### 3. Desktop window (pywebview)

```powershell
python scripts\desktop.py
python scripts\desktop.py --db real.db
```

### 4. Browser

```powershell
python scripts\serve.py
```

Then open http://127.0.0.1:8000 and stop the server with `Ctrl+C`.

### 5. Optional: hybrid search (meaning, spelling variants, cross-language)

```powershell
python scripts\build_embeddings.py --db sandbox.db --model intfloat/multilingual-e5-small
python scripts\desktop.py --search hybrid
python scripts\chat.py --search hybrid
```

Pass `--model` explicitly: the default is a different model. Run `build_embeddings.py` again after adding files,
or start the app with `--auto-build` to rebuild a stale index at start-up (slow). If the index is missing or stale,
the app falls back to keyword search and says why (the start-up note in the chat, `/api/info` in the browser).

## Commands you can type

| Command | What happens |
|---|---|
| `find <topic>` | content search |
| `where is <file name>` | filename search |
| `copy <file> to <folder>` | preview, then confirm with `yes` |
| `move <file> to <folder>` | preview, then confirm with `yes` |
| `delete <file name>` | preview, then type the exact file name |
| `delete the files about <topic>` | list of guesses, you pick one, then preview and typed name |
| `create folder mylab and create subfolders abc.txt 1.txt 3.txt` | preview of everything to be created, then `yes` |

Nothing changes until you confirm. Created files are empty; only `txt md csv json log` can be created,
only inside indexed folders, and an existing file is never overwritten.

## Benchmark and tests

```powershell
python scripts\run_benchmark.py --method keyword
python scripts\run_benchmark.py --method dense --model intfloat/multilingual-e5-small
python scripts\run_benchmark.py --method hybrid --model intfloat/multilingual-e5-small --translit auto-expand
python scripts\eval_intent.py
pytest -q
```

The benchmark needs the corpus in `khujifs.db` (see [z_docs/benchmark/dataset.md](z_docs/benchmark/dataset.md)).

## Headline results

Dense e5 is best across languages, hybrid is best within a language, and a crude transliterator
raises Banglish-to-Bangla retrieval from near zero to MRR 0.647 (dense) and 0.744 (hybrid).
All numbers come from a small synthetic benchmark (60 queries, 46 files): treat them as indications, not proof.
Details and caveats: [z_docs/benchmark/results.md](z_docs/benchmark/results.md) and
[z_docs/evaluation/limitations.md](z_docs/evaluation/limitations.md).

## Documentation

All documentation is in [z_docs/](z_docs/README.md):

| Topic | Files |
|---|---|
| Overview | [architecture](z_docs/overview/architecture.md), [data model](z_docs/overview/data-model.md) |
| Indexing | [indexing](z_docs/indexing/indexing.md) |
| Search | [keyword and filename](z_docs/search/keyword-and-filename.md), [dense](z_docs/search/dense.md), [hybrid](z_docs/search/hybrid.md) |
| NLP | [transliteration](z_docs/nlp/transliteration.md), [language detection](z_docs/nlp/language-detection.md), [intent](z_docs/nlp/intent.md) |
| Operations | [safe operations](z_docs/operations/safe-operations.md), [chat and UI](z_docs/operations/chat-and-ui.md) |
| Benchmark | [dataset](z_docs/benchmark/dataset.md), [results](z_docs/benchmark/results.md), [transliteration results](z_docs/benchmark/transliteration-results.md), [intent results](z_docs/benchmark/intent-results.md) |
| Evaluation | [methodology](z_docs/evaluation/methodology.md), [errors](z_docs/evaluation/errors.md), [limitations](z_docs/evaluation/limitations.md) |
| Guides | [setup](z_docs/guides/setup.md), [usage](z_docs/guides/usage.md), [testing](z_docs/guides/testing.md) |

## Known limits (short list)

- Small, synthetic benchmark; relevance labels were not fully verified by hand.
- The web page has no login and listens on `127.0.0.1` only; any program on the same computer can call it.
- New files are found when the app starts, not while it is running. No installer.
- Create and topic-based delete were added late: they are covered by unit tests (228 passed, 2 skipped) and a hand check on a sandbox folder, and are not part of the intent accuracy numbers.
- Deleted files go to the Recycle Bin; restoring is manual.

## Privacy

Files, SQLite databases and FAISS indexes stay on your machine and are excluded from git.

## AI assistance

The idea, research questions, evaluation design and decisions are the author's. Most of the code,
the first drafts of the corpus files, queries and relevance labels were produced with an AI assistant (Claude),
then run, tested and adjusted by the author. The corpus also contains a few public third-party PDFs
and three of the author's own project READMEs (see the manifest).

## Project layout

```
src/khujifs/   indexing, memory, retrieval, nlp, policy, ops, chat, web, eval
scripts/       command-line tools (fileop, chat, desktop, serve, benchmark, ...)
datasets/      benchmark corpus manifest and queries, intent commands
tests/         automated tests
z_docs/        documentation
```
