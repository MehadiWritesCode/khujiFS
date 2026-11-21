import argparse
import time
from pathlib import Path

from khujifs.memory.db import connect
from khujifs.retrieval.dense import build_index, index_path_for
from khujifs.retrieval.embedder import DEFAULT_MODEL, Embedder

parser = argparse.ArgumentParser()
parser.add_argument("--model", default=DEFAULT_MODEL)
args = parser.parse_args()

conn = connect(Path("khujifs.db").resolve())
path = index_path_for(args.model)

start = time.time()
count = build_index(conn, Embedder(args.model), path)
print(f"model: {args.model}")
print(f"embedded {count} chunks in {time.time() - start:.1f}s")
print(f"saved: {path}")
