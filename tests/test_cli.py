"""Integración de la CLI real sobre el proyecto temporal."""

from __future__ import annotations

import json


def _json(proc):
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_validate(cli, project):
    data = _json(cli(project, "validate", "--json"))
    assert data["ok"] is True
    assert data["sources"] == 3
    assert data["errors"] == []


def test_index_search_get_cite(cli, project):
    _json(cli(project, "index", "--json"))
    data = _json(cli(project, "search", "tabularray", "--json"))
    assert data["results"]
    assert data["results"][0]["doc_id"] == "fixture-doc"

    bundle = _json(cli(project, "get", "fixture-doc", "--section", "Math", "--json"))
    assert bundle["document"]["doc_id"] == "fixture-doc"
    assert bundle["chunks"]

    citation = _json(cli(project, "cite", "fixture-doc", "--json"))
    assert citation["doc_id"] == "fixture-doc"
    assert citation["license"] == "CC-BY-4.0"


def test_get_unknown_document_fails(cli, project):
    _json(cli(project, "index", "--json"))
    proc = cli(project, "get", "no-existe", "--json")
    assert proc.returncode == 1
    assert "no indexado" in proc.stderr


def test_search_without_index_fails(cli, project):
    proc = cli(project, "search", "tabularray")
    assert proc.returncode == 1
    assert "no hay índice" in proc.stderr


def test_status_and_strict(cli, project):
    data = _json(cli(project, "status", "--json"))
    assert data["sources"] == 3
    assert data["summary"]["pointer"] == 1
    assert data["summary"]["local"] == 1
    assert cli(project, "status", "--strict").returncode == 0

    lock_path = project / "sources" / "sources.lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock["sources"].pop("fixture-doc")
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    assert cli(project, "status", "--strict").returncode == 1


def test_metrics_and_trace(cli, project):
    data = _json(cli(project, "metrics", "--json", "--no-write"))
    assert data["version"] == "0.1.0"
    assert data["sources"]["registered"] == 3

    events = _json(cli(project, "trace", "--last", "10", "--json"))["events"]
    assert any(event["command"] == "metrics" for event in events)


def test_sync_check_and_local_unavailable(cli, project, monkeypatch):
    # Sin TeX Live, el sync local no falla: reporta 'unavailable'.
    proc = cli(project, "sync", "--local", "--json")
    data = json.loads(proc.stdout)
    assert proc.returncode == 0
    assert data["results"][0]["status"] in ("local", "unavailable")


def test_doctor(cli, project):
    proc = cli(project, "doctor", "--json")
    data = json.loads(proc.stdout)
    assert "score" in data
    assert proc.returncode == 0, data


def test_report_writes_inbox(cli, project):
    data = _json(cli(project, "report", "falta una referencia de tablas", "--kind", "gap", "--json"))
    assert (project / data["written"]).is_file()
    assert data["kind"] == "gap"


def test_pipeline(cli, project):
    _json(cli(project, "index", "--json"))
    data = _json(cli(project, "pipeline", "--json"))
    assert data["ok"] is True
    steps = {step["step"]: step for step in data["steps"]}
    assert steps["validate"]["status"] == "ok"
    assert steps["audit"]["status"] == "ok"
    assert steps["doctor"]["status"] == "ok"
    assert steps["eval"]["status"] == "ok"


def test_version_command(cli, project):
    data = _json(cli(project, "version", "--json"))
    assert data["name"] == "latexkb"
    assert data["project_version"] == "0.1.0"
