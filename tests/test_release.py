"""Empaquetado reproducible: tarball, manifiesto, SHA256 y consumidor limpio."""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from kbstack import config, release

REPO_ROOT = Path(__file__).resolve().parents[1]


def _embedded_manifest(tarball: Path) -> dict:
    with tarfile.open(tarball, "r:gz") as tar:
        name = next(name for name in tar.getnames() if name.endswith("/" + release.MANIFEST_NAME))
        return json.loads(tar.extractfile(name).read())


def _rewrite(tarball: Path, suffix: str, payload: bytes) -> Path:
    out = tarball.with_name("tampered.tar.gz")
    with tarfile.open(tarball, "r:gz") as src, tarfile.open(out, "w:gz") as dst:
        for member in src.getmembers():
            data = src.extractfile(member).read() if member.isfile() else None
            if member.name.endswith(suffix):
                data = payload
                member.size = len(payload)
            dst.addfile(member, io.BytesIO(data) if data is not None else None)
    return out


def test_build_is_byte_reproducible(cfg, tmp_path):
    first = release.build(cfg, tmp_path)
    first_bytes = first.path.read_bytes()
    second = release.build(cfg, tmp_path)
    assert first.sha256 == second.sha256
    assert first.path.read_bytes() == first_bytes
    assert hashlib.sha256(first_bytes).hexdigest() == first.sha256


def test_tarball_layout_excludes_generated_and_submodules(cfg, tmp_path):
    package = release.build(cfg, tmp_path)
    with tarfile.open(package.path, "r:gz") as tar:
        names = tar.getnames()
    prefix = f"latex-fixture-0.1.0"
    assert f"{prefix}/SKILL.md" in names
    assert f"{prefix}/{release.MANIFEST_NAME}" in names
    assert all(name.startswith(prefix + "/") for name in names)
    assert not any("/corpus/" in name for name in names)
    assert not any("/docs/public" in name for name in names)
    assert not any("/.git/" in name for name in names)


def test_manifest_matches_members_and_metadata(cfg, tmp_path):
    package = release.build(cfg, tmp_path)
    manifest = _embedded_manifest(package.path)
    assert manifest["name"] == "latex-fixture"
    assert manifest["version"] == "0.1.0"
    assert manifest["epoch"] == 0
    files = {item["path"]: item for item in manifest["files"]}
    assert "SKILL.md" in files
    with tarfile.open(package.path, "r:gz") as tar:
        for member in tar.getmembers():
            assert member.mtime == 0
            assert member.uid == member.gid == 0
            assert member.uname == member.gname == ""
            if member.name.endswith("/" + release.MANIFEST_NAME):
                continue
            rel = member.name.split("/", 1)[1]
            data = tar.extractfile(member).read()
            assert files[rel]["size"] == len(data)
            assert files[rel]["sha256"] == hashlib.sha256(data).hexdigest()


def test_checksum_file_is_sha256sum_compatible(cfg, tmp_path):
    package = release.build(cfg, tmp_path)
    digest, name = package.checksum_path.read_text(encoding="utf-8").split()
    assert name == package.path.name
    assert digest == hashlib.sha256(package.path.read_bytes()).hexdigest()


def test_verify_ok_and_extract_in_consumer_dir(cfg, tmp_path):
    package = release.build(cfg, tmp_path)
    dest = tmp_path / "consumer"
    result = release.verify(package.path, dest=dest)
    assert result["ok"], result["errors"]
    assert result["checksum_ok"] is True
    assert (dest / "latex-fixture-0.1.0" / "SKILL.md").is_file()


def test_verify_detects_tampered_member(cfg, tmp_path):
    package = release.build(cfg, tmp_path)
    tampered = _rewrite(package.path, "/SKILL.md", b"contenido alterado\n")
    result = release.verify(tampered)
    assert not result["ok"]
    assert any("sha256 distinto" in error for error in result["errors"])


def test_verify_detects_checksum_mismatch(cfg, tmp_path):
    package = release.build(cfg, tmp_path)
    package.checksum_path.write_text("0" * 64 + "  " + package.path.name + "\n", encoding="utf-8")
    result = release.verify(package.path)
    assert not result["ok"]
    assert result["checksum_ok"] is False


def test_extract_rejects_path_traversal(tmp_path):
    tarball = tmp_path / "evil.tar.gz"
    with tarfile.open(tarball, "w:gz") as tar:
        info = tarfile.TarInfo("../evil.txt")
        info.size = 4
        tar.addfile(info, io.BytesIO(b"evil"))
    with pytest.raises(release.ReleaseError):
        release.extract(tarball, tmp_path / "dest")


def test_version_must_match_manifest(cfg, tmp_path):
    manifest = cfg.root / "MANIFEST.toml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace('version = "0.1.0"', 'version = "9.9.9"'),
        encoding="utf-8",
    )
    with pytest.raises(release.ReleaseError, match="no coincide"):
        release.build(cfg, tmp_path)


def test_submodules_are_documented_not_packaged(cfg, tmp_path):
    (cfg.root / ".gitmodules").write_text(
        '[submodule "docs/public"]\n\tpath = docs/public\n'
        "\turl = https://example.invalid/docs.git\n",
        encoding="utf-8",
    )
    package = release.build(cfg, tmp_path)
    manifest = _embedded_manifest(package.path)
    assert manifest["submodules"] == [
        {"path": "docs/public", "url": "https://example.invalid/docs.git"}
    ]
    with tarfile.open(package.path, "r:gz") as tar:
        assert not any("/docs/public/" in name for name in tar.getnames())


def test_source_date_epoch_sets_fixed_time(cfg, tmp_path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    package = release.build(cfg, tmp_path)
    assert int.from_bytes(package.path.read_bytes()[4:8], "little") == 1700000000
    with tarfile.open(package.path, "r:gz") as tar:
        assert {member.mtime for member in tar.getmembers()} == {1700000000}


def test_release_installs_in_clean_consumer(tmp_path):
    package = release.build(config.load(REPO_ROOT), tmp_path)
    dest = tmp_path / "consumer"
    result = release.verify(package.path, dest=dest)
    assert result["ok"], result["errors"]
    root = dest / f"{package.name}-{package.version}"

    version = subprocess.run(
        [sys.executable, "tools/kb.py", "version", "--json"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert version.returncode == 0, version.stderr
    assert json.loads(version.stdout)["project_version"] == package.version

    home = tmp_path / "home"
    install = subprocess.run(
        ["bash", "scripts/install.sh", "--target", "claude", "--dest", str(home)],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert install.returncode == 0, install.stderr
    assert (home / ".claude" / "skills" / "latex-super-skills").is_symlink()
