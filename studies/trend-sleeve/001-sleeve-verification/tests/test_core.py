"""The rules of study trend-sleeve/001 on synthetic prices: offline, no market store. The independent band, the look-ahead cuts, the alignment of the execution dates, the cost and tax identities, the
simulated series against the real ones, the return anatomy (episodes, drawdowns, attribution, crises), the difference curve of the gates, the inverse-volatility weight and the paired
Sharpe bootstrap."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

from oq_tools.signals.trend import ma_signal  # noqa: E402


def days(n: int, start: str = "2000-01-03") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def walk(n: int = 1500, seed: int = 0, drift: float = 0.0004, vol: float = 0.01) -> pd.Series:
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.cumprod(1 + rng.normal(drift, vol, n)), days(n))


# ---- H1: the independent band and the look-ahead cuts -------------------------------------------------

def test_band_loop_equals_ma_signal_on_a_random_walk():
    px = walk(2500, 1, vol=0.012)
    got, want = C.band_loop(px, 200, 0.02, 0.02), ma_signal(px, 200, enter=0.02, exit=0.02)
    assert (got == want).all() and got.sum() > 0 and (got == 0).sum() > 0 and got.index.equals(px.index)


def test_band_loop_is_off_in_the_warmup_holds_in_the_band_and_turns_off_at_the_lower_edge():
    px = pd.Series([100.0] * 4 + [110.0, 102.0, 99.0, 97.0, 100.0], days(9))       # n=4: the average of the last four closes, today included
    s = C.band_loop(px, 4, 0.02, 0.02)
    assert s.iloc[:3].tolist() == [0, 0, 0]                                           # the warm-up
    assert s.iloc[3] == 0                                                              # 100 against 100 x 1.02: not above
    assert s.iloc[4] == 1                                                              # 110 against 102.5 x 1.02 = 104.55
    assert s.iloc[5] == 1                                                              # 102 against the average 103: inside the band (100.94, 105.06), held on
    assert s.iloc[6] == 0                                                              # 99 against the average 102.75 x 0.98 = 100.7: off
    tie = pd.Series([100.0, 100.0, 120.0, 100.0], days(4))                              # n=2, no band: 120 on, then 100 against the average 110: off
    assert C.band_loop(tie, 2, 0.0, 0.0).tolist() == [0, 0, 1, 0]
    flat = pd.Series([5.0, 5.0, 5.0], days(3))                                          # a close equal to the average with no band: not above, so off
    assert C.band_loop(flat, 2, 0.0, 0.0).tolist() == [0, 0, 0]


def test_lookahead_cuts_pass_for_a_causal_signal_and_fail_for_one_that_peeks():
    px = walk(900, 2)
    causal = lambda p: ma_signal(p, 50, enter=0.02, exit=0.02)  # noqa: E731
    r = C.lookahead_cuts(px, causal, n=20, seed=0, min_len=100)
    assert r["n"] == 20 and r["passed"] == 20 and len(r["dates"]) == 20 and r["failed_dates"] == []
    peeks = lambda p: (p.shift(-1) > p).fillna(False).astype(int)  # noqa: E731    # the state at t reads the close of t+1: the cut panel loses it
    bad = C.lookahead_cuts(px, peeks, n=20, seed=0, min_len=100)
    assert bad["passed"] < 20 and len(bad["failed_dates"]) == 20 - bad["passed"]


def test_lookahead_cuts_are_reproducible_and_need_room():
    px = walk(400, 3)
    f = lambda p: ma_signal(p, 20)  # noqa: E731
    assert C.lookahead_cuts(px, f, n=5, seed=7, min_len=50)["dates"] == C.lookahead_cuts(px, f, n=5, seed=7, min_len=50)["dates"]
    with pytest.raises(ValueError, match="cannot draw"):
        C.lookahead_cuts(px, f, n=5, seed=0, min_len=398)


# ---- H2: execution dates, cost and tax -----------------------------------------------------------------

def two_asset_funds(n: int = 600, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    x = np.cumprod(1 + rng.normal(0.002, 0.01, n))
    y = np.cumprod(1 + rng.normal(0.0003, 0.003, n))
    return pd.DataFrame({"X": x, "Y": y}, days(n))


def one_switch_state(n: int, at: int) -> pd.Series:
    s = pd.Series(1, days(n))
    s.iloc[at:] = 0
    return s


@pytest.mark.parametrize("lag, first_new", [(0, 1), (1, 2), (2, 3)])
def test_alignment_says_when_the_nav_moves_to_the_new_asset(lag, first_new):
    f, st = two_asset_funds(), one_switch_state(600, 300)
    nav = C.slice_curve(st, f, "X", "Y", lag=lag, cost=0.0)
    s = int(np.flatnonzero(st.diff().fillna(0).to_numpy() != 0)[0])
    rows = C.alignment(nav.pct_change(), f.X.pct_change(), f.Y.pct_change(), s)
    assert [r["offset"] for r in rows] == [0, 1, 2, 3, 4] and all(r["residual"] < 1e-12 for r in rows)
    assert C.first_new_asset_offset(rows) == first_new
    assert rows[0]["tracks"] == "old" and rows[-1]["tracks"] == "new"


def test_alignment_flags_a_nav_that_matches_neither_asset():
    f = two_asset_funds()
    wrong = (f.X.pct_change() + f.Y.pct_change()) / 2
    rows = C.alignment(wrong, f.X.pct_change(), f.Y.pct_change(), 300)
    assert {r["tracks"] for r in rows} == {"none"} and C.first_new_asset_offset(rows) is None


def test_first_change_after_returns_the_position_of_the_first_new_state():
    st = pd.Series([0, 0, 1, 1, 0, 1], days(6))
    assert C.first_change_after(st, st.index[0]) == 2
    assert C.first_change_after(st, st.index[2]) == 4
    with pytest.raises(ValueError, match="no change"):
        C.first_change_after(st, st.index[5])


def test_switch_loss_is_the_registered_cost_times_the_traded_value():
    f, st = two_asset_funds(), one_switch_state(600, 300)
    c = 0.0005
    free = C.slice_curve(st, f, "X", "Y", lag=1, cost=0.0)
    paid = C.slice_curve(st, f, "X", "Y", lag=1, cost=c)
    day = 301                                       # the close at which the whole slice switches (signal on 300, lag 1)
    loss = C.switch_loss(paid, free, day)
    assert loss == pytest.approx(c * (1 + (1 - 2 * c)), abs=1e-12) == pytest.approx(C.expected_switch_loss(c), abs=1e-12)
    assert C.switch_loss(paid, free, day + 5) == pytest.approx(0.0, abs=1e-12)
    assert C.expected_switch_loss(0.0) == 0.0


def test_tax_case_pays_15_percent_of_the_realised_gain():
    r = C.tax_case()
    assert r["gain"] > 0 and r["tax_expected"] == pytest.approx(0.15 * r["gain"]) and abs(r["tax_paid"] - r["tax_expected"]) < 1e-9
    assert r["first_payment"].startswith("2021-01") and r["payments"] == 1


# ---- H3: the simulated series against the real ones ----------------------------------------------------

def test_track_check_correlation_and_cagr_difference_on_the_common_sessions():
    real = walk(1000, 5)
    sim = real * np.exp(np.linspace(0, 0.004, 1000))                                  # a small drift on top of the same returns
    t = C.track_check(sim, real)
    assert t["corr"] > 0.9999 and 0 < t["cagr_diff"] < 0.002 and t["n"] == 999 and t["from"] == str(real.index[1].date())
    other = walk(1000, 6)
    assert C.track_check(other, real)["corr"] < 0.5
    t2 = C.track_check(sim, real, start=str(real.index[500].date()))
    assert t2["n"] == 499 and t2["from"] == str(real.index[501].date())
    assert C.track_check(sim.iloc[:600], real.iloc[400:])["n"] == 199                 # only the overlap counts


def test_track_check_rejects_series_that_do_not_overlap():
    a, b = walk(100, 1), walk(100, 2)
    b.index = days(100, "2010-01-04")
    with pytest.raises(ValueError, match="overlap"):
        C.track_check(a, b)


# ---- the anatomy --------------------------------------------------------------------------------------

def anatomy_case():
    """Five episodes on a hand-made path: a long on, an off, a short losing on (a whipsaw), an off, a long on that ends in a deep fall."""
    idx = days(400)
    held = pd.Series(0, idx)
    held.iloc[0:150] = 1                           # long on
    held.iloc[170:200] = 1                         # 30 sessions on: a whipsaw when it loses
    held.iloc[260:400] = 1                         # long on, with the fall inside it
    r = pd.Series(0.0, idx)
    r.iloc[0:150] = 0.003
    r.iloc[170:200] = -0.004
    r.iloc[260:330] = 0.002
    r.iloc[330:360] = -0.012
    nav = (1 + r).cumprod()
    spy = (1 + r / 3).cumprod()
    upro = (1 + r * 0.9).cumprod()
    ief = pd.Series(np.exp(np.linspace(0, 0.02, 400)), idx)
    return nav, held, spy, upro, ief


def test_episodes_split_the_path_by_state_and_flag_the_whipsaw():
    nav, held, spy, upro, ief = anatomy_case()
    ep = C.episodes(nav, held, spy, upro, ief, whipsaw_days=63)
    assert ep["on"].tolist() == [1, 0, 1, 0, 1] and ep["days"].tolist() == [150, 20, 30, 60, 140]
    assert ep.loc[ep.on == 1, "whipsaw"].tolist() == [False, True, False]
    assert ep.loc[2, "ret"] < 0 and ep.loc[0, "ret"] > 0.5
    assert np.log1p(ep["ret"]).sum() == pytest.approx(np.log(nav.iloc[-1] / nav.iloc[0]), rel=1e-6)     # the episodes tile the whole path
    assert ep.loc[4, "giveback"] < -0.2 and ep.loc[0, "giveback"] == pytest.approx(0.0, abs=1e-12)
    assert (ep.loc[ep.on == 0, "missed_rebound_spy"] >= 0).all()
    assert ep.loc[0, "lev_drag"] == pytest.approx((1 + ep.loc[0, "upro"]) / (1 + 3 * ep.loc[0, "spy"]) - 1)


def test_drawdowns_without_a_switch_are_the_ones_with_no_change_of_state():
    nav, held, *_ = anatomy_case()
    dd = C.drawdowns(nav, held, dd_min=0.20)
    assert len(dd) == 1 and dd.loc[0, "depth"] < -0.20 and dd.loc[0, "switches"] == 0     # the fall at 330-360 sits inside the last on episode
    assert dd.loc[0, "loss_on"] < 0 and dd.loc[0, "loss_off"] == pytest.approx(0.0)
    assert len(C.drawdowns(nav, held, dd_min=0.9)) == 0
    shallow = C.drawdowns(nav, held, dd_min=0.05)
    assert len(shallow) >= 2 and shallow["switches"].max() >= 1                          # the whipsaw's fall has changes of state in it


def test_attribution_adds_up_to_the_gross_log_return_and_the_tax_is_the_net_minus_the_gross():
    nav, held, spy, upro, ief = anatomy_case()
    net = nav * np.exp(np.linspace(0, -0.05, len(nav)))
    ep = C.episodes(nav, held, spy, upro, ief)
    a = C.attribution(nav, net, ep, held)
    assert a["on_trend"] + a["on_whipsaw"] + a["off"] == pytest.approx(a["total_gross"], rel=1e-9)
    assert a["tax"] == pytest.approx(a["total_net"] - a["total_gross"]) and a["tax"] < 0
    assert a["n_on"] == 3 and a["n_off"] == 2 and a["n_whipsaw"] == 1 and a["time_on"] == pytest.approx(held.mean())
    assert a["on_whipsaw"] < 0 < a["on_trend"] and a["giveback_median"] <= 0


def test_crises_report_the_slice_spy_and_upro():
    nav, held, spy, upro, _ = anatomy_case()
    win = {"fall": (str(nav.index[320].date()), str(nav.index[365].date()))}
    c = C.crises(nav, held, spy, upro, win)
    row = c.set_index("crisis").loc["fall"]
    assert row["slice"] == pytest.approx(nav.iloc[365] / nav.iloc[320] - 1) and row["share_on"] == 1.0 and row["first_exit"] is None
    assert row["slice_minus_upro"] == pytest.approx(row["slice"] - row["upro"])
    short = C.crises(nav, held, spy, upro, {"short": (str(nav.index[10].date()), str(nav.index[10].date()))})
    assert len(short) == 0


def test_crises_find_the_first_exit_and_what_spy_had_lost_by_then():
    nav, held, spy, upro, _ = anatomy_case()
    c = C.crises(nav, held, spy, upro, {"w": (str(nav.index[140].date()), str(nav.index[230].date()))}).iloc[0]
    assert c["first_exit"] == str(nav.index[150].date()) and c["on_at_start"] == 1 and c["switches"] == 3
    assert c["spy_at_exit"] == pytest.approx(spy.loc[nav.index[150]] / spy.loc[nav.index[140]] - 1)


# ---- the gates: the difference curve --------------------------------------------------------------------

def test_diff_equity_of_two_equal_curves_is_flat_and_otherwise_the_log_difference():
    a = walk(300, 1)
    assert (C.diff_equity(a, a) == 1.0).all()
    b = walk(300, 2)
    d = C.diff_equity(a, b)
    assert d.iloc[0] == 1.0 and d.index.equals(a.index)
    assert np.log(d).diff().dropna().to_numpy() == pytest.approx((np.log(a).diff() - np.log(b).diff()).dropna().to_numpy())
    assert C.diff_equity(a, b, initial=10_000.0).iloc[0] == 10_000.0


def test_diff_equity_needs_the_same_sessions():
    a = walk(50, 1)
    with pytest.raises(ValueError, match="same sessions"):
        C.diff_equity(a, a.iloc[1:])


# ---- the diversifier --------------------------------------------------------------------------------------

def test_iv_weight_is_half_until_the_history_and_then_follows_the_inverse_volatility():
    idx = days(900)
    rng = np.random.default_rng(0)
    ra = pd.Series(rng.normal(0, 0.02, 900), idx)                # twice the volatility of b
    rb = pd.Series(rng.normal(0, 0.01, 900), idx)
    w = C.iv_weight(ra, rb, window=756)
    assert (w.iloc[:756] == 0.5).all()                           # the first number comes with the first month end after 756 sessions, applied from the next session
    assert w.iloc[-1] == pytest.approx(1 / 3, abs=0.04) and w.index.equals(idx) and w.between(0, 1).all()
    assert (w.diff().abs() > 0).sum() <= len(set(idx[756:].to_period("M")))   # fixed at month ends: it changes at most once a month
    assert (C.iv_weight(ra, ra, window=756) == 0.5).all()


def test_iv_weight_uses_only_data_up_to_the_session_before_the_trade():
    idx = days(900)
    rng = np.random.default_rng(1)
    ra, rb = pd.Series(rng.normal(0, 0.02, 900), idx), pd.Series(rng.normal(0, 0.01, 900), idx)
    full = C.iv_weight(ra, rb, window=300)
    cut = C.iv_weight(ra.iloc[:700], rb.iloc[:700], window=300)
    assert full.iloc[:700].equals(cut)


def test_diversifier_weights_put_the_tat_and_the_slice_in_the_registered_proportions():
    idx = days(300)
    on = pd.Series(1, idx)
    on.iloc[100:200] = 0
    gold_on = pd.Series(0, idx)
    gold_on.iloc[50:150] = 1
    for slice_id, want in (("D0", {C.TBILL: 0.2}), ("D1", {"MF": 0.2}), ("D2", {"GLD": 0.2}), ("D4", {"MF": 0.1, "GLD": 0.1})):
        w = C.diversifier_weights(on, slice_id, pd.Series(0.8, idx), gold_on)
        assert w["UPRO"].iloc[0] == pytest.approx(0.8) and w["IEF"].iloc[150] == pytest.approx(0.8)
        assert w.drop(columns=["UPRO", "IEF"]).iloc[0].to_dict() == pytest.approx(want)
        assert w.sum(axis=1).to_numpy() == pytest.approx(1.0)
    d3 = C.diversifier_weights(on, "D3", pd.Series(0.6, idx), gold_on)
    assert d3["GLD"].iloc[60] == pytest.approx(0.4) and d3["GLD"].iloc[10] == 0.0 and d3["IEF"].iloc[10] == pytest.approx(0.4)    # gold off: the 40% sits in IEF
    assert d3["IEF"].iloc[150] == pytest.approx(1.0)                                  # TAT off and gold off: all of it in IEF
    assert d3.sum(axis=1).to_numpy() == pytest.approx(1.0)
    with pytest.raises(ValueError, match="slice"):
        C.diversifier_weights(on, "D9", pd.Series(0.8, idx), gold_on)


def test_the_tbills_exit_and_the_d0_control_earn_cashx():
    import run                                                                        # the study's run.py: the exit and the control are defined there and in core

    n = 600
    px = pd.DataFrame({"SPYSIM": walk(n, 1), "UPROSIM": walk(n, 2), "UPRO": walk(n, 2), "IEFSIM": walk(n, 3), "IEF": walk(n, 3), "GLDSIM": walk(n, 4)})
    px["CASHX"] = 1.0002 ** np.arange(n)                                                # about 5% a year, no noise: a flat cash level would show at once
    A = run.make_alone(px, pd.Series(0, px.index), "t", str(px.index[0].date()))        # the state is always off: the whole slice sits in its exit
    want = A.f["CASH"].pct_change()
    eq = A.curve(run.EXITS["SLICE_CASH"], cost=0.0)
    assert eq.pct_change().iloc[2:].to_numpy() == pytest.approx(want.iloc[2:].to_numpy(), abs=1e-12)
    assert eq.iloc[-1] > eq.iloc[0] * 1.05
    w = C.diversifier_weights(pd.Series(1, A.idx), "D0", pd.Series(0.0, A.idx), pd.Series(0, A.idx))       # the TAT weight is 0: the whole portfolio is the control
    nav = run.C13.portfolio_curve(w, A.f, 0.0, freq="M")
    assert nav.pct_change().iloc[2:].to_numpy() == pytest.approx(want.iloc[2:].to_numpy(), abs=1e-12)
    assert nav.iloc[-1] > nav.iloc[0] * 1.05


def test_splice_returns_takes_the_first_series_until_the_cutover():
    idx = days(10)
    a, b = pd.Series(0.01, idx), pd.Series(0.02, idx)
    r = C.splice_returns(a, b, idx[4])
    assert r.iloc[:5].tolist() == [0.01] * 5 and r.iloc[5:].tolist() == [0.02] * 5
    b2 = b.copy()
    b2.iloc[5] = np.nan
    with pytest.raises(ValueError, match="gap"):
        C.splice_returns(a, b2, idx[4])


def test_sharpe_p_is_one_for_a_clearly_better_series_and_zero_for_equal_ones():
    rng = np.random.default_rng(0)
    idx = pd.period_range("2000-01", periods=240, freq="M")
    base = pd.Series(rng.normal(0.004, 0.03, 240), idx)
    better = base + 0.012                                   # the same noise, a higher mean: a higher Sharpe in every resample
    assert C.sharpe_p(better, base, paths=500, mean_block=12, seed=0) == 1.0
    assert C.sharpe_p(base, base, paths=500, mean_block=12, seed=0) == 0.0     # equal Sharpes never beat each other
    other = pd.Series(rng.normal(0.004, 0.03, 240), idx)
    p = C.sharpe_p(base, other, paths=1000, mean_block=12, seed=0)
    assert 0.05 < p < 0.95 and C.sharpe_p(base, other, paths=1000, mean_block=12, seed=0) == p


def test_sharpe_of_matches_the_posts_definition():
    e = pd.Series([0.02, -0.01, 0.03, 0.0]) - 0.001
    assert C.sharpe_of(e) == pytest.approx(e.mean() / e.std(ddof=1) * np.sqrt(12))
    assert C.sharpe_of(pd.Series([0.01, 0.01, 0.01])) == 0.0


def test_monthly_excess_is_the_monthly_return_less_the_cash_return():
    idx = days(120)
    nav = pd.Series(np.cumprod(np.full(120, 1.001)), idx)
    cash = pd.Series(np.cumprod(np.full(120, 1.0001)), idx)
    m = C.monthly_excess(nav, cash)
    assert (m > 0).all() and len(m) == len(set(idx.to_period("M"))) and str(m.index.dtype).startswith("period")
    first_full = m.iloc[1]
    assert first_full == pytest.approx(1.001 ** 21 - 1.0001 ** 21, rel=0.05)


def test_loaders_point_at_the_studies_that_own_the_code():
    assert C.load_013().sleeve_weights is not None
    assert C.load_015().cited is not None
    assert hasattr(C.load_run_013(), "Setup") and hasattr(C.load_run_015(), "FS")
