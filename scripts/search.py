import sys
from pathlib import Path

from khujifs.memory.db import connect
from khujifs.retrieval.keyword import search_keyword

conn = connect(Path("khujifs.db").resolve())
query = " ".join(sys.argv[1:])
for i, r in enumerate(search_keyword(conn, query), 1):
    print(f"{i}. {r['name']}  ({r['path']})")
    print(f"   {r['snippet']}")
