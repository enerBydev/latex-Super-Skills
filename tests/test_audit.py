"""Auditoría: manifiesto, presupuestos, procedencia, licencias y enlaces."""

from __future__ import annotations

import shutil

from kbstack import audit


def test_repo_files_ignores_worktree_git_file(tmp_path):
    (tmp_path / ".git").write_text("gitdir: /elsewhere/.git/worktrees/x\n", encoding="utf-8")
    (tmp_path / ".gitmodules").write_text("[submodule]\n", encoding="utf-8")
    (tmp_path / "VERSION").write_text("0.1.0\n", encoding="utf-8")
    assert audit.repo_files(tmp_path) == {".gitmodules", "VERSION"}
def test_repo_files_ignores_git_file(tmp_path):
    (tmp_path / ".git").write_text("gitdir: /tmp/worktree\n", encoding="utf-8")
    (tmp_path / "keep.txt").write_text("x", encoding="utf-8")
    assert audit.repo_files(tmp_path) == {"keep.txt"}


def _findings(result: dict, check: str) -> list[dict]:
    return [item for item in result["findings"] if item["check"] == check]


def test_audit_clean(cfg):
    result = audit.run(cfg)
    assert result["ok"], result["findings"]
    assert result["errors"] == 0
    assert result["checks"]["manifest"]["actual"] == result["checks"]["manifest"]["listed"] - 1


def test_repo_files_ignores_git_pointer(tmp_path):
    (tmp_path / ".git").write_text("gitdir: /ruta/al/worktree\n", encoding="utf-8")
    (tmp_path / "kb.toml").write_text("", encoding="utf-8")
    assert audit.repo_files(tmp_path) == {"kb.toml"}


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


def test_repo_files_ignores_git_file_in_project(cfg):
    (cfg.root / ".git").write_text("gitdir: /tmp/worktree\n", encoding="utf-8")
    assert ".git" not in audit.repo_files(cfg.root)


def test_skip_manifest(cfg):
    (cfg.root / "docs" / "public" / "FILE-MANIFEST.md").unlink()
    result = audit.run(cfg, skip_manifest=True)
    assert result["checks"]["manifest"] == {"skipped": True}
    assert not _findings(result, "manifest")


def test_public_docs_absent_skips_manifest_with_note(cfg):
    shutil.rmtree(cfg.root / "docs" / "public")
    result = audit.run(cfg)
    assert result["ok"], result["findings"]
    assert result["checks"]["manifest"] == {"skipped": True, "reason": "docs/public ausente"}
    notes = _findings(result, "manifest")
    assert len(notes) == 1
    assert notes[0]["severity"] == "warn"
    assert "contexto empaquetado" in notes[0]["message"]


def test_missing_manifest_file(cfg):
    # Contexto repo (hay .git): un submódulo sin inicializar es un error real.
    (cfg.root / ".git").write_text("gitdir: /ruta/al/worktree\n", encoding="utf-8")
    (cfg.root / "docs" / "public" / "FILE-MANIFEST.md").unlink()
    result = audit.run(cfg)
    assert any("FILE-MANIFEST" in item["message"] for item in _findings(result, "manifest"))


def test_packaged_empty_public_docs_skips_manifest(cfg):
    """Árbol distribuido (sin .git, docs/public vacío): avisar y omitir."""
    (cfg.root / "docs" / "public" / "FILE-MANIFEST.md").unlink()
    result = audit.run(cfg)
    assert result["ok"], result["findings"]
    assert result["checks"]["manifest"] == {"skipped": True, "reason": "docs/public vacío"}
    notes = _findings(result, "manifest")
    assert len(notes) == 1
    assert notes[0]["severity"] == "warn"
    assert "contexto empaquetado" in notes[0]["message"]


def test_manifest_toml_missing_warns(cfg):
    (cfg.root / "MANIFEST.toml").unlink()
    result = audit.run(cfg)
    assert any(item["severity"] == "warn" for item in _findings(result, "graph"))


def test_manifest_toml_invalid(cfg):
    (cfg.root / "MANIFEST.toml").write_text("[skills\n", encoding="utf-8")
    result = audit.run(cfg)
    assert any("MANIFEST.toml inválido" in item["message"] for item in _findings(result, "graph"))


def test_skill_file_missing(cfg):
    (cfg.root / "SKILL.md").unlink()
    result = audit.run(cfg)
    assert any("falta SKILL.md" in item["message"] for item in _findings(result, "skills"))


def test_invalid_frontmatter_in_skill_and_reference(cfg):
    (cfg.root / "SKILL.md").write_text("---\nname: x\n", encoding="utf-8")
    (cfg.root / "references" / "00-fixture.md").write_text(
        "---\nsources: [fixture-doc]\n", encoding="utf-8"
    )
    result = audit.run(cfg)
    assert _findings(result, "skills")
    assert _findings(result, "references")


def test_skill_without_name_description_and_over_budget(cfg):
    (cfg.root / "SKILL.md").write_text(
        '---\nname: ""\ndescription: ""\n---\n' + "x" * 7000, encoding="utf-8"
    )
    result = audit.run(cfg)
    messages = [item["message"] for item in _findings(result, "skills")]
    assert any("'name'" in message for message in messages)
    assert any("'description'" in message for message in messages)
    assert any("límite" in item["message"] for item in _findings(result, "budgets"))


def test_reference_without_sources_and_license(cfg):
    (cfg.root / "references" / "00-fixture.md").write_text(
        "---\nid: x\nlast_verified: 2026-01-01\n---\ncuerpo\n", encoding="utf-8"
    )
    result = audit.run(cfg)
    assert any("sin 'sources'" in item["message"] for item in _findings(result, "provenance"))
    assert any("sin 'license'" in item["message"] for item in _findings(result, "licenses"))


def test_pack_budget_exceeded(cfg):
    (cfg.root / "references" / "99-pack.md").write_text(
        "---\nid: pack\nsources: [fixture-doc]\nlast_verified: 2026-01-01\n"
        "license: CC-BY-4.0\n---\n" + "x" * 170000,
        encoding="utf-8",
    )
    result = audit.run(cfg)
    assert any("pack total" in item["message"] for item in _findings(result, "budgets"))


def test_registry_failure_is_reported(cfg):
    (cfg.root / "sources" / "registry.toml").write_text("[[source]\n", encoding="utf-8")
    result = audit.run(cfg)
    assert any(
        item["check"] == "registry" and item["severity"] == "error"
        for item in result["findings"]
    )


def test_registry_license_findings(cfg):
    (cfg.root / "sources" / "registry.toml").write_text(
        '[[source]]\nid = "l"\ntitle = "L"\nkind = "official-doc"\nurl = "https://x"\n'
        'license = " "\n'
        '[[source]]\nid = "b"\ntitle = "B"\nkind = "book"\nurl = "https://x"\n'
        'license = "C"\n',
        encoding="utf-8",
    )
    result = audit.run(cfg)
    assert any("sin licencia" in item["message"] for item in _findings(result, "licenses"))
    assert any("pointer-only" in item["message"] for item in _findings(result, "licenses"))


def test_link_targets_skipped(cfg):
    (cfg.root / "docs" / "README.md").write_text(
        "[web](https://example.com) [mail](mailto:a@b.c) [anchor](#top) "
        "[ruta](README.md#x) [template]({x}) [tag](<x>) [query](?x)\n",
        encoding="utf-8",
    )
    result = audit.run(cfg)
    assert not _findings(result, "links")


def test_reference_sources_as_string(cfg):
    path = cfg.root / "references" / "00-fixture.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "sources: [fixture-doc]", "sources: fixture-doc"
        ),
        encoding="utf-8",
    )
    result = audit.run(cfg)
    assert not _findings(result, "provenance")


def test_repo_files_excludes_generated_and_submodules(cfg):
    (cfg.root / "reports").mkdir()
    (cfg.root / "reports" / "x.json").write_text("{}", encoding="utf-8")
    (cfg.root / "corpus" / "raw" / "extra.bin").write_bytes(b"x")
    (cfg.root / "inbox" / "nota.md").write_text("x", encoding="utf-8")
    (cfg.root / "tools").mkdir()
    (cfg.root / "tools" / "cache.pyc").write_bytes(b"x")
    files = audit.repo_files(cfg.root)
    assert "reports/x.json" not in files
    assert "corpus/raw/extra.bin" not in files
    assert "inbox/nota.md" not in files
    assert "tools/cache.pyc" not in files
    assert "docs/public/FILE-MANIFEST.md" not in files


def test_parse_manifest_missing_file(tmp_path):
    assert audit.parse_manifest(tmp_path / "nope.md") == set()


def test_repo_files_excludes_vcs_metadata_file(cfg):
    (cfg.root / ".git").write_text("gitdir: elsewhere", encoding="utf-8")
    assert ".git" not in audit.repo_files(cfg.root)

def test_repo_files_excludes_generated_artifacts(cfg):
    """Artefactos locales (.coverage, coverage.xml) no son archivos versionables."""
    (cfg.root / ".coverage").write_text("", encoding="utf-8")
    (cfg.root / "coverage.xml").write_text("", encoding="utf-8")
    files = audit.repo_files(cfg.root)
    assert ".coverage" not in files
    assert "coverage.xml" not in files
    assert "kb.toml" in files


def test_repo_files_prefers_git_ls_files(tmp_path, monkeypatch):
    (tmp_path / ".git").write_text("gitdir: x\n", encoding="utf-8")

    class Proc:
        returncode = 0
        stdout = "a.txt\0b/c.txt\0"

    monkeypatch.setattr(audit.subprocess, "run", lambda *args, **kwargs: Proc())

    assert audit.repo_files(tmp_path) == {"a.txt", "b/c.txt"}


def test_repo_files_falls_back_when_git_fails(tmp_path, monkeypatch):
    (tmp_path / ".git").write_text("gitdir: x\n", encoding="utf-8")
    (tmp_path / "keep.txt").write_text("x", encoding="utf-8")

    class Proc:
        returncode = 1
        stdout = ""

    monkeypatch.setattr(audit.subprocess, "run", lambda *args, **kwargs: Proc())

    assert audit.repo_files(tmp_path) == {"keep.txt"}


def test_repo_files_excludes_nested_generated_dirs(tmp_path):
    cache = tmp_path / "tools" / "__pycache__"
    cache.mkdir(parents=True)
    (cache / "x.pyc").write_bytes(b"x")
    (tmp_path / "tools" / "keep.py").write_text("x", encoding="utf-8")

    assert audit.repo_files(tmp_path) == {"tools/keep.py"}
