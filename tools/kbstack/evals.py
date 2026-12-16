"""Evaluación de recuperación: golden set, recall@k y MRR."""

from __future__ import annotations

import fnmatch
import json
import math
import time
import tomllib
from pathlib import Path

from . import config, search, store


class EvalError(RuntimeError):
    """El golden set está mal formado."""


# Por debajo de esta fracción de casos evaluables, recall@k y MRR no
# representan la recuperación real: se avisa en vez de publicar un 1.0 engañoso.
DEFAULT_MIN_COVERAGE = 0.5


def _matches(doc_id: str, patterns: list[str]) -> bool:
    """Una entrada esperada puede ser exacta o un comodín (fnmatch)."""
    for pattern in patterns:
        if any(char in pattern for char in "*?["):
            if fnmatch.fnmatchcase(doc_id, pattern):
                return True
        elif doc_id == pattern:
            return True
    return False


def golden_path(cfg: config.Config) -> Path:
    return cfg.root / "evals" / "golden.toml"


def load_golden(cfg: config.Config) -> list[dict]:
    """Carga y valida evals/golden.toml."""
    path = golden_path(cfg)
    if not path.is_file():
        return []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise EvalError(f"golden.toml inválido: {exc}") from exc
    cases = data.get("case", [])
    if not isinstance(cases, list):
        raise EvalError("golden.toml: 'case' debe ser una lista [[case]]")
    seen: set[str] = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise EvalError(f"caso #{index}: debe ser una tabla")
        case_id = str(case.get("id") or f"case-{index:02d}")
        if case_id in seen:
            raise EvalError(f"caso {case_id!r}: id duplicado")
        seen.add(case_id)
        if not str(case.get("question", "")).strip():
            raise EvalError(f"caso {case_id!r}: question vacía")
        expected = case.get("expected")
        if not isinstance(expected, list) or not expected:
            raise EvalError(f"caso {case_id!r}: expected debe ser una lista no vacía")
        case["id"] = case_id
    return cases


def min_coverage(cfg: config.Config) -> float:
    return float(cfg.eval_config.get("min_coverage", DEFAULT_MIN_COVERAGE))


def coverage_summary(cfg: config.Config, evaluable: int, cases: int) -> dict:
    """Cobertura del golden set y aviso de calidad si es baja."""
    coverage = round(evaluable / cases, 4) if cases else 0.0
    threshold = min_coverage(cfg)
    warning = ""
    if cases and coverage < threshold:
        warning = (
            f"cobertura baja: {evaluable}/{cases} casos evaluables "
            f"({coverage:.1%}); recall@k y MRR no son representativos"
        )
    return {
        "coverage": coverage,
        "min_coverage": threshold,
        "quality_warning": warning,
    }


def coverage(cfg: config.Config, conn) -> dict:
    """Cobertura del golden set contra el índice, sin ejecutar búsquedas."""
    cases = load_golden(cfg)
    indexed = {doc["doc_id"] for doc in store.list_documents(conn)}
    evaluable = sum(
        1
        for case in cases
        if any(
            _matches(doc, [str(item) for item in case["expected"]]) for doc in indexed
        )
    )
    return {
        "cases": len(cases),
        "evaluable": evaluable,
        **coverage_summary(cfg, evaluable, len(cases)),
    }


def run(
    cfg: config.Config,
    conn,
    k: int | None = None,
    write_report: bool = True,
    search_fn=None,
) -> dict:
    """Ejecuta el golden set contra el índice y resume recall@k / MRR.

    `search_fn` permite medir otra recuperación (p. ej. la híbrida) con las
    mismas preguntas y el mismo k sin cambiar el camino FTS5 por defecto.
    """
    search_fn = search_fn or search.search
    k = int(k or cfg.eval_config.get("k", 5))
    k = max(1, min(k, 50))
    cases = load_golden(cfg)
    indexed = {doc["doc_id"] for doc in store.list_documents(conn)}
    results: list[dict] = []
    for case in cases:
        started = time.perf_counter()
        hits = search_fn(conn, case["question"], limit=k)
        latency_ms = round((time.perf_counter() - started) * 1000, 3)
        ranked = search.dedupe_docs(hits)
        expected = [str(doc) for doc in case["expected"]]
        evaluable = any(_matches(doc, expected) for doc in indexed)
        rank = next(
            (pos + 1 for pos, doc in enumerate(ranked) if _matches(doc, expected)),
            None,
        )
        results.append(
            {
                "id": case["id"],
                "question": case["question"],
                "expected": expected,
                "retrieved": ranked,
                "evaluable": evaluable,
                "recall": 1.0 if rank else 0.0,
                "rank": rank,
                "mrr": round(1 / rank, 4) if rank else 0.0,
                "latency_ms": latency_ms,
            }
        )
    evaluated_cases = [result for result in results if result["evaluable"]]
    latencies = sorted(result["latency_ms"] for result in results)
    p95_index = max(0, math.ceil(0.95 * len(latencies)) - 1) if latencies else 0
    summary = {
        "status": "ok" if evaluated_cases else "not-evaluable",
        "k": k,
        "cases": len(results),
        "evaluable": len(evaluated_cases),
        "not_evaluable": len(results) - len(evaluated_cases),
        "recall_at_k": (
            round(sum(result["recall"] for result in evaluated_cases) / len(evaluated_cases), 4)
            if evaluated_cases
            else 0.0
        ),
        "mrr": (
            round(sum(result["mrr"] for result in evaluated_cases) / len(evaluated_cases), 4)
            if evaluated_cases
            else 0.0
        ),
        "hits": sum(1 for result in evaluated_cases if result["rank"]),
        "misses": [result["id"] for result in evaluated_cases if not result["rank"]],
        "mean_latency_ms": (
            round(sum(latencies) / len(latencies), 3) if latencies else 0.0
        ),
        "p95_latency_ms": latencies[p95_index] if latencies else 0.0,
        **coverage_summary(cfg, len(evaluated_cases), len(results)),
    }
    report = {"generated_at": config.iso_now(), "summary": summary, "cases": results}
    if write_report:
        cfg.reports_dir.mkdir(parents=True, exist_ok=True)
        (cfg.reports_dir / "eval.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return report
