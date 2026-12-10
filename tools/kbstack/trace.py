"""Trazabilidad: un run_id por comando y eventos JSONL en .kb/events.jsonl."""

from __future__ import annotations

import json
import secrets
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from . import config


@dataclass
class Trace:
    """Evento de ejecución en curso."""

    cfg: config.Config
    command: str
    args: dict
    run_id: str
    started: float
    started_at: str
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
            "command": self.command,
            "args": self.args,
            "status": status,
            "duration_ms": round((time.monotonic() - self.started) * 1000, 3),
            **self.extra,
            **fields,
        }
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
        args=args,
        run_id=new_run_id(),
        started=time.monotonic(),
        started_at=config.iso_now(),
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
