"""Configuración y catálogo de fuentes."""

from __future__ import annotations

from kbstack import config, registry


def test_load_config(cfg):
    assert cfg.version == "0.1.0"
    assert cfg.index_path == cfg.root / "index" / "kb.sqlite"
    assert cfg.corpus_dir == cfg.root / "corpus"
    assert cfg.budgets["skill_tokens"] == 1500
    assert cfg.eval_config["k"] == 5
    assert cfg.sync_config["max_bytes"] == 1048576


def test_registry_loads_sources(cfg):
    sources = registry.load_registry(cfg)
    assert len(sources) == 3
    by_id = {src.id: src for src in sources}
    assert by_id["fixture-doc"].kind == "official-doc"
    assert by_id["fixture-book"].packaging == "pointer-only"
    assert by_id["fixture-local"].fetch == "local"
    assert by_id["fixture-local"].local_glob == "*.txt"
    assert by_id["fixture-doc"].tags == ("fixture",)


def test_registry_validation_ok(cfg):
    assert registry.validate_sources(registry.load_registry(cfg)) == []


def test_registry_detects_duplicates_and_book_packaging():
    source = registry.Source(
        id="x", title="X", kind="book", url="https://example.invalid/x", license="C"
    )
    errors = registry.validate_sources([source, source])
    assert any("duplicado" in error for error in errors)
    assert any("pointer-only" in error for error in errors)


def test_registry_detects_bad_fields():
    source = registry.Source(
        id="Bad_ID",
        title="",
        kind="nope",
        url="ftp://example.invalid/x",
        license="",
        priority="P9",
        update="hourly",
        fetch="carrier-pigeon",
        packaging="weird",
    )
    errors = registry.validate_sources([source])
    assert len(errors) >= 6


def test_lock_roundtrip(cfg):
    lock = registry.load_lock(cfg)
    lock["sources"]["nuevo"] = {"status": "fetched"}
    registry.save_lock(cfg, lock)
    again = registry.load_lock(cfg)
    assert again["sources"]["nuevo"]["status"] == "fetched"
    assert again["generated_at"]


def test_source_state(cfg):
    sources = {src.id: src for src in registry.load_registry(cfg)}
    doc = sources["fixture-doc"]
    assert registry.source_state(doc, None) == "missing"
    assert registry.source_state(doc, {"fetched_at": config.iso_now()}) == "fresh"
    assert registry.source_state(doc, {"fetched_at": "2020-01-01T00:00:00Z"}) == "stale"
    assert registry.source_state(sources["fixture-book"], None) == "pointer"
    assert registry.source_state(sources["fixture-local"], {"origin": "local"}) == "local"
