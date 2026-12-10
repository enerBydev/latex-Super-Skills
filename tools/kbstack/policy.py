"""Políticas de ramas y títulos de PR: lógica pura, testeable y sin dependencias."""

from __future__ import annotations

import re

WORK_BRANCH = re.compile(
    r"^(feature|fix|docs|style|refactor|perf|test|build|ci|chore|experiment)"
    r"/[a-z0-9]+(?:[-/][a-z0-9]+)*$"
)
RELEASE_BRANCH = re.compile(r"^release/\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
STAGING_BRANCH = re.compile(r"^staging/\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
CONVENTIONAL = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[a-z0-9._/-]+)\))?(?P<breaking>!)?: (?P<subject>\S.*)$"
)
TYPES = frozenset(
    {"feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert"}
)


def validate_branch_policy(base: str, head: str) -> list[str]:
    """Valida la topología de un PR según GitFlow.

    main      <- release/*, hotfix/*, release-please/*, dependabot/*
    staging   <- release/*, hotfix/*, develop   (QA temporal)
    develop   <- ramas de trabajo, dependabot/*, sync/main-to-develop-*
    release/* <- ramas de estabilización
    """
    if not base or not head:
        return ["BASE_REF y HEAD_REF son obligatorios"]
    errors: list[str] = []
    if base == "main":
        allowed = (
            bool(RELEASE_BRANCH.match(head))
            or head.startswith("hotfix/")
            or head.startswith("release-please--")
            or head.startswith("dependabot/")
        )
        if not allowed:
            errors.append(
                "main solo acepta release/X.Y.Z, hotfix/*, Release Please o Dependabot"
            )
    elif base == "develop":
        allowed = (
            bool(WORK_BRANCH.match(head))
            or head.startswith("dependabot/")
            or head.startswith("sync/main-to-develop-")
        )
        if not allowed:
            errors.append(
                "develop solo acepta ramas de trabajo convencionales, "
                "Dependabot o sync/main-to-develop-*"
            )
    elif base == "staging":
        allowed = (
            bool(RELEASE_BRANCH.match(head))
            or bool(STAGING_BRANCH.match(head))
            or head.startswith("hotfix/")
            or head == "develop"
        )
        if not allowed:
            errors.append(
                "staging solo acepta release/X.Y.Z, staging/X.Y.Z, hotfix/* o develop"
            )
    elif RELEASE_BRANCH.match(base):
        if not WORK_BRANCH.match(head):
            errors.append("las ramas release/* solo aceptan ramas de estabilización")
    else:
        errors.append(f"rama base no soportada: {base}")
    return errors


def validate_conventional_title(title: str) -> list[str]:
    """Valida un título Conventional Commits usado como título de PR."""
    if not title:
        return ["el título del PR está vacío"]
    errors: list[str] = []
    if title != title.strip():
        errors.append("el título no debe tener espacios al inicio o al final")
    if len(title) > 100:
        errors.append(f"el título tiene {len(title)} caracteres; máximo 100")
    if title.endswith("."):
        errors.append("el título no debe terminar en punto")
    match = CONVENTIONAL.match(title)
    if not match:
        return errors + [
            "formato esperado: <tipo>[(scope)][!]: <descripción> "
            "(p. ej. 'fix(tables): correct S column alignment')"
        ]
    if match.group("type") not in TYPES:
        errors.append(
            f"tipo desconocido {match.group('type')!r}; usa uno de: {', '.join(sorted(TYPES))}"
        )
    if not match.group("subject").strip():
        errors.append("la descripción no puede estar vacía")
    return errors
