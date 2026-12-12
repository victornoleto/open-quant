"""Rules of study brazil/003 on synthetic bars and dividends: offline, nothing read from the market database."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402

DAYS = pd.bdate_range("2010-01-04", periods=260)


def frame(close, volume=None) -> pd.DataFrame:
    idx = DAYS[: len(close)]
    v = np.full(len(close), 1000.0) if volume is None else volume
    return pd.DataFrame({"o": close, "c": close, "v": v}, idx)


def tape() -> tuple[pd.DataFrame, pd.Series]:
    """One ticker with a recorded 2:1 split (bar 40), an unrecorded 3:1 split (80), an unrecorded 1000:1 reverse split (120), a one-day bad
    print (160) and a real 60% fall with no change in volume (200)."""
    c, v = np.full(260, 90.0), np.full(260, 1000.0)
    c[40:] /= 2
    v[40:] *= 2
    c[80:] /= 3
    v[80:] *= 3
    c[120:] *= 1000
    v[120:] /= 1000
    c[160] *= 3
    c[200:] *= 0.4
    return frame(c, v), pd.Series({DAYS[40]: 2.0})


def test_every_jump_falls_in_its_class():
    bars, splits = tape()
    clean, jumps = C.detect_jumps(bars, splits)
    got = {row.date: (row.kind, row.factor) for row in jumps.itertuples()}
    assert got[DAYS[40]] == ("registered", 2.0)
    assert got[DAYS[80]] == ("inferred", 3.0)
    assert got[DAYS[120]] == ("inferred", 0.001)
    assert got[DAYS[160]][0] == "bad_print"
    assert got[DAYS[200]][0] == "residual"
    assert len(jumps) == 5
    assert DAYS[160] not in clean.index and len(clean) == 259


def test_total_return_is_continuous_through_the_events_and_keeps_the_residual():
    bars, splits = tape()
    clean, jumps = C.detect_jumps(bars, splits)
    tr = C.total_return_index(clean["c"], C.effective_events(clean.index, splits, jumps))
    r = tr.pct_change().dropna()
    assert r.drop(DAYS[200]).abs().max() == pytest.approx(0.0, abs=1e-12)
    assert r.loc[DAYS[200]] == pytest.approx(-0.6)
    flat = C.total_return_index(clean["c"], C.effective_events(clean.index, splits, jumps), zero=[DAYS[200]])
    assert flat.iloc[-1] == pytest.approx(1.0)


def test_a_recorded_event_two_sessions_off_moves_to_the_jump_day():
    c = np.r_[np.full(30, 50.0), np.full(30, 25.0)]
    splits = pd.Series({DAYS[28]: 2.0})
    clean, jumps = C.detect_jumps(frame(c), splits)
    assert list(jumps.kind) == ["registered"]
    ev = C.effective_events(clean.index, splits, jumps)
    assert ev.to_dict() == {DAYS[30]: 2.0}


def test_a_small_bonus_applies_on_the_first_bar_after_its_date_and_early_events_are_ignored():
    splits = pd.Series({pd.Timestamp("1996-06-18"): 2.34, DAYS[10] - pd.Timedelta(days=1): 1.1})
    c = np.r_[np.full(10, 11.0), np.full(10, 10.0)]
    clean, jumps = C.detect_jumps(frame(c), splits)
    assert jumps.empty
    ev = C.effective_events(clean.index, splits, jumps)
    assert list(ev) == [1.1]
    tr = C.total_return_index(clean["c"], ev)
    assert tr.iloc[-1] == pytest.approx(1.0)


def test_total_return_adds_the_dividend_per_share_of_the_day():
    close = pd.Series([10.0, 10.0, 5.0, 5.0], DAYS[:4])
    events = pd.Series({DAYS[2]: 2.0})
    cash = pd.Series({DAYS[1]: 1.0, DAYS[3]: 0.25})
    tr = C.total_return_index(close, events, cash)
    assert list(tr.pct_change().dropna().round(12)) == [0.1, 0.0, 0.05]


def test_a_dividend_between_bars_before_a_split_is_restated_per_new_share():
    close = pd.Series([10.0, 5.0], [DAYS[0], DAYS[3]])
    tr = C.total_return_index(close, pd.Series({DAYS[2]: 2.0}), pd.Series({DAYS[1]: 1.0}))
    assert tr.iloc[-1] == pytest.approx(1.1)


def test_annual_dps_is_on_a_constant_share_basis_and_starts_in_1998():
    d = pd.Series({pd.Timestamp("1997-05-02"): 9.0, pd.Timestamp("2000-05-02"): 2.0, pd.Timestamp("2000-11-02"): 1.0, pd.Timestamp("2001-05-02"): 2.0})
    dps = C.annual_dps(d, pd.Series({pd.Timestamp("2000-12-01"): 3.0}))
    assert dps.to_dict() == {2000: pytest.approx(1.0), 2001: pytest.approx(2.0)}
    assert C.annual_dps(d, pd.Series(dtype=float), upto=pd.Timestamp("2000-12-28")).to_dict() == {2000: 3.0}


def test_growth_metrics_and_consistency():
    dps = pd.Series({y: 1.1 ** (y - 2000) for y in range(2000, 2011)})
    assert C.endpoint_cagr(dps, 2010, 10) == pytest.approx(0.1)
    assert C.loglinear_growth(dps, 2010, 10) == pytest.approx(np.log(1.1))
    assert np.isnan(C.endpoint_cagr(dps, 2010, 15))
    holes = dps.drop([2001, 2003, 2005, 2007, 2009])
    assert C.loglinear_growth(holes, 2010, 10) == pytest.approx(np.log(1.1))
    assert np.isnan(C.loglinear_growth(holes.drop(2008), 2010, 10))
    assert np.isnan(C.signal(holes, 2010, "endpoint", 10, True))
    assert C.signal(holes, 2010, "endpoint", 10, False) == pytest.approx(0.1)


def test_a_lookback_that_starts_before_the_data_gives_no_signal():
    dps = pd.Series({y: 1.0 for y in range(1998, 2011)})
    assert np.isnan(C.loglinear_growth(dps, 2010, 15)) and np.isnan(C.endpoint_cagr(dps, 2010, 15))


def test_universe_classes_coverage_issuer_and_size():
    stats = pd.DataFrame({"days": [100, 100, 100, 100, 79, 100, 100],
                          "liquidity": [50.0, 60.0, 40.0, 90.0, 99.0, 30.0, 20.0]},
                         ["AAAA3", "AAAA4", "BBBB11", "ETFX11", "CCCC3", "DDDD34", "EEEE3"])
    got = C.eligible_universe(stats, sessions=100, issuers={"AAAA", "BBBB", "CCCC", "EEEE"})
    assert got == ["AAAA4", "BBBB11", "EEEE3"]
    assert C.eligible_universe(stats, sessions=100, issuers={"AAAA", "BBBB", "EEEE"}, size=2) == ["AAAA4", "BBBB11"]
    assert C.eligible_universe(stats, sessions=100, issuers={"AAAA", "EEEE"}, allowed={"AAAA3", "EEEE3"}) == ["AAAA3", "EEEE3"]


def test_select_top_breaks_ties_by_liquidity_and_skips_missing():
    signals = {"A": 0.1, "B": np.nan, "C": 0.3, "D": 0.1}
    assert C.select_top(signals, ["A", "B", "C", "D"], 2) == ["C", "A"]
    assert C.select_top(signals, ["D", "C", "B", "A"], 10) == ["C", "D", "A"]


def test_identity_a_one_stock_portfolio_is_the_stock():
    bars, splits = tape()
    clean, jumps = C.detect_jumps(bars, splits)
    tr = C.total_return_index(clean["c"], C.effective_events(clean.index, splits, jumps))
    closes = pd.DataFrame({"AAAA3": tr})
    w = C.target_weights({clean.index[0]: ["AAAA3"], clean.index[100]: ["AAAA3"]})
    eq = C.run_portfolio(w, closes, closes, cost=0.0)
    assert float((eq / (tr / tr.iloc[0]) - 1).abs().max()) <= 1e-12


def test_a_stock_that_stops_trading_is_sold_at_its_last_value():
    closes = pd.DataFrame({"A": [1.0, 2.0, np.nan, np.nan], "B": [1.0, 1.0, 1.0, 2.0]}, DAYS[:4]).ffill()
    eq = C.run_portfolio(C.target_weights({DAYS[0]: ["A"], DAYS[2]: ["B"]}), closes, closes, cost=0.0)
    assert list(eq.round(12)) == [1.0, 2.0, 2.0, 4.0]


def test_post_parity_rules():
    post = {"AAAA3": {"first": 2000, "cagr": 0.10}, "BBBB3": {"first": 2000, "cagr": 0.10}}
    dps = {"AAAA3": pd.Series({y: 1.1 ** (y - 2000) for y in range(2000, 2023)}),
           "BBBB3": pd.Series({1998: 1.0, 2022: 1.0}),
           "CCCC3": pd.Series({2010: 1.0, 2022: 9.0}),
           "DDDD3": pd.Series({2001: 1.0, 2022: 3.0})}
    out = C.parity(dps, post, top=2)
    assert out["tickers"]["AAAA3"]["rebuilt"] == pytest.approx(0.10)
    assert out["tickers"]["BBBB3"]["rebuilt"] is None
    assert out["within"] == 1
    assert [r["ticker"] for r in out["rebuilt_top"]] == ["AAAA3", "DDDD3"]
    assert out["in_top"] == 1


def test_verdicts_read_the_registered_bars():
    parts = {"within": 7, "in_top": 5, "gap_ibov": 0.01, "gap_divo": -0.01, "gap_h4": 0.0, "p_gt1": 0.5, "gap_today": 0.01, "gap_neutral": -0.004,
             "residual_share": 0.2, "passed_required": 5}
    v = C.verdicts(parts)
    assert [v[h]["pass"] for h in ("H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8")] == [True, True, False, False, True, True, True, False]
    assert v["H7"]["large"] is True
