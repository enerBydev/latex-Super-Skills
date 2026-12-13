"""Diagnóstico del entorno y salud del proyecto."""

from __future__ import annotations

import sqlite3

from kbstack import doctor, index, registry


def _checks(data: dict) -> dict:
    return {check["id"]: check for check in data["checks"]}


def test_doctor_with_index_and_pending_inbox(cfg):
    index.build_index(cfg)
    (cfg.inbox_dir / "reporte.md").write_text("x", encoding="utf-8")
    data = doctor.run(cfg)
    checks = _checks(data)
    assert checks["index"]["status"] == "ok"
    assert checks["corpus"]["status"] == "ok"
    assert checks["inbox"]["status"] == "warn"
    assert data["score"] < 100


def test_doctor_stale_freshness(cfg):
    lock = registry.load_lock(cfg)
    for entry in lock["sources"].values():
        entry["fetched_at"] = "2020-01-01T00:00:00Z"
    registry.save_lock(cfg, lock)
    data = doctor.run(cfg)
    assert _checks(data)["freshness"]["status"] == "warn"


def test_doctor_registry_and_lock_failures(cfg):
    (cfg.root / "sources" / "registry.toml").write_text("[[source]\n", encoding="utf-8")
    (cfg.root / "sources" / "sources.lock.json").write_text("no-json", encoding="utf-8")
    data = doctor.run(cfg)
    checks = _checks(data)
    assert checks["registry"]["status"] == "fail"
    assert checks["lockfile"]["status"] == "fail"
    assert data["ok"] is False


def test_doctor_corrupt_index(cfg):
    index.build_index(cfg)
    cfg.index_path.write_bytes(b"no-sqlite")
    data = doctor.run(cfg)
    assert _checks(data)["index"]["status"] == "fail"


def test_doctor_reports_missing_fts5(cfg, monkeypatch):
    def boom(*args, **kwargs):
        raise sqlite3.OperationalError("no fts5")

    monkeypatch.setattr(doctor.sqlite3, "connect", boom)
    data = doctor.run(cfg)
    assert _checks(data)["sqlite-fts5"]["status"] == "fail"


def test_doctor_reports_embeddings_backend(cfg, monkeypatch):
    monkeypatch.setitem(cfg.data, "embeddings", {"enabled": True, "backend": "fastembed"})
    monkeypatch.setattr(
        doctor.embeddings,
        "backend_status",
        lambda cfg: {"installed": False, "detail": "fastembed no instalado"},
    )

    data = doctor.run(cfg)

    check = _checks(data)["embeddings"]
    assert check["status"] == "warn"
    assert check["detail"] == "fastembed no instalado"


def test_doctor_warns_when_index_connection_is_none(cfg, monkeypatch):
    index.build_index(cfg)
    monkeypatch.setattr(doctor.store, "connect_readonly", lambda cfg: None)

    data = doctor.run(cfg)

    assert _checks(data)["index"]["status"] == "warn"
