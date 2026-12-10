"""Recuperación: saneamiento de consultas, bm25 y citas con procedencia."""

from __future__ import annotations

import re
import sqlite3

from . import store

_TOKEN_RE = re.compile(r"[\wáéíóúüñÁÉÍÓÚÜÑ.\-]+", re.UNICODE)


class SearchError(ValueError):
    """Consulta inválida o índice no disponible."""


def tokens(query: str) -> list[str]:
    found = [token for token in _TOKEN_RE.findall(query or "") if token.strip(".-")]
    if not found:
        raise SearchError("consulta vacía: usa al menos una palabra")
    return found


def build_match(query: str, operator: str = "AND") -> str:
    """Convierte texto libre en una expresión FTS5 segura (términos citados)."""
    quoted = [f'"{token}"' for token in tokens(query)]
    return f" {operator} ".join(quoted)


def _run(conn: sqlite3.Connection, match: str, limit: int) -> list[dict]:
    sql = """
        SELECT c.doc_id AS doc_id,
               d.title AS title,
               d.kind AS kind,
               d.url AS url,
               c.section AS section,
               c.page AS page,
               snippet(chunks_fts, 0, '[', ']', '…', 16) AS snippet,
               bm25(chunks_fts, 1.0, 0.5) AS score
        FROM chunks_fts
        JOIN chunks c ON c.id = chunks_fts.rowid
        JOIN documents d ON d.doc_id = c.doc_id
        WHERE chunks_fts MATCH ?
        ORDER BY score
        LIMIT ?
    """
    try:
        rows = conn.execute(sql, (match, limit)).fetchall()
    except sqlite3.OperationalError as exc:
        raise SearchError(f"consulta FTS inválida: {exc}") from exc
    return [dict(row) for row in rows]


def search(conn: sqlite3.Connection, query: str, limit: int = 10) -> list[dict]:
    """Busca con AND y degrada a OR si no hay resultados."""
    limit = max(1, min(int(limit), 100))
    results = _run(conn, build_match(query, "AND"), limit)
    if not results:
        results = _run(conn, build_match(query, "OR"), limit)
    return results


def dedupe_docs(results: list[dict]) -> list[str]:
    seen: list[str] = []
    for row in results:
        if row["doc_id"] not in seen:
            seen.append(row["doc_id"])
    return seen


def document_bundle(
    conn: sqlite3.Connection, doc_id: str, section: str | None = None, limit: int = 50
) -> dict | None:
    document = store.get_document(conn, doc_id)
    if document is None:
        return None
    return {
        "document": document,
        "section": section,
        "chunks": store.get_chunks(conn, doc_id, section=section, limit=limit),
    }


def citation(conn: sqlite3.Connection, doc_id: str) -> dict | None:
    document = store.get_document(conn, doc_id)
    if document is None:
        return None
    return {
        key: document[key]
        for key in ("doc_id", "title", "kind", "url", "license", "version", "fetched_at", "sha256")
    }
