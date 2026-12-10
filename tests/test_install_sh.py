"""Instalador de agentes: idempotencia y backups."""

from __future__ import annotations

import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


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
