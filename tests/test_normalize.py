"""Normalización de fuentes y chunking."""

from __future__ import annotations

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
