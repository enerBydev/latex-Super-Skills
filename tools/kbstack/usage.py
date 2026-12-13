"""Métricas de uso por agente derivadas de `.kb/events.jsonl`.

Solo se leen etiquetas y números: nunca `args`, consultas, documentos ni
mensajes de error. Los eventos antiguos (sin `agent` o sin conteos) se
agrupan de forma explícita para no confundirlos con datos medidos.
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime, timedelta, timezone

from . import config, trace

STATUSES = ("ok", "error", "fail", "interrupted")
RETRIEVAL_COMMANDS = frozenset({"search", "get", "cite"})
_RELATIVE_WINDOW_RE = re.compile(r"^(\d+)([mhdw])$")
_UNITS = {
    "m": timedelta(minutes=1),
    "h": timedelta(hours=1),
    "d": timedelta(days=1),
    "w": timedelta(weeks=1),
}


def parse_since(value: str | None, now: datetime | None = None) -> datetime | None:
    """Ventana ISO-8601 o relativa (`7d`, `24h`, `30m`, `2w`)."""
    if not value:
        return None
    text = str(value).strip().lower()
    match = _RELATIVE_WINDOW_RE.match(text)
    if match:
        base = now or config.utc_now()
        try:
            return base - _UNITS[match.group(2)] * int(match.group(1))
        except OverflowError as exc:
            raise ValueError(f"ventana fuera de rango: {value!r}") from exc
    parsed = config.parse_iso(value)
    if parsed is None:
        raise ValueError(
            f"ventana inválida: {value!r} (usa ISO-8601 o una relativa: 7d, 24h, 30m)"
        )
    return _aware(parsed)


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _number(value: object) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
        return float(value)
    return None


def _count(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def event_view(event: dict) -> dict:
    """Proyección segura de un evento: sin args, errores ni texto libre."""
    command = event.get("command")
    command = command.strip()[:32] if isinstance(command, str) and command.strip() else "unknown"
    status = event.get("status")
    status = status if status in STATUSES else "unknown"
    ts = config.parse_iso(event.get("ts")) if isinstance(event.get("ts"), str) else None
    duration = _number(event.get("duration_ms"))
    results = _count(event.get("results"))
    empty = event.get("empty")
    if isinstance(empty, bool):
        empty_flag: bool | None = empty
    elif results is not None:
        empty_flag = results == 0
    else:
        empty_flag = None
    return {
        "agent": trace.normalize_agent(event.get("agent")),
        "legacy_agent": not event.get("agent"),
        "command": command,
        "status": status,
        "ts": _aware(ts) if ts is not None else None,
        "duration_ms": duration,
        "empty": empty_flag,
        "documents": _count(event.get("documents")),
        "chunks": _count(event.get("chunks")),
    }


def _percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * weight


def _time_stats(durations: list[float]) -> dict:
    if not durations:
        return {
            "count": 0, "total_ms": 0.0, "avg_ms": None,
            "p50_ms": None, "p95_ms": None, "max_ms": None,
        }
    total = sum(durations)
    return {
        "count": len(durations),
        "total_ms": round(total, 3),
        "avg_ms": round(total / len(durations), 3),
        "p50_ms": round(_percentile(durations, 0.50), 3),
        "p95_ms": round(_percentile(durations, 0.95), 3),
        "max_ms": round(max(durations), 3),
    }


class _Bucket:
    """Acumulador interno de un agente, comando o día."""

    def __init__(self) -> None:
        self.statuses: Counter = Counter()
        self.durations: list[float] = []
        self.commands: Counter = Counter()
        self.searches = 0
        self.searches_empty = 0
        self.searches_with_results = 0
        self.searches_unmeasured = 0
        self.searches_failed = 0
        self.documents = 0
        self.chunks = 0
        self.documents_measured = 0
        self.documents_unmeasured = 0
        self.first_seen: datetime | None = None
        self.last_seen: datetime | None = None

    def add(self, view: dict) -> None:
        self.statuses[view["status"]] += 1
        self.commands[view["command"]] += 1
        if view["duration_ms"] is not None:
            self.durations.append(view["duration_ms"])
        if view["ts"] is not None:
            self.first_seen = view["ts"] if self.first_seen is None else min(self.first_seen, view["ts"])
            self.last_seen = view["ts"] if self.last_seen is None else max(self.last_seen, view["ts"])
        if view["command"] == "search":
            self.searches += 1
            if view["status"] != "ok":
                self.searches_failed += 1
            elif view["empty"] is None:
                self.searches_unmeasured += 1
            elif view["empty"]:
                self.searches_empty += 1
            else:
                self.searches_with_results += 1
        if view["command"] in RETRIEVAL_COMMANDS and view["status"] == "ok":
            if view["documents"] is None:
                self.documents_unmeasured += 1
            else:
                self.documents_measured += 1
                self.documents += view["documents"]
                self.chunks += view["chunks"] or 0

    def finish(self) -> dict:
        events = sum(self.statuses.values())
        measured = self.searches_empty + self.searches_with_results
        return {
            "events": events,
            "ok": self.statuses.get("ok", 0),
            "error": self.statuses.get("error", 0),
            "fail": self.statuses.get("fail", 0),
            "interrupted": self.statuses.get("interrupted", 0),
            "unknown_status": self.statuses.get("unknown", 0),
            "duration_ms": _time_stats(self.durations),
            "searches": {
                "events": self.searches,
                "empty": self.searches_empty,
                "with_results": self.searches_with_results,
                "unmeasured": self.searches_unmeasured,
                "failed": self.searches_failed,
                "empty_rate": round(self.searches_empty / measured, 3) if measured else None,
            },
            "documents": {
                "retrieved": self.documents,
                "chunks": self.chunks,
                "events_measured": self.documents_measured,
                "events_unmeasured": self.documents_unmeasured,
            },
            "commands": dict(sorted(self.commands.items())),
            "first_seen": _iso(self.first_seen),
            "last_seen": _iso(self.last_seen),
        }


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def aggregate(
    events: list[dict],
    since: str | None = None,
    agent: str | None = None,
    command: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Agrega uso por agente, comando y día sin exponer contenido."""
    cutoff = parse_since(since, now=now)
    agent_filter = trace.normalize_agent(agent) if agent else None
    command_filter = command.strip()[:32] if command else None
    totals = _Bucket()
    agents: dict[str, _Bucket] = {}
    commands: dict[str, _Bucket] = {}
    days: dict[str, _Bucket] = {}
    matched = 0
    legacy = 0
    unknown_agent = 0
    undated = 0
    invalid = 0
    for event in events:
        if not isinstance(event, dict):
            invalid += 1
            continue
        view = event_view(event)
        if cutoff is not None:
            if view["ts"] is None:
                undated += 1
                continue
            if view["ts"] < cutoff:
                continue
        if agent_filter is not None and view["agent"] != agent_filter:
            continue
        if command_filter is not None and view["command"] != command_filter:
            continue
        matched += 1
        legacy += 1 if view["legacy_agent"] else 0
        unknown_agent += 1 if view["agent"] == trace.AGENT_UNKNOWN else 0
        totals.add(view)
        agents.setdefault(view["agent"], _Bucket()).add(view)
        commands.setdefault(view["command"], _Bucket()).add(view)
        if view["ts"] is not None:
            day = view["ts"].astimezone(timezone.utc).strftime("%Y-%m-%d")
            days.setdefault(day, _Bucket()).add(view)
    return {
        "generated_at": config.iso_now(),
        "filters": {
            "since": since,
            "agent": agent_filter,
            "command": command_filter,
        },
        "source": {
            "events_read": len(events),
            "events_matched": matched,
            "legacy_without_agent": legacy,
            "unknown_agent": unknown_agent,
            "undated_excluded": undated,
            "invalid_events": invalid,
        },
        "totals": totals.finish(),
        "agents": {name: bucket.finish() for name, bucket in sorted(agents.items())},
        "commands": {name: bucket.finish() for name, bucket in sorted(commands.items())},
        "days": {name: bucket.finish() for name, bucket in sorted(days.items())},
    }
