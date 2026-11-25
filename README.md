# KhujiFS

Local-first file search for Bangla, Banglish (romanized Bangla) and English, with a small benchmark that compares keyword, dense and hybrid retrieval, language-aware Banglish transliteration, a safe file-operation layer (move, copy, Recycle Bin delete) with preview, approval, audit log and undo, a command-line chat, and a local web UI that also runs in a desktop window.

> **Status: research prototype.** Indexing, search (keyword, filename, dense, hybrid), transliteration, language detection, an intent classifier, safe move/copy/delete, a command-line chat, a local web UI with a desktop window, and the benchmark are implemented. A packaged installer (`.exe`) and a demo recording are **planned, not done**.

## Why

People remember what a file is about, not what it is called, and they often type in a mix of scripts: `শিক্ষার গুরুত্ব`, `shikkhar gurutto`, or `importance of education`. This project measures how well common retrieval methods handle that, on a local corpus, without sending files to any cloud service.

## AI assistance

The project idea, the choice of research questions, the evaluation design and the decisions about what to keep or cut are mine. Most of the code, the first drafts of the corpus files and queries, and the first drafts of the relevance labels were produced with an AI assistant (Claude) and then run, tested and adjusted by me. The corpus also contains a few public third-party PDFs and three of my own project READMEs (see the manifest). Every number in this README comes from a run on my machine.

## What is implemented

- [x] Folder scanner with SQLite metadata (incremental rescans, missing files marked, never erased)
- [x] Text extraction for PDF, TXT, MD, with chunking
- [x] SQLite FTS5 keyword search (BM25), with a tokenizer fixed to keep Bangla vowel signs inside words
- [x] Filename search (name, then folder path as fallback)
- [x] Dense search with sentence-transformers and FAISS (two models compared)
- [x] Hybrid search with weighted Reciprocal Rank Fusion
- [x] Rule-based Banglish to Bangla transliteration, evaluated as a query transform
- [x] Language-aware transliteration: a character n-gram detector converts only queries detected as Banglish
- [x] Benchmark: 60 queries, Recall@5, Recall@10, MRR, same-language vs cross-language
- [x] Rule-based intent classifier
- [x] Safe move/copy: preview, policy checks, single-use approval token, audit log, undo for moves
- [x] Recycle Bin delete: preview, typed-name confirmation, single-use token, audit log
- [x] Command-line chat: commands produce results or a preview; confirmation is a separate step
- [x] Local web UI (FastAPI + one HTML page) and a desktop window (pywebview)
- [x] Optional hybrid content search in the chat and the UI, with one embedding index per database and a safe fallback to keyword search
- [ ] Demo recording (planned)
- [ ] Packaged `.exe` / installer (planned)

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

A simple rule-based mapper converts Latin-letter queries to Bangla script (`shikkhar` becomes `শিক্ষার`). Two ways to use it were tested:

- **replace:** search only with the Bangla-script version of the query.
- **expand:** search with the original query followed by the Bangla-script version.

Each can be applied to **all** queries, or only to queries detected as Banglish (**auto-**). The detector is a character n-gram Naive Bayes model trained on the English and Banglish *files* of the corpus (mixed files and all queries are excluded from training). Bangla-script queries are detected by script alone.

All queries combined (e5 and hybrid use multilingual-e5-small):

| Method | Translit | SAME Recall@5 | SAME MRR | CROSS Recall@5 | CROSS MRR |
|---|---|---|---|---|---|
| keyword | none | 0.892 | 0.823 | 0.121 | 0.119 |
| keyword | expand (all) | 0.892 | 0.805 | 0.327 | 0.252 |
| dense (e5) | none | 0.919 | 0.894 | 0.435 | 0.405 |
| dense (e5) | replace (all) | 0.676 | 0.593 | 0.536 | 0.484 |
| dense (e5) | expand (all) | 0.865 | 0.837 | 0.575 | 0.474 |
| dense (e5) | auto-replace | 0.784 | 0.683 | **0.660** | **0.617** |
| hybrid | none | 0.932 | 0.918 | 0.294 | 0.246 |
| hybrid | expand (all) | 0.946 | 0.919 | 0.510 | 0.393 |
| hybrid | auto-replace | 0.784 | 0.591 | 0.559 | 0.492 |
| hybrid | auto-expand | **0.946** | **0.921** | 0.500 | 0.362 |

Cross-language MRR for Banglish queries only (the case this step targets):

| Method | Translit | Banglish | Banglish, varied spelling |
|---|---|---|---|
| dense (e5) | none | 0.056 | 0.010 |
| dense (e5) | replace (all) | 0.619 | 0.391 |
| dense (e5) | auto-replace | 0.647 | 0.391 |
| dense (e5) | expand (all) | 0.251 | 0.079 |
| keyword | none | 0.014 | 0.000 |
| keyword | expand (all) | 0.368 | 0.208 |
| hybrid | auto-expand | 0.401 | 0.128 |
| hybrid | auto-replace | **0.744** | 0.405 |

Effect of language detection on English queries, dense (e5), MRR:

| Query type | none | replace (all) | auto-replace |
|---|---|---|---|
| English, cross-language | 0.929 | 0.407 | 0.869 |
| English, same-language (n = 3) | 0.778 | 0.000 | 0.778 |

Cost of `replace` on Banglish queries against Banglish files (same-language MRR):

| Method | none | auto-replace |
|---|---|---|
| dense (e5), Banglish | 0.873 | 0.495 |
| hybrid, Banglish | 0.929 | 0.359 |

**Language detection accuracy:** 57 of 60 queries were classified as expected (95%). The three misses were `how to cook khichuri` (mixed English and Banglish), `team meeting er note` (mostly English with one Banglish word) and `eid er anando` (very short).

**Known mapper errors** (not fixed on purpose, see Limitations): no distinction between `শ/ষ/স`, `ড/ড়/র`, `ণ/ন`; `krishi` becomes `ক্রিশি` instead of `কৃষি`; `porar` becomes `পরার` instead of `পড়ার`; `gurutto` becomes `গুরুত্ত` instead of `গুরুত্ব`.

### Intent classification (rule-based)

A rule-based classifier maps a command to SEARCH, LOCATE, DELETE, MOVE, COPY or UNKNOWN and extracts the target (and the destination for move/copy). It only detects intent; it never changes a file by itself.

Safety bias: when unsure it falls back to SEARCH or UNKNOWN, never to DELETE. Questions (`how to delete files safely`), negations (`doc34 delete korbo na`), two actions in one command, and a delete with no target are never treated as DELETE.

| Set | Size | Accuracy | DELETE false positives |
|---|---|---|---|
| dev (written together with the rules) | 96 | 1.000 | 0 |
| held-out (verbs and spellings deliberately outside the rules) | 40 | **0.725** | **0** |

Held-out accuracy by language: English 0.600 (n = 20), Bangla 0.875 (n = 8), Banglish 0.833 (n = 12). Held-out recall per intent: DELETE 0.692, MOVE 0.200, COPY 0.750, LOCATE 0.750.

All 11 held-out errors fell back to SEARCH; none was wrongly classified as DELETE, MOVE or COPY. The misses were verbs outside the rule list (`get rid of`, `take`, `put`, `duplicate`, `ফেলে দাও`, `uriye dao`, `rakho`), misspellings (`delet`, `mov`, `whare`), and `find doc34 and delete it`, where my label (UNKNOWN) is debatable.

The dev score proves nothing, since rules and data were written together. The rules were **not** changed after seeing the held-out result.

### Safe move, copy and delete

File operations never run directly. Every operation goes through the same steps:

1. **Preview:** builds a plan (source, target, size) and changes nothing on disk.
2. **Policy checks:** the source must be an active, regular, non-symlink file inside an enabled index root. For move and copy, the destination folder must resolve (after `..` and symlinks) to a place inside the same root, an existing file at the destination is never overwritten (the operation is rejected, there is no auto-rename), and copies also check free disk space.
3. **Approval token:** a successful preview returns a random single-use token valid for 5 minutes. Execution needs it, and every check is repeated at execution time because the disk may have changed (for example, the file size must still match the preview). A token only works for the kind of operation it was created for: a delete token is refused by the move executor and the other way round.
4. **Execute and log:** every preview, rejection, execution and failure is written to the `operation_log` table.
5. **Undo:** a completed move can be reversed if the original location is still free and the file is unchanged. A copy is never deleted automatically; undo only reports where the copy is. A delete cannot be undone from here (see below).

**Delete** sends the file to the operating system Recycle Bin through `send2trash`. It never deletes permanently. It adds three rules on top of the common steps:

- The tools ask you to **type the file name** to confirm, not just `yes`.
- Files larger than 100 MB are refused. This number is a cautious guess, not a measured limit.
- After the call, the file must really be gone from its old path, otherwise the operation is logged as failed and the index is not changed.

A deleted file is marked `deleted` in the index and disappears from search. Undo is manual: restore the file from the Recycle Bin. If you restore it, the next scan marks it active again. There is no built-in restore feature.

Moving a file updates its path in the index but keeps its `file_id`, so chunks, the FTS index and the FAISS index stay valid and nothing needs to be re-indexed.

### Chat commands

`handle_command` classifies the text and returns either search results or a preview. It never executes anything; confirmation is a separate function. The same logic is used by the command-line chat (`scripts/chat.py`) and by the web UI.

| Command type | What happens |
|---|---|
| SEARCH | content search (keyword by default, hybrid with `--search hybrid`), list of files |
| LOCATE | filename search, shows paths |
| DELETE, MOVE, COPY | the target is looked up **by file name only**, never by content. One match gives a preview; several matches give a list to pick from; more than 8 matches asks for a more specific name |
| UNKNOWN (negated, questions, two actions, no target) | nothing happens, the user is asked to rephrase |

Further rules: move and copy without a destination produce no preview; delete needs the exact file name typed, move and copy need `yes`; anything else cancels. The search mode only affects SEARCH; the targets of delete, move and copy never come from content search, with either mode.

Behaviour checked by automated tests: `handle_command` never changes any file or index status for delete, move, copy, negated, unknown-name and missing-destination commands; an ambiguous name asks which file; a full name picks only the exact file; action targets are never taken from content search; a wrong confirmation changes nothing; the right confirmation moves, copies or sends the file to a fake trash; confirming without a preview does nothing.

### Hybrid search in the chat and the UI

Both tools accept `--search keyword` (default) or `--search hybrid`. Hybrid uses keyword + multilingual-e5-small with RRF, and `auto-expand` transliteration when it can.

- **One index per database.** The embedding index for `khujifs.db` keeps its original file name, so the benchmark index is never overwritten. Every other database gets its own file (`sandbox__intfloat_multilingual-e5-small.faiss`). Build it with `python scripts\build_embeddings.py --db sandbox.db --model intfloat/multilingual-e5-small`. Note that `--model` defaults to the MiniLM model, so it must be passed explicitly for the chat and UI.
- **Safe fallback.** If the index file is missing, or its number of vectors differs from the number of active chunks in the database, the tools use keyword search and say why. The note is shown on start-up in the chat and in `/api/info` for the UI.
- **Model loaded once.** The web app loads the model and the FAISS index once and gives each request its own SQLite connection.
- **Transliteration is only enabled when it can be trained.** The language detector learns from files that are labelled in the benchmark manifest. A sandbox folder is not in the manifest, so there the note reads `no transliteration`, and hybrid runs without it.

Hybrid search does not change any safety rule.

### Web UI and desktop window

`scripts/serve.py` starts a small FastAPI server and one HTML page (search box, file cards, preview card, confirm step). `scripts/desktop.py` starts the same server on a free port and shows the page in a native window (pywebview, which uses Edge WebView2 on Windows) instead of a browser tab. Closing the window stops the server.

Design choices that matter for safety:

- The server binds to `127.0.0.1` only and uses `sandbox.db` by default.
- The approval token never reaches the browser. The page only receives a random `preview_id`; the token stays in server memory. Each `preview_id` works once, expires after 5 minutes, and a wrong confirmation uses it up.
- For delete, the confirm button stays disabled until the exact file name is typed, and the server checks the name again.
- A pick-list only accepts files that were actually offered in that list.
- Two checks against attacks from other websites: the `Host` header must be `127.0.0.1` or `localhost`, and every POST needs an `X-KhujiFS: 1` header. This is not a login.
- File names and snippets are inserted into the page with `textContent`, never as HTML.

Behaviour checked by automated API tests (with a fake trash): the page loads; a POST without the custom header is refused; an unexpected host is refused; a delete preview does not expose the token; a wrong name cancels and uses up the preview; the right name sends the file to the fake trash; the move flow works; an ambiguous name offers a choice; a choice outside the offered files is refused; unknown or expired ids are refused; the pending store expires, is single-use and drops the oldest entry when full.

**Checked by hand:**

- The page loads in a browser at `127.0.0.1:8000` (dark mode) and the desktop window opens and is usable. I did not record the result of each individual check (for example, that the delete button stays disabled until the right name is typed). The page was redesigned after that; the new look has not been reviewed beyond a first run.
- Command-line chat on a sandbox folder: `where is survive.txt` showed the path; `copy survive.txt to backup` showed a preview and created the copy after `yes`; `delete survive.txt` showed a preview and printed `Cancelled` when `yes` was typed instead of the file name; `do not delete survive.txt` produced no preview; `delete zzz.txt` reported that no such file exists.
- Command-line tools on a sandbox folder: a move into `archive` succeeded and its undo restored the file (log status `undone`); a move to `..\escape` was rejected and logged; a delete with the correct name typed succeeded.
- Hybrid mode in the command-line chat on the sandbox database (2 chunks): the start-up note was correct, the model loaded once on the first search, and `find survive` returned both sandbox files. With so little data this shows that the pipeline runs, not that hybrid ranks well.
- The benchmark numbers for `khujifs.db` were reproduced after the index-naming change (dense e5: SAME MRR 0.894, CROSS MRR 0.405).
- Web server in hybrid mode (`serve.py --search hybrid`): `/api/info` reported `hybrid search (keyword + e5, no transliteration: ...)`. The desktop window opened with the new design and `find survive` returned both sandbox files. The desktop window shares the same app code, but I did not confirm which search mode that particular window run used.

**Not verified by hand:**

- That deleted files are really visible in the Windows Recycle Bin and can be restored from it. The automated tests use a fake trash function.
- Hybrid search results in the browser page itself, and `where is survive.txt` in hybrid mode; only the `/api/info` status and the command-line chat were checked.
- `where is survive.txt` in hybrid mode.

Use a throwaway folder only. These tools use a separate `sandbox.db` by default:

```powershell
python scripts\fileop.py scan D:\path\to\sandbox_folder
python scripts\chat.py
python scripts\desktop.py
```

## Findings

1. **Spelling variation hurts keyword search; e5 is much more robust.** On Banglish queries with varied spelling, same-language Recall@5 was 0.750 for keyword and 0.875 for e5.
2. **Crossing languages needs dense retrieval.** Keyword search scored near zero for cross-language Bangla and Banglish queries. e5 reached MRR 0.527 for cross-language Bangla queries.
3. **Hybrid helps within a language but hurts across languages.** RRF improved same-language MRR (0.894 to 0.918) but lowered cross-language MRR (0.405 to 0.246). Re-weighting did not fix this. A plausible reason is that keyword results for cross-language queries are noise that still enters the fused list; I did not test this directly.
4. **Even a crude transliterator helps Banglish a lot.** Without it, no method got above MRR 0.056 on Banglish to Bangla-script retrieval. With transliteration, e5 reached 0.647 and hybrid 0.744, despite many mapper errors.
5. **Language detection removes most of the damage to English queries.** Converting every query dropped English cross-language MRR from 0.929 to 0.407; converting only detected Banglish queries restored it to 0.869.
6. **There is still a trade-off, and no single best setting.** `replace` gives the largest Banglish to Bangla-script gain but lowers Banglish to Banglish retrieval (e5: 0.873 to 0.495). `auto-expand` with hybrid keeps same-language quality (MRR 0.921) and gives a smaller cross-language gain (0.246 to 0.362). Which to use depends on whether users mostly search Bangla-script or Banglish files. "Best" here means best on this benchmark, not in general.
7. **Model choice matters.** multilingual-e5-small clearly beat paraphrase-multilingual-MiniLM-L12-v2 on this benchmark.

## Limitations

Please read these before relying on any number above.

- **Small and synthetic.** 60 queries, 46 files. Most files and all queries were written or generated by me or an AI assistant, so wording and style are more uniform than real user data. Real Banglish spelling is messier.
- **Relevance labels are unverified.** Labels were drafted from file topics, not from reading every file in full. Some labels may be wrong.
- **Third-party documents in the corpus.** `doc01` to `doc08` are public documents written by others; they are not part of this repository.
- **Small subgroups.** `n` is only 12 to 15 per query type, and English same-language has n = 3 and should not be interpreted. Differences below about 0.05 should not be treated as real.
- **The language detector is optimistic.** It learned from corpus text, and the corpus and queries are both synthetic and cover the same topics. 95% accuracy (57/60) is likely higher than on real, short, messy queries. Mixed-language queries are inherently ambiguous.
- **The mapper and detector were not tuned on these queries.** I saw their output on the benchmark queries but deliberately did not change their rules afterwards, because that would inflate the results. All transliteration numbers are untuned baselines. If the rules are changed later, the new numbers must be reported as tuned.
- **"Best" is relative to this benchmark.** Several settings (translit mode, fusion weights) were compared on the same 60 queries that are used for reporting, so a setting that wins here is not shown to win in general.
- **English cross-language is inflated.** Banglish files contain English words (`books`, `online class`), so some English queries match on words, not meaning.
- **Intent classifier.** The verb list is small, misspellings are not handled, and the held-out set was written by me (not fully blind). With held-out accuracy 0.725, many natural commands (`take`, `put`, `get rid of`) fall back to SEARCH. That is safe but annoying.
- **Chat and UI default to keyword search.** Hybrid is optional (`--search hybrid`). The benchmark describes the chat or UI only when hybrid is on, the database is `khujifs.db`, and transliteration is enabled. On other databases the detector has no training data, so transliteration is off and the benchmark numbers do not apply.
- **Hybrid on tiny collections is noisy.** In the sandbox (2 chunks) a search for `survive` also returned the other file, because dense retrieval ranks any short text as somewhat similar. Content search also does not look at file names; use filename search for that.
- **The freshness check for the embedding index is weak.** It compares only the number of vectors with the number of active chunks. An edited file that keeps the same number of chunks would not be noticed, and results could point at stale text. After changing files, run `build_embeddings.py` again. If the count changes, the tools fall back to keyword search and say so.
- **Chat and UI target files by name only.** "Delete all PDFs" or "move my malware notes" do not work, on purpose.
- **The web UI has no login.** The host and header checks only stop other websites; any program running on the same computer can call the local API. Do not expose the port to a network. The default database is `sandbox.db`.
- **No automated test for the page itself.** The API is tested; the JavaScript and the layout are not. The desktop window needs Edge WebView2 and was only run on one Windows machine.
- **Previews live in server memory.** Restarting the app drops pending previews and pick-lists.
- **No installer.** The app starts with `python scripts\desktop.py`. Packaging into an `.exe` (large ML libraries make this heavy) has not been attempted.
- **File operations are narrow on purpose.** One file at a time, inside one indexed root. No folder operations, no bulk operations, no cross-root moves.
- **Recycle Bin behaviour is only partly verified.** The 100 MB limit is a guess. I have not checked what happens with network drives, removable drives or very large files, where the operating system may delete permanently instead of using the Recycle Bin. Only test on small files in a local folder. Restoring from the real Recycle Bin was not verified by hand.
- **Delete undo is manual.** After a restore from the Recycle Bin, the index still says `deleted` until the next scan.
- **Symlink tests did not run.** Two tests that check symlink escapes are skipped on Windows without Developer Mode, so that protection is implemented but not verified here.
- **Small race window.** The "destination is free" check and the actual move are not atomic. Another program creating that exact file in between could be overwritten. The risk is low for a single-user desktop, but not zero.
- **Size check is weak.** Before executing, only the file size is compared with the preview. A file replaced by different content of the same size would not be noticed.
- **Path spelling on Windows.** An absolute destination written with different letter case may be stored in the index with that spelling; the next scan could treat it as a new file. Relative destinations avoid this.
- **Stale plans stay in the log.** Every preview writes a `planned` row, even if it is never confirmed. They cannot be used after the 5-minute expiry but are not cleaned up.
- **Undo of copies is manual** by design.
- **Truncation.** Chunks are about 800 characters. The MiniLM model reads roughly 128 tokens, so the end of long chunks may be ignored.
- **Excluded files.** One PDF using a legacy Bijoy font (garbled text) and two scanned PDFs (no extractable text) were removed. OCR is not implemented.
- **No tuning of RRF constant or pool size.** Defaults were used (k = 60, pool = 30).
- **Single machine, CPU only.** Embedding 947 chunks took about 150 to 315 s depending on the model and the run.

## Run it

Requires Python 3.11+.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .
pip install pytest pypdf fonttools sentence-transformers faiss-cpu numpy send2trash fastapi uvicorn httpx pywebview

# index a folder
python scripts\scan.py PATH\TO\FOLDER
python scripts\index.py

# build embeddings (first run downloads the model)
# default database: khujifs.db; use --db for another one
python scripts\build_embeddings.py --model intfloat/multilingual-e5-small

# search
python scripts\search.py "your query"
python scripts\find_file.py doc34

# benchmark
# --translit: none | replace | expand | auto-replace | auto-expand
python scripts\run_benchmark.py --method keyword
python scripts\run_benchmark.py --method dense --model intfloat/multilingual-e5-small
python scripts\run_benchmark.py --method hybrid --model intfloat/multilingual-e5-small --translit auto-expand
python scripts\sweep_weights.py

# inspect transliteration, language detection and intent
python scripts\translit_demo.py
python scripts\check_langid.py
python scripts\eval_intent.py
python scripts\eval_intent.py --file datasets\intent\commands_heldout.csv

# chat, web UI and desktop window on a throwaway folder (uses sandbox.db)
python scripts\fileop.py scan PATH\TO\SANDBOX
python scripts\chat.py
python scripts\serve.py        # then open http://127.0.0.1:8000
python scripts\desktop.py      # same page in its own window

# optional hybrid content search for the sandbox (the index is built per database;
# pass --model explicitly, the default is a different model)
python scripts\build_embeddings.py --db sandbox.db --model intfloat/multilingual-e5-small
python scripts\chat.py --search hybrid
python scripts\desktop.py --search hybrid

pytest -v
```

The benchmark corpus files themselves are **not** included in this repository (some are third-party documents). The manifest lists each file with its language, topic and origin so the corpus can be rebuilt with similar material.

## Privacy

Everything runs locally. Files, the SQLite databases and the FAISS indexes stay on your machine and are excluded from git. The web server listens on `127.0.0.1` only. The only network access is the one-time model download from Hugging Face.

## Project layout

```
src/khujifs/
  indexing/    scanner, extractors, chunker, indexer
  memory/      SQLite schema and helpers
  retrieval/   keyword (FTS5), filename, dense (FAISS), hybrid (RRF), embedder
  nlp/         Banglish transliteration, language detector, intent classifier
  policy/      path rules: allowed roots, traversal and symlink checks
  ops/         safe move/copy/delete: preview, token, execute, audit log, undo
  chat/        command handling and the search engine selector (keyword or hybrid)
  web/         FastAPI app and the HTML page
  eval/        metrics, same/cross-language labels
scripts/       scan, index, search, find_file, build_embeddings, run_benchmark,
               sweep_weights, translit_demo, check_langid, eval_intent,
               fileop, delete_file, chat, serve, desktop
datasets/
  benchmark/   corpus manifest and queries
  intent/      intent commands (dev and held-out)
tests/         143 tests (141 pass, 2 skipped on Windows without Developer Mode)
```

## Roadmap

1. Record a short demo of the desktop window, and review the UI on real use
2. Check hybrid mode in the web UI and the desktop window by hand
3. Compare keyword and hybrid on a larger, more realistic collection of my own files
4. Larger and more realistic benchmark, ideally with real user queries and verified labels
5. Decide how to support restoring deleted files, and verify Recycle Bin behaviour on other drive types, before any bulk operations
6. Try packaging into an `.exe`, only if the size is acceptable
