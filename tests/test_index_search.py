"""Indexación incremental y recuperación."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from kbstack import config, fetch, index, registry, search, store


def test_build_index(indexed):
    assert indexed["documents"] == 2
    assert indexed["chunks"] >= 2
    assert indexed["errors"] == []


def test_incremental_skips_unchanged(cfg, indexed):
    counts = index.build_index(cfg)
    assert counts["skipped"] == 2
    assert counts["documents"] == 0


def test_force_reindexes(cfg, indexed):
    counts = index.build_index(cfg, force=True)
    assert counts["documents"] == 2


def test_search_returns_best_chunk(conn):
    results = search.search(conn, "tabularray", limit=5)
    assert results
    assert results[0]["doc_id"] == "fixture-doc"
    assert "tabularray" in results[0]["snippet"].lower()


def test_search_falls_back_to_or(conn):
    # Los dos términos están en chunks distintos: AND no puede, OR sí.
    results = search.search(conn, "tabularray fractions", limit=5)
    assert results
    assert results[0]["doc_id"] == "fixture-doc"


def test_empty_query_raises(conn):
    with pytest.raises(search.SearchError):
        search.search(conn, "   ")


def test_bundle_and_citation(conn):
    bundle = search.document_bundle(conn, "fixture-doc", section="Math")
    assert bundle is not None
    assert bundle["document"]["doc_id"] == "fixture-doc"
    assert bundle["chunks"]
    assert all("Math" in chunk["section"] for chunk in bundle["chunks"])
    assert search.document_bundle(conn, "no-existe") is None

    citation = search.citation(conn, "fixture-doc")
    assert citation is not None
    assert citation["url"].startswith("https://")
    assert citation["license"] == "CC-BY-4.0"
    assert search.citation(conn, "no-existe") is None


def test_local_documents_are_indexed(conn):
    doc_ids = [document["doc_id"] for document in store.list_documents(conn)]
    assert any(doc_id.startswith("texlive-local/") for doc_id in doc_ids)


def test_local_limit_precedence(cfg, monkeypatch):
    """Un --limit explícito anula el lock; 0 es sin tope y sin lock manda el default."""
    sources = registry.load_registry(cfg)
    lock = registry.load_lock(cfg)
    entry = lock["sources"]["fixture-local"]
    root = Path(entry["root"])
    for name in ("a.txt", "b.txt"):
        (root / name).write_text("contenido local\n", encoding="utf-8")
    only = {"fixture-local"}

    # El lock guarda limit=10: caben los tres archivos.
    assert len(index.collect_candidates(cfg, sources, lock, only=only)) == 3
    # Un --limit explícito manda sobre el lock.
    assert len(index.collect_candidates(cfg, sources, lock, only=only, local_limit=2)) == 2
    # 0 significa sin tope, incluso con un lock más restrictivo.
    entry["limit"] = 1
    assert len(index.collect_candidates(cfg, sources, lock, only=only)) == 1
    assert len(index.collect_candidates(cfg, sources, lock, only=only, local_limit=0)) == 3
    # Un 0 guardado en el lock también significa sin tope (no cae al default).
    entry["limit"] = 0
    monkeypatch.setattr(fetch, "DEFAULT_LOCAL_LIMIT", 1)
    assert len(index.collect_candidates(cfg, sources, lock, only=only)) == 3
    # Sin límite guardado se aplica el default calibrado.
    del entry["limit"]
    assert len(index.collect_candidates(cfg, sources, lock, only=only)) == 1

def test_dedupe_docs_preserves_order():
    rows = [{"doc_id": "a"}, {"doc_id": "b"}, {"doc_id": "a"}]
    assert search.dedupe_docs(rows) == ["a", "b"]


def test_search_invalid_fts_raises(conn):
    with pytest.raises(search.SearchError):
        search._run(conn, "NEAR(", 5)


def test_collect_candidates_edge_cases(cfg, tmp_path):
    sources = registry.load_registry(cfg)
    lock = registry.load_lock(cfg)
    lock["sources"]["fixture-local"] = {"origin": "local"}
    assert index.collect_candidates(cfg, sources, lock, only={"fixture-local"}) == []
    lock["sources"]["fixture-local"] = {"origin": "local", "root": str(tmp_path / "no-dir")}
    assert index.collect_candidates(cfg, sources, lock, only={"fixture-local"}) == []
    lock["sources"]["fixture-book"] = {"path": "corpus/raw/fixture-doc/manual.txt"}
    assert index.collect_candidates(cfg, sources, lock, only={"fixture-book"}) == []
    lock["sources"]["fixture-doc"] = {"status": "fetched"}
    assert index.collect_candidates(cfg, sources, lock, only={"fixture-doc"}) == []
    lock["sources"]["fixture-doc"] = {"path": "corpus/raw/fixture-doc/no-existe.txt"}
    assert index.collect_candidates(cfg, sources, lock, only={"fixture-doc"}) == []


def test_build_index_empty_document(cfg):
    raw = cfg.root / "corpus" / "raw" / "fixture-doc" / "vacio.txt"
    raw.write_text("   \n", encoding="utf-8")
    lock = registry.load_lock(cfg)
    lock["sources"]["fixture-doc"]["path"] = "corpus/raw/fixture-doc/vacio.txt"
    registry.save_lock(cfg, lock)
    counts = index.build_index(cfg)
    assert counts["errors"]


def test_build_index_no_chunks(cfg, monkeypatch):
    monkeypatch.setattr(index.normalize, "chunk_text", lambda text: [])
    counts = index.build_index(cfg)
    assert counts["errors"]



def test_reindex_prunes_documents_no_longer_in_corpus(cfg, indexed):
    conn = store.connect_readonly(cfg)
    try:
        assert "fixture-doc" in {document["doc_id"] for document in store.list_documents(conn)}
    finally:
        conn.close()
    (cfg.root / "corpus" / "raw" / "fixture-doc" / "manual.txt").unlink()

    counts = index.build_index(cfg)
    assert counts["pruning"]["applied"] is True
    assert counts["pruned"]["documents"] == 1
    assert counts["pruned"]["chunks"] >= 1
    assert counts["errors"] == []

    conn = store.connect_readonly(cfg)
    try:
        doc_ids = {document["doc_id"] for document in store.list_documents(conn)}
        assert "fixture-doc" not in doc_ids
        assert not search.search(conn, "tabularray")
        fts_rows = conn.execute(
            "SELECT COUNT(*) FROM chunks_fts WHERE doc_id = 'fixture-doc'"
        ).fetchone()[0]
        assert fts_rows == 0
    finally:
        conn.close()


def test_reindex_prunes_embeddings_of_removed_chunks(cfg, indexed):
    conn = store.connect(cfg)
    try:
        chunk_id = conn.execute(
            "SELECT id FROM chunks WHERE doc_id = 'fixture-doc' ORDER BY id LIMIT 1"
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO chunk_embeddings(chunk_id, model, dim, vector, updated_at) "
            "VALUES(?, 'toy', 2, X'0000', '')",
            (chunk_id,),
        )
        conn.commit()
    finally:
        conn.close()
    (cfg.root / "corpus" / "raw" / "fixture-doc" / "manual.txt").unlink()

    counts = index.build_index(cfg)
    assert counts["pruned"]["documents"] == 1

    conn = store.connect_readonly(cfg)
    try:
        assert conn.execute("SELECT COUNT(*) FROM chunk_embeddings").fetchone()[0] == 0
        orphan = conn.execute(
            "SELECT COUNT(*) FROM chunk_embeddings e "
            "LEFT JOIN chunks c ON c.id = e.chunk_id WHERE c.id IS NULL"
        ).fetchone()[0]
        assert orphan == 0
    finally:
        conn.close()


def test_partial_reindex_does_not_prune_other_documents(cfg, indexed):
    counts = index.build_index(cfg, only={"fixture-doc"})
    assert counts["pruning"]["applied"] is False
    assert counts["pruned"] == {"documents": 0, "chunks": 0}
    conn = store.connect_readonly(cfg)
    try:
        assert any(
            document["doc_id"].startswith("texlive-local/")
            for document in store.list_documents(conn)
        )
    finally:
        conn.close()



def _local_root(cfg) -> Path:
    return Path(registry.load_lock(cfg)["sources"]["fixture-local"]["root"])


def test_reindex_with_lock_limit_does_not_prune(cfg, project):
    root = _local_root(cfg)
    for name in ("a.txt", "b.txt"):
        (root / name).write_text("contenido local\n", encoding="utf-8")
    index.build_index(cfg, local_limit=0)

    lock = registry.load_lock(cfg)
    lock["sources"]["fixture-local"]["limit"] = 1
    registry.save_lock(cfg, lock)

    counts = index.build_index(cfg)
    assert counts["pruning"]["applied"] is False
    assert counts["pruned"] == {"documents": 0, "chunks": 0}

    conn = store.connect_readonly(cfg)
    try:
        local_ids = [
            document["doc_id"]
            for document in store.list_documents(conn)
            if document["doc_id"].startswith("texlive-local/")
        ]
        assert len(local_ids) == 3
    finally:
        conn.close()


def test_cli_index_limit_does_not_prune(cli, project):
    lock = json.loads((project / "sources" / "sources.lock.json").read_text(encoding="utf-8"))
    root = Path(lock["sources"]["fixture-local"]["root"])
    (root / "a.txt").write_text("contenido local\n", encoding="utf-8")

    first = json.loads(cli(project, "index", "--limit", "0", "--json").stdout)
    assert first["pruned"] == {"documents": 0, "chunks": 0}

    counts = json.loads(cli(project, "index", "--limit", "1", "--json").stdout)
    assert counts["pruning"]["applied"] is False
    assert counts["pruned"] == {"documents": 0, "chunks": 0}

    conn = store.connect_readonly(config.load(project))
    try:
        local_ids = [
            document["doc_id"]
            for document in store.list_documents(conn)
            if document["doc_id"].startswith("texlive-local/")
        ]
        assert len(local_ids) == 2
    finally:
        conn.close()


def test_repeated_full_reindex_prunes_zero(cfg, indexed):
    counts = index.build_index(cfg)
    assert counts["pruning"]["applied"] is True
    assert counts["pruned"] == {"documents": 0, "chunks": 0}
