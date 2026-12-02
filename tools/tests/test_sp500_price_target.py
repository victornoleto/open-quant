"""S&P 500 Price Target: quotes, forward EPS and edge inputs."""

import datetime
import math

import pytest

from open_quant_tools.features import sp500_market as mk

RTOL, ATOL = 1e-12, 1e-12


def _js(x):
    """Like `JSON.stringify`: non-finite becomes text; `undefined` (None where the key is omitted) disappears."""
    if isinstance(x, float) and not math.isfinite(x):
        return "NaN" if x != x else ("Infinity" if x > 0 else "-Infinity")
    if isinstance(x, dict):
        return {k: _js(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_js(v) for v in x]
    return x


def _omit(x, keys=("forward", "trailing", "secondYear", "estimate", "reference", "retrievedAt")):
    """JS `undefined` disappears from JSON; the fields above are the ones that may be missing."""
    if isinstance(x, dict):
        return {k: _omit(v, keys) for k, v in x.items() if not (k in keys and v is None)}
    if isinstance(x, list):
        return [_omit(v, keys) for v in x]
    return x


# --- historical series and snapshot ---


def _utc_ms(*ymdhm) -> int:
    return int(datetime.datetime(*ymdhm, tzinfo=datetime.timezone.utc).timestamp() * 1000)


# Dec 1, 2026 04:59 and 05:00 UTC (day change in NY, standard time) and Jul 1, 2026 03:59 and 04:00 (daylight time).


def test_live_quote_rules():
    """A quote is valid with a consistent symbol, value, timestamp, validity and date (NY calendar day) and newer
    than the observation (for the index, the same day is not enough)."""
    now = _utc_ms(2026, 12, 1, 12, 0)
    ts = int(_utc_ms(2026, 11, 30, 21, 0) / 1000)
    q = {"symbol": "^TNX", "date": "2026-11-30", "timestamp": ts, "validUntil": ts + 90000, "retrievedAt": ts + 5,
         "value": 4.9}
    ok = mk.live_quote([q], "^TNX", {"day": mk.parse_day("2026-11-27"), "value": 4.94}, now)
    assert ok == {"day": mk.parse_day("2026-11-30"), "value": 4.9, "retrievedAt": ts + 5}
    ref = {"day": mk.parse_day("2026-11-30"), "value": 4.94}
    assert mk.live_quote([q], "^TNX", ref, now)["value"] == 4.9  # 10Y: the same day is valid
    assert mk.live_quote([{**q, "symbol": "^GSPC"}], "^GSPC", ref, now) is None  # index: the same day is not
    for bad in ({"value": float("nan")}, {"timestamp": ts * 1000}, {"validUntil": int(now / 1000)}, {"date": "2026-11-29"},
                {"timestamp": 0}, {"value": "4.9"}):
        assert mk.live_quote([{**q, **bad}], "^TNX", None, now) is None, bad
    assert mk.live_quote([{**q, "symbol": "^GSPC", "value": 0}], "^GSPC", None, now) is None
    assert mk.live_quote([{**q, "retrievedAt": ts - 1}], "^TNX", None, now) == {"day": ok["day"], "value": 4.9}
    assert mk.live_quote("x", "^TNX", None, now) is None and mk.live_quote([], "^TNX", None, now) is None


def test_annual_forecast_rules():
    """Mean weighted by the day of the year between this year's estimate and the next one's; without next year's,
    this year's holds (on the 1st day) and `missingYears` lists the years still missing."""
    est = [{"year": 2026, "day": mk.parse_day("2026-01-31"), "value": 300.0},
           {"year": 2027, "day": mk.parse_day("2026-01-31"), "value": 400.0}]
    today = mk.parse_day("2026-07-02")
    f = mk.annual_forecast(est, today)
    w = (today - mk.parse_day("2026-01-01")) / 365
    assert f["forward"]["value"] == pytest.approx((1 - w) * 300 + w * 400, rel=1e-12)
    assert f["forward"]["missingYears"] == [] and f["secondYear"] is None  # 2028 is not out yet
    early = {"year": 2026, "day": mk.parse_day("2025-12-31"), "value": 300.0}
    only = mk.annual_forecast([early], today)
    assert only["forward"] == {"day": mk.parse_day("2026-01-01"), "value": 300.0, "inputs": [early],
                               "missingYears": [2027]}
    assert mk.annual_forecast([], today) == {"forward": None, "secondYear": None}
    assert mk.annual_forecast([{**est[0], "day": today + 1}], today) == {"forward": None, "secondYear": None}


# --- display: half a unit of the last decimal ---


# --- edge inputs ---


def test_distribution_of_a_period_without_observations():
    series = [{"day": mk.utc_day(1990, 0, 2), "value": 15.0}, {"day": mk.utc_day(1990, 0, 3), "value": 17.0}]
    dist = mk.distribution("P/E", "×", series)
    empty = dist["periods"][0]  # since 2015: nothing; since 1985: both points
    assert empty["count"] == 0 and set(empty["percentiles"]) == {None} and "first" not in empty
    assert set(empty["shares"]) == {0} and dist["periods"][-1]["count"] == 2
    sel = {**mk.default_selection(), "since": empty["year"]}
    assert mk.selection_range(dist, sel) is None and mk.selection_range(None, sel) is None
    one = mk.distribution("P/E", "×", series)
    one["periods"][-1]["percentiles"] = [None] * len(mk.PERCENTILES)
    assert mk.selection_range(one, {**sel, "since": 1985}) is None  # a counted period whose percentiles are missing


def test_forecast_ignores_estimates_published_after_today():
    today = mk.utc_day(2026, 5, 15)
    est = lambda year, day, value: {"year": year, "day": day, "value": value}
    base = [est(2026, today - 10, 300.0), est(2027, today - 10, 330.0), est(2028, today - 10, 360.0)]
    with_future = mk.annual_forecast(base + [est(2026, today + 5, 999.0)], today)
    assert with_future == mk.annual_forecast(base, today)
    jan1 = mk.utc_day(2026, 0, 1)
    first_day = mk.annual_forecast([est(2026, jan1 - 10, 300.0), est(2027, jan1 - 10, 330.0)], jan1)
    assert first_day["forward"]["value"] == 300.0 and first_day["forward"]["missingYears"] == []  # no blending on Jan 1
    assert mk.annual_forecast([], today) == {"forward": None, "secondYear": None}


