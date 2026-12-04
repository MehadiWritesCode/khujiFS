# Benchmark results: intent classification

Rule-based classifier, see [intent](../nlp/intent.md).

| Set | Size | Accuracy | DELETE false positives |
|---|---|---|---|
| dev (written together with the rules) | 96 | 1.000 | 0 |
| held-out (verbs and spellings deliberately outside the rules) | 40 | **0.725** | **0** |

Held-out accuracy by language: English 0.600 (n = 20), Bangla 0.875 (n = 8), Banglish 0.833 (n = 12).
Held-out recall: DELETE 0.692, MOVE 0.200, COPY 0.750, LOCATE 0.750.

All 11 held-out errors fell back to SEARCH; none was wrongly classified as DELETE, MOVE or COPY.

The numbers above were measured before the CREATE intent and the topic-based rules were added, and run again afterwards:
they were identical, so those changes did not alter the behaviour on these 136 commands.
The sets contain no create commands and no topic-based delete, move or copy commands, so those features have no accuracy figure.

The dev score proves nothing: rules and data were written together. The rules were not changed after seeing the held-out result.
The held-out set was written by the same author (not fully blind).
