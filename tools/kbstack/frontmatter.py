"""Parser mínimo del subconjunto YAML usado en el frontmatter de skills.

Solo soporta lo que el proyecto escribe: escalares, listas en línea,
listas en bloque y bloques plegados (>) o literales (|). No pretende ser YAML
completo; los datos de máquina del proyecto viven en TOML.
"""

from __future__ import annotations

import re


class FrontmatterError(ValueError):
    """Frontmatter mal formado."""


def split_frontmatter(text: str) -> tuple[dict, str]:
    """Separa el bloque --- ... --- del cuerpo. Sin frontmatter devuelve ({}, text)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise FrontmatterError("frontmatter sin cierre '---'")
    return parse_block(lines[1:end]), "\n".join(lines[end + 1 :])


def parse(text: str) -> dict:
    """Parsea el frontmatter de un documento completo."""
    return split_frontmatter(text)[0]


def parse_block(lines: list[str]) -> dict:
    data: dict = {}
    index = 0
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            index += 1
            continue
        if raw.startswith((" ", "\t")):
            index += 1  # línea huérfana: se ignora
            continue
        key, sep, rest = raw.partition(":")
        if not sep:
            index += 1
            continue
        key = key.strip()
        rest = rest.strip()
        if rest in (">", "|"):
            index += 1
            block: list[str] = []
            while index < len(lines) and (
                lines[index].startswith((" ", "\t")) or not lines[index].strip()
            ):
                block.append(lines[index].strip())
                index += 1
            data[key] = _fold(block) if rest == ">" else "\n".join(block).strip("\n")
            continue
        if not rest:
            items: list[str] = []
            lookahead = index + 1
            while lookahead < len(lines):
                candidate = lines[lookahead].strip()
                if candidate.startswith("- "):
                    items.append(_scalar(candidate[2:]))
                    lookahead += 1
                elif not candidate:
                    lookahead += 1
                else:
                    break
            if items:
                data[key] = items
                index = lookahead
            else:
                data[key] = ""
                index += 1
            continue
        if rest.startswith("[") and rest.endswith("]"):
            inner = rest[1:-1].strip()
            data[key] = [_scalar(item) for item in inner.split(",")] if inner else []
        else:
            data[key] = _scalar(rest)
        index += 1
    return data


def _scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def _fold(lines: list[str]) -> str:
    """Pliegue simple: líneas contiguas se unen con espacio; vacías crean salto."""
    out = ""
    for line in lines:
        if not line:
            out += "\n"
        else:
            if out and not out.endswith(("\n", " ")):
                out += " "
            out += line
    return out.strip()


_LINK_RE = re.compile(r"^[a-z]+://", re.IGNORECASE)
