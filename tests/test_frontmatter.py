"""Parser del subconjunto YAML del frontmatter."""

from __future__ import annotations

import pytest

from kbstack import frontmatter


def test_scalars_lists_and_body():
    text = (
        "---\n"
        "name: latex-core\n"
        "version: 0.1.0\n"
        "tags: [math, tables]\n"
        "related:\n"
        "  - latex-math\n"
        "  - latex-tables\n"
        "quoted: \"hola: mundo\"\n"
        "---\n"
        "# Cuerpo\n"
    )
    meta, body = frontmatter.split_frontmatter(text)
    assert meta["name"] == "latex-core"
    assert meta["tags"] == ["math", "tables"]
    assert meta["related"] == ["latex-math", "latex-tables"]
    assert meta["quoted"] == "hola: mundo"
    assert body.strip() == "# Cuerpo"


def test_folded_description():
    text = (
        "---\n"
        "description: >\n"
        "  Primera línea\n"
        "  segunda línea.\n"
        "name: x\n"
        "---\n"
        "body\n"
    )
    meta = frontmatter.parse(text)
    assert meta["description"] == "Primera línea segunda línea."
    assert meta["name"] == "x"


def test_literal_block():
    text = "---\nnotes: |\n  línea 1\n  línea 2\n---\n"
    meta = frontmatter.parse(text)
    assert meta["notes"] == "línea 1\nlínea 2"


def test_empty_inline_list():
    meta = frontmatter.parse("---\nsources: []\n---\n")
    assert meta["sources"] == []


def test_no_frontmatter_returns_body():
    meta, body = frontmatter.split_frontmatter("# Solo cuerpo\n")
    assert meta == {}
    assert body == "# Solo cuerpo\n"


def test_unclosed_frontmatter_raises():
    with pytest.raises(frontmatter.FrontmatterError):
        frontmatter.split_frontmatter("---\nname: x\n# sin cierre\n")


def test_parse_block_edge_cases():
    text = (
        "---\n"
        "# comentario\n"
        "\n"
        "  huérfana: x\n"
        "sin-dos-puntos\n"
        "vacia:\n"
        "lista:\n"
        "  - a\n"
        "\n"
        "  - b\n"
        "fin: y\n"
        "pliegue: >\n"
        "  uno\n"
        "\n"
        "  dos\n"
        "---\n"
    )
    meta = frontmatter.parse(text)
    assert meta["vacia"] == ""
    assert meta["lista"] == ["a", "b"]
    assert meta["fin"] == "y"
    assert meta["pliegue"] == "uno\ndos"
