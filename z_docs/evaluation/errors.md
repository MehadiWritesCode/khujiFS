# Errors and failure analysis

## Retrieval

- **Keyword, cross-language**: near zero (MRR 0.119). Different words in a different language never match.
- **Keyword, varied spelling**: `shikshar gurutwo` and `paani bachanor upai` returned nothing.
- **Common words**: Banglish words such as `er` and `o` appear in many files, so `khotikarok software er bishleshon`
  returned unrelated Banglish files instead of the English malware PDF.
- **Hybrid, cross-language**: worse than dense alone (0.246 vs 0.405); weighting did not fix it.
- **Dense, Banglish to Bangla script**: near zero without transliteration (0.056, 0.010 with varied spelling).
- **English cross-language is inflated**: Banglish files contain English words, so some English queries match on words, not meaning.
- **Tiny collections**: in a 2-chunk sandbox a search for `survive` also returned the other file.
- **Content search ignores file names**: a file named `survive.txt` is not found by `find survive` unless the word is inside it.

## Transliteration and language detection

- Mapper errors: see [transliteration](../nlp/transliteration.md).
- `replace` mode lowers Banglish-to-Banglish retrieval (e5: 0.873 to 0.495).
- Detector misses: 3 of 60 queries (mixed or very short queries).

## Intent

11 of 40 held-out commands were misclassified, all as SEARCH. No error produced a wrong DELETE, MOVE or COPY.
Details: [intent results](../benchmark/intent-results.md).

## Bugs found and fixed during development

| Bug | Cause | Fix |
|---|---|---|
| Bangla words split into letters in search | FTS5 default tokenizer treats vowel signs as separators | tokenizer categories + own query tokenizer |
| Database file indexed as a document | database inside the scanned folder | scanner excludes the database path |
| Full file name also matched look-alikes | AND of name parts matched `doc340` for `doc34.txt` | exact name matches hide look-alikes |
| Benchmark index could be overwritten | index name depended only on the model | one index per database; `khujifs.db` keeps the legacy name |
| Wrong index used for another database | chunk ids differ between databases | vector count must match chunk count, otherwise keyword fallback |
| Wrong start-up note | said transliteration was on when it was off | note reports what is actually enabled |
| `create inbox` test failed | the test expected a rejection, but a bare name becomes `inbox.txt`, which does not exist | the test was wrong; the behaviour is correct and now has its own test |

## Data problems

Excluded files (legacy Bijoy-font PDF, two scanned PDFs, one duplicate) and the unverified labels are described in
[dataset](../benchmark/dataset.md).
