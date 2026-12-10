"""Compilación real de snippets LaTeX (gated por disponibilidad de motor)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SNIPPETS = sorted((REPO_ROOT / "evals" / "snippets").glob("*.tex"))
ENGINE = next(
    (name for name in ("pdflatex", "lualatex", "xelatex", "tectonic") if shutil.which(name)),
    None,
)


@pytest.mark.compile
@pytest.mark.skipif(ENGINE is None, reason="sin motor TeX instalado")
@pytest.mark.parametrize("snippet", SNIPPETS, ids=lambda path: path.name)
def test_snippet_compiles(snippet: Path, tmp_path: Path):
    if ENGINE == "tectonic":
        command = [ENGINE, "--outdir", str(tmp_path), str(snippet)]
    else:
        command = [
            ENGINE,
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-output-directory={tmp_path}",
            str(snippet),
        ]
    proc = subprocess.run(command, capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-1000:]


def test_snippets_exist():
    assert SNIPPETS, "debe haber al menos un snippet compilable en evals/snippets/"
