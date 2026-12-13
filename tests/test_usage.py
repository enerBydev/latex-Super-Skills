"""Métricas de uso por agente derivadas de trazas."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from kbstack import trace, usage


def _event(**overrides):
    base = {
        "ts": "2026-12-13T10:00:00Z",
        "run_id": "run-1",
        "agent": "agent-a",
        "command": "search",
        "args": {"limit": 8},
        "status": "ok",
        "duration_ms": 12.5,
    }
    base.update(overrides)
    return base


def _write_events(cfg, events):
    path = cfg.state_dir / "events.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(event, ensure_ascii=False) for event in events) + "\n",
        encoding="utf-8",
    )


def _json(proc):
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_normalize_agent_without_pii():
    assert trace.normalize_agent(" Agent / One ") == "agent-one"
    assert trace.normalize_agent("agent@example.com") == "unknown"
    assert trace.normalize_agent("/home/alice/bin/agent") == "agent"
    assert trace.normalize_agent("C:\\Users\\alice\\agent") == "agent"
    assert trace.normalize_agent("") == "unknown"
    assert trace.normalize_agent(None) == "unknown"
    assert len(trace.normalize_agent("x" * 100)) == trace.AGENT_MAX_LEN


def test_trace_records_agent_and_sanitizes_args(cfg, monkeypatch):
    monkeypatch.setenv("LATEXKB_AGENT", "Build Bot/1")
    with trace.run(
        cfg,
        "search",
        {
            "query": "secreto",
            "limit": 5,
            "doc_id": "doc-secreto",
            "source": ["a", "b"],
            "message": "hola",
            "kind": "gap",
            "nested": {"x": 1},
            "ratio": 0.12345,
        },
    ):
        pass
    event = trace.read_events(cfg)[-1]
    assert event["agent"] == "build-bot-1"
    assert event["args"] == {"limit": 5, "source": ["a", "b"], "kind": "gap", "ratio": 0.123}
    assert "secreto" not in json.dumps(event)


def test_trace_legacy_event_still_readable(cfg):
    _write_events(
        cfg,
        [{"ts": "2026-12-01T10:00:00Z", "command": "search", "args": {"query": "viejo"}, "status": "ok"}],
    )
    events = trace.read_events(cfg)
    assert events[0]["args"]["query"] == "viejo"
    data = usage.aggregate(events)
    assert data["agents"]["unknown"]["events"] == 1
    assert data["agents"]["unknown"]["searches"]["unmeasured"] == 1
    assert data["source"]["legacy_without_agent"] == 1
    assert "viejo" not in json.dumps(data)


def test_usage_aggregates_synthetic_events():
    events = [
        _event(results=0, empty=True, documents=0, duration_ms=10),
        _event(results=3, empty=False, documents=2, duration_ms=30),
        _event(command="get", documents=1, chunks=4, duration_ms=20),
        _event(agent="agent-b", status="error", duration_ms=50),
        _event(agent="agent-b", command="validate", duration_ms=5),
        {
            "ts": "2026-12-12T09:00:00Z",
            "command": "search",
            "args": {"query": "viejo"},
            "status": "ok",
            "duration_ms": 7,
        },
    ]
    data = usage.aggregate(events)
    assert data["totals"]["events"] == 6
    assert data["totals"]["duration_ms"]["count"] == 6
    assert data["totals"]["duration_ms"]["total_ms"] == 122.0
    assert data["agents"]["agent-a"]["events"] == 3
    assert data["agents"]["agent-a"]["searches"] == {
        "events": 2,
        "empty": 1,
        "with_results": 1,
        "unmeasured": 0,
        "failed": 0,
        "empty_rate": 0.5,
    }
    assert data["agents"]["agent-a"]["documents"] == {
        "retrieved": 3,
        "chunks": 4,
        "events_measured": 3,
        "events_unmeasured": 0,
    }
    assert data["agents"]["agent-b"]["error"] == 1
    assert data["agents"]["agent-b"]["searches"]["failed"] == 1
    assert data["agents"]["unknown"]["searches"]["unmeasured"] == 1
    assert data["agents"]["unknown"]["documents"]["events_unmeasured"] == 1
    assert data["source"]["legacy_without_agent"] == 1
    assert data["source"]["unknown_agent"] == 1
    assert set(data["days"]) == {"2026-12-12", "2026-12-13"}
    assert data["days"]["2026-12-13"]["events"] == 5


def test_usage_since_filters_and_undated():
    now = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)
    events = [
        _event(ts="2026-12-01T10:00:00Z", agent="old"),
        _event(ts="2026-12-13T10:00:00Z", agent="new"),
        {"command": "validate", "status": "ok"},
    ]
    data = usage.aggregate(events, since="7d", now=now)
    assert data["source"]["events_matched"] == 1
    assert data["source"]["undated_excluded"] == 1
    assert set(data["agents"]) == {"new"}

    filtered = usage.aggregate(events, agent="OLD")
    assert set(filtered["agents"]) == {"old"}

    by_command = usage.aggregate(events, command="search")
    assert by_command["source"]["events_matched"] == 2


def test_usage_never_exposes_free_text():
    secret = "consulta-secreta-123"
    events = [
        _event(
            args={"query": secret, "doc_id": secret},
            error=f"fallo {secret}",
            document=secret,
            snippet=secret,
        )
    ]
    data = usage.aggregate(events)
    assert secret not in json.dumps(data, ensure_ascii=False)


def test_usage_cli_real_events(cli, project, monkeypatch):
    monkeypatch.setenv("LATEXKB_AGENT", "pytest-agent")
    _json(cli(project, "index", "--json"))
    _json(cli(project, "search", "tabularray", "--json"))
    _json(cli(project, "search", "zzzz-no-existe", "--json"))
    _json(cli(project, "get", "fixture-doc", "--json"))

    data = _json(cli(project, "usage", "--json"))
    agent = data["agents"]["pytest-agent"]
    assert agent["events"] == 4
    assert agent["searches"]["empty"] == 1
    assert agent["searches"]["with_results"] == 1
    assert agent["searches"]["unmeasured"] == 0
    assert agent["documents"]["retrieved"] >= 2

    events = _json(cli(project, "trace", "--last", "20", "--json"))["events"]
    search_events = [event for event in events if event["command"] == "search"]
    assert search_events
    assert all("query" not in event["args"] for event in search_events)
    assert "tabularray" not in json.dumps(search_events)


def test_usage_cli_filters(cli, project, monkeypatch):
    monkeypatch.setenv("LATEXKB_AGENT", "pytest-agent")
    _json(cli(project, "validate", "--json"))
    _json(cli(project, "metrics", "--json", "--no-write"))

    data = _json(cli(project, "usage", "--agent", "pytest-agent", "--command", "validate", "--json"))
    assert set(data["agents"]) == {"pytest-agent"}
    assert set(data["commands"]) == {"validate"}
    assert data["totals"]["events"] == 1


def test_usage_cli_rejects_bad_window(cli, project):
    proc = cli(project, "usage", "--since", "ayer")
    assert proc.returncode == 2
    assert "ventana inválida" in proc.stderr


def test_parse_since_naive_iso_and_overflow():
    parsed = usage.parse_since("2026-12-13T12:00:00")

    assert parsed == datetime(2026, 12, 13, 12, 0, tzinfo=UTC)
    with pytest.raises(ValueError, match="fuera de rango"):
        usage.parse_since("999999999999999999999w")


def test_event_view_infers_empty_from_results():
    assert usage.event_view({"command": "search", "status": "ok", "results": 0})["empty"] is True
    assert usage.event_view({"command": "search", "status": "ok", "results": 2})["empty"] is False


def test_aggregate_counts_invalid_events_and_undated():
    data = usage.aggregate([1, "x", {"command": "validate", "status": "ok"}])

    assert data["source"]["invalid_events"] == 2
    assert data["totals"]["events"] == 1
    assert data["agents"]["unknown"]["last_seen"] is None


def test_percentile_single_and_empty():
    assert usage._percentile([], 0.5) is None
    assert usage._percentile([7.0], 0.95) == 7.0
