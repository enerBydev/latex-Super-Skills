"""Compila los ejemplos `tblr` documentados (gated por motor TeX)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS = (
    REPO_ROOT / "skills" / "latex-tables" / "SKILL.md",
    REPO_ROOT / "references" / "05-tablas.md",
)
ENGINES = ("pdflatex", "lualatex", "xelatex", "tectonic")
FENCE = re.compile(r"```latex\n(.*?)```", re.DOTALL)
PREAMBLE = ("\\usepackage", "\\UseTblrLibrary")


def select_engine(requested: str | None = None) -> str | None:
    """Motor a usar: el pedido por `LATEX_ENGINE` o el primero del PATH."""
    candidates = (requested,) if requested else ENGINES
    return next((name for name in candidates if shutil.which(name)), None)


ENGINE = select_engine(os.environ.get("LATEX_ENGINE"))


def tblr_examples() -> list[tuple[str, str]]:
    """Bloques `latex` de los documentos que contienen una tabla `tblr`."""
    examples = []
    for doc in DOCS:
        text = doc.read_text(encoding="utf-8")
        for block in FENCE.findall(text):
            if "\\begin{tblr}" in block:
                examples.append((doc.name, block))
    return examples


EXAMPLES = tblr_examples()


def build_document(block: str) -> str:
    """Envuelve el fragmento en un documento, moviendo paquetes al preámbulo."""
    preamble, body = [], []
    for line in block.splitlines():
        if line.lstrip().startswith(PREAMBLE):
            preamble.append(line)
        else:
            body.append(line)
    return "\n".join(
        [
            "\\documentclass{article}",
            *preamble,
            "\\begin{document}",
            *body,
            "\\end{document}",
            "",
        ]
    )


def test_both_docs_ship_a_tblr_example():
    names = [name for name, _ in EXAMPLES]
    assert names.count("SKILL.md") == 1
    assert names.count("05-tablas.md") == 1


@pytest.mark.compile
@pytest.mark.skipif(ENGINE is None, reason="sin motor TeX instalado")
@pytest.mark.parametrize(("doc", "block"), EXAMPLES, ids=[name for name, _ in EXAMPLES])
def test_documented_tblr_example_compiles(doc: str, block: str, tmp_path: Path):
    source = tmp_path / "example.tex"
    source.write_text(build_document(block), encoding="utf-8")
    if ENGINE == "tectonic":
        command = [ENGINE, "--outdir", str(tmp_path), str(source)]
    else:
        command = [
            ENGINE,
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-output-directory={tmp_path}",
            str(source),
        ]
    proc = subprocess.run(command, capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-1000:]
    assert (tmp_path / "example.pdf").is_file(), "el motor no generó el PDF"