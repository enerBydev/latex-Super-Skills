"""Trazabilidad y métricas."""

from __future__ import annotations

import json

import pytest

from kbstack import metrics, trace


def test_trace_records_event(cfg):
    with trace.run(cfg, "demo", {"x": 1}) as run_trace:
        run_trace.extra["count"] = 2
    events = trace.read_events(cfg, last=1)
    assert len(events) == 1
    event = events[0]
    assert event["command"] == "demo"
    assert event["status"] == "ok"
    assert event["count"] == 2
    assert event["run_id"]
    assert event["duration_ms"] >= 0


def test_trace_records_error(cfg):
    with pytest.raises(RuntimeError):
        with trace.run(cfg, "boom", {}):
            raise RuntimeError("fallo de prueba")
    event = trace.read_events(cfg)[-1]
    assert event["status"] == "error"
    assert "RuntimeError" in event["error"]


def test_read_events_ignores_corrupt_lines(cfg):
    path = cfg.state_dir / "events.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{"command": "ok"}\nno-es-json\n', encoding="utf-8")
    events = trace.read_events(cfg)
    assert len(events) == 1


def test_metrics_snapshot(cfg, conn):
    data = metrics.collect(cfg, conn)
    assert data["version"] == "0.1.0"
    assert data["sources"]["registered"] == 3
    assert data["sources"]["by_kind"]["book"] == 1
    assert data["sources"]["by_state"]["pointer"] == 1
    assert data["sources"]["by_state"]["local"] == 1
    assert data["index"]["documents"] == 2
    assert data["index_bytes"] >= 0
    assert data["eval"]["status"] == "not-run"


def test_metrics_write(cfg, conn):
    data = metrics.collect(cfg, conn)
    relative = metrics.write(cfg, data)
    path = cfg.root / relative
    assert path.is_file()
    assert json.loads(path.read_text(encoding="utf-8"))["sources"]["registered"] == 3
