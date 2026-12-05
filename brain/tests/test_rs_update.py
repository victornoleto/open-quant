"""returnstacked digest and update: the dated digest of a round, and the round itself with sync, deep, summaries,
dossiers, BRAIN.md and the catalog (network, Docling and the model faked)."""
import json
from copy import deepcopy
from datetime import date
from pathlib import Path

import pytest
from rs_fakes import build_corpus

from oq_brain import llm
from oq_brain.returnstacked import digest, distill, update, units

REPO = Path(__file__).resolve().parents[2]
TODAY = date(2026, 12, 7)
SUMMARY = {
    "document_date": "", "products": ["RSST"], "topics": ["trend-following"],
    "speakers": [{"name": "Corey Hoffstein", "affiliation": "Newfound"}],
    "tldr": [{"text": "a", "where": "para. 1"}, {"text": "b", "where": "para. 1"}, {"text": "c", "where": "para. 1"}],
    "claims": [{"key": "trend-new-claim", "statement": "Trend helps.", "who": "x", "where": "para. 1",
                "basis": "argument"}],
    "numbers": [], "product_method": [], "how_to_test": [], "caveats": [], "quotes": []}
DOSSIER = {"tldr": [{"text": "t", "sources": ["rs-post-trend-post"]}], "claims": [], "timeline": [], "key_numbers": [],
           "contradictions": [], "hypotheses": []}


def fake(impacts=None, error_on=None):
    def call(prompt, *, system, model, schema=None, read_dir=None):
        required = schema["required"]
        if error_on and error_on in required:
            raise llm.LLMError("boom")
        data = {"impacts": impacts or []} if "impacts" in required else DOSSIER if "timeline" in required else SUMMARY
        return llm.Result(deepcopy(data), "", 0.1, 10, 5, 1.0)
    return call


@pytest.fixture
def env(tmp_path):
    root = tmp_path / "repo"
    base, manifest = build_corpus(root / "brain/private/returnstacked")
    (base / "manifest.json").write_text(json.dumps(manifest))
    for name in ("prompts", ):
        import shutil
        shutil.copytree(REPO / "brain/sources/returnstacked" / name, root / "brain/sources/returnstacked" / name)
    (root / "brain/sources/returnstacked/topics.txt").write_text((REPO / "brain/sources/returnstacked/topics.txt").read_text())
    (root / "studies/001-x").mkdir(parents=True)
    (root / "studies/001-x/REPORT.md").write_text("# Trend sleeve\n")
    return root, base, manifest


def test_manifest_diff_new_changed_and_back_from_gone():
    before = {"a": {"sha256": "1"}, "b": {"sha256": "1"}, "g": {"status": "gone"}}
    after = {"a": {"sha256": "1"}, "b": {"sha256": "2"}, "g": {"sha256": "3"}, "n": {}, "x": {"status": "gone"}}
    assert update.manifest_diff(before, after) == (["g", "n"], ["b"])


def test_fund_diffs_show_only_stable_text_changes(env):
    root, base, manifest = env
    url = "https://www.returnstackedetfs.com/rsst-return-stacked-us-stocks-managed-futures/"
    before = update.fund_texts(manifest, base)
    assert list(before) == [url]
    after = {url: before[url].replace("0.99%", "0.95%")}
    diff = update.fund_diffs([url, "other"], before, after)[url]
    assert "-| Expense Ratio | 0.99% |" in diff and "+| Expense Ratio | 0.95% |" in diff
    assert update.fund_diffs([url], before, before) == {}


def test_queue_deep_appends_new_ids_to_priority_once(env):
    _, base, manifest = env
    (base / "priority.txt").write_text("# deep\nI-9gvISys4Q")
    update.queue_deep(base, manifest, ["V4ddddddddd", "I-9gvISys4Q"], TODAY)
    update.queue_deep(base, manifest, ["V4ddddddddd"], TODAY)
    text = (base / "priority.txt").read_text()
    assert text.count("V4ddddddddd") == 1 and "# auto 2026-12-07, Introducing RSSY: a live deep dive, 30 min" in text
    fresh = base / "p2"
    fresh.mkdir()
    update.queue_deep(fresh, manifest, ["V4ddddddddd"], TODAY)
    assert (fresh / "priority.txt").read_text().startswith("V4ddddddddd")


def test_a_round_syncs_distills_writes_dossiers_brain_catalog_and_a_digest(env):
    root, base, manifest = env
    calls = []

    def sync_fn(base_):
        calls.append("sync")
        m = json.loads((base_ / "manifest.json").read_text())
        m["https://www.returnstacked.com/trend-post/"]["sha256"] = "changed"
        (base_ / "manifest.json").write_text(json.dumps(m))
        return []

    def deep_fn(base_, ids):
        calls.append(("deep", ids))
        return ["V4ddddddddd: no GPU"]

    impacts = [{"text": "The house claims trend helps.", "sources": ["rs-post-trend-post", "studies/001-x/REPORT.md",
                                                                    "rs-made-up"]}]
    text, todo = update.run(root, base, today=TODAY, sync_fn=sync_fn, deep_fn=deep_fn, call=fake(impacts),
                            git=lambda root_: "git add brain/x")
    assert todo and calls == ["sync"]
    assert text.startswith("Return Stacked update of 2026-12-07: 1 changed, 6 summaries, digest")
    assert "- summaries: 6 written" in text and "- dossiers: 2 written" in text and text.endswith("git add brain/x")
    path = root / "brain/sources/returnstacked/digest/2026-12-07.md"
    md = path.read_text()
    assert "- **changed** · post · 2026-10-01 · [Trend post](https://www.returnstacked.com/trend-post/) -> " \
           "[rs-post-trend-post](../summary/post-trend-post.md) · RSST" in md
    assert "- `trend-new-claim` Trend helps. (" in md
    assert "- The house claims trend helps. ([rs-post-trend-post](../summary/post-trend-post.md), " \
           "[studies/001-x/REPORT.md](../../../../studies/001-x/REPORT.md), `rs-made-up`)" in md
    assert "- source the model cited does not exist: `rs-made-up`" in md
    assert (root / "brain/BRAIN.md").exists() and (root / "brain/sources/returnstacked/catalog.md").exists()
    again, todo = update.run(root, base, today=TODAY, sync_fn=lambda b: [], deep_fn=deep_fn, call=fake(),
                             git=lambda root_: "")
    assert (again, todo) == ("nothing to do", False)


def test_a_round_queues_and_runs_deep_for_a_new_webinar_and_reports_failures(env):
    root, base, manifest = env
    url = "https://www.youtube.com/watch?v=V4ddddddddd"
    m = dict(manifest)
    del m[url]
    (base / "manifest.json").write_text(json.dumps(m))
    seen = []

    def sync_fn(base_):
        (base_ / "manifest.json").write_text(json.dumps(manifest))
        return [("https://x/", "OSError: down")]

    def deep_fn(base_, ids):
        seen.append(ids)
        return ["V4ddddddddd: no GPU"]
    text, _ = update.run(root, base, today=TODAY, sync_fn=sync_fn, deep_fn=deep_fn, call=fake(error_on="impacts"),
                         git=lambda root_: "")
    assert seen == [["V4ddddddddd"]] and "V4ddddddddd" in (base / "priority.txt").read_text()
    assert "- sync failed for 1 items; the rest ran on the local collection" in text
    assert "- deep failed: V4ddddddddd: no GPU" in text and "- deep: V4ddddddddd" in text
    md = (root / "brain/sources/returnstacked/digest/2026-12-07.md").read_text()
    assert "_The model reading failed (boom); the mechanical part stands._" in md
    text, _ = update.run(root, base, today=TODAY, sync_fn=lambda b: [], deep_fn=deep_fn, call=fake(),
                         git=lambda root_: "", max_items=0)
    assert (root / "brain/sources/returnstacked/digest/2026-12-07.md").exists()


def test_dry_run_writes_nothing_and_a_missing_collection_stops(env, tmp_path):
    root, base, manifest = env
    text, todo = update.run(root, base, today=TODAY, sync_fn=None, deep_fn=None, call=fake(), dry_run=True,
                            git=lambda root_: "")
    assert todo and "(dry run)" in text and "digest: would be written" not in text
    assert not (root / "brain/sources/returnstacked/summary").exists() and "- summaries: 6 pending" in text
    empty = tmp_path / "empty"
    empty.mkdir()
    assert update.run(root, empty, today=TODAY, sync_fn=lambda b: [], deep_fn=None, call=fake(),
                      git=lambda r: "") == ("local collection missing: run `oq-brain returnstacked sync`", False)


def test_a_backfill_round_skips_the_model_reading(env, monkeypatch):
    root, base, _ = env
    monkeypatch.setattr(digest, "LLM_MAX", 2)
    update.run(root, base, today=TODAY, sync_fn=lambda b: [], deep_fn=None, call=fake(error_on="impacts"),
               git=lambda r: "")
    md = (root / "brain/sources/returnstacked/digest/2026-12-07.md").read_text()
    assert "_Backfill of 6 summaries: no model reading; see brain/BRAIN.md._" in md
    assert "_Backfill: the claims are in the summaries; see brain/BRAIN.md._" in md
    update.run(root, base, today=TODAY, sync_fn=lambda b: [], deep_fn=None, call=fake(), git=lambda r: "")
    assert not (root / "brain/sources/returnstacked/digest/2026-12-07-2.md").exists()


def test_digest_numbers_a_second_digest_of_the_same_day_and_reports_alerts_and_pending(env):
    root, base, manifest = env
    a = units.plan_units(manifest, base)
    outs = [distill.Outcome("rs-post-trend-post", "written", ["number x"]), distill.Outcome("rs-q", "failed", error="e"),
            distill.Outcome("rs-p", "pending")]
    doss = [distill.Outcome("product-RSST", "written", ["source outside"])]
    kw = dict(new=["https://gone.example/"], changed=[], fund_diffs={"https://f/": "\n".join(f"+l{i}" for i in range(90))},
              deep_ids=["V4ddddddddd"], outcomes=outs, dossiers=doss, manifest=manifest, assignment=a, curated=[],
              call=fake())
    first = digest.write(root, base, TODAY, **kw)
    second = digest.write(root, base, TODAY, **kw)
    assert second.name == "2026-12-07-2.md"
    md = first.read_text()
    assert "-> no unit" in md and "_… 10 more lines._" in md and "- [Introducing RSSY: a live deep dive]" in md
    assert "- rs-post-trend-post (summary pending): number x" in md
    assert "- [dossier product-RSST](../dossier/product-RSST.md): source outside" in md
    assert "- rs-q: failed (e)" in md and "- 1 units pending under the round ceiling: they go in the next update" in md
    assert "_Nothing in this round changes the studies._" in md
    skipped = digest.write(root, base, TODAY, **{**kw, "new": ["https://www.returnstacked.com/login/"],
                                                 "outcomes": [], "dossiers": []}).read_text()
    assert "-> outside the base: short" in skipped and "_No new summary in this round._" in skipped


def test_git_add_lists_changed_paths_and_is_empty_without_git():
    import subprocess

    def run(out, code=0):
        return lambda cmd, **kw: subprocess.CompletedProcess(cmd, code, out, "")
    assert update.git_add(Path("."), run=run(" M brain/BRAIN.md\nR  a -> brain/x.md\n")) == \
        "git add brain/BRAIN.md brain/x.md"
    assert update.git_add(Path("."), run=run("", 128)) == ""

    def missing(cmd, **kw):
        raise OSError("no git")
    assert update.git_add(Path("."), run=missing) == ""


def test_a_clean_deep_and_a_claim_the_table_already_knows(env):
    root, base, manifest = env
    url = "https://www.youtube.com/watch?v=V4ddddddddd"
    (base / "manifest.json").write_text(json.dumps({k: v for k, v in manifest.items() if k != url}))

    def sync_fn(base_):
        (base_ / "manifest.json").write_text(json.dumps(manifest))
        return []
    text, _ = update.run(root, base, today=TODAY, sync_fn=sync_fn, deep_fn=lambda b, ids: [], call=fake(),
                         git=lambda r: "")
    assert "deep failed" not in text and "- deep: V4ddddddddd" in text
    assert digest.new_theses(root, ["rs-post-trend-post"], ["trend-new-claim"]) == {}
