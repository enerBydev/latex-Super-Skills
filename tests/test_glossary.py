"""Glosario compartido: IDs estables, enlaces, citas y presupuesto."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from kbstack import audit, config

REPO_ROOT = Path(__file__).resolve().parents[1]
GLOSSARY = REPO_ROOT / "references" / "17-glosario.md"
ID_RE = re.compile(r"\btex:(?:pkg|concept|err):[a-z0-9]+(?:-[a-z0-9]+)*\b")
ID_FULL_RE = re.compile(r"tex:(?:pkg|concept|err):[a-z0-9]+(?:-[a-z0-9]+)*")
ROW_RE = re.compile(r"^\|\s*`(tex:(?:pkg|concept|err):[a-z0-9-]+)`\s*\|")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$")


def _text() -> str:
    return GLOSSARY.read_text(encoding="utf-8")


def _rows(text: str) -> list[list[str]]:
    """Filas de tabla que empiezan por un ID del glosario."""
    rows = []
    for line in text.splitlines():
        if ROW_RE.match(line):
            rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


def _defined_ids(text: str) -> list[str]:
    return [cells[0].strip("`") for cells in _rows(text)]


def _slug(heading: str) -> str:
    """Ancla estilo GitHub: minúsculas, sin puntuación y espacios a guiones."""
    value = heading.strip().lower()
    value = re.sub(r"[^\w\s-]", "", value, flags=re.UNICODE)
    return re.sub(r"\s+", "-", value).strip("-")


def _anchors(text: str) -> set[str]:
    return {_slug(match.group(1)) for line in text.splitlines() if (match := HEADING_RE.match(line))}


def test_glossary_ids_are_unique():
    ids = _defined_ids(_text())
    assert ids, "el glosario no define ningún ID"
    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    assert not duplicates


def test_glossary_id_format():
    for identifier in _defined_ids(_text()):
        assert ID_FULL_RE.fullmatch(identifier), identifier


def test_glossary_rows_are_complete():
    rows = _rows(_text())
    assert rows
    for cells in rows:
        assert len(cells) == 4, cells
        identifier, term, definition, owner = cells
        assert term, f"{identifier}: falta el término"
        assert len(definition) >= 20, f"{identifier}: definición demasiado corta"
        links = LINK_RE.findall(owner)
        assert len(links) == 1, f"{identifier}: el dueño debe ser un único enlace"
        target = links[0].split("#", 1)[0]
        assert (GLOSSARY.parent / target).is_file(), f"{identifier}: no existe {target}"


def test_glossary_links_resolve():
    text = _text()
    broken = []
    for target in LINK_RE.findall(text):
        if target.startswith(("http://", "https://", "mailto:", "ftp://")):
            continue
        path_part, _, anchor = target.partition("#")
        if not path_part:
            destination, destination_text = GLOSSARY, text
        else:
            destination = (GLOSSARY.parent / path_part).resolve()
            if not destination.is_file():
                broken.append(target)
                continue
            destination_text = (
                destination.read_text(encoding="utf-8") if destination.suffix == ".md" else ""
            )
        if anchor and anchor not in _anchors(destination_text):
            broken.append(target)
    assert not broken


def test_cited_ids_are_defined():
    defined = set(_defined_ids(_text()))
    offenders = []
    for path in sorted(REPO_ROOT.rglob("*.md")):
        rel = path.relative_to(REPO_ROOT)
        if any(part in audit.EXCLUDED_DIRS for part in rel.parts[:-1]):
            continue
        if any(
            rel.as_posix() == item or rel.as_posix().startswith(item + "/")
            for item in audit.EXCLUDED_RELATIVE
        ):
            continue
        for identifier in ID_RE.findall(path.read_text(encoding="utf-8")):
            if identifier not in defined:
                offenders.append(f"{rel}: {identifier}")
    assert not offenders


def test_glossary_within_budget():
    data = tomllib.loads((REPO_ROOT / "kb.toml").read_text(encoding="utf-8"))
    limit = int(data.get("budgets", {}).get("reference_tokens", 6000))
    assert config.estimate_tokens(_text()) <= limit