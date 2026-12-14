"""Adquisición: HTTP condicional, file:// y documentación local de TeX Live."""

from __future__ import annotations

import http.server
import threading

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

def test_git_fetch_is_unsupported(cfg):
    # fetch=git no descarga la página HTML del repositorio como si fuera contenido.
    source = _source(fetch="git", url="https://github.com/example/repo")
    result = fetch.fetch_source(cfg, source, None)
    assert result.status == "unsupported"
    assert result.extra["status"] == "unsupported"
    assert "git" in result.detail
    assert not (cfg.corpus_dir / "raw" / source.id).exists()
