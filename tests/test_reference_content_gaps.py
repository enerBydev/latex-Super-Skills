"""Contenido de referencias: brechas observadas en el test de campo F-07."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
REFERENCES = REPO_ROOT / "references"
LATEX_BLOCK = re.compile(r"```latex\n(.*?)```", re.S)


def _read(name: str) -> str:
    return (REFERENCES / name).read_text(encoding="utf-8")


def _latex_blocks(text: str) -> list[str]:
    return LATEX_BLOCK.findall(text)


def test_depuracion_documents_koma_babel_section_dot():
    text = _read("09-depuracion.md")
    assert "numbers=noenddot" in text
    assert re.search(r"\\usepackage\[[^\]]*es-nosectiondot[^\]]*\]\{babel\}", text), (
        "falta el arreglo \\usepackage[spanish,es-nosectiondot]{babel}"
    )
    blocks = [block for block in _latex_blocks(text) if "scrbook" in block and "babel" in block]
    assert blocks, "falta un ejemplo scrbook + babel"
    assert any("\\begin{document}" in block and "\\end{document}" in block for block in blocks)


def test_bibliografia_warns_about_fabricated_citation_commands():
    text = _read("06-bibliografia.md")
    assert "\\textparencite" in text
    assert re.search(r"no existe", text, re.I)
    assert "Undefined control sequence" in text
    for command in ("cite", "parencite", "textcite", "footcite", "autocite", "nocite"):
        assert re.search(rf"\\{command}(?![a-zA-Z])", text), f"no se lista \\{command}"
    assert "texdoc biblatex" in text, "falta la regla de verificar en el manual"
