# Data model

All metadata is in one local SQLite database per use case.

| Table | Purpose |
|---|---|
| `index_roots` | folders the user chose to index (`enabled` flag, last scan time) |
| `files` | path, name, extension, size, modification time, status (`active`, `missing`, `deleted`) |
| `chunks` | text pieces of each file (about 800 characters, overlapping) |
| `chunks_fts` | FTS5 index over the chunks (external content) |
| `operation_log` | every preview, rejection, execution and failure of a file operation |

Rules:

- A file that disappears is marked `missing`, not erased.
- A deleted file is marked `deleted` and drops out of search.
- Moving a file changes `current_path` but keeps `file_id`, so chunks, FTS and FAISS stay valid.
- The FAISS file stores vectors with ids equal to `chunk_id`. There is one index file per database and model:
  `khujifs.db` keeps the legacy name `intfloat_multilingual-e5-small.faiss`; other databases use
  `<db>__<model>.faiss`.

Databases used: `khujifs.db` (benchmark), `sandbox.db` (safe experiments, default for the apps),
`real.db` (your own folders, if you create it). `*.db` and `*.faiss` are git-ignored.
