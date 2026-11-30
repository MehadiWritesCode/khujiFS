# Keyword and filename search

## Keyword search (BM25)

SQLite FTS5 over chunks, ranked by BM25. The best chunk per file is returned with a highlighted snippet.
Query terms are joined with OR, so more matching terms rank higher.

Bangla tokenizer fix: the default FTS5 tokenizer treats Bangla vowel signs (combining marks) as separators
and splits a word into single letters, so `শিক্ষা` was indexed as `শ`, `ক`, `ষ`. The index now uses
`tokenize="unicode61 remove_diacritics 0 categories 'L* N* Mn Mc Co'"`, and the query tokenizer keeps combining marks
inside words. A regression test checks that a whole Bangla word is highlighted.

Known behaviour: no stemming, so `নদী` and `নদীর` are different tokens, and `পড়াশোনা` does not match `পড়াশুনা`.
Matching is on exact words, so it cannot cross scripts or languages.

## Filename search

Substring match on the file name (all query words must appear), falling back to the folder path.
Exact name matches rank first. When a full file name is typed (`doc34.txt`), only exact matches are returned,
so look-alikes such as `doc340.txt` are hidden. Files marked missing or deleted are never returned.
Delete, move and copy find their target only through filename search, never through content search.
