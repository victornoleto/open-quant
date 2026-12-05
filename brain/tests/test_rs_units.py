"""Units of absorption: transcript alignment, the destination of every item, the input text and the deep rule."""
import pytest
from rs_fakes import add_page, add_video, build_corpus, filler, official_transcript, words

from oq_brain.returnstacked import units

V = "https://www.youtube.com/watch?v="


@pytest.fixture
def corpus(tmp_path):
    return build_corpus(tmp_path)


def test_timeline_lines_with_and_without_speaker():
    md = "## 00:00:00 - 00:01:00 · f001.jpg\n- [00:00:05] SPEAKER_00: Hello world\n- [00:01:10] bye\n"
    assert units.timeline_lines(md) == [(5, "Hello world"), (70, "bye")]


def test_official_turns_at_line_start_and_inline_with_a_space():
    md = "**[00:00:00]Rodrigo Gordillo:** Hi. **[00:00:12] Corey Hoffstein:** Hello\n**[00:01:02]Adam Butler:** All"
    assert units.official_turns(md) == [(0, "Rodrigo Gordillo", "Hi."), (12, "Corey Hoffstein", "Hello"),
                                        (62, "Adam Butler", "All")]


def test_official_offset_is_the_median_of_turn_starts():
    lines = [(t + 60, f"w{t} x{t} y{t} z{t} k{t} end") for t in range(0, 600, 30)]
    turns = [(t, "A", f"w{t} x{t} y{t} z{t} k{t} other") for t in range(0, 600, 30)]
    assert units.official_offset(turns, lines) == 60
    assert units.official_offset(turns[:2], lines) is None  # fewer than 3 matches
    assert units.official_offset([(0, "A", "too short")], lines) is None


def test_shift_official_rewrites_only_turn_stamps_and_never_goes_negative():
    assert units.shift_official("**[00:01:00]Corey Hoffstein:** says [00:00:10]", 65) == \
        "**[00:02:05]Corey Hoffstein:** says [00:00:10]"
    assert units.shift_official("**[00:00:30] A:** x", -60) == "**[00:00:00] A:** x"


def test_cut_source_finds_the_video_and_the_instant():
    long = [(i * 30, f"a{i} b{i} c{i} d{i} e{i} f{i} g{i}") for i in range(80)]
    index = {"V1": units.ngram_index(long, units.CUT_N), "V0": {}}
    cut = units.tokens(" ".join(text for _, text in long[40:50]))
    assert units.cut_source(cut, index) == ("V1", 1200)
    assert units.cut_source(units.tokens("nothing to do " * 20), index) is None
    assert units.cut_source(["short"], index) is None
    assert units.cut_source(cut, {}) is None


def test_paragraph_markers_number_each_block_of_the_body():
    assert units.mark_paragraphs("First.\n\n| a |\n|---|\n\n\n## Head\n") == \
        "[PARA 1]\nFirst.\n\n[PARA 2]\n| a |\n|---|\n\n[PARA 3]\n## Head\n"


def _plan(corpus):
    base, manifest = corpus
    a = units.plan_units(manifest, base)
    return base, manifest, a, {u.slug: u for u in a.units}


def test_every_item_lands_exactly_once(corpus):
    _base, manifest, a, by = _plan(corpus)
    assert set(a.placed) | set(a.skipped) == set(manifest) and not set(a.placed) & set(a.skipped)
    role = {u: r for u, (_, r) in a.placed.items()}
    assert role[V + "V1aaaaaaaaa"] == "covered" and role[V + "V2bbbbbbbbb"] == "cut"
    assert role[V + "V3ccccccccc"] == "batch" and role["https://lp.returnstacked.com/introducing-rssy/"] == "context"
    assert a.skipped["https://www.returnstacked.com/login/"] == "short"
    assert a.skipped["https://www.returnstacked.com/disclaimers/"] == "legal"
    assert a.skipped["https://www.returnstacked.com/members/"] == "repeated template (= rs-page-index)"
    assert set(by) == {"rs-post-trend-post", "rs-etfs-rsst-return-stacked-us-stocks-managed-futures", "rs-page-index",
                       "rs-podcast-trend-carry", "rs-yt-V4ddddddddd", "rs-cuts-2025"}


def test_the_podcast_unit_covers_its_video_and_carries_the_cut(corpus):
    *_, by = _plan(corpus)
    pod = by["rs-podcast-trend-carry"]
    assert (pod.kind, pod.video_id, pod.offset, pod.layer) == ("podcast", "V1aaaaaaaaa", 60, "official")
    assert [(c.video_id, c.at) for c in pod.cuts] == [("V2bbbbbbbbb", 1200)]


def test_the_webinar_gets_its_landing_page_and_is_the_only_deep_candidate(corpus):
    base, manifest, a, by = _plan(corpus)
    assert by["rs-yt-V4ddddddddd"].context == ["extracted/site/lp/introducing-rssy.md"]
    assert units.deep_candidates(manifest, a) == ["V4ddddddddd"]
    assert by["rs-cuts-2025"].members == ["V3ccccccccc"]
    deep = base / "extracted/youtube/V4ddddddddd/deep"
    deep.mkdir()
    (deep / "timeline.md").write_text("- [00:00:01] SPEAKER_00: hi\n")
    a = units.plan_units(manifest, base)
    assert units.deep_candidates(manifest, a) == [] and units.deep_candidates(manifest, a, include_done=True)


def test_deep_candidates_by_keyword_or_ticker_in_the_title(corpus):
    base, manifest = corpus
    add_video(base, manifest, "V6fffffffff", "Why RSSB matters", "2026-01-01", 1500,
              [(30 * j, words("y", j)) for j in range(50)])
    add_video(base, manifest, "V7ggggggggg", "Plain talk", "2026-01-02", 1500,
              [(30 * j, words("u", j)) for j in range(50)])
    assert units.deep_candidates(manifest, units.plan_units(manifest, base)) == ["V4ddddddddd", "V6fffffffff"]


def test_an_orphan_cut_moves_when_its_source_arrives(corpus):
    base, manifest = corpus
    add_video(base, manifest, "V5eeeeeeeee", "Source", "2025-01-01", 1200, [(30 * j, words("z", j)) for j in range(40)])
    by = {u.slug: u for u in units.plan_units(manifest, base).units}
    assert "rs-cuts-2025" not in by and [c.video_id for c in by["rs-yt-V5eeeeeeeee"].cuts] == ["V3ccccccccc"]


def test_an_undated_orphan_goes_to_the_undated_batch(corpus):
    base, manifest = corpus
    add_video(base, manifest, "V8hhhhhhhhh", "Undated", "", 200, [(30 * j, words("n", j)) for j in range(6)])
    by = {u.slug: u for u in units.plan_units(manifest, base).units}
    assert by["rs-cuts-undated"].members == ["V8hhhhhhhhh"]


def test_the_same_title_on_the_other_site_is_one_unit_kept_by_the_longer_body(corpus):
    base, manifest = corpus
    add_page(base, manifest, "https://www.returnstackedetfs.com/trend-post-etfs/", "etfs-post",
             "extracted/site/etfs/trend-post-etfs.md", "Trend post", "RSST " + words("q", 1) * 150,
             published="2026-10-02")
    a = units.plan_units(manifest, base)
    by = {u.slug: u for u in a.units}
    assert "rs-post-trend-post" not in by
    assert by["rs-post-trend-post-etfs"].others == ["https://www.returnstacked.com/trend-post/"]
    assert a.placed["https://www.returnstacked.com/trend-post/"] == ("rs-post-trend-post-etfs", "other")


def test_a_shorter_twin_on_the_other_site_joins_as_another_source(corpus):
    base, manifest = corpus
    add_page(base, manifest, "https://www.returnstackedetfs.com/trend-twin/", "etfs-post",
             "extracted/site/etfs/trend-twin.md", "Trend post", "short twin", published="2026-10-02")
    a = units.plan_units(manifest, base)
    assert a.placed["https://www.returnstackedetfs.com/trend-twin/"] == ("rs-post-trend-post", "other")


def test_the_same_episode_on_both_sites_is_one_podcast_unit(corpus):
    base, manifest = corpus
    turns = [(30 * i - 60, "Corey Hoffstein", words("v", i)) for i in range(2, 12)]
    add_page(base, manifest, "https://www.returnstacked.com/podcasts/trend-carry-rs/", "podcast",
             "extracted/site/rs/podcasts-trend-carry-rs.md", "Trend and Carry, on the other site",
             official_transcript(turns), youtube_ids=["V1aaaaaaaaa"])
    a = units.plan_units(manifest, base)
    assert [u.slug for u in a.units if u.kind == "podcast"] == ["rs-podcast-trend-carry"]
    assert a.placed["https://www.returnstacked.com/podcasts/trend-carry-rs/"] == ("rs-podcast-trend-carry", "other")


def test_an_official_podcast_without_a_video_and_a_podcast_page_as_context(corpus):
    base, manifest = corpus
    turns = [(30 * i, "Corey Hoffstein", words("w", i)) for i in range(10)]
    add_page(base, manifest, "https://www.returnstacked.com/podcasts/solo/", "podcast",
             "extracted/site/rs/podcasts-solo.md", "Solo episode", official_transcript(turns))
    add_page(base, manifest, "https://www.returnstacked.com/podcasts/notes/", "podcast",
             "extracted/site/rs/podcasts-notes.md", "Notes", "just notes", youtube_ids=["V4ddddddddd"])
    a = units.plan_units(manifest, base)
    by = {u.slug: u for u in a.units}
    assert by["rs-podcast-solo"].video_id is None and by["rs-podcast-solo"].offset is None
    assert a.placed["https://www.returnstacked.com/podcasts/notes/"] == ("rs-yt-V4ddddddddd", "context")


def test_missing_local_file_and_missing_transcript_are_skipped_with_a_reason(corpus):
    base, manifest = corpus
    (base / "extracted/site/rs/trend-post.md").unlink()
    del manifest[V + "V3ccccccccc"]["transcript"]
    a = units.plan_units(manifest, base)
    assert a.skipped["https://www.returnstacked.com/trend-post/"] == "no local file"
    assert a.skipped[V + "V3ccccccccc"] == "no transcript"


def test_a_short_post_is_still_content_but_an_empty_pdf_is_flagged(corpus):
    base, manifest = corpus
    add_page(base, manifest, "https://www.returnstacked.com/short-post/", "post", "extracted/site/rs/short-post.md",
             "Short post", filler("s", 900), published="2024-01-01")
    pdf_url = "https://www.returnstackedetfs.com/wp-content/uploads/pdf/Q2-Commentary.pdf"
    (base / "extracted/pdf/q2-commentary").mkdir(parents=True)
    (base / "extracted/pdf/q2-commentary/content.md").write_text("[PAGE 1]\n<!-- image -->\n")
    manifest[pdf_url] = {"kind": "pdf", "source": "literature", "title": "Q2-Commentary.pdf",
                         "path": "extracted/pdf/q2-commentary/content.md", "sha256": "x", "status": "ok"}
    a = units.plan_units(manifest, base)
    assert a.placed["https://www.returnstacked.com/short-post/"] == ("rs-post-short-post", "source")
    assert a.skipped[pdf_url] == "empty extraction (image PDF?)"


def test_a_pdf_unit_has_a_title_from_its_file_name_and_keeps_its_page_markers(corpus):
    base, manifest = corpus
    url = "https://www.returnstacked.com/wp-content/uploads/RSST-Product_Brief.pdf"
    (base / "extracted/pdf/rsst-product-brief").mkdir(parents=True)
    (base / "extracted/pdf/rsst-product-brief/content.md").write_text("[PAGE 1]\n" + filler("b", 400) + "\n\nmore\n")
    manifest[url] = {"kind": "pdf", "source": "literature", "title": "RSST-Product_Brief.pdf",
                     "path": "extracted/pdf/rsst-product-brief/content.md", "sha256": "x", "status": "ok"}
    a = units.plan_units(manifest, base)
    unit = {u.slug: u for u in a.units}["rs-pdf-rsst-product-brief"]
    assert unit.title == "RSST Product Brief"
    text = units.build_input(unit, manifest, base)
    assert text.startswith("[PAGE 1]\n") and "[PARA" not in text


def test_slug_collisions_get_the_site_and_then_a_number(corpus):
    base, manifest = corpus
    for host, short in (("www.returnstackedetfs.com", "etfs"), ("lp.returnstacked.com", "lp")):
        add_page(base, manifest, f"https://{host}/trend-post/", "post", f"extracted/site/{short}/trend-post.md",
                 f"Other {short}", filler(short[0] + "x", 3500))
    add_page(base, manifest, "https://www.returnstacked.com/trend-post-etfs/", "post",
             "extracted/site/rs/trend-post-etfs.md", "Third", filler("tt", 3500))
    slugs = {u.source: u.slug for u in units.plan_units(manifest, base).units}
    assert slugs["https://lp.returnstacked.com/trend-post/"] == "rs-post-trend-post"           # sorted by URL
    assert slugs["https://www.returnstacked.com/trend-post-etfs/"] == "rs-post-trend-post-etfs"
    assert slugs["https://www.returnstackedetfs.com/trend-post/"] == "rs-post-trend-post-etfs-2"
    assert slugs["https://www.returnstacked.com/trend-post/"] == "rs-post-trend-post-rs"


def test_build_input_is_deterministic_shifts_official_numbers_paragraphs_and_hides_fund_noise(corpus):
    base, manifest, _a, by = _plan(corpus)
    fund = by["rs-etfs-rsst-return-stacked-us-stocks-managed-futures"]
    text = units.build_input(fund, manifest, base)
    assert text == units.build_input(fund, manifest, base)
    assert "Expense Ratio" in text and "$32.95" not in text and "\n---\n\n[PARA 1]\n# RSST\n" in text
    podcast = units.build_input(by["rs-podcast-trend-carry"], manifest, base)
    assert "**[00:20:00]Corey Hoffstein:** va40" in podcast and "[PARA" not in podcast


def test_build_input_of_a_video_and_a_batch_carries_the_timeline_and_the_landing_page(corpus):
    base, manifest, _a, by = _plan(corpus)
    video = units.build_input(by["rs-yt-V4ddddddddd"], manifest, base)
    assert video.startswith("# Introducing RSSY: a live deep dive\n") and "- [00:15:00] ka30" in video
    assert "## Context: extracted/site/lp/introducing-rssy.md" in video
    batch = units.build_input(by["rs-cuts-2025"], manifest, base)
    assert "## Orphan cut (V3ccccccccc, 2025-03-01, 00:04:00)" in batch and "- [00:00:30] za1" in batch


def test_build_input_of_a_deep_video_reads_the_deep_timeline(corpus):
    base, manifest = corpus
    deep = base / "extracted/youtube/V4ddddddddd/deep"
    deep.mkdir()
    (deep / "timeline.md").write_text("- [00:00:01] SPEAKER_00: deep words\n")
    unit = {u.slug: u for u in units.plan_units(manifest, base).units}["rs-yt-V4ddddddddd"]
    assert unit.layer == "deep" and "SPEAKER_00: deep words" in units.build_input(unit, manifest, base)


def test_orphans_of_one_year_share_a_batch_and_unmatched_or_untitled_pages_are_text(corpus):
    base, manifest = corpus
    add_video(base, manifest, "V9iiiiiiiii", "Another orphan", "2025-06-01", 200, [(30 * j, words("m", j)) for j in range(6)])
    add_page(base, manifest, "https://lp.returnstacked.com/lonely/", "webinar", "extracted/site/lp/lonely.md",
             "Nothing matches this", filler("o", 3500))
    add_page(base, manifest, "https://www.returnstacked.com/untitled/", "post", "extracted/site/rs/untitled.md", "",
             filler("e", 3500))
    a = units.plan_units(manifest, base)
    by = {u.slug: u for u in a.units}
    assert by["rs-cuts-2025"].members == ["V3ccccccccc", "V9iiiiiiiii"]
    assert a.placed["https://lp.returnstacked.com/lonely/"] == ("rs-page-lonely", "source")
    assert a.placed["https://www.returnstacked.com/untitled/"] == ("rs-post-untitled", "source")
