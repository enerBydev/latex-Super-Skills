"""Tests del triage de inbox: clasificación, enlace verificado y cierre."""

from __future__ import annotations

import json

import pytest

from kbstack import triage

ISSUES = [
    {
        "number": 5,
        "title": "KB-005: Triage del inbox",
        "state": "OPEN",
        "labels": [{"name": "knowledge"}],
        "url": "https://example.invalid/5",
    },
    {
        "number": 9,
        "title": "SK-002: Profundizar referencias 02, 04 y 09",
        "state": "OPEN",
        "labels": [],
        "url": "",
    },
    {
        "number": 16,
        "title": "IF-005: OCR de PDFs escaneados",
        "state": "OPEN",
        "labels": [{"name": "interface"}],
        "url": "",
    },
]


def write_report(
    root,
    name="20261213-120000-gap-ocr.md",
    kind="gap",
    message="no encontré nada sobre OCR de PDFs escaneados",
):
    path = root / "inbox" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# Reporte: {kind}\n\n"
        "- fecha: 2026-12-13T12:00:00Z\n"
        "- run_id: run-fixture\n"
        "- comando: report\n"
        f"- tipo: {kind}\n\n"
        f"## Descripción\n\n{message}\n",
        encoding="utf-8",
    )
    return path


def write_issues(tmp_path, data=ISSUES):
    path = tmp_path / "issues.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def plan_for(cfg, message, kind="gap"):
    write_report(cfg.root, kind=kind, message=message)
    return triage.build_plan(cfg, triage.issues_from_data(ISSUES))["reports"][0]


def test_pending_parses_reports(cfg, project):
    write_report(project, "a-gap.md", message="falta una tabla")
    write_report(project, "b-error.md", kind="error", message="el índice falla")

    reports = triage.pending(cfg)

    assert [report.name for report in reports] == ["a-gap.md", "b-error.md"]
    assert reports[0].kind == "gap"
    assert reports[0].summary == "falta una tabla"
    assert reports[0].run_id == "run-fixture"
    assert len(reports[0].sha256) == 64
    assert reports[1].kind == "error"


def test_explicit_issue_links(cfg, project):
    entry = plan_for(cfg, "duplica de #16 y de KB-005")

    assert [issue["number"] for issue in entry["explicit_issues"]] == [5, 16]
    assert entry["recommended"] == "issue"
    assert "cita issues existentes" in entry["reason"]


def test_candidates_are_hints_not_links(cfg, project):
    entry = plan_for(cfg, "no encontré nada sobre OCR de PDFs escaneados")

    assert entry["explicit_issues"] == []
    assert entry["candidates"][0]["number"] == 16
    assert entry["candidates"][0]["score"] >= 2
    assert entry["recommended"] == "issue"
    assert "sin cita explícita" in entry["reason"]


def test_no_false_link_without_evidence(cfg, project):
    entry = plan_for(cfg, "el pato de tikz no dibuja rombos")

    assert entry["explicit_issues"] == []
    assert entry["candidates"] == []
    assert entry["recommended"] == "needs-human"


def test_reference_and_source_hints(cfg, project):
    reference = plan_for(cfg, "ampliar references/00-fixture.md con tablas")
    assert reference["reference_hints"] == ["references/00-fixture.md"]
    assert reference["recommended"] == "reference"

    source = plan_for(cfg, "la fuente fixture-doc no cubre tablas", kind="source")
    assert source["source_hints"] == ["fixture-doc"]
    assert source["recommended"] == "source"


def test_resolve_issue_requires_snapshot(cfg, project):
    path = write_report(project)

    with pytest.raises(triage.TriageError, match="snapshot"):
        triage.resolve(cfg, path.name, "issue", issue=16)

    assert path.is_file()


def test_resolve_issue_must_exist(cfg, project):
    path = write_report(project)
    issues = triage.issues_from_data(ISSUES)

    with pytest.raises(triage.TriageError, match="#99"):
        triage.resolve(cfg, path.name, "issue", issue=99, issues=issues)

    assert path.is_file()
    assert triage.pending(cfg)


def test_resolve_issue_moves_and_ledgers(cfg, project):
    path = write_report(project)
    issues = triage.issues_from_data(ISSUES)

    entry = triage.resolve(cfg, path.name, "issue", issue=16, note="OCR", issues=issues)

    assert entry["target"] == "#16"
    assert entry["issue_title"].startswith("IF-005")
    assert entry["archived"] == f"inbox/processed/{path.name}"
    assert not path.exists()
    assert triage.pending(cfg) == []
    assert (project / "inbox" / "processed" / path.name).is_file()
    ledger = triage.read_ledger(cfg)
    assert ledger[-1]["sha256"] == entry["sha256"]
    assert ledger[-1]["disposition"] == "issue"
    assert ledger[-1]["note"] == "OCR"


def test_resolve_source_and_reference_validate_targets(cfg, project):
    source = write_report(project, "source.md", kind="source")
    with pytest.raises(triage.TriageError, match="registry"):
        triage.resolve(cfg, source.name, "source", source="no-existe")
    assert triage.resolve(cfg, source.name, "source", source="fixture-doc")["target"] == "fixture-doc"

    reference = write_report(project, "reference.md")
    with pytest.raises(triage.TriageError, match="no existe"):
        triage.resolve(cfg, reference.name, "reference", reference="references/no-existe.md")
    with pytest.raises(triage.TriageError, match="references/"):
        triage.resolve(cfg, reference.name, "reference", reference="kb.toml")
    entry = triage.resolve(
        cfg, reference.name, "reference", reference="references/00-fixture.md"
    )
    assert entry["target"] == "references/00-fixture.md"


def test_resolve_discard_requires_note(cfg, project):
    path = write_report(project)

    with pytest.raises(triage.TriageError, match="note"):
        triage.resolve(cfg, path.name, "discard")

    entry = triage.resolve(cfg, path.name, "discard", note="duplicado de #16")
    assert entry["target"] == ""
    assert not path.exists()


def test_cli_triage_list_and_report(cli, project, tmp_path):
    write_report(project, "a.md", message="OCR de PDFs escaneados")
    issues = write_issues(tmp_path)

    listed = json.loads(cli(project, "triage", "list", "--json").stdout)
    assert listed["count"] == 1

    proc = cli(project, "triage", "--issues", str(issues), "--json")
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["plan"]["pending"] == 1
    assert payload["plan"]["reports"][0]["candidates"][0]["number"] == 16
    assert payload["written"]["json"] == "reports/triage/triage.json"
    assert (project / "reports" / "triage" / "triage.md").is_file()
    assert (project / "reports" / "triage" / "issues.json").is_file()


def test_cli_triage_strict_and_resolve(cli, project, tmp_path):
    report = write_report(project, "b.md", message="OCR de PDFs escaneados")
    issues = write_issues(tmp_path)

    strict = cli(project, "triage", "--issues", str(issues), "--strict", "--json")
    assert strict.returncode == 1

    proc = cli(
        project, "triage", "resolve", report.name,
        "--as", "issue", "--issue", "16", "--issues", str(issues), "--json",
    )
    assert proc.returncode == 0, proc.stderr
    entry = json.loads(proc.stdout)
    assert entry["target"] == "#16"
    assert not (project / "inbox" / report.name).exists()

    empty = cli(project, "triage", "--strict", "--json")
    assert empty.returncode == 0