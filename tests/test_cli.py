"""Integración de la CLI real sobre el proyecto temporal."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from kbstack import cli, fetch, usage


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


def test_search_without_index_uses_bundled(cli, project):
    proc = cli(project, "search", "tabularray")
    assert proc.returncode == 0
    assert "ref-00-fixture" in proc.stdout
    assert "aviso: sin índice" in proc.stderr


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


def test_sync_success_clears_previous_error(cli, project, tmp_path):
    doc = tmp_path / "fixture-http.txt"
    doc.write_text("contenido remoto\n", encoding="utf-8")
    registry_path = project / "sources" / "registry.toml"
    registry_path.write_text(
        registry_path.read_text(encoding="utf-8")
        + f"""
[[source]]
id = "fixture-http"
title = "Fixture HTTP"
kind = "official-doc"
url = "file://{doc}"
license = "CC-BY-4.0"
priority = "P0"
update = "monthly"
fetch = "http"
""",
        encoding="utf-8",
    )
    lock_path = project / "sources" / "sources.lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock["sources"]["fixture-http"] = {
        "status": "error",
        "error": "fallo anterior",
        "url": f"file://{doc}",
    }
    lock_path.write_text(json.dumps(lock), encoding="utf-8")

    data = _json(cli(project, "sync", "--source", "fixture-http", "--json"))
    assert data["results"][0]["status"] == "fetched"
    entry = json.loads(lock_path.read_text(encoding="utf-8"))["sources"]["fixture-http"]
    assert "error" not in entry
    assert entry["status"] == "fetched"


def test_sync_git_clones_local_repo_and_status_reports_it(cli, project):
    repo = project.parent / "git-docs"
    repo.mkdir()
    (repo / "README.md").write_text("# Biber docs\n\ngitcoverage token\n", encoding="utf-8")
    (repo / "manual.tex").write_text("\\section{Intro}\n", encoding="utf-8")
    (repo / "index.html").write_text("<html>página del repo</html>", encoding="utf-8")
    for command in (
        ["init", "-q"],
        ["config", "user.email", "tests@example.invalid"],
        ["config", "user.name", "Tests"],
        ["add", "."],
        ["commit", "-qm", "docs"],
    ):
        subprocess.run(["git", *command], cwd=repo, check=True)
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.strip()

    registry_path = project / "sources" / "registry.toml"
    registry_path.write_text(
        registry_path.read_text(encoding="utf-8")
        + f"""
[[source]]
id = "fixture-git"
title = "Fixture git"
kind = "source"
url = "file://{repo}"
license = "MIT"
priority = "P0"
update = "monthly"
fetch = "git"
""",
        encoding="utf-8",
    )

    data = _json(cli(project, "sync", "--source", "fixture-git", "--json"))
    assert data["results"][0]["status"] == "fetched"

    lock = json.loads((project / "sources" / "sources.lock.json").read_text(encoding="utf-8"))
    entry = lock["sources"]["fixture-git"]
    assert entry["status"] == "fetched"
    assert entry["git_commit"] == head
    assert entry["path"] == "corpus/raw/fixture-git"
    assert not (project / "corpus" / "raw" / "fixture-git" / "index.html").exists()

    status = _json(cli(project, "status", "--json"))
    row = next(row for row in status["rows"] if row["id"] == "fixture-git")
    assert row["state"] == "fresh"

    check = _json(cli(project, "sync", "--source", "fixture-git", "--check", "--json"))
    assert check["results"][0]["status"] == "not-modified"

    _json(cli(project, "index", "--json"))
    found = _json(cli(project, "search", "gitcoverage", "--json"))
    assert any(row["doc_id"] == "fixture-git/README.md" for row in found["results"])


def test_doctor(cli, project):
    proc = cli(project, "doctor", "--json")
    data = json.loads(proc.stdout)
    assert "score" in data
    assert proc.returncode == 0, data


@pytest.mark.skipif(
    os.name == "nt" or os.geteuid() == 0,
    reason="chmod 000 no restringe la lectura como root ni aplica en Windows",
)
def test_doctor_unreadable_index(cli, project):
    _json(cli(project, "index", "--json"))
    index_path = project / "index" / "kb.sqlite"
    index_path.chmod(0)
    try:
        proc = cli(project, "doctor", "--json")
    finally:
        index_path.chmod(0o644)
    data = json.loads(proc.stdout)  # sin traceback: el doctor sigue diagnosticando
    checks = {check["id"]: check for check in data["checks"]}
    assert checks["index"]["status"] == "fail"
    assert proc.returncode == 1, data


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


def test_human_outputs(cli, project):
    assert "OK" in cli(project, "validate").stdout
    assert "Indexados" in cli(project, "index").stdout
    assert "tabularray" in cli(project, "search", "tabularray").stdout
    assert "Fixture manual" in cli(project, "get", "fixture-doc").stdout
    assert "CC-BY-4.0" in cli(project, "cite", "fixture-doc").stdout
    assert "fixture-doc" in cli(project, "status").stdout
    assert "Health score" in cli(project, "doctor").stdout
    assert "Auditoría" in cli(project, "audit").stdout
    assert "Eval" in cli(project, "eval").stdout
    assert "latexkb" in cli(project, "version").stdout
    assert "sources" in cli(project, "metrics", "--no-write").stdout
    assert "Reporte escrito" in cli(project, "report", "hueco humano").stdout
    assert "Pipeline: OK" in cli(project, "pipeline").stdout


def test_trace_human_empty(cli, project):
    assert "Sin eventos." in cli(project, "trace").stdout


def test_search_without_results_human(cli, project):
    cli(project, "index")
    assert "Sin resultados." in cli(project, "search", "zzzz-no-existe").stdout


def test_sync_human_and_unknown_source(cli, project):
    proc = cli(project, "sync", "--local")
    assert proc.returncode == 0
    assert "fixture-local" in proc.stdout
    proc = cli(project, "sync", "--source", "no-existe")
    assert proc.returncode == 2
    assert "desconocidas" in proc.stderr


def test_validate_failure_human(cli, project):
    (project / "sources" / "registry.toml").write_text("[[source]\n", encoding="utf-8")
    proc = cli(project, "validate")
    assert proc.returncode == 1
    assert "CON ERRORES" in proc.stdout


def test_cite_unknown_document_fails(cli, project):
    cli(project, "index")
    proc = cli(project, "cite", "no-existe")
    assert proc.returncode == 1
    assert "no indexado" in proc.stderr


def test_eval_strict_fails_when_not_evaluable(cli, project):
    cli(project, "index")
    (project / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "x"\nquestion = "zzz"\nexpected = ["no-existe"]\n', encoding="utf-8"
    )
    assert cli(project, "eval", "--strict").returncode == 1


def test_eval_reports_coverage_and_quality_warning(cli, project):
    cli(project, "index")
    (project / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "hit"\nquestion = "tabularray"\nexpected = ["fixture-doc"]\n'
        '[[case]]\nid = "miss"\nquestion = "zzz"\nexpected = ["no-existe"]\n'
        '[[case]]\nid = "miss-2"\nquestion = "zzz"\nexpected = ["no-existe-2"]\n',
        encoding="utf-8",
    )

    proc = cli(project, "eval")
    assert proc.returncode == 0
    assert "Cobertura: 33.3%" in proc.stdout
    assert "Aviso:" in proc.stdout

    data = _json(cli(project, "eval", "--json"))
    assert data["summary"]["coverage"] == 0.3333
    assert data["summary"]["quality_warning"]


def test_sync_redacts_query_token_in_lock(cli, project):
    doc = project / "corpus" / "raw" / "fixture-doc" / "manual.txt"
    registry_path = project / "sources" / "registry.toml"
    registry_path.write_text(
        registry_path.read_text(encoding="utf-8")
        + f"""
[[source]]
id = "fixture-token"
title = "Fixture token"
kind = "official-doc"
url = "file://{doc}?token=supersecret"
license = "CC-BY-4.0"
priority = "P2"
update = "monthly"
fetch = "http"
""",
        encoding="utf-8",
    )

    _json(cli(project, "sync", "--source", "fixture-token", "--json"))

    lock_text = (project / "sources" / "sources.lock.json").read_text(encoding="utf-8")
    assert "supersecret" not in lock_text
    entry = json.loads(lock_text)["sources"]["fixture-token"]
    assert entry["url"].endswith("?token=***")
    assert entry["status"] == "fetched"


def test_sync_malformed_url_error_is_redacted(cli, project):
    registry_path = project / "sources" / "registry.toml"
    registry_path.write_text(
        registry_path.read_text(encoding="utf-8")
        + """
[[source]]
id = "fixture-malformed"
title = "Fixture malformed"
kind = "official-doc"
url = "https://user:supersecret@/x"
license = "CC-BY-4.0"
priority = "P2"
update = "monthly"
fetch = "http"
""",
        encoding="utf-8",
    )

    data = _json(cli(project, "sync", "--source", "fixture-malformed", "--json"))

    assert data["results"][0]["status"] == "error"
    assert "supersecret" not in data["results"][0]["detail"]
    lock_text = (project / "sources" / "sources.lock.json").read_text(encoding="utf-8")
    assert "supersecret" not in lock_text
    entry = json.loads(lock_text)["sources"]["fixture-malformed"]
    assert entry["status"] == "error"
    assert "***@" in entry["error"]


def test_negative_limit_is_rejected(cli, project):
    for command in ("sync", "index"):
        proc = cli(project, command, "--limit", "-1")
        assert proc.returncode == 2
        assert ">= 0" in proc.stderr


def test_invalid_root_returns_2(cli, tmp_path):
    proc = cli(tmp_path, "version")
    assert proc.returncode == 2
    assert "kb.toml" in proc.stderr


def test_version_flag(cli, project):
    proc = cli(project, "--version")
    assert proc.returncode == 0
    assert "latexkb" in proc.stdout


def test_root_option(cli, project):
    assert cli(project, "--root", str(project), "version").returncode == 0


def test_cli_registry_error_is_traced(cli, project):
    (project / "sources" / "registry.toml").write_text("[[source]\n", encoding="utf-8")
    proc = cli(project, "index")
    assert proc.returncode == 1
    assert "latexkb:" in proc.stderr
    events = json.loads(cli(project, "trace", "--json").stdout)["events"]
    assert events[-1]["status"] == "error"


def test_cli_unexpected_error(cli, project):
    (project / "inbox" / ".gitkeep").unlink()
    (project / "inbox").rmdir()
    (project / "inbox").write_text("no soy un directorio", encoding="utf-8")
    proc = cli(project, "report", "x")
    assert proc.returncode == 1
    assert "error inesperado" in proc.stderr


def test_commands_without_index_fail(cli, project):
    for command in (("get", "x"), ("cite", "x"), ("eval",)):
        proc = cli(project, *command)
        assert proc.returncode == 1
        assert "no hay índice" in proc.stderr


def test_validate_reports_missing_and_bad_skills(cli, project):
    (project / "SKILL.md").unlink()
    assert "falta SKILL.md" in cli(project, "validate").stdout
    (project / "SKILL.md").write_text("---\nname: x\n", encoding="utf-8")
    assert "frontmatter inválido" in cli(project, "validate").stdout
    (project / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
    assert "frontmatter sin 'description'" in cli(project, "validate").stdout


def test_human_audit_with_findings(cli, project):
    (project / "docs" / "README.md").write_text("[roto](no-existe.md)\n", encoding="utf-8")
    proc = cli(project, "audit")
    assert proc.returncode == 1
    assert "enlace roto" in proc.stdout


def test_sync_source_and_local_check(cli, project, monkeypatch):
    lock = json.loads((project / "sources" / "sources.lock.json").read_text(encoding="utf-8"))
    monkeypatch.setenv("TEXMFDOCDIR", lock["sources"]["fixture-local"]["root"])
    assert cli(project, "sync", "--source", "fixture-local").returncode == 0
    assert "not-modified" in cli(project, "sync", "--local", "--check").stdout


def test_sync_error_is_reported(cli, project):
    registry = project / "sources" / "registry.toml"
    registry.write_text(
        registry.read_text(encoding="utf-8")
        + '\n[[source]]\nid = "roto"\ntitle = "Roto"\nkind = "official-doc"\n'
        'url = "file:///no-existe"\nlicense = "C"\nfetch = "http"\n',
        encoding="utf-8",
    )
    proc = cli(project, "sync", "--source", "roto", "--strict")
    assert proc.returncode == 1
    assert "roto" in proc.stdout


def test_cli_search_from_arbitrary_cwd_uses_skill_root(tmp_path, monkeypatch):
    """cd /tmp && python3 <pack>/tools/kb.py search ... debe descubrir la raíz del pack."""
    monkeypatch.delenv("LATEXKB_ROOT", raising=False)
    repo = Path(__file__).resolve().parents[1]
    env = {key: value for key, value in os.environ.items() if key != "LATEXKB_ROOT"}
    proc = subprocess.run(
        [sys.executable, str(repo / "tools" / "kb.py"), "search", "tabularray", "--json"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env=env,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["results"]
    assert "raíz de la skill" in proc.stderr


def test_sync_local_limit_zero_indexes_every_file(project, tmp_path, monkeypatch, capsys):
    docs = tmp_path / "texmf-docs"
    docs.mkdir()
    for name in ("a.txt", "b.txt", "c.txt"):
        (docs / name).write_text(
            f"# {name}\n\nContenido de {name} con tabularray.\n", encoding="utf-8"
        )
    monkeypatch.setenv("TEXMFDOCDIR", str(docs))
    monkeypatch.setattr(fetch, "DEFAULT_LOCAL_LIMIT", 1)

    assert cli.main(["sync", "--local", "--limit", "0", "--json"]) == 0
    capsys.readouterr()
    lock = json.loads((project / "sources" / "sources.lock.json").read_text(encoding="utf-8"))
    assert lock["sources"]["fixture-local"]["limit"] == 0
    assert lock["sources"]["fixture-local"]["files"] == 3

    assert cli.main(["index", "--json"]) == 0
    counts = json.loads(capsys.readouterr().out)
    # manual.txt de fixture-doc + los tres archivos locales, sin tope.
    assert counts["candidates"] == 4
    assert counts["documents"] == 4


def test_metrics_writes_report(cli, project):
    assert cli(project, "metrics").returncode == 0
    assert (project / "reports" / "metrics.json").is_file()


def test_eval_strict_fails_below_min_coverage(cli, project):
    cli(project, "index")
    (project / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "hit"\nquestion = "tabularray"\nexpected = ["fixture-doc"]\n'
        '[[case]]\nid = "miss"\nquestion = "zzz"\nexpected = ["no-existe"]\n'
        '[[case]]\nid = "miss-2"\nquestion = "zzz"\nexpected = ["no-existe-2"]\n',
        encoding="utf-8",
    )

    proc = cli(project, "eval", "--strict")
    assert proc.returncode == 1
    assert "cobertura" in proc.stderr
    assert "mínimo" in proc.stderr
    assert cli(project, "eval").returncode == 0


def test_eval_strict_passes_with_full_coverage(cli, project):
    cli(project, "index")
    assert cli(project, "eval", "--strict").returncode == 0


def test_eval_strict_fails_below_min_recall(cli, project):
    cli(project, "index")
    (project / "evals" / "golden.toml").write_text(
        '[[case]]\nid = "hit"\nquestion = "tabularray"\nexpected = ["fixture-doc"]\n'
        '[[case]]\nid = "miss"\nquestion = "zzzz-sin-resultados"\nexpected = ["fixture-doc"]\n',
        encoding="utf-8",
    )
    assert cli(project, "eval", "--strict").returncode == 1


def test_pipeline_without_index_skips_eval(cli, project):
    data = _json(cli(project, "pipeline", "--json"))
    steps = {step["step"]: step for step in data["steps"]}
    assert steps["eval"]["status"] == "skip"


def test_sync_without_filters_updates_lock_statuses(project, monkeypatch, capsys):
    results = {
        "fixture-doc": fetch.FetchResult(
            status="not-modified",
            extra={
                "status": "not-modified",
                "error": "viejo",
                "fetched_at": "2026-01-01T00:00:00Z",
            },
        ),
        "fixture-book": fetch.FetchResult(
            status="unsupported", extra={"status": "unsupported", "fetch": "git"}
        ),
        "fixture-local": fetch.FetchResult(
            status="fetched",
            path="corpus/raw/fixture-local/guide.txt",
            extra={
                "status": "fetched",
                "path": "corpus/raw/fixture-local/guide.txt",
            },
        ),
    }
    seen = []

    def fake_fetch(cfg, src, entry, check_only=False, limit=None):  # noqa: ARG001
        seen.append(src.id)
        return results[src.id]

    monkeypatch.setattr(fetch, "fetch_source", fake_fetch)

    assert cli.main(["sync", "--json"]) == 0

    data = json.loads(capsys.readouterr().out)
    assert seen == ["fixture-doc", "fixture-book", "fixture-local"]
    assert data["sources"] == 3
    lock = json.loads((project / "sources" / "sources.lock.json").read_text(encoding="utf-8"))
    assert lock["sources"]["fixture-doc"]["status"] == "not-modified"
    assert "error" not in lock["sources"]["fixture-doc"]
    assert lock["sources"]["fixture-book"]["fetch"] == "git"
    assert lock["sources"]["fixture-local"]["path"].endswith("guide.txt")


def test_benchmark_without_index_fails(cli, project):
    proc = cli(project, "benchmark")
    assert proc.returncode == 1
    assert "no hay índice" in proc.stderr


def test_benchmark_human_with_hybrid(project, monkeypatch, capsys):
    assert cli.main(["index"]) == 0
    capsys.readouterr()
    summary = {
        "k": 5,
        "recall_at_k": 0.5,
        "mrr": 0.4,
        "mean_latency_ms": 1.0,
        "p95_latency_ms": 2.0,
        "evaluable": 2,
        "cases": 2,
    }
    monkeypatch.setattr(
        cli.embeddings,
        "benchmark",
        lambda cfg, conn, k=None: {
            "k": 5,
            "fts": summary,
            "hybrid": {**summary, "recall_at_k": 0.6, "mrr": 0.45},
            "delta": {"recall_at_k": 0.1, "mrr": 0.05, "mean_latency_ms": 0.2},
            "cost": {"chunks": 10, "build_seconds": 0.5, "chunks_per_second": 20.0},
            "warning": "backend de prueba",
        },
    )

    assert cli.main(["benchmark"]) == 0

    out = capsys.readouterr().out
    assert "FTS5" in out
    assert "Híbrido" in out
    assert "Delta:" in out
    assert "Coste: 10 chunks" in out
    assert "Aviso: backend de prueba" in out


def test_human_note_outputs(capsys):
    data = {
        "note": "notes/a.md",
        "target": "00-fixture.md",
        "findings": [{"severity": "warn", "check": "snippets", "message": "revisar"}],
        "snippets": [
            {"ok": True, "line": 3, "engine": "tectonic"},
            {"ok": False, "line": 7, "engine": "pdflatex"},
        ],
        "ok": True,
        "dry_run": True,
    }

    cli._human_note(data)

    out = capsys.readouterr().out
    assert "Nota: notes/a.md -> references/00-fixture.md" in out
    assert "[WARN ] snippets: revisar" in out
    assert "[OK  ] snippet línea 3 (tectonic)" in out
    assert "[FAIL] snippet línea 7 (pdflatex)" in out
    assert "Dry-run: no se escribió nada" in out
    assert "Revisión: OK" in out

    cli._human_note({**data, "written": "references/00-fixture.md", "dry_run": False})
    assert "Promovida a references/00-fixture.md" in capsys.readouterr().out


def test_human_search_hybrid_rank(capsys):
    cli._human_search(
        {
            "mode": "hybrid",
            "results": [
                {
                    "score": 0.0325,
                    "vector_score": 0.5,
                    "doc_id": "d",
                    "section": "",
                    "page": 1,
                    "snippet": "s",
                }
            ],
        }
    )

    out = capsys.readouterr().out
    assert "rrf=0.0325 vec=0.500" in out
    assert "(sin sección)" in out


def test_human_usage_views(capsys):
    events = [
        {
            "ts": "2026-12-13T10:00:00Z",
            "agent": "agent-a",
            "command": "search",
            "status": "ok",
            "duration_ms": 10,
            "results": 0,
        },
        {
            "ts": "2026-12-13T11:00:00Z",
            "agent": "agent-a",
            "command": "get",
            "status": "ok",
            "documents": 1,
            "chunks": 3,
        },
        {
            "ts": "2026-12-12T09:00:00Z",
            "agent": "agent-b",
            "command": "validate",
            "status": "error",
            "duration_ms": 5,
        },
        {"command": "validate", "status": "ok"},
    ]
    data = usage.aggregate(events)
    headers = {
        "summary": "COMMAND",
        "time": "TOTAL_MS",
        "documents": "RETRIEVED",
        "empty": "EMPTY_RATE",
        "days": "DAY",
    }
    for view, header in headers.items():
        cli._human_usage(view, data)
        out = capsys.readouterr().out
        assert "Uso: 4 eventos" in out
        assert header in out

    cli._human_usage("summary", data)
    assert "sin etiqueta" in capsys.readouterr().out

    filtered = usage.aggregate(events, since="520w", agent="agent-a", command="search")
    cli._human_usage("summary", filtered)
    out = capsys.readouterr().out
    assert "desde 520w" in out
    assert "agente=agent-a" in out
    assert "comando=search" in out
    assert "sin fecha válida" in out

    cli._human_usage("summary", usage.aggregate([]))
    assert "Sin eventos." in capsys.readouterr().out


def test_keyboard_interrupt_records_interrupted(project, monkeypatch):
    def interrupt(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setitem(cli.HANDLERS, "version", interrupt)

    assert cli.main(["version"]) == 130

    events = [
        json.loads(line)
        for line in (project / ".kb" / "events.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert events[-1]["status"] == "interrupted"


def test_unexpected_error_reraises_with_debug(project, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setitem(cli.HANDLERS, "version", boom)
    monkeypatch.setenv("LATEXKB_DEBUG", "1")

    with pytest.raises(RuntimeError, match="boom"):
        cli.main(["version"])


def test_module_entrypoint(project):
    env = {
        **os.environ,
        "LATEXKB_ROOT": str(project),
        "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "tools"),
    }
    proc = subprocess.run(
        [sys.executable, "-m", "kbstack", "version"],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr
    assert "latexkb" in proc.stdout
