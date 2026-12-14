"""Downloading and the check-only script, with the network replaced by canned responses."""
import hashlib
import io
import json

import pytest

import check
import fetch

DATA = b"col_a,col_b\n" + b"1,2\n" * 200


def serve(monkeypatch, body):
    monkeypatch.setattr(fetch.urllib.request, "urlopen", lambda request, timeout: io.BytesIO(body))


def test_download_returns_the_bytes(monkeypatch):
    serve(monkeypatch, DATA)
    assert fetch.download("a.csv", "https://example.org/a.csv") == DATA


@pytest.mark.parametrize("body", [b"tiny", b"  <html>" + b"x" * 600])
def test_download_rejects_error_pages_and_stubs(monkeypatch, body):
    serve(monkeypatch, body)
    with pytest.raises(ValueError, match="does not look like a data file"):
        fetch.download("a.csv", "https://example.org/a.csv")


def test_fetch_writes_the_files_and_a_manifest(monkeypatch, tmp_path):
    serve(monkeypatch, DATA)
    monkeypatch.setattr(fetch, "SOURCES", {"a.csv": "https://example.org/a.csv"})
    fetch.main(str(tmp_path))
    assert (tmp_path / "a.csv").read_bytes() == DATA
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["files"]["a.csv"] == {
        "url": "https://example.org/a.csv", "bytes": len(DATA), "sha256": hashlib.sha256(DATA).hexdigest()}


def test_a_failed_download_writes_nothing(monkeypatch, tmp_path):
    """The second of two sources fails: the first must not be left beside an old manifest."""
    def download(name, url):
        if name == "b.csv":
            raise OSError("connection reset")
        return DATA

    monkeypatch.setattr(fetch, "SOURCES", {"a.csv": "https://example.org/a.csv", "b.csv": "https://example.org/b.csv"})
    monkeypatch.setattr(fetch, "download", download)
    (tmp_path / "a.csv").write_bytes(b"previous")
    with pytest.raises(SystemExit, match="b.csv: connection reset. Nothing was written."):
        fetch.main(str(tmp_path))
    assert (tmp_path / "a.csv").read_bytes() == b"previous"
    assert not (tmp_path / "manifest.json").exists()


@pytest.fixture
def output_dir(monkeypatch, tmp_path):
    """A status.json that records DATA for a.csv and b.csv."""
    monkeypatch.setattr(fetch, "SOURCES", {"a.csv": "https://example.org/a", "b.csv": "https://example.org/b"})
    digest = hashlib.sha256(DATA).hexdigest()
    (tmp_path / "status.json").write_text(json.dumps({"last_checked": "2026-12-09", "sources": {
        "a.csv": {"url": "https://example.org/a", "sha256": digest},
        "b.csv": {"url": "https://example.org/b", "sha256": digest}}}))
    return str(tmp_path)


def test_check_reports_no_change(monkeypatch, output_dir, capsys):
    monkeypatch.setattr(fetch, "download", lambda name, url: DATA)
    check.main(output_dir)
    out = capsys.readouterr().out
    assert "unchanged    a.csv" in out and "unchanged    b.csv" in out
    assert "RESULT: no source has changed" in out


def test_check_names_the_changed_source(monkeypatch, output_dir, capsys):
    monkeypatch.setattr(fetch, "download", lambda name, url: DATA + b"3,4\n" if name == "b.csv" else DATA)
    check.main(output_dir)
    out = capsys.readouterr().out
    assert "unchanged    a.csv" in out and "CHANGED      b.csv" in out
    assert "RESULT: 1 source(s) changed: b.csv" in out


def test_check_exits_with_an_error_when_a_source_cannot_be_checked(monkeypatch, output_dir, capsys):
    def download(name, url):
        if name == "a.csv":
            raise OSError("connection refused")
        return DATA

    monkeypatch.setattr(fetch, "download", download)
    with pytest.raises(SystemExit) as exit_info:
        check.main(output_dir)
    out = capsys.readouterr().out
    assert exit_info.value.code == 1
    assert "NOT CHECKED  a.csv: connection refused" in out
    assert "no source has changed" not in out
