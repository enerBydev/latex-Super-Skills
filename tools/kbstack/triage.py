"""Triage de inbox: clasifica reportes, los enlaza con issues existentes y
cierra solo lo procesado explícitamente.

Nunca crea ni cierra issues: solo lee un snapshot (`gh issue list --json ...`)
y registra a qué issue, fuente o referencia se resolvió cada reporte.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from . import config, registry


class TriageError(RuntimeError):
    """El triage no puede continuar (snapshot inválido, reporte ausente…)."""


META_RE = re.compile(r"^-\s*([a-z_]+):\s*(.+)$")
ISSUE_HASH_RE = re.compile(r"#(\d{1,4})\b")
ISSUE_WORD_RE = re.compile(r"\bissue\s+#?(\d{1,4})\b", re.IGNORECASE)
ISSUE_KEY_RE = re.compile(r"\b([A-Z]{2,4}-\d{1,4})\b")
REFERENCE_RE = re.compile(r"\breferences/([A-Za-z0-9._-]+\.md)\b")
TOKEN_RE = re.compile(r"[a-z0-9]+")

MIN_CANDIDATE_SCORE = 2
MAX_CANDIDATES = 3

_STOPWORDS = {
    "para", "como", "con", "los", "las", "del", "que", "una", "uno", "unos", "unas",
    "por", "sin", "sobre", "desde", "hasta", "donde", "cuando", "este", "esta",
    "estos", "estas", "mas", "pero", "porque", "todo", "toda", "todos", "todas",
    "hay", "fue", "ser", "son", "hace", "the", "and", "for", "with", "from", "that",
    "this", "into", "not", "are", "was", "were", "has", "have", "its", "can", "will",
}


@dataclass(frozen=True)
class Report:
    """Reporte de inbox/ parseado."""

    name: str
    path: Path
    kind: str
    created: str
    run_id: str
    command: str
    summary: str
    body: str
    sha256: str


@dataclass(frozen=True)
class Issue:
    """Issue existente leída de un snapshot de GitHub."""

    number: int
    title: str
    state: str = "OPEN"
    labels: tuple[str, ...] = ()
    url: str = ""

    @property
    def key(self) -> str:
        return self.title.split(":", 1)[0].strip() if ":" in self.title else ""


# --------------------------------------------------------------------------- #
# Reportes de inbox
# --------------------------------------------------------------------------- #


def pending(cfg: config.Config) -> list[Report]:
    """Reportes pendientes (todo *.md de inbox/, en orden estable)."""
    if not cfg.inbox_dir.is_dir():
        return []
    return [parse_report(path) for path in sorted(cfg.inbox_dir.glob("*.md")) if path.is_file()]


def parse_report(path: Path) -> Report:
    """Parsea el Markdown de un reporte tolerando formatos incompletos."""
    text = path.read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    body_lines: list[str] = []
    in_description = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("## descripci"):
            in_description = True
            continue
        if in_description:
            body_lines.append(line)
            continue
        match = META_RE.match(stripped)
        if match:
            meta[match.group(1)] = match.group(2).strip()
    body = "\n".join(body_lines).strip() or text.strip()
    summary = next((line.strip() for line in body.splitlines() if line.strip()), path.stem)
    if len(summary) > 160:
        summary = summary[:157] + "..."
    return Report(
        name=path.name,
        path=path,
        kind=(meta.get("tipo") or "unknown").lower(),
        created=meta.get("fecha", ""),
        run_id=meta.get("run_id", ""),
        command=meta.get("comando", ""),
        summary=summary,
        body=body,
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )


# --------------------------------------------------------------------------- #
# Snapshot de issues (solo lectura: nunca crea ni cierra issues)
# --------------------------------------------------------------------------- #


def issues_from_data(data) -> list[Issue]:
    """Convierte el JSON de `gh issue list --json ...` en Issues ordenadas."""
    if isinstance(data, dict):
        data = data.get("issues", [])
    if not isinstance(data, list):
        raise TriageError("el snapshot de issues debe ser una lista JSON")
    issues: list[Issue] = []
    for item in data:
        if not isinstance(item, dict) or "number" not in item:
            raise TriageError(f"issue inválida en el snapshot: {item!r}")
        labels = item.get("labels") or []
        names = tuple(
            str(label.get("name", "")) if isinstance(label, dict) else str(label)
            for label in labels
        )
        issues.append(
            Issue(
                number=int(item["number"]),
                title=str(item.get("title", "")),
                state=str(item.get("state", "OPEN")).upper(),
                labels=names,
                url=str(item.get("url", "")),
            )
        )
    return sorted(issues, key=lambda issue: issue.number)


def load_issues(path: Path) -> list[Issue]:
    """Carga un snapshot JSON de issues desde disco."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TriageError(f"no se pudo leer el snapshot {path}: {exc}") from exc
    return issues_from_data(data)


def github_issues(cfg: config.Config, limit: int = 200) -> list[Issue]:
    """Consulta las issues existentes con gh (solo lectura)."""
    command = [
        "gh", "issue", "list", "--limit", str(limit), "--state", "all",
        "--json", "number,title,state,labels,url",
    ]
    try:
        proc = subprocess.run(
            command, cwd=cfg.root, capture_output=True, text=True, timeout=60, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise TriageError(f"no se pudo ejecutar gh: {exc}") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise TriageError(f"gh issue list falló: {detail or proc.returncode}")
    try:
        return issues_from_data(json.loads(proc.stdout))
    except json.JSONDecodeError as exc:
        raise TriageError(f"gh devolvió JSON inválido: {exc}") from exc


def snapshot_path(cfg: config.Config) -> Path:
    return cfg.reports_dir / "triage" / "issues.json"


def write_issues_snapshot(cfg: config.Config, issues: list[Issue]) -> Path:
    """Guarda el snapshot para que resolve pueda verificar sin red."""
    path = snapshot_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [
        {
            "number": issue.number,
            "title": issue.title,
            "state": issue.state,
            "labels": [{"name": name} for name in issue.labels],
            "url": issue.url,
        }
        for issue in issues
    ]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def cached_issues(cfg: config.Config) -> list[Issue] | None:
    path = snapshot_path(cfg)
    return load_issues(path) if path.is_file() else None


# --------------------------------------------------------------------------- #
# Clasificación
# --------------------------------------------------------------------------- #


def _tokens(text: str) -> set[str]:
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    tokens = set()
    for token in TOKEN_RE.findall(plain):
        if token in _STOPWORDS or token.isdigit() or len(token) < 3:
            continue
        if len(token) > 4 and token.endswith("s"):
            token = token[:-1]
        tokens.add(token)
    return tokens


def issue_tokens(issue: Issue) -> set[str]:
    """Tokens del título sin el prefijo de clave (KB-005, IF-001…)."""
    title = issue.title.split(":", 1)[1] if ":" in issue.title else issue.title
    return _tokens(title)


def explicit_issue_numbers(text: str, issues: list[Issue]) -> list[int]:
    """Issues citadas explícitamente (#12, 'issue 12' o KB-005)."""
    known = {issue.number for issue in issues}
    by_key = {issue.key.upper(): issue.number for issue in issues if issue.key}
    numbers: list[int] = []
    for match in ISSUE_HASH_RE.findall(text):
        numbers.append(int(match))
    for match in ISSUE_WORD_RE.findall(text):
        numbers.append(int(match))
    for match in ISSUE_KEY_RE.findall(text):
        number = by_key.get(match.upper())
        if number is not None:
            numbers.append(number)
    return sorted({number for number in numbers if number in known})


def candidates(text: str, issues: list[Issue]) -> list[dict]:
    """Issues parecidas por solapamiento de términos, marcadas como pistas."""
    wanted = _tokens(text)
    ranked: list[tuple[int, Issue, list[str]]] = []
    for issue in issues:
        shared = sorted(wanted & issue_tokens(issue))
        if len(shared) >= MIN_CANDIDATE_SCORE:
            ranked.append((len(shared), issue, shared))
    ranked.sort(key=lambda item: (-item[0], item[1].number))
    return [
        {
            "number": issue.number,
            "title": issue.title,
            "state": issue.state,
            "score": score,
            "terms": terms,
        }
        for score, issue, terms in ranked[:MAX_CANDIDATES]
    ]


def source_hints(text: str, sources: list[registry.Source]) -> list[str]:
    lowered = text.lower()
    hints = []
    for source in sources:
        if re.search(rf"(?<![\w-]){re.escape(source.id)}(?![\w-])", lowered):
            hints.append(source.id)
    return sorted(hints)


def reference_hints(cfg: config.Config, text: str) -> list[str]:
    root = cfg.root / "references"
    if not root.is_dir():
        return []
    existing = {path.name: path for path in root.glob("*.md")}
    found = set()
    for name in REFERENCE_RE.findall(text):
        if name in existing:
            found.add(f"references/{name}")
    for name in existing:
        if name in text:
            found.add(f"references/{name}")
    return sorted(found)


def classify_report(
    cfg: config.Config,
    report: Report,
    issues: list[Issue],
    sources: list[registry.Source],
) -> dict:
    """Clasifica un reporte sin inventar enlaces: solo citas y pistas."""
    by_number = {issue.number: issue for issue in issues}
    explicit = [by_number[number] for number in explicit_issue_numbers(report.body, issues)]
    related = candidates(report.body, issues)
    source_refs = source_hints(report.body, sources)
    reference_refs = reference_hints(cfg, report.body)

    if report.kind == "source":
        recommended = "source"
        options = ["source", "issue"]
        reason = "reporte de fuente: añadir o actualizar el registry"
        if source_refs:
            reason += f" (ya registrada: {', '.join(source_refs)})"
    elif report.kind == "error":
        recommended = "issue"
        options = ["issue"]
        reason = "error reproducible: se resuelve con una issue de bug"
    elif report.kind == "idea":
        recommended = "issue"
        options = ["issue", "discard"]
        reason = "idea: issue de feature o descarte con motivo"
    elif report.kind == "gap":
        options = ["issue", "reference", "source"]
        if reference_refs:
            recommended = "reference"
            reason = f"menciona referencias existentes: {', '.join(reference_refs)}"
        elif source_refs:
            recommended = "source"
            reason = f"menciona fuentes registradas: {', '.join(source_refs)}"
        elif explicit:
            recommended = "issue"
            reason = "cita issues existentes: " + ", ".join(f"#{i.number}" for i in explicit)
        elif related:
            recommended = "issue"
            reason = (
                "sin cita explícita; hay issues candidatas por términos: "
                + ", ".join(f"#{c['number']}" for c in related)
            )
        else:
            recommended = "needs-human"
            reason = (
                "sin issue, fuente ni referencia relacionada: decidir si toca "
                "nueva referencia, nueva fuente o issue"
            )
    else:
        recommended = "needs-human"
        options = ["issue", "reference", "source", "discard"]
        reason = "tipo desconocido: revisar a mano"

    return {
        "report": report.name,
        "kind": report.kind,
        "created": report.created,
        "run_id": report.run_id,
        "summary": report.summary,
        "sha256": report.sha256,
        "explicit_issues": [
            {"number": issue.number, "title": issue.title, "state": issue.state}
            for issue in explicit
        ],
        "candidates": related,
        "source_hints": source_refs,
        "reference_hints": reference_refs,
        "recommended": recommended,
        "options": options,
        "reason": reason,
    }


def build_plan(cfg: config.Config, issues: list[Issue]) -> dict:
    """Plan de triage: pendientes clasificados y resumen."""
    sources = registry.load_registry(cfg)
    entries = [classify_report(cfg, report, issues, sources) for report in pending(cfg)]
    summary = Counter(entry["recommended"] for entry in entries)
    return {
        "generated_at": config.iso_now(),
        "inbox": cfg.inbox_dir.relative_to(cfg.root).as_posix(),
        "pending": len(entries),
        "issues": {
            "snapshot": len(issues),
            "by_state": dict(sorted(Counter(issue.state for issue in issues).items())),
        },
        "summary": dict(sorted(summary.items())),
        "reports": entries,
    }


# --------------------------------------------------------------------------- #
# Artefactos
# --------------------------------------------------------------------------- #


def artifacts_dir(cfg: config.Config) -> Path:
    return cfg.reports_dir / "triage"


def render_markdown(plan: dict) -> str:
    lines = [
        "# Triage de inbox",
        "",
        f"- generado: {plan['generated_at']}",
        f"- pendientes: {plan['pending']}",
        (f"- issues en snapshot: {plan['issues']['snapshot']}"
         f" ({', '.join(f'{k}={v}' for k, v in plan['issues']['by_state'].items()) or 'sin snapshot'})"),
        "",
        "## Resumen",
        "",
    ]
    if not plan["reports"]:
        lines += ["Inbox vacío: no hay reportes pendientes.", ""]
    else:
        lines += [
            "| Reporte | Tipo | Recomendación | Issues citadas | Candidatas |",
            "|---|---|---|---|---|",
        ]
        for entry in plan["reports"]:
            cited = ", ".join(f"#{i['number']}" for i in entry["explicit_issues"]) or "—"
            cands = ", ".join(f"#{c['number']} ({c['score']})" for c in entry["candidates"]) or "—"
            lines.append(
                f"| `{entry['report']}` | {entry['kind']} | {entry['recommended']} "
                f"| {cited} | {cands} |"
            )
        lines += ["", "## Detalle", ""]
        for entry in plan["reports"]:
            lines += [
                f"### `{entry['report']}`",
                "",
                f"- resumen: {entry['summary']}",
                f"- recomendación: **{entry['recommended']}** — {entry['reason']}",
                f"- opciones válidas: {', '.join(entry['options'])}",
                f"- sha256: `{entry['sha256']}`",
            ]
            if entry["explicit_issues"]:
                lines.append(
                    "- issues citadas: "
                    + ", ".join(
                        f"#{i['number']} {i['title']} ({i['state']})"
                        for i in entry["explicit_issues"]
                    )
                )
            if entry["candidates"]:
                lines.append(
                    "- candidatas (solo pistas): "
                    + ", ".join(
                        f"#{c['number']} {c['title']} [{', '.join(c['terms'])}]"
                        for c in entry["candidates"]
                    )
                )
            if entry["source_hints"]:
                lines.append("- fuentes mencionadas: " + ", ".join(entry["source_hints"]))
            if entry["reference_hints"]:
                lines.append("- referencias mencionadas: " + ", ".join(entry["reference_hints"]))
            lines.append("")
    lines += [
        "## Para el orquestador",
        "",
        "Para cerrar un reporte, enlázalo explícitamente y muévelo fuera del inbox:",
        "",
        "```bash",
        "latexkb triage resolve <reporte> --as issue --issue <n> --issues <snapshot.json>",
        "latexkb triage resolve <reporte> --as source --source <id> --note \"motivo\"",
        "latexkb triage resolve <reporte> --as reference --reference references/<archivo>.md",
        "latexkb triage resolve <reporte> --as discard --note \"motivo\"",
        "```",
        "",
        "El triage no crea ni cierra issues: si un reporte no encaja en ninguna",
        "existente, el orquestador decide si abrir una issue, una referencia o una fuente.",
        "",
    ]
    return "\n".join(lines)


def write_plan(cfg: config.Config, plan: dict) -> dict:
    """Escribe el plan JSON y el informe Markdown; devuelve rutas relativas."""
    out = artifacts_dir(cfg)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "triage.json"
    md_path = out / "triage.md"
    json_path.write_text(
        json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    md_path.write_text(render_markdown(plan), encoding="utf-8")
    return {
        "json": json_path.relative_to(cfg.root).as_posix(),
        "markdown": md_path.relative_to(cfg.root).as_posix(),
    }


# --------------------------------------------------------------------------- #
# Cierre explícito
# --------------------------------------------------------------------------- #


def ledger_path(cfg: config.Config) -> Path:
    return artifacts_dir(cfg) / "ledger.jsonl"


def read_ledger(cfg: config.Config) -> list[dict]:
    path = ledger_path(cfg)
    if not path.is_file():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entries.append(json.loads(line))
    return entries


def _append_ledger(cfg: config.Config, entry: dict) -> None:
    path = ledger_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def _validated_target(
    cfg: config.Config,
    disposition: str,
    *,
    issue: int | None,
    source: str | None,
    reference: str | None,
    note: str,
    issues: list[Issue] | None,
) -> tuple[str, dict]:
    if disposition == "issue":
        if issue is None:
            raise TriageError("--as issue requiere --issue N")
        if issues is None:
            raise TriageError(
                "para enlazar una issue hace falta un snapshot verificado "
                "(--issues FILE o --github)"
            )
        match = next((item for item in issues if item.number == int(issue)), None)
        if match is None:
            raise TriageError(f"la issue #{issue} no existe en el snapshot")
        return f"#{match.number}", {
            "issue_title": match.title,
            "issue_state": match.state,
            "issue_url": match.url,
        }
    if disposition == "source":
        if not source:
            raise TriageError("--as source requiere --source ID")
        known = {item.id for item in registry.load_registry(cfg)}
        if source not in known:
            raise TriageError(f"la fuente {source!r} no está en el registry")
        return source, {}
    if disposition == "reference":
        if not reference:
            raise TriageError("--as reference requiere --reference RUTA")
        target = (cfg.root / reference).resolve()
        references_root = (cfg.root / "references").resolve()
        if not target.is_relative_to(references_root):
            raise TriageError("la referencia debe vivir bajo references/")
        if not target.is_file():
            raise TriageError(f"no existe la referencia {reference}")
        return target.relative_to(cfg.root.resolve()).as_posix(), {}
    if disposition == "discard":
        if not note.strip():
            raise TriageError("descartar un reporte requiere --note con el motivo")
        return "", {}
    raise TriageError(f"destino inválido: {disposition!r}")


def resolve(
    cfg: config.Config,
    report_name: str,
    disposition: str,
    *,
    issue: int | None = None,
    source: str | None = None,
    reference: str | None = None,
    note: str = "",
    issues: list[Issue] | None = None,
) -> dict:
    """Cierra un reporte con destino explícito y lo registra en el ledger.

    El reporte sale de inbox/ hacia inbox/processed/ y queda trazado con su
    sha256. No toca GitHub: las issues solo se verifican contra el snapshot.
    """
    name = Path(report_name).name
    path = cfg.inbox_dir / name
    if not path.is_file():
        raise TriageError(f"reporte no encontrado en inbox: {name}")
    report = parse_report(path)
    note = note.strip()
    target, extra = _validated_target(
        cfg,
        disposition,
        issue=issue,
        source=source,
        reference=reference,
        note=note,
        issues=issues,
    )

    processed = cfg.inbox_dir / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    destination = processed / name
    if destination.exists():
        destination = processed / f"{path.stem}-{report.sha256[:8]}{path.suffix}"
    path.rename(destination)

    entry = {
        "resolved_at": config.iso_now(),
        "report": name,
        "sha256": report.sha256,
        "kind": report.kind,
        "disposition": disposition,
        "target": target,
        "note": note,
        "archived": destination.relative_to(cfg.root).as_posix(),
        **extra,
    }
    try:
        _append_ledger(cfg, entry)
    except OSError:
        # Sin ledger no hay cierre: el reporte vuelve al inbox para reintentar.
        destination.rename(path)
        raise
    return entry