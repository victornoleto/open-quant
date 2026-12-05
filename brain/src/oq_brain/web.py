"""Polite HTTP and pure functions over URLs and HTML: canonical keys, YouTube ids, PDF links.

The Fetcher uses `requests` (extra `oq-brain[sync]`): Cloudflare in front of some sites blocks httpx and urllib by
their TLS fingerprint ("Just a moment...", 403) and lets requests through."""
from __future__ import annotations

import re
import time
from urllib import robotparser
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

# a generic browser, nothing personal
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
TRACKING = ("__hs", "utm_", "_hs")
YT_ID = re.compile(r"(?:youtube(?:-nocookie)?\.com/(?:embed/|watch\?v=|live/)|youtu\.be/)([\w-]{11})")
PDF = re.compile(r"""https?://[^\s"'<>]+?\.pdf""", re.IGNORECASE)
RETRY = (429, 500, 502, 503, 504)


def canonical(url: str, hosts: dict[str, str] | None = None) -> str:
    """Stable key of a URL: https, the host renamed by `hosts` (bare -> www), no tracking parameters, a trailing
    slash on a page (not on a file)."""
    parts = urlsplit(url.strip())
    host = (hosts or {}).get(parts.netloc.lower(), parts.netloc.lower())
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query) if not k.startswith(TRACKING)])
    path = re.sub(r"/{2,}", "/", parts.path) or "/"  # sites link "//wp-content"
    if not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
        path += "/"
    return urlunsplit(("https", host, path, query, ""))


def youtube_ids(html: str) -> list[str]:
    return list(dict.fromkeys(YT_ID.findall(html)))


def pdf_links(html: str, base: str, hosts: dict[str, str], known_hosts: set[str]) -> list[str]:
    """PDFs cited in the HTML (absolute or relative), canonical, only from `known_hosts`: sites carry links with
    mistyped domains ("example.coml")."""
    found = PDF.findall(html) + [urljoin(base, h) for h in re.findall(r'href="([^"]+?\.pdf)"', html, re.IGNORECASE)]
    keep = [u for u in (canonical(f, hosts) for f in found) if urlsplit(u).netloc in known_hosts]
    return list(dict.fromkeys(keep))


def crawl_delay(robots_txt: str, default: float) -> float:
    """Crawl-delay of a robots.txt. A regex instead of robotparser: one site glues it to the next line
    ("Crawl-delay: 10Disallow: ...") and the stdlib parser drops it."""
    m = re.search(r"crawl-delay:\s*(\d+(?:\.\d+)?)", robots_txt, re.IGNORECASE)
    return float(m.group(1)) if m else default


def _session():  # pragma: no cover  (needs the sync extra; the tests inject a session)
    import requests

    return requests.Session()


class Fetcher:
    """GET/HEAD with a pause per host (robots.txt Crawl-delay), Disallow respected and retries on 429/5xx."""

    def __init__(self, default_delay: float = 2.0, *, session=None, clock=time):
        self.client = session if session is not None else _session()
        self.client.headers["User-Agent"] = UA
        self.default_delay = default_delay
        self.clock = clock
        self._robots: dict[str, tuple[robotparser.RobotFileParser, float]] = {}
        self._last: dict[str, float] = {}

    def _rules(self, host: str) -> tuple[robotparser.RobotFileParser, float]:
        if host not in self._robots:
            text = ""
            try:
                r = self.client.get(f"https://{host}/robots.txt", timeout=60)
                text = r.text if r.status_code == 200 else ""
            except OSError:  # requests.RequestException is an OSError; no robots.txt means no rules
                pass
            rp = robotparser.RobotFileParser()
            rp.parse(text.splitlines())
            self._robots[host] = (rp, crawl_delay(text, self.default_delay))
        return self._robots[host]

    def request(self, method: str, url: str):
        host = urlsplit(url).netloc
        rp, delay = self._rules(host)
        if not rp.can_fetch("*", url):
            raise PermissionError(f"robots.txt disallows {url}")
        for attempt in range(4):
            wait = self._last.get(host, 0) + delay - self.clock.monotonic()
            if wait > 0:
                self.clock.sleep(wait)
            self._last[host] = self.clock.monotonic()
            r = self.client.request(method, url, timeout=60, allow_redirects=True)
            if r.status_code not in RETRY:
                return r
            self.clock.sleep(delay * (attempt + 2))
        return r

    def get(self, url: str):
        return self.request("GET", url)

    def head(self, url: str):
        return self.request("HEAD", url)
