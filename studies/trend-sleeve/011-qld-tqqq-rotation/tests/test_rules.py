"""Rules of study trend-sleeve/011 on synthetic prices: offline, no store."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rules as R  # noqa: E402

from oq_tools.core import sim  # noqa: E402
from oq_tools.signals import composite  # noqa: E402

N = 1900


def walk(seed: int, drift=0.0004, vol=0.012, n=N, start="2000-01-03") -> pd.Series:
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(drift, vol, n))), pd.bdate_range(start, periods=n))


@pytest.fixture(scope="module")
def frame() -> pd.DataFrame:
    qqq = walk(1)
    f = pd.DataFrame({"QQQSIM": qqq, "QLDSIM": walk(2, 0.0006, 0.02), "TQQQSIM": walk(3, 0.0008, 0.03), "SPYSIM": walk(4),
                      "SSOSIM": walk(5), "UPROSIM": walk(6), "ZROZSIM": walk(7, 0.0002, 0.009), "TLTSIM": walk(8), "IEFSIM": walk(9),
                      "GLDSIM": walk(10), "KMLMSIM": walk(11)})
    f["CASHX"] = 100 * np.exp(np.arange(N) * 0.00008)
    return f


@pytest.fixture(scope="module")
def sig(frame) -> R.Signals:
    return R.Signals(frame)


# ---- the grids ---------------------------------------------------------------------------------------------------

def test_cells_counts_and_unique_ids():
    cs = R.cells()
    assert len(cs) == 78
    assert len({c.id for c in cs}) == 78
    counts = pd.Series([c.grid for c in cs]).value_counts().to_dict()
    assert counts == {"post": 13, "exit": 42, "weekly": 13, "qqq_signal": 5, "parity_scalar": 4, "ath_gate": 1}
    # the 7 rules x 7 exits = 49; the 7 cells that are the post's own rules are not repeated in the exit grid
    assert {c.p["off"] for c in cs if c.grid == "exit" and c.rule.id == "quad_k2"} == set(R.EXIT_ASSETS) - {"ZROZ"}
    assert {c.p["off"] for c in cs if c.grid == "exit" and c.rule.id == "lrs_qld"} == set(R.EXIT_ASSETS) - {"CASHX"}


# ---- the votes -----------------------------------------------------------------------------------------------------

def test_quad_votes_by_hand(sig, frame):
    p = frame["QLDSIM"]
    r = p.pct_change()
    expected = pd.DataFrame({
        "sma250": (p > p.rolling(250).mean()), "sma100": (p > p.rolling(100).mean()),
        "vol21": (r.rolling(21).std() * np.sqrt(252) < 0.40),
        # 30 returns, 29 pairs: the legacy's rolling(30).apply(corr of x[:-1], x[1:])
        "ar30": r.rolling(30).apply(lambda x: np.corrcoef(x[:-1], x[1:])[0, 1], raw=True) > 0}).astype(float)
    got = sig.votes("quad", "QLDSIM")
    ready = got.notna().all(axis=1)
    assert ready.idxmax() == p.index[249]                      # the longest warm-up: the SMA250 needs 250 prices
    np.testing.assert_array_equal(got[ready].to_numpy(), expected[ready].to_numpy())


def test_quad_state_is_the_vote_of_two(sig):
    v = sig.votes("quad", "QLDSIM")
    state, ready = sig.vote_state("quad", "QLDSIM", 2)
    manual = (v.fillna(0).sum(axis=1) >= 2) & ready
    assert (state.astype(bool) == manual).all()
    assert state[~ready].sum() == 0                            # off while a vote warms up
    pd.testing.assert_series_equal(state, (composite.vote(v.fillna(0).astype(int), 2) * ready).astype(int))


def test_octa_votes_use_the_simple_rsi(sig, frame):
    p = frame["QQQSIM"]
    d = p.diff()
    gain, loss = d.clip(lower=0).rolling(14).mean(), (-d.clip(upper=0)).rolling(14).mean()
    rsi = (100 - 100 / (1 + gain / loss.replace(0, np.nan))).fillna(50).where(gain.notna())
    got = sig.votes("octa", "QQQSIM")
    assert list(got.columns) == ["sma10", "ema200", "sma250", "ema250", "roc20", "roc60", "roc120", "rsi14"]
    ok = got["rsi14"].notna()
    np.testing.assert_array_equal(got["rsi14"][ok].to_numpy(), (rsi > 50).astype(float)[ok].to_numpy())
    roc120 = p / p.shift(120) - 1
    np.testing.assert_array_equal(got["roc120"].dropna().to_numpy(), (roc120 > 0).astype(float)[roc120.notna()].to_numpy())


def test_quint_percentile_is_the_pandas_rank(sig, frame):
    p = frame["QQQSIM"]
    vol = p.pct_change().rolling(21).std() * np.sqrt(252)
    rank = vol.rolling(1260, min_periods=252).rank(pct=True)
    got = sig.votes("quint", "QQQSIM")
    assert list(got.columns) == ["sma100_gt_sma250", "roc10", "roc120", "stochrsi14", "vol_pct"]
    ok = got["vol_pct"].notna()
    assert ok.idxmax() == rank.first_valid_index()
    np.testing.assert_array_equal(got["vol_pct"][ok].to_numpy(), (rank < 0.70).astype(float)[rank.notna()].to_numpy())


def test_votes_kind_error(sig):
    with pytest.raises(ValueError, match="votes kind"):
        sig.votes("sexta", "QQQSIM")
    with pytest.raises(KeyError, match="NOPE is not in the frame"):
        sig.px("NOPE")


def test_hot_gate_is_the_percentile_of_the_zroz_volatility(sig, frame):
    z = frame["ZROZSIM"]
    vol = z.pct_change().rolling(60).std() * np.sqrt(252)
    strict = vol.rolling(1260).apply(lambda a: (a < a[-1]).sum() / (len(a) - 1), raw=True)
    pd.testing.assert_series_equal(sig.hot(), (strict > 0.70).fillna(False).astype(int), check_names=False)


# ---- the rearm ----------------------------------------------------------------------------------------------------

def test_rearm_window_opens_only_after_t_off_sessions():
    idx = pd.bdate_range("2020-01-01", periods=30)
    state = pd.Series([1] * 3 + [0] * 5 + [1] * 4 + [0] * 2 + [1] * 16, idx)
    ready = pd.Series(True, idx)
    w = R.rearm_window(state, ready, 5, 4)            # the first turn follows 5 off sessions: window of 4; the second follows only 2
    assert w[w == 1].index.tolist() == list(idx[8:12])
    assert R.rearm_window(state, ready, 6, 4).sum() == 0
    assert R.rearm_window(state, ready, 2, 3).sum() == 3 + 3     # both turns qualify
    assert R.rearm_window(state, pd.Series(False, idx), 2, 3).sum() == 0


def test_rearm_window_ignores_the_warmup_off_run():
    # the legacy neither counts nor resets the off run on warm-up days: 8 warm-up days at state 0 are not an off run
    idx = pd.bdate_range("2020-01-01", periods=20)
    state = pd.Series([0] * 8 + [1] * 12, idx)
    ready = pd.Series([False] * 8 + [True] * 12, idx)
    assert R.rearm_window(state, ready, 3, 5).sum() == 0
    assert R.rearm_window(state, pd.Series(True, idx), 3, 5).sum() == 5   # counted as off when ready


def test_rearm_weights_scalar_and_investable():
    idx = pd.bdate_range("2020-01-01", periods=5)
    state = pd.Series([1, 1, 1, 1, 0], idx)
    up = pd.Series([0, 1, 0, 1, 0], idx)
    hot = pd.Series([0, 0, 1, 1, 1], idx)
    s = R.rearm_weights(state, up, hot, mode="scalar")
    assert s["QLD"].tolist() == pytest.approx([1.2, 0, 0.9, 0, 0])
    assert s["TQQQ"].tolist() == pytest.approx([0, 1.2, 0, 0.9, 0])
    assert s["CASHX"].tolist() == pytest.approx([0, 0, 0.25, 0.25, 1.0])      # hot: 25% of the on leg, all of the off leg
    assert s["ZROZ"].tolist() == [0, 0, 0, 0, 0]                              # an off day with hot volatility goes to CASHX
    i = R.rearm_weights(state, up, hot, mode="investable")
    assert i["QLD"].tolist() == pytest.approx([0.6, 0, 0.45, 0, 0])           # a QLD day: 60% QLD + 40% TQQQ
    assert i["TQQQ"].tolist() == pytest.approx([0.4, 1.0, 0.3, 0.75, 0])      # a window day: 100% TQQQ
    assert i.sum(axis=1).max() <= 1 + 1e-12
    assert i.sum(axis=1).tolist() == pytest.approx([1, 1, 1, 1, 1])
    calm_off = R.rearm_weights(pd.Series([0], idx[:1]), pd.Series([0], idx[:1]), pd.Series([0], idx[:1]), mode="scalar")
    assert calm_off["ZROZ"].tolist() == [1.0]
    with pytest.raises(ValueError, match="mode must be"):
        R.rearm_weights(state, up, hot, mode="max")


def test_target_rearm_and_overlay(sig):
    base = R.target(sig, R.BY_ID["rearm_t35d60"])
    over = R.target(sig, R.BY_ID["quint_overlay"])
    assert base.sum(axis=1).max() <= 1 + 1e-12
    assert (over["TQQQ"] >= base["TQQQ"] - 1e-12).all()          # the overlay only adds TQQQ days
    assert (over["TQQQ"] > base["TQQQ"] + 1e-12).any()
    scalar = R.target(sig, R.BY_ID["rearm_t35d60"], mode="scalar")
    assert scalar.sum(axis=1).max() == pytest.approx(1.2)
    # the shell state is the Quad K2 vote
    state, _ = sig.vote_state("quad", "QLDSIM", 2)
    on = (base["QLD"] + base["TQQQ"]) > 0
    assert (on == state.astype(bool)).all()


def test_target_vote_lrs_and_exit_asset(sig, frame):
    t = R.target(sig, R.BY_ID["octa_k6_tqqq"])
    assert list(t.columns) == ["TQQQ", "ZROZ"]
    assert (t.sum(axis=1) == 1).all()
    gold = R.target(sig, R.BY_ID["quad_k2"], off="GLD")
    assert list(gold.columns) == ["QLD", "GLD"]
    assert (gold["QLD"] == R.target(sig, R.BY_ID["quad_k2"])["QLD"]).all()
    lrs = R.target(sig, R.BY_ID["lrs_sso"])
    p = frame["SPYSIM"]
    expected = (p > p.rolling(200).mean()).astype(float)
    assert (lrs["SSO"] == expected).all()
    assert (lrs["CASHX"] == 1 - expected).all()
    only = R.on_off_weights(expected, "ZROZ", "ZROZ")             # the same leg on both sides is just that leg
    assert list(only.columns) == ["ZROZ"] and (only["ZROZ"] == 1).all()


def test_qqq_signal_uses_the_qqq_with_a_20_percent_cap(sig):
    q = R.target(sig, R.BY_ID["quad_k2"], qqq_signal=True)
    v20 = sig.vote_state("quad", "QQQSIM", 2, vol_cap=0.20)[0]
    assert (q["QLD"] == v20.astype(float)).all()
    v40 = sig.vote_state("quad", "QQQSIM", 2, vol_cap=0.40)[0]
    assert (v20 != v40).any()                                       # a synthetic volatility near 19% sits between the caps
    # a rule that does not read the QLD is untouched
    pd.testing.assert_frame_equal(R.target(sig, R.BY_ID["octa_k6_qld"], qqq_signal=True), R.target(sig, R.BY_ID["octa_k6_qld"]))


def test_ath_gate(sig, frame):
    t = R.ath_target(sig)
    q = frame["QQQSIM"]
    weekly = q.groupby(q.index.to_period("W")).last()
    on = weekly > 0.85 * weekly.rolling(46).max()
    last = q.groupby(q.index.to_period("W")).tail(1).index
    # decided on the last session of the week, held through the next: day t holds the state of the last session before t's week ends
    friday = t.loc[last, "QLD"].to_numpy()
    np.testing.assert_array_equal(friday[on.notna().to_numpy()], on.dropna().astype(float).to_numpy()[: len(friday[on.notna().to_numpy()])])
    assert (t["QLD"].iloc[:200] == 0).all()                         # 46 complete weeks are needed first
    assert (t.sum(axis=1) == 1).all()


def test_weekly_holds_the_last_session_of_the_week():
    idx = pd.bdate_range("2021-01-04", periods=15)                  # three Monday-to-Friday weeks
    W = pd.DataFrame({"A": np.arange(15) % 2, "B": 1 - np.arange(15) % 2}, index=idx).astype(float)
    wk = R.weekly(W)
    assert (wk.iloc[:4] == W.iloc[4]).all().all()                   # held from the Friday of week 1 (back-filled before it)
    assert (wk.iloc[5:9] == W.iloc[4]).all().all()                  # week 2 trades on the target of Friday 1
    assert (wk.iloc[4] == W.iloc[4]).all()
    assert (wk.iloc[9] == W.iloc[9]).all()
    assert (wk.iloc[10:14] == W.iloc[9]).all().all()
    moved = wk.diff().abs().sum(axis=1) > 0
    assert moved[moved].index.tolist() == [idx[9], idx[14]]          # the target changes only on the last session of a week


# ---- the engine ------------------------------------------------------------------------------------------------------

def tiny(n=60, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2022-01-03", periods=n)
    closes = pd.DataFrame({"QLDSIM": 100 * np.exp(np.cumsum(rng.normal(0.001, 0.02, n))),
                           "ZROZSIM": 100 * np.exp(np.cumsum(rng.normal(0.0002, 0.008, n)))}, idx)
    state = pd.Series((np.arange(n) // 7) % 2, idx)
    W = pd.DataFrame({"QLD": state.astype(float), "ZROZ": 1.0 - state})
    return closes, W, idx


LEG = {"QLD": "QLDSIM", "ZROZ": "ZROZSIM"}


def test_e2_is_e0_with_the_target_shifted_one_session():
    closes, W, idx = tiny()
    e2 = R.run_sim(W, closes, "E2", 0.0, idx[0], idx[-1], legs=LEG).gross.equity
    by_hand = sim.simulate(W.rename(columns=LEG).shift(1).bfill(), closes, closes, start=idx[0], end=idx[-1], exec="close", cost=0.0,
                           rebalance="on_change", min_change=1e-9).gross.equity
    pd.testing.assert_series_equal(e2, by_hand)
    e0 = R.run_sim(W, closes, "E0", 0.0, idx[0], idx[-1], legs=LEG).gross.equity
    assert not np.allclose(e0.to_numpy(), e2.to_numpy())
    d2 = R.run_sim(W, closes, "D2", 0.0, idx[0], idx[-1], legs=LEG).gross.equity
    shifted = sim.simulate(W.rename(columns=LEG).shift(2).bfill(), closes, closes, start=idx[0], end=idx[-1], exec="close", cost=0.0,
                           rebalance="on_change", min_change=1e-9).gross.equity
    pd.testing.assert_series_equal(d2, shifted)


def test_e1_trades_at_the_open_of_the_next_session():
    closes, W, idx = tiny()
    prev_close = closes.shift(1).fillna(closes.iloc[0])
    e1 = R.run_sim(W, closes, "E1", 0.0, idx[0], idx[-1], legs=LEG, opens=prev_close).gross.equity
    e0 = R.run_sim(W, closes, "E0", 0.0, idx[0], idx[-1], legs=LEG).gross.equity
    pd.testing.assert_series_equal(e1, e0)                         # an open equal to the previous close is the same trade as the close
    opens = closes * 1.01
    e1b = R.run_sim(W, closes, "E1", 0.0, idx[0], idx[-1], legs=LEG, opens=opens).gross.equity
    assert not np.allclose(e1b.to_numpy(), e0.to_numpy())


def test_run_sim_cost_and_errors():
    closes, W, idx = tiny()
    free = R.run_sim(W, closes, "E2", 0.0, idx[0], idx[-1], legs=LEG).gross.equity
    paid = R.run_sim(W, closes, "E2", 0.0005, idx[0], idx[-1], legs=LEG).gross.equity
    assert paid.iloc[-1] < free.iloc[-1]
    with pytest.raises(ValueError, match="mode must be one of"):
        R.run_sim(W, closes, "E9", 0.0, idx[0], idx[-1], legs=LEG)
    # a target that sums to 1 + float dust still runs
    W2 = pd.DataFrame({"QLD": 0.75 * 0.6, "TQQQ": 0.75 * 0.4}, index=idx)
    W2["ZROZ"] = 1 - W2.sum(axis=1) + 2e-16
    R.run_sim(W2, closes.assign(TQQQSIM=closes["QLDSIM"]), "E0", 0.0, idx[0], idx[-1], legs=LEG | {"TQQQ": "TQQQSIM"})


def test_parity_returns_is_the_manual_formula_with_the_scalar():
    closes, W, idx = tiny()
    Ws = pd.DataFrame({"QLD": 1.2 * W["QLD"], "ZROZ": W["ZROZ"]})
    rets = closes.pct_change().rename(columns={"QLDSIM": "QLD", "ZROZSIM": "ZROZ"})
    got = R.parity_returns(Ws, rets, idx[1], idx[-1])
    manual = 1.2 * W["QLD"].shift(1) * rets["QLD"] + W["ZROZ"].shift(1) * rets["ZROZ"]
    pd.testing.assert_series_equal(got, manual.loc[idx[1]:].fillna(0.0), check_names=False)
    assert got.index[0] == idx[1]
    bad = rets.copy()
    bad.iloc[5, 0] = np.nan
    with pytest.raises(ValueError, match="no return inside the window"):
        R.parity_returns(Ws.assign(QLD=1.0), bad, idx[1], idx[-1])


def test_the_sim_matches_the_post_formula_without_cost_on_a_binary_rule():
    # E0 in the sim with the weights decided at t earning the return of t+1 is the post's "state of t-1 earns the return of t"
    closes, W, idx = tiny(n=80, seed=3)
    rets = closes.pct_change().rename(columns={"QLDSIM": "QLD", "ZROZSIM": "ZROZ"})
    post = (1 + R.parity_returns(W, rets, idx[1], idx[-1])).cumprod()
    e0 = R.run_sim(W, closes, "E0", 0.0, idx[0], idx[-1], legs=LEG).gross.equity
    # the sim holds the day-0 target from the first close, so compare from the second target on
    np.testing.assert_allclose((e0 / e0.iloc[0]).iloc[1:].to_numpy(), post.to_numpy(), rtol=1e-9)


def test_trades_per_year():
    idx = pd.bdate_range("2020-01-01", periods=2 * 261)
    W = pd.DataFrame({"A": ([1.0] * 100 + [0.0] * 100) * 2 + [1.0] * (len(idx) - 400)}, index=idx)
    years = (idx[-1] - idx[0]).days / 365.25
    assert R.trades_per_year(W) == pytest.approx(4 / years)       # the target moves on sessions 100, 200, 300 and 400
    assert R.trades_per_year(W.assign(A=1.0)) == 0


# ---- the metrics ------------------------------------------------------------------------------------------------------

def test_perf_by_hand():
    idx = pd.bdate_range("2020-01-01", periods=4)
    r = pd.Series([0.10, -0.05, 0.02, -0.01], idx)
    m = R.perf(r)
    final = 1.1 * 0.95 * 1.02 * 0.99
    assert m["final"] == pytest.approx(final)
    assert m["cagr_n252"] == pytest.approx(final ** (252 / 4) - 1)
    assert m["cagr"] == pytest.approx(final ** (365.25 / (idx[-1] - idx[0]).days) - 1)
    assert m["mdd"] == pytest.approx(-0.05)
    assert m["sharpe_raw"] == pytest.approx(r.mean() / r.std() * np.sqrt(252))
    assert m["sortino"] == pytest.approx(r.mean() * 252 / (np.std([-0.05, -0.01], ddof=1) * np.sqrt(252)))
    cash = pd.Series(0.001, idx)
    ex = r - 0.001
    assert R.perf(r, cash)["sharpe"] == pytest.approx(ex.mean() / ex.std() * np.sqrt(252))
    assert np.isnan(R.perf(pd.Series([0.01, 0.01, 0.01], idx[:3]))["sortino"])          # fewer than two losing days
    assert np.isnan(R.perf(pd.Series([0.01, 0.01, 0.01], idx[:3]), pd.Series(0.01, idx[:3]))["sharpe"])


def test_longest_underwater():
    idx = pd.bdate_range("2020-01-01", periods=8)
    eq = pd.Series([1, 1.1, 1.0, 0.9, 1.1, 1.0, 1.05, 1.0], idx)
    assert R.longest_underwater(eq) == (idx[3] - idx[2]).days == 3  # days 2 to 3 span a weekend: longer than days 5 to 7 (2 days)
    assert R.longest_underwater(pd.Series([1.0, 1.1, 1.2], idx[:3])) == 0
    # a spell between two highs: 1.1 on day 1, back above on day 4 -> from day 2 to day 3 are under water
    assert R.longest_underwater(eq.iloc[:5]) == (idx[3] - idx[2]).days


def test_spearman_and_sim_returns():
    assert R.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert R.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert R.spearman([1, 2, np.nan, 4], [1, 2, 3, 4]) == pytest.approx(1.0)
    closes, W, idx = tiny()
    run = R.run_sim(W, closes, "E0", 0.0, idx[0], idx[-1], legs=LEG).gross
    r = R.sim_returns(run)
    assert len(r) == len(idx) - 1 and r.index[0] == idx[1]
