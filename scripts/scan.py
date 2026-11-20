import sys
from pathlib import Path

from khujifs.memory.db import connect
from khujifs.indexing.scanner import scan_root

DB_PATH = Path('khujifs.db').resolve()

conn = connect(DB_PATH)
print(scan_root(conn, sys.argv[1], exclude_paths=[DB_PATH]))
