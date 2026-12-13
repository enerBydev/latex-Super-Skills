"""Compilación real de snippets LaTeX (gated por disponibilidad de motor)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SNIPPETS = sorted((REPO_ROOT / "evals" / "snippets").glob("*.tex"))
ENGINES = ("pdflatex", "lualatex", "xelatex", "tectonic")


def select_engine(requested: str | None = None) -> str | None:
    """Motor a usar: el pedido por ``LATEX_ENGINE`` o el primero del PATH."""
    candidates = (requested,) if requested else ENGINES
    return next((name for name in candidates if shutil.which(name)), None)


ENGINE = select_engine(os.environ.get("LATEX_ENGINE"))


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
    assert (tmp_path / f"{snippet.stem}.pdf").is_file(), "el motor no generó el PDF"


def test_snippets_exist():
    assert SNIPPETS, "debe haber al menos un snippet compilable en evals/snippets/"


def test_select_engine_honors_request(monkeypatch):
    monkeypatch.setattr(
        shutil, "which", lambda name: f"/bin/{name}" if name == "tectonic" else None
    )
    assert select_engine("tectonic") == "tectonic"


def test_select_engine_falls_back_to_path_order(monkeypatch):
    monkeypatch.setattr(
        shutil, "which", lambda name: f"/bin/{name}" if name == "xelatex" else None
    )
    assert select_engine() == "xelatex"
