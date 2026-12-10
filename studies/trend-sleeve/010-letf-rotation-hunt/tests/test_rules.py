"""Study trend-sleeve/010: the engine and the rules on synthetic prices (offline). Every number below is worked out by hand or
checked against an independent computation (the share simulator, the library's vote, a manual loop)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import engine as E  # noqa: E402
import rules as R  # noqa: E402

from oq_tools.core import sim  # noqa: E402
from oq_tools.signals.composite import vote  # noqa: E402
from oq_tools.signals.trend import ar1, ma_signal  # noqa: E402


def walk(n, seed, drift=0.0004, vol=0.012, start=100.0, index=None):
    r = np.random.default_rng(seed).normal(drift, vol, n)
    s = start * np.cumprod(1 + r)
    return pd.Series(s, index if index is not None else pd.bdate_range("2000-01-03", periods=n))


def synthetic(n=1500):
    idx = pd.bdate_range("2000-01-03", periods=n)
    names = sorted(set(R.FUND.values()) | set(R.UNDERLYING.values()) | {"VXX", "SPYSIM", "QQQSIM", "CASHX"})
    cols = {t: walk(n, i, vol=0.002 if t == "CASHX" else 0.012 + 0.002 * (i % 5), drift=0.0001 if t == "CASHX" else 0.0004, index=idx)
            for i, t in enumerate(names)}
    frame = pd.DataFrame(cols)
    frame.loc[idx[:200], "VXX"] = np.nan                       # VXX does not exist at the start
    frame["QLDSIM"] = frame["QLDSIM"].where(np.arange(n) >= 30)  # a fund that starts later than the calendar's first day
    return frame


@pytest.fixture(scope="module")
def market():
    return R.Market(synthetic(), start=None)


# ---- the grid ---------------------------------------------------------------------------------------------

def test_the_grid_has_the_registered_counts():
    cells = R.cells()
    assert len(cells) == 366 and len({c.id for c in cells}) == 366
    assert {f: sum(c.family == f for c in cells) for f in R.FAMILIES} == {"t1": 300, "t2": 10, "t3": 36, "t4": 4, "t5": 16}
    ids = {c.id for c in cells}
    for anchor in R.META["anchors"].values():
        assert anchor["id"] in ids
    assert R.META["n_trials"] == 2 * len(cells)


def test_the_signal_source_of_each_pass():
    assert R.signal_series("QLD", "legacy") == "QLDSIM" and R.signal_series("QLD", "main") == "QQQSIM"
    assert R.signal_series("UPRO", "main") == "SPYSIM" and R.signal_series("SOXL*", "main") == "QQQSIM"
    assert R.signal_series("SOXL*", "legacy") == "QQQSIM?L=3" and R.signal_series("UGL", "main") == "GLDSIM"
    assert R.signal_series("TMF", "main") == "TLTSIM" and R.signal_series("TMF", "legacy") == "TMFSIM"
    with pytest.raises(ValueError, match="pass must be"):
        R.signal_series("QLD", "x")


# ---- the engine -------------------------------------------------------------------------------------------

def test_a_rotation_by_hand_with_delay_and_cost():
    # two funds, 8 sessions; the state flips on at row 2 and off at row 5 (decided at those closes)
    ret = np.array([[0, 0], [.01, .001], [.02, .001], [.03, .001], [-.02, .001], [.01, .001], [-.05, .001], [.02, .001]], float)
    state = np.array([0, 0, 1, 1, 1, 0, 0, 0], float)
    target = np.column_stack([state, 1 - state])
    c = 0.001
    r = E.net_returns(target, ret, 0, 8, delay=0, cost=c)
    # delay 0: held on day j = target[j - 1]; the opening purchase (all in fund B) pays 1/(1+c) on day 0
    assert r[0] == pytest.approx(1 / (1 + c) - 1, abs=1e-15)
    assert r[1] == pytest.approx(0.001, abs=1e-12)                # B held, no trade at its close
    # the close of day 2 holds fund B and the state turned on there: sell B (value 1) and buy A: v = 1 - c (1 + v)
    v = (1 - c) / (1 + c)
    assert r[2] == pytest.approx((1 + 0.001) * v - 1, abs=1e-12)
    assert r[3] == pytest.approx(0.03, abs=1e-15)               # A held on day 3, no trade at its close
    assert r[5] == pytest.approx((1 + .01) * v - 1, abs=1e-12)  # the state turns off at the close of day 5: A -> B
    assert r[6] == pytest.approx(0.001, abs=1e-15)
    # one session of delay moves every position one session later
    held = E.held_weights(target, 2, 5, 1)
    np.testing.assert_array_equal(held[1:], target[1:5])
    np.testing.assert_array_equal(E.held_weights(target, 2, 5, 0)[1:], target[2:6])


def test_the_decision_row_is_held_from_the_next_session_plus_the_delay():
    target = np.eye(4)[[0, 1, 2, 3, 0, 1]]                       # row r puts everything in asset r % 4
    for delay in (0, 1, 2):
        H = E.held_weights(target, 3, 3, delay)
        # window rows 3, 4, 5: day j (j >= 1) holds the row decided at 3 + j - 1 - delay
        for j in (1, 2):
            np.testing.assert_array_equal(H[j], target[3 + j - 1 - delay])
    with pytest.raises(ValueError, match="needs 5 sessions before"):
        E.held_weights(target, 3, 3, 5)
    with pytest.raises(ValueError, match="delay must be 0 or more"):
        E.held_weights(target, 3, 3, -1)


def test_a_basket_pays_for_its_drift():
    # 50/50 held three sessions; one rises 10% and the other falls 10% on day 1: drift (0.55, 0.45) back to (0.5, 0.5) trades 0.10
    ret = np.array([[0, 0], [.10, -.10], [0, 0]], float)
    target = np.full((3, 2), 0.5)
    c = 0.002
    r = E.net_returns(target, ret, 0, 3, delay=0, cost=c)
    assert r[0] == pytest.approx(1 / (1 + c) - 1, abs=1e-15)
    assert r[1] == pytest.approx(0.0 + (1 - 0.0) * (1 - c * 0.10) - 1, abs=1e-12)      # gross 0, then 0.10 of the book traded
    assert r[2] == pytest.approx(0.0, abs=1e-15)
    assert E.turnover_per_year(target, ret, 0, 3, delay=0) == pytest.approx(0.10 / (3 / 252))


def test_the_engine_matches_the_share_simulator():
    rng = np.random.default_rng(5)
    n = 400
    idx = pd.bdate_range("2010-01-04", periods=n)
    px = pd.DataFrame({"A": 100 * np.cumprod(1 + rng.normal(.0005, .02, n)), "B": 50 * np.cumprod(1 + rng.normal(.0002, .01, n)),
                       "C": 30 * np.cumprod(1 + rng.normal(.0003, .015, n))}, idx)
    ret = px.pct_change().fillna(0).to_numpy()
    # a 0/1 rotation between A and C ...
    state = (rng.random(n) < 0.04).cumsum() % 2
    rot = np.column_stack([state, np.zeros(n), 1 - state]).astype(float)
    # ... and a basket (60/40 A/B while the state is on, all C otherwise) rebalanced every day
    bas = np.column_stack([.6 * state, .4 * state, 1 - state]).astype(float)
    for target, tol in ((rot, 1e-6), (bas, 1e-6)):
        for cost in (0.0, 0.0005):
            w = pd.DataFrame(target, idx, px.columns)
            res = sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=idx)
            eq_sim = res.gross.equity.to_numpy() / 10_000.0
            eq = np.cumprod(1 + E.net_returns(target, ret, 0, n, delay=0, cost=cost))
            np.testing.assert_allclose(eq, eq_sim, rtol=tol if cost else 1e-12)  # with a fee the simulator sizes its buys a hair differently (~1e-8 over 400 sessions)


def test_the_engine_refuses_weights_that_do_not_sum_to_one():
    with pytest.raises(ValueError, match="sum to 1"):
        E.net_returns(np.full((4, 2), 0.4), np.zeros((4, 2)), 0, 4)
    with pytest.raises(ValueError, match="cost must be"):
        E.net_returns(np.full((4, 2), 0.5), np.zeros((4, 2)), 0, 4, cost=-1)


def test_the_metrics_by_hand():
    r = np.array([0.01, -0.02, 0.03, 0.0])
    down = np.sqrt((0.02 ** 2) / 4)
    assert E.sortino(r) == pytest.approx(r.mean() / down * np.sqrt(252))
    assert E.sortino(np.array([0.01, 0.02])) == 0.0                           # never falls
    assert E.sharpe_raw(r) == pytest.approx(r.mean() / r.std(ddof=1) * np.sqrt(252))
    rc = np.full(4, 0.001)
    assert E.sharpe_excess(r, rc) == pytest.approx(E.sharpe_raw(r - 0.001))
    assert E.sharpe_raw(np.zeros(5)) == 0.0
    assert E.max_drawdown(np.array([0.1, -0.5, 0.2])) == pytest.approx(-0.5)
    assert E.cagr(np.array([0.1, 0.1]), 2.0) == pytest.approx(0.1)
    R2 = np.column_stack([r, r * 2])
    m = E.matrix_metrics(R2, rc, 1.0)
    assert m["SORTINO"][0] == pytest.approx(E.sortino(r)) and m["MDD"][1] == pytest.approx(E.max_drawdown(r * 2))
    dates = pd.bdate_range("2020-01-01", periods=4)
    s = E.summarize(r, rc, dates)
    assert s["final"] == pytest.approx(np.prod(1 + r)) and s["S"] == pytest.approx(E.sharpe_excess(r, rc))
    assert E.curve(r, dates).iloc[-1] == pytest.approx(np.prod(1 + r))
    assert E.share_above(np.array([.01] * 4), np.array([0.0] * 4), warmup=1) == 1.0


# ---- the signals ------------------------------------------------------------------------------------------

def test_t1_is_the_plain_average_on_the_pass_signal_series(market):
    cfg = next(c for c in R.cells() if c.id == "t1_QLD_ZROZ_sma200")
    for pass_, series in (("legacy", "QLDSIM"), ("main", "QQQSIM")):
        W, cols = R.target(market, cfg, pass_)
        ref = ma_signal(market.px(series), 200).reindex(market.idx).fillna(0).to_numpy()
        np.testing.assert_array_equal(W[:, 0], ref)
        np.testing.assert_allclose(W.sum(axis=1), 1.0)
        assert cols == ["QLDSIM", "ZROZSIM"]
    assert not np.array_equal(R.target(market, cfg, "legacy")[0], R.target(market, cfg, "main")[0])


def test_the_vote_is_the_library_vote_and_waits_for_the_slowest_member(market):
    px = market.px("QQQSIM")
    members = R._members()
    got = R.vote_state(market, "QQQSIM", members, 2)
    votes = pd.DataFrame({0: ma_signal(px, 200), 1: ma_signal(px, 50), 2: (px.pct_change().rolling(21).std() * np.sqrt(252) < .40).astype(int),
                          3: (ar1(px, 29) > 0).astype(int)})
    votes.iloc[:200] = 0
    np.testing.assert_array_equal(got, vote(votes, 2).reindex(market.idx).fillna(0).to_numpy())
    assert got[:200].sum() == 0                                  # off until the SMA200 exists
    assert got[200:].sum() > 0
    k4 = R.vote_state(market, "QQQSIM", members, 4)
    assert (k4 <= got).all()                                     # a stricter vote is on less often
    with pytest.raises(ValueError, match="unknown vote member"):
        R.vote_state(market, "QQQSIM", [("zzz", 1)], 1)


def test_the_ar1_window_is_the_legacys_n_returns(market):
    # 30 returns, 29 pairs: the plain correlation of r[1:] with r[:-1] over the last 30 returns
    px = market.px("QQQSIM")
    r = px.pct_change().to_numpy()
    t = 500
    window = r[t - 29:t + 1]
    legacy = np.corrcoef(window[:-1], window[1:])[0, 1]
    assert ar1(px, 29).iloc[t] == pytest.approx(legacy)   # 29 pairs = 30 returns


def test_the_post_stated_rule_reads_only_the_last_session_of_each_month(market):
    cfg = next(c for c in R.cells() if c.id == "post_stated")
    W, _ = R.target(market, cfg, "main")
    last = R.month_ends(market.idx)
    state = W[:, 0]
    changes = np.flatnonzero(np.diff(state) != 0) + 1            # the row where the state differs from the row before
    assert len(changes) > 2 and last[changes].all()              # every change is a month-end close
    daily = R.monthly(np.arange(len(market.idx)) % 2, market.idx)  # the daily state flips every session
    assert set(np.unique(daily)) <= {0.0, 1.0} and (np.diff(daily[last.nonzero()[0][0] + 1:]) != 0).sum() < last.sum() + 1


def test_monthly_by_hand():
    idx = pd.to_datetime(["2020-01-29", "2020-01-30", "2020-01-31", "2020-02-03", "2020-02-28", "2020-02-29", "2020-03-02"])
    state = np.array([1, 0, 1, 0, 0, 1, 0], float)
    assert R.month_ends(idx).tolist() == [False, False, True, False, False, True, True]
    # read on Jan 31 (1) -> held through Feb; read on Feb 29 (1) -> held from there; Mar 2 is the last row (0)
    assert R.monthly(state, idx).tolist() == [0, 0, 1, 1, 1, 1, 0]


def test_half_off_keeps_the_bond_and_full_off_keeps_bills(market):
    by_id = {c.id: c for c in R.cells()}
    full, cols_f = R.target(market, by_id["t2a_upro55_tmf45_full_off"], "main")
    half, cols_h = R.target(market, by_id["t2a_upro55_tmf45_half_off"], "main")
    s = market.state_ma("SPYSIM", "sma", 200)
    assert cols_f == ["UPROSIM", "TMFSIM", "CASHX"] and cols_h == ["UPROSIM", "TMFSIM"]
    on, off = s == 1, s == 0
    assert on.any() and off.any()
    np.testing.assert_allclose(full[on], [[.55, .45, 0]] * on.sum())
    np.testing.assert_allclose(full[off], [[0, 0, 1]] * off.sum())
    np.testing.assert_allclose(half[off], [[0, 1]] * off.sum())      # 100% TMF, the legacy's half_off
    np.testing.assert_allclose(half[on], [[.55, .45]] * on.sum())


def test_the_vix_weight_is_zero_until_vxx_and_its_warm_up_exist(market):
    w = R.vix_weight(market, 252, 21)
    first = market.px("VXX").index[0]
    assert (w[:market.idx.get_loc(first) + 251] == 0).all()
    assert w.max() <= 1.0 and w.min() >= 0.0 and (w > 0).any()
    cfg = next(c for c in R.cells() if c.id == "t3b_vix_managed")
    W, cols = R.target(market, cfg, "main")
    np.testing.assert_allclose(W[:, 0], w)
    np.testing.assert_allclose(W.sum(axis=1), 1.0)
    assert cols == ["QLDSIM", "ZROZSIM"]


# ---- T4 ------------------------------------------------------------------------------------------------------

def test_topk_holds_the_best_scores_while_the_lock_is_on():
    scores = np.array([[3.0, 1.0, 2.0, np.nan], [-1.0, -3.0, -2.0, np.nan], [1.0, np.nan, np.nan, np.nan], [5.0, 4.0, 3.0, 2.0],
                       [2.0, 2.0, 1.0, 0.0]])
    gate = np.array([1, 1, 1, 0, 1])
    W = R.topk_target(scores, gate, 2)
    np.testing.assert_allclose(W[0], [.5, 0, .5, 0, 0])          # the two best
    np.testing.assert_allclose(W[1], [.5, 0, .5, 0, 0])          # negative scores are held when they are the best two
    np.testing.assert_allclose(W[2], [0, 0, 0, 0, 1])            # fewer than k scores: the off asset
    np.testing.assert_allclose(W[3], [0, 0, 0, 0, 1])            # the lock is off
    np.testing.assert_allclose(W[4], [.5, .5, 0, 0, 0])          # a tie goes to the asset listed first
    np.testing.assert_allclose(R.topk_target(scores, gate, 3)[0], [1 / 3, 1 / 3, 1 / 3, 0, 0])


def test_the_t4_scores_follow_the_pass(market):
    by_id = {c.id: c for c in R.cells()}
    cfg = by_id["t4c_ewmac_top2"]
    for pass_ in ("main", "legacy"):
        S = R.score_matrix(market, cfg.p["pool"], "ewmac", False, pass_)
        assert S.shape == (len(market.idx), 4)
    main = R.score_matrix(market, ["UPRO"], "ewmac", False, "main")
    legacy_scalar = R.score_matrix(market, ["UPRO"], "ewmac", False, "legacy")
    assert not np.allclose(np.nan_to_num(main), np.nan_to_num(legacy_scalar))
    gated = R.score_matrix(market, ["QLD", "SOXL*"], "clenow", True, "main")
    free = R.score_matrix(market, ["QLD", "SOXL*"], "clenow", False, "main")
    assert np.isnan(gated).sum() >= np.isnan(free).sum()
    W, cols = R.target(market, by_id["t4a_clenow_top2"], "main")
    np.testing.assert_allclose(W.sum(axis=1), 1.0)
    assert cols == ["UPROSIM", "QLDSIM", "GLDSIM?L=2", "TMFSIM", "ZROZSIM"]
    assert (W[:, :4] > 0).sum(axis=1).max() == 2


# ---- T5 ------------------------------------------------------------------------------------------------------

def test_carver_sizes_by_vol_caps_at_one_and_puts_the_rest_in_the_residual():
    T = 3
    F = np.array([[10.0, 10.0]] * T)
    V = np.full((T, 2), 0.01)
    out = R.carver_positions(F, V, sigma=0.15, idm=1.0, inertia=0.0)
    # daily target 0.15 / sqrt(252) = 0.009449; size = 0.009449 / 0.01 x 10 / 10 x 1 = 0.9449 per asset: the sum 1.89 is cut to 1
    np.testing.assert_allclose(out[0], [.5, .5, 0])
    small = R.carver_positions(np.array([[10.0, -5.0]]), np.array([[0.02, 0.02]]), sigma=0.15, idm=1.0, inertia=0.0)
    expected = 0.15 / np.sqrt(252) / 0.02
    np.testing.assert_allclose(small[0], [expected, 0.0, 1 - expected])   # a negative forecast is flat; the rest is the residual
    nan = R.carver_positions(np.array([[np.nan, 10.0]]), np.array([[0.02, 0.02]]), sigma=0.15, idm=1.0, inertia=0.0)
    assert nan[0, 0] == 0.0
    idm = R.carver_positions(np.array([[10.0]]), np.array([[0.02]]), sigma=0.15, idm=2.0, inertia=0.0)
    np.testing.assert_allclose(idm[0], [2 * expected, 1 - 2 * expected])
    with pytest.raises(ValueError, match="sigma must be positive"):
        R.carver_positions(F, V, sigma=0.0, idm=1.0, inertia=0.1)


def test_carver_inertia_keeps_a_weight_that_moved_by_less_than_ten_percent():
    V = np.full((3, 1), 0.02)
    F = np.array([[10.0], [10.5], [14.0]])
    out = R.carver_positions(F, V, sigma=0.15, idm=1.0, inertia=0.10)
    base = 0.15 / np.sqrt(252) / 0.02
    np.testing.assert_allclose(out[0], [base, 1 - base])
    np.testing.assert_allclose(out[1], out[0])                    # 5% more: held (both the asset and the residual)
    np.testing.assert_allclose(out[2], [base * 1.4, 1 - base * 1.4])  # 40% more: moved


def test_carver_with_external_weights_uses_weight_times_n():
    F = np.array([[10.0, 10.0]])
    V = np.array([[0.02, 0.02]])
    X = np.array([[0.75, 0.25]])
    out = R.carver_positions(F, V, sigma=0.15, idm=1.0, inertia=0.0, X=X)
    b = 0.15 / np.sqrt(252) / 0.02
    np.testing.assert_allclose(out[0], [b * 1.5, b * 0.5, 1 - 2 * b])
    nan = R.carver_positions(F, V, sigma=0.15, idm=1.0, inertia=0.0, X=np.array([[np.nan, np.nan]]))
    np.testing.assert_allclose(nan[0], [0, 0, 1])


def test_pool_weights_are_a_partition_after_the_minimum_history():
    rng = np.random.default_rng(1)
    Rm = rng.normal(0, 0.01, (300, 3)) * np.array([1.0, 2.0, 3.0])
    Rm[0] = np.nan
    for method in ("hrp", "erc"):
        X = R.pool_weights(Rm, method, lookback=100, min_periods=60)
        assert np.isnan(X[:60]).all() and np.isfinite(X[61:]).all()
        np.testing.assert_allclose(X[61:].sum(axis=1), 1.0, atol=1e-9)
        assert (X[61:] > 0).all()
        assert X[200, 0] > X[200, 2]                               # less volatile, more weight
    with pytest.raises(ValueError, match="method must be"):
        R.pool_weights(Rm, "x")
    flat = Rm.copy()
    flat[:, 1] = 0.0
    assert np.isnan(R.pool_weights(flat, "hrp", lookback=100, min_periods=60)).all()


def test_t5_targets_sum_to_one_and_the_hrp_variant_runs(market):
    by_id = {c.id: c for c in R.cells()}
    for cid in ("t5a_qld_sigma25", "t5c_multi4_idm20", "t5d_hrp_multi4_sigma30", "t5d_erc_multi4_sigma25"):
        W, cols = R.target(market, by_id[cid], "main")
        np.testing.assert_allclose(W.sum(axis=1), 1.0, atol=1e-9)
        assert (W >= -1e-12).all() and cols[-1] == "ZROZSIM"
    # before the slowest forecast (EWMAC 64/256) exists, everything is in the residual
    W, _ = R.target(market, by_id["t5a_qld_sigma25"], "main")
    assert (W[:250, -1] == 1.0).all() and (W[:, 0] > 0).any()


# ---- everything runs through the engine --------------------------------------------------------------------

def test_every_configuration_builds_and_returns_finite_net_returns(market):
    w = R.make_window(market, market.idx[400], market.idx[-1])
    for cfg in R.cells()[::7] + [c for c in R.cells() if c.family in ("t4", "t5") or c.sub in ("post", "t3b", "t3m")]:
        for pass_, delay, cost in (("main", 1, 0.0005), ("legacy", 0, 0.0)):
            W, cols = R.target(market, cfg, pass_)
            assert W.shape == (len(market.idx), len(cols))
            r = E.net_returns(W, market.returns_matrix(cols), w.i0, w.T, delay=delay, cost=cost)
            assert np.isfinite(r).all() and r.min() > -1


def test_window_and_cohorts(market):
    w = R.make_window(market, "2001-01-01", "2003-12-31")
    assert w.dates[0] >= pd.Timestamp("2001-01-01") and w.dates[-1] <= pd.Timestamp("2003-12-31") and w.T == len(w.dates)
    with pytest.raises(ValueError, match="holds 0 sessions"):
        R.make_window(market, "1990-01-01", "1990-02-01")
    dates = pd.bdate_range("2000-01-03", periods=2000)
    r = np.full(2000, 0.0004)
    got, held = R.cohort_cagr(r, dates, "2001-02-15")
    s = dates.searchsorted(pd.Timestamp("2001-02-15"))
    e = dates.searchsorted(pd.Timestamp("2006-02-15"), side="right") - 1
    assert got == pytest.approx((1.0004 ** (e - s)) ** (365.25 / (dates[e] - dates[s]).days) - 1) and held == pytest.approx(5.0, abs=0.02)
    short, held = R.cohort_cagr(r, dates, "2005-06-01")                   # only 2.9 years of series left: held to the end
    assert 2 < held < 3 and short == pytest.approx(1.0004 ** 261 - 1, rel=0.02)
    with pytest.raises(ValueError, match="holds less than 1.0 years"):
        R.cohort_cagr(r, dates, "2007-06-01")
    with pytest.raises(KeyError, match="not in the frame"):
        market.px("NOPE")
