import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS index_roots (
    root_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    path        TEXT NOT NULL UNIQUE,
    enabled     INTEGER NOT NULL DEFAULT 1,
    last_scan   TEXT
);

CREATE TABLE IF NOT EXISTS files (
    file_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    root_id        INTEGER NOT NULL REFERENCES index_roots(root_id),
    current_path   TEXT NOT NULL UNIQUE,
    name           TEXT NOT NULL,
    extension      TEXT NOT NULL,
    size           INTEGER NOT NULL,
    modified_at    REAL NOT NULL,
    status         TEXT NOT NULL DEFAULT 'active',
    indexed_mtime  REAL
);

CREATE INDEX IF NOT EXISTS idx_files_name ON files(name);
CREATE INDEX IF NOT EXISTS idx_files_ext ON files(extension);
CREATE INDEX IF NOT EXISTS idx_files_root ON files(root_id);

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id     INTEGER NOT NULL REFERENCES files(file_id),
    chunk_index INTEGER NOT NULL,
    text        TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chunks_file ON chunks(file_id);

-- external-content FTS5 table: rowid equals chunks.chunk_id
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    text,
    content='chunks',
    content_rowid='chunk_id',
    tokenize="unicode61 remove_diacritics 0 categories 'L* N* Mn Mc Co'"
);

CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
    INSERT INTO chunks_fts(rowid, text) VALUES (new.chunk_id, new.text);
END;

CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, text)
    VALUES ('delete', old.chunk_id, old.text);
END;
"""


def _migrate(conn: sqlite3.Connection) -> None:
    # add the indexed_mtime column to databases created in step 1
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(files)")}
    if "indexed_mtime" not in cols:
        conn.execute("ALTER TABLE files ADD COLUMN indexed_mtime REAL")
        conn.commit()


def connect(db_path: str | Path = "khujifs.db") -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    _migrate(conn)
    return conn


def add_root(conn: sqlite3.Connection, path: str) -> int:
    conn.execute("INSERT OR IGNORE INTO index_roots(path) VALUES (?)", (path,))
    conn.commit()
    row = conn.execute(
        "SELECT root_id FROM index_roots WHERE path = ?", (path,)
    ).fetchone()
    return row["root_id"]
