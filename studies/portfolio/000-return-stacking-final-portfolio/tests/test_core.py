"""The rules of study portfolio/000 on synthetic prices: offline, no market store. The verdict of the one bar at its edges, the JPFP proxy and its splice, the RSIT
and SWAP twins, the stress constructions, the hunt's filters, the correlation interval, the deflated information ratio and the reader of cited numbers."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402


def days(n: int, start: str = "2000-01-03") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def noise(n: int, seed: int = 0, drift: float = 0.0004, vol: float = 0.01) -> pd.Series:
    return pd.Series(np.random.default_rng(seed).normal(drift, vol, n), days(n))


# ---- the one bar -----------------------------------------------------------------------------------

def test_holds_at_the_edges_of_the_bar():
    assert C.verdict(0.80, -0.40, -0.40) == "holds"             # P exactly 0.80
    assert C.verdict(0.79, -0.40, -0.40) == "tie"
    assert C.verdict(0.90, -0.42, -0.40) == "holds"             # deeper by exactly 2 points is allowed
    assert C.verdict(0.90, -0.4201, -0.40) == "tie"             # deeper by more than 2 points is not


def test_undoes_at_the_edges_of_the_bar():
    assert C.verdict(0.20, -0.45, -0.40) == "undoes"            # P exactly 0.20, C deeper
    assert C.verdict(0.21, -0.45, -0.40) == "tie"
    assert C.verdict(0.10, -0.381, -0.40) == "undoes"           # shallower by 1.9 points is not shallower by 2
    assert C.verdict(0.10, -0.38, -0.40) == "tie"               # shallower by exactly 2 points: not undone
    assert C.verdict(0.10, -0.379, -0.40) == "tie"


def test_the_brake_holds_when_it_cuts_the_drawdown_or_the_switches():
    assert C.verdict(0.30, -0.38, -0.40, "brake") == "holds"    # 2 points shallower, P >= 0.20
    assert C.verdict(0.19, -0.38, -0.40, "brake") == "tie"      # P below the floor: the brake does not save it
    assert C.verdict(0.19, -0.381, -0.40, "brake") == "undoes"
    assert C.verdict(0.30, -0.40, -0.40, "brake") == "tie"
    assert C.verdict(0.30, -0.40, -0.40, "brake", switch_ratio=0.5) == "holds"
    assert C.verdict(0.30, -0.40, -0.40, "brake", switch_ratio=0.51) == "tie"
    assert C.verdict(0.30, -0.38, -0.40, "growth") == "tie"     # a growth decision gets no brake credit


def test_an_unknown_kind_is_refused():
    with pytest.raises(ValueError, match="growth' or 'brake"):
        C.verdict(0.5, -0.4, -0.4, "other")


# ---- the fund series -------------------------------------------------------------------------------

def test_the_jpfp_proxy_is_spy_plus_the_trend_program_less_cash_and_the_fee():
    spy, cash = noise(5, 1), pd.Series(0.0001, days(5))
    mf = noise(5, 2)
    mf.iloc[0] = np.nan
    fallback = pd.Series(0.01, days(5))
    r = C.jpfp_proxy(spy, mf, cash, fallback, 0.59)
    assert r.iloc[0] == 0.01                                    # no manager return on the first day: RSST's
    assert r.iloc[2] == pytest.approx(spy.iloc[2] + mf.iloc[2] - 0.0001 - 0.0059 / 252)


def test_the_real_fund_is_spliced_on_by_returns_not_by_level():
    idx = days(10)
    proxy = pd.Series(0.01, idx)
    real = pd.Series([50.0, 51.0, 51.0, 52.02], idx[6:])         # real level 50: only its returns count
    lv = C.splice_real(real, proxy)
    assert lv.iloc[0] == 1.0 and lv.index[0] == idx[0]
    assert lv.loc[idx[6]] == pytest.approx(1.01 ** 6)            # the proxy's returns up to the launch day included
    assert lv.iloc[-1] == pytest.approx(1.01 ** 6 * (51 / 50 * 1 * 52.02 / 51))
    assert len(lv) == 10


def test_rsit_and_the_trend_leg_and_the_swap():
    vx, rs, spy, cash = noise(50, 1), noise(50, 2), noise(50, 3), pd.Series(0.0001, days(50))
    assert C.rsit_returns(vx, rs, spy).equals(vx + rs - spy)
    leg = C.trend_leg(rs, spy, cash)
    assert leg.equals(rs - spy + cash)
    sw = C.swap_returns(spy, leg)
    pd.testing.assert_series_equal(sw, 0.5 * spy + 0.5 * leg)
    pd.testing.assert_series_equal(sw, 0.5 * rs + 0.5 * cash)   # half of the fund and half of the cash: no stacking left
    pd.testing.assert_series_equal(C.swap_returns(spy, leg, share=1.0), spy)


def test_levels_start_at_one_with_the_first_return_as_the_base_day():
    r = pd.Series([0.5, 0.1, 0.1], days(3))
    lv = C.levels(r)
    assert lv.iloc[0] == 1.0 and lv.iloc[-1] == pytest.approx(1.21)
    assert r.iloc[0] == 0.5                                      # the input is left alone


# ---- the stress constructions ------------------------------------------------------------------------

def test_a_retargeted_drift_keeps_the_noise_and_hits_the_drift():
    r = noise(5000, 4, drift=0.0005)
    out = C.retarget_drift(r, -0.05)
    assert np.log1p(out).sum() * 252 / len(out) == pytest.approx(-0.05, abs=1e-9)
    assert np.corrcoef(r, out)[0, 1] > 0.999 and out.std() == pytest.approx(r.std(), rel=0.01)


def test_the_real_drift_over_the_cpi():
    assert C.real_drift_log(-0.091, 0.025) == pytest.approx(np.log(0.909 * 1.025))
    assert C.real_drift_log(0.0, 0.0) == 0.0


def test_the_gde_with_another_gold_leg():
    gde, gold, new = noise(20, 1), noise(20, 2), noise(20, 3)
    out = C.rebuilt_gde(gde, gold, new)
    assert out.equals(gde + 0.9 * (new - gold))
    assert C.rebuilt_gde(gde, gold, gold).equals(gde)


def test_the_co_fall_days_follow_the_21_session_return_of_spy():
    r = pd.Series(0.0, days(60))
    r.iloc[30] = -0.12                                           # one bad day inside the window
    d = C.co_fall_days(r, 21, -0.10)
    assert not d.iloc[:30].any() and d.iloc[30] and d.iloc[50] and not d.iloc[51]
    leg = pd.Series(0.002, days(60))
    out = C.co_fall(leg, r, d, 0.3)
    assert out.iloc[30] == pytest.approx(-0.036) and out.iloc[0] == 0.002 and out.iloc[40] == 0.0
    assert C.co_fall(leg, r, pd.Series(False, days(60)), 0.3).equals(leg)


def test_levered_spy_costs_the_cash_rate_on_the_borrowed_part():
    spy, cash = pd.Series([0.01, -0.02], days(2)), pd.Series([0.0002, 0.0002], days(2))
    out = C.levered_spy(spy, cash, 1.5)
    assert out.iloc[0] == pytest.approx(0.015 - 0.5 * 0.0002)
    assert C.levered_spy(spy, cash, 1.0).equals(spy)


# ---- the hunt's filters ------------------------------------------------------------------------------

def test_the_asymmetric_state_leaves_at_once_and_returns_after_k_closes():
    n = 60
    px = pd.Series(np.r_[np.full(30, 100.0), np.full(10, 110.0), np.full(5, 90.0), np.full(15, 110.0)], days(n))
    s = C.asym_state(px, 10, 0.02, 3)
    assert s.iloc[:9].eq(0).all()                                # warm-up: off
    assert s.iloc[40] == 1 or s.iloc[39] == 1                    # on after the closes above the band
    dn = int(np.argmax(px.to_numpy() == 90.0))
    assert s.iloc[dn] == 0                                       # off on the first close below the band
    back = [i for i in range(dn + 1, n) if s.iloc[i] == 1]
    ups = px.rolling(10).mean() * 1.02
    first_up = next(i for i in range(dn + 1, n) if px.iloc[i] > ups.iloc[i])
    assert back and back[0] == first_up + 2                      # the third close in a row above the band


def test_the_vol_filter_and_the_vol_scale():
    px = pd.Series(100 * np.cumprod(1 + np.r_[np.zeros(30), np.tile([0.05, -0.05], 15)]), days(60))
    state = pd.Series(1, days(60))
    f = C.vol_filter(state, px, 21, 0.25)
    assert f.iloc[:21].eq(0).all()                               # no volatility yet: off
    assert f.iloc[25] == 1 and f.iloc[-1] == 0                   # calm first, then wild
    sc = C.vol_scale(px, 21, 0.60)
    assert sc.iloc[0] == 0.0 and sc.iloc[25] == 1.0 and 0 < sc.iloc[-1] < 1


def test_the_gold_state_is_the_band_signal():
    px = pd.Series(np.r_[np.linspace(100, 120, 60), np.linspace(120, 90, 60)], days(120))
    s = C.gold_state(px, 20, 0.02)
    assert s.iloc[:19].eq(0).all() and s.iloc[50] == 1 and s.iloc[-1] == 0


def test_move_when_off_sends_the_weight_to_the_named_assets():
    state = pd.Series([1, 1, 0, 0, 1], days(5))
    w = pd.DataFrame({"GDE": 0.35, "UPRO": 0.2}, days(5))
    out = C.move_when_off(w, state, "GDE", {"SPY": 0.9, "TBILL": 0.1})
    assert out["GDE"].tolist() == pytest.approx([0.0, 0.35, 0.35, 0.0, 0.0])   # held[0] is 0 (nothing before the first day)
    assert out["SPY"].tolist() == pytest.approx([0.315, 0.0, 0.0, 0.315, 0.315])
    assert out[["GDE", "SPY", "TBILL"]].sum(axis=1).tolist() == pytest.approx([0.35] * 5)
    assert out["UPRO"].equals(w["UPRO"])


def test_scaled_weights():
    assert C.scaled({"A": 0.3, "B": 0.5}, 0.5) == {"A": 0.15, "B": 0.25}


# ---- the correlation interval and the deflated information ratio ------------------------------------

def test_fisher_interval_contains_the_estimate_and_widens_with_fewer_points():
    lo, hi = C.fisher_ci(0.44, 21)
    assert lo < 0.44 < hi and lo == pytest.approx(0.0, abs=0.06)  # the post's weekly 0.44 over 21 weeks has a 95% interval near 0.01 to 0.73
    assert hi == pytest.approx(0.73, abs=0.03)
    lo2, hi2 = C.fisher_ci(0.44, 200)
    assert hi2 - lo2 < hi - lo
    with pytest.raises(ValueError, match="more than 3"):
        C.fisher_ci(0.5, 3)


def test_corr_ci_weekly_and_daily():
    a = noise(300, 1)
    b = 0.5 * a + noise(300, 2, 0.0)
    d = C.corr_ci(a, b, weekly=False)
    w = C.corr_ci(a, b, weekly=True)
    assert d["n"] == 300 and w["n"] < 70 and d["low"] < d["corr"] < d["high"]
    assert w["corr"] > 0.5


def test_ir_and_its_t_statistic():
    a = noise(2520, 7, drift=0.0004, vol=0.005)
    s = C.ir_stats(a)
    assert s["years"] == pytest.approx(10.0) and s["t"] == pytest.approx(s["ir"] * np.sqrt(10))
    assert s["ir"] == pytest.approx(a.mean() / a.std() * np.sqrt(252))


def test_the_largest_n_that_keeps_the_edge_significant():
    strong = noise(5000, 8, drift=0.0006, vol=0.006)
    n = C.max_trials_significant(strong)
    assert n >= 10
    from oq_tools.validation.sharpe import dsr
    assert dsr(strong, n)["p_value"] < 0.05 <= dsr(strong, n + 1)["p_value"] or n == 10**12
    weak = noise(300, 9, drift=-0.0002)
    assert C.max_trials_significant(weak) == 0


# ---- the readers ----------------------------------------------------------------------------------------

def test_cited_reads_a_key_and_names_its_source(monkeypatch, tmp_path):
    (tmp_path / "s" / "results").mkdir(parents=True)
    (tmp_path / "s" / "results" / "summary.json").write_text(json.dumps({"a": {"SMA200 +-2%": {"x": 0.5}}, "b": [1]}))
    monkeypatch.setattr(C, "STUDIES", tmp_path)
    got = C.cited("s", "a.SMA200 +-2%.x")
    assert got == {"source": "studies/s/results/summary.json#a.SMA200 +-2%.x", "value": 0.5}
    with pytest.raises(KeyError, match="found: \\['SMA200 \\+-2%'\\]"):
        C.cited("s", "a.gone")
    with pytest.raises(KeyError, match="stopped after b"):
        C.cited("s", "b.x")
    with pytest.raises(FileNotFoundError, match="run study nope first"):
        C.cited("nope", "a")


def test_cited_reads_the_real_keys_the_registration_names():
    for item in C.META["cited"].values():
        for key in item["keys"].values():
            assert "value" in C.cited(item["study"], key)


def test_study_013_loads_without_taking_the_name_core():
    r13 = C.load_run_013()
    assert sys.modules["core"].__file__ == C.__file__            # this study's core is still the one called "core"
    assert hasattr(r13, "Setup") and hasattr(r13, "cagr_bootstrap")
    assert str(STUDY.parents[1] / "return-stacking/004-return-stacking-part2" / "src") not in sys.path
    assert C.load_013().sleeve_weights is r13.C.sleeve_weights


def test_the_registered_bar_and_the_trial_count():
    assert C.BAR["holds"] == {"p_min": 0.80, "drawdown_deeper_max": 0.02}
    assert C.BAR["undoes"] == {"p_max": 0.20, "drawdown_not_shallower_by": 0.02}
    assert C.BAR["brake"]["p_min"] == 0.20 and C.BAR["brake"]["switches_ratio_max"] == 0.5
    assert C.META["n_trials"] == 25 and len(C.META["hunt"]) - 1 == 13
