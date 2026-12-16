"""Métricas del sistema: fuentes, frescura, índice, inbox y evaluación."""

from __future__ import annotations

import json
from collections import Counter

from . import config, registry, store


def collect(cfg: config.Config, conn=None) -> dict:
    """Instantánea medible del estado del conocimiento."""
    sources = registry.load_registry(cfg)
    lock = registry.load_lock(cfg)
    entries = lock["sources"]
    states = Counter(registry.source_state(src, entries.get(src.id), cfg.root) for src in sources)
    kinds = Counter(src.kind for src in sources)
    data = {
        "generated_at": config.iso_now(),
        "version": cfg.version,
        "sources": {
            "registered": len(sources),
            "locked": len(entries),
            "by_kind": dict(sorted(kinds.items())),
            "by_state": dict(sorted(states.items())),
            "stale": states.get("stale", 0),
            "missing": states.get("missing", 0),
        },
        "index": (
            store.stats(conn)
            if conn is not None
            else {"documents": 0, "chunks": 0, "by_kind": {}}
        ),
        "index_bytes": cfg.index_path.stat().st_size if cfg.index_path.is_file() else 0,
        "inbox_pending": (
            len(list(cfg.inbox_dir.glob("*.md"))) if cfg.inbox_dir.is_dir() else 0
        ),
    }
    eval_path = cfg.reports_dir / "eval.json"
    if eval_path.is_file():
        try:
            data["eval"] = json.loads(eval_path.read_text(encoding="utf-8")).get(
                "summary", {"status": "unknown"}
            )
        except json.JSONDecodeError:
            data["eval"] = {"status": "corrupt"}
    else:
        data["eval"] = {"status": "not-run"}
    return data


def write(cfg: config.Config, data: dict) -> str:
    """Persiste la instantánea y devuelve la ruta relativa."""
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    path = cfg.reports_dir / "metrics.json"
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path.relative_to(cfg.root).as_posix()
