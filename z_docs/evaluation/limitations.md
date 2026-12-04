# Limitations

Read these before relying on any number.

## Data and evaluation

- **Small and synthetic.** 60 queries, 46 files, mostly written with AI assistance, so wording is more uniform than real user data. Real Banglish spelling is messier.
- **Unverified labels.** Relevance labels were drafted from topics, not checked against every file.
- **Small subgroups.** n is 12 to 15 per query type; English same-language has n = 3 and should not be interpreted. Differences below about 0.05 are not reliable.
- **Reused queries.** Modes and weights were compared on the same queries used for reporting; "best" is relative to this benchmark.
- **Optimistic components.** The language detector (95%) learned from the same kind of synthetic text it is tested on; the intent held-out set was written by the author.
- **Third-party documents.** `doc01` to `doc08` are public documents written by others and are not in the repository.
- **English cross-language is inflated** by English words inside Banglish files.
- **New features are not in the benchmark.** The create command and topic-based targets are covered by unit tests and a hand check on a sandbox folder (not recorded in full); no accuracy is claimed for them.

## Retrieval and NLP

- Chat and UI default to keyword search. The benchmark describes them only with hybrid on, `khujifs.db`, and transliteration enabled.
- Hybrid on tiny collections is noisy; content search does not look at file names.
- Topic-based delete, move and copy rely on content search, which is a guess; that is why the user always picks from a list.
- Embedding freshness is checked only by vector count; `--auto-build` re-embeds the whole index (slow).
- Chunks are about 800 characters; MiniLM reads roughly 128 tokens, so the end of a long chunk may be ignored.
- No OCR: scanned and legacy-font PDFs give no usable text.
- Chat commands are normalised to NFC, but file text is not; text stored with a different Unicode form of the same Bangla letters (for example `ড়`, `য়`) may not match. Not verified.
- The mapper and intent rules are small and not tuned; many natural commands fall back to SEARCH.
- The create parser reads simple sentences only; the preview is the safeguard.
- RRF constant and list depth were not tuned.

## Safe operations and interface

- One file at a time for move, copy and delete, inside one indexed root. No folder moves or deletes, no bulk operations, no cross-root moves. Create is limited to 20 items of the types `txt md csv json log`.
- Undo of a create deletes empty items directly, not through the Recycle Bin.
- Two symlink-escape tests are skipped on Windows without Developer Mode, so that protection is not verified here.
- The 100 MB delete limit is a guess. Behaviour on network or removable drives, or with very large files (where the OS may delete permanently), was not checked. Restoring from the Recycle Bin worked on a small local file (reported by the author).
- Delete undo is manual; after a restore the index says `deleted` until the next scan.
- Small race window between the "target is free" check and the operation; exclusive creation closes it for create only.
- Execution compares only the file size with the preview for move, copy and delete.
- An absolute destination with different letter case may be stored with that spelling; the next scan could treat it as new.
- Every preview writes a `planned` log row even if never confirmed.
- The web UI has no login, previews live in server memory, the page has no automated test, and the desktop window needs Edge WebView2 and was run on one Windows machine.
- The app finds new files when it starts, not while it is running. There is no installer.
