import sys
from collections import Counter, defaultdict
from pathlib import Path

from khujifs.memory.db import connect
from khujifs.nlp.langid import build_detector, detect_language
from run_benchmark import MANIFEST_PATH, load_queries, read_csv

sys.stdout.reconfigure(encoding="utf-8")
file_language = {r["file"]: r["language"] for r in read_csv(MANIFEST_PATH)}
conn = connect(Path("khujifs.db").resolve())
detector = build_detector(conn, file_language)

EXPECTED = {"english": "english", "bangla": "bangla",
            "banglish": "banglish", "banglish_variant": "banglish"}
confusion = defaultdict(Counter)
for q in load_queries():
    got = detect_language(q["query"], detector)
    confusion[q["language"]][got] += 1
    if got != EXPECTED[q["language"]]:
        print(f"MISS {q['query_id']} [{q['language']}] {q['query']!r} -> {got}")

print()
for lang, counts in confusion.items():
    right = counts[EXPECTED[lang]]
    print(f"{lang:<17} correct {right}/{sum(counts.values())}   {dict(counts)}")
