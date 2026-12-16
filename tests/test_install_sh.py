"""Instalador de agentes: idempotencia y backups."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

ALL_TARGETS = ("claude", "opencode", "codex", "gemini", "cursor", "copilot")
FILE_TARGETS = {
    "codex": Path(".codex") / "AGENTS.md",
    "gemini": Path(".gemini") / "GEMINI.md",
    "cursor": Path(".cursor") / "rules" / "latex-super-skills.mdc",
    "copilot": Path(".github") / "copilot-instructions.md",
}


def _pack_root(dest: Path) -> Path:
    return dest / ".local" / "share" / "latex-super-skills"


def _snapshot(root: Path) -> set[str]:
    return {str(path.relative_to(root)) for path in root.rglob("*")}


def _install(dest: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", str(REPO_ROOT / "scripts" / "install.sh"), *args, "--dest", str(dest)],
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_list_targets(tmp_path):
    proc = _install(tmp_path, "--list")
    assert proc.returncode == 0
    for target in ("claude", "opencode", "codex", "gemini", "cursor", "copilot"):
        assert target in proc.stdout


def test_install_claude_is_idempotent(tmp_path):
    proc = _install(tmp_path, "--target", "claude")
    assert proc.returncode == 0, proc.stderr
    link = tmp_path / ".claude" / "skills" / "latex-super-skills"
    assert link.is_symlink()
    assert link.resolve() == REPO_ROOT.resolve()

    proc = _install(tmp_path, "--target", "claude")
    assert proc.returncode == 0, proc.stderr
    assert "ya apunta" in proc.stdout
    assert len(list((tmp_path / ".claude" / "skills").iterdir())) == 1


def test_install_all_copies_adapters(tmp_path):
    proc = _install(tmp_path, "--target", "all")
    assert proc.returncode == 0, proc.stderr
    assert (tmp_path / ".codex" / "AGENTS.md").is_file()
    assert (tmp_path / ".gemini" / "GEMINI.md").is_file()
    assert (tmp_path / ".cursor" / "rules" / "latex-super-skills.mdc").is_file()
    assert (tmp_path / ".github" / "copilot-instructions.md").is_file()
    assert (tmp_path / ".config" / "opencode" / "skills" / "latex-super-skills").is_symlink()

    proc = _install(tmp_path, "--target", "all")
    assert proc.returncode == 0, proc.stderr
    assert "ya actualizado" in proc.stdout


def test_install_backs_up_conflicts(tmp_path):
    target = tmp_path / ".codex" / "AGENTS.md"
    target.parent.mkdir(parents=True)
    target.write_text("contenido previo\n", encoding="utf-8")
    proc = _install(tmp_path, "--target", "codex")
    assert proc.returncode == 0, proc.stderr
    backups = list((tmp_path / ".codex").glob("AGENTS.md.bak.*"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == "contenido previo\n"
    assert "latex-Super-Skills" in target.read_text(encoding="utf-8")


def test_unknown_target_fails(tmp_path):
    proc = _install(tmp_path, "--target", "vscode")
    assert proc.returncode == 2
    assert "desconocido" in proc.stderr


@pytest.mark.parametrize("target", ALL_TARGETS)
def test_every_target_installs_reachable_pack(tmp_path, target):
    proc = _install(tmp_path, "--target", target)
    assert proc.returncode == 0, proc.stderr
    pack = _pack_root(tmp_path)
    assert pack.is_symlink()
    assert pack.resolve() == REPO_ROOT.resolve()
    assert (pack / "SKILL.md").is_file()


@pytest.mark.parametrize(("target", "rel"), FILE_TARGETS.items())
def test_adapter_files_resolve_skill_root(tmp_path, target, rel):
    proc = _install(tmp_path, "--target", target)
    assert proc.returncode == 0, proc.stderr
    text = (tmp_path / rel).read_text(encoding="utf-8")
    assert "{{SKILL_ROOT}}" not in text
    assert str(_pack_root(tmp_path)) in text
    assert (_pack_root(tmp_path) / "SKILL.md").is_file()


@pytest.mark.parametrize("target", ALL_TARGETS)
def test_second_install_is_idempotent(tmp_path, target):
    first = _install(tmp_path, "--target", target)
    assert first.returncode == 0, first.stderr
    before = _snapshot(tmp_path)
    second = _install(tmp_path, "--target", target)
    assert second.returncode == 0, second.stderr
    assert _snapshot(tmp_path) == before
    assert not list(tmp_path.rglob("*.bak.*"))


def test_workspace_targets_warn_when_dest_is_home(tmp_path):
    env = {**os.environ, "HOME": str(tmp_path)}
    for target in ("cursor", "copilot"):
        proc = subprocess.run(
            [
                "bash",
                str(REPO_ROOT / "scripts" / "install.sh"),
                "--target",
                target,
                "--dest",
                str(tmp_path),
            ],
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
        )
        assert proc.returncode == 0, proc.stderr
        assert "aviso" in proc.stderr
        assert "proyecto" in proc.stderr


def test_workspace_targets_do_not_warn_outside_home(tmp_path):
    for target in ("cursor", "copilot"):
        proc = _install(tmp_path, "--target", target)
        assert proc.returncode == 0, proc.stderr
        assert "aviso" not in proc.stderr
