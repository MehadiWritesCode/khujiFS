# Banglish transliteration

A rule-based mapper converts Latin-letter words to Bangla script (`shikkhar` -> `শিক্ষার`).
Module: `khujifs.nlp.translit`. Demo: `python scripts\translit_demo.py`.

Banglish has no standard spelling, so the mapper is approximate by design.

## Modes

- **replace**: search only with the Bangla-script version of the query.
- **expand**: search with the original query followed by the Bangla-script version.
- **all**: apply to every query. **auto**: apply only to queries the language detector labels Banglish.

## Known errors (not fixed on purpose)

| Input | Output | Correct | Cause |
|---|---|---|---|
| `krishi` | ক্রিশি | কৃষি | no `ৃ` and `ষ` |
| `porar` | পরার | পড়ার | `r` is always `র`, no `ড়` |
| `gurutto` | গুরুত্ত | গুরুত্ব | final `tto` becomes `ত্ত` |
| `obhyash` | অভ্য়াশ | অভ্যাস | `শ/ষ/স` cannot be told apart |
| `software`, `class`, `team` | nonsense | (keep English) | English words are converted too |

The rules were not changed after seeing their output on the benchmark queries, because that would inflate the results.
If they are changed later, report the new numbers as tuned.
Results: [transliteration results](../benchmark/transliteration-results.md).
