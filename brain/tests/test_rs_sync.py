"""returnstacked sync: discovery, the pending queue, extraction per kind, the catalog and the lock."""
import json
import logging

import pytest
from rs_fakes import FUND, Fetcher, Response, sitemap, wp_answer, wp_page

from oq_brain import manifest as mf
from oq_brain.manifest import Item
from oq_brain.returnstacked import inventory, sync

ETFS, RS = inventory.ETFS, inventory.RS


def to_md(html):
    """Stand-in for Docling: strips tags."""
    import re
    return re.sub(r"<[^>]+>", "", html)


def pdf_engine(pdf):
    return [(1, f"text of {pdf.name}"), (2, "more")]


def test_stable_text_drops_as_of_lines_and_the_table_right_after():
    s = sync.stable_text(FUND)
    assert "Expense Ratio" in s and "Fund Inception" in s and "Holdings are subject to change." in s
    assert "As of" not in s and "$32.95" not in s and "SPYM" not in s and "0.45%" not in s
    assert sync.stable_text(s) == s


def test_content_hash_ignores_daily_fund_data_only_on_fund_pages():
    other_day = FUND.replace("$32.95", "$33.10").replace("11/16/2026", "11/17/2026")
    assert sync.content_hash("etfs-page", FUND) == sync.content_hash("etfs-page", other_day)
    assert sync.content_hash("post", FUND) != sync.content_hash("post", other_day)
    assert sync.content_hash("etfs-page", FUND) != sync.content_hash("etfs-page", FUND.replace("0.99%", "0.95%"))


def test_post_date_reads_the_first_lines_and_pads():
    assert sync.post_date("2024-11-7 | [Education](x)\n\ntext") == "2024-11-07"
    assert sync.post_date("# Title\n\nno date here") is None


def test_local_name_and_slug():
    assert sync.local_name(f"{RS}/academic-review/foo-bar/") == "rs/academic-review-foo-bar"
    assert sync.local_name(f"{ETFS}/") == "etfs/index"
    assert sync.local_name("https://other.org/Caf\u00e9 Na\u00efve/") == "other-org/cafe-naive"


def test_match_title_finds_a_gated_webinar_on_youtube():
    videos = {"I-9gvISys4Q": "Diversify Your Diversifiers: A Live Deep Dive into Trend and Carry (RSST & RSSY)",
              "abc": "Trend vs. Carry: Why You Need Both (And What Happened in Q2)",
              "rssy": "An Introduction to RSSY: Return Stacked U.S. Stocks & Futures Yield ETF", "empty": ""}
    assert sync.match_title("Diversify Your Diversifiers: A Live Deep Dive into RSST & RSSY", videos) == "I-9gvISys4Q"
    assert sync.match_title("On-demand Webinar: An Introduction to RSSY", videos) == "rssy"
    assert sync.match_title("Mastering the Art of Portable Alpha", videos) is None


def test_catalog_lists_items_by_kind_newest_first_and_links_a_webinar_to_its_video_by_title():
    manifest = {
        "https://www.youtube.com/watch?v=rssy": {"kind": "youtube", "video_id": "rssy",
                                                 "title": "An Introduction to RSSY", "published": "2025-01-01"},
        "https://lp.returnstacked.com/x/": {"kind": "webinar", "title": "On-demand Webinar: An Introduction to RSSY"},
        "https://lp.returnstacked.com/y/": {"kind": "webinar", "title": "Something else"},
        f"{RS}/a/": {"kind": "post", "title": "A | B", "published": "2024-01-01", "youtube_ids": ["v1"]},
        f"{RS}/b/": {"kind": "post", "lastmod": "2025-03-04T00:00:00", "status": "gone"},
        "x": {"title": "no kind"},
    }
    md = sync.render_catalog(manifest)
    assert "[rssy](https://www.youtube.com/watch?v=rssy) (by title)" in md
    assert md.index(f"[{RS}/b/]({RS}/b/) (gone from the site)") < md.index("[A / B]")
    assert "| 2025-03-04 |" in md and "Posts (returnstacked.com) (2)" in md and "no kind" not in md


def test_discover_lists_every_source_and_survives_one_that_fails():
    post = wp_page(f"{ETFS}/p/", "P &amp; Q", '<a href="/lit/a.pdf">a</a>')
    webinars = wp_page(f"{ETFS}/product-webinars/", "W", 'href="https://lp.returnstacked.com/w1/"')
    f = Fetcher({
        f"{ETFS}/wp-json/wp/v2/posts?per_page=100&page=1&_fields=link,title,date_gmt,modified_gmt,content":
            wp_answer([post], pages=2),
        f"{ETFS}/wp-json/wp/v2/posts?per_page=100&page=2&_fields=link,title,date_gmt,modified_gmt,content":
            wp_answer([], pages=2),
        f"{ETFS}/wp-json/wp/v2/pages?per_page=100&page=1&_fields=link,title,date_gmt,modified_gmt,content":
            wp_answer([webinars]),
        f"{ETFS}/wp-json/wp/v2/podcasts?per_page=100&page=1&_fields=link,title,date_gmt,modified_gmt,content":
            wp_answer([]),
        **{f"{RS}/{n}-sitemap.xml": sitemap((f"{RS}/{n}-x/", "2026-01-01")) for n in inventory.RS_SITEMAPS},
        f"{RS}/webinars/": Response(text='href="https://lp.returnstacked.com/w2/?x=1" href="https://lp.returnstacked.com/w1/"'),
    })
    videos = [Item("https://www.youtube.com/watch?v=v1", "youtube", "youtube")]
    items, ok = inventory.discover(f, {"site", "pdf", "youtube"}, channel_items=lambda: videos)
    assert ok == {"etfs-api", "rs-sitemaps", "webinars", "literature", "youtube"}
    kinds = [(it.kind, it.url) for it in items]
    assert ("etfs-post", f"{ETFS}/p/") in kinds and ("webinar", "https://lp.returnstacked.com/w2/") in kinds
    assert ("pdf", f"{ETFS}/lit/a.pdf") in kinds and kinds[-1] == ("youtube", "https://www.youtube.com/watch?v=v1")
    assert items[0].title == "P & Q" and items[0].published == "2025-12-01" and items[0].lastmod.endswith("+00:00")
    assert [k for k, _ in kinds].count("webinar") == 2

    def down():
        raise OSError("down")
    items, ok = inventory.discover(Fetcher({}), {"site", "pdf", "youtube"}, channel_items=down)
    assert items == [] and ok == set()
    assert inventory.discover(f, {"youtube"}, channel_items=lambda: [])[1] == {"youtube"}
    assert inventory.discover(Fetcher({}), {"site"}) == ([], set())


@pytest.fixture
def base(tmp_path):
    b = tmp_path / "private" / "returnstacked"
    b.mkdir(parents=True)
    return b


def test_process_html_from_the_api_writes_the_page_and_queues_unknown_pdfs(base):
    it = Item(f"{ETFS}/p/", "etfs-post", "etfs-api", title="P", published="2025-01-01",
              html='<p>body</p><a href="/x.pdf">x</a><iframe src="https://youtu.be/abcdefghijk"></iframe>')
    manifest = {}
    found = sync.process_html(None, it, manifest, "2026-12-05", base, to_md=to_md)
    entry = manifest[it.url]
    assert entry["path"] == "extracted/site/etfs/p.md" and entry["youtube_ids"] == ["abcdefghijk"]
    assert (base / entry["path"]).read_text().startswith("# P\n\n- Source: ")
    assert [p.url for p in found] == [f"{ETFS}/x.pdf"] and found[0].meta == {"found_in": it.url}


def test_process_html_fetches_a_page_reads_its_date_and_marks_404_as_gone(base):
    page = ("<html><head><title>Post - Return Stacked®</title></head><body>"
            "<div class='entry-content'><p>2024-3-5 | News</p><p>text</p></div></body></html>")
    f = Fetcher({f"{RS}/post/": Response(text=page), f"{RS}/dead/": Response(410)})
    manifest = {}
    sync.process_html(f, Item(f"{RS}/post/", "post", "rs-sitemaps", lastmod="2026-01-01"), manifest, "d", base,
                      to_md=to_md)
    assert manifest[f"{RS}/post/"]["published"] == "2024-03-05" and manifest[f"{RS}/post/"]["title"] == "Post"
    assert sync.process_html(f, Item(f"{RS}/dead/", "page", "rs-sitemaps"), manifest, "d", base, to_md=to_md) == []
    assert manifest[f"{RS}/dead/"] == {"kind": "page", "source": "rs-sitemaps", "status": "gone"}
    page2 = Item(f"{RS}/p2/", "page", "rs-sitemaps", html="<p>undated</p>", lastmod="2026-02-03T00:00:00")
    sync.process_html(f, page2, manifest, "d", base, to_md=to_md)
    assert "- Date: 2026-02-03" in (base / manifest[f"{RS}/p2/"]["path"]).read_text()


def test_process_pdf_downloads_extracts_with_page_markers_and_skips_by_etag_on_verify(base):
    url = f"{ETFS}/lit/RSST Brief.pdf"
    f = Fetcher({url: Response(content=b"%PDF", headers={"etag": "e1", "content-length": "4"})})
    manifest = {}
    sync.process_pdf(f, Item(url, "pdf", "literature", meta={"found_in": "page"}), manifest, "d", base,
                     verify=False, engines=[("fake", pdf_engine)])
    entry = manifest[url]
    assert entry["path"] == "extracted/pdf/rsst-brief/content.md" and entry["etag"] == "e1"
    assert (base / entry["path"]).read_text().startswith("[PAGE 1]\ntext of RSST Brief.pdf")
    assert (base / "raw" / "pdf" / "RSST Brief.pdf").read_bytes() == b"%PDF"
    f.pages[url] = Response(headers={"etag": "e1", "content-length": "4"})
    f.calls.clear()
    sync.process_pdf(f, Item(url, "pdf", "literature"), manifest, "d", base, verify=True, engines=[])
    assert f.calls == [("HEAD", url)]


def test_process_pdf_reextracts_only_a_changed_pdf_and_marks_a_vanished_one(base):
    url = f"{ETFS}/a.pdf"
    f = Fetcher({url: Response(content=b"v1", headers={"etag": "e1"})})
    manifest = {}
    calls = []

    def engine(pdf):
        calls.append(pdf.read_bytes())
        return [(1, "t")]
    sync.process_pdf(f, Item(url, "pdf", "linked"), manifest, "d", base, verify=False, engines=[("e", engine)])
    f.pages[url] = Response(content=b"v1", headers={"etag": "e2"})
    sync.process_pdf(f, Item(url, "pdf", "linked"), manifest, "d", base, verify=True, engines=[("e", engine)])
    f.pages[url] = Response(content=b"v2")
    sync.process_pdf(f, Item(url, "pdf", "linked"), manifest, "d", base, verify=False, engines=[("e", engine)])
    assert calls == [b"v1", b"v2"]
    f.pages[url] = Response(404)
    sync.process_pdf(f, Item(url, "pdf", "linked"), manifest, "d", base, verify=False, engines=[])
    assert manifest[url]["status"] == "gone"
    sync.process_pdf(f, Item(f"{ETFS}/never.pdf", "pdf", "linked"), manifest, "d", base, verify=False, engines=[])
    assert f"{ETFS}/never.pdf" not in manifest


class YT:
    """Stand-in for oq_brain.youtube: info, info_markdown, transcribe and deep without subprocesses."""

    def __init__(self):
        self.transcribed, self.deepened = [], []

    def info(self, vid):
        return {"id": vid, "title": f"T {vid}", "published": "2025-01-01", "duration": 60, "description": "",
                "chapters": []}

    def transcribe(self, meta, raw, out, *, vocab):
        self.transcribed.append(meta["id"])
        out.mkdir(parents=True)
        (out / "timeline.md").write_text("- [00:00:01] hi\n")

    def deep(self, meta, raw, out, *, vocab, diarize, keep_video):
        if meta["id"] == "bad":
            raise RuntimeError("no GPU")
        self.deepened.append((meta["id"], diarize, keep_video))
        out.mkdir(parents=True, exist_ok=True)
        (out / "timeline.md").write_text("- [00:00:01] SPEAKER_00: hi\n")


def test_process_youtube_writes_info_transcribes_once_and_keeps_the_deep_link(base):
    yt = YT()
    url = "https://www.youtube.com/watch?v=v1"
    manifest = {url: {"kind": "youtube", "deep": "extracted/youtube/v1/deep/timeline.md"}}
    it = Item(url, "youtube", "youtube", meta={"id": "v1"})
    sync.process_youtube(it, manifest, "d", base, transcripts=True, yt=yt)
    sync.process_youtube(it, manifest, "d", base, transcripts=True, yt=yt)
    assert yt.transcribed == ["v1"] and manifest[url]["transcript"] == "extracted/youtube/v1/transcript/timeline.md"
    assert manifest[url]["deep"].endswith("deep/timeline.md") and (base / manifest[url]["path"]).exists()
    sync.process_youtube(Item("u2", "youtube", "youtube", meta={"id": "v2"}), manifest, "d", base,
                         transcripts=False, yt=yt)
    assert "transcript" not in manifest["u2"]


def _site(base, manifest):
    (base / "manifest.json").write_text(json.dumps(manifest))


def test_status_reports_pending_and_vanished_without_writing(base, caplog):
    _site(base, {f"{RS}/old/": {"source": "rs-sitemaps", "path": "x.md"}})
    items = [Item(f"{RS}/new/", "post", "rs-sitemaps")]
    with caplog.at_level(logging.INFO):
        report = sync.status(base, {"site"}, discover=lambda only: (items, {"rs-sitemaps"}))
    assert report == {"pending": {"new/post": 1}, "gone": [f"{RS}/old/"]}
    assert sync.status(base, {"site"}, discover=lambda only: ([], set())) == {"pending": {}, "gone": []}


def test_sync_processes_the_queue_saves_the_manifest_and_writes_the_catalog(base, tmp_path):
    _site(base, {f"{RS}/old/": {"source": "rs-sitemaps", "kind": "post", "path": "x.md"},
                 f"{RS}/keep/": {"source": "rs-sitemaps", "kind": "post", "path": "x.md"}})
    (base / "x.md").write_text("x")
    page = Item(f"{RS}/p/", "post", "rs-sitemaps", html='<p>a</p><a href="https://www.returnstacked.com/l.pdf">l</a>')
    video = Item("https://www.youtube.com/watch?v=v1", "youtube", "youtube", meta={"id": "v1"})
    broken = Item(f"{RS}/broken/", "post", "rs-sitemaps")
    keep = Item(f"{RS}/keep/", "post", "rs-sitemaps")
    f = Fetcher({f"{RS}/l.pdf": Response(content=b"%PDF"), f"{RS}/broken/": OSError("timeout")})
    catalog = tmp_path / "catalog.md"
    errors = sync.sync(base, catalog, {"site", "pdf", "youtube"}, f, today="2026-12-05",
                       discover=lambda only: ([page, video, broken, keep], {"rs-sitemaps", "youtube"}),
                       to_md=to_md, engines=[("e", pdf_engine)], yt=YT(), accept_gone=True)
    saved = mf.load(base / "manifest.json")
    assert errors == [(f"{RS}/broken/", "OSError: timeout")]
    assert saved[f"{RS}/old/"]["status"] == "gone" and saved[f"{RS}/l.pdf"]["source"] == "linked"
    assert saved["https://www.youtube.com/watch?v=v1"]["transcript"] and catalog.exists()


def test_sync_with_a_limit_skips_gone_and_without_pdf_skips_pdfs(base, tmp_path):
    _site(base, {f"{RS}/old/": {"source": "rs-sitemaps", "path": "x.md"}})
    pdf = Item(f"{RS}/l.pdf", "pdf", "literature")
    pages = [Item(f"{RS}/p{i}/", "post", "rs-sitemaps", html='<a href="/l.pdf">l</a>') for i in range(2)]
    errors = sync.sync(base, tmp_path / "c.md", {"site"}, Fetcher({}), today="d",
                       discover=lambda only: ([pdf, *pages], {"rs-sitemaps"}), to_md=to_md, engines=[], yt=YT(),
                       limit=2)
    saved = mf.load(base / "manifest.json")
    assert errors == [] and "status" not in saved[f"{RS}/old/"] and f"{RS}/l.pdf" not in saved
    assert f"{RS}/p0/" in saved and f"{RS}/p1/" not in saved


def test_sync_holds_a_partial_listing(base, tmp_path, caplog):
    _site(base, {f"{RS}/{i}/": {"source": "rs-sitemaps", "path": "x.md"} for i in range(3)})
    with caplog.at_level(logging.WARNING):
        sync.sync(base, tmp_path / "c.md", {"site"}, Fetcher({}), today="d",
                  discover=lambda only: ([], {"rs-sitemaps"}), to_md=to_md, engines=[], yt=YT())
    assert all("status" not in e for e in mf.load(base / "manifest.json").values())
    assert "rs-sitemaps: 3 items would vanish at once" in caplog.text


def test_sync_queues_a_linked_pdf_once(base, tmp_path):
    pages = [Item(f"{RS}/p{i}/", "post", "rs-sitemaps", html=f'<a href="{RS}/l.pdf">l</a>') for i in range(2)]
    f = Fetcher({f"{RS}/l.pdf": Response(content=b"%PDF")})
    sync.sync(base, tmp_path / "c.md", {"site", "pdf"}, f, today="d", discover=lambda only: (pages, set()),
              to_md=to_md, engines=[("e", pdf_engine)], yt=YT())
    assert f.calls.count(("GET", f"{RS}/l.pdf")) == 1


def test_deep_runs_the_priority_videos_records_the_link_and_reports_failures(base, tmp_path):
    (base / "priority.txt").write_text("# deep layer\nv1  # a webinar\n\nbad\n")
    yt = YT()
    catalog = tmp_path / "c.md"
    assert sync.deep(base, catalog, [], yt=yt) == ["bad: no GPU"]
    assert sync.deep(base, catalog, ["v1"], yt=yt, diarize=False) == []          # done already: skipped
    assert sync.deep(base, catalog, ["v1"], yt=yt, force=True, keep_video=True) == []
    assert yt.deepened == [("v1", True, False), ("v1", True, True)]
    assert mf.load(base / "manifest.json")["https://www.youtube.com/watch?v=v1"]["deep"] == \
        "extracted/youtube/v1/deep/timeline.md"


def test_reextract_pdfs_rewrites_every_pdf_in_place_with_page_markers(base):
    (base / "raw" / "pdf").mkdir(parents=True)
    (base / "raw" / "pdf" / "a.pdf").write_bytes(b"%PDF")
    _site(base, {f"{ETFS}/a.pdf": {"kind": "pdf", "path": "extracted/pdf/a/content.md"},
                 f"{ETFS}/gone.pdf": {"kind": "pdf", "path": "extracted/pdf/gone/content.md"},
                 f"{RS}/p/": {"kind": "post"}})
    done, failed = sync.reextract_pdfs(base, engines=[("e", pdf_engine)])
    assert done == ["a.pdf"] and failed == ["gone.pdf: raw file missing"]
    assert (base / "extracted/pdf/a/content.md").read_text().startswith("[PAGE 1]")
    done, failed = sync.reextract_pdfs(base, engines=[])
    assert done == [] and failed[0].startswith("a.pdf: ") and failed[1] == "gone.pdf: raw file missing"


def test_lock_lets_one_writer_in_at_a_time(base):
    with sync.lock(base):
        with pytest.raises(RuntimeError, match="another sync, deep or update is running"):
            with sync.lock(base):
                pass
    with sync.lock(base):
        pass
