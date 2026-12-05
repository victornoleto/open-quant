"""What Return Stacked publishes: the WordPress API of returnstackedetfs.com, the Yoast sitemaps of
returnstacked.com, the PDFs linked from the etfs pages, the webinar landing pages (HubSpot) and the YouTube channel."""
from __future__ import annotations

import html
import logging
import re

from oq_brain import youtube
from oq_brain.manifest import Item
from oq_brain.web import Fetcher, canonical, pdf_links

log = logging.getLogger(__name__)

ETFS = "https://www.returnstackedetfs.com"
RS = "https://www.returnstacked.com"
LP = "lp.returnstacked.com"
HOSTS = {"returnstacked.com": "www.returnstacked.com", "returnstackedetfs.com": "www.returnstackedetfs.com"}
KNOWN_HOSTS = {*HOSTS.values(), LP}
CHANNEL = "https://www.youtube.com/@ReturnStacked"
ETFS_TYPES = {"posts": "etfs-post", "pages": "etfs-page", "podcasts": "etfs-podcast"}
RS_SITEMAPS = {"post": "post", "podcasts": "podcast", "academic-review": "academic-review",
               "page": "page"}  # model-portfolios stays out: behind a login
WEBINAR_INDEXES = [f"{RS}/webinars/"]  # the etfs /product-webinars/ page already comes through the API


def _text(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def parse_sitemap(xml: bytes) -> list[tuple[str, str | None]]:
    """(loc, lastmod) of a Yoast sitemap."""
    from lxml import etree

    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    root = etree.fromstring(xml)
    return [(u.findtext("s:loc", namespaces=ns).strip(), u.findtext("s:lastmod", namespaces=ns))
            for u in root.findall("s:url", ns)]


def etfs_api(f: Fetcher) -> list[Item]:
    items = []
    for rest, kind in ETFS_TYPES.items():
        page = 1
        while True:
            r = f.get(f"{ETFS}/wp-json/wp/v2/{rest}?per_page=100&page={page}"
                      "&_fields=link,title,date_gmt,modified_gmt,content")
            r.raise_for_status()
            items += [Item(canonical(x["link"], HOSTS), kind, "etfs-api", title=_text(x["title"]["rendered"]),
                           lastmod=x["modified_gmt"] + "+00:00", published=x["date_gmt"][:10],
                           html=x["content"]["rendered"]) for x in r.json()]
            if page >= int(r.headers.get("x-wp-totalpages", 1)):
                break
            page += 1
    return items


def rs_sitemaps(f: Fetcher) -> list[Item]:
    items = []
    for name, kind in RS_SITEMAPS.items():
        r = f.get(f"{RS}/{name}-sitemap.xml")
        r.raise_for_status()
        items += [Item(canonical(loc, HOSTS), kind, "rs-sitemaps", lastmod=lastmod)
                  for loc, lastmod in parse_sitemap(r.content)]
    return items


def literature_pdfs(etfs_items: list[Item]) -> list[Item]:
    """PDFs linked from the etfs pages and posts (the /literature/ page holds almost all of them)."""
    urls: dict[str, str] = {}
    for it in etfs_items:
        for u in pdf_links(it.html or "", it.url, HOSTS, KNOWN_HOSTS):
            urls.setdefault(u, it.url)
    return [Item(u, "pdf", "literature", title=u.rsplit("/", 1)[-1], meta={"found_in": src}) for u, src in urls.items()]


def webinar_pages(f: Fetcher, etfs_items: list[Item]) -> list[Item]:
    """Webinar landing pages: the video sits behind a form, so only the title and description come in."""
    page = "".join(it.html or "" for it in etfs_items if it.url.endswith("/product-webinars/"))
    for url in WEBINAR_INDEXES:
        r = f.get(url)
        r.raise_for_status()
        page += r.text
    links = re.findall(rf'href="(https://{re.escape(LP)}/[^"#?]+)', page)
    return [Item(canonical(u, HOSTS), "webinar", "webinars") for u in dict.fromkeys(links)]


def discover(f: Fetcher, only: set[str], *, channel_items=None) -> tuple[list[Item], set[str]]:
    """Items of the requested sources (`site`, `pdf`, `youtube`) and the listings that completed: only those may mark
    an item as gone."""
    ok: set[str] = set()

    def run(name, fn):
        try:
            found = fn()
        except Exception as e:  # one listing down never stops the others; its items stay as they were
            log.error("%s: %s", name, e)
            return []
        ok.add(name)
        return found

    items: list[Item] = []
    etfs = run("etfs-api", lambda: etfs_api(f)) if only & {"site", "pdf"} else []
    if "site" in only:
        items += etfs + run("rs-sitemaps", lambda: rs_sitemaps(f))
        if "etfs-api" in ok:  # part of the webinars comes from an etfs page
            items += run("webinars", lambda: webinar_pages(f, etfs))
    if "pdf" in only and "etfs-api" in ok:
        items += run("literature", lambda: literature_pdfs(etfs))
    if "youtube" in only:
        items += run("youtube", channel_items or (lambda: youtube.channel_items(CHANNEL)))
    return items, ok
