"""Book summaries: prompt loading, page chunks, single pass vs map-reduce, alerts, rendering and the input hash."""
import json

import pytest

from oq_brain import books, quotes
from oq_brain.llm import Result

CONTENT = "[PAGE 1]\nLeveraged Trading\nRobert Carver, 2019\n[PAGE 2]\nThe strategy returned 12.5% a year.\n"
DATA = {
    "title": "Leveraged Trading", "authors": "Robert Carver", "year": "2019",
    "tldr": [{"text": "Size by volatility.", "where": "p. 2"}, {"text": "Costs matter.", "where": "p. 2"},
             {"text": "Keep it simple.", "where": "p. 9"}],
    "concepts": [{"name": "Volatility targeting", "definition": "Scale positions to a risk budget.",
                  "intuition": "Risk, not capital, is what is spent.", "when_to_use": "Always.", "where": "p. 2"}],
    "formulas": [{"name": "Position size", "latex": "N = \\frac{\\tau C}{\\sigma P}",
                  "symbols": [{"symbol": "\\tau", "meaning": "risk target"}], "use": "Daily sizing.", "where": "p. 2"}],
    "strategies": [{"name": "Trend", "edge": "Persistence.", "signals": "EWMAC 16/64.", "parameters": "16, 64",
                    "limitations": "Whipsaws.", "where": "p. 2"}],
    "numbers": [{"value": "12.5%", "metric": "annual return", "context": "backtest of the trend rule",
                 "nature": "backtest", "where": "p. 2"},
                {"value": "0.9", "metric": "Sharpe", "context": "same", "nature": "backtest", "where": "p. 2"}],
    "limitations": [{"text": "Costs | spreads vary.", "where": "p. 2"}],
    "glossary": [{"term": "EWMAC", "definition": "moving-average crossover"}],
    "quotes": [{"text": "The strategy returned a lot every single year", "where": "p. 2"}],
    "topics": ["leverage", "gold"],
}


def _prompts(tmp_path):
    d = tmp_path / "books"
    (d / "prompts").mkdir(parents=True, exist_ok=True)
    (d / "prompts/summary.md").write_text("Summarize. Topics:\n{topics}\n")
    (d / "prompts/map.md").write_text("Take notes.")
    (d / "prompts/summary.schema.json").write_text('{"type": "object"}')
    (d / "topics.txt").write_text("# comment\nleverage\n\ntrend-following\n")
    return books.load_prompts(d)


def _fake(calls, data=DATA):
    def call(prompt, *, system, model, schema=None, **kw):
        calls.append((prompt, system, model, schema))
        return Result(data if schema else None, f"notes {len(calls)}" if schema is None else "", 0.5, 1000, 100, 2.0)
    return call


def test_load_prompts_fills_the_topic_vocabulary(tmp_path):
    p = _prompts(tmp_path)
    assert p.topics == {"leverage", "trend-following"}
    assert p.summary == "Summarize. Topics:\nleverage, trend-following\n"
    assert (p.map, p.schema) == ("Take notes.", {"type": "object"})


def test_chunks_cut_at_page_markers_and_keep_an_oversized_page_whole():
    text = "[PAGE 1]\n" + "a" * 50 + "\n[PAGE 2]\n" + "b" * 10 + "\n[PAGE 3]\n" + "c" * 200 + "\n[PAGE 4]\nd\n"
    parts = books.chunks(text, 80)
    assert [p.split("\n")[0] for p in parts] == ["[PAGE 1]", "[PAGE 3]", "[PAGE 4]"]
    assert "".join(parts) == text


def test_short_book_is_a_single_schema_call(tmp_path):
    calls = []
    data, usage = books.distill(CONTENT, _prompts(tmp_path), call=_fake(calls))
    assert data == DATA and len(calls) == 1
    prompt, system, model, schema = calls[0]
    assert prompt == CONTENT and system.startswith("Summarize") and model == books.REDUCE_MODEL and schema
    assert usage == {"calls": 1, "cost_usd": 0.5, "input_tokens": 1000, "output_tokens": 100, "seconds": 2.0}


def test_long_book_maps_parts_then_reduces_the_notes(tmp_path, monkeypatch):
    monkeypatch.setattr(books, "SINGLE_PASS_CHARS", 40)
    monkeypatch.setattr(books, "CHUNK_CHARS", 40)
    calls = []
    data, usage = books.distill(CONTENT, _prompts(tmp_path), call=_fake(calls), map_model="m", reduce_model="r")
    assert [(c[1], c[2], c[3] is None) for c in calls] == [("Take notes.", "m", True)] * 2 + [(calls[2][1], "r", False)]
    assert calls[0][0].startswith("Part 1 of 2\n\n[PAGE 1]")
    assert calls[2][0] == "## Notes on part 1 of 2\n\nnotes 1\n\n## Notes on part 2 of 2\n\nnotes 2"
    assert usage["calls"] == 3 and usage["cost_usd"] == 1.5 and data == DATA


def test_alerts_check_locators_numbers_topics_and_the_quote_gate(tmp_path):
    md = books.render(DATA, slug="leveraged-trading-robert-carver-2019", meta={})
    got = books.alerts(DATA, CONTENT, md, _prompts(tmp_path))
    assert got == ["page p. 9 has no [PAGE 9] marker in the input",
                   "number '0.9' (Sharpe) does not appear in the input",
                   "topic outside the vocabulary: gold"]
    copied = {**DATA, "concepts": [{**DATA["concepts"][0],
                                    "definition": "one two three four five six seven eight nine ten eleven twelve"}]}
    md = books.render(copied, slug="x", meta={})
    assert books.alerts(copied, "[PAGE 2] one two three four five six seven eight nine ten eleven twelve",
                        md, _prompts(tmp_path))[-1].startswith("copied from the source")


def test_render_passes_the_quote_gate_and_carries_the_frontmatter():
    meta = {"source": {"pdf": "x.pdf", "sha256": "abc", "pages": 2},
            "distilled": {"date": "2026-12-03", "input_sha256": "f00", "models": ["r"]}, "alerts": ["a \"b\""]}
    md = books.render(DATA, slug="leveraged-trading-robert-carver-2019", meta=meta)
    assert md.startswith('---\nid: book-leveraged-trading-robert-carver-2019\ntitle: "Leveraged Trading"\n')
    assert 'topics: ["leverage", "gold"]\n' in md and 'alerts: ["a \\"b\\""]\n' in md
    assert 'source: {"pdf": "x.pdf", "sha256": "abc", "pages": 2}\n' in md
    assert books.input_sha_of(md) == "f00"
    assert "| 12.5% | annual return | backtest of the trend rule | backtest | p. 2 |" in md
    assert "- Costs | spreads vary. (p. 2)" in md and "$$\nN = \\frac{\\tau C}{\\sigma P}\n$$" in md
    assert '> "The strategy returned a lot every single year" (p. 2)' in md
    assert quotes.public_violations(md) == []


def test_render_marks_empty_sections():
    empty = {**DATA, **{k: [] for k in ("concepts", "formulas", "strategies", "numbers", "limitations",
                                        "glossary", "quotes")}}
    md = books.render(empty, slug="x", meta={})
    assert md.count("_None identified._") == 7


def test_input_sha_changes_with_content_prompts_or_models_and_is_absent_from_other_files(tmp_path):
    p = _prompts(tmp_path)
    base = books.input_sha(CONTENT, p, "m", "r")
    assert len(base) == 64
    assert len({base, books.input_sha(CONTENT + "x", p, "m", "r"), books.input_sha(CONTENT, p, "m", "o"),
                books.input_sha(CONTENT, p._replace(map="other"), "m", "r")}) == 4
    assert books.input_sha_of("# no frontmatter") is None


def test_versioned_prompts_load_and_the_schema_requires_what_render_reads():
    from pathlib import Path

    p = books.load_prompts(Path(__file__).resolve().parents[1] / "sources" / "books")
    assert "{topics}" not in p.summary and "leverage" in p.summary and "trend-following" in p.topics
    assert set(p.schema["required"]) == set(DATA)
    assert books.render(DATA, slug="x", meta={})  # every required key is rendered
