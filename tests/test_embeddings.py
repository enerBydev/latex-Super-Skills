"""Embeddings híbridos opcionales: degradación, incrementalidad y fusión."""

from __future__ import annotations

import json

import pytest

from kbstack import cli, embeddings, index, search, store


class ToyBackend:
    """Backend determinista de 3 dimensiones para tests (no es un embedding real)."""

    name = "toy"
    model = "toy-3"
    dim = 3

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            low = text.lower()
            vector = [
                float(any(word in low for word in ("table", "tabular", "booktabs"))),
                float(any(word in low for word in ("math", "amsmath", "fraction", "align", "matem"))),
                float(any(word in low for word in ("package", "usepackage", "guide"))),
            ]
            vectors.append(embeddings._normalize(vector))
        return vectors


class FakeClock:
    """Reloj determinista para comprobar el coste acumulado de los builds."""

    def __init__(self, values: list[float]) -> None:
        self._values = iter(values)

    def perf_counter(self) -> float:
        return next(self._values)


def _set_embeddings(project, body: str) -> None:
    path = project / "kb.toml"
    path.write_text(
        path.read_text(encoding="utf-8") + "\n[embeddings]\n" + body, encoding="utf-8"
    )


def test_settings_defaults(cfg):
    settings = embeddings.Settings.from_config(cfg)
    assert settings.enabled is False
    assert settings.backend == "fastembed"
    assert settings.search == "fts"
    assert settings.batch_size == 32


def test_pack_unpack_roundtrip():
    vector = [0.5, -1.25, 3.0]
    blob = embeddings.pack_vector(vector)
    assert embeddings.unpack_vector(blob, len(vector)) == pytest.approx(vector)
    assert len(blob) == 4 * len(vector)


def test_backend_status_never_loads_model(cfg):
    status = embeddings.backend_status(cfg)
    assert status["backend"] == "fastembed"
    assert status["enabled"] is False
    assert isinstance(status["installed"], bool)
    assert status["detail"]


def test_unknown_backend_is_clear():
    settings = embeddings.Settings(enabled=True, backend="no-existe")
    with pytest.raises(embeddings.EmbeddingError, match="desconocido"):
        embeddings.load_backend(settings)


def test_build_is_incremental(cfg, indexed):
    conn = store.connect(cfg)
    try:
        first = embeddings.build(cfg, conn, backend=ToyBackend())
        assert first["embedded"] == first["candidates"] == indexed["chunks"]
        assert first["dim"] == 3
        assert conn.execute("SELECT COUNT(*) FROM chunk_embeddings").fetchone()[0] == indexed["chunks"]

        second = embeddings.build(cfg, conn, backend=ToyBackend())
        assert second["candidates"] == 0
        assert second["embedded"] == 0

        forced = embeddings.build(cfg, conn, backend=ToyBackend(), force=True)
        assert forced["embedded"] == indexed["chunks"]
    finally:
        conn.close()


def _downgrade_to_schema_v1(cfg) -> None:
    """Simula un índice anterior a los embeddings (sin chunk_embeddings)."""
    conn = store.connect(cfg)
    try:
        conn.execute("DROP TABLE chunk_embeddings")
        conn.execute("UPDATE meta SET value = '1' WHERE key = 'schema_version'")
        conn.commit()
    finally:
        conn.close()


def test_build_meta_tracks_total_and_accumulates(cfg, indexed, monkeypatch):
    key = embeddings.model_key(ToyBackend())
    monkeypatch.setattr(
        embeddings, "time", FakeClock([10.0, 10.5, 11.0, 11.25, 12.0, 12.5])
    )
    conn = store.connect(cfg)
    try:
        embeddings.build(cfg, conn, backend=ToyBackend())
        assert store.get_meta(conn, f"embeddings:{key}:chunks") == str(indexed["chunks"])
        assert float(store.get_meta(conn, f"embeddings:{key}:build_seconds")) == pytest.approx(0.5)

        # Un vector borrado equivale a un chunk nuevo pendiente de vectorizar.
        conn.execute(
            "DELETE FROM chunk_embeddings WHERE chunk_id = "
            "(SELECT MIN(chunk_id) FROM chunk_embeddings)"
        )
        conn.commit()
        second = embeddings.build(cfg, conn, backend=ToyBackend())
        assert second["embedded"] == 1
        assert store.get_meta(conn, f"embeddings:{key}:chunks") == str(indexed["chunks"])
        assert float(store.get_meta(conn, f"embeddings:{key}:build_seconds")) == pytest.approx(0.75)

        forced = embeddings.build(cfg, conn, backend=ToyBackend(), force=True)
        assert forced["embedded"] == indexed["chunks"]
        assert store.get_meta(conn, f"embeddings:{key}:chunks") == str(indexed["chunks"])
        assert float(store.get_meta(conn, f"embeddings:{key}:build_seconds")) == pytest.approx(1.25)
    finally:
        conn.close()


def test_schema_v1_degrades_to_fts(cfg, indexed):
    _downgrade_to_schema_v1(cfg)
    conn = store.connect_readonly(cfg)
    try:
        assert not embeddings.has_embedding_table(conn)
        results = embeddings.hybrid_search(conn, "tabularray", ToyBackend(), limit=5)
        assert results
        assert results[0]["doc_id"] == "fixture-doc"
        assert "vector_score" not in results[0]
        data = embeddings.benchmark(cfg, conn, k=5, backend=ToyBackend())
    finally:
        conn.close()
    assert data["hybrid"] is None
    assert "schema v1" in data["warning"]
    assert data["fts"]["status"] == "ok"


def test_cli_search_hybrid_degrades_on_schema_v1(project, cfg, indexed, monkeypatch, capsys):
    _downgrade_to_schema_v1(cfg)
    monkeypatch.setattr(embeddings, "load_backend", lambda *args, **kwargs: ToyBackend())
    assert cli.main(["search", "tabularray", "--hybrid", "--json"]) == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["mode"] == "fts"
    assert data["results"]
    assert "schema v1" in captured.err


def test_hybrid_search_finds_semantic_match(cfg, indexed):
    conn = store.connect(cfg)
    try:
        embeddings.build(cfg, conn, backend=ToyBackend())
        # "matematicas" no aparece en el corpus: FTS5 no devuelve nada.
        assert not search.search(conn, "matematicas")
        results = embeddings.hybrid_search(conn, "matematicas", ToyBackend(), limit=5)
        assert results
        assert results[0]["doc_id"] == "fixture-doc"
        assert "Math" in results[0]["section"]
        assert results[0]["vector_score"] > 0
        assert results[0]["fts_rank"] == 0
    finally:
        conn.close()


def test_fts_default_shape_has_no_chunk_id(conn):
    results = search.search(conn, "tabularray", limit=2)
    assert results
    assert "chunk_id" not in results[0]


def test_hybrid_without_vectors_falls_back_to_fts(cfg, indexed):
    conn = store.connect(cfg)
    try:
        results = embeddings.hybrid_search(conn, "tabularray", ToyBackend(), limit=5)
        assert results
        assert results[0]["doc_id"] == "fixture-doc"
        assert "vector_score" not in results[0]
    finally:
        conn.close()


def test_index_degrades_without_backend(cfg, indexed, monkeypatch):
    monkeypatch.setitem(cfg.data, "embeddings", {"enabled": True, "backend": "inexistente"})
    counts = index.build_index(cfg, force=True, with_embeddings=True)
    assert counts["documents"] == 2
    assert counts["warnings"]
    assert "inexistente" in counts["warnings"][0]
    assert "embeddings" not in counts


def test_cli_index_embeddings_degrades(cli, project):
    _set_embeddings(project, 'enabled = true\nbackend = "inexistente"\n')
    proc = cli(project, "index", "--embeddings", "--json")
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["documents"] == 2
    assert data["warnings"]
    assert "inexistente" in data["warnings"][0]


def test_cli_search_hybrid_degrades(cli, project):
    _set_embeddings(project, 'enabled = true\nbackend = "inexistente"\n')
    assert cli(project, "index", "--json").returncode == 0
    proc = cli(project, "search", "tabularray", "--hybrid", "--json")
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["mode"] == "fts"
    assert data["results"]
    assert "se usa FTS5" in proc.stderr


def test_cli_search_hybrid_with_backend(project, cfg, indexed, monkeypatch, capsys):
    conn = store.connect(cfg)
    try:
        embeddings.build(cfg, conn, backend=ToyBackend())
    finally:
        conn.close()
    monkeypatch.setattr(embeddings, "load_backend", lambda *args, **kwargs: ToyBackend())
    assert cli.main(["search", "matematicas", "--hybrid", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["mode"] == "hybrid"
    assert data["results"][0]["doc_id"] == "fixture-doc"
    assert data["results"][0]["vector_score"] > 0


def test_cli_search_hybrid_without_vectors_warns(project, indexed, monkeypatch, capsys):
    monkeypatch.setattr(embeddings, "load_backend", lambda *args, **kwargs: ToyBackend())
    assert cli.main(["search", "tabularray", "--hybrid", "--json"]) == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["mode"] == "fts"
    assert data["results"]
    assert "no hay embeddings" in captured.err


def test_cli_benchmark_without_backend(cli, project):
    _set_embeddings(project, 'enabled = true\nbackend = "inexistente"\n')
    assert cli(project, "index", "--json").returncode == 0
    proc = cli(project, "benchmark", "--json")
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["hybrid"] is None
    assert data["warning"]
    assert data["fts"]["status"] == "ok"


def test_benchmark_with_toy_backend(cfg, indexed):
    conn = store.connect(cfg)
    try:
        embeddings.build(cfg, conn, backend=ToyBackend())
        data = embeddings.benchmark(cfg, conn, k=5, backend=ToyBackend())
    finally:
        conn.close()
    assert data["warning"] is None
    assert data["hybrid"] is not None
    assert data["embedding"]["dim"] == 3
    assert data["cost"]["chunks"] == indexed["chunks"]
    assert data["fts"]["mean_latency_ms"] >= 0
    assert data["hybrid"]["p95_latency_ms"] >= 0
    assert "recall_at_k" in data["delta"]
