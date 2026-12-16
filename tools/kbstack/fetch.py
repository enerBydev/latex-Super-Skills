"""Adquisición de fuentes: HTTP condicional, archivos locales, git y TeX Live."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from . import config, registry

KNOWN_SUFFIXES = {
    ".pdf", ".html", ".htm", ".md", ".tex", ".txt", ".xml", ".json", ".rst",
}
MIME_SUFFIXES = {
    "text/html": ".html",
    "application/xhtml+xml": ".html",
    "application/pdf": ".pdf",
    "text/plain": ".txt",
    "text/markdown": ".md",
    "application/json": ".json",
    "application/xml": ".xml",
    "text/xml": ".xml",
}

# Tope por defecto al indexar documentación local de TeX Live. Se calibró con
# scripts/benchmark_index.py: 400 cubre TinyTeX completo (115 archivos) en ~1 min
# y acota una instalación completa. Un --limit explícito (0 = sin tope) manda.
DEFAULT_LOCAL_LIMIT = 400

# Extensiones que se copian de un repositorio git. Nunca se indexa el HTML de la
# página del repositorio: solo documentación ya versionada en el árbol.
GIT_DOC_SUFFIXES = {".pdf", ".tex", ".md", ".txt"}


class FetchError(RuntimeError):
    """La fuente no se pudo adquirir."""


@dataclass
class FetchResult:
    status: str
    source_id: str = ""
    path: str = ""
    sha256: str = ""
    etag: str = ""
    last_modified: str = ""
    version: str = ""
    detail: str = ""
    extra: dict = field(default_factory=dict)


def _suffix(url: str, content_type: str = "") -> str:
    """Extensión de destino: la de la URL o, si no hay, la del Content-Type."""
    path = urllib.parse.urlparse(url).path if "://" in url else url
    suffix = Path(path).suffix.lower()
    if suffix in KNOWN_SUFFIXES:
        return suffix
    mime = content_type.split(";", 1)[0].strip().lower()
    return MIME_SUFFIXES.get(mime, ".bin")


def _header(headers: dict, name: str) -> str:
    """Lee una cabecera HTTP sin depender de mayúsculas (HTTP/2 usa minúsculas)."""
    for key, value in headers.items():
        if str(key).lower() == name.lower():
            return str(value)
    return ""


def _http_get(url: str, headers: dict, timeout: int, max_bytes: int):
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            length = response.headers.get("Content-Length")
            if length and int(length) > max_bytes:
                raise FetchError(f"respuesta demasiado grande ({length} bytes): {url}")
            data = response.read(max_bytes + 1)
            if len(data) > max_bytes:
                raise FetchError(f"respuesta supera el máximo de {max_bytes} bytes: {url}")
            return response.status, data, dict(response.headers)
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            return 304, b"", dict(exc.headers or {})
        raise FetchError(f"HTTP {exc.code} para {url}") from exc
    except urllib.error.URLError as exc:
        raise FetchError(f"no se pudo descargar {url}: {exc.reason}") from exc


def _cached_file(cfg: config.Config, entry: dict) -> Path | None:
    """Archivo ya descargado según el lock; None si no hay caché local.

    Un lock distribuido puede traer ETag/Last-Modified sin el corpus: en un
    clon limpio no existe el archivo. Sin caché local no se envían
    condicionales, porque un 304 no crearía el archivo.
    """
    raw = entry.get("path")
    if not raw:
        return None
    path = cfg.root / raw
    return path if path.is_file() else None


def texmf_doc_root() -> Path | None:
    """Resuelve TEXMFDOCDIR: env, o kpsewhich si TeX Live está instalado."""
    env = os.environ.get("TEXMFDOCDIR")
    if env:
        root = Path(env).expanduser()
        return root if root.is_dir() else None
    kpsewhich = shutil.which("kpsewhich")
    if not kpsewhich:
        return None
    proc = subprocess.run(
        [kpsewhich, "-var-value", "TEXMFDOCDIR"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        root = Path(proc.stdout.strip())
        return root if root.is_dir() else None
    return None


def local_files(root: Path, pattern: str = "*.pdf", limit: int | None = None) -> list[Path]:
    """Archivos locales ordenados y acotados que casan con los globs indicados."""
    patterns = [part.strip() for part in pattern.split(",") if part.strip()] or ["*.pdf"]
    suffixes = {
        part[1:].lower() if part.startswith("*.") else part.lower()
        for part in patterns
    }
    files = sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in suffixes
    )
    return files[:limit] if limit else files


def _manifest_sha(files: list[Path], root: Path) -> str:
    digest = hashlib.sha256()
    for path in files:
        stat = path.stat()
        digest.update(
            f"{path.relative_to(root).as_posix()}\t{stat.st_size}\t{int(stat.st_mtime)}\n".encode()
        )
    return digest.hexdigest()


def _git(args: list[str], cwd: Path | None = None, timeout: int = 30) -> str:
    """Ejecuta git sin permitir prompts interactivos y devuelve stdout."""
    if shutil.which("git") is None:
        raise FetchError("git no está instalado")
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise FetchError(f"git {args[0]} superó el timeout de {timeout}s") from exc
    except OSError as exc:
        raise FetchError(f"no se pudo ejecutar git: {exc}") from exc
    if proc.returncode != 0:
        lines = (proc.stderr or proc.stdout or "").strip().splitlines()
        reason = lines[-1] if lines else f"código {proc.returncode}"
        raise FetchError(f"git {args[0]} falló: {reason}")
    return proc.stdout.strip()


def _git_head(url: str, timeout: int) -> str:
    """Commit de HEAD remoto sin clonar (para --check)."""
    for line in _git(["ls-remote", "--quiet", url, "HEAD"], timeout=timeout).splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "HEAD":
            return parts[0].lower()
    raise FetchError(f"no se pudo resolver HEAD de {url}")


def _git_doc_files(repo: Path) -> list[Path]:
    """Documentación indexable del clon, ordenada y sin symlinks."""
    return sorted(
        path
        for path in repo.rglob("*")
        if path.is_file()
        and not path.is_symlink()
        and ".git" not in path.relative_to(repo).parts
        and path.suffix.lower() in GIT_DOC_SUFFIXES
    )


def _content_manifest(files: list[Path], root: Path) -> str:
    """SHA-256 determinista del contenido (ruta + bytes de cada archivo)."""
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def fetch_source(
    cfg: config.Config,
    src: registry.Source,
    entry: dict | None,
    check_only: bool = False,
    limit: int | None = None,
) -> FetchResult:
    """Adquiere una fuente y devuelve el resultado con la entrada de lock sugerida."""
    entry = dict(entry or {})
    if src.fetch == "local":
        return _fetch_local(cfg, src, entry, check_only, limit)
    if src.packaging == "pointer-only":
        return FetchResult(
            status="skipped",
            source_id=src.id,
            detail="pointer-only: se referencia, no se empaqueta",
            extra={"packaging": "pointer-only"},
        )
    if src.fetch == "git":
        return _fetch_git(cfg, src, entry, check_only, limit)

    timeout = int(cfg.sync_config.get("timeout_seconds", 30))
    max_bytes = int(cfg.sync_config.get("max_bytes", 50 * 1024 * 1024))

    if src.url.startswith("file://"):
        source_path = Path(urllib.parse.urlparse(src.url).path)
        if not source_path.is_file():
            raise FetchError(f"no existe el archivo local: {source_path}")
        data = source_path.read_bytes()
        status, headers = 200, {}
    else:
        user_agent = cfg.sync_config.get("user_agent", "latex-Super-Skills")
        headers = {"User-Agent": user_agent}
        if _cached_file(cfg, entry) is not None:
            if entry.get("etag"):
                headers["If-None-Match"] = entry["etag"]
            if entry.get("last_modified"):
                headers["If-Modified-Since"] = entry["last_modified"]
        status, data, headers = _http_get(src.url, headers, timeout, max_bytes)
        if status == 304 and _cached_file(cfg, entry) is None:
            # Servidor que responde 304 sin caché: reintenta sin condicionales.
            status, data, headers = _http_get(
                src.url, {"User-Agent": user_agent}, timeout, max_bytes
            )

    if status == 304:
        if _cached_file(cfg, entry) is None:
            raise FetchError(f"HTTP 304 sin archivo local en caché: {src.url}")
        updated = dict(entry)
        updated.update(
            {
                "status": "not-modified",
                "fetched_at": config.iso_now(),
                "checked_at": config.iso_now(),
                "url": src.url,
            }
        )
        return FetchResult(status="not-modified", source_id=src.id, extra=updated)

    sha = hashlib.sha256(data).hexdigest()
    if check_only:
        changed = sha != entry.get("sha256")
        return FetchResult(
            status="would-update" if changed else "not-modified",
            source_id=src.id,
            sha256=sha,
        )

    content_type = _header(headers, "Content-Type") if isinstance(headers, dict) else ""
    suffix = _suffix(src.url, content_type)
    base = Path(urllib.parse.urlparse(src.url).path).name or "document"
    if not base.lower().endswith(suffix):
        base += suffix
    target_dir = cfg.corpus_dir / "raw" / src.id
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / base
    target.write_bytes(data)
    relative = target.relative_to(cfg.root).as_posix()
    etag = _header(headers, "ETag") if isinstance(headers, dict) else ""
    last_modified = _header(headers, "Last-Modified") if isinstance(headers, dict) else ""
    meta = {
        "url": src.url,
        "etag": etag,
        "last_modified": last_modified,
        "fetched_at": config.iso_now(),
        "sha256": sha,
        "path": relative,
        "status": "fetched",
    }
    (target_dir / (base + ".meta.json")).write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return FetchResult(
        status="fetched",
        source_id=src.id,
        path=relative,
        sha256=sha,
        etag=etag,
        last_modified=last_modified,
        extra=meta,
    )


def _fetch_local(
    cfg: config.Config,
    src: registry.Source,
    entry: dict,
    check_only: bool,
    limit: int | None,
) -> FetchResult:
    root = texmf_doc_root()
    if root is None:
        return FetchResult(
            status="unavailable",
            source_id=src.id,
            detail="TeX Live no instalado (TEXMFDOCDIR no resuelto)",
            extra={"origin": "local", "status": "unavailable"},
        )
    files = local_files(root, src.local_glob, limit=limit)
    manifest = _manifest_sha(files, root)
    if check_only:
        return FetchResult(
            status="would-update" if manifest != entry.get("manifest_sha") else "not-modified",
            source_id=src.id,
            detail=f"{len(files)} archivos",
        )
    updated = dict(entry)
    updated.update(
        {
            "origin": "local",
            "root": str(root),
            "files": len(files),
            "manifest_sha": manifest,
            "fetched_at": config.iso_now(),
            "status": "local",
            "limit": limit or 0,
        }
    )
    return FetchResult(
        status="local",
        source_id=src.id,
        detail=f"{len(files)} archivos bajo {root}",
        extra=updated,
    )


def _fetch_git(
    cfg: config.Config,
    src: registry.Source,
    entry: dict,
    check_only: bool,
    limit: int | None,
) -> FetchResult:
    """Clona shallow un repo y copia solo su documentación indexable.

    Límites: timeout_seconds para git y max_bytes para lo copiado. Un clon que
    supera el tope no deja corpus parcial. En --check no se escribe nada: solo se
    compara el HEAD remoto (git ls-remote) con el commit del lock.
    """
    timeout = int(cfg.sync_config.get("timeout_seconds", 30))
    max_bytes = int(cfg.sync_config.get("max_bytes", 50 * 1024 * 1024))
    target_dir = cfg.corpus_dir / "raw" / src.id

    if check_only:
        head = _git_head(src.url, timeout)
        locked = str(entry.get("git_commit") or "").lower()
        changed = head != locked or not target_dir.is_dir()
        status = "would-update" if changed else "not-modified"
        return FetchResult(
            status=status,
            source_id=src.id,
            detail=f"HEAD {head[:12]}",
            extra={
                "status": status,
                "fetch": "git",
                "url": src.url,
                "git_commit": head,
                "checked_at": config.iso_now(),
            },
        )

    with tempfile.TemporaryDirectory(prefix="latexkb-git-") as tmp:
        repo = Path(tmp) / "repo"
        _git(
            [
                "clone",
                "--depth", "1",
                "--single-branch",
                "--no-tags",
                "--quiet",
                src.url,
                str(repo),
            ],
            timeout=timeout,
        )
        commit = _git(["rev-parse", "HEAD"], cwd=repo, timeout=timeout).lower()
        files = _git_doc_files(repo)
        if limit:
            files = files[:limit]
        total = sum(path.stat().st_size for path in files)
        if total > max_bytes:
            raise FetchError(
                f"clon git demasiado grande: {total} bytes > máximo {max_bytes} bytes: {src.url}"
            )
        if not files:
            shutil.rmtree(target_dir, ignore_errors=True)
            detail = "sin documentos indexables (.pdf/.tex/.md/.txt) en el repositorio"
            return FetchResult(
                status="skipped",
                source_id=src.id,
                detail=detail,
                extra={
                    "status": "skipped",
                    "fetch": "git",
                    "url": src.url,
                    "git_commit": commit,
                    "files": 0,
                    "bytes": 0,
                    "detail": detail,
                    "checked_at": config.iso_now(),
                },
            )
        shutil.rmtree(target_dir, ignore_errors=True)
        target_dir.mkdir(parents=True, exist_ok=True)
        for path in files:
            destination = target_dir / path.relative_to(repo)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)
        sha = _content_manifest(files, repo)
        relative = target_dir.relative_to(cfg.root).as_posix()
        meta = {
            "url": src.url,
            "fetch": "git",
            "git_commit": commit,
            "version": commit[:12],
            "files": len(files),
            "bytes": total,
            "sha256": sha,
            "path": relative,
            "fetched_at": config.iso_now(),
            "status": "fetched",
        }
        return FetchResult(
            status="fetched",
            source_id=src.id,
            path=relative,
            sha256=sha,
            version=commit[:12],
            detail=f"{len(files)} archivos ({total} bytes) @ {commit[:12]}",
            extra=meta,
        )
