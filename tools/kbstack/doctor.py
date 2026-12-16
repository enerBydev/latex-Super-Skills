"""Diagnóstico del entorno y salud del proyecto."""

from __future__ import annotations

import shutil
import sqlite3
import sys

from . import config, embeddings, evals, registry, store

TOOLS = {
    "pdftotext": "normalización de PDF",
    "tesseract": "OCR de PDFs escaneados (opcional)",
    "pdftoppm": "renderizado de PDF para OCR (opcional)",
    "shellcheck": "lint de scripts shell",
    "git": "control de versiones",
}
TEX_ENGINES = ("pdflatex", "lualatex", "xelatex", "tectonic")


def run(cfg: config.Config) -> dict:
    """Comprueba entorno, datos, índice, submódulos y herramientas."""
    checks: list[dict] = []

    def add(check_id: str, status: str, detail: str) -> None:
        checks.append({"id": check_id, "status": status, "detail": detail})

    ok = sys.version_info >= (3, 11)
    add("python", "ok" if ok else "fail", sys.version.split()[0])

    try:
        probe = sqlite3.connect(":memory:")
        probe.execute("CREATE VIRTUAL TABLE t USING fts5(x)")
        probe.close()
        add("sqlite-fts5", "ok", sqlite3.sqlite_version)
    except sqlite3.Error as exc:
        add("sqlite-fts5", "fail", f"FTS5 no disponible: {exc}")

    sources: list[registry.Source] = []
    try:
        sources = registry.load_registry(cfg)
        errors = registry.validate_sources(sources)
        add(
            "registry",
            "ok" if not errors else "fail",
            f"{len(sources)} fuentes" + (f", {len(errors)} errores" if errors else ""),
        )
    except Exception as exc:  # noqa: BLE001
        add("registry", "fail", str(exc))

    try:
        lock = registry.load_lock(cfg)
        unknown = set(lock["sources"]) - {src.id for src in sources}
        add(
            "lockfile",
            "warn" if unknown else "ok",
            f"{len(lock['sources'])} entradas"
            + (f", {len(unknown)} huérfanas" if unknown else ""),
        )
        states = [registry.source_state(src, lock["sources"].get(src.id), cfg.root) for src in sources]
        stale = states.count("stale")
        missing = states.count("missing")
        if stale or missing:
            add("freshness", "warn", f"{stale} stale, {missing} sin lock")
        else:
            add("freshness", "ok", "todas frescas, pointer o locales")
    except Exception as exc:  # noqa: BLE001
        add("lockfile", "fail", str(exc))

    if cfg.index_path.is_file():
        conn = None
        try:
            conn = store.connect_readonly(cfg)
            if conn is None:
                add("index", "warn", "sin índice: ejecuta sync e index")
            else:
                stats = store.stats(conn)
                add(
                    "index",
                    "ok" if stats["documents"] else "warn",
                    f"{stats['documents']} docs, {stats['chunks']} chunks",
                )
                try:
                    evaluated = evals.coverage(cfg, conn)
                except evals.EvalError as exc:
                    add("eval-coverage", "warn", f"golden inválido: {exc}")
                else:
                    if not evaluated["cases"]:
                        add("eval-coverage", "warn", "sin casos en evals/golden.toml")
                    elif evaluated["quality_warning"]:
                        add(
                            "eval-coverage",
                            "warn",
                            f"{evaluated['evaluable']}/{evaluated['cases']} casos "
                            f"({evaluated['coverage']:.0%}): rellena fuentes P0/P1 "
                            "o ejecuta sync/index",
                        )
                    else:
                        add(
                            "eval-coverage",
                            "ok",
                            f"{evaluated['evaluable']}/{evaluated['cases']} casos "
                            f"({evaluated['coverage']:.0%})",
                        )
        except Exception as exc:  # noqa: BLE001
            add("index", "fail", str(exc))
        finally:
            if conn is not None:
                conn.close()
    else:
        add("index", "warn", "sin índice: ejecuta sync e index")

    text_dir = cfg.corpus_dir / "text"
    add(
        "corpus",
        "ok" if text_dir.is_dir() else "warn",
        str(text_dir.relative_to(cfg.root)) if text_dir.is_dir() else "sin corpus/text",
    )

    for relative in ("docs/public", "docs/internal"):
        path = cfg.root / relative
        initialized = path.is_dir() and any(path.iterdir())
        add(f"submodule:{relative}", "ok" if initialized else "warn", "presente" if initialized else "no inicializado")

    for tool, purpose in TOOLS.items():
        add(f"tool:{tool}", "ok" if shutil.which(tool) else "warn", purpose)

    engines = [name for name in TEX_ENGINES if shutil.which(name)]
    add(
        "tex-engine",
        "ok" if engines else "warn",
        ", ".join(engines) if engines else "sin motor: los tests de compilación se omiten",
    )

    if embeddings.Settings.from_config(cfg).enabled:
        status = embeddings.backend_status(cfg)
        add("embeddings", "ok" if status["installed"] else "warn", status["detail"])

    pending = len(list(cfg.inbox_dir.glob("*.md"))) if cfg.inbox_dir.is_dir() else 0
    add("inbox", "ok" if pending == 0 else "warn", f"{pending} reportes pendientes")

    score = 100
    for check in checks:
        if check["status"] == "fail":
            score -= 15
        elif check["status"] == "warn":
            score -= 5
    score = max(0, score)
    return {
        "ok": not any(check["status"] == "fail" for check in checks),
        "score": score,
        "checks": checks,
    }
