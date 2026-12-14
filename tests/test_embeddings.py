"""Embeddings híbridos opcionales: degradación, incrementalidad y fusión."""

from __future__ import annotations

import json
import sys
import types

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


def test_cli_search_hybrid_degrades_on_model_value_error(project, indexed, monkeypatch, capsys):
    _set_embeddings(project, 'enabled = true\nbackend = "value-error"\n')
    monkeypatch.setitem(embeddings.BACKENDS, "value-error", ValueErrorBackend)
    assert cli.main(["search", "tabularray", "--hybrid", "--json"]) == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["mode"] == "fts"
    assert data["results"]
    assert "se usa FTS5" in captured.err
    assert "no se pudo cargar el modelo" in captured.err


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


def test_index_degrades_on_model_value_error(cfg, indexed, monkeypatch):
    monkeypatch.setitem(cfg.data, "embeddings", {"enabled": True, "backend": "value-error"})
    monkeypatch.setitem(embeddings.BACKENDS, "value-error", ValueErrorBackend)
    counts = index.build_index(cfg, force=True, with_embeddings=True)
    assert counts["documents"] == 2
    assert counts["warnings"]
    assert "no se pudo cargar el modelo" in counts["warnings"][0]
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


def test_benchmark_degrades_on_model_value_error(cfg, indexed, monkeypatch):
    monkeypatch.setitem(cfg.data, "embeddings", {"enabled": True, "backend": "value-error"})
    monkeypatch.setitem(embeddings.BACKENDS, "value-error", ValueErrorBackend)
    conn = store.connect(cfg)
    try:
        data = embeddings.benchmark(cfg, conn, k=5)
    finally:
        conn.close()
    assert data["hybrid"] is None
    assert "no se pudo cargar el modelo" in data["warning"]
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


class ToyBackend2(ToyBackend):
    """Mismo nombre y modelo que ToyBackend, pero otra dimensión."""

    dim = 2

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


class BrokenBackend(ToyBackend):
    def encode(self, texts: list[str]) -> list[list[float]]:
        return []


class ValueErrorBackend:
    """Backend falso cuyo modelo no carga: imita el ValueError de FastEmbed."""

    name = "value-error"
    model = "roto"
    dim = 1

    def __init__(self, model: str) -> None:
        raise ValueError(f"modelo no disponible: {model}")


def test_normalize_zero_vector():
    assert embeddings._normalize([0.0, 0.0]) == [0.0, 0.0]


def test_fastembed_backend_uses_module(monkeypatch):
    class FakeTextEmbedding:
        embedding_size = 3

        def __init__(self, model_name):
            self.model_name = model_name

        def embed(self, texts):
            return iter([[3.0, 4.0, 0.0] for _ in texts])

    module = types.SimpleNamespace(TextEmbedding=FakeTextEmbedding)
    monkeypatch.setitem(sys.modules, "fastembed", module)

    backend = embeddings._FastEmbedBackend("modelo-falso")

    assert backend.dim == 3
    assert backend.encode(["x"])[0] == pytest.approx([0.6, 0.8, 0.0])


def test_fastembed_backend_without_module(monkeypatch):
    monkeypatch.setitem(sys.modules, "fastembed", None)

    with pytest.raises(embeddings.EmbeddingError, match="no instalado"):
        embeddings._FastEmbedBackend("modelo")


def test_sentence_transformers_backend_uses_module(monkeypatch):
    class FakeSentenceTransformer:
        def __init__(self, model):
            self.model = model

        def get_sentence_embedding_dimension(self):
            return 2

        def encode(self, texts, convert_to_numpy=True, show_progress_bar=False):  # noqa: ARG002
            return [[1.0, 1.0] for _ in texts]

    module = types.SimpleNamespace(SentenceTransformer=FakeSentenceTransformer)
    monkeypatch.setitem(sys.modules, "sentence_transformers", module)

    backend = embeddings._SentenceTransformersBackend("modelo-falso")

    assert backend.dim == 2
    assert backend.encode(["x"])[0] == pytest.approx([0.70710678, 0.70710678])


def test_sentence_transformers_backend_without_module(monkeypatch):
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)

    with pytest.raises(embeddings.EmbeddingError, match="no instalado"):
        embeddings._SentenceTransformersBackend("modelo")


def test_load_backend_passes_model_override(monkeypatch):
    class FakeBackend:
        name = "fake"
        dim = 1

        def __init__(self, model):
            self.model = model

    monkeypatch.setitem(embeddings.BACKENDS, "fake", FakeBackend)

    assert embeddings.load_backend(embeddings.Settings(backend="fake", model="m1")).model == "m1"
    assert embeddings.load_backend(embeddings.Settings(backend="fake"), model="m2").model == "m2"


def test_load_backend_wraps_model_value_error(monkeypatch):
    monkeypatch.setitem(embeddings.BACKENDS, "value-error", ValueErrorBackend)

    with pytest.raises(embeddings.EmbeddingError, match="no se pudo cargar el modelo") as info:
        embeddings.load_backend(embeddings.Settings(backend="value-error", model="no-existe"))

    assert isinstance(info.value.__cause__, ValueError)
    assert "no-existe" in str(info.value)


def test_backend_status_reports_installed_detail(cfg, monkeypatch):
    monkeypatch.setattr(embeddings.importlib.util, "find_spec", lambda name: object())

    status = embeddings.backend_status(cfg)

    assert status["installed"] is True
    assert "instalado" in status["detail"]


def test_build_rebuilds_on_dimension_change(cfg, indexed):
    conn = store.connect(cfg)
    try:
        embeddings.build(cfg, conn, backend=ToyBackend())
        changed = embeddings.build(cfg, conn, backend=ToyBackend2())
        dims = {row[0] for row in conn.execute("SELECT DISTINCT dim FROM chunk_embeddings")}
    finally:
        conn.close()
    assert changed["dim"] == 2
    assert changed["embedded"] == indexed["chunks"]
    assert dims == {2}


def test_build_ignores_invalid_previous_seconds(cfg, indexed):
    key = embeddings.model_key(ToyBackend())
    conn = store.connect(cfg)
    try:
        store.set_meta(conn, f"embeddings:{key}:build_seconds", "no-numero")
        conn.commit()
        data = embeddings.build(cfg, conn, backend=ToyBackend())
        seconds = float(store.get_meta(conn, f"embeddings:{key}:build_seconds"))
    finally:
        conn.close()
    assert data["embedded"] == indexed["chunks"]
    assert seconds >= 0


def test_build_rejects_incomplete_backend_output(cfg, indexed):
    conn = store.connect(cfg)
    try:
        with pytest.raises(embeddings.EmbeddingError, match="vectores"):
            embeddings.build(cfg, conn, backend=BrokenBackend())
    finally:
        conn.close()


def test_build_reports_progress(cfg, indexed):
    progress: list[tuple[int, int]] = []
    conn = store.connect(cfg)
    try:
        embeddings.build(
            cfg,
            conn,
            backend=ToyBackend(),
            batch_size=2,
            progress=lambda done, total: progress.append((done, total)),
        )
    finally:
        conn.close()
    assert progress
    assert progress[-1] == (indexed["chunks"], indexed["chunks"])
    assert progress[0][0] <= progress[0][1]


def test_snippet_centers_on_found_token():
    text = "prefijo " * 30 + "tabularray al final"

    snippet = embeddings._snippet(text, "tabularray")

    assert "tabularray" in snippet
    assert snippet.startswith("…")


def test_hybrid_search_skips_dangling_embedding(cfg, indexed):
    conn = store.connect(cfg)
    try:
        embeddings.build(cfg, conn, backend=ToyBackend())
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute(
            "INSERT INTO chunk_embeddings(chunk_id, model, dim, vector, updated_at) "
            "VALUES(?, ?, ?, ?, '')",
            (999999, embeddings.model_key(ToyBackend()), 3, embeddings.pack_vector([0.0, 1.0, 0.0])),
        )
        conn.commit()
        results = embeddings.hybrid_search(conn, "matematicas", ToyBackend(), limit=5)
    finally:
        conn.close()
    assert results
    assert all(row["chunk_id"] != 999999 for row in results)


def test_benchmark_warns_when_embeddings_not_indexed(cfg, indexed):
    conn = store.connect(cfg)
    try:
        data = embeddings.benchmark(cfg, conn, k=5, backend=ToyBackend())
    finally:
        conn.close()
    assert data["hybrid"] is None
    assert "no hay embeddings indexados" in data["warning"]
