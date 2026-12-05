"""Per-source manifest: URL or file -> hash, status and dates. Pure functions over a dict; the sync of each source
decides what an item is. An item is any object with `url` and `lastmod` (ISO date or None)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

GONE_MAX = 0.05


@dataclass
class Item:
    """One thing a source publishes, as its listing reports it."""
    url: str                      # canonical: the manifest key
    kind: str
    source: str                   # the listing that found it: only a fully listed source marks items as gone
    title: str = ""
    lastmod: str | None = None    # ISO; None when there is no cheap change signal
    published: str | None = None
    html: str | None = None       # content already at hand (a WordPress API answer): no fetch needed
    meta: dict = field(default_factory=dict)


def load(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def save(manifest: dict, path: Path) -> None:
    """Sorted and atomic: a crash mid-write never leaves a truncated manifest."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(sorted(manifest.items())), indent=1, ensure_ascii=False) + "\n")
    tmp.replace(path)


def required_files(entry: dict, transcripts: bool = True) -> list[str]:
    files = [entry["path"]] if entry.get("path") else []
    if transcripts and entry.get("kind") == "youtube":
        files.append(entry.get("transcript") or "")
    return files


def classify(items, manifest: dict, base: Path, verify: bool = False,
             transcripts: bool = True) -> list[tuple[object, str]]:
    """Pending items as (item, reason): new, verify, missing (local file absent, e.g. a fresh clone) or lastmod
    (the origin says it changed since the last extraction)."""
    pending = []
    for it in items:
        entry = manifest.get(it.url)
        if entry is None or entry.get("status") == "gone":
            reason = "new"
        elif verify:
            reason = "verify"
        elif any(not f or not (base / f).exists() for f in required_files(entry, transcripts)):
            reason = "missing"
        elif it.lastmod and (entry.get("lastmod") or "") < it.lastmod:
            reason = "lastmod"
        else:
            continue
        pending.append((it, reason))
    return pending


def vanished(items, manifest: dict, ok_sources: set[str]) -> list[str]:
    """Manifest URLs missing from a source that was fully listed in this run."""
    seen = {it.url for it in items}
    return [url for url, e in manifest.items()
            if e.get("status") != "gone" and e.get("source") in ok_sources and url not in seen]


def partial_listing(gone: list[str], manifest: dict) -> dict[str, int]:
    """Sources where more than GONE_MAX of the items (or more than one, in a small source) would vanish at once.
    A partial listing is likelier than a real removal: YouTube once returned 106 of 126 videos without an error."""
    total: dict[str, int] = {}
    for e in manifest.values():
        if e.get("status") != "gone":
            total[e.get("source")] = total.get(e.get("source"), 0) + 1
    lost: dict[str, int] = {}
    for url in gone:
        lost[manifest[url].get("source")] = lost.get(manifest[url].get("source"), 0) + 1
    return {src: n for src, n in lost.items() if n > max(1, GONE_MAX * total[src])}


def hold_partial(gone: list[str], manifest: dict, accept: bool) -> tuple[list[str], dict[str, int]]:
    """Splits `gone` into the URLs to mark as gone and the held sources that look like a partial listing (source ->
    count), unless `accept`. The caller warns about the held ones."""
    held = {} if accept else partial_listing(gone, manifest)
    return [url for url in gone if manifest[url].get("source") not in held], held


def record(manifest: dict, url: str, digest: str, today: str, **fields) -> str:
    """Stores the result of one extraction and returns new/changed/unchanged. changed_at only moves when the hash
    changes, so the manifest diff shows content changes, not runs."""
    old = manifest.get(url)
    if old is None or old.get("status") == "gone" or "sha256" not in old:  # no hash: created by a deep pass
        outcome, first_seen, changed_at = "new", (old or {}).get("first_seen", today), today
    elif old.get("sha256") != digest:
        outcome, first_seen, changed_at = "changed", old.get("first_seen", today), today
    else:
        outcome, first_seen, changed_at = "unchanged", old.get("first_seen", today), old.get("changed_at", today)
    entry = {**(old or {}), **fields}
    entry.update(sha256=digest, first_seen=first_seen, changed_at=changed_at, status="ok")
    manifest[url] = {k: v for k, v in entry.items() if v not in (None, [], "")}
    return outcome
