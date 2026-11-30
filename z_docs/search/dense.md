# Dense search

Each chunk is converted to a vector by a multilingual sentence-embedding model and stored in a FAISS
inner-product index over normalised vectors (inner product = cosine similarity). A query is embedded the same way
and the nearest chunks are returned; the best chunk per file is kept.

## Models compared

| Model | Notes |
|---|---|
| `paraphrase-multilingual-MiniLM-L12-v2` | default of `build_embeddings.py` |
| `intfloat/multilingual-e5-small` | used by the chat and UI hybrid mode; query and passage prefixes (`query: `, `passage: `) are added automatically |

On the benchmark e5-small clearly beat MiniLM (see [results](../benchmark/results.md)).
Because `--model` defaults to MiniLM, pass it explicitly:

```powershell
python scripts\build_embeddings.py --db sandbox.db --model intfloat/multilingual-e5-small
```

## Index freshness

The search engine compares the number of vectors with the number of active chunks. If they differ,
hybrid mode is switched off and keyword search is used (the start-up note says why).
This check is weak: an edited file with the same chunk count is not noticed.
`--auto-build` rebuilds the whole index at start-up instead (slow, whole index re-embedded).

Embedding time on the author's CPU for 947 chunks: about 203 s (MiniLM), 315 s (e5-small), 152 s in one later run.
