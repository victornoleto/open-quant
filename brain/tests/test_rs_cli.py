"""`oq-brain returnstacked ...`: argument wiring, printed reports and exit codes (the work itself is faked)."""
import json
import shutil
from pathlib import Path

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


def test_distill_reports_totals_rejects_unknown_ids_and_fails_on_a_failure(root, monkeypatch, capsys):
    from oq_brain import llm
    from oq_brain.returnstacked import distill, units

    assert cli.main(["returnstacked", "distill", "--root", str(root)]) == 1
    assert "local collection missing" in capsys.readouterr().out
    (root / "brain/private/returnstacked/extracted").mkdir()
    repo = Path(__file__).resolve().parents[2] / "brain/sources/returnstacked"
    shutil.copytree(repo / "prompts", root / "brain/sources/returnstacked/prompts")
    shutil.copy(repo / "topics.txt", root / "brain/sources/returnstacked/topics.txt")
    unit = units.Unit("rs-post-a", "text", "A", "", "https://a/", "x.md", "text")
    monkeypatch.setattr(units, "plan_units", lambda manifest, base: units.Assignment([unit], {}, {}))
    seen = {}

    def run(assignment, manifest, base, root_, prompts, **kw):
        seen.update(kw)
        return [distill.Outcome("rs-post-a", "written", ["x"], llm.Result({}, "", 0.5, 100, 20, 3.0)),
                distill.Outcome("rs-post-b", "failed", error="boom")]
    monkeypatch.setattr(distill, "run", run)
    assert cli.main(["returnstacked", "distill", "rs-post-zzz", "--root", str(root)]) == 2
    assert capsys.readouterr().out == "no unit with id: rs-post-zzz\n"
    assert cli.main(["returnstacked", "distill", "rs-post-a", "--root", str(root), "--max", "3", "--model", "m",
                     "--force"]) == 1
    assert capsys.readouterr().out.splitlines()[-1] == \
        "total: 1 written, 1 failed; in 100 out 20 tokens, US$ 0.50 API-equivalent, 3 s, 1 alerts"
    assert (seen["only"], seen["limit"], seen["model"], seen["force"], seen["dry_run"]) == (["rs-post-a"], 3, "m", True,
                                                                                           False)
    monkeypatch.setattr(distill, "run", lambda *a, **k: [])
    assert cli.main(["returnstacked", "distill", "--root", str(root), "--dry-run"]) == 0
    monkeypatch.setattr(distill, "recompute", lambda *a: [distill.Outcome("rs-post-a", "recomputed", ["x", "y"])])
    assert cli.main(["returnstacked", "alerts", "--root", str(root)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "1 summaries recomputed, 2 alerts"


def test_dossier_passes_the_claims_table_and_fails_on_a_failure(root, monkeypatch, capsys):
    from oq_brain.returnstacked import distill, dossier

    repo = Path(__file__).resolve().parents[2] / "brain/sources/returnstacked"
    shutil.copytree(repo / "prompts", root / "brain/sources/returnstacked/prompts")
    shutil.copy(repo / "topics.txt", root / "brain/sources/returnstacked/topics.txt")
    (root / "brain/BRAIN.md").write_text("## Claims x evidence\n\n| Key | Status |\n|---|---|\n| `k` | partial |\n")
    seen = {}

    def run(root_, base, curated, prompts, **kw):
        seen.update(curated=curated, **kw)
        return [distill.Outcome("product-RSST", "failed", error="x")]
    monkeypatch.setattr(dossier, "run", run)
    assert cli.main(["returnstacked", "dossier", "--root", str(root), "--dry-run", "--model", "m"]) == 1
    assert seen == {"curated": [{"key": "k", "status": "partial"}], "model": "m", "dry_run": True}
    assert capsys.readouterr().out.splitlines()[-1].startswith("total: 1 failed;")


def test_update_wires_sync_and_deep_prints_the_review_and_notifies(root, monkeypatch, capsys):
    from oq_brain.returnstacked import update

    seen, notified = {}, []

    def run(root_, base, **kw):
        seen.update(kw)
        if kw["sync_fn"]:
            kw["sync_fn"](base)
        kw["deep_fn"](base, ["v1"])
        return "Return Stacked update: 2 new\n- details", True
    monkeypatch.setattr(update, "run", run)
    monkeypatch.setattr(rs_cli, "Fetcher", lambda: None)
    monkeypatch.setattr(sync, "sync", lambda *a, **k: [])
    monkeypatch.setattr(sync, "deep", lambda base, catalog, ids, **k: [])
    monkeypatch.setattr(rs_cli.subprocess, "run", lambda cmd, check: notified.append(cmd))
    assert cli.main(["returnstacked", "update", "--root", str(root), "--notify", "--max-items", "5"]) == 0
    assert capsys.readouterr().out == "Return Stacked update: 2 new\n- details\n"
    assert seen["max_items"] == 5 and notified == [["notify-send", "Return Stacked", "Return Stacked update: 2 new"]]
    assert cli.main(["returnstacked", "update", "--root", str(root), "--no-sync", "--dry-run"]) == 0
    assert seen["sync_fn"] is None and seen["dry_run"] is True

    def no_notify(cmd, check):
        raise OSError("no desktop")
    monkeypatch.setattr(rs_cli.subprocess, "run", no_notify)
    assert cli.main(["returnstacked", "update", "--root", str(root), "--notify"]) == 0
    monkeypatch.setattr(update, "run", lambda *a, **k: ("nothing to do", False))
    assert cli.main(["returnstacked", "update", "--root", str(root), "--notify"]) == 0
