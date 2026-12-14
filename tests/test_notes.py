"""Flujo de notas: revisión, compilación real de snippets y promoción."""

from __future__ import annotations

import datetime
import json
import shutil

import pytest

from kbstack import notes

ENGINE = next(
    (name for name in ("pdflatex", "lualatex", "xelatex", "tectonic") if shutil.which(name)),
    None,
)
# Fecha del fixture en UTC: en UTC+14 la local puede ir un día por delante (issue #26).
TODAY = datetime.datetime.now(datetime.UTC).date().isoformat()

GOOD_NOTE = f"""---
id: ref-14-nuevo
title: Tema nuevo
status: reviewed
sources: [fixture-doc]
license: CC-BY-4.0
last_verified: {TODAY}
target: 14-nuevo.md
---

# Tema nuevo

Contenido real sobre LaTeX con suficiente detalle para no ser un stub:
tabularray para tablas, amsmath para matemáticas y booktabs para reglas.
"""


def _write_note(project, text: str = GOOD_NOTE, name: str = "14-nuevo.md"):
    path = project / "notes" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _checks(data: dict) -> set[str]:
    return {finding["check"] for finding in data["findings"]}


def test_review_good_note(cfg, project):
    _write_note(project)
    data = notes.review(cfg, "notes/14-nuevo.md")
    assert data["ok"], data["findings"]
    assert data["target"] == "14-nuevo.md"
    assert data["status"] == "reviewed"
    assert data["snippets"] == []


def test_review_requires_frontmatter(cfg, project):
    _write_note(project, text="# Solo un cuerpo\n\nSin metadatos.\n")
    data = notes.review(cfg, "notes/14-nuevo.md")
    assert not data["ok"]
    assert "frontmatter" in _checks(data)


def test_review_rejects_unknown_source(cfg, project):
    _write_note(project, text=GOOD_NOTE.replace("sources: [fixture-doc]", "sources: [no-existe]"))
    data = notes.review(cfg, "notes/14-nuevo.md")
    assert not data["ok"]
    assert any("no registrada" in finding["message"] for finding in data["findings"])


def test_review_rejects_unreviewed_status(cfg, project):
    _write_note(project, text=GOOD_NOTE.replace("status: reviewed", "status: draft"))
    data = notes.review(cfg, "notes/14-nuevo.md")
    assert not data["ok"]
    assert any(finding["check"] == "status" for finding in data["findings"])


def test_review_rejects_duplicate_id(cfg, project):
    _write_note(project, text=GOOD_NOTE.replace("id: ref-14-nuevo", "id: ref-00-fixture"))
    data = notes.review(cfg, "notes/14-nuevo.md")
    assert not data["ok"]
    assert any("duplicado" in finding["message"] for finding in data["findings"])


def test_review_rejects_existing_target(cfg, project):
    _write_note(project, text=GOOD_NOTE.replace("target: 14-nuevo.md", "target: 00-fixture.md"))
    data = notes.review(cfg, "notes/14-nuevo.md")
    assert not data["ok"]
    assert any("ya existe" in finding["message"] for finding in data["findings"])


def test_review_rejects_invalid_target(cfg, project):
    _write_note(project, text=GOOD_NOTE.replace("target: 14-nuevo.md", "target: ../fuera.md"))
    data = notes.review(cfg, "notes/14-nuevo.md")
    assert not data["ok"]
    assert "target" in _checks(data)


def test_review_rejects_budget_overrun(cfg, project):
    _write_note(project, text=GOOD_NOTE + "\n" + ("x" * 30000) + "\n")
    data = notes.review(cfg, "notes/14-nuevo.md")
    assert not data["ok"]
    assert "budgets" in _checks(data)


def test_review_rejects_stub_and_todo(cfg, project):
    _write_note(project, text=GOOD_NOTE.replace("Contenido real", "TODO Contenido real"))
    data = notes.review(cfg, "notes/14-nuevo.md")
    assert not data["ok"]
    assert any("TODO" in finding["message"] for finding in data["findings"])


def test_review_rejects_path_outside_notes(cfg, project):
    data = notes.review(cfg, "references/00-fixture.md")
    assert not data["ok"]
    assert any(finding["check"] == "note" for finding in data["findings"])


def test_promote_writes_canonical_reference(cfg, project):
    _write_note(project)
    data = notes.promote(cfg, "notes/14-nuevo.md")
    assert data["ok"] and data["promoted"], data["findings"]
    target = project / "references" / "14-nuevo.md"
    assert target.is_file()
    text = target.read_text(encoding="utf-8")
    assert "status:" not in text
    assert "target:" not in text
    assert "promoted_from: notes/14-nuevo.md" in text
    assert "sources: [fixture-doc]" in text
    assert text.rstrip().endswith("booktabs para reglas.")


def test_promote_keeps_quoted_metadata(cfg, project):
    _write_note(project, text=GOOD_NOTE.replace("title: Tema nuevo", "title: Tablas: guía"))
    data = notes.promote(cfg, "notes/14-nuevo.md")
    assert data["ok"] and data["promoted"], data["findings"]
    from kbstack import frontmatter

    meta = frontmatter.parse((project / "references" / "14-nuevo.md").read_text(encoding="utf-8"))
    assert meta["title"] == "Tablas: guía"


def test_promote_refuses_invalid_note(cfg, project):
    _write_note(project, text=GOOD_NOTE.replace("status: reviewed", "status: draft"))
    data = notes.promote(cfg, "notes/14-nuevo.md")
    assert not data["ok"] and not data["promoted"]
    assert not (project / "references" / "14-nuevo.md").exists()


def test_promote_dry_run_writes_nothing(cfg, project):
    _write_note(project)
    data = notes.promote(cfg, "notes/14-nuevo.md", dry_run=True)
    assert data["ok"] and data["dry_run"] and not data["promoted"]
    assert not (project / "references" / "14-nuevo.md").exists()


def test_promote_publishes_reviewed_snapshot_after_edit(cfg, project, monkeypatch):
    """Una edición posterior a la revisión no se publica: vale el snapshot revisado."""
    path = _write_note(project)
    real_review = notes.review

    def review_then_edit(*args, **kwargs):
        data = real_review(*args, **kwargs)
        path.write_text(
            GOOD_NOTE.replace("Contenido real", "Contenido editado tras revisar"),
            encoding="utf-8",
        )
        return data

    monkeypatch.setattr(notes, "review", review_then_edit)
    data = notes.promote(cfg, "notes/14-nuevo.md")
    assert data["ok"] and data["promoted"], data["findings"]
    text = (project / "references" / "14-nuevo.md").read_text(encoding="utf-8")
    assert "Contenido real" in text
    assert "Contenido editado" not in text


def test_promote_does_not_overwrite_concurrent_promotion(cfg, project, monkeypatch):
    """Dos promociones concurrentes: la que llega tarde no pisa el destino."""
    _write_note(project)
    target = project / "references" / "14-nuevo.md"
    real_review = notes.review

    def review_then_competing_write(*args, **kwargs):
        data = real_review(*args, **kwargs)
        target.write_text("ganadora\n", encoding="utf-8")
        return data

    monkeypatch.setattr(notes, "review", review_then_competing_write)
    data = notes.promote(cfg, "notes/14-nuevo.md")
    assert not data["ok"] and not data["promoted"]
    assert any(finding["check"] == "promote" for finding in data["findings"])
    assert target.read_text(encoding="utf-8") == "ganadora\n"


def test_promote_refuses_dangling_symlink_target(cfg, project):
    """Un symlink colgante no redirige la escritura fuera de references/."""
    _write_note(project)
    outside = project / "fuera-de-references.md"
    target = project / "references" / "14-nuevo.md"
    target.symlink_to(outside)
    assert target.is_symlink() and not target.exists()

    data = notes.promote(cfg, "notes/14-nuevo.md")
    assert not data["ok"] and not data["promoted"]
    assert not outside.exists()


def test_extract_snippets_only_latex():
    text = (
        "# x\n\n"
        "```latex\n$x$\n```\n\n"
        "```python\nprint(1)\n```\n\n"
        "```tex\n\\section{Hola}\n```\n"
    )
    snippets = notes.extract_snippets(text)
    assert [snippet["lang"] for snippet in snippets] == ["latex", "tex"]
    assert snippets[0]["line"] == 4
    assert snippets[0]["code"] == "$x$"


def test_extract_snippets_unclosed_fence():
    with pytest.raises(ValueError):
        notes.extract_snippets("```latex\n$x$\n")


def test_snippet_without_engine_blocks_review(cfg, project):
    _write_note(project, text=GOOD_NOTE + "\n```latex\n$x$\n```\n")
    data = notes.review(cfg, "notes/14-nuevo.md", engine="motor-que-no-existe")
    assert not data["ok"]
    assert any("motor TeX" in finding["message"] for finding in data["findings"])


@pytest.mark.compile
@pytest.mark.skipif(ENGINE is None, reason="sin motor TeX instalado")
def test_good_snippet_compiles_and_promotes(cfg, project):
    snippet = "\\begin{equation}\n  E = mc^2\n\\end{equation}\n"
    _write_note(project, text=GOOD_NOTE + "\n```latex\n" + snippet + "```\n")
    data = notes.promote(cfg, "notes/14-nuevo.md", engine=ENGINE)
    assert data["ok"], data["findings"]
    assert data["snippets"] and data["snippets"][0]["ok"]
    assert (project / "references" / "14-nuevo.md").is_file()


@pytest.mark.compile
@pytest.mark.skipif(ENGINE is None, reason="sin motor TeX instalado")
def test_bad_snippet_blocks_promotion(cfg, project):
    _write_note(project, text=GOOD_NOTE + "\n```latex\n\\thiscommanddoesnotexist\n```\n")
    data = notes.promote(cfg, "notes/14-nuevo.md", engine=ENGINE)
    assert not data["ok"]
    assert data["snippets"] and not data["snippets"][0]["ok"]
    assert data["snippets"][0]["detail"]
    assert not (project / "references" / "14-nuevo.md").exists()


def test_list_notes_reports_status_and_promotion(cfg, project):
    _write_note(project)
    (project / "notes" / "README.md").write_text("# Notas\n", encoding="utf-8")
    (project / "notes" / "rota.md").write_text("---\nsin cierre\n", encoding="utf-8")
    data = notes.list_notes(cfg)
    assert data["notes"] == 2
    by_note = {row["note"]: row for row in data["rows"]}
    assert by_note["notes/14-nuevo.md"]["status"] == "reviewed"
    assert by_note["notes/14-nuevo.md"]["promoted"] is False
    assert by_note["notes/rota.md"]["status"] == "invalid"


def test_today_fixture_is_utc(monkeypatch):
    """La fecha del fixture sale del reloj UTC, no de la fecha local (issue #26)."""
    import importlib
    import sys

    real_datetime = datetime.datetime
    real_date = datetime.date

    class LocalAheadDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            instant = real_datetime(2026, 12, 14, 12, 0, tzinfo=datetime.UTC)
            return instant.astimezone(tz) if tz is not None else instant.replace(tzinfo=None)

    class LocalAheadDate(real_date):
        @classmethod
        def today(cls):
            # 2026-12-14T12:00Z ya es 2026-12-15 en UTC+14.
            return real_date(2026, 12, 15)

    monkeypatch.setattr(datetime, "datetime", LocalAheadDatetime)
    monkeypatch.setattr(datetime, "date", LocalAheadDate)
    try:
        module = importlib.reload(sys.modules[__name__])
        assert module.TODAY == "2026-12-14"
    finally:
        monkeypatch.undo()
        importlib.reload(sys.modules[__name__])


def test_notes_cli(cli, project):
    _write_note(project)
    proc = cli(project, "notes", "review", "notes/14-nuevo.md", "--json")
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["ok"] is True

    proc = cli(project, "notes", "promote", "notes/14-nuevo.md", "--dry-run", "--json")
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["promoted"] is False
    assert not (project / "references" / "14-nuevo.md").exists()

    proc = cli(project, "notes", "promote", "notes/14-nuevo.md", "--json")
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["written"] == "references/14-nuevo.md"

    proc = cli(project, "notes", "promote", "notes/14-nuevo.md", "--json")
    assert proc.returncode == 1

    proc = cli(project, "notes", "list", "--json")
    assert proc.returncode == 0, proc.stderr
    row = json.loads(proc.stdout)["rows"][0]
    assert row["promoted"] is True