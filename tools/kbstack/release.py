"""Empaquetado reproducible de releases: tarball, manifiesto, SHA256 y verificación."""

from __future__ import annotations

import configparser
import gzip
import hashlib
import io
import json
import os
import re
import stat
import tarfile
import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import audit, config

MANIFEST_NAME = "RELEASE-MANIFEST.json"
CHECKSUM_SUFFIX = ".sha256"
DEFAULT_NAME = "latex-super-skills"
DEFAULT_EPOCH = 0
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
EXTRA_EXCLUDED_DIRS = {"htmlcov", ".mypy_cache", ".ruff_cache", ".tox"}
EXTRA_EXCLUDED_FILES = {".coverage", "release-notes.md", MANIFEST_NAME}
EXCLUDED_PATTERNS = [
    ".git", "corpus", "index", "reports", ".kb", "dist", "__pycache__",
    ".pytest_cache", ".venv", "venv", "node_modules", "docs/public", "docs/internal",
]


class ReleaseError(RuntimeError):
    """El release no se puede construir o verificar."""


@dataclass(frozen=True)
class Package:
    """Resultado de un build reproducible."""

    path: Path
    checksum_path: Path
    name: str
    version: str
    sha256: str
    size: int
    files: int

    def as_dict(self) -> dict:
        return {
            "ok": True,
            "name": self.name,
            "version": self.version,
            "tarball": self.path.as_posix(),
            "checksum_file": self.checksum_path.as_posix(),
            "sha256": self.sha256,
            "size": self.size,
            "files": self.files,
        }


def resolve_epoch(epoch: int | None = None) -> int:
    """Fecha fija de los miembros: argumento, SOURCE_DATE_EPOCH o 0."""
    if epoch is None:
        raw = os.environ.get("SOURCE_DATE_EPOCH", "").strip()
        if raw:
            try:
                epoch = int(raw)
            except ValueError as exc:
                raise ReleaseError(f"SOURCE_DATE_EPOCH inválido: {raw!r}") from exc
        else:
            epoch = DEFAULT_EPOCH
    if epoch < 0:
        raise ReleaseError("epoch no puede ser negativo")
    return epoch


def pack_metadata(cfg: config.Config) -> tuple[str, str]:
    """Nombre y versión del pack; VERSION y MANIFEST.toml deben coincidir."""
    name = DEFAULT_NAME
    declared = None
    path = cfg.root / "MANIFEST.toml"
    if path.is_file():
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        pack = data.get("pack", {})
        name = str(pack.get("name") or DEFAULT_NAME)
        declared = pack.get("version")
    version = cfg.version
    if not VERSION_RE.fullmatch(version):
        raise ReleaseError(f"VERSION inválida: {version!r} (esperado X.Y.Z)")
    if declared is not None and str(declared) != version:
        raise ReleaseError(
            f"VERSION={version} no coincide con MANIFEST.toml [pack].version={declared}"
        )
    return name, version


def submodules(root: Path) -> list[dict]:
    """Submódulos declarados en .gitmodules (sin inicializar ni empaquetar)."""
    path = root / ".gitmodules"
    if not path.is_file():
        return []
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(path.read_text(encoding="utf-8"))
    items = []
    for section in parser.sections():
        if not section.startswith("submodule "):
            continue
        items.append(
            {
                "path": parser.get(section, "path", fallback=""),
                "url": parser.get(section, "url", fallback=""),
            }
        )
    return sorted(items, key=lambda item: item["path"])


def release_files(root: Path) -> list[str]:
    """Archivos versionables: excluye generados, VCS, submódulos y basura de tools."""
    files = []
    for name in sorted(audit.repo_files(root)):
        parts = name.split("/")
        if any(part in EXTRA_EXCLUDED_DIRS for part in parts[:-1]):
            continue
        if parts[-1] in EXTRA_EXCLUDED_FILES or name.endswith(".egg-info"):
            continue
        files.append(name)
    return files


def _mode(path: Path) -> int:
    return 0o755 if path.stat().st_mode & stat.S_IXUSR else 0o644


def _build_bytes(root: Path, prefix: str, entries: list[str], manifest: dict, epoch: int) -> bytes:
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, mtime=epoch, compresslevel=9) as gz, tarfile.open(
        fileobj=gz, mode="w", format=tarfile.PAX_FORMAT
    ) as tar:
            for name in entries:
                path = root / name
                data = path.read_bytes()
                info = tarfile.TarInfo(f"{prefix}/{name}")
                info.size = len(data)
                info.mode = _mode(path)
                info.mtime = epoch
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                tar.addfile(info, io.BytesIO(data))
            text = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True)
            payload = (text + "\n").encode("utf-8")
            info = tarfile.TarInfo(f"{prefix}/{MANIFEST_NAME}")
            info.size = len(payload)
            info.mode = 0o644
            info.mtime = epoch
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            tar.addfile(info, io.BytesIO(payload))
    return buffer.getvalue()


def build(cfg: config.Config, out_dir: Path | str | None = None, epoch: int | None = None) -> Package:
    """Construye el tarball y su SHA256; dos builds del mismo árbol son idénticos."""
    name, version = pack_metadata(cfg)
    epoch = resolve_epoch(epoch)
    prefix = f"{name}-{version}"
    entries = release_files(cfg.root)
    records = []
    for rel in entries:
        data = (cfg.root / rel).read_bytes()
        records.append(
            {
                "path": rel,
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "mode": f"{_mode(cfg.root / rel):04o}",
            }
        )
    manifest = {
        "format": 1,
        "name": name,
        "version": version,
        "prefix": prefix,
        "epoch": epoch,
        "excluded": EXCLUDED_PATTERNS,
        "submodules": submodules(cfg.root),
        "files": records,
    }
    payload = _build_bytes(cfg.root, prefix, entries, manifest, epoch)

    out = Path(out_dir) if out_dir is not None else cfg.root / "dist"
    out.mkdir(parents=True, exist_ok=True)
    tarball = out / f"{prefix}.tar.gz"
    tarball.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    checksum = out / f"{tarball.name}{CHECKSUM_SUFFIX}"
    checksum.write_text(f"{digest}  {tarball.name}\n", encoding="utf-8")
    return Package(
        path=tarball,
        checksum_path=checksum,
        name=name,
        version=version,
        sha256=digest,
        size=len(payload),
        files=len(records),
    )


def extract(tarball: Path | str, dest: Path | str) -> Path:
    """Extrae el tarball en dest rechazando rutas fuera del destino."""
    tarball = Path(tarball)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    base = dest.resolve()
    with tarfile.open(tarball, "r:gz") as tar:
        for member in tar.getmembers():
            target = (dest / member.name).resolve()
            if target != base and base not in target.parents:
                raise ReleaseError(f"ruta insegura en el tarball: {member.name}")
            if member.issym() or member.islnk():
                raise ReleaseError(f"enlace no permitido en el tarball: {member.name}")
        try:
            tar.extractall(dest, filter="data")
        except TypeError:  # Python < 3.11.4 sin filtro de extracción
            tar.extractall(dest)
    return dest


def verify(tarball: Path | str, dest: Path | str | None = None) -> dict:
    """Comprueba SHA256, manifiesto embebido, metadatos y (opcional) extracción."""
    tarball = Path(tarball)
    if not tarball.is_file():
        raise ReleaseError(f"no existe el tarball: {tarball}")
    errors: list[str] = []
    digest = hashlib.sha256(tarball.read_bytes()).hexdigest()
    checksum_path = tarball.with_name(tarball.name + CHECKSUM_SUFFIX)
    checksum_ok = None
    if checksum_path.is_file():
        checksum_fields = checksum_path.read_text(encoding="utf-8").split()
        checksum_ok = bool(checksum_fields) and checksum_fields[0] == digest
        if not checksum_ok:
            errors.append(f"sha256 no coincide con {checksum_path.name}")
    with tarfile.open(tarball, "r:gz") as tar:
        members = tar.getmembers()
        names = [member.name for member in members]
        manifest_names = [name for name in names if name.endswith("/" + MANIFEST_NAME)]
        if len(manifest_names) != 1:
            raise ReleaseError(f"el tarball debe contener un único {MANIFEST_NAME}")
        manifest_name = manifest_names[0]
        prefix = manifest_name[: -len("/" + MANIFEST_NAME)]
        manifest_file = tar.extractfile(manifest_name)
        if manifest_file is None:
            raise ReleaseError(f"no se puede leer {MANIFEST_NAME}")
        manifest_data = json.loads(manifest_file.read())
        files = manifest_data.get("files") or []
        if not isinstance(files, list) or not all(isinstance(item, dict) for item in files):
            raise ReleaseError(f"{MANIFEST_NAME} con lista de archivos inválida")
        expected_files = {f"{prefix}/{item['path']}": item for item in files}
        actual = {member.name: member for member in members if member.name != manifest_name}
        for name in sorted(set(expected_files) - set(actual)):
            errors.append(f"falta en el tarball: {name}")
        for name in sorted(set(actual) - set(expected_files)):
            errors.append(f"sobra en el tarball: {name}")
        epoch = int(manifest_data.get("epoch", -1))
        for name, item in expected_files.items():
            member = actual.get(name)
            if member is None:
                continue
            member_file = tar.extractfile(member)
            if member_file is None:
                errors.append(f"no se puede leer: {name}")
                continue
            data = member_file.read()
            if len(data) != item["size"]:
                errors.append(f"tamaño distinto: {name}")
            if hashlib.sha256(data).hexdigest() != item["sha256"]:
                errors.append(f"sha256 distinto: {name}")
            if member.mtime != epoch:
                errors.append(f"mtime no normalizado: {name}")
            if member.uid or member.gid or member.uname or member.gname:
                errors.append(f"propietario no normalizado: {name}")
    result = {
        "ok": not errors,
        "tarball": tarball.as_posix(),
        "sha256": digest,
        "checksum_file": checksum_path.as_posix() if checksum_path.is_file() else None,
        "checksum_ok": checksum_ok,
        "files": len(expected_files),
        "errors": errors,
    }
    if dest is not None:
        extract(tarball, dest)
        result["extracted_to"] = Path(dest).as_posix()
    return result
