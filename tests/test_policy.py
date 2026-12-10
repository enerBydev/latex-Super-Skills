"""Políticas de ramas y títulos de PR."""

from __future__ import annotations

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
