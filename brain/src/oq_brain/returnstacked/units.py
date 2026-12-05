"""Units of absorption: what becomes one summary, with which input text, and where short cuts and videos covered by
an official transcript go. Pure: reads only the manifest and the local files, no network.

Every manifest item lands in exactly one place: the source of a unit, another source of it (the same content on the
other site), a video covered by an official transcript, a cut of a long video, a batch of orphan cuts, the context of
a video unit, or skipped with a reason."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit

from oq_brain import extract
from oq_brain.returnstacked import PRODUCTS, sync
from oq_brain.youtube import hms, watch_url

CUT_N = 6              # n-gram that recognizes a cut inside the long video
CUT_MIN_OVERLAP = 0.5  # minimum share of the cut's n-grams found in the source video
OFFSET_N = 5           # tokens from the start of an official turn looked up in the timeline
SHORT_MAX = 600        # s; a video up to 10 min is a candidate cut of a long one
MIN_CHARS = 3000       # a page shorter than this is a login, contact or index page (posts and PDFs are content)
EMPTY_PDF = 300        # a PDF extracted to less than this is an image: Docling found no text
EDITORIAL = ("post", "etfs-post", "academic-review", "pdf")
MIN_TURNS = 5          # a real official transcript (2 podcasts only carry the opening [00:00:00])
DEEP_MIN = 1200        # s; a webinar of 20 min or more asks for the deep layer
DEEP_WORDS = re.compile(r"webinar|deep dive|review|introducing|discover|live", re.IGNORECASE)
PODCAST_KINDS = ("podcast", "etfs-podcast")
SKIP = {"rs/disclaimers": "legal", "rs/legal": "legal", "rs/privacy": "legal", "rs/youtube-disclaimers": "legal",
        "rs/insights": "index", "etfs/blog": "index", "etfs/literature": "index",
        "etfs/product-webinars": "index", "etfs/distribution-schedules": "index",
        "rs/our-team": "team (goes in the prompt)"}
PREFIX = {"post": "post", "etfs-post": "post", "academic-review": "review", "podcast": "podcast",
          "etfs-podcast": "podcast", "page": "page", "etfs-page": "etfs", "webinar": "page"}
TIMELINE_LINE = re.compile(r"^- \[(\d{2}):(\d{2}):(\d{2})\] (?:SPEAKER_\d+: )?(.*)$", re.MULTILINE)
# a turn of an official transcript: at the start or in the middle of a line, with or without a space after "]"
TURN = re.compile(r"\*\*\[(\d{2}):(\d{2}):(\d{2})\]\s*([^*:\]]+?):\*\*")
HEADER = "\n\n---\n\n"  # extract.page_document: header, separator, body


def _secs(h: str, m: str, s: str) -> int:
    return int(h) * 3600 + int(m) * 60 + int(s)


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def timeline_lines(md: str) -> list[tuple[int, str]]:
    """(second, speech) of each line of a video-frames timeline, with or without a speaker label."""
    return [(_secs(h, m, s), text) for h, m, s, text in TIMELINE_LINE.findall(md)]


def official_turns(md: str) -> list[tuple[int, str, str]]:
    """(second, who, text) of each turn of an official transcript; the text runs to the next turn."""
    found = list(TURN.finditer(md))
    ends = [m.start() for m in found[1:]] + [len(md)]
    return [(_secs(m[1], m[2], m[3]), m[4].strip(), md[m.end():end].strip()) for m, end in zip(found, ends)]


def _flat(lines: list[tuple[int, str]]) -> tuple[list[str], list[int]]:
    """The timeline tokens in sequence, with the second of each token's line."""
    toks: list[str] = []
    secs: list[int] = []
    for sec, text in lines:
        t = tokens(text)
        toks += t
        secs += [sec] * len(t)
    return toks, secs


def ngram_index(lines: list[tuple[int, str]], n: int) -> dict[tuple[str, ...], int]:
    """n-gram -> second of the line where it first starts; n-grams cross lines."""
    toks, secs = _flat(lines)
    index: dict[tuple[str, ...], int] = {}
    for i in range(len(toks) - n + 1):
        index.setdefault(tuple(toks[i:i + n]), secs[i])
    return index


def cut_source(cut: list[str], index: dict[str, dict[tuple[str, ...], int]]) -> tuple[str, int] | None:
    """(source video, second where the cut starts in it) for the video holding most of the cut's n-grams, when that
    share reaches CUT_MIN_OVERLAP; else None."""
    grams = [tuple(cut[i:i + CUT_N]) for i in range(len(cut) - CUT_N + 1)]
    distinct = set(grams)
    if not distinct:
        return None
    best, best_score = None, 0.0
    for vid, idx in index.items():
        score = sum(g in idx for g in distinct) / len(distinct)
        if score > best_score:
            best, best_score = vid, score
    if best is None or best_score < CUT_MIN_OVERLAP:
        return None
    return best, next(index[best][g] for g in grams if g in index[best])


def official_offset(turns: list[tuple[int, str, str]], lines: list[tuple[int, str]]) -> int | None:
    """Offset (s) from the official transcript to the video: median of (second in the video - official second) over
    the turns whose first OFFSET_N tokens appear exactly once in the timeline. None with fewer than 3 matches."""
    toks, secs = _flat(lines)
    count: dict[tuple[str, ...], int] = {}
    first: dict[tuple[str, ...], int] = {}
    for i in range(len(toks) - OFFSET_N + 1):
        g = tuple(toks[i:i + OFFSET_N])
        count[g] = count.get(g, 0) + 1
        first.setdefault(g, secs[i])
    samples = []
    for sec, _who, text in turns:
        g = tuple(tokens(text)[:OFFSET_N])
        if len(g) == OFFSET_N and count.get(g) == 1:
            samples.append(first[g] - sec)
    return round(median(samples)) if len(samples) >= 3 else None


def shift_official(md: str, offset: int) -> str:
    """Moves the stamps of the official turns by `offset` seconds (floor 0); everything else stays."""
    def move(m: re.Match) -> str:
        return f"**[{hms(max(0, _secs(m[1], m[2], m[3]) + offset))}]" + m[0][len("**[00:00:00]"):]
    return TURN.sub(move, md)


def mark_paragraphs(body: str) -> str:
    """A `[PARA n]` line before each blank-line-separated block, so web text can be cited as `para. n`."""
    blocks = [b.strip("\n") for b in re.split(r"\n\s*\n", body) if b.strip()]
    return "\n\n".join(f"[PARA {i}]\n{b}" for i, b in enumerate(blocks, 1)) + "\n"


# ---------- the destination of each item ----------

@dataclass
class Cut:
    video_id: str
    title: str
    duration: int
    source_id: str
    at: int


@dataclass
class Unit:
    slug: str
    kind: str                 # text | podcast | video | cuts
    title: str
    published: str            # YYYY-MM-DD or ""; in a batch, the newest member's date
    source: str               # main URL; "" in a batch
    path: str                 # main file, relative to the base; "" in a batch
    layer: str                # text | official | transcript | deep
    others: list[str] = field(default_factory=list)    # the same content on the other site
    context: list[str] = field(default_factory=list)   # landing page, podcast page without a transcript
    video_id: str | None = None
    offset: int | None = None
    members: list[str] = field(default_factory=list)   # video ids of an orphan-cut batch
    cuts: list[Cut] = field(default_factory=list)
    deep_dir: str | None = None                        # relative to the base


@dataclass
class Assignment:
    units: list[Unit]
    placed: dict[str, tuple[str, str]]   # url -> (slug, role: source | other | covered | cut | batch | context)
    skipped: dict[str, str]              # url -> reason


def _body(doc: str) -> str:
    """Body of a local file, without the page_document header (a PDF has none)."""
    _head, sep, body = doc.partition(HEADER)
    return body if sep else doc


def _duration(entry: dict) -> int:
    return int(float(entry.get("duration") or 0))


def _is_long(entry: dict) -> bool:
    return not entry.get("duration") or _duration(entry) > SHORT_MAX


def _title(entry: dict) -> str:
    """A readable title; a PDF's comes from its file name (content.md has no `# ` title)."""
    title = entry.get("title", "")
    if entry.get("kind") == "pdf":
        title = re.sub(r"[-_]+", " ", re.sub(r"\.pdf$", "", title, flags=re.IGNORECASE)).strip()
    return title


def _deep_dir(base: Path, vid: str) -> str | None:
    rel = f"extracted/youtube/{vid}/deep"
    return rel if (base / rel / "timeline.md").exists() else None


def _hosts(unit: Unit) -> set[str]:
    return {urlsplit(u).netloc for u in [unit.source, *unit.others]}


def _video_of(entry: dict, videos: dict[str, tuple[str, dict]], titles: dict[str, str]) -> str | None:
    """The collection video tied to a page: the longest of its embeds, else the one with a similar title."""
    ids = [v for v in entry.get("youtube_ids", []) if v in videos]
    if ids:
        return max(ids, key=lambda v: _duration(videos[v][1]))
    return sync.match_title(entry.get("title", ""), titles)


def slug_for(url: str, entry: dict) -> str:
    """rs-yt-<id>, rs-pdf-<folder>, or rs-<post|review|podcast|page|etfs>-<URL name>."""
    kind = entry.get("kind")
    if kind == "youtube":
        return f"rs-yt-{entry['video_id']}"
    if kind == "pdf":
        return f"rs-pdf-{Path(entry['path']).parent.name}"
    name = sync.local_name(url).split("/", 1)[1]
    for prefix in ("academic-review-", "podcasts-"):
        name = name.removeprefix(prefix)
    return f"rs-{PREFIX.get(kind, 'page')}-{name}"


def plan_units(manifest: dict, base: Path) -> Assignment:
    """The destination of every manifest item (see the module docstring)."""
    placed: dict[str, tuple[Unit, str]] = {}
    skipped: dict[str, str] = {}
    bodies: dict[str, str] = {}
    videos: dict[str, tuple[str, dict]] = {}   # id -> (url, entry) of transcribed videos
    for url, e in sorted(manifest.items()):
        if not (e.get("path") and (base / e["path"]).exists()):
            skipped[url] = "no local file"
        elif e.get("kind") != "youtube":
            bodies[url] = _body((base / e["path"]).read_text())
        elif not (e.get("transcript") and (base / e["transcript"]).exists()):
            skipped[url] = "no transcript"
        else:
            videos[e["video_id"]] = (url, e)
    lines_of = {vid: timeline_lines((base / e["transcript"]).read_text()) for vid, (_, e) in videos.items()}
    titles = {vid: e.get("title", "") for vid, (_, e) in videos.items()}
    units: list[Unit] = []
    unit_of_video: dict[str, Unit] = {}

    # 1. a podcast with an official transcript covers its video; the same episode on both sites is one unit
    official = {u: turns for u in sorted(bodies) if manifest[u].get("kind") in PODCAST_KINDS
                and len(turns := official_turns(bodies[u])) >= MIN_TURNS}
    by_video: dict[str | None, list[str]] = {}
    for u in official:
        by_video.setdefault(_video_of(manifest[u], videos, titles), []).append(u)
    for vid, urls in by_video.items():
        for group in ([[u] for u in urls] if vid is None else [urls]):
            primary = max(group, key=lambda u: (len(official[u]), len(bodies[u])))
            e = manifest[primary]
            unit = Unit("", "podcast", _title(e), e.get("published") or "", primary, e["path"], "official",
                        video_id=vid)
            placed[primary] = (unit, "source")
            for u in group:
                if u != primary:
                    unit.others.append(u)
                    placed[u] = (unit, "other")
            if vid:
                unit.offset = official_offset(official[primary], lines_of[vid])
                unit.deep_dir = _deep_dir(base, vid)
                placed[videos[vid][0]] = (unit, "covered")
                unit_of_video[vid] = unit
            units.append(unit)

    # 2. a long video without an official transcript is a unit; a short one is a cut of a long one or joins its
    #    year's batch
    long_ids = [vid for vid, (_, e) in videos.items() if _is_long(e)]
    for vid in long_ids:
        if vid not in unit_of_video:
            url, e = videos[vid]
            deep = _deep_dir(base, vid)
            unit = Unit("", "video", _title(e), e.get("published") or "", url, e["path"],
                        "deep" if deep else "transcript", video_id=vid, deep_dir=deep)
            placed[url] = (unit, "source")
            unit_of_video[vid] = unit
            units.append(unit)
    index = {vid: ngram_index(lines_of[vid], CUT_N) for vid in long_ids}
    batches: dict[str, Unit] = {}
    for vid, (url, e) in videos.items():
        if vid in unit_of_video:
            continue
        found = cut_source([t for _, text in lines_of[vid] for t in tokens(text)], index)
        if found:
            unit = unit_of_video[found[0]]
            unit.cuts.append(Cut(vid, _title(e), _duration(e), found[0], found[1]))
            placed[url] = (unit, "cut")
            continue
        year = (e.get("published") or "")[:4] or "undated"
        if year not in batches:
            batches[year] = Unit(f"rs-cuts-{year}", "cuts", f"Cuts without a source video in the collection, {year}",
                                 "", "", "", "transcript")
            units.append(batches[year])
        batches[year].members.append(vid)
        placed[url] = (batches[year], "batch")

    # 3. a landing page, or a podcast page without an official transcript, is context of the unit with its video
    for u in sorted(bodies):
        e = manifest[u]
        if u in placed or not (e.get("kind") == "webinar" or e.get("kind") in PODCAST_KINDS):
            continue
        vid = _video_of(e, videos, titles)
        if vid:
            unit = placed[videos[vid][0]][0]
            unit.context.append(e["path"])
            placed[u] = (unit, "context")

    # 4. the rest is text: skipped (legal, index, short page, PDF without text, repeated template) or a unit; the
    #    same content on both sites (identical body or same title) is one unit, the longer body as the main source
    template: dict[str, Unit] = {}
    kept_body: dict[str, Unit] = {}
    kept_title: dict[str, Unit] = {}
    for u in sorted(bodies):
        if u in placed:
            continue
        e, body, host = manifest[u], bodies[u], urlsplit(u).netloc
        name = sync.local_name(u)
        if name in SKIP:
            skipped[u] = SKIP[name]
            continue
        if e.get("kind") == "pdf" and len(body) < EMPTY_PDF:
            skipped[u] = "empty extraction (image PDF?)"
            continue
        if len(body) < MIN_CHARS and e.get("kind") not in EDITORIAL:
            skipped[u] = "short"
            continue
        digest = extract.text_sha256(body)
        same = kept_body.get(digest)
        if same is not None and host in _hosts(same):
            template[u] = same
            continue
        key = sync.norm_title(e.get("title", ""))
        twin = same or (kept_title.get(key) if key else None)
        if twin is not None and host not in _hosts(twin):
            if len(body) > len(bodies[twin.source]):
                twin.others.append(twin.source)
                placed[twin.source] = (twin, "other")
                twin.source, twin.path, twin.title, twin.published = u, e["path"], _title(e), e.get("published") or ""
                placed[u] = (twin, "source")
            else:
                twin.others.append(u)
                placed[u] = (twin, "other")
            kept_body.setdefault(digest, twin)
            continue
        unit = Unit("", "text", _title(e), e.get("published") or "", u, e["path"], "text")
        placed[u] = (unit, "source")
        units.append(unit)
        kept_body.setdefault(digest, unit)
        if key:
            kept_title.setdefault(key, unit)

    # slugs last (a unit's main source may have changed); on a collision the second one gets its site
    used = {u.slug for u in units if u.kind == "cuts"}
    for unit in sorted((u for u in units if u.kind != "cuts"), key=lambda u: u.source):
        slug = slug_for(unit.source, manifest[unit.source])
        if slug in used:
            slug = f"{slug}-{sync.HOST_SHORT.get(urlsplit(unit.source).netloc, 'x')}"
        unit.slug, n = slug, 2
        while unit.slug in used:
            unit.slug, n = f"{slug}-{n}", n + 1
        used.add(unit.slug)
    for unit in units:
        unit.others.sort()
        unit.context.sort()
        unit.cuts.sort(key=lambda c: (c.at, c.video_id))
        unit.members.sort(key=lambda v: (videos[v][1].get("published") or "", v))
        if unit.kind == "cuts":
            unit.published = max(videos[v][1].get("published") or "" for v in unit.members)
    skipped.update({u: f"repeated template (= {unit.slug})" for u, unit in template.items()})
    return Assignment(sorted(units, key=lambda u: u.slug),
                      {u: (unit.slug, role) for u, (unit, role) in placed.items()}, skipped)


def build_input(unit: Unit, manifest: dict, base: Path) -> str:
    """The text the model reads for a unit; its hash decides whether to distill again. Deterministic; cuts stay out
    (the Cuts section of a summary is mechanical). Web text gets [PARA n] markers. FileNotFoundError when a file is
    missing."""
    if unit.kind == "cuts":
        parts = [f"# {unit.title}"]
        for vid in unit.members:
            e = manifest[watch_url(vid)]
            info = (base / e["path"]).read_text().split("\n", 1)[1].strip().replace("\n## ", "\n### ")
            parts.append(f"## {e.get('title', '')} ({vid}, {e.get('published') or 'undated'}, "
                         f"{hms(_duration(e))})\n\n{info}\n\n### Timeline\n\n"
                         + (base / e["transcript"]).read_text().strip())
        text = "\n\n".join(parts) + "\n"
    elif unit.kind == "video":
        e = manifest[unit.source]
        timeline = base / (f"{unit.deep_dir}/timeline.md" if unit.deep_dir else e["transcript"])
        text = (base / e["path"]).read_text().rstrip() + "\n\n## Timeline\n\n" + timeline.read_text()
    else:
        text = (base / unit.path).read_text()
        head, sep, body = text.partition(HEADER)
        if sep:
            if manifest[unit.source].get("kind") == "etfs-page":
                body = sync.stable_text(body)
            if unit.offset:
                body = shift_official(body, unit.offset)
            text = head + sep + (mark_paragraphs(body) if unit.kind == "text" else body)
    for path in unit.context:
        text = text.rstrip() + f"\n\n## Context: {path}\n\n" + (base / path).read_text()
    return text


def deep_candidates(manifest: dict, assignment: Assignment, include_done: bool = False) -> list[str]:
    """Videos that ask for the deep layer: 20 min or more, a unit of their own (no official transcript, not a cut)
    and webinar-like: a matched landing page, a keyword or a ticker in the title."""
    by_slug = {u.slug: u for u in assignment.units}
    out = []
    for url, e in manifest.items():
        slug, role = assignment.placed.get(url, ("", ""))
        if e.get("kind") != "youtube" or role != "source" or _duration(e) < DEEP_MIN:
            continue
        unit, title = by_slug[slug], e.get("title", "")
        if unit.layer == "deep" and not include_done:
            continue
        if (any(p.startswith("extracted/site/lp/") for p in unit.context) or DEEP_WORDS.search(title)
                or any(re.search(rf"\b{p}\b", title) for p in PRODUCTS)):
            out.append(e["video_id"])
    return out
