# Testing

```powershell
pytest -q
```

Last confirmed run: 145 passed, 2 skipped. The `--auto-build` tests were added after that run, so run the command
yourself for the current count. The 2 skipped tests need symbolic-link creation (Developer Mode on Windows).

Areas covered: scanner, chunker, keyword and filename search (including the Bangla tokenizer), dense and hybrid retrieval
(with a fake embedder, no model download), metrics and labels, transliteration, language detection, intent safety rules,
move/copy/delete safety (path boundaries, no overwrite, single-use and expiring tokens, undo), the chat never executing
an action, the web API (fake trash, not the real Recycle Bin), start-up refresh, and `--auto-build`.

Not covered by automated tests: the JavaScript page and layout, and the real Recycle Bin.
