"""La versión del pack se declara una sola vez en VERSION y se propaga."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

import kbstack
from kbstack import frontmatter

REPO_ROOT = Path(__file__).resolve().parents[1]


def read_pack_version() -> str:
    """Versión actual del pack, sin hardcodearla en la suite."""
    return (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()


def skill_version(path: Path) -> str:
    meta = frontmatter.parse(path.read_text(encoding="utf-8"))
    return str(meta.get("version", ""))


def test_pack_version_is_declared_once_and_matches_everywhere():
    expected = read_pack_version()
    assert expected, "VERSION está vacío"

    manifest = tomllib.loads((REPO_ROOT / "MANIFEST.toml").read_text(encoding="utf-8"))
    assert manifest["pack"]["version"] == expected

    assert skill_version(REPO_ROOT / "SKILL.md") == expected

    skills = sorted((REPO_ROOT / "skills").glob("*/SKILL.md"))
    assert skills, "no se encontraron módulos de dominio"
    for path in skills:
        assert skill_version(path) == expected, path

    assert kbstack.__version__ == expected


def test_missing_version_file_fails_loudly(tmp_path: Path):
    with pytest.raises(RuntimeError, match="VERSION"):
        kbstack._read_version(tmp_path / "VERSION")


def test_empty_version_file_fails_loudly(tmp_path: Path):
    version_file = tmp_path / "VERSION"
    version_file.write_text("\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="vacío"):
        kbstack._read_version(version_file)
