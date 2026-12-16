"""Auditoría estática: manifiesto, presupuestos, procedencia, licencias y enlaces."""

from __future__ import annotations

import re
import subprocess
import tomllib
from collections import Counter
from pathlib import Path

from . import config, frontmatter, registry

EXCLUDED_DIRS = {
    ".git", "corpus", "index", "reports", ".kb", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".venv", "venv", "dist", "node_modules",
}
EXCLUDED_RELATIVE = {"docs/public", "docs/internal", ".git"}
EXCLUDED_SUFFIXES = {".pyc"}
EXCLUDED_FILES = {".coverage", "coverage.xml", ".DS_Store"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)


def _git_files(root: Path) -> set[str] | None:
    """Archivos de git (tracked + untracked no ignorados); None sin repo."""
    if not (root / ".git").exists():
        return None
    proc = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if proc.returncode != 0:
        return None
    return {item for item in proc.stdout.split("\0") if item}

def repo_files(root: Path) -> set[str]:
    """Archivos versionables del repo: git ls-files si hay repo, si no rglob."""
    tracked = _git_files(root)
    if tracked is not None:
        candidates = tracked
    else:
        candidates = {
            path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
        }
    files: set[str] = set()
    for as_posix in candidates:
        parts = Path(as_posix).parts
        if not parts or parts[0] in EXCLUDED_DIRS:
            continue
        if any(part in EXCLUDED_DIRS for part in parts[:-1]):
            continue
        if parts[-1] in EXCLUDED_FILES or Path(as_posix).suffix in EXCLUDED_SUFFIXES:
            continue
        if any(as_posix == item or as_posix.startswith(item + "/") for item in EXCLUDED_RELATIVE):
            continue
        if parts[0] == "inbox" and as_posix != "inbox/.gitkeep":
            continue
        files.add(as_posix)
    return files


def parse_manifest(path: Path) -> set[str]:
    """Extrae rutas de la primera celda en backticks de cada fila de tabla."""
    entries: set[str] = set()
    if not path.is_file():
        return entries
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cell = line.strip().strip("|").split("|")[0].strip()
        match = re.fullmatch(r"`([^`]+)`", cell)
        if match:
            entries.add(match.group(1).rstrip("/"))
    return entries


def _strip_code(text: str) -> str:
    return FENCE_RE.sub("", text)


def _as_list(value) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if isinstance(value, str) and value:
        return [value]
    return []


def _markdown_files(cfg: config.Config) -> list[Path]:
    root = cfg.root
    files = [root / name for name in ("README.md", "AGENTS.md", "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md")]
    files += sorted((root / "references").glob("*.md"))
    files += sorted((root / "skills").glob("*/SKILL.md"))
    files += sorted((root / "adapters").rglob("*.md"))
    files += sorted((root / "docs").glob("*.md"))
    if (root / "SKILL.md").is_file():
        files.append(root / "SKILL.md")
    return [path for path in files if path.is_file()]


def run(cfg: config.Config, skip_manifest: bool = False) -> dict:
    """Ejecuta todas las comprobaciones y devuelve hallazgos con severidad."""
    findings: list[dict] = []
    checks: dict = {}

    def add(check: str, severity: str, message: str, path: Path | str = "") -> None:
        findings.append(
            {
                "check": check,
                "severity": severity,
                "message": message,
                "path": str(path.relative_to(cfg.root)) if isinstance(path, Path) and path.is_absolute() else str(path),
            }
        )

    # 1. Registry
    sources: list[registry.Source] = []
    try:
        sources = registry.load_registry(cfg)
        errors = registry.validate_sources(sources)
        for error in errors:
            add("registry", "error", error)
        checks["registry"] = {"sources": len(sources), "errors": len(errors)}
    except Exception as exc:  # noqa: BLE001
        add("registry", "error", str(exc))
        checks["registry"] = {"sources": 0, "errors": 1}
    source_ids = registry.ids(sources)

    # 2. Grafo de skills (MANIFEST.toml)
    manifest_toml = cfg.root / "MANIFEST.toml"
    if manifest_toml.is_file():
        try:
            graph = tomllib.loads(manifest_toml.read_text(encoding="utf-8")).get("skills", {})
            for name, meta in graph.items():
                path = cfg.root / str(meta.get("path", ""))
                if not path.is_file():
                    add("graph", "error", f"skill {name!r}: no existe {meta.get('path')!r}")
                for dep in list(meta.get("requires", [])) + list(meta.get("related", [])):
                    if dep not in graph:
                        add("graph", "error", f"skill {name!r}: dependencia desconocida {dep!r}")
            checks["graph"] = {"skills": len(graph)}
        except tomllib.TOMLDecodeError as exc:
            add("graph", "error", f"MANIFEST.toml inválido: {exc}")
    else:
        add("graph", "warn", "falta MANIFEST.toml")

    # 3. Frontmatter de skills + presupuestos
    skill_limit = int(cfg.budgets.get("skill_tokens", 1500))
    reference_limit = int(cfg.budgets.get("reference_tokens", 6000))
    pack_limit = int(cfg.budgets.get("pack_tokens", 40000))
    skill_files = [cfg.root / "SKILL.md", *sorted((cfg.root / "skills").glob("*/SKILL.md"))]
    total_tokens = 0
    skill_count = 0
    for path in skill_files:
        if not path.is_file():
            add("skills", "error", "falta SKILL.md", path)
            continue
        skill_count += 1
        text = path.read_text(encoding="utf-8")
        try:
            meta = frontmatter.parse(text)
        except frontmatter.FrontmatterError as exc:
            add("skills", "error", f"frontmatter inválido: {exc}", path)
            continue
        if not meta.get("name"):
            add("skills", "error", "frontmatter sin 'name'", path)
        if not meta.get("description"):
            add("skills", "error", "frontmatter sin 'description'", path)
        tokens = config.estimate_tokens(text)
        total_tokens += tokens
        if tokens > skill_limit:
            add("budgets", "error", f"{tokens} tokens > límite {skill_limit}", path)

    # 4. Referencias: presupuesto + procedencia
    reference_count = 0
    for path in sorted((cfg.root / "references").glob("*.md")):
        if path.name == "INDEX.md":
            continue
        reference_count += 1
        text = path.read_text(encoding="utf-8")
        tokens = config.estimate_tokens(text)
        total_tokens += tokens
        if tokens > reference_limit:
            add("budgets", "error", f"{tokens} tokens > límite {reference_limit}", path)
        try:
            meta = frontmatter.parse(text)
        except frontmatter.FrontmatterError as exc:
            add("references", "error", f"frontmatter inválido: {exc}", path)
            continue
        declared = _as_list(meta.get("sources"))
        if not declared:
            add("provenance", "error", "referencia sin 'sources'", path)
        for source_id in declared:
            if source_id not in source_ids:
                add("provenance", "error", f"fuente no registrada: {source_id!r}", path)
        if not meta.get("license"):
            add("licenses", "error", "referencia sin 'license'", path)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(meta.get("last_verified", ""))):
            add("provenance", "error", "falta last_verified (YYYY-MM-DD)", path)

    checks["budgets"] = {
        "skills": skill_count,
        "references": reference_count,
        "total_tokens": total_tokens,
        "pack_limit": pack_limit,
    }
    if total_tokens > pack_limit:
        add("budgets", "error", f"pack total {total_tokens} tokens > límite {pack_limit}")

    # 5. Licencias del registry
    for src in sources:
        if not src.license.strip():
            add("licenses", "error", f"fuente {src.id!r} sin licencia")
        if src.kind == "book" and src.packaging != "pointer-only":
            add("licenses", "error", f"libro {src.id!r} no es pointer-only")

    # 6. Manifiesto de archivos
    if skip_manifest:
        checks["manifest"] = {"skipped": True}
    else:
        public_docs = cfg.root / "docs" / "public"
        manifest_path = public_docs / "FILE-MANIFEST.md"
        if not public_docs.is_dir():
            # Contexto empaquetado (tarball de release): los submódulos de docs
            # no viajan en el paquete, así que no hay manifiesto que contrastar.
            add(
                "manifest",
                "warn",
                "docs/public ausente (contexto empaquetado): se omite la comprobación del manifiesto",
            )
            checks["manifest"] = {"skipped": True, "reason": "docs/public ausente"}
        elif not manifest_path.is_file():
            # docs/public vacío: submódulo sin inicializar. Sin .git es un
            # árbol distribuido (contexto empaquetado): avisar y omitir; en un
            # repo real es un problema que hay que corregir.
            if not (cfg.root / ".git").exists():
                add(
                    "manifest",
                    "warn",
                    "docs/public vacío (contexto empaquetado): se omite la comprobación del manifiesto",
                )
                checks["manifest"] = {"skipped": True, "reason": "docs/public vacío"}
            else:
                add("manifest", "error", "falta docs/public/FILE-MANIFEST.md (¿submódulo sin inicializar?)")
        else:
            listed = parse_manifest(manifest_path)
            actual = repo_files(cfg.root)
            for entry in sorted(listed):
                if not (cfg.root / entry).exists():
                    add("manifest", "error", f"declarado y ausente: {entry}")
            for entry in sorted(actual - listed):
                add("manifest", "error", f"archivo no declarado en el manifiesto: {entry}")
            checks["manifest"] = {"listed": len(listed), "actual": len(actual)}

    # 7. Enlaces locales en Markdown
    broken = 0
    for path in _markdown_files(cfg):
        text = _strip_code(path.read_text(encoding="utf-8"))
        for target in LINK_RE.findall(text):
            target = target.strip()
            if target.startswith(("http://", "https://", "mailto:", "ftp://", "#")):
                continue
            if "{" in target or "<" in target:
                continue
            clean = target.split("#", 1)[0].split("?", 1)[0]
            if not clean:
                continue
            if not (path.parent / clean).resolve().exists():
                broken += 1
                add("links", "error", f"enlace roto: {target}", path)
    checks["links"] = {"broken": broken}

    by_severity = Counter(item["severity"] for item in findings)
    return {
        "ok": by_severity.get("error", 0) == 0,
        "errors": by_severity.get("error", 0),
        "warnings": by_severity.get("warn", 0),
        "findings": findings,
        "checks": checks,
    }
