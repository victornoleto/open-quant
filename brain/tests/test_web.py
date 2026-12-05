"""Polite HTTP and pure URL/HTML helpers: canonical keys, YouTube ids, PDF links, robots.txt."""
import pytest

from oq_brain import web

HOSTS = {"example.com": "www.example.com"}


def test_canonical_forces_https_www_drops_tracking_and_adds_a_slash_to_pages():
    assert web.canonical("http://example.com//a/b?utm_source=x&id=2&__hsfp=1", HOSTS) == \
        "https://www.example.com/a/b/?id=2"
    assert web.canonical(" https://lp.example.com/file.pdf ") == "https://lp.example.com/file.pdf"
    assert web.canonical("https://www.example.com") == "https://www.example.com/"


def test_youtube_ids_in_order_without_repeats():
    html = ('<iframe src="https://www.youtube.com/embed/abcdefghijk"></iframe> youtu.be/ABCDEFGHIJK '
            'https://www.youtube-nocookie.com/embed/abcdefghijk youtube.com/live/zzzzzzzzzzz')
    assert web.youtube_ids(html) == ["abcdefghijk", "ABCDEFGHIJK", "zzzzzzzzzzz"]


def test_pdf_links_absolute_and_relative_only_from_known_hosts():
    html = ('<a href="/wp-content/a.pdf">a</a> https://www.example.com/b.PDF '
            'https://example.coml/typo.pdf <a href="https://other.org/c.pdf">c</a>')
    assert web.pdf_links(html, "https://www.example.com/page/", HOSTS, {"www.example.com"}) == [
        "https://www.example.com/b.PDF", "https://www.example.com/wp-content/a.pdf"]


def test_crawl_delay_reads_a_glued_line_and_falls_back_to_the_default():
    assert web.crawl_delay("User-agent: *\nCrawl-delay: 10Disallow: /wp-admin/", 2.0) == 10.0
    assert web.crawl_delay("User-agent: *", 2.0) == 2.0


class Response:
    def __init__(self, status, text=""):
        self.status_code, self.text = status, text


class Session:
    """Records requests and answers from a script: robots.txt first, then the queued responses."""

    def __init__(self, robots, responses):
        self.headers, self.robots, self.responses, self.calls = {}, robots, list(responses), []

    def get(self, url, timeout):
        if isinstance(self.robots, Exception):
            raise self.robots
        return self.robots

    def request(self, method, url, timeout, allow_redirects):
        self.calls.append((method, url))
        return self.responses.pop(0)


class Clock:
    def __init__(self):
        self.now, self.sleeps = 100.0, []

    def monotonic(self):
        return self.now

    def sleep(self, s):
        self.sleeps.append(s)
        self.now += s


def _fetcher(robots, responses):
    clock = Clock()
    session = Session(robots, responses)
    return web.Fetcher(session=session, clock=clock), session, clock


def test_fetcher_waits_the_crawl_delay_between_requests_to_a_host():
    f, session, clock = _fetcher(Response(200, "User-agent: *\nCrawl-delay: 5"), [Response(200), Response(200)])
    f.get("https://a.org/x")
    f.head("https://a.org/y")
    assert session.calls == [("GET", "https://a.org/x"), ("HEAD", "https://a.org/y")]
    assert clock.sleeps == [5.0] and session.headers["User-Agent"] == web.UA


def test_fetcher_retries_429_and_5xx_and_returns_the_last_answer():
    f, session, clock = _fetcher(Response(404), [Response(429), Response(503), Response(502), Response(500)])
    assert f.get("https://a.org/x").status_code == 500
    assert len(session.calls) == 4 and clock.sleeps[0] == 2.0 * 2


def test_fetcher_respects_disallow_and_survives_an_unreachable_robots_txt():
    f, _, _ = _fetcher(Response(200, "User-agent: *\nDisallow: /private/"), [Response(200)])
    with pytest.raises(PermissionError, match="robots.txt disallows https://a.org/private/x"):
        f.get("https://a.org/private/x")
    f, session, _ = _fetcher(ConnectionError("down"), [Response(200)])
    assert f.get("https://a.org/x").status_code == 200
