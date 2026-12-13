"""Normalización de fuentes y chunking."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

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
def test_ocr_options_from_mapping_clamps_and_defaults():
    options = normalize.OcrOptions.from_mapping(
        {"enabled": True, "languages": "spa", "max_pages": 0, "dpi": 9999, "timeout_seconds": 1}
    )
    assert options.enabled is True
    assert options.languages == "spa"
    assert options.max_pages == 1
    assert options.dpi == 600
    assert options.timeout_seconds == 5


def test_ocr_options_from_mapping_ignores_invalid_values():
    options = normalize.OcrOptions.from_mapping(
        {"max_pages": "muchas", "dpi": None, "languages": "  "}
    )
    assert options == normalize.OcrOptions()
    assert normalize.OcrOptions.from_mapping(None) == normalize.OcrOptions()


def test_pdf_to_text_prefers_text_layer(tmp_path, monkeypatch):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(normalize, "_pdftotext", lambda path: "texto real\n")
    monkeypatch.setattr(
        normalize, "_ocr_pdf", lambda path, ocr: pytest.fail("no debe aplicarse OCR")
    )
    assert normalize.pdf_to_text(pdf, normalize.OcrOptions(enabled=True)) == "texto real\n"


def test_pdf_to_text_scanned_without_ocr_raises(tmp_path, monkeypatch):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(normalize, "_pdftotext", lambda path: "\f\n")
    with pytest.raises(normalize.NormalizeError, match="escaneado"):
        normalize.pdf_to_text(pdf)


def test_pdf_to_text_falls_back_to_ocr(tmp_path, monkeypatch):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(normalize, "_pdftotext", lambda path: "\f\n")
    monkeypatch.setattr(normalize, "_ocr_pdf", lambda path, ocr: "texto OCR\n")
    options = normalize.OcrOptions(enabled=True)
    assert normalize.pdf_to_text(pdf, options) == "texto OCR\n"


def test_ocr_pdf_reports_missing_tools(tmp_path, monkeypatch):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(normalize.shutil, "which", lambda name: None)
    with pytest.raises(normalize.NormalizeError, match="tesseract"):
        normalize._ocr_pdf(pdf, normalize.OcrOptions(enabled=True))


def test_ocr_pdf_timeout_raises(tmp_path, monkeypatch):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(normalize.shutil, "which", lambda name: f"/usr/bin/{name}")

    def fake_run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout", 1))

    monkeypatch.setattr(normalize.subprocess, "run", fake_run)
    with pytest.raises(normalize.NormalizeError, match="tiempo límite"):
        normalize._ocr_pdf(pdf, normalize.OcrOptions(enabled=True, timeout_seconds=5))


def test_ocr_pdf_limits_pages_and_sorts_numerically(tmp_path, monkeypatch):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(normalize.shutil, "which", lambda name: f"/usr/bin/{name}")
    calls = []

    def fake_run(cmd, **kwargs):  # noqa: ARG001 - misma firma que subprocess.run
        calls.append(cmd)
        if Path(cmd[0]).name == "pdftoppm":
            outdir = Path(cmd[-1]).parent
            for number in (10, 2, 1):
                (outdir / f"page-{number}.png").write_bytes(b"png")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return subprocess.CompletedProcess(cmd, 0, f"texto {Path(cmd[1]).name}", "")

    monkeypatch.setattr(normalize.subprocess, "run", fake_run)
    text = normalize._ocr_pdf(pdf, normalize.OcrOptions(enabled=True, max_pages=3))
    render = calls[0]
    assert render[render.index("-l") + 1] == "3"
    assert text.index("page-1.png") < text.index("page-2.png") < text.index("page-10.png")


def test_run_tool_oserror_becomes_normalize_error(monkeypatch):
    def boom(*args, **kwargs):
        raise OSError("sin permiso")

    monkeypatch.setattr(normalize.subprocess, "run", boom)

    with pytest.raises(normalize.NormalizeError, match="no se pudo ejecutar"):
        normalize._run_tool(["x"], 1, "tool")


def test_ocr_pdf_without_rendered_pages(tmp_path, monkeypatch):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(normalize.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(
        normalize.subprocess, "run", lambda *args, **kwargs: subprocess.CompletedProcess(args[0], 0, "", "")
    )

    with pytest.raises(normalize.NormalizeError, match="no generó páginas"):
        normalize._ocr_pdf(pdf, normalize.OcrOptions(enabled=True))


def test_ocr_pdf_without_extracted_text(tmp_path, monkeypatch):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(normalize.shutil, "which", lambda name: f"/usr/bin/{name}")

    def fake_run(cmd, **kwargs):  # noqa: ARG001
        if Path(cmd[0]).name == "pdftoppm":
            (Path(cmd[-1]).parent / "page-1.png").write_bytes(b"png")
        return subprocess.CompletedProcess(cmd, 0, "   ", "")

    monkeypatch.setattr(normalize.subprocess, "run", fake_run)

    with pytest.raises(normalize.NormalizeError, match="no extrajo texto"):
        normalize._ocr_pdf(pdf, normalize.OcrOptions(enabled=True))


def _scanned_pdf(path: Path) -> Path:
    """PDF solo-imagen (sin capa de texto), generado localmente con Pillow."""
    Image = pytest.importorskip("PIL.Image")
    ImageDraw = pytest.importorskip("PIL.ImageDraw")
    ImageFont = pytest.importorskip("PIL.ImageFont")
    font_path = next(
        (
            candidate
            for candidate in (
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/dejavu/DejaVuSans.ttf",
            )
            if Path(candidate).is_file()
        ),
        None,
    )
    if font_path is None:
        pytest.skip("sin fuente TTF para generar el PDF escaneado")
    image = Image.new("RGB", (1240, 400), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(font_path, 56)
    draw.text((60, 80), "Scanned OCR test", fill="black", font=font)
    draw.text((60, 200), "LaTeX tables and math", fill="black", font=font)
    image.save(path, "PDF", resolution=150)
    return path


@pytest.mark.skipif(
    not (shutil.which("tesseract") and shutil.which("pdftoppm")),
    reason="requiere tesseract y pdftoppm",
)
def test_ocr_real_scanned_pdf(tmp_path):
    pdf = _scanned_pdf(tmp_path / "scanned.pdf")
    assert not normalize._has_text(normalize._pdftotext(pdf))
    options = normalize.OcrOptions(
        enabled=True, languages="eng", max_pages=2, dpi=200, timeout_seconds=120
    )
    text = normalize.normalize_path(pdf, pdf.read_bytes(), ocr=options)
    words = " ".join(text.lower().split())
    assert "scanned" in words
    assert "latex" in words
