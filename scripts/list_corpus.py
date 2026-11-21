import sqlite3

c = sqlite3.connect("khujifs.db")
rows = c.execute(
    "SELECT f.name, substr(c.text, 1, 70) "
    "FROM files f JOIN chunks c ON c.file_id = f.file_id "
    "WHERE c.chunk_index = 0 ORDER BY f.name"
).fetchall()
for name, text in rows:
    print(name, "|", text)
