"""Normalización de fuentes y chunking."""

from __future__ import annotations

import pytest

from kbstack import normalize


def test_html_to_text_strips_scripts_and_keeps_headings():
    html = (
        "<html><head><style>p{color:red}</style><script>bad()</script></head>"
        "<body><h1>Título</h1><p>Hola <b>mundo</b></p><ul><li>uno</li></ul></body></html>"
    )
    text = normalize.html_to_text(html)
    assert "# Título" in text
    assert "Hola mundo" in text
    assert "bad()" not in text
    assert "color:red" not in text


def test_normalize_bin_sniffs_html_without_extension(tmp_path):
    path = tmp_path / "descarga.bin"
    html = "<!DOCTYPE html><html><body><h1>Hola</h1><p>Fórmulas</p></body></html>"
    path.write_bytes(html.encode("utf-8"))
    text = normalize.normalize_path(path)
    assert "# Hola" in text
    assert "Fórmulas" in text
    assert "<h1>" not in text


def test_clean_text_preserves_formfeed():
    text = normalize.clean_text("uno\n\fdos\n", keep_formfeed=True)
    assert "\f" in text


def test_chunk_text_sections_pages_and_bounds():
    document = (
        "1 Introducción\n\n"
        + ("palabra " * 300)
        + "\n\f2 Matemáticas\n\n"
        + ("amsmath align " * 300)
    )
    chunks = normalize.chunk_text(document, max_chars=600, overlap=100)
    assert len(chunks) > 2
    assert any(chunk["section"].startswith("1 Introducción") for chunk in chunks)
    assert any(chunk["page"] == 2 for chunk in chunks)
    assert all(chunk["text"].strip() for chunk in chunks)
    assert all(len(chunk["text"]) <= 710 for chunk in chunks)


def test_chunk_text_single_page_and_heading_sections():
    text = "1 Intro\n\nContenido uno.\n\n2 Detalle\n\nContenido dos con tabularray."
    chunks = normalize.chunk_text(text, max_chars=400, overlap=0)
    sections = [chunk["section"] for chunk in chunks]
    assert any(section.startswith("1 Intro") for section in sections)
    assert any(section.startswith("2 Detalle") for section in sections)


def test_pdf_and_unknown_paths(monkeypatch, tmp_path):
    monkeypatch.setattr(normalize.shutil, "which", lambda name: "/usr/bin/pdftotext")

    class Proc:
        returncode = 0
        stdout = "texto pdf"
        stderr = ""

    monkeypatch.setattr(normalize.subprocess, "run", lambda *args, **kwargs: Proc())
    assert normalize.pdf_to_text(tmp_path / "x.pdf") == "texto pdf\n"

    class Fail:
        returncode = 1
        stdout = ""
        stderr = "boom"

    monkeypatch.setattr(normalize.subprocess, "run", lambda *args, **kwargs: Fail())
    with pytest.raises(normalize.NormalizeError):
        normalize.pdf_to_text(tmp_path / "x.pdf")


def test_pdf_without_pdftotext(monkeypatch, tmp_path):
    monkeypatch.setattr(normalize.shutil, "which", lambda name: None)
    path = tmp_path / "x.pdf"
    path.write_bytes(b"%PDF-1.4\n")
    with pytest.raises(normalize.NormalizeError):
        normalize.normalize_path(path)


def test_decode_fallback_and_suffixes(tmp_path):
    assert normalize._decode(b"\xff") == "ÿ"
    unknown = tmp_path / "x.bin"
    unknown.write_bytes(b"hola")
    assert normalize.normalize_path(unknown) == "hola\n"
    html = tmp_path / "x.html"
    html.write_text("<h1>T</h1><p>Hola</p>", encoding="utf-8")
    assert "# T" in normalize.normalize_path(html)


def test_split_long_without_spaces():
    pieces = normalize._split_long("x" * 300, 100)
    assert all(len(piece) <= 100 for piece in pieces)
    assert "".join(pieces) == "x" * 300


def test_chunk_text_blank_returns_nothing():
    assert normalize.chunk_text("   \n\n  ") == []
