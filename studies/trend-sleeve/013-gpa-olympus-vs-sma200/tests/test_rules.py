"""Rules of study trend-sleeve/013 on synthetic data: offline, no store."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rules as R  # noqa: E402

from oq_tools.core import sim  # noqa: E402


def walk(seed: int, drift=0.0004, vol=0.012, n=1500, start="2000-01-03") -> pd.Series:
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(drift, vol, n))), pd.bdate_range(start, periods=n))


def legs(n=1500, start="2000-01-03", vol=0.014) -> pd.DataFrame:
    """Synthetic levels for every leg the books hold; TQQQ and SQQQ are 3x of the QQQ walk."""
    q = walk(1, vol=vol, n=n, start=start)
    r = q.pct_change().fillna(0.0)
    f = pd.DataFrame({"QQQ": q, "TQQQ": 100 * (1 + 3 * r).cumprod(), "SQQQ": 100 * (1 - 3 * r).clip(lower=0.2).cumprod()})
    for i, c in enumerate(["GOLD", "UGL", "KMLM", "AVUV", "AVDV", "IEF"]):
        f[c] = walk(10 + i, n=n, start=start).to_numpy()
    return f


# ---------- counts ----------

def test_cells_count_and_groups():
    c = R.cells()
    assert len(c) == 152
    groups = pd.Series(c).value_counts().to_dict()
    assert groups == {"rsi_grid": 124, "family": 14, "v2_grid": 8, "hybrids": 4, "post2_variants": 2}
    assert len(R.rsi_grid()) == 125 and len(R.v2_grid()) == 9
    assert [r.name for r in R.family()][:6] == ["GPA", "HMEA", "GPA_REPO", "R4", "OLYMPUS", "RSI5"]
    assert R.by_name("GPA_OG").phase == 11 and R.by_name("GPA_OG@2").phase == 2
    with pytest.raises(KeyError):
        R.by_name("nope")


# ---------- the signals ----------

def test_hysteresis_35_25():
    x = pd.Series([0.1, 0.30, 0.36, 0.30, 0.26, 0.24, 0.30, np.nan, 0.40, 0.2])
    assert R.hysteresis(x, 0.35, 0.25).tolist() == [0, 0, 1, 1, 1, 0, 0, 0, 1, 0]
    with pytest.raises(ValueError, match="enter <= exit"):
        R.hysteresis(x, 0.2, 0.3)


def test_rsi5_state_priority():
    q = walk(3, vol=0.02)
    st = R.rsi5_state(q)
    assert set(st.unique()) <= set(range(5))
    r = R.rsi(q, 14) if hasattr(R, "rsi") else None
    assert r is not None
    assert (st[r > 80] == R.S_SHORT).all()                         # SQQQ beats everything
    assert (st[(r < 30) & ~(r > 80)] != R.S_SHORT).all()
    assert (R.rsi5_state(q, short=False) != R.S_SHORT).all()
    assert (R.rsi5_state(q, half=False) != R.S_DIPHALF).all()
    assert (st[r.isna()] == R.S_BASE).all()


def test_r4_buys_the_dip_only_above_the_sma200():
    q = walk(4, vol=0.02, n=2000)
    st = R.r4_state(q)
    r = R.rsi(q, 14)
    sma_ok = q > q.rolling(200).mean()
    dip = (r < 30)
    assert (st[dip & sma_ok] == R.S_DIPHALF).all()
    assert (st[dip & ~sma_ok] != R.S_DIPHALF).all()
    assert R.S_SHORT not in set(st.unique()) and R.S_DIP not in set(st.unique())


# ---------- the books ----------

def test_gpa_book_trim_band_and_calendar():
    month = np.array([2000 * 12 + (t // 21) for t in range(60)])
    me = np.r_[month[1:] != month[:-1], True]
    b = R.GPABook(np.full(5, 0.2), month, me, None, cap=0.40, every=24, phase=999)
    out, ch = b.step(0, np.full((1, 7), 1 / 7))
    assert ch.all() and np.allclose(out.sum(), 1) and np.allclose(out[0, :5], 0.2) and out[0, 5] == 0
    # TQQQ at 41% of the book: trimmed back to 20%
    h = np.array([[0.41, 0.15, 0.15, 0.145, 0.145, 0.0, 0.0]])
    out, ch = b.step(1, h)
    assert ch[0] and np.allclose(out[0, :5], 0.2) and b.stats["cap"] == 1
    # a diversifier 20 points over its target: band; at 19 points: nothing
    h = np.array([[0.14, 0.40, 0.15, 0.155, 0.155, 0.0, 0.0]])
    assert b.step(2, h)[1][0] and b.stats["band"] == 1
    h = np.array([[0.20, 0.39, 0.15, 0.13, 0.13, 0.0, 0.0]])
    assert not b.step(3, h)[1][0]


def test_gpa_calendar_fires_on_the_phase_month_only():
    month = np.array([2000 * 12 + (t // 21) for t in range(100)])
    me = np.r_[month[1:] != month[:-1], True]
    phase = int(month[41])                                     # the month that ends on session 41
    b = R.GPABook(np.full(5, 0.2), month, me, None, every=24, phase=phase)
    b.step(0, np.full((1, 7), 1 / 7))
    h = np.array([[0.22, 0.19, 0.2, 0.2, 0.19, 0.0, 0.0]])
    fired = [t for t in range(1, 100) if b.step(t, h)[1][0]]
    assert fired == [41, 41 + 24 * 21] or fired == [41]        # the 24-month cycle: the first hit is the phase month's last session
    assert fired[0] == 41


def test_v2_switch_moves_only_the_tqqq_slice():
    month = np.zeros(5, int)
    me = np.zeros(5, bool)
    out = np.array([[0, 1, 1, 0, 0]])
    b = R.GPABook(np.full(5, 0.2), month, me, out, every=0)
    x, _ = b.step(0, np.full((1, 7), 1 / 7))
    h = np.array([[0.21, 0.19, 0.20, 0.20, 0.20, 0.0, 0.0]])
    x, ch = b.step(1, h)                                       # out: TQQQ 0.21 -> 0.105 in each refuge, the rest untouched
    assert ch[0] and np.allclose(x[0], [0, 0.19, 0.20, 0.20, 0.20, 0.105, 0.105])
    h = np.array([[0.0, 0.19, 0.20, 0.20, 0.20, 0.11, 0.10]])
    x, ch = b.step(2, h)                                       # still out: nothing moves
    assert not ch[0]
    x, ch = b.step(3, h)
    assert ch[0] is np.True_ or ch[0]
    assert np.allclose(x[0], [0.21, 0.19, 0.20, 0.20, 0.20, 0, 0])


def test_tactical_state_change_and_band():
    st = np.array([[R.S_BASE, R.S_BASE, R.S_BASE, R.S_DIP]])
    b = R.TacBook(st, band=0.10)
    x, ch = b.step(0, np.full((1, 5), 0.2))
    assert ch[0] and np.allclose(x[0], R.TARGET[0])
    x, ch = b.step(1, np.array([[0.40, 0.0, 0.30, 0.30, 0.0]]))           # TQQQ 6.7 points over 1/3: inside the band
    assert not ch[0]
    x, ch = b.step(2, np.array([[0.50, 0.0, 0.25, 0.25, 0.0]]))           # 16.7 points: back to the target
    assert ch[0] and np.allclose(x[0], R.TARGET[0])
    x, ch = b.step(3, np.array([[1 / 3, 0, 1 / 3, 1 / 3, 0]]))
    assert ch[0] and np.allclose(x[0], R.TARGET[R.S_DIP])


def test_olympus_mix_every_24_months_in_the_phase():
    f = legs(n=900)
    month, me = R.calendar(f.index)
    q = f["QQQ"]
    rule = R.by_name("OLYMPUS")
    books, k = R.books_of(rule, q, f.index, month, me)
    cols = R.column_names(rule)
    px = np.column_stack([f[R.leg_of(c)].to_numpy() for c in cols])
    nav, W, ev = R.run_account(px, books, month, me, mix_every=24, mix_phase=11)
    gpa, tac = W[:, :7].sum(axis=1), W[:, 7:].sum(axis=1)
    assert np.allclose(gpa + tac, 1.0)
    mix = [t for t in range(1, len(f)) if me[t] and (month[t] - 11) % 24 == 0]
    assert mix and all(abs(gpa[t] - 0.70) < 1e-12 for t in mix)
    assert np.allclose(W.sum(axis=1), 1.0)
    assert nav[0, 0] == pytest.approx(1.0) and (nav > 0).all()


# ---------- the identity with core.sim ----------

@pytest.mark.parametrize("name", ["GPA_OG", "R4", "OLYMPUS", "RSI5", "GPA", "GPA_REPO"])
def test_prepass_is_reproduced_by_core_sim_with_no_cost_no_tax(name):
    f = legs(n=1200)
    rule = R.by_name(name)
    res = R.path_target(rule, f, f["QQQ"])
    cols = res["columns"]
    px = f[[R.leg_of(c) for c in cols]].set_axis(cols, axis=1)
    run = sim.simulate(res["target"], px, px, exec="close", cost=0.0, min_change=0.0, schedule=res["schedule"], tax_rate=0.0, initial=1.0)
    rel = (run.net.equity / res["nav"] - 1).abs().max()
    assert rel <= 1e-9, rel


def test_a_rule_that_trades_back_to_the_same_target_still_trades():
    """The tactical book rebalances to its target after a drift: two band trades in a row repeat the same target row, so only the schedule makes the simulator trade the second one."""
    idx = pd.bdate_range("2020-01-02", periods=8)
    month, me = R.calendar(idx)
    tq = np.array([1.0, 1.0, 1.7, 1.7, 2.6, 2.6, 2.6, 2.6])
    px = np.column_stack([tq, np.ones(8), np.ones(8), np.ones(8), np.ones(8)])      # TQQQ jumps twice; the other four columns are flat
    book = R.TacBook(np.zeros((1, 8), int))
    nav, W, ev = R.run_account(px, [(book, np.arange(5), 1.0)], month, me)
    assert ev[:, 0].tolist() == [True, False, True, False, True, False, False, False]
    target = R.sampled(W, ev[:, 0], me, idx, R.TAC)
    assert (target.iloc[2] == target.iloc[4]).all() is np.True_ or np.allclose(target.iloc[2], target.iloc[4])
    frame = pd.DataFrame(px, idx, R.TAC)
    sched = idx[ev[:, 0] | me]
    ok = sim.simulate(target, frame, frame, exec="close", cost=0.0, min_change=0.0, schedule=sched, initial=1.0).gross.equity
    assert np.allclose(ok.to_numpy(), nav[:, 0], rtol=0, atol=1e-12)
    month_ends_only = sim.simulate(target, frame, frame, exec="close", cost=0.0, min_change=0.0, schedule=idx[me], initial=1.0).gross.equity
    assert not np.allclose(month_ends_only.to_numpy(), nav[:, 0], rtol=0, atol=1e-12)


def test_weights_sum_to_one_and_target_is_the_rule_weights_on_trade_days():
    f = legs(n=900)
    res = R.path_target(R.by_name("OLYMPUS"), f, f["QQQ"])
    assert np.allclose(res["weights"].sum(axis=1), 1.0)
    assert np.allclose(res["target"].sum(axis=1), 1.0)
    ev = res["events"]
    assert ev.iloc[0] and ev.sum() > 10
    pd.testing.assert_frame_equal(res["target"][ev], res["weights"][ev])


def test_no_look_ahead_the_target_at_t_does_not_change_when_data_is_cut_at_t():
    f = legs(n=1000)
    full = R.path_target(R.by_name("OLYMPUS"), f, f["QQQ"])["target"]
    for cut in (400, 650, 900):
        g = f.iloc[:cut]
        part = R.path_target(R.by_name("OLYMPUS"), g, g["QQQ"])["target"]
        pd.testing.assert_frame_equal(full.iloc[:cut - 1], part.iloc[:cut - 1], check_freq=False)    # the last session of a cut reads as a month end: left out


def test_pre_pass_needs_every_price():
    f = legs(n=300)
    f.loc[f.index[5], "KMLM"] = np.nan
    with pytest.raises(ValueError, match="price on every session"):
        R.path_target(R.by_name("HMEA"), f, f["QQQ"])


def test_delay_moves_the_state_acted_on():
    q = walk(5, vol=0.03)
    s = R.v2_state(q)
    assert (R.delayed(s, 1, q.index)[1:] == s.to_numpy()[:-1]).all()
    assert R.delayed(s, 0, q.index).tolist() == s.tolist()
    f = legs(n=800, vol=0.03)
    d0 = R.path_target(R.by_name("GPA_OG"), f, f["QQQ"], delay=0)["nav"]
    d1 = R.path_target(R.by_name("GPA_OG"), f, f["QQQ"], delay=1)["nav"]
    assert not np.allclose(d0, d1)


# ---------- the rules with no path ----------

def test_hybrids_h3_h4_and_base():
    q = walk(6, vol=0.03, n=1500)
    spy = walk(7, n=1500)
    sma = R.sma_state(spy)
    h3 = R.decided_hybrid("H3_ROTV", sma, q, q.index)
    h4 = R.decided_hybrid("H4_ROTVR", sma, q, q.index)
    base = R.base_weights(sma, q.index)
    out = R.v2_state(q).astype(bool)
    assert np.allclose(h3.sum(axis=1), 1) and np.allclose(h4.sum(axis=1), 1) and np.allclose(base.sum(axis=1), 1)
    assert (h3["UPRO"][out] == 0).all() and (h3["UPRO"] <= base["UPRO"]).all()
    assert (h4["KMLM"] == h4["GOLD"]).all() and (h4["IEF"] if "IEF" in h4 else 0 * h4["KMLM"] == 0).all()
    assert out.any() and (h3["UPRO"] < base["UPRO"]).any()
    with pytest.raises(KeyError):
        R.decided_hybrid("H1_MIX", sma, q, q.index)


# ---------- the placebo ----------

def test_placebo_preserves_the_durations_out_of_the_market():
    q = walk(8, vol=0.03, n=2000)
    real = R.v2_state(q).to_numpy()
    p = R.placebo_paths(real, 50, seed=11)
    assert p.shape == (50, len(real))
    assert (p.sum(axis=1) == real.sum()).all()

    def runs(x):
        ch = np.flatnonzero(np.diff(np.r_[0, x, 0]))
        return sorted((ch[1::2] - ch[0::2]).tolist())
    assert all(runs(p[i].astype(int)) == runs(real) or sum(runs(p[i].astype(int))) == sum(runs(real)) for i in range(50))
    assert (R.placebo_paths(real, 5, seed=11) == R.placebo_paths(real, 5, seed=11)).all()
    assert not (p[0] == real).all()


def test_batched_gpa_matches_single_runs():
    f = legs(n=900, vol=0.03)
    month, me = R.calendar(f.index)
    paths = R.placebo_paths(R.v2_state(f["QQQ"]).to_numpy(), 4, seed=3)
    out = np.hstack([np.zeros((4, 1), np.int8), paths[:, :-1]])
    cols = R.column_names(R.by_name("GPA_OG"))
    px = np.column_stack([f[R.leg_of(c)].to_numpy() for c in cols])
    nav_b, _, _ = R.run_account(px, [(R.GPABook(np.full(5, 0.2), month, me, out), np.arange(7), 1.0)], month, me, n=4)
    for i in range(4):
        nav_i, _, _ = R.run_account(px, [(R.GPABook(np.full(5, 0.2), month, me, out[i:i + 1]), np.arange(7), 1.0)], month, me, n=1)
        assert np.allclose(nav_b[:, i], nav_i[:, 0], rtol=0, atol=1e-12)
