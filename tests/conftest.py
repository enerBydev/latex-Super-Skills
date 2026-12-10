"""Fixtures compartidas: proyecto LaTeX mínimo, aislado y sin red."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from kbstack import config, index

REPO_ROOT = Path(__file__).resolve().parents[1]

KB_TOML = """
[paths]
corpus = "corpus"
index = "index/kb.sqlite"
reports = "reports"
inbox = "inbox"

[budgets]
skill_tokens = 1500
reference_tokens = 6000
pack_tokens = 40000

[eval]
k = 5
min_recall = 0.7

[sync]
timeout_seconds = 5
user_agent = "latex-Super-Skills-tests"
max_bytes = 1048576
"""

REGISTRY = """
[[source]]
id = "fixture-doc"
title = "Fixture manual"
kind = "official-doc"
url = "https://example.invalid/fixture"
license = "CC-BY-4.0"
priority = "P0"
update = "monthly"
fetch = "manual"
tags = ["fixture"]

[[source]]
id = "fixture-book"
title = "Fixture book"
kind = "book"
url = "https://example.invalid/book"
license = "Copyright (fixture)"
priority = "P1"
update = "manual"
fetch = "manual"
packaging = "pointer-only"
tags = ["book"]

[[source]]
id = "fixture-local"
title = "Fixture local docs"
kind = "local"
url = "texmf://fixture"
license = "Varía por paquete"
priority = "P1"
update = "manual"
fetch = "local"
local_glob = "*.txt"
tags = ["local"]
"""

SKILL_ROUTER = """---
name: latex-fixture
description: Fixture router for tests. Usa cuando el test necesite un router.
version: 0.1.0
requires: []
related: [latex-fixture-domain]
sources: [fixture-doc]
---

# Fixture router

Lee `skills/latex-fixture/SKILL.md` y `references/INDEX.md`.
"""

DOMAIN_SKILL = """---
name: latex-fixture-domain
description: Fixture domain skill for tests.
requires: [latex-fixture]
related: []
sources: [fixture-doc]
---

# Fixture domain

Contenido de dominio de prueba.
"""

REFERENCE = """---
id: ref-00-fixture
title: Referencia de prueba
sources: [fixture-doc]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# Referencia de prueba

Usa `tabularray` o `booktabs` para tablas, y `amsmath` para matemáticas.
"""

MANIFEST_TOML = """
[pack]
name = "latex-fixture"
version = "0.1.0"

[skills.latex-fixture]
role = "router"
path = "SKILL.md"
provides = ["fixture-kb"]

[skills.latex-fixture-domain]
role = "spoke"
path = "skills/latex-fixture/SKILL.md"
requires = ["latex-fixture"]
related = []
"""

GOLDEN = """[[case]]
id = "tables"
question = "tabularray booktabs"
expected = ["fixture-doc"]

[[case]]
id = "math"
question = "amsmath align"
expected = ["fixture-doc"]
"""

MANIFEST_FILES = [
    "VERSION",
    "kb.toml",
    "SKILL.md",
    "MANIFEST.toml",
    "sources/registry.toml",
    "sources/sources.lock.json",
    "skills/latex-fixture/SKILL.md",
    "references/INDEX.md",
    "references/00-fixture.md",
    "docs/README.md",
    "docs/public",
    "evals/golden.toml",
    "inbox/.gitkeep",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def manifest_text(entries: list[str]) -> str:
    rows = "\n".join(
        f"| `{entry}` | {'dir' if entry == 'docs/public' else 'file'} |" for entry in entries
    )
    return f"# FILE-MANIFEST\n\n| Ruta | Tipo |\n|---|---|\n{rows}\n"


@pytest.fixture
def project(tmp_path, monkeypatch) -> Path:
    """Repo temporal con registry, lock, corpus, skill y manifiesto válidos."""
    root = tmp_path / "repo"
    write(root / "kb.toml", KB_TOML)
    write(root / "VERSION", "0.1.0\n")
    write(root / "sources" / "registry.toml", REGISTRY)

    raw = root / "corpus" / "raw" / "fixture-doc"
    write(
        raw / "manual.txt",
        "1 Introduction\n\nLaTeX tables can be built with tabularray or booktabs.\n\n"
        "2 Math\n\nUse amsmath for align environments and \\\\frac for fractions.\n",
    )

    local_docs = tmp_path / "localdocs"
    write(local_docs / "guide.txt", "# Guide\n\nThe \\\\usepackage command loads packages.\n")

    lock = {
        "lockfile_version": 1,
        "generated_at": now_iso(),
        "sources": {
            "fixture-doc": {
                "status": "fetched",
                "path": "corpus/raw/fixture-doc/manual.txt",
                "url": "https://example.invalid/fixture",
                "fetched_at": now_iso(),
                "sha256": "",
            },
            "fixture-local": {
                "origin": "local",
                "root": str(local_docs),
                "files": 1,
                "manifest_sha": "fixture",
                "fetched_at": now_iso(),
                "status": "local",
                "limit": 10,
            },
        },
    }
    write(root / "sources" / "sources.lock.json", json.dumps(lock, indent=2))

    write(root / "SKILL.md", SKILL_ROUTER)
    write(root / "skills" / "latex-fixture" / "SKILL.md", DOMAIN_SKILL)
    write(root / "references" / "INDEX.md", "# Índice de referencias\n\n- [00](00-fixture.md)\n")
    write(root / "references" / "00-fixture.md", REFERENCE)
    write(root / "MANIFEST.toml", MANIFEST_TOML)
    write(root / "docs" / "README.md", "# Documentación\n\nPública e interna.\n")
    write(root / "docs" / "public" / "FILE-MANIFEST.md", manifest_text(MANIFEST_FILES))
    write(root / "evals" / "golden.toml", GOLDEN)
    write(root / "inbox" / ".gitkeep", "")

    monkeypatch.setenv("LATEXKB_ROOT", str(root))
    return root


@pytest.fixture
def cfg(project: Path) -> config.Config:
    return config.load()


@pytest.fixture
def indexed(cfg: config.Config) -> dict:
    counts = index.build_index(cfg)
    assert not counts["errors"], counts["errors"]
    return counts


@pytest.fixture
def conn(cfg: config.Config, indexed):
    from kbstack import store

    connection = store.connect_readonly(cfg)
    assert connection is not None
    yield connection
    connection.close()


@pytest.fixture
def cli():
    """Ejecuta el CLI real como subproceso con el proyecto temporal como raíz."""

    def run(root: Path, *args: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "LATEXKB_ROOT": str(root)}
        return subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "kb.py"), *args],
            cwd=root,
            capture_output=True,
            text=True,
            env=env,
            timeout=180,
        )

    return run
