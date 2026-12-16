"""Catálogo de fuentes de conocimiento: carga, validación y lockfile."""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import config

KINDS = ("official-doc", "book", "source", "community", "local")
PRIORITIES = ("P0", "P1", "P2")
UPDATE_DAYS = {
    "daily": 1,
    "weekly": 7,
    "monthly": 31,
    "quarterly": 92,
    "yearly": 366,
    "manual": None,
}
FETCH_MODES = ("http", "local", "api", "git", "manual")
PACKAGING = ("full", "pointer-only")

SOURCE_FIELDS = {
    "id",
    "title",
    "kind",
    "url",
    "license",
    "priority",
    "update",
    "fetch",
    "ctan",
    "owner",
    "tags",
    "packaging",
    "notes",
    "local_glob",
}
REQUIRED_FIELDS = ("id", "title", "kind", "url", "license")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class RegistryError(RuntimeError):
    """El registry o el lockfile están mal formados."""


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    kind: str
    url: str
    license: str
    priority: str = "P2"
    update: str = "quarterly"
    fetch: str = "http"
    ctan: str = ""
    owner: str = ""
    tags: tuple[str, ...] = ()
    packaging: str = "full"
    notes: str = ""
    local_glob: str = "*.pdf"


def _registry_path(cfg: config.Config) -> Path:
    return cfg.root / "sources" / "registry.toml"


def lock_path(cfg: config.Config) -> Path:
    return cfg.root / "sources" / "sources.lock.json"


def load_registry(cfg: config.Config) -> list[Source]:
    """Carga sources/registry.toml como lista de Source."""
    path = _registry_path(cfg)
    if not path.is_file():
        raise RegistryError(f"no existe el registry: {path}")
    try:
        with path.open("rb") as fh:
            data = tomllib.load(fh)
    except tomllib.TOMLDecodeError as exc:
        raise RegistryError(f"registry.toml inválido: {exc}") from exc
    entries = data.get("source", [])
    if not isinstance(entries, list):
        raise RegistryError("registry.toml: 'source' debe ser una lista [[source]]")
    sources: list[Source] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise RegistryError("registry.toml: cada [[source]] debe ser una tabla")
        values = {key: entry[key] for key in SOURCE_FIELDS if key in entry}
        tags = values.get("tags", ())
        if isinstance(tags, list):
            values["tags"] = tuple(str(tag) for tag in tags)
        elif isinstance(tags, str):
            values["tags"] = (tags,)
        else:
            values["tags"] = ()
        sources.append(Source(**values))
    return sources


def validate_sources(sources: list[Source]) -> list[str]:
    """Devuelve errores legibles; lista vacía significa registry válido."""
    errors: list[str] = []
    seen: set[str] = set()
    for src in sources:
        where = f"source {src.id!r}"
        if src.id in seen:
            errors.append(f"{where}: id duplicado")
        seen.add(src.id)
        if not ID_RE.match(src.id):
            errors.append(f"{where}: id debe ser kebab-case [a-z0-9-]")
        if not src.title.strip():
            errors.append(f"{where}: title vacío")
        if src.kind not in KINDS:
            errors.append(f"{where}: kind inválido {src.kind!r} (usa {', '.join(KINDS)})")
        if src.priority not in PRIORITIES:
            errors.append(f"{where}: priority inválida {src.priority!r}")
        if src.update not in UPDATE_DAYS:
            errors.append(f"{where}: update inválido {src.update!r}")
        if src.fetch not in FETCH_MODES:
            errors.append(f"{where}: fetch inválido {src.fetch!r}")
        if src.packaging not in PACKAGING:
            errors.append(f"{where}: packaging inválido {src.packaging!r}")
        if not src.license.strip():
            errors.append(f"{where}: license vacía")
        if not src.url.strip():
            errors.append(f"{where}: url vacía")
        elif src.fetch in ("http", "api", "git") and not (
            src.url.startswith(("http://", "https://", "git://", "file://"))
        ):
            errors.append(f"{where}: url no soportada por fetch={src.fetch}: {src.url}")
        if src.kind == "book" and src.packaging != "pointer-only":
            errors.append(
                f"{where}: los libros deben ser packaging='pointer-only' "
                "(no se empaqueta texto con copyright)"
            )
        if not isinstance(src.tags, tuple):
            errors.append(f"{where}: tags debe ser lista")
    return errors


def load_lock(cfg: config.Config) -> dict:
    """Carga el lockfile; si no existe devuelve la estructura vacía."""
    path = lock_path(cfg)
    if not path.is_file():
        return {"lockfile_version": 1, "generated_at": "", "sources": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RegistryError(f"sources.lock.json inválido: {exc}") from exc
    if not isinstance(data, dict):
        raise RegistryError("sources.lock.json debe ser un objeto")
    data.setdefault("lockfile_version", 1)
    data.setdefault("generated_at", "")
    data.setdefault("sources", {})
    if not isinstance(data["sources"], dict):
        raise RegistryError("sources.lock.json: 'sources' debe ser un objeto")
    return data


def save_lock(cfg: config.Config, lock: dict) -> None:
    """Escribe el lockfile de forma determinista."""
    lock["generated_at"] = config.iso_now()
    path = lock_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(lock, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _locked_path_exists(entry: dict, root: Path) -> bool:
    """True si el lock apunta a algo que existe bajo la raíz del proyecto."""
    raw = entry.get("path")
    if not raw:
        return False
    return (root / str(raw)).exists()


def source_state(src: Source, entry: dict | None, root: Path) -> str:
    """Estado de frescura de una fuente: missing/stale/fresh/manual/pointer/local.

    `missing` cubre tanto la ausencia de lock como un lock cuya ruta (archivo o
    directorio) ya no existe en el corpus: un lock distribuido sin corpus no es
    "fresco". Una fuente local solo se reporta `local` si su manifiesto es
    utilizable (raíz presente y manifest_sha guardado).
    """
    if entry and entry.get("origin") == "local":
        locked_root = entry.get("root")
        if locked_root and entry.get("manifest_sha") and Path(locked_root).is_dir():
            return "local"
        return "missing"
    if src.packaging == "pointer-only":
        return "pointer"
    if not entry:
        return "missing"
    status = entry.get("status")
    if status == "unsupported":
        return "unsupported"
    if status == "skipped":
        return "skipped"
    fetched = config.parse_iso(entry.get("fetched_at", ""))
    if fetched is None:
        return "missing"
    days = UPDATE_DAYS.get(src.update)
    if days is None:
        return "manual"
    if not _locked_path_exists(entry, root):
        return "missing"
    age = (config.utc_now() - fetched).days
    return "fresh" if age <= days else "stale"


def ids(sources: list[Source]) -> set[str]:
    return {src.id for src in sources}
