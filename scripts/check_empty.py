import sqlite3

c = sqlite3.connect("khujifs.db")
rows = c.execute(
    "SELECT f.name, COUNT(c.chunk_id) "
    "FROM files f LEFT JOIN chunks c ON c.file_id = f.file_id "
    "WHERE f.name IN ('doc07.pdf', 'doc27.pdf', 'doc29.pdf') "
    "GROUP BY f.name"
).fetchall()
for name, n in rows:
    print(name, "->", n, "chunks")
