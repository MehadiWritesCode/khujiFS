# Testing

```powershell
pytest -q
```

Confirmed runs: 145 passed, 2 skipped (before create and topic-based actions); 227 passed, 1 failed, 2 skipped after adding them
(the failure was a wrong expectation in a new test, `create inbox`, which was then corrected). The corrected suite should report
228 passed, 2 skipped, but that exact run was not recorded, so run the command yourself for the current count.
The 2 skipped tests need symbolic-link creation (Developer Mode on Windows).

Areas covered: scanner, chunker, keyword and filename search (including the Bangla tokenizer), dense and hybrid retrieval
(fake embedder, no model download), metrics and labels, transliteration, language detection, intent safety rules,
move/copy/delete/create safety (path boundaries, no overwrite, name rules, single-use and expiring tokens, cross-type token refusal, undo),
topic-based actions, the chat never executing an action, the web API (fake trash, not the real Recycle Bin), start-up refresh and `--auto-build`.

Intent accuracy: `python scripts\eval_intent.py` still gives 96/96 on the development set and 0.725 on the held-out set,
with 0 DELETE false positives, after the CREATE and topic rules were added. Those sets do not contain create or topic commands.

Not covered by automated tests: the JavaScript page and layout, and the real Recycle Bin.
