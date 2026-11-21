import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

from khujifs.eval.metrics import hit_at_k, mean, recall_at_k, reciprocal_rank
from khujifs.memory.db import connect
from khujifs.retrieval.keyword import search_keyword

QUERIES_PATH = Path("datasets/benchmark/queries.csv")
MANIFEST_PATH = Path("datasets/benchmark/corpus_manifest.csv")
TOP_N = 10

# retrieval methods to compare; dense and hybrid will be added here later
METHODS = {
    "keyword": lambda conn, q, limit: search_keyword(conn, q, limit=limit),
}


def read_csv(path: Path) -> list[dict]:
    # utf-8-sig tolerates the BOM that Windows PowerShell may write
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_queries() -> list[dict]:
    rows = read_csv(QUERIES_PATH)
    for row in rows:
        row["relevant"] = {x.strip() for x in row["relevant_files"].split(";") if x.strip()}
    return rows


def validate(queries: list[dict]) -> None:
    known = {r["file"] for r in read_csv(MANIFEST_PATH)}
    for q in queries:
        for name in q["relevant"] - known:
            print(f"WARNING: {q['query_id']} references unknown file {name}")


def evaluate(conn, queries: list[dict], method: str, debug: bool) -> dict:
    search = METHODS[method]
    per_lang = defaultdict(lambda: defaultdict(list))

    for q in queries:
        ranked = [r["name"] for r in search(conn, q["query"], TOP_N)]
        scores = {
            "recall@5": recall_at_k(ranked, q["relevant"], 5),
            "recall@10": recall_at_k(ranked, q["relevant"], 10),
            "hit@5": hit_at_k(ranked, q["relevant"], 5),
            "mrr": reciprocal_rank(ranked, q["relevant"]),
        }
        for lang in (q["language"], "ALL"):
            for metric, value in scores.items():
                per_lang[lang][metric].append(value)

        if debug:
            marks = [f"{n}{'*' if n in q['relevant'] else ''}" for n in ranked[:8]]
            print(f"{q['query_id']} [{q['language']}] {q['query']}")
            print(f"   expected: {sorted(q['relevant'])}")
            print(f"   got:      {marks}   (* = labelled relevant)")
            print(f"   RR={scores['mrr']:.2f}  R@5={scores['recall@5']:.2f}")

    return per_lang


def print_table(method: str, per_lang: dict) -> None:
    print(f"\nMethod: {method}")
    print(f"{'language':<10} {'n':>3} {'Recall@5':>9} {'Recall@10':>10} {'Hit@5':>7} {'MRR':>6}")
    for lang in ("english", "bangla", "banglish", "ALL"):
        m = per_lang.get(lang)
        if not m:
            continue
        print(
            f"{lang:<10} {len(m['mrr']):>3} "
            f"{mean(m['recall@5']):>9.3f} {mean(m['recall@10']):>10.3f} "
            f"{mean(m['hit@5']):>7.3f} {mean(m['mrr']):>6.3f}"
        )


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", default="keyword", choices=sorted(METHODS))
    parser.add_argument("--debug", action="store_true", help="show per-query results")
    args = parser.parse_args()

    queries = load_queries()
    validate(queries)
    conn = connect(Path("khujifs.db").resolve())
    per_lang = evaluate(conn, queries, args.method, args.debug)
    print_table(args.method, per_lang)


if __name__ == "__main__":
    main()
