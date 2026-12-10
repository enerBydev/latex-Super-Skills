"""Almacén SQLite/FTS5."""

from __future__ import annotations

from kbstack import store


def test_schema_and_crud(cfg):
    conn = store.connect(cfg)
    try:
        store.upsert_document(conn, {"doc_id": "d1", "title": "Doc 1", "sha256": "a"})
        assert store.replace_chunks(
            conn, "d1", [{"section": "s1", "page": 1, "text": "hola mundo"}]
        ) == 1
        stats = store.stats(conn)
        assert stats["documents"] == 1
        assert stats["chunks"] == 1

        store.replace_chunks(conn, "d1", [{"section": "s2", "page": 2, "text": "otra cosa"}])
        assert conn.execute("SELECT COUNT(*) FROM chunks_fts").fetchone()[0] == 1
        chunks = store.get_chunks(conn, "d1", section="s2")
        assert len(chunks) == 1
        assert chunks[0]["page"] == 2

        document = store.get_document(conn, "d1")
        assert document["title"] == "Doc 1"

        store.set_meta(conn, "built_at", "2026-12-10T00:00:00Z")
        assert store.get_meta(conn, "built_at") == "2026-12-10T00:00:00Z"

        store.reset(conn)
        assert store.stats(conn)["documents"] == 0
    finally:
        conn.close()


def test_readonly_returns_none_without_index(cfg):
    assert store.connect_readonly(cfg) is None


def test_readonly_after_connect(cfg):
    store.connect(cfg).close()
    conn = store.connect_readonly(cfg)
    assert conn is not None
    assert store.stats(conn)["documents"] == 0
    conn.close()
