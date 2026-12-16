"""Fallback de la CLI a las referencias incluidas cuando no hay índice."""

from __future__ import annotations

import json

from kbstack import config as kbconfig
from kbstack import store


def _json(proc):
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_search_without_index_uses_bundled_references(cli, project):
    data = _json(cli(project, "search", "tabularray", "--json"))

    assert data["mode"] == "bundled"
    assert data["source"] == "bundled"
    assert data["count"] == len(data["results"]) >= 1
    row = next(item for item in data["results"] if item["doc_id"] == "ref-00-fixture")
    assert row["kind"] == "reference"
    assert row["source"] == "bundled"
    assert row["section"] == "Referencia de prueba"
    assert "tabularray" in row["snippet"]
    assert {"doc_id", "title", "kind", "section", "snippet", "score", "source"} <= row.keys()


def test_search_without_index_degrades_to_or(cli, project):
    data = _json(cli(project, "search", "tabularray zzzz-no-existe", "--json"))

    assert data["results"]
    assert all("tabularray" in row["snippet"] for row in data["results"])


def test_search_without_index_without_results(cli, project):
    data = _json(cli(project, "search", "zzzz-no-existe", "--json"))
    assert data["count"] == 0
    assert data["results"] == []

    proc = cli(project, "search", "zzzz-no-existe")
    assert proc.returncode == 0
    assert "Sin resultados." in proc.stdout


def test_get_and_cite_reference_without_index(cli, project):
    bundle = _json(cli(project, "get", "ref-00-fixture", "--json"))
    assert bundle["source"] == "bundled"
    assert bundle["document"]["doc_id"] == "ref-00-fixture"
    assert bundle["document"]["path"] == "references/00-fixture.md"
    assert bundle["document"]["license"] == "CC-BY-4.0"
    assert bundle["chunks"]

    filtered = _json(
        cli(project, "get", "ref-00-fixture", "--section", "Referencia", "--json")
    )
    assert filtered["chunks"]
    empty = _json(cli(project, "get", "ref-00-fixture", "--section", "zzz", "--json"))
    assert empty["chunks"] == []

    citation = _json(cli(project, "cite", "ref-00-fixture", "--json"))
    assert citation["doc_id"] == "ref-00-fixture"
    assert citation["sources"] == ["fixture-doc"]
    assert citation["license"] == "CC-BY-4.0"
    assert citation["last_verified"] == "2026-12-10"
    assert citation["source"] == "bundled"


def test_search_compound_terms_splits_like_text(cli, project):
    reference = project / "references" / "00-fixture.md"
    reference.write_text(
        reference.read_text(encoding="utf-8")
        + "\n## Compuestos\n\nUsa tikz-cd, biblatex-apa y overfull-error.\n",
        encoding="utf-8",
    )

    for query in ("tikz-cd", "biblatex-apa", "overfull-error"):
        data = _json(cli(project, "search", query, "--json"))
        assert data["results"], query
        assert any(row["doc_id"] == "ref-00-fixture" for row in data["results"])

    dotted = _json(cli(project, "search", "INDEX.md", "--json"))
    assert dotted["results"]


def test_empty_index_falls_back_to_bundled(cli, project):
    conn = store.connect(kbconfig.load(project))
    conn.close()

    data = _json(cli(project, "search", "tabularray", "--json"))
    assert data["mode"] == "bundled"
    assert data["source"] == "bundled"
    assert data["results"]

    bundle = _json(cli(project, "get", "ref-00-fixture", "--json"))
    assert bundle["source"] == "bundled"


def test_get_reference_by_filename_alias_without_index(cli, project):
    bundle = _json(cli(project, "get", "00-fixture", "--json"))
    assert bundle["document"]["doc_id"] == "ref-00-fixture"


def test_get_and_cite_reference_human(cli, project):
    get_proc = cli(project, "get", "ref-00-fixture")
    assert get_proc.returncode == 0
    assert "# Referencia de prueba (ref-00-fixture)" in get_proc.stdout
    assert "verificado: 2026-12-10" in get_proc.stdout

    cite_proc = cli(project, "cite", "ref-00-fixture")
    assert cite_proc.returncode == 0
    assert "ruta: references/00-fixture.md" in cite_proc.stdout
    assert "fuentes: fixture-doc" in cite_proc.stdout
    assert "CC-BY-4.0" in cite_proc.stdout


def test_unknown_document_without_index_fails(cli, project):
    for command in ("get", "cite"):
        proc = cli(project, command, "no-existe")
        assert proc.returncode == 1
        assert "no indexado" in proc.stderr
        assert "no hay índice" in proc.stderr


def test_index_takes_precedence_over_bundled(cli, project):
    _json(cli(project, "index", "--json"))

    data = _json(cli(project, "search", "tabularray", "--json"))
    assert data["mode"] == "fts"
    assert data["results"]
    assert all(row["doc_id"] == "fixture-doc" for row in data["results"])
    assert all("source" not in row for row in data["results"])

    bundle = _json(cli(project, "get", "fixture-doc", "--json"))
    assert bundle["document"]["doc_id"] == "fixture-doc"
    assert "source" not in bundle


def test_indexed_unknown_id_falls_back_to_bundled(cli, project):
    _json(cli(project, "index", "--json"))

    bundle = _json(cli(project, "get", "ref-00-fixture", "--json"))
    assert bundle["source"] == "bundled"
    citation = _json(cli(project, "cite", "ref-00-fixture", "--json"))
    assert citation["sources"] == ["fixture-doc"]

    proc = cli(project, "get", "no-existe")
    assert proc.returncode == 1
    assert "no indexado" in proc.stderr
    assert "no hay índice" not in proc.stderr



def test_search_with_unrelated_index_falls_back_to_bundled(cli, project):
    """Un índice que no cubre la consulta no debe ocultar las referencias del pack."""
    manual = project / "corpus" / "raw" / "fixture-doc" / "manual.txt"
    manual.write_text(
        "Python packaging notes: wheels, virtual environments and nothing else.\n",
        encoding="utf-8",
    )
    _json(cli(project, "index", "--json"))

    data = _json(cli(project, "search", "tabularray", "--json"))
    assert data["mode"] == "bundled"
    assert data["source"] == "bundled"
    assert data["fallback"] == "fts"
    assert data["count"] == len(data["results"]) >= 1
    assert any(row["doc_id"] == "ref-00-fixture" for row in data["results"])
    assert all(row["source"] == "bundled" for row in data["results"])
