"""Configuración y catálogo de fuentes."""

from __future__ import annotations

import pytest

from kbstack import config, registry


def test_load_config(cfg):
    assert cfg.version == "0.1.0"
    assert cfg.index_path == cfg.root / "index" / "kb.sqlite"
    assert cfg.corpus_dir == cfg.root / "corpus"
    assert cfg.budgets["skill_tokens"] == 1500
    assert cfg.eval_config["k"] == 5
    assert cfg.sync_config["max_bytes"] == 1048576
    assert cfg.ocr_config == {}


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
    path = "corpus/raw/fixture-doc/manual.txt"
    assert registry.source_state(doc, None, cfg.root) == "missing"
    assert registry.source_state(doc, {"fetched_at": config.iso_now(), "path": path}, cfg.root) == "fresh"
    assert (
        registry.source_state(doc, {"fetched_at": "2020-01-01T00:00:00Z", "path": path}, cfg.root)
        == "stale"
    )
    # Un lock con fetched_at reciente pero sin corpus no es "fresh".
    assert registry.source_state(doc, {"fetched_at": config.iso_now()}, cfg.root) == "missing"
    assert (
        registry.source_state(
            doc,
            {"fetched_at": config.iso_now(), "path": "corpus/raw/fixture-doc/ausente.txt"},
            cfg.root,
        )
        == "missing"
    )
    assert registry.source_state(sources["fixture-book"], None, cfg.root) == "pointer"
    local_entry = registry.load_lock(cfg)["sources"]["fixture-local"]
    assert registry.source_state(sources["fixture-local"], local_entry, cfg.root) == "local"
    # Sin raíz ni manifiesto no se puede afirmar que la copia local sea válida.
    assert registry.source_state(sources["fixture-local"], {"origin": "local"}, cfg.root) == "missing"


def test_find_root_from_cwd_and_env(project, monkeypatch):
    monkeypatch.delenv("LATEXKB_ROOT", raising=False)
    monkeypatch.chdir(project / "references")
    assert config.find_root() == project
    monkeypatch.setenv("LATEXKB_ROOT", str(project))
    assert config.find_root() == project


def test_find_root_falls_back_to_package_root(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("LATEXKB_ROOT", raising=False)
    monkeypatch.chdir(tmp_path)
    pack = tmp_path / "pack"
    pack.mkdir()
    (pack / "kb.toml").write_text("", encoding="utf-8")
    monkeypatch.setattr(config, "PACKAGE_ROOT", pack)
    assert config.find_root() == pack
    # El aviso deja claro que se está usando la raíz de la skill.
    assert "raíz de la skill" in capsys.readouterr().err
    # Un --root explícito nunca cae al fallback del paquete.
    with pytest.raises(config.ConfigError):
        config.find_root(tmp_path / "otro")


def test_find_root_errors(tmp_path, monkeypatch):
    monkeypatch.delenv("LATEXKB_ROOT", raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(config, "PACKAGE_ROOT", tmp_path / "sin-kb")
    with pytest.raises(config.ConfigError):
        config.find_root()
    monkeypatch.setenv("LATEXKB_ROOT", str(tmp_path / "sin-kb"))
    with pytest.raises(config.ConfigError):
        config.find_root()


def test_load_explicit_root_and_default_version(project, monkeypatch):
    monkeypatch.delenv("LATEXKB_ROOT", raising=False)
    cfg = config.load(project)
    assert cfg.root == project
    (project / "VERSION").unlink()
    assert config.load(project).version == config.DEFAULT_VERSION


def test_ensure_dirs_creates_generated_tree(cfg):
    config.ensure_dirs(cfg)
    for path in (
        cfg.corpus_dir / "raw",
        cfg.corpus_dir / "text",
        cfg.index_path.parent,
        cfg.reports_dir,
        cfg.inbox_dir,
        cfg.state_dir,
    ):
        assert path.is_dir()


def test_parse_iso_tolerates_z_and_invalid():
    parsed = config.parse_iso("2026-01-02T03:04:05Z")
    assert parsed is not None and parsed.tzinfo is not None
    assert config.parse_iso("") is None
    assert config.parse_iso("no-es-fecha") is None


def test_registry_missing_and_malformed(cfg):
    path = cfg.root / "sources" / "registry.toml"
    path.unlink()
    with pytest.raises(registry.RegistryError):
        registry.load_registry(cfg)
    path.write_text("[[source]\n", encoding="utf-8")
    with pytest.raises(registry.RegistryError):
        registry.load_registry(cfg)
    path.write_text('source = "no-lista"\n', encoding="utf-8")
    with pytest.raises(registry.RegistryError):
        registry.load_registry(cfg)
    path.write_text('source = ["no-tabla"]\n', encoding="utf-8")
    with pytest.raises(registry.RegistryError):
        registry.load_registry(cfg)


def test_registry_tags_string_and_scalar(cfg):
    (cfg.root / "sources" / "registry.toml").write_text(
        '[[source]]\nid = "a"\ntitle = "A"\nkind = "official-doc"\nurl = "https://x"\n'
        'license = "C"\ntags = "solo"\n'
        '[[source]]\nid = "b"\ntitle = "B"\nkind = "official-doc"\nurl = "https://x"\n'
        'license = "C"\ntags = 3\n',
        encoding="utf-8",
    )
    sources = registry.load_registry(cfg)
    assert sources[0].tags == ("solo",)
    assert sources[1].tags == ()


def test_registry_detects_empty_url_and_non_tuple_tags():
    source = registry.Source(
        id="x", title="X", kind="official-doc", url=" ", license="C", tags=["a"]
    )
    errors = registry.validate_sources([source])
    assert any("url vacía" in error for error in errors)
    assert any("tags" in error for error in errors)
    unsupported = registry.Source(
        id="y", title="Y", kind="official-doc", url="ftp://x", license="C", fetch="http"
    )
    assert any("url no soportada" in error for error in registry.validate_sources([unsupported]))


def test_lock_missing_and_malformed(cfg):
    path = cfg.root / "sources" / "sources.lock.json"
    path.unlink()
    assert registry.load_lock(cfg)["sources"] == {}
    path.write_text("no-json", encoding="utf-8")
    with pytest.raises(registry.RegistryError):
        registry.load_lock(cfg)
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(registry.RegistryError):
        registry.load_lock(cfg)
    path.write_text('{"sources": []}', encoding="utf-8")
    with pytest.raises(registry.RegistryError):
        registry.load_lock(cfg)


def test_source_state_skipped_manual_and_invalid_date(cfg):
    sources = {src.id: src for src in registry.load_registry(cfg)}
    doc = sources["fixture-doc"]
    assert registry.source_state(doc, {"status": "skipped"}, cfg.root) == "skipped"
    manual = registry.Source(
        id="m", title="M", kind="official-doc", url="https://x", license="C", update="manual"
    )
    assert registry.source_state(manual, {"fetched_at": config.iso_now()}, cfg.root) == "manual"
    assert registry.source_state(doc, {"fetched_at": "ayer"}, cfg.root) == "missing"
