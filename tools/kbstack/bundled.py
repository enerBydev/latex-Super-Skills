"""Recuperación de nivel 0 sobre el Markdown incluido en el pack.

Cuando no hay índice FTS5 (una instalación recién clonada) o el documento
pedido no está indexado, la CLI sigue siendo útil buscando en lo que viaja con
el pack: `SKILL.md`, `references/*.md` y `skills/*/SKILL.md`.

El emparejamiento imita a FTS5 sin dependencias: se tokeniza en palabras, se
exige AND entre los términos y se degrada a OR si no hay resultados. La
puntuación conserva la convención del índice (menor es mejor) para que los
consumidores ordenen igual en ambos modos.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from . import config, frontmatter, search

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")
_WORD = re.compile(r"[\wáéíóúüñÁÉÍÓÚÜÑ]+", re.UNICODE)
_PAGE = 1
_SNIPPET_WIDTH = 160


@dataclass(frozen=True)
class Section:
    """Una sección Markdown: encabezado y cuerpo hasta el siguiente encabezado."""

    seq: int
    heading: str
    text: str


@dataclass(frozen=True)
class BundledDoc:
    """Un documento del pack leído directamente del disco."""

    doc_id: str
    title: str
    kind: str
    path: Path
    relative: str
    meta: dict
    sections: tuple[Section, ...]
    sha256: str

    @property
    def aliases(self) -> set[str]:
        """IDs aceptados por `get`/`cite`: el del frontmatter y el del archivo."""
        names = {self.doc_id}
        if self.path.name != "SKILL.md":
            names.add(self.path.stem)
        for key in ("id", "name"):
            value = self.meta.get(key)
            if isinstance(value, str) and value:
                names.add(value)
        return names

    @property
    def sources(self) -> list[str]:
        return _as_list(self.meta.get("sources"))

    @property
    def license(self) -> str:
        return str(self.meta.get("license", "") or "")

    @property
    def last_verified(self) -> str:
        return str(self.meta.get("last_verified", "") or "")


def _as_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if value in (None, ""):
        return []
    return [str(value)]


def files(cfg: config.Config) -> list[Path]:
    """Markdown canónico del pack, en orden estable y sin duplicados."""
    candidates = [
        cfg.root / "SKILL.md",
        *sorted((cfg.root / "references").glob("*.md")),
        *sorted((cfg.root / "skills").glob("*/SKILL.md")),
    ]
    unique = dict.fromkeys(path for path in candidates if path.is_file())
    return list(unique)


def _doc_id(meta: dict, path: Path) -> str:
    for key in ("id", "name"):
        value = meta.get(key)
        if isinstance(value, str) and value:
            return value
    if path.name == "SKILL.md":
        return path.parent.name
    return path.stem


def _title(meta: dict, body: str, path: Path) -> str:
    for key in ("title", "name"):
        value = meta.get(key)
        if isinstance(value, str) and value:
            return value
    for line in body.splitlines():
        match = _HEADING.match(line)
        if match:
            return match.group(2).strip()
    return path.stem


def _sections(body: str) -> list[Section]:
    """Divide el cuerpo por encabezados, ignorando los que están en cercas."""
    sections: list[Section] = []
    heading = "documento"
    lines: list[str] = []
    fenced = False

    def flush() -> None:
        text = "\n".join(lines).strip()
        if text:
            sections.append(Section(seq=len(sections), heading=heading, text=text))

    for line in body.splitlines():
        if _FENCE.match(line):
            fenced = not fenced
            lines.append(line)
            continue
        match = None if fenced else _HEADING.match(line)
        if match:
            flush()
            heading = match.group(2).strip()
            lines = []
            continue
        lines.append(line)
    flush()
    return sections


def load(cfg: config.Config) -> list[BundledDoc]:
    """Lee y parsea las referencias y skills incluidas (sin tocar la red)."""
    docs: list[BundledDoc] = []
    for path in files(cfg):
        try:
            raw = path.read_bytes()
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        try:
            meta, body = frontmatter.split_frontmatter(text)
        except frontmatter.FrontmatterError:
            meta, body = {}, text
        relative = path.relative_to(cfg.root).as_posix()
        docs.append(
            BundledDoc(
                doc_id=_doc_id(meta, path),
                title=_title(meta, body, path),
                kind="reference" if relative.startswith("references/") else "skill",
                path=path,
                relative=relative,
                meta=meta,
                sections=tuple(_sections(body)),
                sha256=hashlib.sha256(raw).hexdigest(),
            )
        )
    docs.sort(key=lambda doc: doc.relative)
    return docs


def find(cfg: config.Config, doc_id: str) -> BundledDoc | None:
    """Busca un documento incluido por id de frontmatter, nombre o ruta."""
    wanted = (doc_id or "").strip()
    if not wanted:
        return None
    docs = load(cfg)
    for doc in docs:
        if wanted in doc.aliases:
            return doc
    normalized = wanted.removesuffix(".md").lstrip("./")
    for doc in docs:
        if doc.relative.removesuffix(".md") == normalized:
            return doc
    return None


def _terms(query: str) -> list[str]:
    """Términos normalizados igual que el texto, en orden y sin repetir.

    Un compuesto como `tikz-cd` se separa en `tikz` y `cd` (AND), porque el
    texto también se tokeniza así y de otro modo el prefijo nunca coincidiría.
    """
    words = [
        word
        for token in search.tokens(query)
        for word in _WORD.findall(token)
    ]
    return list(dict.fromkeys(word.casefold() for word in words))


def _words(text: str) -> list[str]:
    return [token.casefold() for token in _WORD.findall(text)]


def _hits(words: list[str], terms: list[str]) -> dict[str, int]:
    counts = dict.fromkeys(terms, 0)
    for word in words:
        for term in terms:
            if word.startswith(term):
                counts[term] += 1
    return counts


def _snippet(text: str, terms: list[str]) -> str:
    flat = " ".join(text.split())
    if not flat:
        return ""
    lower = flat.casefold()
    starts = [pos for term in terms if (pos := lower.find(term)) >= 0]
    if starts:
        start = max(0, min(starts) - 40)
        end = min(len(flat), start + _SNIPPET_WIDTH)
        start = max(0, end - _SNIPPET_WIDTH)
    else:
        start, end = 0, min(len(flat), _SNIPPET_WIDTH)
    piece = flat[start:end]
    if terms:
        alternatives = "|".join(
            re.escape(term) for term in sorted(terms, key=len, reverse=True)
        )
        piece = re.sub(rf"(?iu)\b({alternatives})\w*", r"[\1]", piece)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(flat) else ""
    return f"{prefix}{piece}{suffix}"


def search_bundled(cfg: config.Config, query: str, limit: int = 8) -> list[dict]:
    """Busca en el pack con la misma forma de resultado que el índice FTS5."""
    terms = _terms(query)
    limit = max(1, min(int(limit), 100))
    matches: list[tuple[float, str, int, BundledDoc, Section, int, str]] = []
    for doc in load(cfg):
        for section in doc.sections:
            haystack = f"{section.heading}\n{section.text}"
            counts = _hits(_words(haystack), terms)
            matched = sum(1 for count in counts.values() if count)
            if matched:
                matches.append(
                    (
                        -float(sum(counts.values())),
                        doc.doc_id,
                        section.seq,
                        doc,
                        section,
                        matched,
                        haystack,
                    )
                )
    # AND primero; si nada coincide con todos los términos, se degrada a OR.
    strict = [item for item in matches if item[5] == len(terms)]
    chosen = strict or matches
    chosen.sort(key=lambda item: (item[0], item[1], item[2]))
    rows = []
    for score, doc_id, _seq, doc, section, _matched, haystack in chosen[:limit]:
        rows.append(
            {
                "doc_id": doc_id,
                "title": doc.title,
                "kind": doc.kind,
                "section": section.heading,
                "page": _PAGE,
                "snippet": _snippet(haystack, terms),
                "score": score,
                "source": "bundled",
            }
        )
    return rows


def document(
    cfg: config.Config, doc_id: str, section: str | None = None, limit: int = 50
) -> dict | None:
    """Devuelve el bundle de un documento incluido, como `get` sobre el índice."""
    doc = find(cfg, doc_id)
    if doc is None:
        return None
    chunks = [
        {"seq": item.seq, "section": item.heading, "page": _PAGE, "text": item.text}
        for item in doc.sections
        if not section or section.casefold() in item.heading.casefold()
    ][: max(0, int(limit))]
    return {
        "document": {
            "doc_id": doc.doc_id,
            "title": doc.title,
            "kind": doc.kind,
            "url": f"bundled://{doc.relative}",
            "license": doc.license,
            "version": str(doc.meta.get("version", "") or ""),
            "fetched_at": "",
            "sha256": doc.sha256,
            "path": doc.relative,
            "priority": "",
            "last_verified": doc.last_verified,
        },
        "section": section,
        "chunks": chunks,
        "source": "bundled",
    }


def citation(cfg: config.Config, doc_id: str) -> dict | None:
    """Procedencia de un documento incluido, como `cite` sobre el índice."""
    doc = find(cfg, doc_id)
    if doc is None:
        return None
    return {
        "doc_id": doc.doc_id,
        "title": doc.title,
        "kind": doc.kind,
        "url": f"bundled://{doc.relative}",
        "license": doc.license,
        "version": str(doc.meta.get("version", "") or ""),
        "fetched_at": "",
        "sha256": doc.sha256,
        "sources": doc.sources,
        "last_verified": doc.last_verified,
        "path": doc.relative,
        "source": "bundled",
    }
