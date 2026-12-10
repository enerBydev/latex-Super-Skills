"""Evaluación de recuperación: golden set, recall@k y MRR."""

from __future__ import annotations

import fnmatch
import json
import tomllib
from pathlib import Path

from . import config, search, store


class EvalError(RuntimeError):
    """El golden set está mal formado."""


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


def run(cfg: config.Config, conn, k: int | None = None, write_report: bool = True) -> dict:
    """Ejecuta el golden set contra el índice y resume recall@k / MRR."""
    k = int(k or cfg.eval_config.get("k", 5))
    k = max(1, min(k, 50))
    cases = load_golden(cfg)
    indexed = {doc["doc_id"] for doc in store.list_documents(conn)}
    results: list[dict] = []
    for case in cases:
        hits = search.search(conn, case["question"], limit=k)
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
            }
        )
    evaluable = [result for result in results if result["evaluable"]]
    summary = {
        "status": "ok" if evaluable else "not-evaluable",
        "k": k,
        "cases": len(results),
        "evaluable": len(evaluable),
        "not_evaluable": len(results) - len(evaluable),
        "recall_at_k": (
            round(sum(result["recall"] for result in evaluable) / len(evaluable), 4)
            if evaluable
            else 0.0
        ),
        "mrr": (
            round(sum(result["mrr"] for result in evaluable) / len(evaluable), 4)
            if evaluable
            else 0.0
        ),
        "hits": sum(1 for result in evaluable if result["rank"]),
        "misses": [result["id"] for result in evaluable if not result["rank"]],
    }
    report = {"generated_at": config.iso_now(), "summary": summary, "cases": results}
    if write_report:
        cfg.reports_dir.mkdir(parents=True, exist_ok=True)
        (cfg.reports_dir / "eval.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return report
