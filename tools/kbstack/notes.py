"""Notas destiladas: revisión y promoción notes/ -> references/.

Una nota es un Markdown con el frontmatter de una referencia (id, title,
sources, license, last_verified) más un estado de revisión y, opcionalmente,
un destino en references/. Solo se promueve si pasa todas las comprobaciones:
frontmatter, fuentes registradas, presupuesto, contenido real y compilación de
cada bloque de código LaTeX con un motor local.
"""

from __future__ import annotations

import datetime as dt
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import config, frontmatter, registry

STATUSES = ("draft", "reviewed", "promoted")
REQUIRED_FIELDS = ("id", "title", "status", "sources", "license", "last_verified")
ENGINES = ("pdflatex", "lualatex", "xelatex", "tectonic")
SNIPPET_LANGS = {"latex", "tex"}
TARGET_RE = re.compile(r"^[0-9]{2}-[a-z0-9][a-z0-9-]*\.md$")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FENCE_RE = re.compile(r"^\s*`{3,}\s*([\w-]*)\s*$")
TODO_RE = re.compile(r"\b(TODO|FIXME|XXX|PENDIENTE)\b", re.IGNORECASE)
MIN_BODY_CHARS = 80
COMPILE_TIMEOUT = 120


def resolve_note(cfg: config.Config, note: str | Path) -> Path:
    """Resuelve una nota relativa a la raíz y la exige dentro de notes/."""
    path = Path(note)
    if not path.is_absolute():
        path = cfg.root / path
    return path.resolve()


def _inside_notes(cfg: config.Config, path: Path) -> bool:
    try:
        path.relative_to(cfg.notes_dir.resolve())
        return True
    except ValueError:
        return False


def _relative(cfg: config.Config, path: Path) -> str:
    try:
        return path.relative_to(cfg.root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _as_list(value) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if isinstance(value, str) and value:
        return [value]
    return []


def _reference_ids(cfg: config.Config) -> dict[str, str]:
    """id -> archivo de cada referencia existente."""
    found: dict[str, str] = {}
    for path in sorted((cfg.root / "references").glob("*.md")):
        try:
            meta = frontmatter.parse(path.read_text(encoding="utf-8"))
        except (frontmatter.FrontmatterError, OSError):
            continue
        identifier = str(meta.get("id", "")).strip()
        if identifier:
            found[identifier] = path.name
    return found


def extract_snippets(text: str) -> list[dict]:
    """Bloques cercados con lenguaje latex/tex, con su línea de inicio."""
    snippets: list[dict] = []
    lines = text.splitlines()
    language = ""
    start = 0
    buffer: list[str] = []
    open_fence = False
    for number, line in enumerate(lines, 1):
        match = FENCE_RE.match(line)
        if not open_fence:
            if match:
                open_fence = True
                language = match.group(1).lower()
                start = number + 1
                buffer = []
            continue
        if match:
            if language in SNIPPET_LANGS and buffer:
                snippets.append(
                    {
                        "index": len(snippets) + 1,
                        "line": start,
                        "lang": language,
                        "code": "\n".join(buffer),
                    }
                )
            open_fence = False
            language = ""
            buffer = []
        else:
            buffer.append(line)
    if open_fence:
        raise ValueError("bloque de código sin cierre ```")
    return snippets


def find_engine(explicit: str | None = None) -> str | None:
    """Motor TeX: argumento, LATEXKB_TEX_ENGINE o el primero del PATH."""
    for candidate in (explicit, os.environ.get("LATEXKB_TEX_ENGINE")):
        if candidate:
            return candidate if shutil.which(candidate) else None
    for name in ENGINES:
        found = shutil.which(name)
        if found:
            return found
    return None


def compile_snippet(engine: str, code: str, workdir: Path) -> tuple[bool, str]:
    """Compila un snippet (documento completo o fragmento) en workdir."""
    if "\\documentclass" in code:
        document = code
    else:
        document = (
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            f"{code}\n"
            "\\end{document}\n"
        )
    tex = workdir / "snippet.tex"
    tex.write_text(document, encoding="utf-8")
    if Path(engine).name.startswith("tectonic"):
        command = [engine, "--outdir", str(workdir), str(tex)]
    else:
        command = [
            engine,
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-output-directory={workdir}",
            str(tex),
        ]
    try:
        proc = subprocess.run(
            command,
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=COMPILE_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    if proc.returncode == 0:
        return True, ""
    log = (proc.stdout or "") + (proc.stderr or "")
    lines = [line for line in log.splitlines() if line.strip()]
    return False, "\n".join(lines[-12:])[-1500:]


def review(
    cfg: config.Config,
    note: str | Path,
    engine: str | None = None,
    text: str | None = None,
) -> dict:
    """Valida una nota sin escribir nada. Devuelve hallazgos y snippets.

    Si se pasa 'text' se valida ese snapshot ya leído en vez de releer la
    nota: así se publica exactamente el contenido que se revisó.
    """
    findings: list[dict] = []

    def add(check: str, severity: str, message: str) -> None:
        findings.append({"check": check, "severity": severity, "message": message})

    path = resolve_note(cfg, note)
    data: dict = {
        "note": _relative(cfg, path),
        "ok": False,
        "target": "",
        "status": "",
        "findings": findings,
        "snippets": [],
        "errors": 0,
        "warnings": 0,
    }

    if not _inside_notes(cfg, path):
        add("note", "error", f"la nota debe vivir dentro de {_relative(cfg, cfg.notes_dir)}/")
    if not path.is_file():
        add("note", "error", "la nota no existe")
        return _finish(data)
    if text is None:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            add("note", "error", f"no se puede leer: {exc}")
            return _finish(data)

    try:
        meta, body = frontmatter.split_frontmatter(text)
    except frontmatter.FrontmatterError as exc:
        add("frontmatter", "error", f"frontmatter inválido: {exc}")
        return _finish(data)
    if not meta:
        add("frontmatter", "error", "falta el bloque frontmatter --- ... ---")
        return _finish(data)

    for field in REQUIRED_FIELDS:
        if not meta.get(field):
            add("fields", "error", f"frontmatter sin '{field}'")

    status = str(meta.get("status", "")).strip()
    data["status"] = status
    if status and status not in STATUSES:
        add("status", "error", f"estado desconocido {status!r} (usa {', '.join(STATUSES)})")
    elif status and status != "reviewed":
        add("status", "error", f"estado {status!r}: solo se promueve 'reviewed'")

    identifier = str(meta.get("id", "")).strip()
    if identifier and not ID_RE.match(identifier):
        add("id", "error", f"id inválido {identifier!r}: usa kebab-case [a-z0-9-]")
    existing_ids = _reference_ids(cfg)
    if identifier and identifier in existing_ids:
        add(
            "id",
            "error",
            f"id duplicado: {identifier!r} ya vive en references/{existing_ids[identifier]}",
        )

    registry_error = ""
    sources: list[registry.Source] = []
    try:
        sources = registry.load_registry(cfg)
    except Exception as exc:  # noqa: BLE001 - el registry puede no existir
        registry_error = str(exc)
        add("sources", "error", f"no se puede cargar el registry: {exc}")
    known = registry.ids(sources) if not registry_error else set()
    declared = _as_list(meta.get("sources"))
    if not declared:
        add("sources", "error", "la nota no declara 'sources'")
    for source_id in declared:
        if not registry_error and source_id not in known:
            add("sources", "error", f"fuente no registrada: {source_id!r}")

    if not str(meta.get("license", "")).strip():
        add("license", "error", "falta 'license'")

    verified = str(meta.get("last_verified", "")).strip()
    if verified:
        parsed = None
        if DATE_RE.match(verified):
            try:
                parsed = dt.date.fromisoformat(verified)
            except ValueError:
                parsed = None
        if parsed is None:
            add("last_verified", "error", f"last_verified inválido {verified!r} (YYYY-MM-DD)")
        elif parsed > config.utc_now().date():
            add("last_verified", "error", f"last_verified en el futuro: {verified}")

    target = str(meta.get("target", "")).strip() or path.name
    data["target"] = target
    if not TARGET_RE.match(target):
        add("target", "error", f"target inválido {target!r}: usa NN-slug.md (p. ej. 14-nuevo-tema.md)")
    elif (cfg.root / "references" / target).exists():
        add("target", "error", f"ya existe references/{target}")

    limit = int(cfg.budgets.get("reference_tokens", 6000))
    tokens = config.estimate_tokens(text)
    if tokens > limit:
        add("budgets", "error", f"{tokens} tokens > límite {limit}")

    stripped = body.strip()
    if not stripped:
        add("content", "error", "cuerpo vacío")
    else:
        if not re.search(r"(?m)^#\s+\S", body):
            add("content", "error", "falta un título de nivel 1 (# ...)")
        if len(re.sub(r"\s+", "", body)) < MIN_BODY_CHARS:
            add("content", "error", f"cuerpo demasiado corto (mínimo {MIN_BODY_CHARS} caracteres)")
        marker = TODO_RE.search(body)
        if marker:
            add("content", "error", f"marcador pendiente {marker.group(0)!r} en la nota")

    try:
        snippets = extract_snippets(text)
    except ValueError as exc:
        snippets = []
        add("snippets", "error", str(exc))

    if snippets:
        selected = find_engine(engine)
        if selected is None:
            requested = engine or os.environ.get("LATEXKB_TEX_ENGINE")
            detail = f" ({requested!r} no disponible)" if requested else ""
            add(
                "snippets",
                "error",
                f"{len(snippets)} snippet(s) LaTeX sin motor TeX{detail}: "
                f"instala uno de {', '.join(ENGINES)} o define LATEXKB_TEX_ENGINE",
            )
        else:
            with tempfile.TemporaryDirectory(prefix="latexkb-note-") as tmp:
                base = Path(tmp)
                for snippet in snippets:
                    workdir = base / f"snippet-{snippet['index']}"
                    workdir.mkdir()
                    ok, detail = compile_snippet(selected, snippet["code"], workdir)
                    data["snippets"].append(
                        {
                            "index": snippet["index"],
                            "line": snippet["line"],
                            "lang": snippet["lang"],
                            "engine": Path(selected).name,
                            "ok": ok,
                            "detail": detail,
                        }
                    )
                    if not ok:
                        add(
                            "snippets",
                            "error",
                            f"snippet de la línea {snippet['line']} no compila",
                        )
    return _finish(data)


def _render_reference(meta: dict, body: str, note_rel: str) -> str:
    """Frontmatter canónico de referencia: sin estado interno, con procedencia."""
    ordered: dict = {}
    for key in ("id", "title", "sources", "last_verified", "license"):
        if key in meta:
            ordered[key] = meta[key]
    for key, value in meta.items():
        if key in ordered or key in ("status", "target", "promoted_from"):
            continue
        ordered[key] = value
    ordered["promoted_from"] = note_rel
    lines = ["---"]
    for key, value in ordered.items():
        lines.append(f"{key}: {_scalar(value)}")
    lines.append("---")
    return "\n".join(lines) + "\n\n" + body.strip() + "\n"


def _scalar(value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(_scalar(item) for item in value) + "]"
    text = str(value)
    if (
        not text
        or text in ("true", "false", "null")
        or re.search(r"[:#\[\]{},]", text)
        or text != text.strip()
    ):
        return '"' + text.replace('"', '\\"') + '"'
    return text


def promote(
    cfg: config.Config,
    note: str | Path,
    dry_run: bool = False,
    engine: str | None = None,
) -> dict:
    """Revisa y, solo si todo pasa, publica en references/ el snapshot revisado."""
    path = resolve_note(cfg, note)
    try:
        snapshot = path.read_text(encoding="utf-8")
    except OSError:
        snapshot = None
    data = review(cfg, note, engine=engine, text=snapshot)
    data["promoted"] = False
    data["dry_run"] = dry_run
    if not data["ok"]:
        return data
    if snapshot is None:
        data["findings"].append(
            {
                "check": "promote",
                "severity": "error",
                "message": "no se pudo retener el contenido revisado",
            }
        )
        return _finish(data)

    target = cfg.root / "references" / data["target"]
    if dry_run:
        return data
    try:
        meta, body = frontmatter.split_frontmatter(snapshot)
        rendered = _render_reference(meta, body, _relative(cfg, path))
        target.parent.mkdir(parents=True, exist_ok=True)
        _write_new(target, rendered)
    except FileExistsError:
        data["findings"].append(
            {
                "check": "promote",
                "severity": "error",
                "message": f"ya existe references/{data['target']}: no se sobrescribe",
            }
        )
        return _finish(data)
    except (OSError, frontmatter.FrontmatterError) as exc:
        data["findings"].append(
            {"check": "promote", "severity": "error", "message": f"no se pudo escribir: {exc}"}
        )
        return _finish(data)
    data["promoted"] = True
    data["written"] = target.relative_to(cfg.root).as_posix()
    return data


def _write_new(target: Path, text: str) -> None:
    """Crea el destino en exclusiva: no sobrescribe ni sigue symlinks."""
    if target.is_symlink():
        raise OSError(f"{target.name} es un symlink: no se escribe a través de él")
    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
    except BaseException:
        target.unlink(missing_ok=True)
        raise


def list_notes(cfg: config.Config) -> dict:
    """Inventario de notas con estado declarado y si ya tienen destino."""
    rows: list[dict] = []
    if cfg.notes_dir.is_dir():
        for path in sorted(cfg.notes_dir.rglob("*.md")):
            if path.name == "README.md":
                continue
            row = {
                "note": _relative(cfg, path),
                "title": "",
                "status": "",
                "target": path.name,
                "promoted": False,
            }
            try:
                meta = frontmatter.parse(path.read_text(encoding="utf-8"))
            except (frontmatter.FrontmatterError, OSError):
                row["status"] = "invalid"
            else:
                row["title"] = str(meta.get("title", ""))
                row["status"] = str(meta.get("status", ""))
                row["target"] = str(meta.get("target", "")).strip() or path.name
            row["promoted"] = (cfg.root / "references" / str(row["target"])).exists()
            rows.append(row)
    return {"notes": len(rows), "rows": rows}


def _finish(data: dict) -> dict:
    errors = sum(1 for item in data["findings"] if item["severity"] == "error")
    warnings = sum(1 for item in data["findings"] if item["severity"] == "warn")
    data["errors"] = errors
    data["warnings"] = warnings
    data["ok"] = errors == 0
    return data
