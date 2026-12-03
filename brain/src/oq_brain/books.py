"""Book source: distill the extracted text of one PDF into a summary that follows
brain/sources/books/prompts/summary.schema.json, and render it as Markdown.

A book up to SINGLE_PASS_CHARS goes in one call. A longer one is cut at page markers into parts of about
CHUNK_CHARS; each part becomes plain-text notes (map model) and the notes become the summary (reduce model). The
alerts compare the summary with the full extracted text either way."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import NamedTuple

from oq_brain import checks, llm, quotes

SCHEMA_VERSION = 1
# The pilot (2026-12-03) cited the wrong page for 8 of 31 numbers in one 490k-character pass and for 1 of 31 by
# map-reduce in 100k parts, at about the same cost: anything longer than one part goes through parts.
SINGLE_PASS_CHARS = 100_000
CHUNK_CHARS = 100_000
MAP_MODEL = "claude-sonnet-5-5"
REDUCE_MODEL = "claude-opus-5-5"
PAGE_START = re.compile(r"(?=^\[PAGE \d+\]$)", re.MULTILINE)
DISTILLED = re.compile(r"^distilled: (\{.*\})$", re.MULTILINE)
NONE = "_None identified._"


class Prompts(NamedTuple):
    summary: str
    map: str
    schema: dict
    topics: set[str]


def load_prompts(source_dir: Path) -> Prompts:
    """Prompts, schema and topic vocabulary of brain/sources/books (or a copy of that layout)."""
    topics = {t.strip() for t in (source_dir / "topics.txt").read_text().splitlines()
              if t.strip() and not t.startswith("#")}
    p = source_dir / "prompts"
    return Prompts((p / "summary.md").read_text().replace("{topics}", ", ".join(sorted(topics))),
                   (p / "map.md").read_text(), json.loads((p / "summary.schema.json").read_text()), topics)


def chunks(content: str, max_chars: int) -> list[str]:
    """Consecutive pages grouped up to max_chars; a page longer than that is a part of its own."""
    parts: list[str] = []
    for page in filter(None, PAGE_START.split(content)):
        if parts and len(parts[-1]) + len(page) <= max_chars:
            parts[-1] += page
        else:
            parts.append(page)
    return parts


def input_sha(content: str, prompts: Prompts, map_model: str, reduce_model: str) -> str:
    """Hash of everything that shapes a summary: a summary whose stored hash matches is not distilled again."""
    key = [SCHEMA_VERSION, content, prompts.summary, prompts.map, prompts.schema, map_model, reduce_model]
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()


def input_sha_of(markdown: str) -> str | None:
    found = DISTILLED.search(markdown)
    return json.loads(found[1]).get("input_sha256") if found else None


def distill(content: str, prompts: Prompts, *, call=llm.call, map_model: str = MAP_MODEL,
            reduce_model: str = REDUCE_MODEL) -> tuple[dict, dict]:
    """(summary data, usage summed over every call)."""
    results = []
    if len(content) <= SINGLE_PASS_CHARS:
        reduce_input = content
    else:
        parts = chunks(content, CHUNK_CHARS)
        n = len(parts)
        for i, part in enumerate(parts, 1):
            results.append(call(f"Part {i} of {n}\n\n{part}", system=prompts.map, model=map_model))
        reduce_input = "\n\n".join(f"## Notes on part {i} of {n}\n\n{r.text}" for i, r in enumerate(results, 1))
    results.append(call(reduce_input, system=prompts.summary, model=reduce_model, schema=prompts.schema))
    usage = {"calls": len(results), "cost_usd": round(sum(r.cost_usd for r in results), 4),
             "input_tokens": sum(r.input_tokens for r in results),
             "output_tokens": sum(r.output_tokens for r in results), "seconds": sum(r.seconds for r in results)}
    return results[-1].data, usage


def alerts(data: dict, content: str, markdown: str, prompts: Prompts) -> list[str]:
    """Deterministic checks against the full extracted text, plus the quote gate on the rendered Markdown."""
    view = {"claims": [*data["tldr"], *data["concepts"], *data["formulas"], *data["strategies"],
                       *data["limitations"], *data["quotes"]],
            "numbers": data["numbers"], "topics": data["topics"]}
    return (checks.check(view, content, topics=prompts.topics, known_ids=set())
            + quotes.public_violations(markdown) + quotes.copied_runs(markdown, content))


def _cell(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def _section(title: str, items: list, render_item) -> list[str]:
    out = [f"## {title}", ""]
    if not items:
        return out + [NONE, ""]
    for item in items:
        out += render_item(item) + [""]
    return out


def render(data: dict, *, slug: str, meta: dict) -> str:
    """Markdown summary. `meta` may carry `source`, `distilled` and `alerts`, written to the frontmatter as JSON
    values (valid YAML)."""
    j = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    lines = ["---", f"id: book-{slug}", f"title: {j(data['title'])}", f"authors: {j(data['authors'])}",
             f"year: {j(data['year'])}", f"topics: {j(data['topics'])}"]
    lines += [f"{k}: {j(meta[k])}" for k in ("source", "distilled", "alerts") if k in meta]
    lines += ["---", "", f"# {data['title']}", "", f"{data['authors']}, {data['year']}", "", "## TL;DR", ""]
    lines += [f"- {t['text']} ({t['where']})" for t in data["tldr"]] + [""]
    lines += _section("Key concepts", data["concepts"], lambda c: [
        f"### {c['name']}", "", f"- **Definition:** {c['definition']}", f"- **Intuition:** {c['intuition']}",
        f"- **When to use:** {c['when_to_use']}", f"- **Where:** {c['where']}"])
    lines += _section("Formulas", data["formulas"], lambda f: [
        f"### {f['name']}", "", "$$", f["latex"], "$$", "",
        *[f"- ${s['symbol']}$: {s['meaning']}" for s in f["symbols"]],
        f"- **Use:** {f['use']}", f"- **Where:** {f['where']}"])
    lines += _section("Strategies", data["strategies"], lambda s: [
        f"### {s['name']}", "", f"- **Edge:** {s['edge']}", f"- **Signals:** {s['signals']}",
        f"- **Parameters:** {s['parameters']}", f"- **Limitations:** {s['limitations']}",
        f"- **Where:** {s['where']}"])
    table = ["| Value | Metric | Context | Nature | Where |", "|---|---|---|---|---|",
             *[f"| {_cell(n['value'])} | {_cell(n['metric'])} | {_cell(n['context'])} | {n['nature']} | "
               f"{_cell(n['where'])} |" for n in data["numbers"]]]
    lines += _section("Numbers", [table] if data["numbers"] else [], lambda t: t)
    lines += _section("Limitations", [data["limitations"]] if data["limitations"] else [],
                      lambda items: [f"- {x['text']} ({x['where']})" for x in items])
    lines += _section("Quotes", data["quotes"], lambda q: [f"> \"{q['text']}\" ({q['where']})"])
    lines += _section("Glossary", [data["glossary"]] if data["glossary"] else [],
                      lambda items: [f"- **{g['term']}**: {g['definition']}" for g in items])
    return "\n".join(lines).rstrip() + "\n"
