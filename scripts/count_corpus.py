import sqlite3
from collections import Counter

BANGLISH_HINTS = {
    "ebong", "korle", "kore", "hoy", "ache", "amar", "bhalo", "valo",
    "jibon", "manush", "manusher", "niyomito", "bishoy", "shohoje",
    "ekta", "jonno", "theke", "kora", "korte", "hobe", "nai", "ar",
    "ta", "dao", "khuje", "porashona", "shikkha", "unnoyon", "bujhte",
    "somoy", "protidin", "notun", "onek", "ei", "ki", "na",
}


def detect(text: str) -> str:
    bangla = sum(1 for ch in text if "\u0980" <= ch <= "\u09ff")
    letters = sum(1 for ch in text if ch.isalpha())
    if letters == 0:
        return "empty"
    if bangla / letters > 0.3:
        return "bangla"
    words = [w.strip(".,;:!?()#*-").lower() for w in text.split()]
    hits = sum(1 for w in words if w in BANGLISH_HINTS)
    return "banglish" if hits / max(len(words), 1) > 0.06 else "english"


c = sqlite3.connect("khujifs.db")
rows = c.execute(
    "SELECT f.name, f.extension, "
    "(SELECT group_concat(text, ' ') FROM "
    "(SELECT text FROM chunks WHERE file_id = f.file_id "
    "ORDER BY chunk_index LIMIT 3)) "
    "FROM files f WHERE f.status = 'active' ORDER BY f.name"
).fetchall()

counts = Counter()
by_lang = {"bangla": [], "banglish": [], "english": [], "empty": []}
for name, ext, text in rows:
    lang = detect(text or "")
    counts[lang] += 1
    by_lang[lang].append(name)

print("TOTAL:", len(rows))
for lang in ("english", "bangla", "banglish", "empty"):
    print(f"\n{lang.upper()} ({counts[lang]}):")
    print("  " + ", ".join(by_lang[lang]))

print("\nBY FORMAT:")
fmt = Counter(ext for _, ext, _ in rows)
for ext, n in fmt.most_common():
    print(f"  {ext}: {n}")
