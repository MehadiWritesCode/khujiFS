import sys
from pathlib import Path

from khujifs.memory.db import connect
from khujifs.retrieval.filename import search_filename

sys.stdout.reconfigure(encoding="utf-8")
conn = connect(Path("khujifs.db").resolve())
results = search_filename(conn, " ".join(sys.argv[1:]))
if not results:
    print("No file found.")
for i, r in enumerate(results, 1):
    print(f"{i}. {r['name']}  ({r['path']})")
