import argparse
import sys
import time
from pathlib import Path

from khujifs.memory.db import connect
from khujifs.retrieval.dense import build_index, index_db_tag, index_path_for
from khujifs.retrieval.embedder import DEFAULT_MODEL, Embedder

parser = argparse.ArgumentParser()
parser.add_argument("--model", default=DEFAULT_MODEL)
parser.add_argument("--db", default="khujifs.db", help="database to embed (default: khujifs.db)")
args = parser.parse_args()

db = Path(args.db).resolve()
if not db.exists():
    sys.exit(f"Database not found: {db}")

conn = connect(db)
# khujifs.db keeps the legacy index name; every other database gets its own file
path = index_path_for(args.model, db_name=index_db_tag(db))

start = time.time()
count = build_index(conn, Embedder(args.model), path)
print(f"database: {db.name}")
print(f"model: {args.model}")
print(f"embedded {count} chunks in {time.time() - start:.1f}s")
print(f"saved: {path}")
