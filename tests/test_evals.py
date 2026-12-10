"""Evaluación de recuperación con golden set."""

from __future__ import annotations

import pytest

from kbstack import evals


def test_golden_loads(cfg):
    cases = evals.load_golden(cfg)
    assert len(cases) == 2
    assert cases[0]["id"] == "tables"
    assert cases[1]["expected"] == ["fixture-doc"]


def test_run_eval(cfg, conn):
    report = evals.run(cfg, conn, k=5)
    summary = report["summary"]
    assert summary["status"] == "ok"
    assert summary["evaluable"] == 2
    assert summary["recall_at_k"] == 1.0
    assert summary["mrr"] == 1.0
    assert summary["misses"] == []
    assert (cfg.reports_dir / "eval.json").is_file()


def test_eval_not_evaluable(cfg, conn):
    (cfg.root / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "x"\nquestion = "zzz"\nexpected = ["no-existe"]\n',
        encoding="utf-8",
    )
    report = evals.run(cfg, conn)
    assert report["summary"]["status"] == "not-evaluable"
    assert report["summary"]["evaluable"] == 0


def test_invalid_golden(cfg):
    (cfg.root / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "x"\nquestion = ""\nexpected = []\n', encoding="utf-8"
    )
    with pytest.raises(evals.EvalError):
        evals.load_golden(cfg)


def test_duplicate_golden_ids(cfg):
    (cfg.root / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "x"\nquestion = "a"\nexpected = ["fixture-doc"]\n'
        '[[case]]\nid = "x"\nquestion = "b"\nexpected = ["fixture-doc"]\n',
        encoding="utf-8",
    )
    with pytest.raises(evals.EvalError):
        evals.load_golden(cfg)


def test_wildcard_expected(cfg, conn):
    (cfg.root / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "w"\nquestion = "tabularray"\nexpected = ["fixture-*"]\n',
        encoding="utf-8",
    )
    report = evals.run(cfg, conn)
    assert report["summary"]["status"] == "ok"
    assert report["summary"]["recall_at_k"] == 1.0
    assert report["summary"]["mrr"] == 1.0


def test_missing_golden_returns_empty(cfg):
    (cfg.root / "evals" / "golden.toml").unlink()
    assert evals.load_golden(cfg) == []
