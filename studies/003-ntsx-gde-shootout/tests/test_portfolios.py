"""The portfolio rules of the NTSX/GDE shootout, on synthetic prices."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import portfolios as P  # noqa: E402

DAYS = pd.bdate_range("2019-01-01", periods=600)


def levels(daily: float, index=DAYS, start: float = 100.0) -> pd.Series:
    return pd.Series(start * (1 + daily) ** np.arange(len(index)), index)


def test_ntsx_proxy_is_the_stack_minus_expense_ratio():
    a, b, c = (pd.Series([0.01, -0.02, 0.0], DAYS[:3]), pd.Series([0.002, 0.001, -0.003], DAYS[:3]),
               pd.Series([0.0001, 0.0001, 0.0001], DAYS[:3]))
    got = P.ntsx_proxy(a, b, c)
    want = 0.9 * a + 0.6 * b - 0.5 * c - 0.0020 / 252
    assert np.allclose(got, want)


def test_splice_uses_before_returns_then_real_and_stays_continuous():
    real = levels(0.001, DAYS[300:], start=777.0)          # launches on DAYS[300]
    before = pd.Series(0.002, DAYS[:301])                  # daily returns of the proxy up to the launch day
    out = P.splice(real, before)
    assert out.index[0] == DAYS[0] and out.index[-1] == DAYS[-1] and out.iloc[0] == 1.0
    r = out.pct_change().dropna()
    assert np.allclose(r.loc[:DAYS[300]], 0.002)           # up to and including the launch day: the proxy
    assert np.allclose(r.loc[DAYS[301]:], 0.001)           # afterwards: the fund
    assert out.is_monotonic_increasing and out.notna().all()


def test_splice_without_overlap_is_the_fund_when_it_covers_everything():
    real = levels(0.001)
    out = P.splice(real, pd.Series(0.5, DAYS[:1]))
    assert np.allclose(out.pct_change().dropna(), 0.001)


def test_expense_ratio_is_taken_daily():
    r = pd.Series(0.001, DAYS[:5])
    assert np.allclose(P.less_er(r, 0.0040), 0.001 - 0.0040 / 252)


def test_build_funds_splices_every_fund():
    cols = ["SPYSIM", "IEFSIM", "GLDSIM", "GDESIM", "ZROZSIM", "SSOSIM", "KMLMSIM", "CASHX"]
    px = pd.DataFrame({c: levels(0.0005 + i * 1e-4) for i, c in enumerate(cols)})
    px["NTSX"] = levels(0.0007, DAYS[200:], 50.0)
    px["GDE"] = levels(0.0009, DAYS[300:], 20.0)
    for real in ("KMLM", "SSO", "ZROZ", "GLD"):
        px[real] = levels(0.0004, DAYS[400:], 30.0)
    funds = P.build_funds(px)
    assert list(funds.columns) == ["SPY", "NTSX", "GDE", "KMLM", "SSO", "ZROZ", "GLD"]
    assert funds.notna().all().all() and funds.index[0] == DAYS[0]
    # before launch NTSX follows the proxy (0.9 SPYSIM + 0.6 IEFSIM - 0.5 CASHX - ER), after it the real fund
    proxy = 0.9 * levels(0.0005).pct_change() + 0.6 * levels(0.0006).pct_change() - 0.5 * levels(0.0012).pct_change()
    before = funds["NTSX"].pct_change().loc[DAYS[10:190]]
    assert np.allclose(before, (proxy - 0.0020 / 252).loc[DAYS[10:190]])
    assert np.allclose(funds["NTSX"].pct_change().loc[DAYS[250:]], 0.0007)
    gde_before = funds["GDE"].pct_change().loc[DAYS[10:200]]
    assert np.allclose(gde_before, 0.0005 + 3e-4)           # GDESIM is the fourth column: 0.0005 + 3 * 1e-4
    gld_before = funds["GLD"].pct_change().loc[DAYS[10:200]]
    assert np.allclose(gld_before, 0.0005 + 2e-4 - 0.0040 / 252)   # GLDSIM less its expense ratio


def test_every_portfolio_adds_up_to_one_and_uses_its_funds():
    assert set(P.WEIGHTS) == {"SPY", "NTSX", "NTSX+GDE", "GDE", "SSO/ZROZ/GLD", "NTSX+GDE+KMLM"}
    for name, w in P.WEIGHTS.items():
        assert sum(w.values()) == pytest.approx(1.0), name
    assert P.WEIGHTS["NTSX+GDE"] == {"NTSX": 0.66, "GDE": 0.34}
    assert P.WEIGHTS["NTSX+GDE+KMLM"] == {"NTSX": 0.40, "GDE": 0.35, "KMLM": 0.25}
    assert P.SCHEDULE_FREQ["SSO/ZROZ/GLD"] == "M" and P.SCHEDULE_FREQ["NTSX"] == "Y"


def test_target_weights_hold_constant_over_the_index():
    w = P.target_weights("NTSX+GDE", DAYS)
    assert list(w.columns) == ["NTSX", "GDE"] and (w["NTSX"] == 0.66).all() and (w.sum(axis=1) == 1).all()


def test_period_ends_are_the_last_session_of_each_period():
    idx = pd.bdate_range("2023-11-01", "2025-02-28")
    years = P.period_ends(idx, "Y")
    assert [d.strftime("%Y-%m-%d") for d in years] == ["2023-12-29", "2024-12-31", "2025-02-28"]
    months = P.period_ends(pd.bdate_range("2024-01-01", "2024-03-31"), "M")
    assert [d.strftime("%Y-%m-%d") for d in months] == ["2024-01-31", "2024-02-29", "2024-03-29"]
    assert len(P.period_ends(idx, "D")) == len(idx)


def test_next_session_shifts_the_schedule_by_one_session():
    idx = pd.bdate_range("2024-12-23", "2025-01-10")
    sched = pd.DatetimeIndex(["2024-12-31"])
    assert [d.strftime("%Y-%m-%d") for d in P.next_session(idx, sched)] == ["2025-01-01"]
    last = pd.DatetimeIndex([idx[-1]])
    assert len(P.next_session(idx, last)) == 0                # nothing after the last session


def test_parity_allocation_adds_up_to_100_with_negative_cash():
    for name, alloc in P.PARITY.items():
        assert sum(alloc.values()) == pytest.approx(100.0), name
    assert P.PARITY["NTSX"] == {"SPYSIM": 90, "IEFSIM": 60, "CASHX": -50}
    assert P.PARITY["NTSX+GDE"]["CASHX"] == -33
    assert P.PARITY["SSO/ZROZ/GLD"] == {"SSOSIM": 50, "ZROZSIM": 25, "GLDSIM": 25}


def test_parity_request_shape():
    body = P.parity_request("SSO/ZROZ/GLD", "1986-01-02", "2026-04-24")
    port = body["backtests"][0]
    assert body["adj_inflation"] is False and body["benchmark_ticker"] == "SPYSIM"
    assert port["rebalance_freq"] == "Monthly" and port["drag"] == 0.89
    assert P.parity_request("NTSX", "1986-01-02", "2026-04-24")["backtests"][0]["rebalance_freq"] == "Yearly"
    assert P.parity_request("NTSX", "1986-01-02", "2026-04-24")["backtests"][0]["drag"] == 0
    daily = P.parity_request("SSO/ZROZ/GLD", "1986-01-02", "2026-04-24", "Daily")["backtests"][0]
    assert daily["rebalance_freq"] == "Daily" and daily["drag"] == 0.89     # the post's "daily reweighting" setting


def test_rolling_cagr_of_constant_growth_is_constant():
    eq = levels(0.0004, pd.bdate_range("2000-01-03", periods=800))
    r = P.rolling_cagr(eq, 1)
    assert len(r) == 800 - 252
    assert np.allclose(r, 1.0004 ** 252 - 1)
    s = P.rolling_summary(r)
    assert s["mean"] == pytest.approx(1.0004 ** 252 - 1) and s["p_below_5"] == 0.0 and s["n"] == 548
    assert set(s) == {"mean", "min", "p5", "p_below_5", "n"}


def test_rolling_summary_quantiles():
    r = pd.Series(np.linspace(-0.10, 0.20, 101))
    s = P.rolling_summary(r)
    assert s["min"] == pytest.approx(-0.10) and s["p5"] == pytest.approx(-0.085)
    assert s["p_below_5"] == pytest.approx((r < 0.05).mean())


def test_rolling_cagr_needs_enough_history():
    with pytest.raises(ValueError, match="sessions"):
        P.rolling_cagr(levels(0.0004, DAYS[:100]), 1)


def test_sharpe_rf0_is_annual_mean_over_annual_volatility():
    rng = np.random.default_rng(3)
    r = pd.Series(rng.normal(0.0005, 0.01, 1000), pd.bdate_range("2000-01-03", periods=1000))
    eq = (1 + r).cumprod()
    got = P.sharpe_rf0(eq)
    rr = eq.pct_change().dropna()
    assert got == pytest.approx(rr.mean() * 252 / (rr.std() * np.sqrt(252)))


def test_excess_returns_subtract_cash():
    eq = levels(0.001, DAYS[:50])
    cash = levels(0.0002, DAYS[:50])
    assert np.allclose(P.excess_returns(eq, cash), 0.0008, atol=1e-6)
