# Indexing

## Scanner

`scripts/scan.py` and `scripts/fileop.py scan` walk a folder you choose.

- Skips `.git`, `.venv`, `node_modules`, `__pycache__`, `$RECYCLE.BIN`, system files (`desktop.ini`, `thumbs.db`), symbolic links and files above 500 MB.
- Records name, path, extension, size and modification time.
- Re-scans are incremental: new files are added, changed files updated, vanished files marked `missing`.
- The database file itself is excluded, so a database inside a scanned folder is never indexed.

## Text extraction and chunking

- Supported content: PDF (`pypdf`), TXT and Markdown (UTF-8, with fallbacks). Other files are found by name only.
- Text is split into overlapping chunks of about 800 characters, cut at whitespace.
- A chunk is re-read only when the file changed (`indexed_mtime` check).
- Scanned PDFs (no text layer) and PDFs in legacy Bijoy fonts produce empty or garbled text. There is no OCR.

## Start-up refresh

`khujifs.indexing.refresh.refresh` re-scans every enabled root and reads new or changed files.
The chat, web UI and desktop window call it on start-up, so files placed in an already-known folder
are found after restarting the app. Folders that no longer exist are skipped, not removed.
It does not watch folders while the app is running.

## Embeddings

Vectors are built by `scripts/build_embeddings.py` (see [dense search](../search/dense.md)).
They are not rebuilt automatically unless the apps are started with `--auto-build`.
