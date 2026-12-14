"""Benchmark de indexación: el --workdir del usuario no se borra entero."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_benchmark():
    spec = importlib.util.spec_from_file_location(
        "benchmark_index", REPO_ROOT / "scripts" / "benchmark_index.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


benchmark = _load_benchmark()


def _fake_case(label: str = "1") -> dict:
    return {
        "label": label,
        "limit": 1,
        "repeat": 1,
        "median": {"sync_s": 0.0, "index_s": 0.0, "total_s": 0.0},
        "runs": [],
        "documents": 0,
        "chunks": 0,
        "skipped": 0,
        "files_selected": 0,
        "db_bytes": 0,
        "corpus_bytes": 0,
        "by_suffix": {},
        "doc_errors": [],
        "docs_per_s": 0,
        "errors": [],
    }


def _run_main(tmp_path: Path, *extra: str) -> int:
    docs = tmp_path / "docs"
    docs.mkdir(exist_ok=True)
    workdir = tmp_path / "work"
    workdir.mkdir(exist_ok=True)
    (workdir / "del-usuario.txt").write_text("no tocar\n", encoding="utf-8")
    return benchmark.main(
        ["--docs-root", str(docs), "--workdir", str(workdir), "--limits", "1", *extra]
    )


def test_workdir_del_usuario_sobrevive(tmp_path, monkeypatch):
    owned: list[Path] = []

    def fake_run_case(case, docs_root, workdir, repeat, keep):
        owned.append(workdir)
        return _fake_case()

    monkeypatch.setattr(benchmark, "run_case", fake_run_case)
    assert _run_main(tmp_path) == 0
    workdir = tmp_path / "work"
    sentinel = workdir / "del-usuario.txt"
    assert sentinel.read_text(encoding="utf-8") == "no tocar\n"
    assert list(workdir.iterdir()) == [sentinel]
    assert owned and not owned[0].exists()


def test_limpieza_tras_fallo_de_un_caso(tmp_path, monkeypatch):
    owned: list[Path] = []

    def failing_run_case(case, docs_root, workdir, repeat, keep):
        owned.append(workdir)
        (workdir / "1-r1").mkdir()
        raise RuntimeError("caso roto")

    monkeypatch.setattr(benchmark, "run_case", failing_run_case)
    with pytest.raises(RuntimeError, match="caso roto"):
        _run_main(tmp_path)
    workdir = tmp_path / "work"
    assert (workdir / "del-usuario.txt").is_file()
    assert list(workdir.iterdir()) == [workdir / "del-usuario.txt"]
    assert owned and not owned[0].exists()


def test_keep_reporta_donde_se_conserva(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(benchmark, "run_case", lambda *args, **kwargs: _fake_case())
    assert _run_main(tmp_path, "--keep") == 0
    err = capsys.readouterr().err
    workdir = tmp_path / "work"
    kept = [item for item in workdir.iterdir() if item.is_dir()]
    assert (workdir / "del-usuario.txt").is_file()
    assert len(kept) == 1
    assert str(kept[0]) in err
