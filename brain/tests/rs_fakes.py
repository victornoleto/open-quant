"""Fakes for the returnstacked tests: an HTTP fetcher answering from a dict, and a corpus written in the formats the
sync writes (page_document, info_markdown, video-frames timelines)."""
from __future__ import annotations

import json

FUND = ("# RSST\n\nStable text.\n\n| Name | Value |\n|---|---|\n| Fund Inception | 9/5/2023 |\n"
        "| Expense Ratio | 0.99% |\n| 30 Day SEC Yield* As of 10/31/2026 | 0.45% |\n\n**Fund Data & Pricing**\n\n"
        "**As of 11/16/2026**\n\n| Name | Value |\n|---|---|\n| NAV | $32.95 |\n\n**Performance**\n\nAs of 10/31/2026\n\n"
        "As of 09/30/2026\n\n**Top 10 Holdings**\n\n**As of 11/17/2026**\n\n| Date | StockTicker |\n|---|---|\n"
        "| 11/17/2026 | SPYM |\n\nHoldings are subject to change.\n")


class Response:
    def __init__(self, status=200, text="", content=None, headers=None, data=None):
        self.status_code, self.text, self.headers, self._data = status, text, headers or {}, data
        self.content = content if content is not None else text.encode()

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise OSError(f"HTTP {self.status_code}")


class Fetcher:
    """get/head from a {url: Response | Exception} map; an unknown URL is a 404. Records every call."""

    def __init__(self, pages):
        self.pages, self.calls = pages, []

    def _answer(self, method, url):
        self.calls.append((method, url))
        found = self.pages.get(url, Response(404))
        if isinstance(found, Exception):
            raise found
        return found

    def get(self, url):
        return self._answer("GET", url)

    def head(self, url):
        return self._answer("HEAD", url)


def wp_page(link, title, html, modified="2026-01-02T00:00:00", date="2025-12-01T00:00:00"):
    return {"link": link, "title": {"rendered": title}, "date_gmt": date, "modified_gmt": modified,
            "content": {"rendered": html}}


def wp_answer(items, pages=1):
    return Response(data=items, text=json.dumps(items), headers={"x-wp-totalpages": str(pages)})


def sitemap(*urls):
    body = "".join(f"<url><loc>{u}</loc>" + (f"<lastmod>{m}</lastmod>" if m else "") + "</url>" for u, m in urls)
    return Response(content=f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>'.encode())


# ---------- a corpus in the formats the sync writes ----------

def words(tag: str, i: int) -> str:
    """Eight tokens that only match themselves (one-letter tags, distinct per item)."""
    return " ".join(f"{tag}{c}{i}" for c in "abcdefgh")


def filler(tag: str, n_chars: int) -> str:
    """Neutral text of at least n_chars characters."""
    out: list[str] = []
    while len(" ".join(out)) < n_chars:
        out.append(words(tag, len(out)))
    return " ".join(out)


def timeline(lines: list[tuple[int, str]], name: str) -> str:
    """Audio-only timeline in the video-frames format."""
    from oq_brain.youtube import hms

    end = hms(lines[-1][0]) if lines else "00:00:00"
    head = [f"# Timeline: {name}", "", "- Frames: none (audio-only input)", "", f"## 00:00:00 - {end}"]
    return "\n".join(head + [f"- [{hms(s)}] {t}" for s, t in lines]) + "\n"


def add_page(base, manifest: dict, url: str, kind: str, rel: str, title: str, body: str, **entry) -> None:
    """An extracted page (extract.page_document header) and its manifest entry."""
    from oq_brain import extract

    body = extract.normalize(body)
    (base / rel).parent.mkdir(parents=True, exist_ok=True)
    (base / rel).write_text(extract.page_document(title, url, kind, entry.get("published"), body,
                                                  entry.get("youtube_ids", [])))
    manifest[url] = {"kind": kind, "source": "test", "title": title, "path": rel,
                     "sha256": extract.text_sha256(body), "status": "ok", **entry}


def add_video(base, manifest: dict, vid: str, title: str, published: str, duration: int,
              lines: list[tuple[int, str]]) -> None:
    """A transcribed video: info.md, transcript/timeline.md and its youtube manifest entry."""
    from oq_brain import youtube

    d = base / "extracted" / "youtube" / vid
    (d / "transcript").mkdir(parents=True, exist_ok=True)
    meta = {"id": vid, "title": title, "published": published, "duration": duration,
            "description": f"Description of {title}.", "chapters": []}
    (d / "info.md").write_text(youtube.info_markdown(meta))
    (d / "transcript" / "timeline.md").write_text(timeline(lines, f"{vid}.webm"))
    manifest[youtube.watch_url(vid)] = {
        "kind": "youtube", "source": "youtube", "video_id": vid, "title": title, "published": published,
        "duration": str(duration), "path": f"extracted/youtube/{vid}/info.md",
        "transcript": f"extracted/youtube/{vid}/transcript/timeline.md", "sha256": "test", "status": "ok"}


def official_transcript(turns: list[tuple[int, str, str]]) -> str:
    """Official podcast transcript: `**[hh:mm:ss]Name:** text`, one turn per paragraph."""
    from oq_brain.youtube import hms

    return "\n\n".join(f"**[{hms(t)}]{who}:** {text}" for t, who, text in turns)


def build_corpus(base) -> tuple:
    """One item of each destination: text, fund page, official podcast (video +60 s), cut, orphan cut, webinar with
    its landing page, short page, legal page and a repeated template."""
    m: dict = {}
    add_page(base, m, "https://www.returnstacked.com/trend-post/", "post", "extracted/site/rs/trend-post.md",
             "Trend post", "RSST and trend following: the SG Trend index rose 12.5% in 2022.\n\n" + filler("p", 3500),
             published="2026-10-01")
    add_page(base, m, "https://www.returnstackedetfs.com/rsst-return-stacked-us-stocks-managed-futures/", "etfs-page",
             "extracted/site/etfs/rsst-return-stacked-us-stocks-managed-futures.md",
             "RSST - US Stocks & Managed Futures", FUND + "\n" + filler("f", 3000))
    turns = [(30 * i - 60, " Adam Butler" if i == 10 else "Corey Hoffstein", words("v", i)) for i in range(2, 80)]
    add_page(base, m, "https://www.returnstackedetfs.com/podcasts/trend-carry/", "etfs-podcast",
             "extracted/site/etfs/podcasts-trend-carry.md", "Trend and Carry",
             "Episode notes: trend rose 12.5% in 2022.\n\n# Transcript\n\n" + official_transcript(turns),
             published="2025-11-10", youtube_ids=["V1aaaaaaaaa"])
    add_video(base, m, "V1aaaaaaaaa", "Trend and Carry (full episode)", "2025-11-10", 2400,
              [(30 * i, words("v", i)) for i in range(80)])
    add_video(base, m, "V2bbbbbbbbb", "Trend in 5 minutes", "2025-11-12", 300,
              [(30 * j, words("v", 40 + j)) for j in range(10)])
    add_video(base, m, "V3ccccccccc", "Orphan cut", "2025-03-01", 240, [(30 * j, words("z", j)) for j in range(8)])
    add_video(base, m, "V4ddddddddd", "Introducing RSSY: a live deep dive", "2026-09-01", 1800,
              [(30 * i, words("k", i)) for i in range(60)])
    add_page(base, m, "https://lp.returnstacked.com/introducing-rssy/", "webinar", "extracted/site/lp/introducing-rssy.md",
             "Introducing RSSY: a live deep dive (on-demand webinar)", filler("l", 1500))
    add_page(base, m, "https://www.returnstacked.com/login/", "page", "extracted/site/rs/login.md", "Login",
             filler("g", 300))
    add_page(base, m, "https://www.returnstacked.com/disclaimers/", "page", "extracted/site/rs/disclaimers.md",
             "Disclaimers", filler("d", 3600))
    home = filler("h", 4000)
    add_page(base, m, "https://www.returnstacked.com/", "page", "extracted/site/rs/index.md", "Return Stacked", home)
    add_page(base, m, "https://www.returnstacked.com/members/", "page", "extracted/site/rs/members.md",
             "Return Stacked", home)
    return base, m
