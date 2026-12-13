"""Políticas de ramas, títulos de PR y pins de GitHub Actions."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from kbstack.policy import validate_branch_policy, validate_conventional_title


@pytest.mark.parametrize(
    ("base", "head"),
    [
        ("develop", "feature/kb-search"),
        ("develop", "fix/fts-query"),
        ("develop", "docs/branching"),
        ("develop", "ci/policy-workflow"),
        ("develop", "dependabot/github_actions/actions/checkout-7"),
        ("develop", "sync/main-to-develop-v0-1-0"),
        ("staging", "release/0.2.0"),
        ("staging", "develop"),
        ("staging", "hotfix/critical"),
        ("release/0.2.0", "fix/stabilize"),
        ("main", "release/0.2.0"),
        ("main", "hotfix/security"),
        ("main", "dependabot/github_actions/actions/checkout-7"),
    ],
)
def test_branch_policy_accepts(base, head):
    assert validate_branch_policy(base, head) == []


@pytest.mark.parametrize(
    ("base", "head"),
    [
        ("main", "feature/wrong"),
        ("main", "develop"),
        ("develop", "release/0.2.0"),
        ("develop", "random-branch"),
        ("staging", "feature/wrong"),
        ("release/0.2.0", "develop"),
        ("unknown", "feature/x"),
        ("", "feature/x"),
        ("develop", ""),
    ],
)
def test_branch_policy_rejects(base, head):
    assert validate_branch_policy(base, head)


@pytest.mark.parametrize(
    "title",
    [
        "feat: add MCP resources",
        "fix(kb): correct S column alignment",
        "ci!: drop Node 20 actions",
        "docs: branch policy",
        "chore(deps): bump checkout",
        "revert: undo bad index",
    ],
)
def test_conventional_title_accepts(title):
    assert validate_conventional_title(title) == []


@pytest.mark.parametrize(
    "title",
    [
        "",
        "add MCP resources",
        "Feat: uppercase type",
        "feature: unknown type",
        "feat missing colon",
        "feat: ",
        "feat: termina en punto.",
        "  feat: leading space",
        "feat: " + "x" * 120,
    ],
)
def test_conventional_title_rejects(title):
    assert validate_conventional_title(title)


USES_LINE = re.compile(r"^(?:-\s*)?uses:\s*(\S+)(?:\s+#\s*(v\d\S*))?$")
PINNED_ACTION = re.compile(r"[\w.-]+/[\w.-]+(?:/[\w.-]+)*@[0-9a-f]{40}")


def test_workflow_actions_are_sha_pinned_with_version_comment():
    """Toda Action externa va fijada por SHA y con comentario de versión."""
    workflows = Path(__file__).resolve().parents[1] / ".github" / "workflows"
    problems: list[str] = []
    for path in sorted(workflows.glob("*.yml")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            match = USES_LINE.match(line.strip())
            if not match:
                continue
            target, comment = match.groups()
            if target.startswith(("./", "docker://")):
                continue
            if not PINNED_ACTION.fullmatch(target):
                problems.append(f"{path.name}:{number}: {target} sin pin SHA")
            elif not comment:
                problems.append(f"{path.name}:{number}: {target} sin comentario de versión")
    assert not problems, "\n".join(problems)
