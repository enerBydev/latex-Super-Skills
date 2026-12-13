"""CLI latexkb: una interfaz para validar, sincronizar, indexar, buscar, medir,
trazar, observar y testear la base de conocimiento LaTeX."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import (
    __version__,
    audit,
    config,
    doctor,
    evals,
    fetch,
    frontmatter,
    index,
    metrics,
    registry,
    search,
    store,
    trace,
    triage,
)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #


def _print_json(data) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _emit(data: dict, as_json: bool, human) -> None:
    if as_json:
        _print_json(data)
    else:
        human(data)


def _require_index(cfg: config.Config):
    if not cfg.index_path.is_file():
        print(
            "latexkb: no hay índice. Ejecuta 'latexkb sync --local' (o --source) "
            "y después 'latexkb index'.",
            file=sys.stderr,
        )
        return None
    return store.connect_readonly(cfg)


def _run_validation(cfg: config.Config) -> dict:
    errors: list[str] = []
    sources: list[registry.Source] = []
    try:
        sources = registry.load_registry(cfg)
        errors.extend(registry.validate_sources(sources))
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
    skill_files = [cfg.root / "SKILL.md", *sorted((cfg.root / "skills").glob("*/SKILL.md"))]
    for path in skill_files:
        if not path.is_file():
            errors.append(f"falta {path.relative_to(cfg.root)}")
            continue
        try:
            meta = frontmatter.parse(path.read_text(encoding="utf-8"))
        except frontmatter.FrontmatterError as exc:
            errors.append(f"{path.relative_to(cfg.root)}: frontmatter inválido: {exc}")
            continue
        for key in ("name", "description"):
            if not meta.get(key):
                errors.append(f"{path.relative_to(cfg.root)}: frontmatter sin {key!r}")
    return {"ok": not errors, "sources": len(sources), "errors": errors}


def _human_status(data: dict) -> None:
    print(f"{'ID':<34} {'KIND':<14} {'PRI':<4} {'STATE':<11} FETCHED")
    for row in data["rows"]:
        print(
            f"{row['id'][:34]:<34} {row['kind']:<14} {row['priority']:<4} "
            f"{row['state']:<11} {row['fetched_at']}"
        )
    print()
    print("Resumen:", ", ".join(f"{key}={value}" for key, value in sorted(data["summary"].items())))


def _human_doctor(data: dict) -> None:
    icons = {"ok": "OK  ", "warn": "WARN", "fail": "FAIL"}
    for check in data["checks"]:
        print(f"[{icons.get(check['status'], '?   ')}] {check['id']:<28} {check['detail']}")
    print()
    print(f"Health score: {data['score']}/100 · {'sano' if data['ok'] else 'con fallos'}")


def _human_audit(data: dict) -> None:
    for finding in data["findings"]:
        location = f" ({finding['path']})" if finding.get("path") else ""
        print(f"[{finding['severity'].upper():<5}] {finding['check']}: {finding['message']}{location}")
    print()
    print(
        f"Auditoría: {data['errors']} errores, {data['warnings']} avisos · "
        f"{'OK' if data['ok'] else 'FALLÓ'}"
    )


def _human_triage_list(data: dict) -> None:
    if not data["pending"]:
        print("Inbox vacío.")
        return
    for item in data["pending"]:
        print(f"{item['report']:<48} {item['kind']:<8} {item['summary']}")


def _human_triage(plan: dict, written: dict | None = None) -> None:
    print(
        f"Pendientes: {plan['pending']} · issues en snapshot: {plan['issues']['snapshot']}"
    )
    for entry in plan["reports"]:
        cited = ", ".join(f"#{item['number']}" for item in entry["explicit_issues"]) or "—"
        cands = ", ".join(f"#{item['number']}({item['score']})" for item in entry["candidates"]) or "—"
        print(f"- {entry['report']}: {entry['recommended']} (citadas {cited}; candidatas {cands})")
        print(f"    {entry['reason']}")
    if written:
        print(f"Artefactos: {written['json']}, {written['markdown']}")


def _human_eval(data: dict) -> None:
    for case in data["cases"]:
        mark = "HIT " if case["rank"] else ("N/A " if not case["evaluable"] else "MISS")
        print(f"[{mark}] {case['id']:<24} rank={case['rank']} recall={case['recall']}")
    summary = data["summary"]
    print()
    print(
        f"Eval {summary['status']}: recall@{summary['k']}={summary['recall_at_k']} "
        f"MRR={summary['mrr']} ({summary['evaluable']} evaluables de {summary['cases']})"
    )


# --------------------------------------------------------------------------- #
# Comandos
# --------------------------------------------------------------------------- #


def cmd_validate(cfg, args, _trace) -> int:
    data = _run_validation(cfg)
    _emit(
        data,
        args.json,
        lambda d: (
            print(f"Registry y skills: {'OK' if d['ok'] else 'CON ERRORES'} ({d['sources']} fuentes)"),
            [print(f"  - {error}") for error in d["errors"]],
        ),
    )
    return 0 if data["ok"] else 1


def cmd_sync(cfg, args, _trace) -> int:
    sources = registry.load_registry(cfg)
    lock = registry.load_lock(cfg)
    known = registry.ids(sources)
    if args.source:
        unknown = set(args.source) - known
        if unknown:
            print(f"latexkb: fuentes desconocidas: {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
        selected = [src for src in sources if src.id in set(args.source)]
    elif args.local:
        selected = [src for src in sources if src.fetch == "local"]
    else:
        selected = sources
    results = []
    errors = 0
    for src in selected:
        entry = lock["sources"].get(src.id)
        try:
            result = fetch.fetch_source(
                cfg, src, entry, check_only=args.check, limit=args.limit
            )
        except Exception as exc:  # noqa: BLE001 - una fuente no tumba el sync
            errors += 1
            results.append({"id": src.id, "status": "error", "detail": str(exc)})
            if not args.check:
                lock["sources"][src.id] = {
                    **(entry or {}),
                    "status": "error",
                    "error": str(exc),
                    "checked_at": config.iso_now(),
                }
            continue
        results.append(
            {
                "id": src.id,
                "status": result.status,
                "detail": result.detail or result.path,
            }
        )
        if args.check:
            continue
        if result.status == "not-modified":
            lock["sources"][src.id] = result.extra
        elif result.status != "would-update":
            merged = {**(entry or {}), **result.extra}
            merged.setdefault("status", result.status)
            lock["sources"][src.id] = merged
    if not args.check:
        registry.save_lock(cfg, lock)
    summary = Counter(item["status"] for item in results)
    data = {
        "check": args.check,
        "sources": len(results),
        "summary": dict(sorted(summary.items())),
        "errors": errors,
        "results": results,
    }
    _emit(
        data,
        args.json,
        lambda d: (
            [print(f"{item['id']:<34} {item['status']:<14} {item['detail']}") for item in d["results"]],
            print(),
            print("Resumen:", ", ".join(f"{k}={v}" for k, v in d["summary"].items())),
        ),
    )
    return 1 if errors and args.strict else 0


def cmd_index(cfg, args, _trace) -> int:
    counts = index.build_index(
        cfg,
        only=set(args.source) if args.source else None,
        force=args.force,
        local_limit=args.limit,
    )
    _emit(
        counts,
        args.json,
        lambda d: (
            print(
                f"Indexados {d['documents']} documentos ({d['chunks']} chunks); "
                f"{d['skipped']} sin cambios de {d['candidates']} candidatos."
            ),
            [print(f"  ERROR {item['doc_id']}: {item['error']}") for item in d["errors"]],
        ),
    )
    return 1 if counts["errors"] else 0


def cmd_search(cfg, args, _trace) -> int:
    conn = _require_index(cfg)
    if conn is None:
        return 1
    try:
        rows = search.search(conn, args.query, limit=args.limit)
    finally:
        conn.close()
    data = {"query": args.query, "count": len(rows), "results": rows}
    _emit(
        data,
        args.json,
        lambda d: [
            print(
                f"[{row['score']:.3f}] {row['doc_id']} · {row['section'] or '(sin sección)'}"
                f" (p.{row['page']})\n    {row['snippet']}"
            )
            for row in d["results"]
        ]
        or print("Sin resultados."),
    )
    return 0


def cmd_get(cfg, args, _trace) -> int:
    conn = _require_index(cfg)
    if conn is None:
        return 1
    try:
        bundle = search.document_bundle(
            conn, args.doc_id, section=args.section, limit=args.limit
        )
    finally:
        conn.close()
    if bundle is None:
        print(f"latexkb: documento no indexado: {args.doc_id}", file=sys.stderr)
        return 1
    _emit(
        bundle,
        args.json,
        lambda d: (
            print(f"# {d['document']['title']} ({d['document']['doc_id']})"),
            print(f"url: {d['document']['url']}"),
            print(f"licencia: {d['document']['license']} · versión: {d['document']['version']}"),
            print(),
            [
                print(f"--- [{chunk['section']} · p.{chunk['page']}]\n{chunk['text']}\n")
                for chunk in d["chunks"]
            ],
        ),
    )
    return 0


def cmd_cite(cfg, args, _trace) -> int:
    conn = _require_index(cfg)
    if conn is None:
        return 1
    try:
        data = search.citation(conn, args.doc_id)
    finally:
        conn.close()
    if data is None:
        print(f"latexkb: documento no indexado: {args.doc_id}", file=sys.stderr)
        return 1
    _emit(
        data,
        args.json,
        lambda d: (
            print(f"{d['title']} [{d['doc_id']}]"),
            print(f"  url: {d['url']}"),
            print(f"  licencia: {d['license']} · versión: {d['version']} · fecha: {d['fetched_at']}"),
            print(f"  sha256: {d['sha256']}"),
        ),
    )
    return 0


def cmd_status(cfg, args, _trace) -> int:
    sources = registry.load_registry(cfg)
    lock = registry.load_lock(cfg)
    rows = []
    for src in sources:
        entry = lock["sources"].get(src.id) or {}
        rows.append(
            {
                "id": src.id,
                "kind": src.kind,
                "priority": src.priority,
                "update": src.update,
                "state": registry.source_state(src, entry),
                "fetched_at": entry.get("fetched_at", ""),
            }
        )
    summary = Counter(row["state"] for row in rows)
    data = {
        "sources": len(rows),
        "summary": dict(sorted(summary.items())),
        "rows": rows,
    }
    _emit(data, args.json, _human_status)
    if args.strict and (summary.get("stale") or summary.get("missing")):
        return 1
    return 0


def cmd_metrics(cfg, args, _trace) -> int:
    conn = store.connect_readonly(cfg) if cfg.index_path.is_file() else None
    try:
        data = metrics.collect(cfg, conn)
    finally:
        if conn is not None:
            conn.close()
    if not args.no_write:
        data["written_to"] = metrics.write(cfg, data)
    _emit(
        data,
        args.json,
        lambda d: [
            print(f"{key:<22} {json.dumps(value, ensure_ascii=False) if isinstance(value, dict) else value}")
            for key, value in d.items()
        ],
    )
    return 0


def cmd_trace(cfg, args, _trace) -> int:
    events = trace.read_events(cfg, last=args.last)
    data = {"count": len(events), "events": events}
    _emit(
        data,
        args.json,
        lambda d: [
            print(
                f"{event['ts']}  {event['run_id']}  {event['command']:<10} "
                f"{event['status']:<8} {event.get('duration_ms', 0)}ms"
            )
            for event in d["events"]
        ]
        or print("Sin eventos."),
    )
    return 0


def cmd_doctor(cfg, args, _trace) -> int:
    data = doctor.run(cfg)
    _emit(data, args.json, _human_doctor)
    return 0 if data["ok"] else 1


def cmd_audit(cfg, args, _trace) -> int:
    data = audit.run(cfg, skip_manifest=args.skip_manifest)
    _emit(data, args.json, _human_audit)
    return 0 if data["ok"] else 1


def cmd_eval(cfg, args, _trace) -> int:
    conn = _require_index(cfg)
    if conn is None:
        return 1
    try:
        data = evals.run(cfg, conn, k=args.k)
    finally:
        conn.close()
    _emit(data, args.json, _human_eval)
    summary = data["summary"]
    if args.strict:
        if summary["status"] != "ok":
            return 1
        if summary["recall_at_k"] < float(cfg.eval_config.get("min_recall", 0.7)):
            return 1
    return 0


def cmd_report(cfg, args, _trace) -> int:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    slug = re.sub(r"[^a-z0-9]+", "-", args.message.lower())[:40].strip("-") or "reporte"
    cfg.inbox_dir.mkdir(parents=True, exist_ok=True)
    path = cfg.inbox_dir / f"{stamp}-{args.kind}-{slug}.md"
    content = (
        f"# Reporte: {args.kind}\n\n"
        f"- fecha: {config.iso_now()}\n"
        f"- run_id: {_trace.run_id}\n"
        f"- comando: {_trace.command}\n"
        f"- tipo: {args.kind}\n\n"
        f"## Descripción\n\n{args.message}\n"
    )
    path.write_text(content, encoding="utf-8")
    data = {"written": path.relative_to(cfg.root).as_posix(), "kind": args.kind}
    _emit(data, args.json, lambda d: print(f"Reporte escrito en {d['written']}"))
    return 0


def _load_issues(cfg, args, *, required: bool = False):
    if args.issues:
        issues = triage.load_issues(Path(args.issues))
        triage.write_issues_snapshot(cfg, issues)
        return issues
    if args.github:
        issues = triage.github_issues(cfg)
        triage.write_issues_snapshot(cfg, issues)
        return issues
    cached = triage.cached_issues(cfg)
    if cached is not None:
        return cached
    if required:
        raise triage.TriageError(
            "no hay snapshot de issues; pasa --issues FILE o --github"
        )
    return []


def cmd_triage(cfg, args, _trace) -> int:
    action = args.action or "report"
    if action == "list":
        reports = triage.pending(cfg)
        data = {
            "count": len(reports),
            "pending": [
                {
                    "report": report.name,
                    "kind": report.kind,
                    "created": report.created,
                    "summary": report.summary,
                }
                for report in reports
            ],
        }
        _emit(data, args.json, _human_triage_list)
        return 0
    if action == "resolve":
        if not args.report:
            print("latexkb: falta el reporte a resolver", file=sys.stderr)
            return 2
        if not args.disposition:
            print(
                "latexkb: falta --as issue|source|reference|discard",
                file=sys.stderr,
            )
            return 2
        issues = _load_issues(cfg, args, required=args.disposition == "issue")
        entry = triage.resolve(
            cfg,
            args.report,
            args.disposition,
            issue=args.issue,
            source=args.source,
            reference=args.reference,
            note=args.note,
            issues=issues,
        )
        _emit(
            entry,
            args.json,
            lambda item: print(
                f"Procesado {item['report']} → {item['disposition']} {item['target']}".rstrip()
            ),
        )
        return 0
    issues = _load_issues(cfg, args)
    plan = triage.build_plan(cfg, issues)
    written = None if args.no_write else triage.write_plan(cfg, plan)
    data = {"plan": plan}
    if written:
        data["written"] = written
    _emit(data, args.json, lambda item: _human_triage(item["plan"], item.get("written")))
    if args.strict and plan["pending"]:
        return 1
    return 0


def cmd_pipeline(cfg, args, _trace) -> int:
    steps: list[dict] = []

    validation = _run_validation(cfg)
    steps.append(
        {
            "step": "validate",
            "status": "ok" if validation["ok"] else "error",
            "detail": f"{len(validation['errors'])} errores, {validation['sources']} fuentes",
        }
    )

    audit_data = audit.run(cfg, skip_manifest=args.skip_manifest)
    steps.append(
        {
            "step": "audit",
            "status": "ok" if audit_data["ok"] else "error",
            "detail": f"{audit_data['errors']} errores, {audit_data['warnings']} avisos",
        }
    )

    doctor_data = doctor.run(cfg)
    steps.append(
        {
            "step": "doctor",
            "status": "ok" if doctor_data["ok"] else "error",
            "detail": f"health {doctor_data['score']}/100",
        }
    )

    conn = store.connect_readonly(cfg) if cfg.index_path.is_file() else None
    try:
        metrics_data = metrics.collect(cfg, conn)
        metrics.write(cfg, metrics_data)
        steps.append(
            {
                "step": "metrics",
                "status": "ok",
                "detail": f"{metrics_data['index']['documents']} docs, "
                f"{metrics_data['index']['chunks']} chunks",
            }
        )
        if conn is not None and evals.golden_path(cfg).is_file():
            eval_data = evals.run(cfg, conn, k=args.k)
            summary = eval_data["summary"]
            steps.append(
                {
                    "step": "eval",
                    "status": "ok" if summary["status"] in ("ok", "not-evaluable") else "error",
                    "detail": f"recall@{summary['k']}={summary['recall_at_k']} mrr={summary['mrr']}",
                }
            )
        else:
            steps.append(
                {"step": "eval", "status": "skip", "detail": "sin índice o golden set"}
            )
    finally:
        if conn is not None:
            conn.close()

    ok = all(step["status"] in ("ok", "skip") for step in steps)
    data = {"ok": ok, "steps": steps}
    _emit(
        data,
        args.json,
        lambda d: (
            [print(f"[{step['status'].upper():<5}] {step['step']:<10} {step['detail']}") for step in d["steps"]],
            print(),
            print("Pipeline:", "OK" if d["ok"] else "FALLÓ"),
        ),
    )
    return 0 if ok else 1


def cmd_version(cfg, args, _trace) -> int:
    data = {"name": "latexkb", "version": __version__, "project_version": cfg.version}
    _emit(data, args.json, lambda d: print(f"latexkb {d['version']} (proyecto {d['project_version']})"))
    return 0


# --------------------------------------------------------------------------- #
# Parser y dispatch
# --------------------------------------------------------------------------- #

HANDLERS = {
    "validate": cmd_validate,
    "sync": cmd_sync,
    "index": cmd_index,
    "search": cmd_search,
    "get": cmd_get,
    "cite": cmd_cite,
    "status": cmd_status,
    "metrics": cmd_metrics,
    "trace": cmd_trace,
    "doctor": cmd_doctor,
    "audit": cmd_audit,
    "eval": cmd_eval,
    "report": cmd_report,
    "triage": cmd_triage,
    "pipeline": cmd_pipeline,
    "version": cmd_version,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="latexkb",
        description="Base de conocimiento LaTeX: monitorear, medir, trazar, observar y testear.",
    )
    parser.add_argument("--root", default=None, help="raíz del proyecto (por defecto: kb.toml hacia arriba)")
    parser.add_argument("--version", action="version", version=f"latexkb {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="salida JSON")

    sub.add_parser("validate", parents=[common], help="valida registry y frontmatter")
    p = sub.add_parser("sync", parents=[common], help="adquiere fuentes (red o TeX Live local)")
    p.add_argument("--local", action="store_true", help="solo fuentes locales de TeX Live")
    p.add_argument("--source", action="append", help="ID de fuente (repetible)")
    p.add_argument("--check", action="store_true", help="comprueba cambios sin escribir")
    p.add_argument("--limit", type=int, default=None, help="máximo de archivos locales")
    p.add_argument("--strict", action="store_true", help="falla si alguna fuente da error")
    p = sub.add_parser("index", parents=[common], help="construye el índice FTS5")
    p.add_argument("--source", action="append", help="indexa solo estos IDs")
    p.add_argument("--force", action="store_true", help="reindexa aunque no cambie el hash")
    p.add_argument("--limit", type=int, default=None, help="máximo de archivos locales")
    p = sub.add_parser("search", parents=[common], help="busca en el índice")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=8)
    p = sub.add_parser("get", parents=[common], help="recupera un documento o sección")
    p.add_argument("doc_id")
    p.add_argument("--section", default=None)
    p.add_argument("--limit", type=int, default=50)
    p = sub.add_parser("cite", parents=[common], help="cita un documento con procedencia")
    p.add_argument("doc_id")
    sub.add_parser("status", parents=[common], help="estado de frescura de las fuentes").add_argument(
        "--strict", action="store_true", help="falla si hay fuentes stale o sin lock"
    )
    p = sub.add_parser("metrics", parents=[common], help="instantánea de métricas")
    p.add_argument("--no-write", action="store_true")
    p = sub.add_parser("trace", parents=[common], help="últimos eventos de ejecución")
    p.add_argument("--last", type=int, default=20)
    sub.add_parser("doctor", parents=[common], help="diagnóstico de entorno y salud")
    p = sub.add_parser("audit", parents=[common], help="manifiesto, presupuestos, procedencia, licencias, enlaces")
    p.add_argument("--skip-manifest", action="store_true", help="omite el manifiesto de archivos")
    p = sub.add_parser("eval", parents=[common], help="evalúa recall@k / MRR del golden set")
    p.add_argument("--k", type=int, default=None)
    p.add_argument("--strict", action="store_true", help="falla si no es evaluable o baja el recall mínimo")
    p = sub.add_parser("report", parents=[common], help="registra un hueco o problema en inbox/")
    p.add_argument("message")
    p.add_argument("--kind", choices=("gap", "error", "source", "idea"), default="gap")
    p = sub.add_parser(
        "triage", parents=[common], help="triage de inbox: clasifica, enlaza y cierra reportes"
    )
    p.add_argument(
        "action", nargs="?", default="report", choices=("report", "list", "resolve"),
        help="acción (por defecto: report)",
    )
    p.add_argument("report", nargs="?", help="reporte a resolver (acción resolve)")
    p.add_argument(
        "--as", dest="disposition", choices=("issue", "source", "reference", "discard"),
        help="destino del reporte resuelto",
    )
    p.add_argument("--issue", type=int, help="número de issue existente")
    p.add_argument("--source", help="ID de fuente del registry")
    p.add_argument("--reference", help="ruta de referencia existente")
    p.add_argument("--note", default="", help="nota de trazabilidad")
    p.add_argument("--issues", default=None, help="snapshot JSON de issues (gh issue list --json ...)")
    p.add_argument("--github", action="store_true", help="consulta las issues con gh")
    p.add_argument("--strict", action="store_true", help="falla si quedan reportes pendientes")
    p.add_argument("--no-write", action="store_true", help="no escribe artefactos en reports/triage")
    p = sub.add_parser("pipeline", parents=[common], help="validate + audit + doctor + metrics + eval")
    p.add_argument("--k", type=int, default=None)
    p.add_argument("--skip-manifest", action="store_true")
    sub.add_parser("version", parents=[common], help="versión de latexkb y del proyecto")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        cfg = config.load(args.root)
    except config.ConfigError as exc:
        print(f"latexkb: {exc}", file=sys.stderr)
        return 2
    payload = {
        key: value
        for key, value in vars(args).items()
        if key not in ("command", "root", "json") and value not in (None, False, [])
    }
    with trace.run(cfg, args.command, payload) as run_trace:
        try:
            code = HANDLERS[args.command](cfg, args, run_trace)
        except (
            config.ConfigError,
            registry.RegistryError,
            search.SearchError,
            evals.EvalError,
            fetch.FetchError,
            store.StoreError,
            triage.TriageError,
        ) as exc:
            print(f"latexkb: {exc}", file=sys.stderr)
            run_trace.record(status="error", error=str(exc))
            return 1
        except KeyboardInterrupt:
            run_trace.record(status="interrupted")
            return 130
        except Exception as exc:  # noqa: BLE001 - error inesperado controlado
            if os.environ.get("LATEXKB_DEBUG"):
                raise
            print(
                f"latexkb: error inesperado: {type(exc).__name__}: {exc}",
                file=sys.stderr,
            )
            run_trace.record(status="error", error=str(exc))
            return 1
        run_trace.record(status="ok" if code == 0 else "fail", exit_code=code)
        return code
