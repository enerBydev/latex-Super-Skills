"""Almacén SQLite + FTS5: esquema, documentos, chunks y estadísticas."""

from __future__ import annotations

import sqlite3

from . import config

SCHEMA_VERSION = "2"

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    doc_id     TEXT PRIMARY KEY,
    title      TEXT NOT NULL DEFAULT '',
    kind       TEXT NOT NULL DEFAULT '',
    url        TEXT NOT NULL DEFAULT '',
    license    TEXT NOT NULL DEFAULT '',
    version    TEXT NOT NULL DEFAULT '',
    fetched_at TEXT NOT NULL DEFAULT '',
    sha256     TEXT NOT NULL DEFAULT '',
    path       TEXT NOT NULL DEFAULT '',
    priority   TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS chunks (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id  TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
    seq     INTEGER NOT NULL,
    section TEXT NOT NULL DEFAULT '',
    page    INTEGER NOT NULL DEFAULT 0,
    text    TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS chunks_doc ON chunks(doc_id, seq);

CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    text,
    section,
    doc_id UNINDEXED,
    chunk_id UNINDEXED
);

CREATE TABLE IF NOT EXISTS chunk_embeddings (
    chunk_id   INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
    model      TEXT NOT NULL,
    dim        INTEGER NOT NULL,
    vector     BLOB NOT NULL,
    updated_at TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (chunk_id, model)
);

CREATE INDEX IF NOT EXISTS chunk_embeddings_model ON chunk_embeddings(model);
"""

DOC_DEFAULTS = {
    "title": "",
    "kind": "",
    "url": "",
    "license": "",
    "version": "",
    "fetched_at": "",
    "sha256": "",
    "path": "",
    "priority": "",
}


class StoreError(RuntimeError):
    """Error de almacenamiento o índice."""


def connect(cfg: config.Config) -> sqlite3.Connection:
    """Abre (creando si hace falta) el índice del proyecto."""
    cfg.index_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(cfg.index_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    init_db(conn)
    return conn


def connect_readonly(cfg: config.Config) -> sqlite3.Connection | None:
    """Abre el índice en solo lectura; None si no existe."""
    if not cfg.index_path.is_file():
        return None
    conn = sqlite3.connect(f"file:{cfg.index_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.execute(
        "INSERT INTO meta(key, value) VALUES('schema_version', ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (SCHEMA_VERSION,),
    )
    conn.commit()


def upsert_document(conn: sqlite3.Connection, doc: dict) -> None:
    values = {**DOC_DEFAULTS, **doc}
    conn.execute(
        """
        INSERT INTO documents
            (doc_id, title, kind, url, license, version, fetched_at, sha256, path, priority)
        VALUES
            (:doc_id, :title, :kind, :url, :license, :version, :fetched_at, :sha256, :path, :priority)
        ON CONFLICT(doc_id) DO UPDATE SET
            title=excluded.title, kind=excluded.kind, url=excluded.url,
            license=excluded.license, version=excluded.version,
            fetched_at=excluded.fetched_at, sha256=excluded.sha256,
            path=excluded.path, priority=excluded.priority
        """,
        values,
    )


def replace_chunks(conn: sqlite3.Connection, doc_id: str, chunks: list[dict]) -> int:
    """Reemplaza los chunks de un documento manteniendo FTS sincronizado."""
    old_ids = [row[0] for row in conn.execute("SELECT id FROM chunks WHERE doc_id = ?", (doc_id,))]
    if old_ids:
        conn.executemany("DELETE FROM chunks_fts WHERE rowid = ?", [(row_id,) for row_id in old_ids])
    conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
    for seq, chunk in enumerate(chunks):
        cursor = conn.execute(
            "INSERT INTO chunks(doc_id, seq, section, page, text) VALUES(?, ?, ?, ?, ?)",
            (
                doc_id,
                seq,
                str(chunk.get("section", ""))[:300],
                int(chunk.get("page", 0) or 0),
                chunk["text"],
            ),
        )
        row_id = cursor.lastrowid
        conn.execute(
            "INSERT INTO chunks_fts(rowid, text, section, doc_id, chunk_id) VALUES(?, ?, ?, ?, ?)",
            (row_id, chunk["text"], str(chunk.get("section", ""))[:300], doc_id, row_id),
        )
    return len(chunks)


def delete_document(conn: sqlite3.Connection, doc_id: str) -> int:
    """Elimina un documento con sus chunks, filas FTS y embeddings; devuelve chunks."""
    chunk_ids = [row[0] for row in conn.execute("SELECT id FROM chunks WHERE doc_id = ?", (doc_id,))]
    if chunk_ids:
        conn.executemany(
            "DELETE FROM chunk_embeddings WHERE chunk_id = ?",
            [(row_id,) for row_id in chunk_ids],
        )
        conn.executemany(
            "DELETE FROM chunks_fts WHERE rowid = ?",
            [(row_id,) for row_id in chunk_ids],
        )
    conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
    conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
    return len(chunk_ids)


def get_document(conn: sqlite3.Connection, doc_id: str) -> dict | None:
    row = conn.execute("SELECT * FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
    return dict(row) if row else None


def list_documents(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM documents ORDER BY doc_id").fetchall()
    return [dict(row) for row in rows]


def get_chunks(
    conn: sqlite3.Connection, doc_id: str, section: str | None = None, limit: int = 50
) -> list[dict]:
    sql = "SELECT seq, section, page, text FROM chunks WHERE doc_id = ?"
    params: list = [doc_id]
    if section:
        sql += " AND section LIKE ?"
        params.append(f"%{section}%")
    sql += " ORDER BY seq LIMIT ?"
    params.append(limit)
    return [dict(row) for row in conn.execute(sql, params)]


def has_documents(conn: sqlite3.Connection) -> bool:
    """True si el índice tiene al menos un documento (o False si no es válido)."""
    try:
        row = conn.execute("SELECT 1 FROM documents LIMIT 1").fetchone()
    except sqlite3.DatabaseError:
        return False
    return row is not None


def stats(conn: sqlite3.Connection) -> dict:
    documents = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    kinds = {
        row[0]: row[1]
        for row in conn.execute("SELECT kind, COUNT(*) FROM documents GROUP BY kind ORDER BY kind")
    }
    return {"documents": documents, "chunks": chunks, "by_kind": kinds}


def get_meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO meta(key, value) VALUES(?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, value),
    )


def reset(conn: sqlite3.Connection) -> None:
    conn.executescript(
        "DELETE FROM chunk_embeddings; DELETE FROM chunks_fts; "
        "DELETE FROM chunks; DELETE FROM documents;"
    )
    conn.commit()
