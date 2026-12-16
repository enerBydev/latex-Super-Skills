"""Adquisición: HTTP condicional, file:// y documentación local de TeX Live."""

from __future__ import annotations

import http.server
import json
import os
import subprocess
import threading
from pathlib import Path

import pytest

from kbstack import fetch, registry


class _Handler(http.server.BaseHTTPRequestHandler):
    body = b"latex fetch fixture\n"
    etag = '"fixture-etag"'

    def do_GET(self):  # noqa: N802 - API de http.server
        if self.path == "/missing":
            self.send_error(404)
            return
        if self.path == "/no-length":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(self.body)
            return
        if self.path == "/always-304":
            self.send_response(304)
            self.end_headers()
            return
        if self.headers.get("If-None-Match") == self.etag:
            self.send_response(304)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("ETag", self.etag)
        self.send_header("Content-Length", str(len(self.body)))
        self.end_headers()
        self.wfile.write(self.body)

    def log_message(self, *args):  # noqa: ARG002 - silencia el log
        return


@pytest.fixture
def http_server():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _source(**overrides) -> registry.Source:
    values = {
        "id": "fixture-remote",
        "title": "Fixture remote",
        "kind": "official-doc",
        "url": "https://example.invalid/doc.txt",
        "license": "CC-BY-4.0",
    }
    values.update(overrides)
    return registry.Source(**values)


def test_suffix_and_bin_fallback():
    assert fetch._suffix("https://x/doc.pdf") == ".pdf"
    assert fetch._suffix("https://x/doc") == ".bin"
    assert fetch._suffix("https://x/doc.tar.gz") == ".bin"
    assert fetch._suffix("https://x/Manual_de_LaTeX", "text/html; charset=utf-8") == ".html"
    assert fetch._suffix("https://x/doc", "application/pdf") == ".pdf"
    assert fetch._suffix("https://x/doc", "application/octet-stream") == ".bin"


def test_header_lookup_is_case_insensitive():
    assert fetch._header({"content-type": "text/html"}, "Content-Type") == "text/html"
    assert fetch._header({"ETag": '"x"'}, "etag") == '"x"'
    assert fetch._header({}, "ETag") == ""


def test_local_files_filters_and_limits(tmp_path):
    for name in ("b.txt", "a.txt", "c.pdf"):
        (tmp_path / name).write_text(name, encoding="utf-8")
    files = fetch.local_files(tmp_path, "*.txt")
    assert [path.name for path in files] == ["a.txt", "b.txt"]
    assert [path.name for path in fetch.local_files(tmp_path, "*.txt", limit=1)] == ["a.txt"]
    # limit=0 significa sin tope.
    assert [path.name for path in fetch.local_files(tmp_path, "*.txt", limit=0)] == ["a.txt", "b.txt"]


def test_fetch_304_without_local_file_downloads(cfg, http_server):
    # Regresión: el lock distribuido puede traer ETag/Last-Modified sin corpus.
    # Sin archivo local no se envían condicionales: un 304 dejaría el hueco.
    source = _source(url=f"{http_server}/doc.txt")
    entry = {
        "etag": '"fixture-etag"',
        "last_modified": "Wed, 21 Oct 2015 07:28:00 GMT",
        "path": "corpus/raw/fixture-remote/doc.txt",
        "sha256": "hash-viejo",
    }
    assert not (cfg.root / entry["path"]).exists()

    result = fetch.fetch_source(cfg, source, entry)

    assert result.status == "fetched"
    assert (cfg.root / result.path).is_file()
    assert result.sha256 != entry["sha256"]


def test_fetch_304_insisted_without_cache_raises(cfg, http_server):
    # Un servidor que responde 304 sin caché no debe reportar éxito.
    source = _source(url=f"{http_server}/always-304")
    with pytest.raises(fetch.FetchError):
        fetch.fetch_source(cfg, source, {"etag": '"x"'})


def test_fetch_http_conditional(cfg, http_server):
    source = _source(url=f"{http_server}/doc.txt")
    result = fetch.fetch_source(cfg, source, None)
    assert result.status == "fetched"
    assert result.sha256
    assert (cfg.root / result.path).is_file()
    entry = result.extra
    assert entry["etag"] == '"fixture-etag"'

    second = fetch.fetch_source(cfg, source, entry)
    assert second.status == "not-modified"
    assert second.extra["fetched_at"]

    check = fetch.fetch_source(cfg, source, entry, check_only=True)
    assert check.status == "not-modified"


def test_fetch_file_url(cfg, tmp_path):
    local = tmp_path / "local.txt"
    local.write_text("hola", encoding="utf-8")
    source = _source(url=f"file://{local}")
    result = fetch.fetch_source(cfg, source, None)
    assert result.status == "fetched"
    assert (cfg.root / result.path).read_text(encoding="utf-8") == "hola"


def test_pointer_only_is_skipped(cfg):
    source = _source(kind="book", packaging="pointer-only")
    result = fetch.fetch_source(cfg, source, None)
    assert result.status == "skipped"
    assert "pointer-only" in result.detail


def _no_network(*_args, **_kwargs):
    raise AssertionError("no debe haber I/O de red en este fetch")


def test_manual_fetch_is_skipped_without_network(cfg, monkeypatch):
    monkeypatch.setattr(fetch, "_http_get", _no_network)
    source = _source(id="manual", fetch="manual", url="https://example.invalid/manual")
    result = fetch.fetch_source(cfg, source, None)
    assert result.status == "skipped"
    assert "manual" in result.detail
    assert result.extra["fetch"] == "manual"


def test_api_fetch_is_unsupported_without_network(cfg, monkeypatch):
    monkeypatch.setattr(fetch, "_http_get", _no_network)
    source = _source(id="api", fetch="api", url="https://example.invalid/api")
    result = fetch.fetch_source(cfg, source, None)
    assert result.status == "unsupported"
    assert "api" in result.detail
    assert result.extra["status"] == "unsupported"


def test_local_fetch_stores_limit_including_zero(cfg, tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "one.txt").write_text("uno", encoding="utf-8")
    (docs / "two.txt").write_text("dos", encoding="utf-8")
    monkeypatch.setenv("TEXMFDOCDIR", str(docs))
    source = _source(id="local", kind="local", fetch="local", url="texmf://local", local_glob="*.txt")
    zero = fetch.fetch_source(cfg, source, None, limit=0)
    assert zero.extra["limit"] == 0
    assert zero.extra["files"] == 2
    # Sin --limit no se guarda 0: el índice debe poder aplicar su default.
    default = fetch.fetch_source(cfg, source, None)
    assert default.extra["limit"] is None


def test_local_texmf(cfg, tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "one.txt").write_text("uno", encoding="utf-8")
    (docs / "two.txt").write_text("dos", encoding="utf-8")
    (docs / "skip.pdf").write_bytes(b"%PDF")
    monkeypatch.setenv("TEXMFDOCDIR", str(docs))
    source = _source(id="local", kind="local", fetch="local", url="texmf://local", local_glob="*.txt")
    result = fetch.fetch_source(cfg, source, None, limit=10)
    assert result.status == "local"
    assert result.extra["files"] == 2
    assert result.extra["origin"] == "local"

    again = fetch.fetch_source(cfg, source, result.extra, check_only=True)
    assert again.status == "not-modified"


def test_local_texmf_unavailable(cfg, monkeypatch):
    monkeypatch.delenv("TEXMFDOCDIR", raising=False)
    monkeypatch.setattr(fetch.shutil, "which", lambda name: None)
    source = _source(id="local", kind="local", fetch="local", url="texmf://local")
    result = fetch.fetch_source(cfg, source, None)
    assert result.status == "unavailable"


def test_http_error_raises(cfg):
    source = _source(url="http://127.0.0.1:1/nope.txt")
    with pytest.raises(fetch.FetchError):
        fetch.fetch_source(cfg, source, None)


def test_fetch_http_errors_and_limits(cfg, http_server):
    with pytest.raises(fetch.FetchError):
        fetch.fetch_source(cfg, _source(url=f"{http_server}/missing"), None)
    cfg.data["sync"]["max_bytes"] = 10
    with pytest.raises(fetch.FetchError):
        fetch.fetch_source(cfg, _source(url=f"{http_server}/doc.txt"), None)
    with pytest.raises(fetch.FetchError):
        fetch.fetch_source(cfg, _source(url=f"{http_server}/no-length"), None)


def test_texmf_doc_root_from_kpsewhich(tmp_path, monkeypatch):
    monkeypatch.delenv("TEXMFDOCDIR", raising=False)
    monkeypatch.setattr(fetch.shutil, "which", lambda name: "/usr/bin/kpsewhich")

    class Proc:
        returncode = 0
        stdout = str(tmp_path)

    monkeypatch.setattr(fetch.subprocess, "run", lambda *args, **kwargs: Proc())
    assert fetch.texmf_doc_root() == tmp_path

    class Fail:
        returncode = 1
        stdout = ""

    monkeypatch.setattr(fetch.subprocess, "run", lambda *args, **kwargs: Fail())
    assert fetch.texmf_doc_root() is None


def test_fetch_missing_file_url(cfg, tmp_path):
    with pytest.raises(fetch.FetchError):
        fetch.fetch_source(cfg, _source(url=f"file://{tmp_path / 'nope.txt'}"), None)


def test_fetch_check_detects_changes_and_suffix(cfg, http_server):
    source = _source(url=f"{http_server}/doc.txt")
    result = fetch.fetch_source(cfg, source, None)
    assert result.status == "fetched"
    check = fetch.fetch_source(cfg, source, {"sha256": "distinto"}, check_only=True)
    assert check.status == "would-update"
    assert check.sha256

    raw = fetch.fetch_source(cfg, _source(url=f"{http_server}/raw"), None)
    assert raw.path.endswith("raw.txt")


def test_fetch_sends_if_modified_since(cfg, http_server):
    source = _source(url=f"{http_server}/doc.txt")
    entry = {"last_modified": "Wed, 21 Oct 2015 07:28:00 GMT"}
    result = fetch.fetch_source(cfg, source, entry)
    assert result.status == "fetched"

def _git_repo(root: Path) -> Path:
    """Repositorio local con documentación, HTML y código: sin red."""
    repo = root / "git-origin"
    (repo / "docs").mkdir(parents=True)
    (repo / "README.md").write_text("# Guía\n", encoding="utf-8")
    (repo / "docs" / "guide.tex").write_text("\\section{Intro}\n", encoding="utf-8")
    (repo / "docs" / "notes.txt").write_text("notas\n", encoding="utf-8")
    (repo / "manual.pdf").write_bytes(b"%PDF-1.4\n")
    (repo / "index.html").write_text("<html>página del repo</html>", encoding="utf-8")
    (repo / "script.py").write_text("print('x')\n", encoding="utf-8")
    for command in (
        ["init", "-q"],
        ["config", "user.email", "tests@example.invalid"],
        ["config", "user.name", "Tests"],
        ["add", "."],
        ["commit", "-qm", "docs"],
    ):
        subprocess.run(["git", *command], cwd=repo, check=True)
    return repo


def _git_head(repo) -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.strip()


def test_git_fetch_copies_only_documentation(cfg, tmp_path):
    repo = _git_repo(tmp_path)
    source = _source(id="fixture-git", fetch="git", url=f"file://{repo}")

    result = fetch.fetch_source(cfg, source, None)

    assert result.status == "fetched"
    entry = result.extra
    assert entry["status"] == "fetched"
    assert entry["fetch"] == "git"
    assert entry["url"] == source.url
    assert entry["git_commit"] == _git_head(repo)
    assert entry["version"] == entry["git_commit"][:12]
    assert entry["files"] == 4
    assert entry["bytes"] > 0
    assert entry["sha256"]
    target = cfg.root / entry["path"]
    assert target.is_dir()
    copied = sorted(path.name for path in target.rglob("*") if path.is_file())
    # Nunca se copia el HTML de la página del repositorio ni código.
    assert copied == ["README.md", "guide.tex", "manual.pdf", "notes.txt"]


def test_git_fetch_check_mode_writes_nothing(cfg, tmp_path):
    repo = _git_repo(tmp_path)
    source = _source(id="fixture-git", fetch="git", url=f"file://{repo}")

    check = fetch.fetch_source(cfg, source, None, check_only=True)

    assert check.status == "would-update"
    assert check.extra["git_commit"] == _git_head(repo)
    assert not (cfg.corpus_dir / "raw" / source.id).exists()

    entry = fetch.fetch_source(cfg, source, None).extra
    same = fetch.fetch_source(cfg, source, entry, check_only=True)
    assert same.status == "not-modified"
    stale = fetch.fetch_source(
        cfg, source, {**entry, "git_commit": "0" * 40}, check_only=True
    )
    assert stale.status == "would-update"


def test_git_fetch_respects_max_bytes(cfg, tmp_path):
    repo = _git_repo(tmp_path)
    cfg.data["sync"]["max_bytes"] = 10
    source = _source(id="fixture-git", fetch="git", url=f"file://{repo}")

    with pytest.raises(fetch.FetchError):
        fetch.fetch_source(cfg, source, None)
    assert not (cfg.corpus_dir / "raw" / source.id).exists()


def test_git_fetch_invalid_url(cfg):
    source = _source(id="fixture-git", fetch="git", url="file:///no/existe/repo")
    with pytest.raises(fetch.FetchError):
        fetch.fetch_source(cfg, source, None)


def test_redact_url_hides_userinfo():
    assert (
        fetch._redact_url("https://user:secret@example.org/doc")
        == "https://***@example.org/doc"
    )
    assert fetch._redact_url("file://user:secret@/tmp/x") == "file://***@/tmp/x"
    assert fetch._redact_url("https://token@example.org/doc") == "https://***@example.org/doc"
    assert fetch._redact_url("https://example.org/doc") == "https://example.org/doc"
    assert "secret" not in fetch._redact_text("fatal: unable to access 'https://u:secret@host/x'")


def test_redact_url_hides_query_tokens():
    assert (
        fetch._redact_url("https://host/path?token=secret")
        == "https://host/path?token=***"
    )
    assert (
        fetch._redact_url("https://host/p?access_token=a&api_key=b&ok=1")
        == "https://host/p?access_token=***&api_key=***&ok=1"
    )
    assert (
        fetch._redact_url("https://u:p@ss@host/x?token=abc&sig=zz")
        == "https://***@host/x?token=***&sig=***"
    )
    assert fetch._redact_text("https://u:p@ss@host/x") == "https://***@host/x"
    assert "secret" not in fetch._redact_text("https://host/p?token=secret")


def test_redact_error_removes_password_outside_url():
    text = "InvalidURL: nonnumeric port: 'supersecret@'"
    assert "supersecret" not in fetch.redact_error(text, "https://user:supersecret@/x")


def test_git_fetch_redacts_credentials_in_lock(cfg, tmp_path):
    repo = _git_repo(tmp_path)
    source = _source(id="fixture-git", fetch="git", url=f"file://user:supersecret@{repo}")

    result = fetch.fetch_source(cfg, source, None)

    assert result.status == "fetched"
    assert "supersecret" not in json.dumps(result.extra)
    assert "***@" in result.extra["url"]


def test_http_fetch_redacts_credentials_in_lock(cfg, tmp_path):
    local = tmp_path / "local.txt"
    local.write_text("hola", encoding="utf-8")
    source = _source(url=f"file://user:supersecret@{local}")

    result = fetch.fetch_source(cfg, source, None)

    assert result.status == "fetched"
    assert "supersecret" not in json.dumps(result.extra)
    assert result.extra["url"] == f"file://***@{local}"


def test_git_fetch_skips_non_utf8_filenames(cfg, tmp_path):
    repo = _git_repo(tmp_path)
    (repo / os.fsdecode(b"bad-\xff.md")).write_text("x", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "nombre raro"], cwd=repo, check=True)
    source = _source(id="fixture-git", fetch="git", url=f"file://{repo}")

    result = fetch.fetch_source(cfg, source, None)

    assert result.status == "fetched"
    assert result.extra["files"] == 4
    assert result.extra["skipped_files"] == 1
    assert "no UTF-8" in result.detail
    copied = [path.name for path in (cfg.root / result.path).rglob("*") if path.is_file()]
    assert all("bad-" not in name for name in copied)


def test_git_empty_repo_is_skipped(cfg, tmp_path):
    repo = tmp_path / "empty-origin"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    source = _source(id="fixture-git", fetch="git", url=f"file://{repo}")

    result = fetch.fetch_source(cfg, source, None)

    assert result.status == "skipped"
    assert "sin commits" in result.detail
    assert result.extra["status"] == "skipped"
    assert not (cfg.corpus_dir / "raw" / source.id).exists()

    check = fetch.fetch_source(cfg, source, None, check_only=True)
    assert check.status == "skipped"
    assert "sin commits" in check.detail


def test_git_negative_limit_is_rejected(cfg):
    source = _source(id="fixture-git", fetch="git", url="file:///no/existe")
    with pytest.raises(fetch.FetchError, match="limit"):
        fetch.fetch_source(cfg, source, None, limit=-1)


def test_git_invalid_url_error_is_redacted(cfg):
    source = _source(
        id="fixture-git", fetch="git", url="file://user:supersecret@/no/existe/repo"
    )
    with pytest.raises(fetch.FetchError) as excinfo:
        fetch.fetch_source(cfg, source, None)
    message = str(excinfo.value)
    assert "supersecret" not in message
    assert "***@" in message


def test_git_fetch_timeout(cfg, tmp_path, monkeypatch):
    repo = _git_repo(tmp_path)
    source = _source(id="fixture-git", fetch="git", url=f"file://{repo}")

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="git", timeout=1)

    monkeypatch.setattr(fetch.subprocess, "run", timeout)
    with pytest.raises(fetch.FetchError, match="timeout"):
        fetch.fetch_source(cfg, source, None)
