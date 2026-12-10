"""Study trend-sleeve/008 rules on synthetic prices, offline: the vectorised grid equals a per-cell loop, delay shifts the position, costs
charge one side into T-bills and two into gold, the off leg mixes gold and T-bills, the post's score does what it says on a hand-made case,
the EQ5 portfolio rebalances to equal weights, and the registered counts come out of the meta."""

import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import grid as G  # noqa: E402
import rules as R  # noqa: E402

from oq_tools.signals.trend import ma_signal  # noqa: E402
from oq_tools.validation import trials  # noqa: E402

ALL = ["SPYSIM", "QQQSIM", "IWMSIM", "XLKSIM", "GLDSIM", "SSOSIM", "UPROSIM", "QLDSIM", "TQQQSIM", "TECLSIM", "ZROZSIM", "IEFSIM",
       "CASHX", "IWMSIM?L=3", "IWMSIM?L=2", "XLKSIM?L=2", "GLDSIM?L=2"]


def make_frame(seed=0, total=2600) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("1992-01-02", periods=total)
    base = {}
    for t, drift in (("SPYSIM", 0.0004), ("QQQSIM", 0.0005), ("IWMSIM", 0.0004), ("XLKSIM", 0.0005), ("GLDSIM", 0.0002)):
        r = rng.normal(drift, 0.011, total)
        r[0] = 0.0
        base[t] = r
    cols = {}
    for t, r in base.items():
        cols[t] = 100 * np.cumprod(1 + r)
    lev = {"SSOSIM": ("SPYSIM", 2), "UPROSIM": ("SPYSIM", 3), "QLDSIM": ("QQQSIM", 2), "TQQQSIM": ("QQQSIM", 3), "TECLSIM": ("XLKSIM", 3),
           "IWMSIM?L=3": ("IWMSIM", 3), "IWMSIM?L=2": ("IWMSIM", 2), "XLKSIM?L=2": ("XLKSIM", 2), "GLDSIM?L=2": ("GLDSIM", 2)}
    for t, (u, k) in lev.items():
        cols[t] = 100 * np.cumprod(1 + np.clip(k * base[u] - 0.00008, -0.99, None))
    for t in ("ZROZSIM", "IEFSIM"):
        cols[t] = 100 * np.cumprod(1 + rng.normal(0.0002, 0.004, total))
    cols["CASHX"] = 100 * np.cumprod(np.full(total, 1.00012))
    return pd.DataFrame(cols, idx)[ALL]


SMALL = G.Axes(("SPYSIM", "QQQSIM"), ("SPY", "QQQ"), ("sma", "ema"), (50, 125), (0.0, 0.03), (2, 3), (0.0, 0.5, 1.0))


def naive(frame, w, sig, asset, kind, n, tol, lev, gold, delay=1, cost=G.COST, drag=0.0, gold_drag=0.0):
    """One cell by plain loops over the days: the single-pair `ma_signal`, the shift, the return of each day and the cost of each
    change; it shares only `ma_signal` and the frame with the vectorised path."""
    state = ma_signal(frame[sig].dropna(), n, kind=kind, enter=tol, exit=tol).reindex(frame.index, fill_value=0).to_numpy()
    pos = np.array([state[w.i0 + j - 1 - delay] for j in range(w.T)])
    px = frame[G.FUNDS[(asset, lev)]].pct_change().fillna(0).to_numpy()[w.i0:w.i0 + w.T]
    gl = frame["GLDSIM"].pct_change().fillna(0).to_numpy()[w.i0:w.i0 + w.T]
    cs = frame["CASHX"].pct_change().fillna(0).to_numpy()[w.i0:w.i0 + w.T]
    out = np.zeros(w.T)
    for j in range(1, w.T):
        on = (1 + px[j]) * (1 - drag / 252) - 1
        off = gold * gl[j] + (1 - gold) * cs[j] - gold_drag * gold / 252
        r = on if pos[j] == 1 else off
        nxt = pos[j + 1] if j + 1 < w.T else pos[j]
        r = (1 + r) * (1 - cost * (1 + gold) * abs(nxt - pos[j])) - 1
        if j == 1:
            r = (1 + r) * (1 - (cost if pos[1] == 1 else cost * gold)) - 1
        out[j] = r
    return pos, out


def test_the_vectorised_grid_equals_a_per_cell_loop():
    frame = make_frame()
    w = G.make_window(frame, frame.index[400], frame.index[-1])
    res = G.run_grid(frame, w, SMALL, keep_pos=True)
    assert res.returns.shape == (w.T, SMALL.n) == (len(res.dates), 192)
    for i, row in res.cells.iterrows():
        pos, r = naive(frame, w, row["signal"], row["asset"], row["kind"], int(row["n"]), row["tol"], int(row["lev"]), row["gold"])
        np.testing.assert_array_equal(res.pos[:, i], pos)
        np.testing.assert_allclose(res.returns[:, i], r, atol=1e-7)


def test_the_drag_and_the_gold_drag_of_the_parity_runs_are_charged():
    frame = make_frame(1)
    w = G.make_window(frame, frame.index[400], frame.index[-1])
    spec = G.Spec(drag=0.0087, gold_drag=0.002, cost=0.0, delay=0)
    for gold in (0.0, 1.0):
        pos, r = G.cell_run(frame, w, signal="SPYSIM", asset="SPY", kind="ema", n=125, tol=0.05, lev=2, gold=gold, spec=spec)
        _, want = naive(frame, w, "SPYSIM", "SPY", "ema", 125, 0.05, 2, gold, delay=0, cost=0.0, drag=0.0087, gold_drag=0.002)
        np.testing.assert_allclose(r, want, atol=1e-7)


def test_delay_shifts_the_position_one_session_per_step():
    frame = make_frame(2)
    w = G.make_window(frame, frame.index[400], frame.index[-1])
    cell = dict(signal="QQQSIM", asset="QQQ", kind="sma", n=75, tol=0.02, lev=3, gold=0.25)
    p0, p1, p2 = (G.cell_run(frame, w, delay=d, **cell)[0] for d in (0, 1, 2))
    assert p0[:-1].tolist() == p1[1:].tolist() and p1[:-1].tolist() == p2[1:].tolist()
    assert p0.sum() > 0 and (p0 != p1).any()


def test_the_position_never_sees_the_future():
    frame = make_frame(3)
    w = G.make_window(frame, frame.index[400], frame.index[-1])
    cell = dict(signal="SPYSIM", asset="SPY", kind="ema", n=100, tol=0.0, lev=2, gold=0.0)
    base, _ = G.cell_run(frame, w, **cell)
    cut = frame.copy()
    cut.iloc[1500:, cut.columns.get_loc("SPYSIM")] *= 0.5      # a crash on day 1500 of the calendar
    pos, _ = G.cell_run(cut, w, **cell)
    first = 1500 - w.i0 + 1                                    # the first window row that can see day 1500 (delay 1: two sessions later)
    assert base[:first + 1].tolist() == pos[:first + 1].tolist() and (base != pos).any()


def test_a_switch_costs_one_side_into_tbills_and_two_into_gold():
    pos = np.array([[1, 1, 1, 0, 0, 0, 1, 1]], np.int8).T
    zero = np.zeros(8)
    for gold, legs in ((0.0, 1.0), (1.0, 2.0)):
        net = G.net_returns(pos, zero, zero, 0.001, legs)[:, 0]
        want = np.zeros(8)
        want[1] = np.expm1(np.log1p(-0.001))                  # the opening position buys the fund: one side
        want[2], want[5] = -0.001 * legs, -0.001 * legs        # the day before each change of position
        np.testing.assert_allclose(net, want, atol=1e-12)
        assert gold in (0.0, 1.0)


def test_the_off_leg_mixes_gold_and_tbills_with_the_right_weights():
    frame = make_frame(4)
    frame["SPYSIM"] = np.linspace(200, 100, len(frame))        # a falling signal: always off
    w = G.make_window(frame, frame.index[400], frame.index[-1])
    gold = 0.25
    pos, r = G.cell_run(frame, w, signal="SPYSIM", asset="SPY", kind="sma", n=50, tol=0.0, lev=2, gold=gold, cost=0.0)
    assert pos.sum() == 0
    gl = frame["GLDSIM"].pct_change().to_numpy()[w.i0:w.i0 + w.T]
    cs = frame["CASHX"].pct_change().to_numpy()[w.i0:w.i0 + w.T]
    np.testing.assert_allclose(r[1:], (gold * gl + (1 - gold) * cs)[1:], atol=1e-12)


def test_an_era_split_outside_the_window_is_refused():
    frame = make_frame()
    w = G.make_window(frame, frame.index[400], frame.index[-1])
    with pytest.raises(ValueError, match="fewer than 2 sessions"):
        G.run_grid(frame, w, G.Axes(("SPYSIM",), ("SPY",), ("sma",), (50,), (0.0,), (2,), (0.0,)), split="2100-01-01")


def test_cell_index_and_the_grid_order():
    t = SMALL.table()
    for i in (0, 17, 95):
        row = t.iloc[i]
        assert G.cell_index(SMALL, **row.to_dict()) == i
    with pytest.raises(ValueError, match="not on the grid"):
        G.cell_index(SMALL, signal="SPYSIM", asset="SPY", kind="sma", n=50, tol=0.02, lev=2, gold=0.0)


def test_the_window_needs_history_before_it():
    frame = make_frame()
    w = G.make_window(frame, frame.index[0], frame.index[-1])
    with pytest.raises(ValueError, match="needs 2 sessions before it"):
        G.run_grid(frame, w, G.Axes(("SPYSIM",), ("SPY",), ("sma",), (50,), (0.0,), (2,), (0.0,)))
    with pytest.raises(ValueError, match="holds 0 sessions"):
        G.make_window(frame, "2100-01-01", "2101-01-01")
    assert G.first_session_with_history(frame["SPYSIM"], 300) == frame.index[300]
    with pytest.raises(ValueError, match="fewer than the 5000"):
        G.first_session_with_history(frame["SPYSIM"], 5000)


# ---- the post's score ----------------------------------------------------------------------------------

def test_windows_are_whole_calendar_years_from_each_january():
    dates = pd.bdate_range("1970-01-01", "2026-11-27")
    b = R.window_bounds(dates)
    by = {L: [x for x in b if x[0] == L] for L in R.LENGTHS}
    assert [len(by[L]) for L in R.LENGTHS] == [52, 47, 42, 37, 32, 27]       # years 1970 to 2025
    assert 230 <= len(b) <= 240                                              # the post's "about 230 windows"
    L, y, a, z = by[5][0]
    assert dates[a] == pd.Timestamp("1970-01-01") and dates[z - 1].year == 1974 and dates[z].year == 1975
    assert max(x[1] + x[0] - 1 for x in b) == 2025


def test_the_score_winsorises_weights_and_averages_by_length_on_a_hand_case():
    c = np.arange(21.0)
    d = np.stack([c, c, c], axis=1)
    recs = [{"length": 5, "start": 1970, "end": 1974, "d": d}, {"length": 10, "start": 1970, "end": 1979, "d": d[::-1].copy()}]
    s = R.score(recs)                      # p5 = 1 and p95 = 19 over the 21 cells; 0.5 + 0.35 + 0.15 = 1
    assert s[0] == pytest.approx((5 * 1 + 10 * 19) / 15) and s[20] == pytest.approx((5 * 19 + 10 * 1) / 15)
    assert s[10] == pytest.approx(10.0)
    only_five = R.score(recs, keep=lambda r: r["length"] == 5)
    assert only_five[0] == pytest.approx(1.0) and only_five[20] == pytest.approx(19.0)
    weighted = np.stack([c, 2 * c, 4 * c], axis=1)           # Calmar x 0.5, Sortino x 0.35, Sharpe x 0.15
    one = R.score([{"length": 5, "start": 1, "end": 5, "d": weighted}])
    assert one[10] == pytest.approx(10 * (0.5 + 0.35 * 2 + 0.15 * 4))
    with pytest.raises(ValueError, match="nothing to average"):
        R.score(recs, keep=lambda r: False)
    with pytest.raises(ValueError, match="winsor must be"):
        R.score(recs, winsor="x")


def test_winsorising_across_windows_clips_a_cells_outlier_window():
    d = [np.full((3, 3), v) for v in (1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 100.0)]
    recs = [{"length": 5, "start": i, "end": i + 4, "d": x} for i, x in enumerate(d)]
    plain = R.score(recs, winsor="cells")
    clipped = R.score(recs, winsor="windows")
    assert plain[0] > 5 > clipped[0]                      # the outlier window of 100 is pulled in only when clipped across windows
    assert clipped[0] == pytest.approx(1.0 + (np.nanpercentile([1.0] * 19 + [100.0], 95) - 1) / 20)


def test_rolling_diffs_of_buy_and_hold_against_itself_are_zero():
    dates = pd.bdate_range("1970-01-01", "1990-06-30")
    rng = np.random.default_rng(0)
    bh = rng.normal(0.0004, 0.01, len(dates))
    Rm = np.stack([bh, bh * 2], axis=1).astype(np.float32)
    out = R.rolling_diffs(Rm, bh, np.full(len(dates), 0.0001), dates, lengths=(5, 10))
    assert len(out) == (1989 - 1970 - 5 + 2) + (1989 - 1970 - 10 + 2)
    assert np.allclose(out[0]["d"][0], 0, atol=1e-6) and not np.allclose(out[0]["d"][1], 0)


def test_spearman_and_ranks():
    assert R.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert R.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert R.spearman([1, 2, np.nan, 4], [1, 2, 9, 4]) == pytest.approx(1.0)
    with pytest.raises(ValueError, match="at least 3"):
        R.spearman([1, 2], [1, 2])
    v = np.array([0.5, 0.9, 0.9, 0.1])
    assert R.rank_of(v, 1) == 1 and R.rank_of(v, 2) == 1 and R.rank_of(v, 0) == 3 and R.rank_of(v, 3) == 4


def test_neighbours_are_the_steps_in_lookback_and_tolerance_only():
    ax = G.FULL
    mid = dict(signal="SPYSIM", asset="SPY", kind="ema", n=125, tol=0.03, lev=2, gold=0.25)
    corner = {**mid, "n": 50, "tol": 0.0}
    t = ax.table()
    assert len(R.neighbours(ax, mid)) == 8 and len(R.neighbours(ax, corner)) == 3
    for i in R.neighbours(ax, mid):
        row = t.iloc[i]
        assert (row["signal"], row["asset"], row["kind"], row["lev"], row["gold"]) == ("SPYSIM", "SPY", "ema", 2, 0.25)
        assert abs(ax.lookbacks.index(row["n"]) - ax.lookbacks.index(125)) <= 1 and abs(row["tol"] - 0.03) <= 0.0101


# ---- the EQ5 portfolio ---------------------------------------------------------------------------------

def test_eq_variants_and_weights_add_up_to_one():
    v = R.eq_variants()
    assert list(v)[:3] == ["EQ5_3x", "EQ5_2x", "EQ4_3x"] and len(v) == 8 and len(v["EQ4_3x"].legs) == 4 and "QQQ" not in v["EQ4_3x"].legs
    frame = make_frame(5)
    w = G.make_window(frame, frame.index[400], frame.index[-1])
    for name in ("EQ5_3x", "EQ4_3x", "SPY leg"):
        wts = R.eq_weights(frame, w, v[name])
        np.testing.assert_allclose(wts.sum(axis=1), 1.0, atol=1e-12)
    assert "UPROSIM" in R.eq_weights(frame, w, v["EQ5_3x"]).columns and "SSOSIM" in R.eq_weights(frame, w, v["EQ5_2x"]).columns
    assert "GLDSIM?L=2" in R.eq_weights(frame, w, v["EQ5_2x"]).columns           # the gold leg is 2x in every variant


def test_the_monthly_rebalance_returns_to_the_target_and_no_tax_is_pre_tax():
    frame = make_frame(6)
    w = G.make_window(frame, frame.index[400], frame.index[-1])
    v = R.eq_variants()["EQ5_3x"]
    res = R.eq_run(frame, w, v)
    wts = R.eq_weights(frame, w, v)
    held = res.gross.weights
    for d in R.month_ends(w.dates)[5:15]:
        np.testing.assert_allclose(held.loc[d, wts.columns].to_numpy(float), wts.loc[d].to_numpy(float), atol=2e-3)
    pre = R.eq_run(frame, w, v, tax_rate=0.0)
    taxed = R.eq_run(frame, w, v, tax_rate=0.15)
    pd.testing.assert_series_equal(pre.gross.equity, pre.net.equity)
    pd.testing.assert_series_equal(taxed.gross.equity, pre.gross.equity)
    assert taxed.net.equity.iloc[-1] < taxed.gross.equity.iloc[-1]
    s = R.eq_summary(taxed)
    assert s["cagr_net"] < s["cagr_gross"] and s["final_net"] < s["final_gross"] and s["liquidation_cagr"] < s["cagr_gross"]


def test_a_year_and_month_end_helpers():
    dates = pd.bdate_range("2020-01-01", "2020-04-15")
    me = R.month_ends(dates)
    assert [d.strftime("%Y-%m-%d") for d in me] == ["2020-01-31", "2020-02-28", "2020-03-31"]
    assert R.last_full_year(pd.bdate_range("1970-01-01", "2026-11-27")) == 2025
    assert R.last_full_year(pd.bdate_range("1970-01-01", "2025-12-31")) == 2025


# ---- the registered counts -----------------------------------------------------------------------------

def test_the_registered_counts_come_out_of_the_meta():
    meta = G.META
    assert G.FULL.n == 5280 and meta["n_trials"] == 5280 + 8 + 1 == 5289
    assert len(R.eq_variants()) == 8
    rows = int(meta["validation"]["dsr"]["ledger_rows"])
    ledger = list(csv.DictReader(open(trials.LEDGER, newline="", encoding="utf-8")))
    mine = [r for r in ledger[:rows] if r["study"] == meta["slug"]]
    assert [int(r["n_configs"]) for r in mine] == [5289]
    legacy = [int(r["n_configs"]) for r in ledger[:rows] if r["study"].startswith("legacy LRS posts") or r["study"].startswith("legacy lrs phases")]
    assert legacy == [2560, 530693] and sum(legacy) == 2560 + 1552 + 1552 + 9312 + 116 + 72000 + 144 + 11 + 446006
    assert trials.family_n(meta["family"], rows=rows) == meta["n_trials_family"] == 1_069_610 + 5289 + sum(legacy)
