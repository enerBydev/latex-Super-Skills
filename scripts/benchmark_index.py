#!/usr/bin/env python3
"""Benchmark reproducible de indexación local de TeX Live.

Mide ``sync --local`` + ``index --force`` para varios valores de ``--limit``
sobre la documentación instalada (TinyTeX o TeX Live completo). Cada caso se
ejecuta en un proyecto temporal aislado: nunca toca el índice del repositorio.

La raíz de documentación se toma de ``--docs-root`` o de ``TEXMFDOCDIR``.
Requiere ``pdftotext`` (poppler) para los PDF, igual que ``latexkb index``.

Ejemplos::

    TEXMFDOCDIR=/ruta/texmf-dist/doc python3 scripts/benchmark_index.py
    python3 scripts/benchmark_index.py --docs-root /ruta/doc --limits 10,50,all
    python3 scripts/benchmark_index.py --limits 100 --repeat 3 --json-out /tmp/b.json

El JSON contiene tiempos, tamaños, chunks, errores y distribución por extensión
de cada caso; por stdout se imprime una tabla Markdown lista para el reporte.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

SUPPORTED_SUFFIXES = {".pdf", ".tex", ".md", ".txt"}
DEFAULT_LIMITS = "10,50,100,200,400,all,default"
ALL_LIMIT = 10_000_000
REPO_ROOT = Path(__file__).resolve().parents[1]


def iso_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def resolve_docs_root(value: str | None) -> Path:
    if value:
        root = Path(value).expanduser()
    elif os.environ.get("TEXMFDOCDIR"):
        root = Path(os.environ["TEXMFDOCDIR"]).expanduser()
    else:
        kpsewhich = shutil.which("kpsewhich")
        if not kpsewhich:
            raise SystemExit(
                "benchmark_index: sin --docs-root, TEXMFDOCDIR ni kpsewhich; "
                "indica la raíz de documentación de TeX Live"
            )
        proc = subprocess.run(
            [kpsewhich, "-var-value", "TEXMFDOCDIR"],
            capture_output=True,
            text=True,
            check=False,
        )
        root = Path(proc.stdout.strip()).expanduser()
    if not root.is_dir():
        raise SystemExit(f"benchmark_index: no existe la raíz de documentación: {root}")
    return root.resolve()


def supported_files(root: Path) -> list[Path]:
    """Mismo orden y filtro que fetch.local_files con el glob del registry."""
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES
    )


def parse_limits(value: str) -> list[tuple[str, int | None]]:
    cases: list[tuple[str, int | None]] = []
    for raw in value.split(","):
        item = raw.strip().lower()
        if not item:
            continue
        if item == "all":
            cases.append(("all", ALL_LIMIT))
        elif item == "default":
            cases.append(("default", None))
        else:
            number = int(item)
            if number <= 0:
                raise SystemExit(f"benchmark_index: límite inválido: {item}")
            cases.append((str(number), number))
    if not cases:
        raise SystemExit("benchmark_index: no hay casos que medir")
    return cases


def pdftotext_version() -> str:
    binary = shutil.which("pdftotext")
    if not binary:
        return "no instalado"
    proc = subprocess.run([binary, "-v"], capture_output=True, text=True, check=False)
    first = (proc.stderr or proc.stdout).splitlines()
    return first[0].strip() if first else "desconocida"


def git_commit() -> str:
    proc = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.stdout.strip() if proc.returncode == 0 else ""


def prepare_project(project: Path) -> None:
    project.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO_ROOT / "kb.toml", project / "kb.toml")
    (project / "sources").mkdir(exist_ok=True)
    shutil.copy2(REPO_ROOT / "sources" / "registry.toml", project / "sources" / "registry.toml")


def run(cmd: list[str], env: dict[str, str]) -> tuple[float, subprocess.CompletedProcess]:
    started = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)
    return time.perf_counter() - started, proc


def suffix_counts(db_path: Path) -> dict[str, int]:
    if not db_path.is_file():
        return {}
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT doc_id FROM documents").fetchall()
    finally:
        conn.close()
    return dict(sorted(Counter(Path(row[0]).suffix.lower() or "(sin)" for row in rows).items()))


def run_case(
    case: tuple[str, int | None],
    docs_root: Path,
    workdir: Path,
    repeat: int,
    keep: bool,
) -> dict:
    label, limit = case
    runs: list[dict] = []
    errors: list[str] = []
    for attempt in range(1, repeat + 1):
        project = workdir / f"{label}-r{attempt}"
        if project.exists():
            shutil.rmtree(project)
        prepare_project(project)
        env = dict(os.environ)
        env["TEXMFDOCDIR"] = str(docs_root)
        base = [sys.executable, str(REPO_ROOT / "tools" / "kb.py"), "--root", str(project)]
        sync_cmd = [*base, "sync", "--local", "--json"]
        index_cmd = [*base, "index", "--force", "--json"]
        if limit is not None:
            sync_cmd += ["--limit", str(limit)]
            index_cmd += ["--limit", str(limit)]
        sync_s, sync_proc = run(sync_cmd, env)
        index_s, index_proc = run(index_cmd, env)
        if sync_proc.returncode != 0:
            errors.append(f"sync {label} r{attempt}: {sync_proc.stderr.strip()[:300]}")
        if index_proc.returncode != 0:
            errors.append(f"index {label} r{attempt}: {index_proc.stderr.strip()[:300]}")
        try:
            counts = json.loads(index_proc.stdout)
        except json.JSONDecodeError:
            counts = {"candidates": 0, "documents": 0, "chunks": 0, "skipped": 0, "errors": []}
        lock_path = project / "sources" / "sources.lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8")) if lock_path.is_file() else {}
        entry = (lock.get("sources") or {}).get("texlive-local") or {}
        db_path = project / "index" / "kb.sqlite"
        runs.append(
            {
                "sync_s": round(sync_s, 3),
                "index_s": round(index_s, 3),
                "total_s": round(sync_s + index_s, 3),
                "files_selected": entry.get("files"),
                "candidates": counts.get("candidates", 0),
                "documents": counts.get("documents", 0),
                "chunks": counts.get("chunks", 0),
                "skipped": counts.get("skipped", 0),
                "doc_errors": counts.get("errors", []),
                "db_bytes": dir_bytes(project / "index"),
                "corpus_bytes": dir_bytes(project / "corpus"),
                "by_suffix": suffix_counts(db_path),
            }
        )
        if not keep:
            shutil.rmtree(project)
    median = {
        key: round(statistics.median(item[key] for item in runs), 3)
        for key in ("sync_s", "index_s", "total_s")
    }
    last = runs[-1]
    documents = last["documents"]
    return {
        "label": label,
        "limit": limit,
        "repeat": repeat,
        "median": median,
        "runs": runs,
        "documents": documents,
        "chunks": last["chunks"],
        "skipped": last["skipped"],
        "files_selected": last["files_selected"],
        "db_bytes": last["db_bytes"],
        "corpus_bytes": last["corpus_bytes"],
        "by_suffix": last["by_suffix"],
        "doc_errors": last["doc_errors"],
        "docs_per_s": round(documents / median["index_s"], 2) if median["index_s"] else 0,
        "errors": errors,
    }


def markdown(report: dict) -> str:
    available = report["files_available"]
    environment = report["environment"]
    lines = [
        "# Benchmark de indexación local",
        "",
        f"- fecha: {report['generated_at']}",
        f"- raíz de documentación: `{report['docs_root']}` ({available['bytes']} bytes)",
        (f"- archivos soportados: {available['supported']} de {available['total']} "
         f"({', '.join(f'{key}={value}' for key, value in available['by_suffix'].items())})"),
        f"- python: {environment['python']} · pdftotext: {environment['pdftotext']}",
        f"- commit: `{environment.get('git_commit', '')}`",
        "",
        "| --limit | archivos | docs | chunks | sync s | index s | total s | docs/s | índice | corpus | errores |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for case in report["cases"]:
        lines.append(
            f"| {case['label']} | {case['files_selected']} | {case['documents']} | "
            f"{case['chunks']} | {case['median']['sync_s']} | {case['median']['index_s']} | "
            f"{case['median']['total_s']} | {case['docs_per_s']} | "
            f"{case['db_bytes']} | {case['corpus_bytes']} | "
            f"{len(case['doc_errors']) + len(case['errors'])} |"
        )
    lines += ["", "Distribución por extensión de los documentos indexados:", ""]
    for case in report["cases"]:
        lines.append(f"- `{case['label']}`: {case['by_suffix'] or '{}'}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--docs-root", default=None, help="raíz texmf-dist/doc (por defecto TEXMFDOCDIR)")
    parser.add_argument("--limits", default=DEFAULT_LIMITS, help=f"lista de casos ({DEFAULT_LIMITS})")
    parser.add_argument("--repeat", type=int, default=1, help="repeticiones por caso (mediana de tiempos)")
    parser.add_argument(
        "--workdir", default=None, help="directorio padre del espacio de trabajo (por defecto temporal)"
    )
    parser.add_argument("--json-out", default=None, help="escribe el reporte JSON completo aquí")
    parser.add_argument(
        "--keep", action="store_true", help="conserva los proyectos de cada caso e indica dónde"
    )
    args = parser.parse_args(argv)

    docs_root = resolve_docs_root(args.docs_root)
    files = supported_files(docs_root)
    parent = Path(args.workdir).resolve() if args.workdir else None
    if parent is not None:
        parent.mkdir(parents=True, exist_ok=True)
    workdir = Path(tempfile.mkdtemp(prefix="latexkb-bench-", dir=parent))
    report = {
        "generated_at": iso_now(),
        "docs_root": str(docs_root),
        "files_available": {
            "total": sum(1 for path in docs_root.rglob("*") if path.is_file()),
            "supported": len(files),
            "bytes": dir_bytes(docs_root),
            "by_suffix": dict(sorted(Counter(path.suffix.lower() for path in files).items())),
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "pdftotext": pdftotext_version(),
            "git_commit": git_commit(),
        },
        "cases": [],
    }
    try:
        for case in parse_limits(args.limits):
            print(f"benchmark_index: caso {case[0]}…", file=sys.stderr)
            report["cases"].append(
                run_case(case, docs_root, workdir, max(1, args.repeat), args.keep)
            )
    finally:
        if args.keep:
            print(f"benchmark_index: proyectos conservados en {workdir}", file=sys.stderr)
        else:
            shutil.rmtree(workdir, ignore_errors=True)
    output = markdown(report)
    print(output)
    if args.json_out:
        target = Path(args.json_out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    failed = [case["label"] for case in report["cases"] if case["errors"]]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())