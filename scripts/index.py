from pathlib import Path

from khujifs.memory.db import connect
from khujifs.indexing.indexer import index_content

conn = connect(Path('khujifs.db').resolve())
print(index_content(conn))
