"""returnstacked distill: prompt and context, the input hash, alerts, rendering, the incremental run and recomputing
alerts from the stored model JSON."""
import json
from copy import deepcopy
from pathlib import Path

import pytest
from rs_fakes import build_corpus

from oq_brain import llm, quotes
from oq_brain.returnstacked import distill, units

REPO = Path(__file__).resolve().parents[2]
PROMPTS = distill.load_prompts(REPO / "brain/sources/returnstacked")
GOOD = {
    "document_date": "", "products": ["RSST"], "topics": ["trend-following"],
    "speakers": [{"name": "Corey Hoffstein", "affiliation": "Newfound"}],
    "tldr": [{"text": "Trend protects after the first shock [UNCERTAIN].", "where": "t=1200"},
             {"text": "Read with [book-carver-2015].", "where": "t=1230"},
             {"text": "Issuer window.", "where": "t=1230"}],
    "claims": [{"key": "trend-protects-after-first-shock", "statement": "Trend | helps.", "who": "Corey Hoffstein",
                "where": "t=1200", "basis": "argument"}],
    "numbers": [{"value": "12.5%", "metric": "return", "series": "SG Trend", "period": "2022", "as_of": "2022-12-31",
                 "nature": "live", "where": "t=1230"}],
    "product_method": [{"fact": "new sub-adviser", "date": "2026-04", "change": True},
                       {"fact": "fee unchanged", "date": "", "change": False}],
    "how_to_test": ["Run `studies/001-x/REPORT.md` over 2022."],
    "caveats": ["Issuer window."],
    "quotes": [{"text": "trend is a crisis alpha strategy in most cases", "where": "t=1230"}],
}


def fake(data=GOOD, error=None):
    calls = []

    def call(prompt, *, system, model, schema=None, read_dir=None):
        calls.append({"prompt": prompt, "system": system, "model": model, "schema": schema, "read_dir": read_dir})
        if error:
            raise llm.LLMError(error)
        return llm.Result(deepcopy(data), "", 0.5, 1000, 200, 12.0)
    call.calls = calls
    return call


@pytest.fixture
def env(tmp_path):
    base, manifest = build_corpus(tmp_path / "private")
    root = tmp_path / "repo"
    (root / "studies/001-x").mkdir(parents=True)
    (root / "studies/001-x/REPORT.md").write_text("# Trend sleeve\n\nbody\n")
    (root / "studies/002-y").mkdir()
    (root / "brain/sources/books/summary").mkdir(parents=True)
    (root / "brain/sources/books/summary/carver-2015.md").write_text("---\nid: book-carver-2015\n---\n")
    return base, manifest, root, units.plan_units(manifest, base)


def _unit(env, slug):
    return {u.slug: u for u in env[3].units}[slug]


def test_prompts_fill_topics_and_products():
    assert "trend-following" in PROMPTS.system and "RSST" in PROMPTS.system and "{topics}" not in PROMPTS.system
    assert "portable-alpha" in PROMPTS.topics and PROMPTS.schema["required"][0] == "document_date"


def test_model_for_video_and_pdf_is_opus_and_text_is_sonnet(env):
    assert distill.model_for(_unit(env, "rs-yt-V4ddddddddd")) == distill.OPUS
    assert distill.model_for(_unit(env, "rs-post-trend-post")) == distill.SONNET
    assert distill.model_for(units.Unit("rs-pdf-a", "text", "", "", "", "", "text")) == distill.OPUS


def test_context_block_lists_books_studies_and_keys(env):
    _, _, root, _ = env
    block = distill.context_block(root, ["a-key"])
    assert "## Books\n\nbook-carver-2015" in block and "- `studies/001-x/REPORT.md`: Trend sleeve" in block
    assert block.endswith("## Keys in use\n\na-key") and "002-y" not in block
    assert distill.context_block(root / "nowhere", []).endswith("(none yet)")


def test_user_prompt_describes_the_unit(env):
    base, manifest, root, _ = env
    pod, video, batch = (_unit(env, s) for s in ("rs-podcast-trend-carry", "rs-yt-V4ddddddddd", "rs-cuts-2025"))
    p = distill.user_prompt(pod, "INPUT", "CONTEXT", base)
    assert p.startswith("CONTEXT\n\n## Unit\n\n- id: rs-podcast-trend-carry") and p.endswith("## Input\n\nINPUT")
    assert "already converted to the video (offset of 60 s)" in p and "- video: https://www.youtube.com/watch?v=V1" in p
    pod.offset = None
    assert "offset to the video was not measured" in distill.user_prompt(pod, "", "", base)
    assert "- other source: x" in distill.user_prompt(units.Unit("s", "text", "t", "", "u", "p", "text", others=["x"]),
                                                       "", "", base)
    assert "where = <id> t=<seconds>" in distill.user_prompt(batch, "", "", base)
    video.deep_dir = "extracted/youtube/V4ddddddddd/deep"
    assert "sheet_NN.jpg" in distill.user_prompt(video, "", "", base)


def test_input_sha_moves_with_input_prompt_schema_or_model():
    a = distill.input_sha("text", PROMPTS, "m")
    assert a == distill.input_sha("text", PROMPTS, "m")
    assert len({a, distill.input_sha("other", PROMPTS, "m"), distill.input_sha("text", PROMPTS, "n"),
                distill.input_sha("text", PROMPTS._replace(system="x"), "m")}) == 4


def test_theses_keys_by_count_then_name(tmp_path):
    (tmp_path / "a.md").write_text("- **[b-key]** x\n- **[a-key]** y\n")
    (tmp_path / "b.md").write_text("- **[b-key]** z\n")
    assert distill.theses_keys(tmp_path, ["curated"]) == ["curated", "b-key", "a-key"]
    assert distill.theses_keys(tmp_path / "none", [], limit=1) == []


def test_render_writes_frontmatter_sections_links_and_cuts(env):
    pod = _unit(env, "rs-podcast-trend-carry")
    md = distill.render(GOOD, pod, meta={"distilled": {"input_sha256": "abc"}, "alerts": ["one"]})
    assert md.startswith("---\nid: rs-podcast-trend-carry\ntitle: \"Trend and Carry\"\n")
    assert 'authors: "Corey Hoffstein"' in md and 'year: "2025"' in md and 'alerts: ["one"]' in md
    assert "- Trend protects after the first shock [UNCERTAIN]. " \
           "([t=1200](https://www.youtube.com/watch?v=V1aaaaaaaaa&t=1200s))" in md
    assert "- **[trend-protects-after-first-shock]** Trend | helps. (Corey Hoffstein · " in md
    assert "| 12.5% | return | SG Trend | 2022 | 2022-12-31 | live |" in md and "**2026-04** new sub-adviser · change" in md
    assert "- **undated** fee unchanged" in md
    assert md.rstrip().endswith("([00:20:00](https://www.youtube.com/watch?v=V1aaaaaaaaa&t=1200s))")
    assert quotes.public_violations(md) == []
    empty = {**GOOD, "claims": [], "numbers": [], "product_method": [], "how_to_test": [], "caveats": [],
             "quotes": [], "speakers": []}
    text = distill.render(empty, _unit(env, "rs-post-trend-post"), meta={})
    assert text.count("_None._") == 6 and "## Cuts\n\n_No cut attached._" in text and 'authors: ""' in text


def test_each_quote_is_its_own_paragraph_so_the_gate_counts_them_apart(env):
    words = " ".join(f"w{i}" for i in range(20))
    data = {**GOOD, "quotes": [{"text": words, "where": "t=1"}, {"text": words, "where": "t=2"}]}
    assert quotes.public_violations(distill.render(data, _unit(env, "rs-post-trend-post"), meta={})) == []


def test_render_links_a_batch_member_and_leaves_a_text_locator_alone(env):
    batch = _unit(env, "rs-cuts-2025")
    md = distill.render({**GOOD, "tldr": [{"text": "x", "where": "V3ccccccccc t=30"},
                                          {"text": "y", "where": "Vzzzzzzzzzz t=5"},
                                          {"text": "z", "where": "para. 2"}]}, batch, meta={})
    assert "([V3ccccccccc t=30](https://www.youtube.com/watch?v=V3ccccccccc&t=30s))" in md
    assert "(Vzzzzzzzzzz t=5)" in md and "- z (para. 2)" in md


def test_alerts_cover_the_shared_checks_and_the_source_checks(env):
    base, manifest, root, a = env
    pod = _unit(env, "rs-podcast-trend-carry")
    text = units.build_input(pod, manifest, base)
    bad = {**GOOD, "products": ["RSST", "ZZZZ"], "topics": ["gold"],
           "claims": [{"key": "Not Kebab", "statement": "mail me@home.org; see `tools/nope.py` and "
                       "`brain/private/returnstacked/x.md`", "who": "x", "where": "somewhere", "basis": "argument"}],
           "numbers": [{**GOOD["numbers"][0], "value": "99.9%"}]}
    md = distill.render(bad, pod, meta={})
    found = distill.alerts(bad, text, md, PROMPTS, root, {"book-carver-2015"})
    assert "key out of pattern: 'Not Kebab'" in found and "unknown ticker absent from the input: ZZZZ" in found
    assert "e-mail not in the input: me@home.org" in found and "repo path does not exist: tools/nope.py" in found
    assert "private path in the summary: brain/private/returnstacked/x.md" in found
    assert "claim without a locator: Not Kebab" in found and "topic outside the vocabulary: gold" in found
    assert "number '99.9%' (return) does not appear in the input" in found
    assert distill.alerts(GOOD, "12.5% at [00:20:00] and [00:20:30] " * 3, distill.render(GOOD, pod, meta={}),
                          PROMPTS, root, {"book-carver-2015"}) == []


def test_run_distills_new_units_newest_first_stores_input_and_json_and_skips_unchanged(env):
    base, manifest, root, a = env
    call = fake()
    outs = distill.run(a, manifest, base, root, PROMPTS, call=call, only=["rs-podcast-trend-carry", "rs-post-trend-post"])
    assert [(o.slug, o.action) for o in outs] == [("rs-post-trend-post", "written"), ("rs-podcast-trend-carry", "written")]
    summary = root / "brain/sources/returnstacked/summary/podcast-trend-carry.md"
    unit_dir = base / "units/podcast-trend-carry"
    stored = json.loads((unit_dir / "summary.json").read_text())
    assert stored["data"] == GOOD and stored["distilled"]["model"] == distill.SONNET
    assert (unit_dir / "input.md").read_text().startswith("# Trend and Carry")
    assert summary.read_text().startswith("---\nid: rs-podcast-trend-carry")
    assert "## Keys in use" in call.calls[0]["prompt"] and call.calls[0]["schema"] == PROMPTS.schema
    again = distill.run(a, manifest, base, root, PROMPTS, call=fake(error="never"), only=["rs-podcast-trend-carry"])
    assert [o.action for o in again] == ["kept"] and again[0].alerts == stored["distilled"]["alerts"]


def test_run_rewrites_only_the_cuts_when_a_cut_arrives(env):
    base, manifest, root, a = env
    distill.run(a, manifest, base, root, PROMPTS, call=fake(), only=["rs-podcast-trend-carry"])
    pod = _unit(env, "rs-podcast-trend-carry")
    pod.cuts.append(units.Cut("V9", "New cut", 60, "V1aaaaaaaaa", 30))
    outs = distill.run(a, manifest, base, root, PROMPTS, call=fake(error="never"), only=["rs-podcast-trend-carry"])
    assert outs[0].action == "cuts"
    assert "[New cut](https://www.youtube.com/watch?v=V9)" in \
        (root / "brain/sources/returnstacked/summary/podcast-trend-carry.md").read_text()


def test_run_limit_dry_run_force_model_and_deep_read_dir(env):
    base, manifest, root, a = env
    call = fake()
    outs = distill.run(a, manifest, base, root, PROMPTS, call=call, limit=1)
    assert [o.action for o in outs].count("written") == 1 and [o.action for o in outs].count("pending") == 5
    assert [o.action for o in distill.run(a, manifest, base, root, PROMPTS, call=call, dry_run=True)].count("kept") == 1
    video = _unit(env, "rs-yt-V4ddddddddd")
    video.deep_dir = "extracted/youtube/V4ddddddddd/deep"
    (base / video.deep_dir).mkdir()
    (base / video.deep_dir / "timeline.md").write_text("- [00:00:01] SPEAKER_00: hi\n")
    distill.run(a, manifest, base, root, PROMPTS, call=call, only=[video.slug], model="m-x")
    assert call.calls[-1]["model"] == "m-x" and call.calls[-1]["read_dir"] == (base / video.deep_dir).resolve()
    first = outs[0].slug
    assert distill.run(a, manifest, base, root, PROMPTS, call=call, only=[first], force=True)[0].action == "written"


def test_run_keeps_the_old_summary_on_failure_stops_on_quota_and_reports_a_missing_file(env):
    base, manifest, root, a = env
    outs = distill.run(a, manifest, base, root, PROMPTS, call=fake(error="model overloaded"), limit=2)
    assert [o.action for o in outs[:2]] == ["failed", "failed"] and outs[0].error == "model overloaded"
    outs = distill.run(a, manifest, base, root, PROMPTS, call=fake(error="5-hour usage limit reached"))
    assert [o.action for o in outs] == ["failed"]
    (base / "extracted/site/rs/trend-post.md").unlink()
    outs = distill.run(a, manifest, base, root, PROMPTS, call=fake(), only=["rs-post-trend-post"])
    assert outs[0].action == "no-file"


def test_recompute_alerts_from_the_stored_json_without_a_call(env):
    base, manifest, root, a = env
    distill.run(a, manifest, base, root, PROMPTS, call=fake(), only=["rs-podcast-trend-carry"])
    summary = root / "brain/sources/returnstacked/summary/podcast-trend-carry.md"
    unit_dir = base / "units/podcast-trend-carry"
    stored = json.loads((unit_dir / "summary.json").read_text())
    stored["data"]["topics"] = ["gold"]
    (unit_dir / "summary.json").write_text(json.dumps(stored))
    outs = distill.recompute(a, base, root, PROMPTS)
    assert [(o.slug, o.action) for o in outs] == [("rs-podcast-trend-carry", "recomputed")]
    assert "topic outside the vocabulary: gold" in outs[0].alerts and "gold" in summary.read_text()
    assert json.loads((unit_dir / "summary.json").read_text())["distilled"]["alerts"] == outs[0].alerts


def _long_quote():
    return {**GOOD, "quotes": [{"text": " ".join(f"w{i}" for i in range(30)), "where": "para. 1"}]}


def test_a_gate_violation_gets_one_retry_with_the_violations_and_the_better_answer_wins(env):
    base, manifest, root, a = env
    answers = [_long_quote(), GOOD]
    calls = []

    def call(prompt, *, system, model, schema=None, read_dir=None):
        calls.append(prompt)
        return llm.Result(deepcopy(answers[len(calls) - 1]), "", 0.5, 1000, 200, 12.0)
    outs = distill.run(a, manifest, base, root, PROMPTS, call=call, only=["rs-post-trend-post"])
    assert len(calls) == 2 and "quote has 31 words (max 25)" in calls[1] and "Fix your" not in calls[0]
    assert calls[1].startswith(calls[0]) and '"quotes"' in calls[1]
    assert not any("quote has" in x for x in outs[0].alerts)
    stored = json.loads((base / "units/post-trend-post/summary.json").read_text())
    assert stored["data"] == GOOD and stored["distilled"]["cost_usd"] == 1.0 and stored["distilled"]["retried"] is True


def test_a_failed_or_worse_retry_keeps_the_first_answer(env):
    base, manifest, root, a = env
    for second in (llm.LLMError("boom"), {**_long_quote(), "quotes": _long_quote()["quotes"] * 2}):
        calls = []

        def call(prompt, *, system, model, schema=None, read_dir=None):
            calls.append(prompt)
            if len(calls) == 2 and isinstance(second, Exception):
                raise second
            return llm.Result(deepcopy(_long_quote() if len(calls) == 1 else second), "", 0.5, 1000, 200, 12.0)
        outs = distill.run(a, manifest, base, root, PROMPTS, call=call, only=["rs-post-trend-post"], force=True)
        assert len(calls) == 2 and outs[0].action == "written"
        assert sum("quote has" in x for x in outs[0].alerts) == 1


def test_a_new_prefix_on_a_claim_key_is_dropped_on_write_and_on_recompute(env):
    base, manifest, root, a = env
    data = deepcopy(GOOD)
    data["claims"][0]["key"] = "new:" + data["claims"][0]["key"]
    outs = distill.run(a, manifest, base, root, PROMPTS, call=fake(data), only=["rs-post-trend-post"])
    path = base / "units/post-trend-post/summary.json"
    assert json.loads(path.read_text())["data"]["claims"][0]["key"] == GOOD["claims"][0]["key"]
    assert not any("key out of pattern" in x for x in outs[0].alerts)
    stored = json.loads(path.read_text())
    stored["data"]["claims"][0]["key"] = "new:" + GOOD["claims"][0]["key"]
    path.write_text(json.dumps(stored))
    distill.recompute(a, base, root, PROMPTS)
    assert json.loads(path.read_text())["data"]["claims"][0]["key"] == GOOD["claims"][0]["key"]
    assert "[new:" not in (root / "brain/sources/returnstacked/summary/post-trend-post.md").read_text()
