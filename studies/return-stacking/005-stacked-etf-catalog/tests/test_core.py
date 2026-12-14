"""Study return-stacking/005's rules on synthetic series: offline, no database."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402


def idx(n, start="2025-01-02"):
    return pd.bdate_range(start, periods=n)


def series(n, daily=0.001, start="2025-01-02", seed=None):
    i = idx(n, start)
    if seed is None:
        return pd.Series(100 * (1 + daily) ** np.arange(n), i)
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.cumprod(1 + rng.normal(daily, 0.01, n)), i)


# ---- since-launch statistics -------------------------------------------------------------------------

def test_cagr_is_null_below_252_sessions_and_the_fund_is_short_below_60():
    fund, spy = series(200), series(200, 0.0005)
    s = C.since_launch_stats(fund, spy, "2025-01-02")
    assert s["cagr"] is None and s["short"] is False and s["sessions"] == 199
    s = C.since_launch_stats(series(40), series(40), "2025-01-02")
    assert s["short"] is True and s["cagr"] is None


def test_cagr_exists_from_252_sessions_and_matches_the_total_return_over_calendar_years():
    fund, spy = series(300), series(300, 0.0005)
    s = C.since_launch_stats(fund, spy, "2025-01-02")
    years = (fund.index[-1] - fund.index[0]).days / 365.25
    assert s["cagr"] == pytest.approx(((fund.iloc[-1] / fund.iloc[0]) ** (1 / years) - 1) * 100)
    assert s["total_return"] == pytest.approx((fund.iloc[-1] / fund.iloc[0] - 1) * 100)


def test_drawdown_volatility_and_correlation_on_a_known_path():
    i = idx(5)
    fund = pd.Series([100, 110, 99, 99, 108.9], i)  # peak 110, trough 99: -10%
    spy = pd.Series([100, 110, 99, 99, 108.9], i)
    s = C.since_launch_stats(fund, spy, "2025-01-02")
    assert s["max_drawdown"] == pytest.approx(-10.0)
    assert s["corr_spy_daily"] == pytest.approx(1.0)
    r = fund.pct_change().dropna()
    assert s["volatility"] == pytest.approx(r.std() * np.sqrt(252) * 100)
    inverse = pd.Series([100, 90, 99, 99, 90.0], i)
    assert C.since_launch_stats(inverse, spy, "2025-01-02")["corr_spy_daily"] < -0.9


def test_weekly_correlation_uses_friday_to_friday_returns():
    fund, spy = series(130, 0.001, seed=1), series(130, 0.001, seed=1)
    s = C.since_launch_stats(fund, spy, "2025-01-02")
    assert s["corr_spy_weekly"] == pytest.approx(1.0)


def test_the_window_starts_at_the_launch_date_and_ignores_older_bars():
    fund = series(100, start="2025-01-02")
    spy = series(100, start="2025-01-02")
    s = C.since_launch_stats(fund, spy, "2025-02-03")
    assert s["start"] == "2025-02-03" and s["sessions"] == len(fund.loc["2025-02-03":]) - 1


def test_a_window_with_fewer_than_two_common_bars_raises():
    with pytest.raises(ValueError, match="common bars"):
        C.since_launch_stats(series(3), series(3, start="2030-01-01"), "2025-01-02")


def test_launch_start_takes_the_later_of_the_issuer_date_and_the_override():
    first = pd.Timestamp("2025-03-05")
    assert C.launch_start("XXX", "2025-03-05", first, {}) == "2025-03-05"
    assert C.launch_start("XXX", "2025-03-01", first, {}) == "2025-03-05"  # first store bar after the issuer date
    assert C.launch_start("SPLS", "2026-01-15", pd.Timestamp("2016-01-04"), {"SPLS": "2026-01-16"}) == "2026-01-16"


def test_the_real_overrides_start_spls_on_2026_01_16_and_goly_on_2025_01_06():
    assert C.META["stats"]["start_overrides"] == {"SPLS": pd.Timestamp("2026-01-16").date(), "GOLY": pd.Timestamp("2025-01-06").date()}
    assert C.launch_start("SPLS", "2026-01-15", pd.Timestamp("2016-01-04"), C.OVERRIDES) == "2026-01-16"


# ---- eligibility and the regression body ---------------------------------------------------------------

def test_eligible_needs_more_than_two_years_to_the_cutoff():
    assert C.eligible("2024-11-27", "2026-11-27") is True
    assert C.eligible("2024-12-18", "2026-11-27") is False
    assert C.eligible("2023-09-06", "2026-11-27") is True


def test_regression_body_marks_every_leg_minus_rf_and_the_fund_as_the_whole_portfolio():
    body = C.regression_body("RSST", ["SPY", "DBMF"], "MONTHLY", "2024-11-27", "2026-11-27")
    assert body["portfolio"]["allocation"] == {"RSST": 100}
    assert body["frequency"] == "MONTHLY" and body["rf_source"] == "TBILL" and body["end_date"] == "2026-11-27"
    assert body["start_date"] == "2024-11-27"
    assert body["custom_factors"] == [{"name": "SPY", "base_ticker": "SPY", "mode": "MINUS_RF"},
                                      {"name": "DBMF", "base_ticker": "DBMF", "mode": "MINUS_RF"}]
    assert "start_date" not in C.regression_body("RSST", ["SPY"], "DAILY", None, "2026-11-27")


# ---- parity ----------------------------------------------------------------------------------------------

def test_parity_check_is_inside_the_tolerance_or_not():
    assert C.parity_check(15.6, 15.0, 1.0) == {"store": 15.6, "post": 15.0, "diff": pytest.approx(0.6), "within": True}
    assert C.parity_check(-16.0, -18.0, 1.5)["within"] is False


# ---- the committed catalog ---------------------------------------------------------------------------------

def test_the_real_catalog_has_every_fund_of_the_post_and_dates_within_the_month():
    rows = C.load_catalog()
    tickers = {r["ticker"] for r in rows}
    post = ("RSST RSIT JPFP MATE SPXP HOLD DBAR SMTJ RSSY RSBT RSBY RSBA NTSX RSSB NTSI SPLS NTSE LCTO NTSD WTLS GDE GDMN RSSX WDIG ALLW RPAR "
            "ENDW GOLY UPAR WTIP GDT ESBG BTGD ISBG ISSB CTAP PRAE OOSB OOQB LQPE WTIB RSGT GMIX").split()
    assert not set(post) - tickers
    assert {"NTSG / WGEC", "NTSX / WTEF", "NTSZ / WEEC", "MAET", "WSLS"} <= tickers
    asof = pd.Timestamp(C.META["as_of"])
    assert all((asof - pd.Timestamp(r["read_on"])).days <= 30 for r in rows)
    assert sum(r["status"] == "listed" for r in rows) == 36 and sum(r["status"] == "watchlist" for r in rows) == 2


def _row(**kw):
    base = {"ticker": "T", "section": "s", "status": "listed", "issuer": "i", "stack": "s", "source": ["u"], "read_on": "2026-12-14"}
    base.update(kw)
    return base


def test_load_catalog_names_the_ticker_and_the_field_that_is_wrong(tmp_path):
    def write(rows):
        p = tmp_path / "c.yaml"
        p.write_text(C.yaml.safe_dump(rows))
        return p
    assert C.load_catalog(write([_row()]), "2026-12-14")[0]["ticker"] == "T"
    with pytest.raises(ValueError, match=r"T: field 'stack'"):
        C.load_catalog(write([_row(stack=None)]), "2026-12-14")
    with pytest.raises(ValueError, match=r"T: status 'weird'"):
        C.load_catalog(write([_row(status="weird")]), "2026-12-14")
    with pytest.raises(ValueError, match=r"T: read_on 2026-10-01 is more than 30 days before as_of"):
        C.load_catalog(write([_row(read_on="2026-10-01")]), "2026-12-14")
    with pytest.raises(ValueError, match=r"duplicate ticker T"):
        C.load_catalog(write([_row(), _row()]), "2026-12-14")
    with pytest.raises(ValueError, match=r"T: source"):
        C.load_catalog(write([_row(source=[])]), "2026-12-14")
