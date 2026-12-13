"""Normalización de fuentes (PDF/HTML/texto) y chunking con secciones y páginas."""

from __future__ import annotations

import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

HTML_SUFFIXES = {".html", ".htm", ".xml"}


class NormalizeError(RuntimeError):
    """No se pudo extraer texto de la fuente."""


_HEADING_TAGS = {f"h{level}": level for level in range(1, 7)}
_BLOCK_TAGS = {
    "p", "div", "br", "li", "ul", "ol", "tr", "table", "section", "article",
    "pre", "blockquote", "dd", "dt", "dl", "hr", "header", "footer", "nav", "main",
}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):  # noqa: ARG002 - firma de HTMLParser
        if tag in ("script", "style"):
            self._skip += 1
        elif tag in _HEADING_TAGS:
            self.parts.append("\n" + "#" * _HEADING_TAGS[tag] + " ")
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        elif tag in _BLOCK_TAGS or tag in _HEADING_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def clean_text(text: str, keep_formfeed: bool = False) -> str:
    """Normaliza saltos, espacios duros y líneas en blanco."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    lines = []
    for line in text.split("\n"):
        if keep_formfeed and "\f" in line:
            lines.append(line)
        else:
            lines.append(line.rstrip())
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n" if text.strip() else ""


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    parser.close()
    return clean_text("".join(parser.parts))


def pdf_to_text(path: Path) -> str:
    binary = shutil.which("pdftotext")
    if not binary:
        raise NormalizeError("pdftotext no está instalado (paquete poppler)")
    proc = subprocess.run(
        [binary, "-layout", str(path), "-"],
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if proc.returncode != 0:
        raise NormalizeError(
            f"pdftotext falló ({proc.returncode}): {proc.stderr.strip()[:200]}"
        )
    return clean_text(proc.stdout, keep_formfeed=True)


def _decode(data: bytes) -> str:
    for encoding in ("utf-8", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


_HTML_SNIFF_RE = re.compile(r"^\s*(?:<!doctype\s+html|<html[\s>])", re.IGNORECASE)


def _looks_like_html(raw: bytes) -> bool:
    """Detecta HTML aunque la URL no traiga extensión conocida."""
    head = raw[:1024].decode("ascii", errors="ignore")
    return bool(_HTML_SNIFF_RE.match(head))


def normalize_path(path: Path, data: bytes | None = None) -> str:
    """Extrae texto de un archivo según su extensión o su contenido."""
    suffix = path.suffix.lower()
    raw = data if data is not None else path.read_bytes()
    if suffix == ".pdf" or raw.startswith(b"%PDF-"):
        return pdf_to_text(path)
    text = _decode(raw)
    if suffix in HTML_SUFFIXES or _looks_like_html(raw):
        return html_to_text(text)
    return clean_text(text)


_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s+\S"
    r"|\d+(?:\.\d+){0,4}\.?\s+[A-ZÁÉÍÓÚÑ]"
    r"|[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ0-9 ,;:'()\-]{5,}$)"
)


def _is_heading(paragraph: str) -> bool:
    first = paragraph.strip().splitlines()[0].strip() if paragraph.strip() else ""
    if not first or len(first) > 120:
        return False
    return bool(_HEADING_RE.match(first))


def _split_long(text: str, limit: int) -> list[str]:
    if len(text) <= limit:
        return [text]
    pieces: list[str] = []
    remaining = text
    while len(remaining) > limit:
        cut = remaining.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit
        pieces.append(remaining[:cut].strip())
        remaining = remaining[cut:].strip()
    if remaining:
        pieces.append(remaining)
    return [piece for piece in pieces if piece]


def chunk_text(text: str, max_chars: int = 1200, overlap: int = 150) -> list[dict]:
    """Divide el texto en chunks con sección y página de origen.

    Las páginas se detectan por los form feeds que inserta pdftotext.
    """
    max_chars = max(200, int(max_chars))
    overlap = max(0, min(int(overlap), max_chars // 4))
    chunks: list[dict] = []
    section = "documento"
    buf_section = section
    buffer: list[str] = []
    buf_len = 0
    buf_page = 1

    def flush(keep_overlap: bool = True) -> None:
        nonlocal buffer, buf_len
        if not buffer:
            return
        body = "\n\n".join(buffer).strip()
        if body:
            chunks.append({"section": buf_section, "page": buf_page, "text": body})
            if keep_overlap and overlap and len(body) > overlap:
                tail = body[-overlap:]
                buffer = [tail]
                buf_len = len(tail)
                return
        buffer = []
        buf_len = 0

    for page_no, page_text in enumerate(text.split("\f"), start=1):
        for paragraph in re.split(r"\n\s*\n", page_text):
            paragraph = paragraph.strip("\n")
            if not paragraph.strip():
                continue
            if _is_heading(paragraph):
                flush(keep_overlap=False)
                section = paragraph.strip().lstrip("#").strip()[:200] or section
            for piece in _split_long(paragraph, max_chars):
                if buf_len and buf_len + len(piece) + 2 > max_chars:
                    flush()
                if not buffer:
                    buf_page = page_no
                    buf_section = section
                buffer.append(piece)
                buf_len += len(piece) + 2
    flush()
    return chunks
