"""Deterministic alerts of a distilled summary (the JSON the model returned) against its input. They never block:
they go to the summary frontmatter and to the review queue of BRAIN.md.

The JSON keys checked here are the ones every source schema shares: `claims` and `numbers` (each with an optional
`where` locator; numbers also carry `value` and `metric`) and `topics`. Source-specific checks (product tickers,
repo paths) live with the source."""
from __future__ import annotations

import re

STAMP = re.compile(r"\[(\d{2}):(\d{2}):(\d{2})\]")   # transcript timestamps written by the extractor
PAGE = re.compile(r"\[PAGE (\d+)\]")                 # page markers written by the extractor
T_REF = re.compile(r"t=(\d+)")
P_REF = re.compile(r"\bp\. (\d+)")
# [id] or [id p. 12] / [id t=754]; an id has a family prefix and a hyphen, which keeps out [x] and [link](url)
CITE = re.compile(r"\[([a-z]+-[A-Za-z0-9_-]+)(?: (?:p\. \d+|t=\d+))?\](?!\()")
SPEECH_WINDOW = 30


def _strings(obj) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in _strings(v)]
    if isinstance(obj, list):
        return [s for v in obj for s in _strings(v)]
    return []


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", s.replace("−", "-").replace("–", "-")).lower()


def check(data: dict, input_text: str, *, topics: set[str], known_ids: set[str]) -> list[str]:
    """Alerts, in order and without repeats. `topics` is the source vocabulary (a `new:` prefix proposes a topic);
    `known_ids` are the entry ids a summary may cite."""
    alerts = []
    stamps = {int(h) * 3600 + int(m) * 60 + int(s) for h, m, s in STAMP.findall(input_text)}
    pages = set(PAGE.findall(input_text))
    for item in data.get("claims", []) + data.get("numbers", []):
        where = item.get("where", "")
        for sec in map(int, T_REF.findall(where)):
            if not any(sec + d in stamps for d in range(-SPEECH_WINDOW, SPEECH_WINDOW + 1)):
                alerts.append(f"t={sec} has no speech within {SPEECH_WINDOW} s in the input")
        alerts += [f"page p. {p} has no [PAGE {p}] marker in the input" for p in P_REF.findall(where) if p not in pages]
    flat = _norm(input_text)
    for n in data.get("numbers", []):
        if not n.get("where", "").strip().lower().startswith("frame") and _norm(n.get("value", "")) not in flat:
            alerts.append(f"number {n.get('value')!r} ({n.get('metric')}) does not appear in the input")
    alerts += [f"cited id does not exist: [{i}]" for s in _strings(data) for i in CITE.findall(s) if i not in known_ids]
    alerts += [f"topic outside the vocabulary: {t}" for t in data.get("topics", [])
               if t not in topics and not t.startswith("new:")]
    return list(dict.fromkeys(alerts))
