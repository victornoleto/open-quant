"""The rules of study static-leverage/003 (fund series and splices, the SPMO proxy, the premium haircuts, the count of trials) on synthetic
prices: offline, no market store."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

META = yaml.safe_load((STUDY / "meta.yaml").read_text())
N = 900
DAYS = pd.bdate_range("1999-12-31", periods=N)
LAUNCH = {"RSST": 500, "GDE": 400, "ZROZ": 200, "AVUV": 300, "SPMO": 250, "UPRO": 150, "SSO": 100, "TMF": 120}
SIM = {"GDE": "GDESIM", "ZROZ": "ZROZSIM", "AVUV": "VBRSIM", "UPRO": "UPROSIM", "SSO": "SSOSIM", "TMF": "TMFSIM", "RSST": "RSSTSIM"}


def walk(seed: int, n: int = N, drift: float = 0.0004, scale: float = 0.008, start: int = 0) -> pd.Series:
    r = np.random.default_rng(seed).normal(drift, scale, n)
    return pd.Series(100 * np.cumprod(1 + r), DAYS[start:start + n])


def frame() -> pd.DataFrame:
    """A market-store-like frame: every simulated series from day 0, each real fund from its launch day, and the daily MOM factor."""
    names = ["SPYSIM", "DBMFSIM", "KMLMSIM", "GLDSIM", "TLTSIM", "RSSTSIM", "GDESIM", "ZROZSIM", "ZROZSIM?L=2", "VBRSIM", "UPROSIM", "SSOSIM", "TMFSIM"]
    cols = {c: walk(i) for i, c in enumerate(names)}
    cols["CASHX"] = pd.Series(np.cumprod(np.full(N, 1.0001)), DAYS)
    for i, (fund, launch) in enumerate(LAUNCH.items()):
        cols[fund] = walk(50 + i, N - launch, start=launch)
    return pd.DataFrame(cols)


def mom() -> pd.Series:
    return pd.Series(np.random.default_rng(99).normal(0.0002, 0.006, N), DAYS)


# ---- registered names ------------------------------------------------------------------------------

def test_weights_sum_to_one_over_known_funds_and_match_the_registered_text():
    assert set(C.NAMES) == set(META["strategies"])
    for name, w in C.WEIGHTS.items():
        assert sum(w.values()) == pytest.approx(1.0), name
        assert set(w) <= set(C.FUNDS), name
        if name == "SPY":
            continue
        parsed = {fund: float(pct.strip(" %")) / 100 for part in META["strategies"][name].split("/") for fund, pct in [part.split()]} \
            if "/" in META["strategies"][name] else {fund: float(pct.strip(" %")) / 100 for fund, pct in [META["strategies"][name].split()]}
        assert parsed == pytest.approx(C.WEIGHTS[name], abs=1e-9), name


def test_the_grids_are_the_registered_ones():
    assert C.GRIDS["mixes_10626"] == ("RSST", "GDE", "ZROZ", "AVUV", "SPMO")
    assert set(C.UNION_OVER) == {"RSST", "GDE", "ZROZ", "AVUV", "SPMO", "UPRO", "SSO"}


# ---- the count of trials ---------------------------------------------------------------------------

def test_the_honest_count_of_trials():
    n = C.n_trials()
    assert n["union"] == 10626 + 53130 + 10626 - 3 * 1771 + 231 == 69300
    assert (n["total"], n["family"]) == (70246, 70252)
    assert n["total"] == META["n_trials"] and n["family"] == META["n_trials_family"]
    assert C.n_trials(rules=0)["total"] == 69300 + 4 + 4


# ---- the SPMO proxy --------------------------------------------------------------------------------

def test_fit_spmo_recovers_an_exact_relation_and_the_proxy_applies_it():
    spy, x = walk(0), mom()
    r_spmo = spy.pct_change() + 0.0001 + 0.5 * x
    spmo = (1 + r_spmo.fillna(0)).cumprod()
    fit = C.fit_spmo(spy, spmo, x, "2000-01-04", "2003-01-01")
    assert fit["alpha_day"] == pytest.approx(0.0001) and fit["beta"] == pytest.approx(0.5)
    assert fit["r2"] == pytest.approx(1.0) and fit["alpha_per_year"] == pytest.approx(0.0252)
    assert fit["tracking_error_monthly"] == pytest.approx(0.0, abs=1e-9) and fit["corr_monthly"] == pytest.approx(1.0)
    got = C.spmo_before(spy, x, fit["alpha_day"], fit["beta"])
    np.testing.assert_allclose(got.iloc[1:], r_spmo.iloc[1:])
    assert np.isnan(got.iloc[0])
    flat = C.spmo_before(spy, x, 0.0, 0.5)
    np.testing.assert_allclose(flat.iloc[1:], spy.pct_change().iloc[1:] + 0.5 * x.iloc[1:])


# ---- the fund series -------------------------------------------------------------------------------

def test_build_funds_columns_base_and_splices():
    px, x = frame(), mom()
    er_pre = {"UPRO": 0.91}
    fit = {"alpha_day": 0.0001, "beta": 0.4}
    f = C.build_funds(px, x, er_pre, spmo_fit=fit)
    assert tuple(f.columns) == C.FUNDS and (f.iloc[0] == 1.0).all() and f.index[0] == DAYS[0]
    r = f.pct_change()
    for fund, launch in LAUNCH.items():                        # a real fund's own returns after its launch day
        np.testing.assert_allclose(r[fund].iloc[launch + 1:], px[fund].dropna().pct_change().iloc[1:].to_numpy(), rtol=1e-9)
    np.testing.assert_allclose(r["UPRO"].iloc[1:100], (px["UPROSIM"].pct_change() - 0.0091 / 252).iloc[1:100].to_numpy(), rtol=1e-9)   # pays its ER
    np.testing.assert_allclose(r["GDE"].iloc[1:100], px["GDESIM"].pct_change().iloc[1:100].to_numpy(), rtol=1e-9)                      # simulated: no extra ER
    np.testing.assert_allclose(r["SPMO"].iloc[1:100], (px["SPYSIM"].pct_change() + 0.0001 + 0.4 * x).iloc[1:100].to_numpy(), rtol=1e-9)
    np.testing.assert_allclose(r["RSST"].iloc[1:100], px["RSSTSIM"].pct_change().iloc[1:100].to_numpy(), rtol=1e-9)
    np.testing.assert_allclose(r["ZROZ2X"].iloc[1:], px["ZROZSIM?L=2"].pct_change().iloc[1:].to_numpy(), rtol=1e-9)
    np.testing.assert_allclose(r["TBILL"].iloc[1:], px["CASHX"].pct_change().iloc[1:].to_numpy(), rtol=1e-9)
    assert (C.build_funds(px, x, er_pre, spmo_fit=fit, spmo_alpha=False)["SPMO"] != f["SPMO"]).any()


def test_er_rules_follow_the_rule_of_study_005():
    px = frame()
    px["UPRO"] = px["UPROSIM"].iloc[LAUNCH["UPRO"]:]            # identical to its simulation: pays the ER before launch
    rules = C.er_rules(px)
    assert set(rules) == set(C.PAIRS)
    assert rules["UPRO"]["identical"] and rules["UPRO"]["deducted"] == C.ER["UPRO"]
    assert rules["GDE"]["deducted"] == 0


# ---- the premiums ----------------------------------------------------------------------------------

def test_solve_drag_hits_the_target_growth():
    r = np.random.default_rng(0).normal(0.0004, 0.01, 2000)
    for target in (0.5, 1.0, float(np.prod(1 + r)), 5.0):
        d = C.solve_drag(r, target)
        assert np.prod(1 + r - d) == pytest.approx(target, rel=1e-9)
    assert C.solve_drag(r, float(np.prod(1 + r))) == pytest.approx(0.0, abs=1e-12)


def test_drag_for_blends_the_leg_and_its_baseline():
    rng = np.random.default_rng(1)
    leg, base = rng.normal(0.0006, 0.01, 1500), rng.normal(0.0001, 0.001, 1500)
    g, b = np.prod(1 + leg), np.prod(1 + base)
    assert C.drag_for(leg, base, 1.0) == 0.0
    assert np.prod(1 + leg - C.drag_for(leg, base, 0.0)) == pytest.approx(b, rel=1e-9)
    assert np.prod(1 + leg - C.drag_for(leg, base, 0.5)) == pytest.approx(np.sqrt(g * b), rel=1e-9)


def haircut_inputs():
    px, x = frame(), mom()
    f = C.build_funds(px, x, {"UPRO": 0.91}, spmo_fit={"alpha_day": 0.0001, "beta": 0.4})
    aux = px[["GLDSIM", "TLTSIM", "CASHX"]].loc[f.index]
    return f, aux / aux.iloc[0]


def test_haircut_full_premium_changes_nothing_and_zero_premium_hits_the_baselines():
    f, aux = haircut_inputs()
    cpi = 0.026
    same, d = C.haircut(f, aux, 1.0, cpi)
    pd.testing.assert_frame_equal(same, f, check_freq=False)
    assert set(d.values()) == {0.0}
    h, d = C.haircut(f, aux, 0.0, cpi)
    r, rh, a = f.pct_change().iloc[1:], h.pct_change().iloc[1:], aux.pct_change().iloc[1:]
    cash = np.prod(1 + a["CASHX"])
    assert np.prod(1 + rh["RSST"] - rh["SPY"] + a["CASHX"]) == pytest.approx(cash, rel=1e-9)        # the trend premium is gone
    assert np.prod(1 + rh["ZROZ"]) == pytest.approx(cash, rel=1e-9)
    assert np.prod(1 + rh["AVUV"]) == pytest.approx(np.prod(1 + rh["SPY"]), rel=1e-9)
    assert np.prod(1 + rh["SPMO"]) == pytest.approx(np.prod(1 + rh["SPY"]), rel=1e-9)
    gold = a["GLDSIM"] - d["gold"]
    assert np.prod(1 + gold) == pytest.approx((1 + cpi) ** (len(a) / 252), rel=1e-9)
    # leverage-aware rebuilds, and the funds that do not change
    np.testing.assert_allclose(rh["GDE"], r["GDE"] - 0.9 * d["gold"])
    np.testing.assert_allclose(rh["ZROZ2X"], r["ZROZ2X"] - 2 * d["zroz"])
    np.testing.assert_allclose(rh["TMF"], r["TMF"] - 3 * d["tlt"])
    for fund in ("SPY", "UPRO", "SSO", "TBILL"):
        np.testing.assert_allclose(rh[fund], r[fund])


def test_haircut_half_premium_is_the_geometric_blend_of_the_full_and_the_zero_one():
    f, aux = haircut_inputs()
    half, _ = C.haircut(f, aux, 0.5, 0.026)
    r, rh, a = f.pct_change().iloc[1:], half.pct_change().iloc[1:], aux.pct_change().iloc[1:]
    assert np.prod(1 + rh["ZROZ"]) == pytest.approx(np.sqrt(np.prod(1 + r["ZROZ"]) * np.prod(1 + a["CASHX"])), rel=1e-9)
    assert np.prod(1 + rh["AVUV"]) == pytest.approx(np.sqrt(np.prod(1 + r["AVUV"]) * np.prod(1 + r["SPY"])), rel=1e-9)
    assert np.prod(1 + rh["RSST"] - rh["SPY"] + a["CASHX"]) == pytest.approx(np.sqrt(np.prod(1 + r["RSST"] - r["SPY"] + a["CASHX"]) * np.prod(1 + a["CASHX"])), rel=1e-9)
