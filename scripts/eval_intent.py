import argparse
import csv
import sys
from collections import Counter

from khujifs.nlp.intent import classify

INTENTS = ["SEARCH", "LOCATE", "DELETE", "MOVE", "COPY", "UNKNOWN"]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default="datasets/intent/commands.csv")
    args = parser.parse_args()

    with open(args.file, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    confusion = Counter()
    by_lang = {}
    delete_false_positives = []
    for row in rows:
        got = classify(row["text"]).intent
        gold = row["intent"]
        confusion[(gold, got)] += 1
        hit, total = by_lang.get(row["language"], (0, 0))
        by_lang[row["language"]] = (hit + (got == gold), total + 1)
        if got != gold:
            print(f"MISS [{row['language']}] {row['text']!r}: expected {gold}, got {got}")
        if got == "DELETE" and gold != "DELETE":
            delete_false_positives.append(row["text"])

    total = len(rows)
    correct = sum(v for (g, p), v in confusion.items() if g == p)
    print(f"\naccuracy: {correct}/{total} = {correct / total:.3f}")
    for lang, (hit, n) in sorted(by_lang.items()):
        print(f"  {lang:<9} {hit}/{n} = {hit / n:.3f}")

    print(f"\n{'intent':<8} {'n':>3} {'precision':>10} {'recall':>8}")
    for intent in INTENTS:
        n = sum(v for (g, _), v in confusion.items() if g == intent)
        predicted = sum(v for (_, p), v in confusion.items() if p == intent)
        tp = confusion[(intent, intent)]
        precision = tp / predicted if predicted else 0.0
        recall = tp / n if n else 0.0
        print(f"{intent:<8} {n:>3} {precision:>10.3f} {recall:>8.3f}")

    print(f"\nDELETE false positives: {len(delete_false_positives)}  (this number must stay 0)")
    for text in delete_false_positives:
        print("   ", text)


if __name__ == "__main__":
    main()
