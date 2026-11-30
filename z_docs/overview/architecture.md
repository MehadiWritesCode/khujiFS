# Architecture

```
Folder -> Scanner -> SQLite (files)
                       |
                       v
        Extractor + Chunker -> SQLite (chunks + FTS5 index)
                       |
                       v
              Embedder (e5) -> FAISS index (one file per database and model)

Query -> language detector + transliteration -> keyword / dense / hybrid -> results
Command -> intent classifier -> preview -> confirm -> file operation + audit log
```

## Modules (`src/khujifs/`)

| Module | Role |
|---|---|
| `indexing` | scanner, text extractors, chunker, indexer, start-up refresh |
| `memory` | SQLite schema and helpers |
| `retrieval` | keyword (FTS5), filename, dense (FAISS), hybrid (RRF), embedder |
| `nlp` | Banglish transliteration, language detector, intent classifier |
| `policy` | path rules: allowed roots, traversal and symlink checks |
| `ops` | safe move, copy, delete: preview, token, execute, audit log, undo |
| `chat` | command handling and the search-engine selector |
| `web` | FastAPI app and the HTML page |
| `eval` | metrics and same/cross-language labelling |

## Design principle

Retrieval may be approximate. Any action on a file must be explicit, checked, logged and,
where possible, reversible. The command handler never executes anything; confirmation is a separate step.
