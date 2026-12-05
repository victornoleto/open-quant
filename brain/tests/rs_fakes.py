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
