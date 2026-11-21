import argparse
import sys
from pathlib import Path

from khujifs.eval.metrics import mean
from khujifs.memory.db import connect
from khujifs.retrieval.dense import index_path_for, load_index, search_dense
from khujifs.retrieval.embedder import Embedder
from khujifs.retrieval.hybrid import search_hybrid
from khujifs.retrieval.keyword import search_keyword

# importing from run_benchmark works because both scripts live in the same folder
from run_benchmark import MANIFEST_PATH, TOP_N, evaluate, load_queries, read_csv

# (label, keyword_weight, dense_weight)
CONFIGS = [
    ("hybrid 1:1", 1.0, 1.0),
    ("hybrid 1:2", 1.0, 2.0),
    ("hybrid 1:3", 1.0, 3.0),
    ("hybrid 1:5", 1.0, 5.0),
]


def summarize(results: dict) -> tuple:
    def cell(view, metric):
        m = results[view].get("ALL")
        return mean(m[metric]) if m else 0.0

    return (
        cell("same", "recall@5"), cell("same", "mrr"),
        cell("cross", "recall@5"), cell("cross", "mrr"),
    )


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="intfloat/multilingual-e5-small")
    args = parser.parse_args()

    file_language = {r["file"]: r["language"] for r in read_csv(MANIFEST_PATH)}
    queries = load_queries()
    conn = connect(Path("khujifs.db").resolve())

    path = index_path_for(args.model)
    if not path.exists():
        sys.exit(f"No index at {path}. Run build_embeddings.py first.")
    embedder = Embedder(args.model)
    index = load_index(path)

    rows = [
        ("keyword only", lambda q, n: search_keyword(conn, q, limit=n)),
        ("dense only", lambda q, n: search_dense(conn, index, embedder, q, n)),
    ]
    for label, kw, dw in CONFIGS:
        rows.append((
            label,
            lambda q, n, kw=kw, dw=dw: search_hybrid(
                conn, index, embedder, q, n, keyword_weight=kw, dense_weight=dw
            ),
        ))

    print(f"model: {args.model}   (ALL queries; same/cross = language of relevant files)")
    print(f"{'method':<14} {'SAME R@5':>9} {'SAME MRR':>9} {'CROSS R@5':>10} {'CROSS MRR':>10}")
    for label, search in rows:
        s_r5, s_mrr, c_r5, c_mrr = summarize(evaluate(search, queries, file_language, False))
        print(f"{label:<14} {s_r5:>9.3f} {s_mrr:>9.3f} {c_r5:>10.3f} {c_mrr:>10.3f}")


if __name__ == "__main__":
    main()
