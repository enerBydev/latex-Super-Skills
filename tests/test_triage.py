"""Tests del triage de inbox: clasificación, enlace verificado y cierre."""

from __future__ import annotations

import json

import pytest

from kbstack import cli, triage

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


def test_pending_without_inbox_directory(cfg, project):
    (project / "inbox" / ".gitkeep").unlink()
    (project / "inbox").rmdir()

    assert triage.pending(cfg) == []


def test_parse_report_truncates_long_summary(project):
    path = write_report(project, "long.md", message="x" * 200)

    report = triage.parse_report(path)

    assert len(report.summary) == 160
    assert report.summary.endswith("...")


def test_issues_from_data_accepts_wrapper_and_rejects_garbage():
    assert [issue.number for issue in triage.issues_from_data({"issues": ISSUES})] == [5, 9, 16]
    with pytest.raises(triage.TriageError, match="lista JSON"):
        triage.issues_from_data("no-lista")
    with pytest.raises(triage.TriageError, match="inválida"):
        triage.issues_from_data([{"title": "sin number"}])


def test_load_issues_reports_unreadable_snapshot(tmp_path):
    with pytest.raises(triage.TriageError, match="no se pudo leer"):
        triage.load_issues(tmp_path / "no-existe.json")
    broken = tmp_path / "broken.json"
    broken.write_text("{no-json", encoding="utf-8")
    with pytest.raises(triage.TriageError, match="no se pudo leer"):
        triage.load_issues(broken)


def test_github_issues_reads_gh_output(cfg, monkeypatch):
    calls = []

    class Proc:
        returncode = 0
        stdout = json.dumps(ISSUES)
        stderr = ""

    def fake_run(command, **kwargs):  # noqa: ARG001 - misma firma que subprocess.run
        calls.append(command)
        return Proc()

    monkeypatch.setattr(triage.subprocess, "run", fake_run)

    issues = triage.github_issues(cfg, limit=7)

    assert [issue.number for issue in issues] == [5, 9, 16]
    assert calls[0][:3] == ["gh", "issue", "list"]
    assert "7" in calls[0]


def test_github_issues_reports_failures(cfg, monkeypatch):
    def missing_gh(command, **kwargs):  # noqa: ARG001
        raise OSError("gh ausente")

    monkeypatch.setattr(triage.subprocess, "run", missing_gh)
    with pytest.raises(triage.TriageError, match="no se pudo ejecutar gh"):
        triage.github_issues(cfg)

    class Failed:
        returncode = 1
        stdout = ""
        stderr = "sin auth"

    monkeypatch.setattr(triage.subprocess, "run", lambda *args, **kwargs: Failed())
    with pytest.raises(triage.TriageError, match="sin auth"):
        triage.github_issues(cfg)

    class BadJson:
        returncode = 0
        stdout = "no-json"
        stderr = ""

    monkeypatch.setattr(triage.subprocess, "run", lambda *args, **kwargs: BadJson())
    with pytest.raises(triage.TriageError, match="JSON inválido"):
        triage.github_issues(cfg)


def test_explicit_issue_word_form():
    issues = triage.issues_from_data(ISSUES)

    assert triage.explicit_issue_numbers("ver issue 16 y también #5", issues) == [5, 16]


def test_reference_hints_without_references_dir(cfg, project):
    for path in (project / "references").iterdir():
        path.unlink()
    (project / "references").rmdir()

    assert triage.reference_hints(cfg, "references/00-fixture.md") == []


def test_classify_error_idea_and_unknown_kinds(cfg):
    error = plan_for(cfg, "el índice revienta", kind="error")
    assert error["recommended"] == "issue"
    assert error["options"] == ["issue"]

    idea = plan_for(cfg, "podríamos añadir OCR", kind="idea")
    assert idea["recommended"] == "issue"
    assert idea["options"] == ["issue", "discard"]

    unknown = plan_for(cfg, "algo raro", kind="raro")
    assert unknown["recommended"] == "needs-human"
    assert unknown["options"] == ["issue", "reference", "source", "discard"]


def test_gap_with_registered_source_recommends_source(cfg):
    entry = plan_for(cfg, "la fuente fixture-doc no cubre tablas")

    assert entry["source_hints"] == ["fixture-doc"]
    assert entry["recommended"] == "source"
    assert "fuentes registradas" in entry["reason"]


def test_render_markdown_includes_citations_and_hints(cfg, project):
    write_report(project, "a.md", message="ver #16, fixture-doc y references/00-fixture.md")
    plan = triage.build_plan(cfg, triage.issues_from_data(ISSUES))

    markdown = triage.render_markdown(plan)

    assert "issues citadas:" in markdown
    assert "fuentes mencionadas: fixture-doc" in markdown
    assert "referencias mencionadas: references/00-fixture.md" in markdown


def test_read_ledger_without_file(cfg):
    assert triage.read_ledger(cfg) == []


def test_resolve_requires_destination_fields(cfg, project):
    path = write_report(project, "targets.md")

    with pytest.raises(triage.TriageError, match="--issue"):
        triage.resolve(cfg, path.name, "issue")
    with pytest.raises(triage.TriageError, match="--source"):
        triage.resolve(cfg, path.name, "source")
    with pytest.raises(triage.TriageError, match="--reference"):
        triage.resolve(cfg, path.name, "reference")
    with pytest.raises(triage.TriageError, match="destino inválido"):
        triage.resolve(cfg, path.name, "otro")

    assert path.is_file()


def test_resolve_missing_report(cfg):
    with pytest.raises(triage.TriageError, match="no encontrado"):
        triage.resolve(cfg, "no-existe.md", "discard", note="x")


def test_resolve_collision_keeps_both_reports(cfg, project):
    first = write_report(project, "dup.md", message="primero")
    triage.resolve(cfg, first.name, "discard", note="duplicado")
    second = write_report(project, "dup.md", message="segundo")

    entry = triage.resolve(cfg, second.name, "discard", note="otra vez")

    assert entry["archived"].startswith("inbox/processed/dup-")
    assert (project / entry["archived"]).is_file()
    assert (project / "inbox" / "processed" / "dup.md").is_file()


def test_resolve_restores_report_when_ledger_is_read_only(cfg, project):
    path = write_report(project)
    ledger = triage.ledger_path(cfg)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text("", encoding="utf-8")
    ledger.chmod(0o444)
    try:
        with pytest.raises(PermissionError):
            triage.resolve(cfg, path.name, "discard", note="duplicado")
    finally:
        ledger.chmod(0o644)

    assert path.is_file()
    assert [report.name for report in triage.pending(cfg)] == [path.name]
    assert not (project / "inbox" / "processed" / path.name).exists()
    assert triage.read_ledger(cfg) == []

    entry = triage.resolve(cfg, path.name, "discard", note="duplicado")
    assert triage.read_ledger(cfg) == [entry]


def test_cli_triage_human_list_and_report(cli, project, tmp_path):
    assert "Inbox vacío." in cli(project, "triage", "list").stdout

    write_report(project, "a.md", message="OCR de PDFs escaneados")
    listed = cli(project, "triage", "list")
    assert "a.md" in listed.stdout

    no_write = cli(project, "triage", "--no-write")
    assert "Pendientes: 1" in no_write.stdout
    assert "Artefactos:" not in no_write.stdout

    issues = write_issues(tmp_path)
    human = cli(project, "triage", "--issues", str(issues))
    assert human.returncode == 0, human.stderr
    assert "Pendientes: 1" in human.stdout
    assert "Artefactos: reports/triage/triage.json, reports/triage/triage.md" in human.stdout


def test_cli_triage_resolve_requires_report_and_disposition(cli, project):
    proc = cli(project, "triage", "resolve")
    assert proc.returncode == 2
    assert "falta el reporte" in proc.stderr

    proc = cli(project, "triage", "resolve", "a.md")
    assert proc.returncode == 2
    assert "falta --as" in proc.stderr


def test_cli_triage_resolve_issue_requires_snapshot(cli, project):
    report = write_report(project, "c.md")

    proc = cli(project, "triage", "resolve", report.name, "--as", "issue", "--issue", "16")

    assert proc.returncode == 1
    assert "snapshot" in proc.stderr
    assert report.is_file()


def test_cli_triage_github_snapshot(project, monkeypatch, capsys):
    write_report(project, "d.md", message="OCR de PDFs escaneados")
    monkeypatch.setattr(triage, "github_issues", lambda cfg: triage.issues_from_data(ISSUES))

    assert cli.main(["triage", "--github", "--json"]) == 0

    data = json.loads(capsys.readouterr().out)
    assert data["plan"]["issues"]["snapshot"] == 3
    assert (project / "reports" / "triage" / "issues.json").is_file()