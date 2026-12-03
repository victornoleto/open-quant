"""Source manifest: pending classification, vanished items, partial listings and recording a fetch."""
from types import SimpleNamespace

from oq_brain import manifest


def _it(url, kind="post", lastmod=None, source="site"):
    return SimpleNamespace(url=url, kind=kind, source=source, lastmod=lastmod)


def test_load_missing_file_is_empty_and_save_round_trips_sorted(tmp_path):
    path = tmp_path / "manifest.json"
    assert manifest.load(path) == {}
    manifest.save({"b": {"x": "\u00e9"}, "a": {}}, path)
    assert manifest.load(path) == {"a": {}, "b": {"x": "\u00e9"}}
    assert path.read_text().index('"a"') < path.read_text().index('"b"') and "\u00e9" in path.read_text()
    assert not path.with_suffix(".tmp").exists()


def test_classify_reasons(tmp_path):
    (tmp_path / "a.md").write_text("x")
    m = {
        "u/a": {"kind": "post", "path": "a.md", "lastmod": "2026-01-01"},
        "u/b": {"kind": "post", "path": "b.md", "lastmod": "2026-01-01"},     # local file missing
        "u/c": {"kind": "post", "path": "a.md", "lastmod": "2026-01-01"},
        "u/d": {"kind": "post", "path": "a.md"},                              # no lastmod recorded
        "u/e": {"kind": "post"},                                              # no file at all: nothing to check
        "u/g": {"kind": "post", "path": "a.md", "status": "gone"},            # came back to the site
    }
    items = [_it("u/a", lastmod="2026-01-01"), _it("u/b"), _it("u/c", lastmod="2026-02-01"),
             _it("u/d", lastmod="2026-01-01"), _it("u/e"), _it("u/new"), _it("u/g")]
    got = {it.url: r for it, r in manifest.classify(items, m, tmp_path)}
    assert got == {"u/b": "missing", "u/c": "lastmod", "u/d": "lastmod", "u/new": "new", "u/g": "new"}
    assert {r for _, r in manifest.classify(items[:1], m, tmp_path, verify=True)} == {"verify"}


def test_classify_youtube_needs_transcript_unless_disabled(tmp_path):
    (tmp_path / "info.md").write_text("x")
    (tmp_path / "t.md").write_text("x")
    m = {"y": {"kind": "youtube", "path": "info.md"}, "z": {"kind": "youtube", "path": "info.md", "transcript": "t.md"}}
    items = [_it("y", kind="youtube"), _it("z", kind="youtube")]
    assert [(it.url, r) for it, r in manifest.classify(items, m, tmp_path)] == [("y", "missing")]
    assert manifest.classify(items, m, tmp_path, transcripts=False) == []


def test_vanished_only_for_sources_fully_discovered():
    m = {"a": {"source": "site"}, "b": {"source": "youtube"}, "c": {"source": "site"},
         "d": {"source": "site", "status": "gone"}}
    assert manifest.vanished([_it("c")], m, {"site"}) == ["a"]


def test_partial_listing_flags_mass_vanish():
    m = {f"y{i}": {"source": "youtube"} for i in range(126)} | {"p1": {"source": "api"}, "p2": {"source": "api"},
                                                                 "g": {"source": "api", "status": "gone"}}
    # YouTube once returned 106 of 126 videos without an error: 20 at once is a partial listing, not removal
    assert manifest.partial_listing([f"y{i}" for i in range(20)], m) == {"youtube": 20}
    assert manifest.partial_listing([f"y{i}" for i in range(6)], m) == {}  # up to 5% passes
    assert manifest.partial_listing(["p1"], m) == {}  # small source: one item leaving is plausible
    assert manifest.partial_listing(["p1", "p2"], m) == {"api": 2}


def test_hold_partial_keeps_plausible_removals_and_reports_held_sources():
    m = {f"y{i}": {"source": "youtube"} for i in range(10)} | {"p1": {"source": "api"}, "p2": {"source": "api"},
                                                                "p3": {"source": "api"}}
    gone = ["y0", "y1", "p1"]
    assert manifest.hold_partial(gone, m, accept=False) == (["p1"], {"youtube": 2})
    assert manifest.hold_partial(gone, m, accept=True) == (gone, {})


def test_record_moves_changed_at_only_when_hash_changes():
    m = {}
    assert manifest.record(m, "u", "h1", "2026-11-01", kind="post", title="T", lastmod=None) == "new"
    assert manifest.record(m, "u", "h1", "2026-11-05", kind="post", title="T") == "unchanged"
    assert m["u"]["changed_at"] == "2026-11-01"
    assert manifest.record(m, "u", "h2", "2026-11-09", kind="post", title="T") == "changed"
    assert m["u"]["changed_at"] == "2026-11-09" and m["u"]["first_seen"] == "2026-11-01"
    assert m["u"]["status"] == "ok" and "lastmod" not in m["u"]  # empty fields are dropped


def test_record_entry_without_hash_or_gone_is_new():
    m = {"u": {"kind": "youtube", "deep": "deep/timeline.md", "first_seen": "2026-10-01"},  # created by a deep pass
         "g": {"kind": "post", "sha256": "h1", "status": "gone"}}
    assert manifest.record(m, "u", "h1", "2026-11-18", kind="youtube") == "new"
    assert m["u"]["deep"] and m["u"]["first_seen"] == "2026-10-01"  # the deep link and first sighting stay
    assert manifest.record(m, "g", "h1", "2026-11-18") == "new" and m["g"]["status"] == "ok"
