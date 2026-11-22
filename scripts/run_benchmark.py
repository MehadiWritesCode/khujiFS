import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

from khujifs.eval.labels import split_relevant
from khujifs.eval.metrics import mean, recall_at_k, reciprocal_rank
from khujifs.memory.db import connect
from khujifs.nlp.langid import build_detector, make_auto_transform
from khujifs.nlp.translit import expand_query, to_bangla
from khujifs.retrieval.dense import index_path_for, load_index, search_dense
from khujifs.retrieval.embedder import DEFAULT_MODEL, Embedder
from khujifs.retrieval.hybrid import search_hybrid
from khujifs.retrieval.keyword import search_keyword

QUERIES_PATH = Path("datasets/benchmark/queries.csv")
MANIFEST_PATH = Path("datasets/benchmark/corpus_manifest.csv")
TOP_N = 10
LANGUAGES = ("english", "bangla", "banglish", "banglish_variant")
METHOD_NAMES = ("keyword", "dense", "hybrid")
TRANSLIT_MODES = {"none": None, "replace": to_bangla, "expand": expand_query}
TRANSLIT_CHOICES = sorted(TRANSLIT_MODES) + ["auto-replace", "auto-expand"]


def read_csv(path: Path) -> list[dict]:
    # utf-8-sig tolerates the BOM that Windows PowerShell may write
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_queries() -> list[dict]:
    rows = read_csv(QUERIES_PATH)
    for row in rows:
        row["relevant"] = {x.strip() for x in row["relevant_files"].split(";") if x.strip()}
    return rows


def validate(queries: list[dict], file_language: dict[str, str]) -> None:
    ids = [q["query_id"] for q in queries]
    for dup in {i for i in ids if ids.count(i) > 1}:
        print(f"WARNING: duplicate query id {dup}")
    for q in queries:
        if q["language"] not in LANGUAGES:
            print(f"WARNING: {q['query_id']} has unknown language {q['language']}")
        for name in q["relevant"] - set(file_language):
            print(f"WARNING: {q['query_id']} references unknown file {name}")


def make_search(method: str, conn, model_name: str):
    """Return a function (query, limit) -> list of result dicts."""
    if method == "keyword":
        return lambda q, limit: search_keyword(conn, q, limit=limit)

    path = index_path_for(model_name)
    if not path.exists():
        sys.exit(f"No index at {path}. Run: python scripts\\build_embeddings.py --model {model_name}")
    embedder = Embedder(model_name)
    index = load_index(path)
    if method == "dense":
        return lambda q, limit: search_dense(conn, index, embedder, q, limit)
    return lambda q, limit: search_hybrid(conn, index, embedder, q, limit)


def make_transform(mode: str, conn, file_language):
    if mode.startswith("auto-"):
        detector = build_detector(conn, file_language)
        return make_auto_transform(detector, mode.split("-", 1)[1])
    return TRANSLIT_MODES[mode]


def with_translit(search, transform):
    """Apply a query transform (transliteration) before searching."""
    if transform is None:
        return search
    return lambda q, limit: search(transform(q), limit)


def score(ranked: list[str], relevant: set[str]) -> dict:
    return {
        "recall@5": recall_at_k(ranked, relevant, 5),
        "recall@10": recall_at_k(ranked, relevant, 10),
        "mrr": reciprocal_rank(ranked, relevant),
    }


def evaluate(search, queries, file_language, debug) -> dict:
    # results[view][language][metric] -> list of values
    results = {v: defaultdict(lambda: defaultdict(list)) for v in ("any", "same", "cross")}

    for q in queries:
        ranked = [r["name"] for r in search(q["query"], TOP_N)]
        same, cross = split_relevant(q["language"], q["relevant"], file_language)

        views = {"any": q["relevant"], "same": same, "cross": cross}
        for view, relevant in views.items():
            if not relevant:
                continue  # this query has no files of that kind
            for lang in (q["language"], "ALL"):
                for metric, value in score(ranked, relevant).items():
                    results[view][lang][metric].append(value)

        if debug:
            tags = [
                f"{n}{'*S' if n in same else '*C' if n in cross else ''}"
                for n in ranked[:8]
            ]
            print(f"{q['query_id']} [{q['language']}] {q['query']}")
            print(f"   same-language: {sorted(same)}")
            print(f"   cross-language: {sorted(cross)}")
            print(f"   got: {tags}   (*S same, *C cross)")

    return results


def print_view(title: str, view: dict) -> None:
    print(f"\n{title}")
    print(f"{'language':<17} {'n':>3} {'Recall@5':>9} {'Recall@10':>10} {'MRR':>6}")
    for lang in (*LANGUAGES, "ALL"):
        m = view.get(lang)
        if not m:
            continue
        print(
            f"{lang:<17} {len(m['mrr']):>3} "
            f"{mean(m['recall@5']):>9.3f} {mean(m['recall@10']):>10.3f} "
            f"{mean(m['mrr']):>6.3f}"
        )


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", default="keyword", choices=METHOD_NAMES)
    parser.add_argument("--model", default=DEFAULT_MODEL, help="embedding model (dense and hybrid)")
    parser.add_argument("--translit", default="none", choices=TRANSLIT_CHOICES,
                        help="query transliteration; auto-* converts only detected Banglish queries")
    parser.add_argument("--debug", action="store_true", help="show per-query results")
    args = parser.parse_args()

    file_language = {r["file"]: r["language"] for r in read_csv(MANIFEST_PATH)}
    queries = load_queries()
    validate(queries, file_language)

    conn = connect(Path("khujifs.db").resolve())
    transform = make_transform(args.translit, conn, file_language)
    search = with_translit(make_search(args.method, conn, args.model), transform)
    results = evaluate(search, queries, file_language, args.debug)

    label = args.method if args.method == "keyword" else f"{args.method} ({args.model})"
    print(f"\n=== Method: {label}   translit: {args.translit} ===")
    print_view("SAME-LANGUAGE (query and file in the same language)", results["same"])
    print_view("CROSS-LANGUAGE (file in a different language than the query)", results["cross"])
    print_view("ANY (all labelled files, mixed)", results["any"])
    print("\nn = number of queries that have at least one file of that kind.")


if __name__ == "__main__":
    main()
