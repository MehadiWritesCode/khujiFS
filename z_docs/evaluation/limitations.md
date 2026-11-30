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

## Retrieval and NLP

- Chat and UI default to keyword search. The benchmark describes them only with hybrid on, `khujifs.db`, and transliteration enabled. On other databases the detector has no training data.
- Hybrid on tiny collections is noisy; content search does not look at file names.
- Embedding freshness is checked only by vector count; `--auto-build` re-embeds the whole index (slow).
- Chunks are about 800 characters; MiniLM reads roughly 128 tokens, so the end of a long chunk may be ignored.
- No OCR: scanned and legacy-font PDFs give no usable text.
- The mapper and intent rules are small and not tuned; many natural commands fall back to SEARCH.
- RRF constant and list depth were not tuned.

## Safe operations and interface

- One file at a time, inside one indexed root. No folder operations, bulk operations or cross-root moves.
- Chat and UI target files by name only ("delete all PDFs" does not work, on purpose).
- Two symlink-escape tests are skipped on Windows without Developer Mode, so that protection is not verified here.
- The 100 MB delete limit is a guess. Behaviour on network or removable drives, or with very large files (where the OS may delete permanently), was not checked. Restoring from the Recycle Bin was not recorded.
- Delete undo is manual; after a restore the index says `deleted` until the next scan.
- Small race window between the "destination is free" check and the move.
- Execution compares only the file size with the preview; same-size replacement is not noticed.
- An absolute destination with different letter case may be stored with that spelling; the next scan could treat it as new.
- Every preview writes a `planned` log row even if never confirmed.
- The web UI has no login, previews live in server memory, the page has no automated test, and the desktop window needs Edge WebView2 and was run on one Windows machine.
- The app finds new files when it starts, not while it is running. There is no installer.
