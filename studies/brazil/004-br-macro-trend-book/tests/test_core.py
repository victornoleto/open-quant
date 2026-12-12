"""Rules of study brazil/004 on synthetic series: offline, nothing read from the market database."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402

DAYS = pd.bdate_range("2010-01-04", periods=800)
FLAT = {"rates": 0.0007, "fx": 0.00025}


def walk(seed, drift=0.0003, n=800):
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.cumprod(1 + drift + 0.008 * rng.standard_normal(n)), index=DAYS[:n])


def two_legs():
    legs = pd.DataFrame({"rates": walk(1), "fx": walk(2)})
    cdi = pd.Series(0.0004, index=DAYS)
    return legs, cdi


def test_a_flat_book_earns_exactly_the_cdi():
    legs, cdi = two_legs()
    r, _, _ = C.book(legs * 0.0, legs, cdi, FLAT)
    pd.testing.assert_series_equal(r, cdi, check_names=False)


def test_one_full_position_with_no_cost_earns_the_leg():
    legs, cdi = two_legs()
    pos = pd.DataFrame({"rates": 1.0, "fx": 0.0}, index=DAYS)
    r, pnl, _ = C.book(pos, legs, cdi, {"rates": 0.0, "fx": 0.0})
    np.testing.assert_allclose(r.iloc[1:], legs["rates"].pct_change().iloc[1:])
    assert r.iloc[0] == cdi.iloc[0] and pnl["fx"].abs().sum() == 0


@pytest.mark.parametrize("lag", [1, 2])
def test_the_position_earns_and_pays_after_the_lag(lag):
    legs, cdi = two_legs()
    pos = pd.DataFrame(0.0, index=DAYS, columns=["rates", "fx"])
    pos.iloc[10:, 0] = 2.0
    r, pnl, cost = C.book(pos, legs, cdi, FLAT, lag=lag, cost_mult=3)
    assert (pnl["rates"].iloc[: 10 + lag] == 0).all() and pnl["rates"].iloc[10 + lag] != 0
    assert cost["rates"].sum() == pytest.approx(2.0 * 0.0007 * 3) and cost["rates"].iloc[10 + lag - 1] > 0


def test_positions_respect_the_gross_cap_and_ignore_the_future():
    legs, _ = two_legs()
    f = C.trend_forecasts(legs, "all")
    pos = C.positions(f, legs, 2.0)
    assert pos.abs().sum(axis=1).max() == pytest.approx(3.0)
    later = legs.copy()
    later.iloc[600:] *= 1.5
    pos2 = C.positions(C.trend_forecasts(later, "all"), later, 2.0)
    pd.testing.assert_frame_equal(pos.iloc[:600], pos2.iloc[:600])


def test_a_leg_that_has_not_started_holds_nothing():
    legs, _ = two_legs()
    legs.iloc[:300, 1] = np.nan
    pos = C.positions(C.trend_forecasts(legs, "fast"), legs, 0.16)
    assert (pos["fx"].iloc[:300] == 0).all() and pos["fx"].abs().sum() > 0


def test_a_tightening_cycle_sells_the_dollar_and_shortens_duration():
    legs, _ = two_legs()
    target = pd.Series(np.linspace(8.0, 14.0, 800), index=DAYS)
    overlay = C.copom_overlay(legs, target, 126)
    assert set(overlay) == {"rates", "fx"} and overlay["fx"].iloc[-1] < 0


def test_a_cdi_above_the_us_bill_sells_the_dollar():
    legs, cdi = two_legs()
    raw = {"fx": pd.Series(0.02, index=DAYS) - cdi * 252, "rates": pd.Series(0.01, index=DAYS)}
    overlay = C.carry_overlay(legs, raw, "both")
    assert overlay["fx"].iloc[-1] < 0 < overlay["rates"].iloc[-1]
    assert set(C.carry_overlay(legs, raw, "rates")) == {"rates"}


def test_the_layers_blend_only_the_legs_they_cover():
    legs, _ = two_legs()
    trend = C.trend_forecasts(legs, "slow")
    out = C.stack_forecasts(trend, [({"fx": pd.Series(20.0, index=DAYS)}, 0.25)])
    pd.testing.assert_series_equal(out["rates"], trend["rates"])
    assert (out["fx"] >= trend["fx"] - 3).all() and not out["fx"].equals(trend["fx"])
    assert set(C.skew_overlay(legs, "multi")) == {"rates", "fx"}


def test_the_di1_proxy_loses_twice_the_rise_in_yield():
    y = pd.Series([0.10, 0.11, 0.11], index=DAYS[:3])
    leg = C.leg_rates_di1(y)
    assert leg.iloc[1] / leg.iloc[0] - 1 == pytest.approx(0.10 / 252 - 0.02)


def test_splices_have_no_jump():
    old = pd.Series([10.0, 11.0], index=DAYS[:2])
    new = pd.Series([100.0, 101.0], index=DAYS[1:3])
    out = C.splice(old, new, DAYS[1])
    assert out.iloc[-1] == pytest.approx(11.0 * 1.01)
    ptax = pd.Series(5.0, index=DAYS[:3])
    assert C.leg_gold(old, new, ptax, DAYS[1]).iloc[-1] == pytest.approx(55.55)
    with pytest.raises(ValueError, match="splice day"):
        C.splice(old, new, DAYS[0])


def test_the_dollar_leg_carries_the_us_bill():
    ptax = pd.Series(5.0, index=DAYS[:253])
    leg = C.leg_fx(ptax, pd.Series(2.52, index=DAYS[:253]))
    assert leg.iloc[-1] / leg.iloc[0] - 1 == pytest.approx((1 + 0.0001) ** 252 - 1)


def test_align_forward_fills_at_most_the_limit():
    s = pd.Series([1.0, 2.0], index=DAYS[[1, 10]])
    out = C.align({"a": s}, DAYS[:12])["a"]
    assert np.isnan(out.iloc[0]) and out.iloc[6] == 1.0 and np.isnan(out.iloc[7]) and out.iloc[11] == 2.0


def test_tax_takes_15_percent_of_gains_after_the_losses():
    days = pd.DatetimeIndex(["2010-12-31", "2011-12-30", "2012-12-31"])
    after = C.annual_tax(pd.Series([-0.10, 0.10, 0.20], index=days), 0.15)
    equity = (1 + after).cumprod()
    assert equity.iloc[0] == pytest.approx(0.90)
    assert equity.iloc[1] == pytest.approx(0.99)            # the loss still covers the gain
    assert equity.iloc[2] == pytest.approx(0.99 * 1.2 - 0.15 * (0.99 * 0.2 - 0.01))


def test_stats_of_a_book_that_is_the_cdi():
    cdi = pd.Series(0.0004, index=DAYS)
    s = C.stats(cdi, cdi)
    assert s["gap"] == 0 and s["sharpe"] == 0 and s["max_drawdown"] == 0 and s["cagr_post_tax"] < s["cagr"]
