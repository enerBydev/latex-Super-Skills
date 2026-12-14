"""Embeddings híbridos opcionales: backends, vectores y fusión con FTS5.

Sin backend instalado o con `[embeddings] enabled = false`, el camino FTS5
queda intacto: estas funciones solo se invocan de forma explícita.
"""

from __future__ import annotations

import importlib.util
import math
import operator
import struct
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from . import config, search, store

DEFAULT_BACKEND = "fastembed"
DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_BATCH_SIZE = 32
RRF_K = 60

INSTALL_HINT = (
    "instala el extra opcional en un entorno aislado: "
    "python3 -m venv .venv-embeddings && "
    ".venv-embeddings/bin/pip install fastembed"
)

BACKEND_MODULES = {
    "fastembed": "fastembed",
    "sentence-transformers": "sentence_transformers",
}


class EmbeddingError(RuntimeError):
    """Backend de embeddings no disponible o fallo al vectorizar."""


@dataclass(frozen=True)
class Settings:
    """Subconjunto tipado de la sección [embeddings] de kb.toml."""

    enabled: bool = False
    backend: str = DEFAULT_BACKEND
    model: str = DEFAULT_MODEL
    batch_size: int = DEFAULT_BATCH_SIZE
    search: str = "fts"

    @classmethod
    def from_config(cls, cfg: config.Config) -> Settings:
        data = cfg.data.get("embeddings", {}) or {}
        return cls(
            enabled=bool(data.get("enabled", False)),
            backend=str(data.get("backend", DEFAULT_BACKEND)),
            model=str(data.get("model", DEFAULT_MODEL)),
            batch_size=max(1, int(data.get("batch_size", DEFAULT_BATCH_SIZE))),
            search=str(data.get("search", "fts")),
        )


class Backend(Protocol):
    """Interfaz mínima de un backend de embeddings real."""

    name: str
    model: str
    dim: int

    def encode(self, texts: list[str]) -> list[list[float]]:
        """Devuelve un vector normalizado por texto."""


def _normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if not norm:
        return [0.0 for _ in vector]
    return [value / norm for value in vector]


class _FastEmbedBackend:
    name = "fastembed"

    def __init__(self, model: str) -> None:
        try:
            from fastembed import TextEmbedding  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover - depende del entorno
            raise EmbeddingError(f"backend 'fastembed' no instalado; {INSTALL_HINT}") from exc
        self.model = model
        self._model = TextEmbedding(model_name=model)
        size = getattr(self._model, "embedding_size", None)
        self.dim = int(size) if size else int(len(next(iter(self._model.embed(["dimension probe"])))))

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [_normalize([float(value) for value in vector]) for vector in self._model.embed(texts)]


class _SentenceTransformersBackend:
    name = "sentence-transformers"

    def __init__(self, model: str) -> None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover - depende del entorno
            raise EmbeddingError(
                f"backend 'sentence-transformers' no instalado; {INSTALL_HINT}"
            ) from exc
        self.model = model
        self._model = SentenceTransformer(model)
        self.dim = int(self._model.get_sentence_embedding_dimension())

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(
            texts, convert_to_numpy=True, show_progress_bar=False
        )
        return [_normalize([float(value) for value in vector]) for vector in vectors]


BACKENDS: dict[str, type] = {
    "fastembed": _FastEmbedBackend,
    "sentence-transformers": _SentenceTransformersBackend,
}


def load_backend(source: config.Config | Settings, model: str | None = None) -> Backend:
    """Carga perezosa del backend configurado; nunca instala nada."""
    settings = source if isinstance(source, Settings) else Settings.from_config(source)
    factory = BACKENDS.get(settings.backend)
    if factory is None:
        raise EmbeddingError(
            f"backend de embeddings desconocido: {settings.backend!r} "
            f"(disponibles: {', '.join(sorted(BACKENDS))})"
        )
    chosen = model or settings.model
    try:
        return factory(chosen)
    except ValueError as exc:
        raise EmbeddingError(
            f"no se pudo cargar el modelo {chosen!r} del backend "
            f"{settings.backend!r}: {exc}"
        ) from exc


def backend_status(cfg: config.Config) -> dict:
    """Comprueba si el módulo del backend está instalado, sin cargar el modelo."""
    settings = Settings.from_config(cfg)
    module = BACKEND_MODULES.get(settings.backend)
    installed = bool(module and importlib.util.find_spec(module))
    if installed:
        detail = f"{settings.backend} instalado ({settings.model})"
    else:
        detail = f"{settings.backend} no instalado; {INSTALL_HINT}"
    return {
        "enabled": settings.enabled,
        "backend": settings.backend,
        "model": settings.model,
        "installed": installed,
        "detail": detail,
    }


def model_key(backend: Backend) -> str:
    return f"{backend.name}:{backend.model}"


def pack_vector(vector: list[float]) -> bytes:
    """Serializa un vector como float32 little-endian."""
    return struct.pack(f"<{len(vector)}f", *(float(value) for value in vector))


def unpack_vector(blob: bytes, dim: int) -> tuple[float, ...]:
    return struct.unpack(f"<{dim}f", blob)


def has_embedding_table(conn) -> bool:
    """True si el índice incluye la tabla de vectores (schema v2 o posterior)."""
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'chunk_embeddings'"
    ).fetchone()
    return row is not None


def _dot(left, right) -> float:
    return float(sum(map(operator.mul, left, right)))


def build(
    cfg: config.Config,
    conn,
    backend: Backend | None = None,
    force: bool = False,
    batch_size: int | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> dict:
    """Vectoriza los chunks que aún no tienen embedding para el modelo activo."""
    settings = Settings.from_config(cfg)
    backend = backend or load_backend(settings)
    key = model_key(backend)
    batch = max(1, int(batch_size or settings.batch_size))

    dims = {row[0] for row in conn.execute(
        "SELECT DISTINCT dim FROM chunk_embeddings WHERE model = ?", (key,)
    )}
    if dims and dims != {backend.dim}:
        force = True
    try:
        previous_seconds = float(
            store.get_meta(conn, f"embeddings:{key}:build_seconds") or 0.0
        )
    except ValueError:
        previous_seconds = 0.0
    if force:
        conn.execute("DELETE FROM chunk_embeddings WHERE model = ?", (key,))
        conn.commit()

    rows = conn.execute(
        """
        SELECT c.id AS chunk_id, c.text AS text
        FROM chunks c
        LEFT JOIN chunk_embeddings e ON e.chunk_id = c.id AND e.model = ?
        WHERE e.chunk_id IS NULL
        ORDER BY c.id
        """,
        (key,),
    ).fetchall()
    total = len(rows)
    embedded = 0
    started = time.perf_counter()
    for offset in range(0, total, batch):
        block = rows[offset : offset + batch]
        vectors = backend.encode([row["text"] for row in block])
        if len(vectors) != len(block):
            raise EmbeddingError(
                f"el backend devolvió {len(vectors)} vectores para {len(block)} textos"
            )
        now = config.iso_now()
        conn.executemany(
            "INSERT OR REPLACE INTO chunk_embeddings(chunk_id, model, dim, vector, updated_at) "
            "VALUES(?, ?, ?, ?, ?)",
            [
                (row["chunk_id"], key, backend.dim, pack_vector(vector), now)
                for row, vector in zip(block, vectors, strict=False)
            ],
        )
        conn.commit()
        embedded += len(block)
        if progress:
            progress(embedded, total)
    elapsed = time.perf_counter() - started
    stored = conn.execute(
        "SELECT COUNT(*) FROM chunk_embeddings WHERE model = ?", (key,)
    ).fetchone()[0]
    if embedded:
        store.set_meta(conn, f"embeddings:{key}:dim", str(backend.dim))
        store.set_meta(conn, f"embeddings:{key}:built_at", config.iso_now())
        store.set_meta(
            conn, f"embeddings:{key}:build_seconds", f"{previous_seconds + elapsed:.3f}"
        )
    store.set_meta(conn, f"embeddings:{key}:chunks", str(stored))
    conn.commit()
    return {
        "backend": backend.name,
        "model": backend.model,
        "dim": backend.dim,
        "candidates": total,
        "embedded": embedded,
        "seconds": round(elapsed, 3),
        "chunks_per_second": round(embedded / elapsed, 2) if elapsed else 0.0,
    }


def _snippet(text: str, query: str, width: int = 120) -> str:
    """Fragmento alrededor del primer término de la consulta que aparezca."""
    lowered = text.lower()
    position = -1
    for token in search.tokens(query):
        found = lowered.find(token.lower())
        if found >= 0 and (position < 0 or found < position):
            position = found
    if position < 0:
        position = 0
    start = max(0, position - width // 2)
    end = min(len(text), start + width)
    body = " ".join(text[start:end].split())
    return f"{'…' if start else ''}{body}{'…' if end < len(text) else ''}"


def hybrid_search(
    conn,
    query: str,
    backend: Backend,
    limit: int = 10,
    rrf_k: int = RRF_K,
    pool: int | None = None,
) -> list[dict]:
    """Fusiona el ranking FTS5 con el ranking vectorial mediante RRF.

    Si el índice no tiene vectores para el modelo, devuelve FTS5 puro.
    """
    limit = max(1, min(int(limit), 100))
    pool = max(int(pool or 0), limit * 5, 25)
    fts_rows = search.search(conn, query, limit=pool, with_chunk_id=True)
    if not has_embedding_table(conn):
        return fts_rows[:limit]
    key = model_key(backend)
    stored = conn.execute(
        "SELECT chunk_id, dim, vector FROM chunk_embeddings WHERE model = ?", (key,)
    ).fetchall()
    if not stored:
        return fts_rows[:limit]

    query_vector = backend.encode([query])[0]
    scores: dict[int, float] = {}
    for row in stored:
        scores[row["chunk_id"]] = _dot(
            query_vector, unpack_vector(row["vector"], row["dim"])
        )

    fts_rank = {row["chunk_id"]: rank for rank, row in enumerate(fts_rows, start=1)}
    ordered = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    vector_rank = {chunk_id: rank for rank, (chunk_id, _) in enumerate(ordered, start=1)}
    candidates = set(fts_rank) | {
        chunk_id for chunk_id, rank in vector_rank.items() if rank <= pool
    }
    fused = []
    for chunk_id in candidates:
        score = 0.0
        if chunk_id in fts_rank:
            score += 1.0 / (rrf_k + fts_rank[chunk_id])
        if chunk_id in vector_rank:
            score += 1.0 / (rrf_k + vector_rank[chunk_id])
        fused.append((chunk_id, score))
    fused.sort(key=lambda item: (-item[1], -scores.get(item[0], 0.0)))

    by_chunk = {row["chunk_id"]: row for row in fts_rows}
    results: list[dict] = []
    for chunk_id, score in fused[:limit]:
        base = by_chunk.get(chunk_id)
        if base is None:
            row = conn.execute(
                """
                SELECT c.id AS chunk_id, c.doc_id AS doc_id, d.title AS title,
                       d.kind AS kind, d.url AS url, c.section AS section,
                       c.page AS page, c.text AS text
                FROM chunks c JOIN documents d ON d.doc_id = c.doc_id
                WHERE c.id = ?
                """,
                (chunk_id,),
            ).fetchone()
            if row is None:
                continue
            base = dict(row)
            base["snippet"] = _snippet(base.pop("text"), query)
        else:
            base = dict(base)
        base["bm25"] = base.get("score")
        base["score"] = round(score, 6)
        base["vector_score"] = round(scores.get(chunk_id, 0.0), 4)
        base["fts_rank"] = fts_rank.get(chunk_id, 0)
        base["vector_rank"] = vector_rank.get(chunk_id, 0)
        results.append(base)
    return results


def _cost(conn, key: str) -> dict:
    def meta(name: str) -> str:
        return store.get_meta(conn, f"embeddings:{key}:{name}") or ""

    chunks = int(meta("chunks") or 0)
    seconds = float(meta("build_seconds") or 0.0)
    return {
        "chunks": chunks,
        "build_seconds": seconds,
        "chunks_per_second": round(chunks / seconds, 2) if seconds else 0.0,
        "built_at": meta("built_at"),
    }


def benchmark(cfg: config.Config, conn, k: int = 5, backend: Backend | None = None) -> dict:
    """Compara FTS5 contra híbrido sobre el golden set: precisión y latencia."""
    from . import evals

    fts = evals.run(cfg, conn, k=k, write_report=False)
    data: dict = {
        "k": fts["summary"]["k"],
        "fts": fts["summary"],
        "hybrid": None,
        "delta": None,
        "embedding": None,
        "cost": None,
        "warning": None,
    }
    try:
        backend = backend or load_backend(cfg)
    except EmbeddingError as exc:
        data["warning"] = str(exc)
        return data
    key = model_key(backend)
    if not has_embedding_table(conn):
        data["warning"] = (
            "el índice no tiene tabla de embeddings (schema v1); reindexa con "
            "'latexkb index' y ejecuta 'latexkb index --embeddings'"
        )
        return data
    indexed = conn.execute(
        "SELECT COUNT(*) FROM chunk_embeddings WHERE model = ?", (key,)
    ).fetchone()[0]
    if not indexed:
        data["warning"] = (
            f"no hay embeddings indexados para {key}; ejecuta 'latexkb index --embeddings'"
        )
        return data
    hybrid = evals.run(
        cfg,
        conn,
        k=k,
        write_report=False,
        search_fn=lambda connection, query, limit: hybrid_search(
            connection, query, backend, limit=limit
        ),
    )
    data["embedding"] = {"backend": backend.name, "model": backend.model, "dim": backend.dim}
    data["hybrid"] = hybrid["summary"]
    data["cost"] = _cost(conn, key)
    data["delta"] = {
        "recall_at_k": round(
            hybrid["summary"]["recall_at_k"] - fts["summary"]["recall_at_k"], 4
        ),
        "mrr": round(hybrid["summary"]["mrr"] - fts["summary"]["mrr"], 4),
        "mean_latency_ms": round(
            hybrid["summary"]["mean_latency_ms"] - fts["summary"]["mean_latency_ms"], 3
        ),
        "p95_latency_ms": round(
            hybrid["summary"]["p95_latency_ms"] - fts["summary"]["p95_latency_ms"], 3
        ),
    }
    return data
