"""Trazabilidad: un run_id por comando y eventos JSONL en .kb/events.jsonl."""

from __future__ import annotations

import json
import os
import re
import secrets
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from . import config

AGENT_ENV = "LATEXKB_AGENT"
AGENT_UNKNOWN = "unknown"
AGENT_MAX_LEN = 64
_AGENT_RE = re.compile(r"[^a-z0-9._-]+")
_AGENT_DASHES_RE = re.compile(r"-{2,}")
_SAFE_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
# Nunca se persisten argumentos libres: consultas, documentos, mensajes o rutas.
SENSITIVE_ARG_KEYS = frozenset(
    {
        "query", "message", "doc_id", "section", "root", "url", "path",
        "text", "content", "title", "error", "document", "snippet",
    }
)
_SAFE_STRING_ARG_KEYS = frozenset({"kind"})
_SAFE_LIST_ARG_KEYS = frozenset({"source"})
_MAX_ARGS = 32


def normalize_agent(value: object) -> str:
    """Etiqueta de agente en slug ASCII, sin emails ni rutas personales.

    Es la única etiqueta que se guarda en las trazas. Los valores vacíos,
    inválidos o con apariencia de email se agrupan como ``unknown``.
    """
    if value is None:
        return AGENT_UNKNOWN
    text = str(value).strip()
    if not text or "@" in text:
        return AGENT_UNKNOWN
    if text.startswith(("/", "~")) or "\\" in text:
        text = Path(text.replace("\\", "/")).name
    slug = _AGENT_RE.sub("-", text.lower())
    slug = _AGENT_DASHES_RE.sub("-", slug).strip("-._")
    slug = slug[:AGENT_MAX_LEN].strip("-._")
    return slug or AGENT_UNKNOWN


def agent_label() -> str:
    """Lee y normaliza LATEXKB_AGENT en cada ejecución."""
    return normalize_agent(os.environ.get(AGENT_ENV))


def sanitize_args(args: dict | None) -> dict:
    """Conserva solo flags y conteos: descarta texto libre y datos sensibles."""
    clean: dict = {}
    for key, value in (args or {}).items():
        if len(clean) >= _MAX_ARGS or not isinstance(key, str) or key in SENSITIVE_ARG_KEYS:
            continue
        key = key[:32]
        if isinstance(value, bool):
            clean[key] = value
        elif isinstance(value, int):
            clean[key] = value
        elif isinstance(value, float):
            clean[key] = round(value, 3)
        elif isinstance(value, str):
            if key in _SAFE_STRING_ARG_KEYS and _SAFE_TOKEN_RE.match(value):
                clean[key] = value[:64]
        elif isinstance(value, (list, tuple)) and key in _SAFE_LIST_ARG_KEYS:
            tokens = [str(item)[:64] for item in value if _SAFE_TOKEN_RE.match(str(item))]
            if tokens:
                clean[key] = tokens[:_MAX_ARGS]
    return clean


@dataclass
class Trace:
    """Evento de ejecución en curso."""

    cfg: config.Config
    command: str
    args: dict
    run_id: str
    started: float
    started_at: str
    agent: str = AGENT_UNKNOWN
    extra: dict = field(default_factory=dict)
    finished: bool = False

    @property
    def path(self) -> Path:
        return self.cfg.state_dir / "events.jsonl"

    def record(self, status: str = "ok", **fields) -> None:
        """Cierra el evento una sola vez y lo anexa al log."""
        if self.finished:
            return
        self.finished = True
        event = {
            "ts": config.iso_now(),
            "run_id": self.run_id,
            "agent": self.agent,
            "command": self.command,
            "args": self.args,
            "status": status,
            "duration_ms": round((time.monotonic() - self.started) * 1000, 3),
            **self.extra,
            **fields,
        }
        if isinstance(event.get("error"), str):
            event["error"] = event["error"].replace("\n", " ")[:240]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")


def new_run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{secrets.token_hex(3)}"


@contextmanager
def run(cfg: config.Config, command: str, args: dict) -> Iterator[Trace]:
    """Context manager que garantiza un evento incluso si hay excepción."""
    trace = Trace(
        cfg=cfg,
        command=command,
        args=sanitize_args(args),
        run_id=new_run_id(),
        started=time.monotonic(),
        started_at=config.iso_now(),
        agent=agent_label(),
    )
    try:
        yield trace
    except Exception as exc:  # noqa: BLE001 - se traza y se re-propaga
        trace.record(status="error", error=f"{type(exc).__name__}: {exc}")
        raise
    else:
        trace.record(status="ok")


def read_events(cfg: config.Config, last: int | None = None) -> list[dict]:
    """Lee eventos tolerando líneas corruptas (log append-only)."""
    path = cfg.state_dir / "events.jsonl"
    if not path.is_file():
        return []
    events: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
    return events[-last:] if last else events
