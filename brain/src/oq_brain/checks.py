"""Deterministic alerts of a distilled summary (the JSON the model returned) against its input. They never block:
they go to the summary frontmatter and to the review queue of BRAIN.md.

The JSON keys checked here are the ones every source schema shares: `claims` and `numbers` (each with an optional
`where` locator; numbers also carry `value` and `metric`) and `topics`. Source-specific checks (product tickers,
repo paths) live with the source."""
from __future__ import annotations

import re
from pathlib import Path

STAMP = re.compile(r"\[(\d{2}):(\d{2}):(\d{2})\]")   # transcript timestamps written by the extractor
PAGE = re.compile(r"\[PAGE (\d+)\]")                 # page markers written by the extractor
PARA = re.compile(r"\[PARA (\d+)\]")                 # paragraph markers of web text, written into the unit input
T_REF = re.compile(r"t=(\d+)")
P_REF = re.compile(r"\bp\. (\d+)")
PARA_REF = re.compile(r"\bpara\. (\d+)")
# (marker, reference, noun): a located number must sit on the cited block or the one next to it
BLOCKS = (("PAGE", P_REF, "page"), ("PARA", PARA_REF, "paragraph"))
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
REPO_PATH = re.compile(r"`((?:studies|tools|data|brain)/[^`\s]+)`")
# separators of a composite value ("113% / 131% / 121%", "T_1 = 3, T_2 = 10"); a comma only before a space, so
# 1,000 stays one number
PARTS = re.compile(r"\s*(?:/|;|,\s)\s*")
NUMBER = re.compile(r"-?\$?\d[\d,.]*%?")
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
    s = re.sub(r"\s*percent\b", "%", s, flags=re.IGNORECASE)
    return re.sub(r"\s+", "", s.replace("−", "-").replace("–", "-")).lower()


DECIMAL = re.compile(r"-?\d+\.\d+")


def _found(value: str, text: str) -> bool:
    """The normalized value is in the normalized text, not inside a longer number, or it is a decimal that a longer
    decimal of the text rounds to (a model writes 0.578677 for 0.5786769963588398)."""
    if re.search(rf"(?<![\d.]){re.escape(value)}(?!\d)", text):  # 53% must not match 153% or 0.0453%
        return True
    number = value.rstrip("%")
    if not DECIMAL.fullmatch(number):
        return False
    digits = len(number.split(".")[1])
    return any(len(n.split(".")[1]) > digits and round(float(n), digits) == float(number)
               for n in DECIMAL.findall(text))


def _parts(value: str) -> list[str]:
    """The numbers of a composite value, normalized; [] when the value is not composite."""
    pieces = PARTS.split(value)
    if len(pieces) < 2 and "=" not in value:
        return []
    return [_norm(m) for piece in pieces for m in NUMBER.findall(piece.split("=")[-1])]


def _present(value: str, text: str) -> bool:
    """The whole value is in the text, or every number of a composite value is."""
    if _found(_norm(value), text):
        return True
    parts = _parts(value)
    return bool(parts) and all(_found(p, text) for p in parts)


def _blocks(marker: str, text: str) -> dict[int, str]:
    return {int(n): _norm(body) for n, body in re.findall(
        rf"^\[{marker} (\d+)\]$(.*?)(?=^\[{marker} \d+\]$|\Z)", text, re.MULTILINE | re.DOTALL)}


def check(data: dict, input_text: str, *, topics: set[str], known_ids: set[str]) -> list[str]:
    """Alerts, in order and without repeats. `topics` is the source vocabulary (a `new:` prefix proposes a topic);
    `known_ids` are the entry ids a summary may cite."""
    alerts = []
    stamps = {int(h) * 3600 + int(m) * 60 + int(s) for h, m, s in STAMP.findall(input_text)}
    pages, paras = set(PAGE.findall(input_text)), set(PARA.findall(input_text))
    for item in data.get("claims", []) + data.get("numbers", []):
        where = item.get("where", "")
        for sec in map(int, T_REF.findall(where)):
            if not any(sec + d in stamps for d in range(-SPEECH_WINDOW, SPEECH_WINDOW + 1)):
                alerts.append(f"t={sec} has no speech within {SPEECH_WINDOW} s in the input")
        alerts += [f"page p. {p} has no [PAGE {p}] marker in the input" for p in P_REF.findall(where) if p not in pages]
        alerts += [f"paragraph para. {p} has no [PARA {p}] marker in the input"
                   for p in PARA_REF.findall(where) if p not in paras]
    flat = _norm(input_text)
    texts = {marker: _blocks(marker, input_text) for marker, _, _ in BLOCKS}
    for n in data.get("numbers", []):
        where, value = n.get("where", ""), n.get("value", "")
        if where.strip().lower().startswith("frame"):
            continue
        if not _present(value, flat):
            alerts.append(f"number {value!r} ({n.get('metric')}) does not appear in the input")
            continue
        for marker, ref, noun in BLOCKS:
            cited = [int(p) for p in ref.findall(where)]
            if cited and not any(_present(value, texts[marker].get(p + d, "")) for p in cited for d in (-1, 0, 1)):
                alerts.append(f"number {value!r} ({n.get('metric')}) is not on {where} or the {noun} next to them")
    alerts += [f"cited id does not exist: [{i}]" for s in _strings(data) for i in CITE.findall(s) if i not in known_ids]
    alerts += [f"topic outside the vocabulary: {t}" for t in data.get("topics", [])
               if t not in topics and not t.startswith("new:")]
    return list(dict.fromkeys(alerts))


def unknown_tickers(products: list[str], known: set[str], input_text: str) -> list[str]:
    """Tickers a summary names that are neither the source's own products nor written in its input."""
    return [t for t in products if t not in known and not re.search(rf"\b{re.escape(t)}\b", input_text)]


def foreign_emails(strings: list[str], input_text: str) -> list[str]:
    """E-mail addresses in the summary that the input does not carry (likely leaked from the account running it)."""
    return list(dict.fromkeys(e for s in strings for e in EMAIL.findall(s) if e not in input_text))


def missing_repo_paths(strings: list[str], root: Path) -> list[str]:
    """Repository paths cited in backticks (studies/, tools/, data/, brain/) that do not exist under `root`."""
    rels = (p.split("#")[0].split(":")[0].rstrip("/") for s in strings for p in REPO_PATH.findall(s))
    return list(dict.fromkeys(r for r in rels if not (root / r).exists()))
