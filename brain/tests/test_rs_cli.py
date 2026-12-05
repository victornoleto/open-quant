"""`oq-brain returnstacked ...`: argument wiring, printed reports and exit codes (the work itself is faked)."""
import json

import pytest

from oq_brain import cli
from oq_brain.returnstacked import cli as rs_cli, sync


@pytest.fixture
def root(tmp_path):
    private = tmp_path / "brain/private/returnstacked"
    private.mkdir(parents=True)
    (private / "manifest.json").write_text(json.dumps({"https://a/": {"kind": "post", "title": "A"}}))
    return tmp_path


def test_status_prints_pending_and_gone(root, monkeypatch, capsys):
    seen = {}

    def status(base, only, *, transcripts, discover):
        seen.update(base=base, only=only, transcripts=transcripts)
        return {"pending": {"new/post": 2}, "gone": ["https://b/"]}
    monkeypatch.setattr(sync, "status", status)
    monkeypatch.setattr(rs_cli, "Fetcher", lambda: None)
    assert cli.main(["returnstacked", "status", "--root", str(root), "--only", "site,bogus", "--no-transcribe"]) == 0
    assert capsys.readouterr().out.splitlines() == ["  pending new/post: 2", "  gone: https://b/"]
    assert seen == {"base": root / "brain/private/returnstacked", "only": {"site"}, "transcripts": False}
    monkeypatch.setattr(sync, "status", lambda *a, **k: {"pending": {}, "gone": []})
    assert cli.main(["returnstacked", "status", "--root", str(root)]) == 0
    assert capsys.readouterr().out == "Nothing pending.\n"


def test_sync_takes_the_lock_and_fails_when_an_item_failed(root, monkeypatch, capsys):
    calls = []

    def fake(base, catalog, only, f, **kw):
        calls.append((catalog, only, kw["verify"], kw["limit"], kw["accept_gone"]))
        return [("https://x/", "OSError: down")] if kw["verify"] else []
    monkeypatch.setattr(sync, "sync", fake)
    monkeypatch.setattr(rs_cli, "Fetcher", lambda: None)
    assert cli.main(["returnstacked", "sync", "--root", str(root), "--limit", "3", "--accept-gone"]) == 0
    assert cli.main(["returnstacked", "sync", "--root", str(root), "--verify"]) == 1
    assert capsys.readouterr().out == "  failed: https://x/ (OSError: down)\n"
    assert calls[0] == (root / "brain/sources/returnstacked/catalog.md", {"site", "pdf", "youtube"}, False, 3, True)
    with sync.lock(root / "brain/private/returnstacked"):
        assert cli.main(["returnstacked", "sync", "--root", str(root)]) == 1
    assert "another sync, deep or update is running" in capsys.readouterr().out


def test_deep_catalog_and_reextract(root, monkeypatch, capsys):
    monkeypatch.setattr(sync, "deep", lambda base, catalog, ids, **kw: [f"{i}: boom" for i in ids])
    assert cli.main(["returnstacked", "deep", "--root", str(root)]) == 0
    assert cli.main(["returnstacked", "deep", "v1", "--root", str(root), "--force", "--no-diarize", "--keep-video"]) == 1
    assert capsys.readouterr().out == "  failed: v1: boom\n"
    assert cli.main(["returnstacked", "catalog", "--root", str(root)]) == 0
    assert "[A](https://a/)" in (root / "brain/sources/returnstacked/catalog.md").read_text()
    monkeypatch.setattr(sync, "reextract_pdfs", lambda base: (["a.pdf"], []))
    assert cli.main(["returnstacked", "reextract-pdfs", "--root", str(root)]) == 0
    monkeypatch.setattr(sync, "reextract_pdfs", lambda base: ([], ["b.pdf: no text"]))
    assert cli.main(["returnstacked", "reextract-pdfs", "--root", str(root)]) == 1
    assert capsys.readouterr().out.splitlines()[-2:] == ["0 PDFs extracted", "  failed: b.pdf: no text"]
