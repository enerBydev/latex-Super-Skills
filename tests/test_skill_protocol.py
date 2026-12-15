"""Protocolo de carga: router único y módulos de dominio leídos como archivos.

Estas pruebas fijan el comportamiento acordado tras el field test: el agente
registra una sola skill (`latex-super-skills`) y obtiene los módulos de dominio
leyendo `skills/<nombre>/SKILL.md`, nunca invocándolos como skills.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from kbstack import config

REPO_ROOT = Path(__file__).resolve().parents[1]
ROUTER = REPO_ROOT / "SKILL.md"

ADAPTERS = [
    "adapters/AGENTS.md",
    "adapters/CLAUDE.md",
    "adapters/GEMINI.md",
    "adapters/opencode/AGENTS.md",
    "adapters/copilot/copilot-instructions.md",
    "adapters/cursor/latex-super-skills.mdc",
]

DOMAIN_MODULES = {path.parent.name for path in (REPO_ROOT / "skills").glob("*/SKILL.md")}

# Un párrafo que nombra un módulo de dominio y además habla de cargarlo como
# skill debe ser una prohibición explícita; si no, el adaptador está mal.
DOMAIN_REFERENCE = re.compile(
    r"(?i)(latex-(?:core|math|tables|bib|graphics|debug|beamer|thesis|paper)\b"
    r"|skills? de dominio|m[oó]dulos? de dominio)"
)
SKILL_LOADING = re.compile(
    r"(?i)(herramienta de skills|skill tool"
    r"|(?:carg\w*|invoc\w*|load\w*|invoke\w*)\s+(?:la\s+|las\s+|the\s+)?"
    r"(?:skill|skills|herramienta))"
)
NEGATION = re.compile(r"(?i)\b(no|nunca|never|not|do not|don't)\b")


def _router_text() -> str:
    return ROUTER.read_text(encoding="utf-8")


def _routing_table(text: str) -> str:
    _, _, rest = text.partition("## Tabla de ruteo")
    table, _, _ = rest.partition("## ")
    return table


def _router_domain_names(text: str) -> set[str]:
    return set(re.findall(r"`(latex-[a-z]+)`", _routing_table(text)))


def _paragraphs(text: str) -> list[str]:
    return [block for block in re.split(r"\n\s*\n", text) if block.strip()]


def test_router_declares_single_registered_skill():
    text = _router_text()
    assert re.search(
        r"(?is)(solo|only).{0,80}latex-super-skills.{0,120}(registrad|instalad|registered|installed)",
        text,
    ), "el router debe declarar que latex-super-skills es la única skill registrada"
    assert "latex-thesis" in text or "latex-core" in text


def test_router_loads_domain_modules_as_files():
    text = _router_text()
    assert "skills/<nombre>/SKILL.md" in text
    assert re.search(r"(?i)herramienta de (lectura de )?archivos", text)
    assert re.search(r"(?i)(no|nunca).{0,80}herramienta de skills", text, re.S), (
        "el router debe prohibir invocar los módulos con la herramienta de skills"
    )


def test_router_cli_precedes_whole_reference_reads():
    text = _router_text()
    assert re.search(r"tools/kb\.py\s+(?:search|get|cite)", text)
    assert re.search(r"(?i)antes\W{0,4}de\s+leer", text)
    assert "references/INDEX.md" in text
    assert re.search(r"(?i)no\s+al\s+proyecto\s+del\s+usuario", text), (
        "debe aclarar que tools/ y references/ cuelgan de la raíz de la skill"
    )


def test_router_stays_within_budget():
    budgets = tomllib.loads((REPO_ROOT / "kb.toml").read_text(encoding="utf-8"))["budgets"]
    assert config.estimate_tokens(_router_text()) <= int(budgets["skill_tokens"])


def test_router_table_matches_disk_modules():
    names = _router_domain_names(_router_text())
    assert names == DOMAIN_MODULES, f"tabla del router {sorted(names)} != disco {sorted(DOMAIN_MODULES)}"
    for name in names:
        assert (REPO_ROOT / "skills" / name / "SKILL.md").is_file()


@pytest.mark.parametrize("relative", ADAPTERS)
def test_adapter_points_to_router_and_domain_files(relative):
    text = (REPO_ROOT / relative).read_text(encoding="utf-8")
    assert "SKILL.md" in text, f"{relative} no apunta al router"
    assert "skills/" in text, f"{relative} no indica dónde están los módulos"
    assert re.search(r"skills/[^/\s]+/SKILL\.md", text), (
        f"{relative} debe nombrar skills/<nombre>/SKILL.md"
    )


@pytest.mark.parametrize("relative", ADAPTERS)
def test_adapter_does_not_load_domain_modules_as_skills(relative):
    text = (REPO_ROOT / relative).read_text(encoding="utf-8")
    for block in _paragraphs(text):
        if DOMAIN_REFERENCE.search(block) and SKILL_LOADING.search(block):
            assert NEGATION.search(block), (
                f"{relative} parece indicar cargar un módulo de dominio como skill "
                f"sin prohibirlo: {block[:200]!r}"
            )


def test_manifest_graph_matches_disk_modules():
    manifest = tomllib.loads((REPO_ROOT / "MANIFEST.toml").read_text(encoding="utf-8"))
    skills = manifest["skills"]

    for name, meta in skills.items():
        assert (REPO_ROOT / meta["path"]).is_file(), f"{name}: no existe {meta['path']}"
        for dependency in meta.get("requires", []) + meta.get("related", []):
            assert dependency in skills, f"{name}: dependencia desconocida {dependency}"

    router = skills["latex-super-skills"]
    assert router["role"] == "router"
    assert router["path"] == "SKILL.md"

    spokes = {name for name, meta in skills.items() if meta.get("role") == "spoke"}
    assert spokes == DOMAIN_MODULES
    assert set(router.get("related", [])) == spokes
    for name in spokes:
        assert skills[name]["path"] == f"skills/{name}/SKILL.md"
        assert "latex-super-skills" in skills[name].get("requires", [])


def test_installer_registers_only_the_router():
    """La causa raíz: el instalador solo registra latex-super-skills."""
    text = (REPO_ROOT / "scripts" / "install.sh").read_text(encoding="utf-8")
    assert 'SKILL_NAME="latex-super-skills"' in text
    links = re.findall(r'install_link\s+\w+\s+"([^"]+)"', text)
    assert links == [".claude/skills/$SKILL_NAME", ".config/opencode/skills/$SKILL_NAME"]
    for name in DOMAIN_MODULES:
        assert f"skills/{name}" not in text, f"el instalador registra el módulo {name} como skill"
