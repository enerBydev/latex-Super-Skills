"""Configuración del proyecto: raíz, rutas, presupuestos y utilidades comunes."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_VERSION = "0.0.0"


class ConfigError(RuntimeError):
    """La configuración del repositorio no se puede cargar."""


@dataclass(frozen=True)
class Config:
    """Configuración inmutable de una ejecución de latexkb."""

    root: Path
    data: dict
    version: str

    @property
    def paths(self) -> dict:
        return self.data.get("paths", {})

    @property
    def index_path(self) -> Path:
        return self.root / self.paths.get("index", "index/kb.sqlite")

    @property
    def corpus_dir(self) -> Path:
        return self.root / self.paths.get("corpus", "corpus")

    @property
    def reports_dir(self) -> Path:
        return self.root / self.paths.get("reports", "reports")

    @property
    def inbox_dir(self) -> Path:
        return self.root / self.paths.get("inbox", "inbox")

    @property
    def notes_dir(self) -> Path:
        return self.root / self.paths.get("notes", "notes")

    @property
    def state_dir(self) -> Path:
        return self.root / ".kb"

    @property
    def budgets(self) -> dict:
        return self.data.get("budgets", {})

    @property
    def eval_config(self) -> dict:
        return self.data.get("eval", {})

    @property
    def sync_config(self) -> dict:
        return self.data.get("sync", {})

    @property
    def ocr_config(self) -> dict:
        return self.data.get("ocr", {})


def find_root(start: Path | None = None) -> Path:
    """Localiza la raíz del proyecto (kb.toml) respetando LATEXKB_ROOT."""
    env = os.environ.get("LATEXKB_ROOT")
    if env:
        root = Path(env).expanduser().resolve()
        if not (root / "kb.toml").is_file():
            raise ConfigError(f"LATEXKB_ROOT no contiene kb.toml: {root}")
        return root
    here = (start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        if (candidate / "kb.toml").is_file():
            return candidate
    raise ConfigError(
        "No se encontró kb.toml; ejecuta dentro del repo o define LATEXKB_ROOT"
    )


def load(root: Path | str | None = None) -> Config:
    """Carga kb.toml y VERSION desde la raíz indicada o descubierta."""
    base = find_root(Path(root) if root else None)
    with (base / "kb.toml").open("rb") as fh:
        data = tomllib.load(fh)
    version_file = base / "VERSION"
    version = (
        version_file.read_text(encoding="utf-8").strip()
        if version_file.is_file()
        else DEFAULT_VERSION
    )
    return Config(root=base, data=data, version=version)


def ensure_dirs(cfg: Config) -> None:
    """Crea los directorios generados que el pipeline necesita."""
    for path in (
        cfg.corpus_dir / "raw",
        cfg.corpus_dir / "text",
        cfg.index_path.parent,
        cfg.reports_dir,
        cfg.inbox_dir,
        cfg.state_dir,
    ):
        path.mkdir(parents=True, exist_ok=True)


def estimate_tokens(text: str) -> int:
    """Estimación conservadora de tokens: ~4 caracteres por token."""
    return (len(text) + 3) // 4


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_now() -> str:
    return utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value: str) -> datetime | None:
    """Parsea ISO-8601 tolerando la 'Z' final; None si es inválido."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
