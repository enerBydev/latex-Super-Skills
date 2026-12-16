"""Contenido de referencias: ejemplos .bib correctos y verificación PDF/A honesta."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
REFERENCES = REPO_ROOT / "references"
SKILLS = REPO_ROOT / "skills"


def _markdown_files(*directories: Path) -> list[Path]:
    return sorted(path for directory in directories for path in directory.rglob("*.md"))


def test_lamport_bib_entry_is_a_book():
    text = (REFERENCES / "06-bibliografia.md").read_text(encoding="utf-8")
    assert "journal = {Addison-Wesley}" not in text
    assert "10.0000/example" not in text
    entry = re.search(r"@book\{lamport1994,(.*?)\n\}", text, re.S)
    assert entry, "falta la entrada @book{lamport1994"
    fields = entry.group(1)
    assert "publisher = {Addison-Wesley}" in fields
    assert "address" in fields


def test_qpdf_check_only_documented_as_integrity_check():
    offenders = []
    for path in _markdown_files(REFERENCES, SKILLS):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "qpdf --check" not in line:
                continue
            lowered = line.lower()
            if "integridad" not in lowered and "integrity" not in lowered:
                offenders.append(f"{path.relative_to(REPO_ROOT)}:{number}")
    assert not offenders, (
        "qpdf --check solo comprueba integridad del PDF; acláralo en: " + ", ".join(offenders)
    )


def test_pdfa_guidance_uses_verapdf_not_qpdf():
    for path in _markdown_files(REFERENCES, SKILLS):
        text = path.read_text(encoding="utf-8")
        if "qpdf --check" not in text or "PDF/A" not in text:
            continue
        relative = path.relative_to(REPO_ROOT)
        assert "`veraPDF` o `qpdf --check`" not in text, relative
        assert "veraPDF" in text, f"{relative} habla de PDF/A y qpdf sin mencionar veraPDF"
