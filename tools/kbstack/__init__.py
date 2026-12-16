"""latexkb: base de conocimiento local-first para el stack TeX/LaTeX."""

from pathlib import Path

__all__ = ["__version__"]


def _read_version(version_file: Path | None = None) -> str:
    """Lee la versión del pack desde VERSION; falla si no existe o está vacío."""
    path = version_file or Path(__file__).resolve().parents[2] / "VERSION"
    try:
        version = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise RuntimeError(f"no se pudo leer VERSION en {path}") from exc
    if not version:
        raise RuntimeError(f"VERSION está vacío en {path}")
    return version


__version__ = _read_version()
