"""Auditoría: manifiesto, presupuestos, procedencia, licencias y enlaces."""

from __future__ import annotations

from kbstack import audit


def _findings(result: dict, check: str) -> list[dict]:
    return [item for item in result["findings"] if item["check"] == check]


def test_audit_clean(cfg):
    result = audit.run(cfg)
    assert result["ok"], result["findings"]
    assert result["errors"] == 0
    assert result["checks"]["manifest"]["actual"] == result["checks"]["manifest"]["listed"] - 1


def test_repo_files_ignores_git_file(cfg):
    """En worktrees y submódulos .git es un archivo, no un directorio."""
    (cfg.root / ".git").write_text("gitdir: /tmp/worktree\n", encoding="utf-8")
    assert ".git" not in audit.repo_files(cfg.root)


def test_manifest_missing_entry(cfg):
    path = cfg.root / "docs" / "public" / "FILE-MANIFEST.md"
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if "`evals/golden.toml`" not in line]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = audit.run(cfg)
    assert not result["ok"]
    assert any("no declarado" in item["message"] for item in _findings(result, "manifest"))


def test_manifest_extra_entry(cfg):
    path = cfg.root / "docs" / "public" / "FILE-MANIFEST.md"
    path.write_text(path.read_text(encoding="utf-8") + "| `no/existe.md` | file |\n", encoding="utf-8")
    result = audit.run(cfg)
    assert any("declarado y ausente" in item["message"] for item in _findings(result, "manifest"))


def test_provenance_unknown_source(cfg):
    path = cfg.root / "references" / "00-fixture.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("sources: [fixture-doc]", "sources: [desconocida]"),
        encoding="utf-8",
    )
    result = audit.run(cfg)
    assert any("desconocida" in item["message"] for item in _findings(result, "provenance"))


def test_reference_without_last_verified(cfg):
    path = cfg.root / "references" / "00-fixture.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("last_verified: 2026-12-10\n", ""),
        encoding="utf-8",
    )
    result = audit.run(cfg)
    assert any("last_verified" in item["message"] for item in _findings(result, "provenance"))


def test_budget_exceeded(cfg):
    path = cfg.root / "references" / "01-huge.md"
    path.write_text(
        "---\nid: huge\nsources: [fixture-doc]\nlast_verified: 2026-12-10\nlicense: CC-BY-4.0\n---\n"
        + ("x" * 30000),
        encoding="utf-8",
    )
    result = audit.run(cfg)
    assert _findings(result, "budgets")


def test_broken_local_link(cfg):
    (cfg.root / "docs" / "README.md").write_text("[roto](no-existe.md)\n", encoding="utf-8")
    result = audit.run(cfg)
    assert any("no-existe.md" in item["message"] for item in _findings(result, "links"))


def test_graph_unknown_dependency(cfg):
    (cfg.root / "MANIFEST.toml").write_text(
        '[pack]\nname = "fixture"\nversion = "0.1.0"\n\n'
        '[skills.latex-fixture]\nrole = "router"\npath = "SKILL.md"\n\n'
        '[skills.otra]\nrole = "spoke"\npath = "skills/latex-fixture/SKILL.md"\nrequires = ["no-existe"]\n',
        encoding="utf-8",
    )
    result = audit.run(cfg)
    assert any("no-existe" in item["message"] for item in _findings(result, "graph"))


def test_skip_manifest(cfg):
    (cfg.root / "docs" / "public" / "FILE-MANIFEST.md").unlink()
    result = audit.run(cfg, skip_manifest=True)
    assert result["checks"]["manifest"] == {"skipped": True}
    assert not _findings(result, "manifest")
