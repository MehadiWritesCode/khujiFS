import csv
import sys

from khujifs.nlp.translit import to_bangla

sys.stdout.reconfigure(encoding="utf-8")
with open("datasets/benchmark/queries.csv", encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        if row["language"].startswith("banglish"):
            print(f"{row['query_id']:8} {row['query']:<40} -> {to_bangla(row['query'])}")
