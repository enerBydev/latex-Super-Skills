"""Evaluación de recuperación con golden set."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from kbstack import config, evals, frontmatter, registry

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLDEN = REPO_ROOT / "evals" / "golden.toml"
DEBUG_SOURCES = {
    "tex-se",
    "tex-faq",
    "latex-project-docs",
    "latex2e-help-texinfo",
    "ams-tex",
    "biblatex",
    "biber",
    "fontspec",
    "xetex",
    "luatex",
}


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


def test_low_coverage_warns_that_metrics_are_not_representative(cfg, conn):
    (cfg.root / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "hit"\nquestion = "tabularray"\nexpected = ["fixture-doc"]\n'
        + "".join(
            f'[[case]]\nid = "missing-{i}"\nquestion = "zzz"\nexpected = ["no-existe-{i}"]\n'
            for i in range(4)
        ),
        encoding="utf-8",
    )

    summary = evals.run(cfg, conn)["summary"]

    assert summary["cases"] == 5
    assert summary["evaluable"] == 1
    assert summary["coverage"] == 0.2
    assert summary["min_coverage"] == 0.5
    assert "cobertura baja" in summary["quality_warning"]
    assert "representativos" in summary["quality_warning"]


def test_high_coverage_has_no_quality_warning(cfg, conn):
    summary = evals.run(cfg, conn)["summary"]
    assert summary["coverage"] == 1.0
    assert summary["quality_warning"] == ""


def test_coverage_threshold_is_configurable(cfg, conn):
    cfg.data["eval"]["min_coverage"] = 0.1
    (cfg.root / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "hit"\nquestion = "tabularray"\nexpected = ["fixture-doc"]\n'
        '[[case]]\nid = "miss"\nquestion = "zzz"\nexpected = ["no-existe"]\n',
        encoding="utf-8",
    )
    summary = evals.run(cfg, conn)["summary"]
    assert summary["coverage"] == 0.5
    assert summary["quality_warning"] == ""


def test_coverage_helper_without_search(cfg, conn):
    data = evals.coverage(cfg, conn)
    assert data["cases"] == 2
    assert data["evaluable"] == 2
    assert data["coverage"] == 1.0
    assert data["quality_warning"] == ""


# --------------------------------------------------------------------------- #
# Golden set real del repositorio: cobertura, alternativas y tipos de caso
# --------------------------------------------------------------------------- #


def _golden_cases() -> list[dict]:
    return tomllib.loads(GOLDEN.read_text(encoding="utf-8"))["case"]


def _registry_ids() -> set[str]:
    return {source.id for source in registry.load_registry(config.load(REPO_ROOT))}


def _reference_sources() -> dict[str, list[str]]:
    references: dict[str, list[str]] = {}
    for path in sorted((REPO_ROOT / "references").glob("*.md")):
        meta = frontmatter.parse(path.read_text(encoding="utf-8"))
        sources = meta.get("sources")
        if sources:
            references[path.name] = [str(source) for source in sources]
    return references


def test_real_golden_loads():
    cases = evals.load_golden(config.load(REPO_ROOT))
    assert len(cases) >= 25


def test_golden_has_at_least_25_unique_cases():
    cases = _golden_cases()
    assert len(cases) >= 25
    ids = [case["id"] for case in cases]
    assert len(ids) == len(set(ids))


def test_golden_expected_alternatives_are_real():
    ids = _registry_ids()
    for case in _golden_cases():
        assert case["expected"], case["id"]
        for expected in case["expected"]:
            if any(char in expected for char in "*?["):
                assert expected.startswith("texlive-local/"), (
                    f"{case['id']}: comodín fuera de la documentación local: {expected}"
                )
                assert expected != "texlive-local/", case["id"]
            else:
                assert expected in ids, (
                    f"{case['id']}: alternativa inexistente en el registry: {expected}"
                )


def test_golden_covers_every_reference():
    cases = _golden_cases()
    references = _reference_sources()
    assert references
    for name, sources in references.items():
        covered = any(
            expected in sources
            or (expected.startswith("texlive-local/") and "texlive-local" in sources)
            for case in cases
            for expected in case["expected"]
        )
        assert covered, f"{name} no tiene ningún caso en el golden set"


def test_golden_has_enough_compile_error_cases():
    errors = [case for case in _golden_cases() if case.get("kind") == "compile-error"]
    assert len(errors) >= 5
    for case in errors:
        assert set(case["expected"]) & DEBUG_SOURCES, (
            f"{case['id']}: un error de compilación debe apuntar a fuentes de depuración"
        )
def test_golden_structural_errors(cfg):
    path = cfg.root / "evals" / "golden.toml"
    path.write_text("[[case]\n", encoding="utf-8")
    with pytest.raises(evals.EvalError):
        evals.load_golden(cfg)
    path.write_text('case = "no-lista"\n', encoding="utf-8")
    with pytest.raises(evals.EvalError):
        evals.load_golden(cfg)
    path.write_text('case = ["no-tabla"]\n', encoding="utf-8")
    with pytest.raises(evals.EvalError):
        evals.load_golden(cfg)
    path.write_text('[[case]]\nid = "x"\nquestion = "a"\nexpected = "no-lista"\n', encoding="utf-8")
    with pytest.raises(evals.EvalError):
        evals.load_golden(cfg)

def test_summary_ignores_unevaluable_trailing_cases(cfg, conn):
    """Una lista que termine en un caso no evaluable no debe anular recall/MRR."""
    path = cfg.root / "evals" / "golden.toml"
    path.write_text(
        '[[case]]\nid = "hit"\nquestion = "tabularray"\nexpected = ["fixture-doc"]\n'
        '[[case]]\nid = "no-corpus"\nquestion = "zzz"\nexpected = ["no-existe"]\n',
        encoding="utf-8",
    )
    report = evals.run(cfg, conn)
    summary = report["summary"]
    assert summary["evaluable"] == 1
    assert summary["recall_at_k"] == 1.0
    assert summary["mrr"] == 1.0
