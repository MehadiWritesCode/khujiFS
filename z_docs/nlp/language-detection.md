# Language detection

Purpose: decide whether a Latin-letter query is English or Banglish, so that only Banglish queries are transliterated.
Module: `khujifs.nlp.langid`. Check: `python scripts\check_langid.py`.

## Method

- Bangla-script queries are detected by script alone.
- Otherwise a character n-gram (2 and 3) Naive Bayes model with equal priors decides between `english` and `banglish`.
- Training data: the text of the corpus files labelled English or Banglish in the manifest.
  Mixed (`banglish-mixed`) files and all queries are excluded from training.

## Accuracy

57 of 60 benchmark queries were classified as expected (95%). The three misses:

| Query | Expected | Got | Why |
|---|---|---|---|
| `how to cook khichuri` | english | banglish | mixed: one Banglish word |
| `team meeting er note` | banglish | english | mostly English, one Banglish word |
| `eid er anando` | banglish | english | very short |

The detector was not changed after seeing these errors. 95% is probably optimistic: it learned from synthetic text
and is tested on synthetic queries of the same topics.

## Availability

The chat and UI enable transliteration only when the detector can be trained, i.e. when the files of the database
are labelled in the benchmark manifest. A sandbox or personal folder is not labelled, so there the start-up note reads
`no transliteration`.
