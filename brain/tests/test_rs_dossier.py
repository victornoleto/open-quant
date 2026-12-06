"""returnstacked dossiers: groups by product and topic, the member text, checks, rendering and the incremental run."""
import json
from copy import deepcopy
from pathlib import Path

import pytest

from oq_brain import llm
from oq_brain.returnstacked import dossier

REPO = Path(__file__).resolve().parents[2]
PROMPTS = dossier.load_prompts(REPO / "brain/sources/returnstacked")
GOOD = {"tldr": [{"text": "Trend helps after a shock.", "sources": ["rs-post-a"]},
                 {"text": "Fees fell.", "sources": ["rs-post-b"]}],
        "claims": [{"key": "trend-helps", "statement": "Trend helps.", "sources": ["rs-post-a", "rs-post-b"]}],
        "timeline": [{"date": "2025-01", "fact": "Launch.", "sources": ["rs-post-a"]},
                     {"date": "", "fact": "Fee cut.", "sources": ["rs-post-b"]}],
        "key_numbers": [{"metric": "return", "value": "12.5%", "period": "2022", "nature": "live",
                         "source": "rs-post-a"}],
        "contradictions": [{"description": "Dates differ.", "sources": ["rs-post-a", "rs-post-b"]}],
        "hypotheses": [{"hypothesis": "Trend helps", "how_to_test": "Backtest 2022.", "sources": ["rs-post-a"]}]}


def _summary(d, stem, *, products, topics, published, claims="- **[trend-helps]** x (who · t=1 · live)"):
    (d / f"{stem}.md").write_text(
        f'---\nid: rs-{stem}\ntitle: "Title {stem}"\nproducts: {json.dumps(products)}\ntopics: {json.dumps(topics)}\n'
        f'published: "{published}"\n---\n\n# Title {stem}\n\nGenerated note.\n\n## TL;DR\n\n- idea ({stem})\n\n'
        f"## Claims\n\n{claims}\n\n## Numbers\n\n_None._\n\n## Caveats\n\n- long caveat\n\n## Cuts\n\n_No cut attached._\n")


@pytest.fixture
def root(tmp_path):
    d = tmp_path / "brain/sources/returnstacked/summary"
    d.mkdir(parents=True)
    _summary(d, "post-a", products=["RSST", "SPY"], topics=["trend-following"], published="2025-01-01")
    _summary(d, "post-b", products=["RSST"], topics=["trend-following", "new:x"], published="")
    _summary(d, "post-c", products=["RSSY"], topics=["carry"], published="2024-01-01")
    _summary(d, "post-d", products=["RSST"], topics=[], published="2023-01-01")
    return tmp_path


def fake(data=GOOD, error=None):
    calls = []

    def call(prompt, *, system, model, schema=None, read_dir=None):
        calls.append(prompt)
        if error:
            raise llm.LLMError(error)
        return llm.Result(deepcopy(data), "", 1.0, 5000, 800, 30.0)
    call.calls = calls
    return call


def test_groups_need_two_members_and_order_them_oldest_first_undated_last(root):
    groups = dossier.groups(root / "brain/sources/returnstacked/summary", PROMPTS.topics)
    assert {k: [p.stem for p in v] for k, v in groups.items()} == {
        "product-RSST": ["post-d", "post-a", "post-b"], "topic-trend-following": ["post-a", "post-b"]}


def test_member_text_drops_title_note_and_cuts_and_reduces_to_the_core(root):
    path = root / "brain/sources/returnstacked/summary/post-a.md"
    full = dossier.member_text(path)
    assert full.startswith("## TL;DR") and "Generated note" not in full and "## Cuts" not in full
    reduced = dossier.member_text(path, reduced=True)
    assert "## Claims" in reduced and "## Caveats" not in reduced


def test_input_text_reduces_when_the_members_are_too_long(root, monkeypatch):
    members = sorted((root / "brain/sources/returnstacked/summary").glob("post-[ab].md"))
    assert "### [rs-post-a] Title post-a (2025-01-01)" in dossier.input_text("product-RSST", members)
    assert "(undated)" in dossier.input_text("product-RSST", members)
    monkeypatch.setattr(dossier, "MAX_CHARS", 10)
    text = dossier.input_text("product-RSST", members)
    assert "reduced input" in text and "long caveat" not in text


def test_check_flags_sources_and_citations_outside_the_members():
    bad = {**GOOD, "claims": [{"key": "k", "statement": "see [rs-post-z]", "sources": ["rs-post-q"]}],
           "key_numbers": [{**GOOD["key_numbers"][0], "source": "[rs-post-y]"}]}
    assert dossier.check(bad, {"rs-post-a", "rs-post-b"}) == [
        "source outside the members: rs-post-q", "source outside the members: rs-post-y",
        "cited id outside the members: [rs-post-z]", "cited id outside the members: [rs-post-y]"]
    assert dossier.check(GOOD, {"rs-post-a", "rs-post-b"}) == []


def test_run_writes_new_dossiers_keeps_unchanged_ones_and_refreshes_the_tail(root, tmp_path):
    base = tmp_path / "private"
    curated = [{"key": "trend-helps", "status": "confirmed", "study": "studies/001-x/REPORT.md", "date": "2026-12-01"}]
    outs = dossier.run(root, base, [], PROMPTS, call=fake())
    assert [(o.slug, o.action) for o in outs] == [("product-RSST", "written"), ("topic-trend-following", "written")]
    md = (root / "brain/sources/returnstacked/dossier/product-RSST.md").read_text()
    assert md.startswith("---\nid: rs-dossier-product-RSST\ntitle: \"RSST dossier\"\n")
    assert "- Trend helps after a shock. ([rs-post-a])" in md and "- **undated** Fee cut. ([rs-post-b])" in md
    assert "| return | 12.5% | 2022 | live | [rs-post-a] |" in md and "- Trend helps: Backtest 2022. ([rs-post-a])" in md
    assert "_No claim of this dossier in the claims table._" in md and "- [rs-post-d](../summary/post-d.md): Title" in md
    assert json.loads((base / "dossiers/product-RSST.json").read_text())["data"] == GOOD
    topic = (root / "brain/sources/returnstacked/dossier/topic-trend-following.md").read_text()
    assert "# Topic trend-following dossier" in topic
    outs = dossier.run(root, base, curated, PROMPTS, call=fake(error="never"))
    assert [o.action for o in outs] == ["tail", "tail"]
    assert "- **[trend-helps]** confirmed, `studies/001-x/REPORT.md` (2026-12-01)" in \
        (root / "brain/sources/returnstacked/dossier/product-RSST.md").read_text()
    assert [o.action for o in dossier.run(root, base, curated, PROMPTS, call=fake(error="never"))] == ["kept", "kept"]


def test_run_dry_run_failure_and_quota_stop(root, tmp_path):
    base = tmp_path / "private"
    assert [o.action for o in dossier.run(root, base, [], PROMPTS, call=fake(), dry_run=True)] == ["pending", "pending"]
    outs = dossier.run(root, base, [], PROMPTS, call=fake(error="overloaded"))
    assert [o.action for o in outs] == ["failed", "failed"]
    assert len(dossier.run(root, base, [], PROMPTS, call=fake(error="usage limit reached"))) == 1


def test_a_curated_row_without_study_or_date(root, tmp_path):
    dossier.run(root, tmp_path / "p", [{"key": "trend-helps", "status": "", "study": "", "date": ""}], PROMPTS,
                call=fake())
    assert "- **[trend-helps]** not tested\n" in \
        (root / "brain/sources/returnstacked/dossier/product-RSST.md").read_text()


def test_a_quoted_phrase_in_a_member_title_does_not_read_as_a_quote(tmp_path):
    from oq_brain import quotes

    p = tmp_path / "podcast-x.md"
    p.write_text('---\nid: rs-podcast-x\ntitle: "Trend: “Don’t Call it a Comeback”"\n---\n')
    tail = dossier.render_tail([p], [], [])
    assert "‘Don’t Call it a Comeback’" in tail and quotes.public_violations(tail) == []
