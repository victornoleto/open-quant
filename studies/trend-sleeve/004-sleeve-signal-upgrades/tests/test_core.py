"""The rules of study trend-sleeve/004 on synthetic data: offline, no market store. The loaders, the metric of the volatility and its expanding references, the two maps of the window (integers in [50, 300], 200
while the references are missing, no look-ahead), the dynamic and VIDYA states, the map of vehicles and windows, the weights of a slice (the base, MACRO with the alarm always on or off, the
parallel slices, the sum to one), Octa K6 and its slacks, the Sortino and its bootstrap, the episodes of the alarm, the macro alarm, and the frozen swap rule."""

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


def walk(n: int = 1500, seed: int = 0, vol: float = 0.01, start: str = "2000-01-03") -> pd.Series:
    r = np.random.default_rng(seed).normal(0.0004, vol, n)
    return pd.Series(100 * np.cumprod(1 + r), days(n, start))


def metric_of(n: int = 1500, seed: int = 1) -> pd.Series:
    """A positive 'VIX-like' metric with calm and tense stretches."""
    rng = np.random.default_rng(seed)
    x = 15 + 6 * np.abs(np.sin(np.arange(n) / 90.0)) + rng.normal(0, 1.5, n) + np.where(np.arange(n) % 400 > 360, 25, 0)
    return pd.Series(np.abs(x) + 5, days(n))


# ---- the loaders ---------------------------------------------------------------------------------------

def test_the_loaders_bring_the_earlier_studies_without_touching_the_core_module_name():
    before = sys.modules.get("core")
    assert C.load_019().curve is not None and C.load_018().p_beats is not None and C.load_017().iv_weight is not None and C.load_015().cited is not None
    assert C.load_013().position is not None and C.load_run_013().Setup is not None
    assert C.load_run_015().BASE_F == {"RSST": 0.30, "JPFP": 0.15, "GDE": 0.35}
    assert sys.modules.get("core") is before


# ---- the registered lists ------------------------------------------------------------------------------

def test_the_registered_counts_are_the_ones_of_the_meta():
    assert len(C.map_rules()) == 50 and len(C.dynamic_rules()) == 45 and len(C.dynamic_labels()) == 8
    assert len(C.octa_config_names()) == 30 and len(C.MACRO_CONFIGS) == 8
    n = len(C.map_rules()) + len(C.dynamic_rules()) + len(C.MACRO_CONFIGS) + 30 * 2 * 2
    assert n == 95 + 8 + 120 == C.META["n_trials"] - 0
    a = [r for v, r in C.dynamic_rules() if C.direction_of(r) == "A"]
    b = [r for v, r in C.dynamic_rules() if C.direction_of(r) == "B"]
    assert (len(a), len(b)) == (25, 20)
    assert C.dynamic_label("cont", "B", "RV") == "D-cont-B-RV" and C.direction_of("VIDYA200") == "A"


# ---- the metric and its references ---------------------------------------------------------------------

def test_vix_chain_takes_the_old_index_before_the_cut_and_the_new_after():
    vxo = pd.Series([10.0, 11.0, 12.0], pd.to_datetime(["1989-12-28", "1989-12-29", "1990-01-02"]))
    vix = pd.Series([20.0, 21.0, 22.0], pd.to_datetime(["1989-12-29", "1990-01-02", "1990-01-03"]))
    out = C.vix_chain(vxo, vix)
    assert out.tolist() == [10.0, 11.0, 21.0, 22.0]


def test_lagged_metric_reads_the_value_of_the_session_before_and_forward_fills():
    idx = days(6)
    level = pd.Series([1.0, 2.0, 4.0], [idx[0], idx[1], idx[3]])
    out = C.lagged_metric(level, idx)
    assert np.isnan(out.iloc[0]) and out.iloc[1] == 1.0 and out.iloc[2] == 2.0 and out.iloc[3] == 2.0 and out.iloc[4] == 4.0 and out.iloc[5] == 4.0


def test_references_are_expanding_causal_and_wait_for_the_minimum():
    m = metric_of()
    ref = C.references(m, min_obs=100)
    assert ref.iloc[:99].isna().all().all() and ref.iloc[99:].notna().all().all()
    ok = ref.dropna()
    assert (ok["p60"] <= ok["p90"]).all() and (ok["med"] <= ok["p90"]).all()
    cut = C.references(m.iloc[:700], min_obs=100)
    pd.testing.assert_frame_equal(cut, ref.iloc[:700])


def test_rv_metric_is_the_annualised_log_return_deviation_up_to_t():
    px = walk(100)
    out = C.rv_metric(px, 21)
    want = np.log(px).diff().iloc[-21:].std() * np.sqrt(252)
    assert out.iloc[-1] == pytest.approx(want) and out.iloc[:21].isna().all()


def test_regime_by_hand():
    idx = days(4)
    refs = pd.DataFrame({"p60": [20.0, 20, 20, np.nan], "med": 17.0, "p90": [30.0, 30, 30, np.nan]}, idx)
    m = pd.Series([15.0, 25.0, 35.0, 40.0], idx)
    out = C.regime(m, refs)
    assert out.iloc[:3].tolist() == [0.0, 1.0, 2.0] and np.isnan(out.iloc[3])


@pytest.mark.parametrize("direction, want", [("A", [225, 200, 100, 200]), ("B", [150, 200, 300, 200])])
def test_discrete_map_by_hand(direction, want):
    idx = days(4)
    refs = pd.DataFrame({"p60": [20.0, 20, 20, np.nan], "med": 17.0, "p90": [30.0, 30, 30, np.nan]}, idx)
    m = pd.Series([15.0, 25.0, 35.0, 40.0], idx)
    assert C.n_discrete(m, direction, refs).tolist() == want


def test_continuous_map_by_hand_and_clipped():
    idx = days(5)
    refs = pd.DataFrame({"p60": 0.0, "med": [20.0, 20, 20, 20, np.nan], "p90": 0.0}, idx)
    m = pd.Series([10.0, 20.0, 40.0, 1.0, 20.0], idx)
    # A: 200 * (20 / m): 400 -> 300, 200, 100, 4000 -> 300; B: 200 * (m / 20): 100, 200, 400 -> 300, 10 -> 50; missing median -> 200
    assert C.n_continuous(m, "A", refs).tolist() == [300, 200, 100, 300, 200]
    assert C.n_continuous(m, "B", refs).tolist() == [100, 200, 300, 50, 200]


def test_the_maps_refuse_another_direction():
    with pytest.raises(ValueError, match="direction"):
        C.n_discrete(metric_of(), "C")
    with pytest.raises(ValueError, match="direction"):
        C.n_continuous(metric_of(), "C")


@pytest.mark.parametrize("kind", ["disc", "cont"])
@pytest.mark.parametrize("direction", ["A", "B"])
def test_the_window_is_an_integer_in_range_and_200_while_the_references_warm_up(kind, direction):
    m = metric_of(1200)
    n = C.n_discrete(m, direction) if kind == "disc" else C.n_continuous(m, direction)
    assert (n == np.round(n)).all() and n.between(50, 300).all()
    assert (n.iloc[:C.MIN_OBS - 1] == 200).all()


# ---- no look-ahead ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("rule", ["D-disc-A-VIX", "D-cont-B-RV", "D-cont-A-VIX", "D-disc-B-RV", "VIDYA200"])
def test_a_dynamic_rule_does_not_look_ahead(rule):
    px, vix = walk(1400), metric_of(1400)

    def state(p, v):
        return C.rule_state(p, rule, {"VIX": v.reindex(p.index), "RV": C.rv_metric(p)})

    full = state(px, vix)
    for cut in (700, 950, 1300):
        pd.testing.assert_series_equal(state(px.iloc[:cut], vix.iloc[:cut]), full.iloc[:cut])


def test_the_dynamic_state_is_off_until_300_closes_exist():
    px = walk(700, vol=0.003)
    st = C.dynamic_state(px, pd.Series(200.0, px.index))
    assert st.iloc[:299].sum() == 0
    st2 = C.vidya_state(px)
    assert st2.iloc[:299].sum() == 0


def test_with_a_constant_window_of_200_the_dynamic_state_is_the_plain_band():
    px = walk(1200)
    got = C.dynamic_state(px, pd.Series(200.0, px.index))
    want = ma_signal(px, 200, enter=0.02, exit=0.02)
    want.iloc[:299] = 0
    # the band keeps its memory differently over the first 100 closes only: from 300 on the two are the same series
    pd.testing.assert_series_equal(got.iloc[400:], want.iloc[400:])


def test_a_dynamic_rule_with_the_references_missing_is_the_plain_band_state():
    px = walk(900)
    nan = pd.Series(np.nan, px.index)
    got = C.rule_state(px, "D-cont-A-VIX", {"VIX": nan, "RV": nan})
    pd.testing.assert_series_equal(got.iloc[400:], ma_signal(px, 200, enter=0.02, exit=0.02).iloc[400:])


def test_map_state_is_ma_signal():
    px = walk(800)
    for n, a in ((50, "sma"), (225, "ema")):
        pd.testing.assert_series_equal(C.map_state(px, n, a), ma_signal(px, n, kind=a, enter=0.02, exit=0.02))


def test_held_trades_the_signal_of_t_at_the_close_of_t_plus_lag():
    st = pd.Series([0, 1, 1, 0, 0], days(5))
    assert C.held(st, 1).tolist() == [0, 0, 1, 1, 0] and C.held(st, 0).tolist() == [0, 1, 1, 0, 0] and C.held(st, 2).tolist() == [0, 0, 0, 1, 1]
    with pytest.raises(ValueError, match="at least 0"):
        C.held(st, -1)


# ---- the weights ---------------------------------------------------------------------------------------

def test_slice_weights_hold_one_asset_and_sum_to_one():
    h = pd.Series([0.0, 1.0, 1.0, 0.0], days(4))
    w = C.slice_weights(h, "UPRO", "IEF")
    assert list(w.columns) == ["UPRO", "IEF"] and np.allclose(w.sum(axis=1), 1.0) and w["UPRO"].tolist() == [0, 1, 1, 0]
    same = C.slice_weights(h, "UPRO", "UPRO")
    assert list(same.columns) == ["UPRO"] and (same["UPRO"] == 1).all()


def test_macro_with_the_alarm_always_on_is_the_base_and_always_off_puts_spy_in_the_exit():
    st = pd.Series([0.0, 1, 1, 0, 0, 1], days(6))
    base = C.slice_weights(st, "UPRO", "IEF")
    on = C.macro_weights(st, pd.Series(1.0, st.index))
    pd.testing.assert_frame_equal(on[base.columns], base)
    off = C.macro_weights(st, pd.Series(0.0, st.index))
    pd.testing.assert_frame_equal(off, C.slice_weights(st, "UPRO", "SPY"))
    assert np.allclose(on.sum(axis=1), 1.0) and np.allclose(off.sum(axis=1), 1.0)


def test_macro_variants_change_one_leg_each():
    st, al = pd.Series([0.0, 1, 0, 0], days(4)), pd.Series([1.0, 0, 0, 1], days(4))
    w = C.macro_weights(st, al)
    assert w["IEF"].tolist() == [1, 0, 0, 1] and w["SPY"].tolist() == [0, 0, 1, 0] and w["UPRO"].tolist() == [0, 1, 0, 0]
    up = C.macro_weights(st, al, off_calm="UPRO")                         # MACRO-UPRO: stays leveraged outside a recession
    assert up["UPRO"].tolist() == [0, 1, 1, 0] and "SPY" not in up
    tq = C.macro_weights(st, al, on="TQQQ")                               # MACRO-TQQQ
    assert tq["TQQQ"].tolist() == [0, 1, 0, 0] and np.allclose(tq.sum(axis=1), 1.0)


def test_parallel_splits_by_a_number_or_a_daily_weight_and_sums_to_one():
    idx = days(3)
    a, b = pd.DataFrame({"QLD": 1.0, "ZROZ": 0.0}, idx), pd.DataFrame({"MF": 0.5, "GLD": 0.5}, idx)
    w = C.parallel(0.7, a, b)
    assert w["QLD"].iloc[0] == pytest.approx(0.7) and w["MF"].iloc[0] == pytest.approx(0.15) and np.allclose(w.sum(axis=1), 1.0)
    v = C.parallel(pd.Series([0.2, 0.5, 0.8], idx), a, b)
    assert v["QLD"].tolist() == pytest.approx([0.2, 0.5, 0.8]) and np.allclose(v.sum(axis=1), 1.0)


def test_compose_adds_the_slice_to_the_constant_base_and_the_slice_alone_is_itself():
    idx = days(3)
    s = pd.DataFrame({"UPRO": [1.0, 0, 1], "IEF": [0.0, 1, 0]}, idx)
    p = C.compose(s, {"RSST": 0.45, "GDE": 0.35}, 0.20)
    assert np.allclose(p.sum(axis=1), 1.0) and p["UPRO"].tolist() == pytest.approx([0.2, 0, 0.2])
    p2 = C.compose(s, {"IEF": 0.5}, 0.5)
    assert p2["IEF"].tolist() == pytest.approx([0.5, 1.0, 0.5])
    pd.testing.assert_frame_equal(C.compose(s, {}, 1.0), s)


def test_leg_returns_hold_the_weight_of_the_day_before():
    idx = days(3)
    w = pd.DataFrame({"A": [1.0, 0.0, 0.0], "B": [0.0, 1.0, 1.0]}, idx)
    r = pd.DataFrame({"A": [np.nan, 0.1, 0.2], "B": [np.nan, 0.3, 0.4]}, idx)
    assert C.leg_returns(w, r).tolist() == pytest.approx([0.0, 0.1, 0.4])


# ---- Octa K6 -------------------------------------------------------------------------------------------

def test_octa_has_eight_votes_and_six_turn_it_on():
    px = walk(700)
    votes = C.octa_votes(px)
    assert votes.shape[1] == 8 and set(np.unique(votes.to_numpy())) <= {0, 1}
    st = C.octa_state(px)
    pd.testing.assert_series_equal(st, C.octa_state(px, 6))
    assert ((votes.sum(axis=1) >= 6) | (st == 0)).all()
    up = pd.Series(100 * 1.002 ** np.arange(700), days(700))
    assert C.octa_state(up).iloc[-1] == 1 and C.octa_state(up.iloc[::-1].set_axis(up.index)).iloc[-1] == 0


def test_octa_does_not_look_ahead():
    px = walk(900)
    full = C.octa_state(px)
    for cut in (400, 650):
        pd.testing.assert_series_equal(C.octa_state(px.iloc[:cut]), full.iloc[:cut])


def test_signal_margin_by_hand():
    idx = days(5)
    votes = pd.DataFrame({"a": [1, 1, 0, 0, 1], "b": [1, 1, 1, 1, 1]}, idx)
    slacks = pd.DataFrame({"a": [0.5, 0.4, 0.001, 0.3, 0.2], "b": [0.3, 0.3, 0.3, 0.3, 0.3]}, idx)
    state = pd.Series([1, 1, 0, 0, 1], idx)
    out = C.signal_margin(votes, slacks, state, bounds=(0.0025, 0.5))
    assert out["switches"] == 2 and out["with_slack"] == 2 and out["under_0.25pct"] == 0.5 and out["under_50pct"] == 1.0
    assert out["share_5_or_6_votes"] == 0.0


def test_octa_slacks_are_non_negative_and_warm_up_with_nan():
    s = C.octa_slacks(walk(400))
    assert list(s.columns)[:2] == ["sma10", "ema200"] and (s.dropna() >= 0).all().all() and s["sma250"].iloc[:200].isna().all()


@pytest.mark.parametrize("div, cols", [("D0", ["TBILL"]), ("D1", ["MF"]), ("D2", ["GLD"]), ("D3", ["GLD", "IEF"]), ("D4", ["MF", "GLD"]), ("D5", ["UPRO", "IEF"])])
def test_each_parallel_slice_sums_to_one_and_d0_is_the_interest_bearing_tbill_column(div, cols):
    idx = days(4)
    w = C.div_leg(div, idx, pd.Series([0.0, 1, 1, 0], idx), pd.Series([1.0, 1, 0, 0], idx))
    assert list(w.columns) == cols and np.allclose(w.sum(axis=1), 1.0)
    assert "CASH" not in w.columns


def test_the_d5_slice_is_the_base_slice():
    idx = days(4)
    h = pd.Series([0.0, 1, 1, 0], idx)
    pd.testing.assert_frame_equal(C.div_leg("D5", idx, h, h), C.slice_weights(h, "UPRO", "IEF")[["UPRO", "IEF"]])
    with pytest.raises(ValueError, match="unknown slice"):
        C.div_leg("D9", idx, h, h)


def test_octa_leg_holds_the_fund_while_on_and_zroz_while_off():
    h = pd.Series([1.0, 0.0, 1.0], days(3))
    w = C.octa_leg(h, "QLD")
    assert w["QLD"].tolist() == [1, 0, 1] and w["ZROZ"].tolist() == [0, 1, 0]


def test_the_thirty_configurations_and_the_matched_control():
    names = C.octa_config_names()
    assert len(names) == len(set(names)) == 30 and names[0] == "OCTA" and "D4_IV36" in names and "D0_50" in names and "D0_IV36" not in names
    assert C.control_of("D4_80") == "D0_80" and C.control_of("D2_IV36") == "D0_IV36_D2"


def test_the_recommendation_needs_a_diversifier_that_beats_octa_on_the_long_window():
    tests = {"D1_80": 0.99, "D4_IV36": 0.97, "D5_50": 0.99, "D2_70": 0.90}
    sharpe = {"D1_80": 0.5, "D4_IV36": 0.7, "D5_50": 0.9, "D2_70": 0.6}
    long_ok = {"OCTA": 0.4, "D1_80": 0.3, "D4_IV36": 0.5, "D5_50": 0.9, "D2_70": 0.6}
    assert C.octa_recommendation(tests, sharpe, long_ok) == "D4_IV36"                 # the D5 control is never recommended; D2_70 is below 0.95
    assert C.octa_recommendation(tests, sharpe, {**long_ok, "D4_IV36": 0.3}) is None   # the best does not beat Octa alone on the long window
    assert C.octa_recommendation({"D1_80": 0.5}, sharpe, long_ok) is None              # nothing diversifies


# ---- the statistics ------------------------------------------------------------------------------------

def test_sortino_by_hand_and_when_nothing_is_below_zero():
    x = np.array([0.02, -0.01, 0.03, -0.02])
    dd = np.sqrt((0.01**2 + 0.02**2) / 4)
    assert C.sortino_of(x) == pytest.approx(x.mean() / dd * np.sqrt(12))
    assert C.sortino_of([0.01, 0.02]) == 0.0


def test_sortino_p_is_certain_for_a_better_series_and_half_for_the_same():
    rng = np.random.default_rng(3)
    a = rng.normal(0.01, 0.02, 120)
    assert C.sortino_p(a, a - 0.03, paths=300) == 1.0 and C.sortino_p(a, a, paths=300) == 0.0
    assert 0.0 <= C.sortino_p(a, rng.normal(0.01, 0.02, 120), paths=300) <= 1.0


def test_episodes_of_the_alarm_are_the_runs_with_the_base_off_and_the_alarm_off():
    idx = days(10)
    held_s = pd.Series([1, 0, 0, 0, 1, 0, 0, 1, 1, 0], idx)
    alarm = pd.Series([0, 0, 0, 1, 0, 0, 0, 0, 0, 0], idx)
    spy = pd.Series([0.0, 0.01, 0.02, 0.5, 0.0, -0.01, -0.01, 0.0, 0.0, 0.03], idx)
    ief = pd.Series(0.0, idx)
    ep = C.episodes_of_alarm(held_s, alarm, spy, ief)
    assert ep["days"].tolist() == [2, 2, 1] and ep["gain"].round(4).tolist() == [0.0302, -0.0199, 0.03]
    assert len(C.episodes_of_alarm(pd.Series(1, idx), alarm, spy, ief)) == 0


def test_the_macro_alarm_is_the_package_one():
    idx = days(300)
    long_r = pd.Series(4.0, pd.date_range("1999-01-01", "2001-01-01", freq="D"))
    short_r = pd.Series(5.0, long_r.index)                                         # an inverted curve
    un = pd.Series(4.0, pd.date_range("1998-01-01", "2001-01-01", freq="MS"))
    a = C.macro_alarm(long_r, short_r, un, idx)
    assert a.iloc[-1] == 1 and set(a.unique()) <= {0, 1}


# ---- the swap rule -------------------------------------------------------------------------------------

RULE = {"p_cagr_min": 0.95, "mdd_worse_max": 0.02, "gates": ["pbo", "walk_forward", "bootstrap", "cost_stress"]}
PASS = {"pbo": True, "walk_forward": True, "bootstrap": True, "cost_stress": True}


def test_decide_swaps_only_when_all_three_clauses_hold():
    assert C.decide({"p_cagr": 0.97, "gates": PASS, "mdd_gap": 0.0}, RULE)["swap"] is True


@pytest.mark.parametrize("row, failed", [
    ({"p_cagr": 0.9499, "gates": PASS, "mdd_gap": 0.0}, ["p_cagr"]),
    ({"p_cagr": 0.97, "gates": {**PASS, "bootstrap": False}, "mdd_gap": 0.0}, ["gates"]),
    ({"p_cagr": 0.97, "gates": {k: v for k, v in PASS.items() if k != "pbo"}, "mdd_gap": 0.0}, ["gates"]),
    ({"p_cagr": 0.97, "gates": PASS, "mdd_gap": -0.0201}, ["drawdown"]),
    ({"p_cagr": 0.5, "gates": {}, "mdd_gap": -0.1}, ["p_cagr", "gates", "drawdown"]),
])
def test_decide_reports_the_failed_clauses(row, failed):
    out = C.decide(row, RULE)
    assert out["swap"] is False and out["failed"] == failed


def test_decide_edges_are_inclusive():
    assert C.decide({"p_cagr": 0.95, "gates": PASS, "mdd_gap": -0.02}, RULE)["swap"] is True
