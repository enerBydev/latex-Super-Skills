"""CLI latexkb: una interfaz para validar, sincronizar, indexar, buscar, medir,
trazar, observar y testear la base de conocimiento LaTeX."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from . import (
    __version__,
    audit,
    bundled,
    config,
    doctor,
    embeddings,
    evals,
    fetch,
    frontmatter,
    index,
    metrics,
    notes,
    registry,
    release,
    search,
    store,
    trace,
    triage,
    usage,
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


def _open_index(cfg: config.Config):
    """Abre el índice solo si existe y tiene documentos; si no, devuelve None.

    Un índice recién creado (por ejemplo, `index` antes de cualquier `sync`)
    está vacío y no debe impedir el fallback a las referencias incluidas.
    """
    if not cfg.index_path.is_file():
        return None
    conn = store.connect_readonly(cfg)
    if conn is None:
        return None
    if not store.has_documents(conn):
        conn.close()
        return None
    return conn


def _missing_document(doc_id: str, *, had_index: bool) -> None:
    """Error de documento ausente, sin ocultar que además falta el índice."""
    message = f"latexkb: documento no indexado: {doc_id}"
    if not had_index:
        message += " (no hay índice; tampoco es una referencia incluida)"
    print(message, file=sys.stderr)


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


def _human_note(data: dict) -> None:
    print(f"Nota: {data['note']} -> references/{data['target'] or '?'}")
    for finding in data["findings"]:
        print(f"[{finding['severity'].upper():<5}] {finding['check']}: {finding['message']}")
    for snippet in data["snippets"]:
        print(
            f"[{'OK' if snippet['ok'] else 'FAIL':<4}] snippet línea {snippet['line']} "
            f"({snippet['engine']})"
        )
    if data.get("written"):
        print(f"Promovida a {data['written']}")
    elif data.get("dry_run") and data["ok"]:
        print("Dry-run: no se escribió nada")
    print("Revisión:", "OK" if data["ok"] else "FALLÓ")


def _human_search(data: dict) -> None:
    if not data["results"]:
        print("Sin resultados.")
        return
    for row in data["results"]:
        if data["mode"] == "hybrid":
            rank = f"rrf={row['score']:.4f} vec={row.get('vector_score', 0.0):.3f}"
        else:
            rank = f"{row['score']:.3f}"
        print(
            f"[{rank}] {row['doc_id']} · {row['section'] or '(sin sección)'}"
            f" (p.{row['page']})\n    {row['snippet']}"
        )


def _human_get_bundle(data: dict) -> None:
    document = data["document"]
    print(f"# {document['title']} ({document['doc_id']})")
    print(f"url: {document['url']}")
    if data.get("source") == "bundled":
        print(
            f"licencia: {document['license']} · "
            f"verificado: {document.get('last_verified') or '—'}"
        )
    else:
        print(f"licencia: {document['license']} · versión: {document['version']}")
    print()
    for chunk in data["chunks"]:
        print(f"--- [{chunk['section']} · p.{chunk['page']}]\n{chunk['text']}\n")


def _human_citation(data: dict) -> None:
    print(f"{data['title']} [{data['doc_id']}]")
    if data.get("source") == "bundled":
        print(f"  ruta: {data['path']}")
        print(f"  fuentes: {', '.join(data.get('sources') or []) or '—'}")
        print(
            f"  licencia: {data['license']} · "
            f"verificado: {data.get('last_verified') or '—'}"
        )
        return
    print(f"  url: {data['url']}")
    print(f"  licencia: {data['license']} · versión: {data['version']} · fecha: {data['fetched_at']}")
    print(f"  sha256: {data['sha256']}")


def _human_benchmark(data: dict) -> None:
    def line(name: str, summary: dict) -> None:
        print(
            f"{name:<7} recall@{summary['k']}={summary['recall_at_k']} "
            f"MRR={summary['mrr']} media={summary['mean_latency_ms']}ms "
            f"p95={summary['p95_latency_ms']}ms "
            f"({summary['evaluable']} evaluables/{summary['cases']})"
        )

    line("FTS5", data["fts"])
    if data.get("hybrid"):
        line("Híbrido", data["hybrid"])
        delta = data["delta"]
        print(
            f"Delta: recall {delta['recall_at_k']:+.4f} · MRR {delta['mrr']:+.4f} · "
            f"latencia media {delta['mean_latency_ms']:+.3f}ms"
        )
        cost = data.get("cost") or {}
        print(
            f"Coste: {cost.get('chunks', 0)} chunks en {cost.get('build_seconds', 0)}s "
            f"({cost.get('chunks_per_second', 0)} chunks/s)"
        )
    if data.get("warning"):
        print(f"Aviso: {data['warning']}")
def _human_package(data: dict) -> None:
    print(f"tarball:  {data['tarball']}")
    print(f"sha256:   {data['sha256']}")
    print(f"archivos: {data['files']}")
    if "reproducible" in data:
        print(f"reproducible: {data['reproducible']}")
    if "verified" in data:
        print(f"verificado: {data['verified']}")
    print("OK" if data["ok"] else "FALLÓ")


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
    print(f"Cobertura: {summary['coverage']:.1%} ({summary['evaluable']}/{summary['cases']})")
    if summary.get("quality_warning"):
        print(f"Aviso: {summary['quality_warning']}")


def _ms(value) -> str:
    return "-" if value is None else f"{value:.1f}"


def _human_usage(view: str, data: dict) -> None:
    source = data["source"]
    filters = data["filters"]
    header = [f"{source['events_matched']} eventos"]
    if filters["since"]:
        header.append(f"desde {filters['since']}")
    if filters["agent"]:
        header.append(f"agente={filters['agent']}")
    if filters["command"]:
        header.append(f"comando={filters['command']}")
    print("Uso:", ", ".join(header))
    if source["legacy_without_agent"]:
        print(
            f"Nota: {source['legacy_without_agent']} eventos antiguos sin etiqueta "
            "de agente se agrupan como 'unknown'."
        )
    if source["undated_excluded"]:
        print(
            f"Nota: {source['undated_excluded']} eventos sin fecha válida "
            "quedaron fuera de --since."
        )
    print()
    if not data["totals"]["events"]:
        print("Sin eventos.")
        return
    if view == "summary":
        print(
            f"{'AGENT':<24} {'EVENTS':>6} {'OK':>4} {'ERR':>4} {'FAIL':>4} "
            f"{'AVG_MS':>9} {'P95_MS':>9} {'SEARCH':>6} {'EMPTY':>5} {'DOCS':>5}  LAST"
        )
        for name, bucket in data["agents"].items():
            duration = bucket["duration_ms"]
            searches = bucket["searches"]
            print(
                f"{name:<24} {bucket['events']:>6} {bucket['ok']:>4} "
                f"{bucket['error']:>4} {bucket['fail']:>4} "
                f"{_ms(duration['avg_ms']):>9} {_ms(duration['p95_ms']):>9} "
                f"{searches['events']:>6} {searches['empty']:>5} "
                f"{bucket['documents']['retrieved']:>5}  {bucket['last_seen'] or '-'}"
            )
        print()
        print(f"{'COMMAND':<24} {'EVENTS':>6} {'OK':>4} {'ERR':>4} {'AVG_MS':>9}")
        for name, bucket in data["commands"].items():
            print(
                f"{name:<24} {bucket['events']:>6} {bucket['ok']:>4} "
                f"{bucket['error']:>4} {_ms(bucket['duration_ms']['avg_ms']):>9}"
            )
    elif view == "time":
        print(
            f"{'AGENT':<24} {'EVENTS':>6} {'TOTAL_MS':>10} {'AVG_MS':>9} "
            f"{'P50_MS':>9} {'P95_MS':>9} {'MAX_MS':>9}"
        )
        for name, bucket in data["agents"].items():
            duration = bucket["duration_ms"]
            print(
                f"{name:<24} {duration['count']:>6} {duration['total_ms']:>10.1f} "
                f"{_ms(duration['avg_ms']):>9} {_ms(duration['p50_ms']):>9} "
                f"{_ms(duration['p95_ms']):>9} {_ms(duration['max_ms']):>9}"
            )
    elif view == "documents":
        print(
            f"{'AGENT':<24} {'RETRIEVED':>10} {'CHUNKS':>8} "
            f"{'MEASURED':>9} {'UNMEASURED':>11}"
        )
        for name, bucket in data["agents"].items():
            documents = bucket["documents"]
            print(
                f"{name:<24} {documents['retrieved']:>10} {documents['chunks']:>8} "
                f"{documents['events_measured']:>9} {documents['events_unmeasured']:>11}"
            )
    elif view == "empty":
        print(
            f"{'AGENT':<24} {'SEARCHES':>9} {'EMPTY':>6} {'WITH_RESULTS':>13} "
            f"{'UNMEASURED':>11} {'FAILED':>7} {'EMPTY_RATE':>11}"
        )
        for name, bucket in data["agents"].items():
            searches = bucket["searches"]
            rate = "-" if searches["empty_rate"] is None else f"{searches['empty_rate']:.1%}"
            print(
                f"{name:<24} {searches['events']:>9} {searches['empty']:>6} "
                f"{searches['with_results']:>13} {searches['unmeasured']:>11} "
                f"{searches['failed']:>7} {rate:>11}"
            )
    elif view == "days":
        print(
            f"{'DAY':<12} {'EVENTS':>6} {'OK':>4} {'ERR':>4} {'FAIL':>4} "
            f"{'AVG_MS':>9} {'P95_MS':>9}"
        )
        for name, bucket in data["days"].items():
            duration = bucket["duration_ms"]
            print(
                f"{name:<12} {bucket['events']:>6} {bucket['ok']:>4} "
                f"{bucket['error']:>4} {bucket['fail']:>4} "
                f"{_ms(duration['avg_ms']):>9} {_ms(duration['p95_ms']):>9}"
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
            detail = fetch.redact_error(str(exc), src.url)
            results.append({"id": src.id, "status": "error", "detail": detail})
            if not args.check:
                lock["sources"][src.id] = {
                    **(entry or {}),
                    "status": "error",
                    "error": detail,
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
            updated = dict(result.extra)
            updated.pop("error", None)
            lock["sources"][src.id] = updated
        elif result.status == "unsupported":
            lock["sources"][src.id] = dict(result.extra)
        elif result.status != "would-update":
            merged = {**(entry or {}), **result.extra}
            merged.pop("error", None)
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
        with_embeddings=args.embeddings,
    )
    _emit(
        counts,
        args.json,
        lambda d: (
            print(
                f"Indexados {d['documents']} documentos ({d['chunks']} chunks); "
                f"{d['skipped']} sin cambios de {d['candidates']} candidatos."
            ),
            (
                print(
                    f"  Poda: {d['pruned']['documents']} documentos obsoletos "
                    f"({d['pruned']['chunks']} chunks) eliminados."
                )
                if d.get("pruned", {}).get("documents")
                else (
                    print(f"  Poda: omitida ({d['pruning']['reason']}).")
                    if not d.get("pruning", {}).get("applied", True)
                    else None
                )
            ),
            [print(f"  ERROR {item['doc_id']}: {item['error']}") for item in d["errors"]],
            [print(f"  AVISO {warning}") for warning in d.get("warnings", [])],
            (
                print(
                    f"  Embeddings: {d['embeddings']['embedded']} chunks "
                    f"({d['embeddings']['dim']}d, {d['embeddings']['seconds']}s)."
                )
                if d.get("embeddings")
                else None
            ),
        ),
    )
    return 1 if counts["errors"] else 0


def _search_bundled(cfg, args, _trace) -> int:
    """Búsqueda de nivel 0 cuando todavía no hay índice FTS5."""
    rows = bundled.search_bundled(cfg, args.query, limit=args.limit)
    _trace.extra.update(
        {
            "results": len(rows),
            "empty": not rows,
            "documents": len({row["doc_id"] for row in rows}),
        }
    )
    if not args.json:
        print(
            "latexkb: aviso: sin índice; se buscan las referencias incluidas en el pack",
            file=sys.stderr,
        )
    data = {
        "query": args.query,
        "mode": "bundled",
        "source": "bundled",
        "count": len(rows),
        "results": rows,
    }
    _emit(data, args.json, _human_search)
    return 0


def cmd_search(cfg, args, _trace) -> int:
    conn = _open_index(cfg)
    if conn is None:
        return _search_bundled(cfg, args, _trace)
    hybrid = bool(args.hybrid or embeddings.Settings.from_config(cfg).search == "hybrid")
    warning = ""
    try:
        if hybrid:
            try:
                backend = embeddings.load_backend(cfg)
            except embeddings.EmbeddingError as exc:
                warning = f"{exc}; se usa FTS5"
                hybrid = False
            if hybrid:
                key = embeddings.model_key(backend)
                if not embeddings.has_embedding_table(conn):
                    warning = (
                        "el índice no tiene tabla de embeddings (schema v1); se usa FTS5 "
                        "(reindexa con 'latexkb index')"
                    )
                    hybrid = False
                else:
                    indexed = conn.execute(
                        "SELECT COUNT(*) FROM chunk_embeddings WHERE model = ?", (key,)
                    ).fetchone()[0]
                    if not indexed:
                        warning = (
                            f"no hay embeddings indexados para {key}; se usa FTS5 "
                            "(ejecuta 'latexkb index --embeddings')"
                        )
                        hybrid = False
            if hybrid:
                rows = embeddings.hybrid_search(conn, args.query, backend, limit=args.limit)
            else:
                rows = search.search(conn, args.query, limit=args.limit)
        else:
            rows = search.search(conn, args.query, limit=args.limit)
    finally:
        conn.close()
    attempted = "hybrid" if hybrid else "fts"
    fallback = None
    if not rows:
        # El índice puede existir y no cubrir lo que sí viaja en el pack
        # (corpus incompleto, fuente retirada, consulta de otra materia):
        # degradar a las referencias incluidas en vez de devolver vacío.
        rows = bundled.search_bundled(cfg, args.query, limit=args.limit)
        fallback = attempted
    mode = "bundled" if fallback else attempted
    _trace.extra.update(
        {
            "results": len(rows),
            "empty": not rows,
            "documents": len({row["doc_id"] for row in rows}),
            "fallback": fallback,
        }
    )
    if warning:
        print(f"latexkb: aviso: {warning}", file=sys.stderr)
    if fallback:
        print(
            "latexkb: aviso: el índice no devolvió resultados; "
            "se buscan las referencias incluidas en el pack",
            file=sys.stderr,
        )
    data = {
        "query": args.query,
        "mode": mode,
        "count": len(rows),
        "results": rows,
    }
    if fallback:
        data["source"] = "bundled"
        data["fallback"] = fallback
    if warning:
        data["warning"] = warning
    _emit(data, args.json, _human_search)
    return 0

def cmd_get(cfg, args, _trace) -> int:
    bundle = None
    conn = _open_index(cfg)
    had_index = conn is not None
    if conn is not None:
        try:
            bundle = search.document_bundle(
                conn, args.doc_id, section=args.section, limit=args.limit
            )
        finally:
            conn.close()
    if bundle is None:
        bundle = bundled.document(cfg, args.doc_id, section=args.section, limit=args.limit)
    if bundle is None:
        _trace.extra.update({"documents": 0, "chunks": 0})
        _missing_document(args.doc_id, had_index=had_index)
        return 1
    _trace.extra.update({"documents": 1, "chunks": len(bundle["chunks"])})
    _emit(bundle, args.json, _human_get_bundle)
    return 0


def cmd_cite(cfg, args, _trace) -> int:
    data = None
    conn = _open_index(cfg)
    had_index = conn is not None
    if conn is not None:
        try:
            data = search.citation(conn, args.doc_id)
        finally:
            conn.close()
    if data is None:
        data = bundled.citation(cfg, args.doc_id)
    _trace.extra["documents"] = 1 if data is not None else 0
    if data is None:
        _missing_document(args.doc_id, had_index=had_index)
        return 1
    _emit(data, args.json, _human_citation)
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
                "state": registry.source_state(src, entry, cfg.root),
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


def cmd_usage(cfg, args, _trace) -> int:
    events = trace.read_events(cfg)
    try:
        data = usage.aggregate(
            events, since=args.since, agent=args.agent, command=args.command_filter
        )
    except ValueError as exc:
        print(f"latexkb: {exc}", file=sys.stderr)
        return 2
    _emit(data, args.json, lambda d: _human_usage(args.view, d))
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
        if summary["coverage"] < summary["min_coverage"]:
            print(
                f"latexkb: cobertura {summary['coverage']:.1%} "
                f"({summary['evaluable']}/{summary['cases']}) por debajo del mínimo "
                f"{summary['min_coverage']:.1%}: recall@k y MRR no son representativos",
                file=sys.stderr,
            )
            return 1
        if summary["recall_at_k"] < float(cfg.eval_config.get("min_recall", 0.7)):
            return 1
    return 0


def cmd_benchmark(cfg, args, _trace) -> int:
    conn = _require_index(cfg)
    if conn is None:
        return 1
    try:
        data = embeddings.benchmark(cfg, conn, k=args.k)
    finally:
        conn.close()
    _emit(data, args.json, _human_benchmark)
    return 0


def cmd_report(cfg, args, _trace) -> int:
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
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
def cmd_notes(cfg, args, _trace) -> int:
    if args.notes_command == "list":
        data = notes.list_notes(cfg)
        _emit(
            data,
            args.json,
            lambda d: [
                print(
                    f"{row['note']:<40} {row['status'] or '(sin estado)':<12} "
                    f"{'promoted' if row['promoted'] else row['target']}"
                )
                for row in d["rows"]
            ]
            or print("Sin notas."),
        )
        return 0
    if args.notes_command == "review":
        data = notes.review(cfg, args.path, engine=args.engine)
        _emit(data, args.json, _human_note)
        return 0 if data["ok"] else 1
    data = notes.promote(cfg, args.path, dry_run=args.dry_run, engine=args.engine)
    _emit(data, args.json, _human_note)
    return 0 if data["ok"] and (data["promoted"] or data["dry_run"]) else 1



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


def cmd_package(cfg, args, _trace) -> int:
    if args.verify:
        data = release.verify(args.verify, dest=args.extract)
    else:
        package = release.build(cfg, out_dir=args.out, epoch=args.epoch)
        data = package.as_dict()
        if args.check:
            again = release.build(cfg, out_dir=args.out, epoch=args.epoch)
            data["reproducible"] = package.sha256 == again.sha256
            if not data["reproducible"]:
                data["ok"] = False
        verified = release.verify(package.path, dest=args.extract)
        data["verified"] = verified["ok"]
        data["ok"] = data["ok"] and verified["ok"]
    _emit(data, args.json, _human_package)
    return 0 if data["ok"] else 1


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
    "usage": cmd_usage,
    "doctor": cmd_doctor,
    "audit": cmd_audit,
    "eval": cmd_eval,
    "report": cmd_report,
    "triage": cmd_triage,
    "notes": cmd_notes,
    "pipeline": cmd_pipeline,
    "benchmark": cmd_benchmark,
    "package": cmd_package,
    "version": cmd_version,
}


def _non_negative_int(value: str) -> int:
    """Tipo argparse para --limit: rechaza negativos en vez de truncar la lista."""
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"entero no válido: {value!r}") from exc
    if number < 0:
        raise argparse.ArgumentTypeError(f"debe ser >= 0 (recibido {number})")
    return number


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
    p.add_argument(
        "--limit",
        type=_non_negative_int,
        default=None,
        help="máximo de archivos (local o git; 0 = sin tope)",
    )
    p.add_argument("--strict", action="store_true", help="falla si alguna fuente da error")
    p = sub.add_parser("index", parents=[common], help="construye el índice FTS5")
    p.add_argument("--source", action="append", help="indexa solo estos IDs")
    p.add_argument("--force", action="store_true", help="reindexa aunque no cambie el hash")
    p.add_argument(
        "--limit",
        type=_non_negative_int,
        default=None,
        help="máximo de archivos locales (0 = sin tope)",
    )
    p.add_argument(
        "--embeddings",
        action="store_true",
        help="vectoriza también los chunks (opcional; requiere backend)",
    )
    p = sub.add_parser("search", parents=[common], help="busca en el índice")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=8)
    p.add_argument(
        "--hybrid",
        action="store_true",
        help="fusiona FTS5 con embeddings; degrada a FTS5 si no hay backend",
    )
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
    p = sub.add_parser("usage", parents=[common], help="métricas de uso por agente desde las trazas")
    p.add_argument("--since", default=None, help="ventana ISO-8601 o relativa (7d, 24h, 30m, 2w)")
    p.add_argument("--agent", default=None, help="filtra por etiqueta de agente normalizada")
    p.add_argument("--command", dest="command_filter", default=None, help="filtra por comando")
    p.add_argument(
        "--view",
        choices=("summary", "time", "documents", "empty", "days"),
        default="summary",
        help="vista humana (el JSON siempre incluye todo)",
    )
    sub.add_parser("doctor", parents=[common], help="diagnóstico de entorno y salud")
    p = sub.add_parser("audit", parents=[common], help="manifiesto, presupuestos, procedencia, licencias, enlaces")
    p.add_argument("--skip-manifest", action="store_true", help="omite el manifiesto de archivos")
    p = sub.add_parser("notes", help="revisa y promueve notas a references/")
    notes_sub = p.add_subparsers(dest="notes_command", required=True)
    notes_sub.add_parser("list", parents=[common], help="lista notas, estado y destino")
    for name, help_text in (
        ("review", "valida una nota sin escribir"),
        ("promote", "promueve una nota si pasa la revisión"),
    ):
        note_parser = notes_sub.add_parser(name, parents=[common], help=help_text)
        note_parser.add_argument("path", help="ruta de la nota (notes/*.md)")
        note_parser.add_argument("--engine", default=None, help="motor TeX (nombre o ruta)")
        if name == "promote":
            note_parser.add_argument("--dry-run", action="store_true", help="revisa sin escribir")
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
    p = sub.add_parser("benchmark", parents=[common], help="compara FTS5 vs híbrido (recall, MRR, latencia)")
    p.add_argument("--k", type=int, default=None)
    p = sub.add_parser("package", parents=[common], help="empaqueta un release reproducible (tarball + SHA256)")
    p.add_argument("--out", default=None, help="directorio de salida (por defecto: dist/)")
    p.add_argument("--check", action="store_true", help="construye dos veces y exige el mismo SHA256")
    p.add_argument("--verify", default=None, metavar="TARBALL", help="verifica un tarball existente")
    p.add_argument("--extract", default=None, metavar="DIR", help="extrae en DIR para probar el consumidor")
    p.add_argument("--epoch", type=int, default=None, help="fecha fija (por defecto SOURCE_DATE_EPOCH o 0)")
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
            release.ReleaseError,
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
