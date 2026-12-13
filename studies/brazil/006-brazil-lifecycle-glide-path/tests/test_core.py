"""Rules of brazil/006 on synthetic data: offline, nothing read from the market database."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core as C  # noqa: E402

from oq_tools.retirement import brl_lifecycle  # noqa: E402

SP = {"SP": 1.0}
STACK = {"RSST": 0.45, "GDE": 0.55}


def days(first="1995-11-01", last="2002-12-31"):
    return pd.bdate_range(first, last)


def level(idx, daily=0.0004, seed=0, sd=0.008):
    r = np.random.default_rng(seed).normal(daily, sd, len(idx))
    return pd.Series(100 * np.cumprod(1 + r), idx)


def raw(first="1995-11-01"):
    idx = days(first)
    ima = {n: level(idx[idx >= "2001-01-01"], 0.0006, i, 0.001)
           for i, n in enumerate(["IMA-S", "IMA-B 5", "IMA-B", "IMA-B 5+"])}
    ima |= {n: level(idx[idx >= "2000-01-01"], 0.0006, 9 + i, 0.001) for i, n in enumerate(["IMA-C", "IMA-C 5", "IMA-C 5+"])}
    tickers = [v["ticker"] for k, v in C.SERIES.items() if k != "RSST"] + ["KMLMSIM", "CASHX", "IEFSIM", "INFLATION"]
    sim = {t: level(idx, seed=20 + i) for i, t in enumerate(tickers)}
    sim["RSSTSIM"] = level(idx[idx >= "1999-12-31"], seed=60)
    sim["DBMFSIM"] = level(idx[idx >= "2000-01-03"], seed=61)
    rate = pd.Series(0.05, days("1994-01-01"))
    months = pd.date_range("1994-01-01", "2002-12-01", freq="MS")
    return {"ima": ima, "sim": sim, "ptax": level(idx, 0.0002, 70, 0.005), "selic": rate, "cdi": rate * 0.999,
            "ipca": pd.Series(0.4, months), "cape": pd.Series(25.0, months)}


@pytest.fixture(scope="module")
def d():
    return C.build(raw(), "1996-01", "2002-12")


# ---- series ------------------------------------------------------------------------------------------------

def test_concat_ima_takes_each_day_once():
    a = pd.Series([1.0, 3.0], pd.to_datetime(["2004-03-31", "2023-05-19"]))
    b = pd.Series([2.0, 2.5], pd.to_datetime(["2004-04-30", "2023-05-19"]))
    out = C.concat_ima(a, b)
    assert list(out) == [1.0, 2.0, 3.0] and out.index.is_unique


def test_splice_takes_the_first_source_of_each_month_and_flags_the_rest():
    own = pd.Series([0.01, 0.02], pd.period_range("2002-02", periods=2, freq="M"))
    old = pd.Series([0.5, 0.6, 0.7], pd.period_range("2002-01", periods=3, freq="M"))
    r, proxy = C.splice([own, old])
    assert list(r) == [0.5, 0.01, 0.02] and list(proxy) == [True, False, False]


def test_mf_uses_kmlm_before_dbmf_starts():
    idx = pd.to_datetime(["1999-12-30", "1999-12-31", "2000-01-03", "2000-01-04"])
    kmlm = pd.Series([100.0, 101.0, 102.01, 103.0301], idx)
    dbmf = pd.Series([50.0, 55.0], idx[2:])
    assert list(C.mf_daily(dbmf, kmlm).round(10)) == [0.01, 0.01, 0.1]


def test_rsst_synthetic_is_the_recipe():
    idx = pd.to_datetime(["1999-12-31", "2000-01-03", "2000-01-04"])
    spy = pd.Series([100.0, 101.0, 103.02], idx)        # +1%, +2%
    kmlm = pd.Series([100.0, 102.0, 106.08], idx)       # +2%, +4%
    dbmf = pd.Series([10.0, 10.6], idx[1:])             # from 2000-01-04: +6%
    cash = pd.Series([100.0, 100.1, 100.2001], idx)     # +0.1%, +0.1%
    got = C.rsst_daily(spy, kmlm, dbmf, cash)
    assert got.to_numpy() == pytest.approx([0.01 + 0.5 * 0.02 + 0.5 * 0.02 - 0.001, 0.02 + 0.5 * 0.04 + 0.5 * 0.06 - 0.001])
    month = C.compound_months(got, fee=0.0009)
    assert month.iloc[0] == pytest.approx(np.prod(1 + got) * (1 - 0.0009) ** (1 / 12) - 1)


def test_net_of_the_missing_fee_and_the_us_withholding():
    r = pd.Series([0.10])
    assert C.rv_net(r, 0.0012, 0.024)[0] == pytest.approx(1.10 * (1 - 0.0012) ** (1 / 12) - 1 - 0.024 * 0.3 / 12)
    assert C.rv_net(r, -0.01, 0.0)[0] == pytest.approx(0.10)     # a fee already charged in full is not given back


def test_build_is_in_reais_with_proxy_flags(d):
    assert str(d.index[0]) == "1996-01" and str(d.index[-1]) == "2002-12"
    assert d["VT"].to_numpy() == pytest.approx((1 + d["VT_usd"]) * (1 + d["fx"]) - 1)
    assert d.loc["1999-12", "RSST_proxy"] and not d.loc["2000-01", "RSST_proxy"]
    assert d.loc["2000-01", "MF_proxy"] and not d.loc["2000-02", "MF_proxy"]
    assert d.loc["2001-01", "IMAB5_proxy"] and not d.loc["2001-02", "IMAB5_proxy"]     # the own index starts 2001-01
    assert not d[["cdi", "ipca", "fx", "selic_real12", "fx_real", "cape", *C.RF]].isna().any().any()


def test_build_names_the_missing_series_and_month():
    with pytest.raises(ValueError, match="no value for 1996-01"):
        C.build(raw("1996-02-01"), "1996-01", "2002-12")


# ---- the grid ----------------------------------------------------------------------------------------------

NAMES = [*C.RF, "SP", "VT", "RSST", "GDE"]


def p(**kw):
    base = dict(equity=SP, bonds_acc={"IMAB": 1.0}, bonds_ret={"IMAB": 1.0}, equity_acc=0.4, equity_ret=0.4,
                glide_years=0, rebalance="R4", acc_years=30)
    return C.canonical({**base, **kw})


def test_glide_length_is_one_plan_when_nothing_glides():
    assert len({C.signature(p(glide_years=g), NAMES) for g in (0, 5, 10)}) == 1
    assert len({C.signature(p(glide_years=g, equity_ret=0.2), NAMES) for g in (0, 5, 10)}) == 3


def test_no_equity_all_life_is_one_plan_per_fixed_income_whatever_the_mix():
    a, b = p(equity_acc=0.0, equity_ret=0.0), p(equity=STACK, equity_acc=0.0, equity_ret=0.0)
    assert C.signature(a, NAMES) == C.signature(b, NAMES)


def test_an_all_equity_retirement_parks_the_leftover_in_the_selic():
    assert p(equity_acc=1.0, equity_ret=1.0, glide_years=5)["bonds_ret"] == {"SELIC": 1.0}
    assert p(equity_ret=1.0)["bonds_ret"] == {"SELIC": 1.0}
    assert p(equity_ret=1.0, glide_years=5)["bonds_ret"] == {"IMAB": 1.0}     # the glide years hold it
    one = {C.signature(p(equity_acc=1.0, equity_ret=1.0, bonds_acc={rf: 1.0}, bonds_ret={rf: 1.0}), NAMES) for rf in C.RF}
    assert len(one) == 1


def engine_paths(n=8, H=720, k=len(NAMES), seed=3):
    rng = np.random.default_rng(seed)
    return (rng.normal(0.008, 0.04, (H, n, k)), rng.normal(0.008, 0.001, (H, n)), rng.normal(0.004, 0.002, (H, n)),
            NAMES)


def test_two_plans_with_one_signature_give_the_same_output():
    a, b = p(equity_acc=0.0, equity_ret=0.0, glide_years=0), p(equity=STACK, equity_acc=0.0, equity_ret=0.0, glide_years=10)
    R, cdi, ipca, names = engine_paths()
    x = brl_lifecycle.simulate(R, cdi, ipca, names, [a], C.PARAMS)
    y = brl_lifecycle.simulate(R, cdi, ipca, names, [b], C.PARAMS)
    assert np.array_equal(x["income_real"], y["income_real"])


def test_the_distinct_plans_of_the_registered_grid():
    """Eight one-asset mixes and one two-asset mix, the shape the screening selected. The registration counted 89,048:
    it kept apart rules that cannot act differently."""
    rvs = {f"m{i}": {f"A{i}": 1.0} for i in range(8)} | {"two": {"B": 0.45, "C": 0.55}}
    plans = C.plan_grid(rvs)
    assert len(plans) == 74_550
    assert {q["acc_years"] for q in plans} == {20, 30}


MIXED = {"SELIC": 0.5, "IMAB5": 0.5}


@pytest.mark.parametrize(("case", "distinct"), [
    (dict(equity_ret=0.0), 1),                                        # nothing left to rebalance
    (dict(equity_ret=0.0, bonds_ret=MIXED), 2),                       # R1 alone trades inside the fixed income
    (dict(equity_acc=1.0, equity_ret=1.0), 1),
    (dict(equity_acc=1.0, equity_ret=1.0, equity=STACK), 2),          # R1 alone trades inside the equity mix
    (dict(equity_ret=0.2), 4),
])
def test_rules_that_cannot_act_differently_are_one_plan(case, distinct):
    plans = [p(rebalance=rule, **case) for rule in C.CONFIGS["rules"]]
    assert len({C.signature(q, NAMES) for q in plans}) == distinct


@pytest.mark.parametrize("case", [dict(equity_ret=0.0, glide_years=10), dict(equity_ret=0.0, bonds_ret=MIXED),
                                  dict(equity_acc=1.0, equity_ret=1.0), dict(equity_acc=1.0, equity_ret=1.0, equity=STACK)])
def test_the_engine_agrees_that_the_merged_rules_are_one_plan(case):
    base = dict(equity=SP, bonds_acc={"IMAB": 1.0}, bonds_ret={"IMAB": 1.0}, equity_acc=0.4, glide_years=0,
                acc_years=30)
    raw_plans = [{**base, **case, "rebalance": rule} for rule in C.CONFIGS["rules"]]
    R, cdi, ipca, names = engine_paths()
    out = brl_lifecycle.simulate(R, cdi, ipca, names, raw_plans, C.PARAMS)["income_real"]
    out = out.reshape(-1, len(raw_plans), R.shape[1])
    for i, q in enumerate(raw_plans):
        same = next(j for j, rule in enumerate(C.CONFIGS["rules"]) if rule == C.canonical(q)["rebalance"])
        assert out[:, i] == pytest.approx(out[:, same], rel=1e-5)


def test_comparators_and_allocations():
    champ = p(equity=STACK, equity_acc=0.4, equity_ret=0.2, glide_years=5)
    rv = C.all_equity(champ, STACK)
    assert (rv["equity_acc"], rv["equity_ret"], rv["bonds_ret"], rv["rebalance"]) == (1.0, 1.0, {"SELIC": 1.0}, "R4")
    a = C.allocation(champ, SP, 0.6)
    assert (a["equity"], a["equity_acc"], a["equity_ret"], a["glide_years"], a["bonds_ret"]) == (SP, 0.6, 0.6, 0, {"IMAB": 1.0})


# ---- paths, simulation, cache ------------------------------------------------------------------------------

def test_paths_are_circular_blocks_of_the_history_with_the_seed(d):
    R, cdi, ipca, names = C.paths(d, None, 4, 1, H=240)
    assert names == [*C.RF, *C.SERIES] and R.shape == (240, 4, len(names)) and R.dtype == np.float32
    idx = C.brl_scenarios.block_indices(len(d), 240, 12, 4, 1, circular=True)
    assert np.array_equal(R[..., 0], d[C.RF[0]].to_numpy(np.float32)[idx])          # no premises: no shift
    assert not np.array_equal(R, C.paths(d, None, 4, 2, H=240)[0])
    legacy = C.paths(d, None, 4, 1, H=240, circular=False)[0]
    assert not np.array_equal(R, legacy)
    some = C.paths(d, None, 4, 1, H=240, assets=["SP", "IMAB"])
    assert some[3] == ["IMAB", "SP"] and np.array_equal(some[0][..., 1], R[..., names.index("SP")])


def test_paths_under_premises_reach_the_real_rate(d):
    R, cdi, ipca, names = C.paths(d, C.CENTRALS["C5"], 400, 1, H=240)
    real = np.mean(np.log1p(R[..., names.index("SELIC")].astype(float)) - np.log1p(ipca.astype(float))) * 12
    assert real == pytest.approx(np.log(1.05), abs=0.003)


def small():
    plans = [p(equity_acc=0.4, equity_ret=0.4), p(equity_acc=0.8, equity_ret=0.2, glide_years=5)]
    R, cdi, ipca, names = engine_paths(n=50, k=2)
    return (R.astype(np.float32), cdi.astype(np.float32), ipca.astype(np.float32), ["IMAB", "SP"]), plans


def test_float32_agrees_with_float64():
    (R, cdi, ipca, names), plans = small()
    a = brl_lifecycle.simulate(R, cdi, ipca, names, plans, C.PARAMS, dtype=np.float32)
    b = brl_lifecycle.simulate(R.astype(float), cdi.astype(float), ipca.astype(float), names, plans, C.PARAMS)
    for k in range(2):
        m1 = [np.percentile(x["income_real"].mean(0)[50 * k:50 * (k + 1)], 10) for x in (a, b)]
        assert m1[0] == pytest.approx(m1[1], rel=1e-4)


def test_run_plans_gives_the_metrics_in_the_order_of_the_plans(tmp_path):
    paths, plans = small()
    res = C.run_plans(paths, plans, workers=1, per_path=True, batch_rows=50, cache=tmp_path)
    R, cdi, ipca, names = paths
    out = brl_lifecycle.simulate(R, cdi, ipca, names, plans[1:], C.PARAMS, dtype=np.float32)
    inc = out["income_real"]
    assert res.m1[1] == pytest.approx(np.percentile(inc.mean(0), 10)) and res.m2[1] == pytest.approx(np.percentile(inc.min(0), 10))
    assert res.income_mean[1] == pytest.approx(inc.mean(0)) and res.ruin_share[1] == 0.0
    assert list(res.label) == [brl_lifecycle.label(q) for q in plans] and len(list(tmp_path.glob("*.npz"))) == 2


def test_a_cached_batch_is_read_back_and_a_half_written_one_ignored(tmp_path, monkeypatch):
    paths, plans = small()
    a = C.run_plans(paths, plans, workers=1, batch_rows=50, cache=tmp_path)
    files = sorted(tmp_path.glob("*.npz"))
    files[0].rename(files[0].with_suffix(".tmp"))           # as a crash in the middle of the write leaves it
    calls = []
    real = C.brl_lifecycle.simulate
    monkeypatch.setattr(C.brl_lifecycle, "simulate", lambda *a_, **k: calls.append(1) or real(*a_, **k))
    b = C.run_plans(paths, plans, workers=1, batch_rows=50, cache=tmp_path)
    assert len(calls) == 1 and np.array_equal(a.m1, b.m1)


def test_the_pool_gives_the_same_numbers(tmp_path):
    paths, plans = small()
    a = C.run_plans(paths, plans, workers=1, batch_rows=50)
    b = C.run_plans(paths, plans, workers=2, batch_rows=50)
    assert np.array_equal(a.m1, b.m1)


# ---- analyses ----------------------------------------------------------------------------------------------

def test_breakeven_interpolates_the_last_crossing():
    assert C.breakeven([0.02, 0.03, 0.04], [0.8, 0.9, 1.1]) == {"rate": pytest.approx(0.035), "where": "inside"}
    assert C.breakeven([0.02, 0.03], [1.0, 1.2]) == {"rate": None, "where": "below"}
    assert C.breakeven([0.02, 0.03], [1.2, 0.9]) == {"rate": None, "where": "never"}
    assert C.breakeven([0.04, 0.02, 0.03], [1.2, 1.1, 0.9])["rate"] == pytest.approx(0.0333333, abs=1e-6)


def test_region_is_within_two_seed_deviations():
    res = pd.DataFrame({"label": list("abc"), "m1": [100.0, 96.0, 95.9]})
    assert list(C.region(res, champion_m1=100.0, sd=2.0).label) == ["a", "b"]


def test_overlap_of_the_two_halves():
    a = pd.Series({"x": 3.0, "y": 2.0, "z": 1.0})
    b = pd.Series({"x": 1.0, "y": 2.0, "w": 9.0})
    assert C.top_overlap(a, b, 2) == 1 and C.top_overlap(a, a, 2) == 2


def test_historical_windows_are_every_start_in_sequence(d):
    R, cdi, ipca, names, starts = C.historical_paths(d, 24)
    assert R.shape[:2] == (24, len(d) - 23) and str(starts[0]) == "1996-01"
    assert R[5, 2, names.index("SP")] == np.float32(d["SP"].iloc[7])


def test_window_regression_of_the_advantage():
    starts = [f"2000-{m:02d}" for m in range(1, 13)]
    x = np.arange(12) / 100
    cond = pd.DataFrame({"selic_real12": x, "fx_real": 1.0 + x[::-1] ** 2, "cape": 20 + (-1.0) ** np.arange(12)}, index=starts)
    a = pd.Series(np.exp(2 * x - 0.05) * 100, starts)
    out = C.advantage(a, pd.Series(100.0, starts), cond)
    assert out["wins"] == pytest.approx(np.mean(2 * x > 0.05)) and out["r2"] == pytest.approx(1.0) and out["n"] == 12
    assert out["coef"]["selic_real12"] == pytest.approx(2.0, abs=1e-6)


# ---- verdicts ----------------------------------------------------------------------------------------------

def parts():
    rows = {k: {"values": list(v["values"]), "legacy": v["values"]} for k, v in C.BARS["h1"]["rows"].items()}
    return {"h1": rows,
            "h2": {"m1": 130.0, "sd": 1.0, "m2": 90.0, "rv_m1": 100.0, "rv_sd": 1.0, "rv_m2": 50.0},
            "h2b": {"2002-01": 1.30, "2003-10": 1.5}, "h3": {"m1": 110.0, "rv_m1": 100.0},
            "h4": {"breakeven": {"rate": 0.03, "where": "inside"}, "ratio_no_premium": 1.05},
            "h5": {"ratio": 0.99}, "h6": {"equity_acc": 0.2, "equity_ret": 0.5}, "h7": {"A": 0.9, "A 2003-10": 0.8},
            "h8": {"overlap": 10, "alpha_first": {"RSST": 0.02, "VBR": 0.02, "MTUM": 0.02},
                   "alpha_second": {"RSST": 0.0, "VBR": 0.01, "MTUM": -0.01}},
            "h9": {"first": 100.0, "twentieth": 97.1}, "h10": {"champion": 0.01, "rv": 0.05},
            "h11": {"10": {"wins": 0.5, "r2": 0.4}, "15": {"wins": 0.3, "r2": 0.6}, "20": {"wins": 0.2, "r2": 0.1}},
            "h12": {"share": 0.6}, "h13": {"passed_required": 4}}


def test_verdicts_pass_at_the_edge_of_every_bar():
    v = C.verdicts(parts())
    assert [h for h, x in v.items() if not x["pass"]] == [] and len(v) == 14


@pytest.mark.parametrize("h, change", [
    ("H1", {"h1": {"central_4555": {"values": [22.3, 27.4, 30.4, 26.7, 18.2], "legacy": [22.3, 27.4, 28.8, 26.7, 18.2]}}}),
    ("H1", {"h1": {"rate3": {"values": [12.3, 16.8, 20.6, 20.5, 18.2], "legacy": [12.3, 16.8, 19.7, 20.7, 18.2]}}}),
    ("H2", {"h2": {"m1": 130.0, "sd": 8.0, "m2": 90.0, "rv_m1": 100.0, "rv_sd": 8.0, "rv_m2": 50.0}}),
    ("H2", {"h2": {"m1": 130.0, "sd": 1.0, "m2": 49.0, "rv_m1": 100.0, "rv_sd": 1.0, "rv_m2": 50.0}}),
    ("H2b", {"h2b": {"2002-01": 1.29, "2003-10": 1.5}}), ("H3", {"h3": {"m1": 109.0, "rv_m1": 100.0}}),
    ("H4", {"h4": {"breakeven": {"rate": 0.031, "where": "inside"}, "ratio_no_premium": 1.0}}),
    ("H4", {"h4": {"breakeven": {"rate": None, "where": "never"}, "ratio_no_premium": 1.0}}),
    ("H5", {"h5": {"ratio": 1.0}}), ("H6", {"h6": {"equity_acc": 1.0, "equity_ret": 0.2}}),
    ("H6", {"h6": {"equity_acc": 0.4, "equity_ret": 0.0}}), ("H7", {"h7": {"A": 0.9, "A 2003-10": 1.0}}),
    ("H8", {"h8": {"overlap": 11, "alpha_first": {"RSST": 1, "VBR": 1, "MTUM": 1}, "alpha_second": {"RSST": 0, "VBR": 0, "MTUM": 0}}}),
    ("H8", {"h8": {"overlap": 0, "alpha_first": {"RSST": 1, "VBR": 1, "MTUM": 1}, "alpha_second": {"RSST": 0, "VBR": 2, "MTUM": 0}}}),
    ("H9", {"h9": {"first": 100.0, "twentieth": 97.0}}), ("H10", {"h10": {"champion": 0.05, "rv": 0.05}}),
    ("H11", {"h11": {"10": {"wins": 0.51, "r2": 0.9}, "15": {"wins": 0.3, "r2": 0.6}, "20": {"wins": 0.2, "r2": 0.5}}}),
    ("H11", {"h11": {"10": {"wins": 0.4, "r2": 0.39}, "15": {"wins": 0.3, "r2": 0.6}, "20": {"wins": 0.2, "r2": 0.1}}}),
    ("H12", {"h12": {"share": 0.59}}), ("H13", {"h13": {"passed_required": 5}}),
])
def test_each_bar_can_fail(h, change):
    assert C.verdicts(parts() | change)[h]["pass"] is False


def test_an_h4_that_holds_below_the_sweep_passes():
    v = C.verdicts(parts() | {"h4": {"breakeven": {"rate": None, "where": "below"}, "ratio_no_premium": 1.0}})
    assert v["H4"]["pass"]
