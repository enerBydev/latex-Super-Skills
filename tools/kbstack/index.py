"""Construcción del índice: del corpus normalizado a SQLite/FTS5."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from . import config, embeddings, fetch, normalize, registry, store


@dataclass
class Candidate:
    doc_id: str
    title: str
    kind: str
    url: str
    license: str
    version: str
    fetched_at: str
    priority: str
    path: Path
    origin: str


def _safe_name(doc_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "__", doc_id)[:120]
    return f"{cleaned}-{hashlib.sha1(doc_id.encode()).hexdigest()[:8]}"


def collect_candidates(
    cfg: config.Config,
    sources: list[registry.Source],
    lock: dict,
    only: set[str] | None = None,
    local_limit: int | None = None,
) -> list[Candidate]:
    """Materializa los documentos indexables a partir del lockfile."""
    candidates: list[Candidate] = []
    for src in sources:
        if only and src.id not in only:
            continue
        entry = lock["sources"].get(src.id)
        if not entry:
            continue
        if entry.get("origin") == "local":
            root_value = entry.get("root")
            if not root_value:
                continue
            root = Path(root_value)
            if not root.is_dir():
                continue
            # Precedencia: --limit explícito > límite del lock > default.
            # 0 es un valor válido (= sin tope) y no debe caer al default.
            if local_limit is not None:
                limit = local_limit
            elif entry.get("limit") is not None:
                limit = entry["limit"]
            else:
                limit = fetch.DEFAULT_LOCAL_LIMIT
            for path in fetch.local_files(root, src.local_glob, limit=limit):
                relative = path.relative_to(root).as_posix()
                candidates.append(
                    Candidate(
                        doc_id=f"texlive-local/{relative}",
                        title=relative,
                        kind="local",
                        url=f"texmf://{relative}",
                        license=src.license,
                        version=str(entry.get("fetched_at", "")),
                        fetched_at=str(entry.get("fetched_at", "")),
                        priority=src.priority,
                        path=path,
                        origin="local",
                    )
                )
            continue
        if src.packaging == "pointer-only":
            continue
        raw_path = entry.get("path")
        if not raw_path:
            continue
        path = cfg.root / raw_path
        if path.is_dir():
            # Una fuente git copia varios documentos bajo corpus/raw/<id>/:
            # cada archivo indexable es un candidato con id propio.
            for document in sorted(
                item
                for item in path.rglob("*")
                if item.is_file() and item.suffix.lower() in fetch.GIT_DOC_SUFFIXES
            ):
                relative = document.relative_to(path).as_posix()
                candidates.append(
                    Candidate(
                        doc_id=f"{src.id}/{relative}",
                        title=relative,
                        kind=src.kind,
                        url=str(entry.get("url", src.url)),
                        license=src.license,
                        version=str(entry.get("version", "")),
                        fetched_at=str(entry.get("fetched_at", "")),
                        priority=src.priority,
                        path=document,
                        origin="raw",
                    )
                )
            continue
        if not path.is_file():
            continue
        candidates.append(
            Candidate(
                doc_id=src.id,
                title=src.title,
                kind=src.kind,
                url=str(entry.get("url", src.url)),
                license=src.license,
                version=str(entry.get("version", "")),
                fetched_at=str(entry.get("fetched_at", "")),
                priority=src.priority,
                path=path,
                origin="raw",
            )
        )
    return candidates


def _candidate_set_truncated(
    sources: list[registry.Source],
    lock: dict,
    only: set[str] | None,
    local_limit: int | None,
) -> bool:
    """True si el conjunto de candidatos es parcial y no debe podar el índice.

    `--source` filtra a propósito, y los límites locales (explícito, del lock o
    el default) pueden dejar fuera documentos que sí están en disco: podar en
    esos casos borraría documentos válidos.
    """
    if only is not None:
        return True
    for src in sources:
        entry = lock["sources"].get(src.id) or {}
        if entry.get("origin") != "local":
            continue
        root_value = entry.get("root")
        if not root_value or not Path(root_value).is_dir():
            continue
        limit = local_limit if local_limit is not None else entry.get("limit")
        if limit is None:
            limit = fetch.DEFAULT_LOCAL_LIMIT
        available = fetch.local_files(Path(root_value), src.local_glob, limit=None)
        if limit and len(available) > limit:
            return True
    return False


def build_index(
    cfg: config.Config,
    only: set[str] | None = None,
    force: bool = False,
    local_limit: int | None = None,
    with_embeddings: bool = False,
) -> dict:
    """Indexa todos los candidatos; devuelve contadores y errores.

    Los embeddings son opcionales: si no hay backend o están desactivados, el
    índice FTS5 se construye exactamente igual y solo se añade un aviso.
    """
    sources = registry.load_registry(cfg)
    lock = registry.load_lock(cfg)
    candidates = collect_candidates(cfg, sources, lock, only=only, local_limit=local_limit)
    truncated = _candidate_set_truncated(sources, lock, only=only, local_limit=local_limit)
    cfg.corpus_dir.joinpath("text").mkdir(parents=True, exist_ok=True)
    conn = store.connect(cfg)
    counts: dict = {
        "candidates": len(candidates),
        "documents": 0,
        "chunks": 0,
        "skipped": 0,
        "pruned": {"documents": 0, "chunks": 0},
        "pruning": {
            "applied": not truncated,
            "reason": "conjunto de candidatos truncado" if truncated else "",
        },
        "errors": [],
        "warnings": [],
    }
    try:
        for candidate in candidates:
            try:
                raw = candidate.path.read_bytes()
                sha = hashlib.sha256(raw).hexdigest()
                existing = store.get_document(conn, candidate.doc_id)
                if existing and existing["sha256"] == sha and not force:
                    counts["skipped"] += 1
                    continue
                text = normalize.normalize_path(
                    candidate.path,
                    raw,
                    ocr=normalize.OcrOptions.from_mapping(cfg.ocr_config),
                )
                if not text.strip():
                    raise normalize.NormalizeError("documento sin texto extraíble")
                text_path = cfg.corpus_dir / "text" / (_safe_name(candidate.doc_id) + ".txt")
                text_path.write_text(text, encoding="utf-8")
                chunks = normalize.chunk_text(text)
                if not chunks:
                    raise normalize.NormalizeError("documento sin chunks utilizables")
                with conn:
                    store.upsert_document(
                        conn,
                        {
                            "doc_id": candidate.doc_id,
                            "title": candidate.title,
                            "kind": candidate.kind,
                            "url": candidate.url,
                            "license": candidate.license,
                            "version": candidate.version,
                            "fetched_at": candidate.fetched_at,
                            "sha256": sha,
                            "path": text_path.relative_to(cfg.root).as_posix(),
                            "priority": candidate.priority,
                        },
                    )
                    store.replace_chunks(conn, candidate.doc_id, chunks)
                counts["documents"] += 1
                counts["chunks"] += len(chunks)
            except Exception as exc:  # noqa: BLE001 - un documento no tumba el índice
                counts["errors"].append(
                    {"doc_id": candidate.doc_id, "error": f"{type(exc).__name__}: {exc}"}
                )
        if not truncated:
            # Una indexación completa refleja el corpus actual: lo que ya no es
            # candidato (archivo borrado, repo re-fetch con menos documentos) se
            # poda también del índice para que no siga siendo buscable.
            keep = {candidate.doc_id for candidate in candidates}
            stale = [
                document["doc_id"]
                for document in store.list_documents(conn)
                if document["doc_id"] not in keep
            ]
            if stale:
                with conn:
                    for doc_id in stale:
                        counts["pruned"]["chunks"] += store.delete_document(conn, doc_id)
                        counts["pruned"]["documents"] += 1
        store.set_meta(conn, "built_at", config.iso_now())
        conn.commit()
        if with_embeddings or embeddings.Settings.from_config(cfg).enabled:
            try:
                counts["embeddings"] = embeddings.build(cfg, conn, force=force)
            except embeddings.EmbeddingError as exc:
                counts["warnings"].append(str(exc))
    finally:
        conn.close()
    return counts
