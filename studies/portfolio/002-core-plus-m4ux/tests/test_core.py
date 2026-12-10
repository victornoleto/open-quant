"""Rules of study portfolio/002, offline: synthetic prices, hand-computed accounts, the verdicts at their bars' edges."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

B = C.BARS


def frames(n=520, core_growth=0.001, sleeve_growth=0.0, start="2020-01-01"):
    """Closes (sleeve, QQQ, SPY, GDE, RSST) and opens on business days; the core grows `core_growth` a day, the sleeve `sleeve_growth`."""
    idx = pd.bdate_range(start, periods=n)
    t = np.arange(n)
    px = {k: 100 * (1 + sleeve_growth) ** t for k in C.SLEEVE}
    cl = pd.DataFrame(px, idx).assign(QQQ=100.0, SPY=100.0)
    funds = pd.DataFrame({"GDE": 100 * (1 + core_growth) ** t, "RSST": 100 * (1 + core_growth) ** t, "NTSX": 1.0}, idx)
    return cl, cl[C.SLEEVE].copy(), funds, pd.DataFrame({"TQQQ": 1.0}, idx)


# ---- the 18 configurations ---------------------------------------------------------------------------

def test_the_eighteen_configurations_are_the_registered_ones_once_each():
    cfgs = C.configs()
    keys = [c.key for c in cfgs]
    assert len(cfgs) == C.META["n_trials"] == 18 and len(set(keys)) == 18
    assert [c.family for c in cfgs].count("S") == 11 and [c.family for c in cfgs].count("R") == 7
    assert keys[:3] == ["S|0.0", "S|0.1", "S|0.2"] and keys.count(C.BASE) == 1
    assert [k for k in keys if k.startswith("R|")] == ["R|fixed+never", "R|shortfall+never", "R|fixed+annual", "R|shortfall+annual", "R|fixed+band5",
                                                         "R|shortfall+band10", "R|shortfall+band5+core5"]


def test_each_configuration_changes_only_account_arguments_and_the_base_is_the_registered_account():
    for c in C.configs():
        assert set(c.args) <= set(C._KW), c.key
    base = {k: C.ACCOUNT[k] for k in C._KW}
    assert (base["target"], base["transfer"], base["band"], base["contrib_mode"], base["core_band"], base["tax_rate"]) == (0.30, "band", 0.05, "shortfall", None, 0.15)
    assert dict(C.configs()[3].kwargs) == {"target": 0.3}                              # S|0.3 changes nothing but the share
    rule = {c.key: c.args for c in C.configs() if c.family == "R"}
    assert rule["R|shortfall+band5+core5"] == {"target": 0.3, "contrib_mode": "shortfall", "transfer": "band", "band": 0.05, "core_band": 0.05}
    assert rule["R|fixed+never"] == {"target": 0.3, "contrib_mode": "fixed", "transfer": "never"}


# ---- the account's prices ----------------------------------------------------------------------------

def test_account_prices_put_the_core_on_the_panel_and_trade_it_at_the_close():
    cl, op, funds, _ = frames(30)
    op = op * 1.01
    o, c = C.account_prices(cl, op, funds)
    assert list(c.columns) == [*C.SLEEVE, "QQQ", "SPY", "GDE", "RSST"] and list(o.columns) == [*C.SLEEVE, "QQQ", "SPY", "GDE", "RSST"]
    assert (o["GDE"] == c["GDE"]).all() and (o["QQQ"] == c["QQQ"]).all() and np.allclose(o["TQQQ"], c["TQQQ"] * 1.01)
    assert "NTSX" not in c.columns


def test_a_missing_core_close_in_the_window_raises_with_the_date():
    cl, op, funds, _ = frames(30)
    funds.iloc[10, 0] = np.nan
    _, c = C.account_prices(cl, op, funds)
    with pytest.raises(ValueError, match=r"GDE has no close on 2020-01-15"):
        C.check_core(c, c.index[0], c.index[-1])
    C.check_core(c, c.index[11], c.index[-1])                                          # a window that starts after the hole is fine


# ---- the metrics of a run ----------------------------------------------------------------------------

def test_stats_of_a_hand_computed_account():
    cl, op, funds, W = frames(520, core_growth=0.001)
    prices = C.account_prices(cl, op, funds)
    res = C.run_account(prices, W, cl.index[0], target=0.3, transfer="band", band=0.5, contrib=0.0, cost=0.0, tax_rate=0.0)
    rf = pd.Series(0.0, cl.index)
    s = C.stats(res, rf)
    n = len(cl) - 1
    final = 3000 + 7000 * 1.001 ** n                                                   # the sleeve is flat, the core grows 0.1% a day, nothing moves between them
    assert s["final"] == pytest.approx(final, rel=1e-9)
    assert s["cagr"] == pytest.approx((final / 10_000) ** (252 / n) - 1, rel=1e-9)
    assert s["irr"] == pytest.approx((final / 10_000) ** (365 / (cl.index[-1] - cl.index[0]).days) - 1, rel=1e-3)
    assert s["max_dd"] == 0.0 and s["transfers_year"] == 0 and s["tax_total"] == 0 and s["irr_gross"] == s["irr"] and s["tax_drag"] == 0
    assert s["share_max"] == pytest.approx(3000 / (3000 + 7000 * 1.001 ** 21), rel=1e-9)
    assert s["share_min"] == pytest.approx(3000 / (3000 + 7000 * 1.001 ** n), rel=1e-9)
    assert s["contributed"] == 10_000 and s["years"] == pytest.approx(n / 252)


def test_the_sharpe_is_in_excess_of_the_t_bill_and_the_drawdown_is_the_units():
    cl, op, funds, W = frames(300, core_growth=0.0)
    funds.iloc[100:110, :2] *= 0.99 ** np.arange(1, 11)[:, None]                       # ten days of -1%: the core alone falls
    funds.iloc[110:, :2] = funds.iloc[109, :2].to_numpy()
    res = C.run_account(C.account_prices(cl, op, funds), W, cl.index[0], target=0.0, contrib=0.0, cost=0.0, tax_rate=0.0)
    s0 = C.stats(res, pd.Series(0.0, cl.index))
    assert s0["max_dd"] == pytest.approx(0.99 ** 10 - 1, rel=1e-9)
    s1 = C.stats(res, pd.Series(0.0004, cl.index))
    assert s1["sharpe"] < s0["sharpe"]


def test_worst_year_counts_full_years_only():
    idx = pd.bdate_range("2020-01-01", "2023-06-30")
    r = pd.Series(0.0, idx)
    r[r.index.year == 2021] = -0.001                                                   # ~ -23% in 2021
    r[r.index.year == 2022] = 0.0005
    unit = (1 + r).cumprod()
    assert C.worst_year(unit) == pytest.approx((1 - 0.001) ** (idx.year == 2021).sum() - 1, rel=1e-9)
    short = unit.loc["2022-06-01":]
    assert np.isnan(C.worst_year(short.iloc[:150]))                                    # no year has 200 sessions


def test_crash_returns_read_the_curve_inside_each_window_and_say_nan_outside_the_run():
    idx = pd.bdate_range("2019-06-03", "2021-01-01")
    unit = pd.Series(np.linspace(1, 2, len(idx)), idx)
    out = C.crash_returns(unit)
    a, b = C.CRASHES["covid"]
    assert out["covid"] == pytest.approx(unit.loc[:b].iloc[-1] / unit.loc[a:].iloc[0] - 1, rel=1e-9) and np.isnan(out["1990"]) and np.isnan(out["2025"])


def test_rolling_windows_start_in_january_and_end_before_the_same_date_ten_years_later():
    idx = pd.bdate_range("1987-12-28", "2026-11-06")
    w = C.rolling_windows(idx)
    assert len(w) == 29 and w[0][0] == pd.Timestamp("1988-01-01") and w[-1][0] == pd.Timestamp("2016-01-01")
    assert w[0][1] == pd.Timestamp("1997-12-31") and all(b < a + pd.DateOffset(years=10) <= b + pd.Timedelta(days=7) for a, b in w)


# ---- the acceptance bootstrap and the Monte Carlo -----------------------------------------------------

def test_improves_at_its_edges():
    assert bool(C.improves(0.021, 0.0)) and not bool(C.improves(0.02, 0.0)) and not bool(C.improves(0.03, -0.001))
    assert bool(C.improves(0.0, 0.011)) and not bool(C.improves(0.0, 0.01)) and not bool(C.improves(-0.001, 0.05))


def test_paired_bootstrap_is_zero_against_itself_and_one_for_a_clear_improvement():
    rng = np.random.default_rng(1)
    idx = pd.bdate_range("2020-01-01", periods=400)
    ref = pd.Series(rng.normal(0.0004, 0.01, len(idx)), idx)
    rf = pd.Series(0.0, idx)
    ix = C.load_c001().boot_indices(len(idx), 200, 20, 0)
    assert C.paired(ref, ref, rf, ix)["p_improves"] == 0.0
    better = ref * 0.4 + 0.0008                                                       # calmer and richer on the same days
    assert C.paired(better, ref, rf, ix)["p_improves"] > 0.95
    with pytest.raises(ValueError, match="sessions in common"):
        C.paired(better.iloc[:-5], ref, rf, ix)


def test_edge_shifts_are_none_half_and_all_of_the_mean_daily_difference():
    idx = pd.bdate_range("2020-01-01", periods=100)
    core, sleeve = pd.Series(0.0005, idx), pd.Series(0.0015, idx)
    assert C.edge_shifts(core, sleeve) == pytest.approx({"historical": 0.0, "half_edge": 0.0005, "no_edge": 0.001})


def test_monte_carlo_rows_one_per_scenario_and_share_and_a_share_of_zero_has_no_p():
    rng = np.random.default_rng(2)
    idx = pd.bdate_range("2015-01-01", periods=1200)
    core, sleeve = pd.Series(rng.normal(0.0004, 0.01, len(idx)), idx), pd.Series(rng.normal(0.0012, 0.02, len(idx)), idx)
    df = C.monte_carlo(core, sleeve, years=2, paths=40)
    assert len(df) == 3 * len(C.MC["shares"]) and set(df["scenario"]) == {"historical", "half_edge", "no_edge"}
    z = df[df["share"] == 0.0]
    assert z["p_beats_core"].isna().all() and df[df["share"] > 0]["p_beats_core"].between(0, 1).all()
    hist = df[(df["scenario"] == "historical") & (df["share"] == 1.0)]["p_beats_core"].iloc[0]
    none = df[(df["scenario"] == "no_edge") & (df["share"] == 1.0)]["p_beats_core"].iloc[0]
    assert hist > none


# ---- the verdicts at the edges of the bars -----------------------------------------------------------

def row(key, panel, irr=0.2, sharpe=0.8, max_dd=-0.35, **kw):
    base = {"tax_drag": 0.02, "tax_total": 100.0, "share_max": 0.4}
    return {"key": key, "panel": panel, "irr": irr, "sharpe": sharpe, "max_dd": max_dd} | base | kw


def table(over=None):
    """The 18 rows on both panels with a U-shaped drawdown, a rising IRR and every H pass; `over` maps (key, panel) to changes."""
    over = over or {}
    rows = []
    for panel in ("long", "real"):
        for t in C.SHARES:
            rows.append(row(f"S|{t:.1f}", panel, irr=0.15 + 0.2 * t, sharpe=0.65 + 0.4 * t, max_dd=-0.47 + 0.6 * t if t < 0.2 else -0.35 - 0.25 * (t - 0.2) / 0.8,
                            tax_drag=0.005 + 0.02 * t))
        rows += [row("R|fixed+never", panel), row("R|shortfall+never", panel, share_max=0.9), row("R|fixed+annual", panel), row("R|shortfall+annual", panel, irr=0.215),
                 row("R|fixed+band5", panel, irr=0.212), row("R|shortfall+band10", panel), row("R|shortfall+band5+core5", panel, irr=0.20, tax_total=130.0)]
    for r in rows:
        r.update(over.get((r["key"], r["panel"]), {}))
    return rows


def windows(wins=29, beaten=29):
    out = []
    for i in range(wins):
        out += [{"start": f"{1988 + i}-01-04", "share": 0.0, "irr": 0.1}, {"start": f"{1988 + i}-01-04", "share": 0.3, "irr": 0.2 if i < beaten else 0.05}]
    return out


MC = pd.DataFrame([{"scenario": s, "years": 10, "share": 0.3, "p_beats_core": p} for s, p in (("historical", 0.95), ("half_edge", 0.8), ("no_edge", 0.45))])
RISK = {"risk_share": 0.31, "corr": 0.56, "corr_down": 0.36, "corr_worst5": 0.13, "beta": 1.0, "vol": 0.2}


def run_verdicts(rows=None, wins=None, mc=MC, risk=RISK, boot=None, passed=3):
    return C.verdicts(rows or table(), wins or windows(), mc, risk, boot or {"p_improves": 0.7}, passed)


def test_every_hypothesis_passes_on_the_table_made_to_pass():
    v = run_verdicts()
    assert {h: x["pass"] for h, x in v.items()} == {f"H{i}": True for i in range(1, 11)}


def test_h1_needs_all_three_deltas_on_both_panels():
    v = run_verdicts(table({("S|0.3", "real"): {"irr": 0.1, "sharpe": 0.65, "max_dd": -0.47}}))
    assert not v["H1"]["pass"] and v["H1"]["measured"]["long"]["delta_irr"] > 0.03
    assert not run_verdicts(table({("S|0.3", "long"): {"max_dd": -0.69}}))["H1"]["pass"]


def test_h2_h3_read_the_sweep():
    assert not run_verdicts(table({("S|1.0", "long"): {"max_dd": -0.40}}))["H2"]["pass"]           # the 100% share is not 10 points deeper than the minimum
    assert not run_verdicts(table({("S|0.2", "long"): {"max_dd": -0.80}, ("S|0.5", "long"): {"max_dd": -0.30}}))["H2"]["pass"]   # the minimum moved to 50%
    assert not run_verdicts(table({("S|0.6", "long"): {"irr": 0.1}}))["H3"]["pass"]


def test_h4_edge_and_h9_h10():
    assert run_verdicts(boot={"p_improves": 0.70})["H4"]["pass"] and not run_verdicts(boot={"p_improves": 0.69})["H4"]["pass"]
    assert run_verdicts(passed=4)["H9"]["pass"] and not run_verdicts(passed=5)["H9"]["pass"]
    assert not run_verdicts(table({("S|0.3", "long"): {"tax_drag": 0.031}}))["H10"]["pass"]
    assert not run_verdicts(table({("S|0.0", "long"): {"tax_drag": 0.05}}))["H10"]["pass"]          # the sleeve must cost more tax than the core alone


def test_h5_has_four_parts():
    assert not run_verdicts(table({("R|shortfall+never", "long"): {"share_max": 0.6}}))["H5"]["pass"]
    assert not run_verdicts(table({("R|fixed+band5", "long"): {"irr": 0.216}}))["H5"]["pass"]      # 0.5 points is the edge, 0.6 fails
    assert not run_verdicts(table({("R|shortfall+annual", "long"): {"irr": 0.23}}))["H5"]["pass"]
    assert not run_verdicts(table({("R|shortfall+band5+core5", "long"): {"tax_total": 119.0}}))["H5"]["pass"]
    assert not run_verdicts(table({("R|shortfall+band5+core5", "long"): {"irr": 0.22}}))["H5"]["pass"]
    m = run_verdicts()["H5"]["measured"]
    assert m["core_band_tax_ratio"] == pytest.approx(1.3) and m["irr_fixed_vs_shortfall"] == pytest.approx(0.002, abs=1e-12)


def test_h6_h7_h8():
    bad = MC.assign(p_beats_core=[0.89, 0.8, 0.45])
    assert not run_verdicts(mc=bad)["H6"]["pass"] and not run_verdicts(mc=MC.assign(p_beats_core=[0.95, 0.8, 0.51]))["H6"]["pass"]
    assert not run_verdicts(risk=RISK | {"risk_share": 0.29})["H7"]["pass"] and not run_verdicts(risk=RISK | {"corr_worst5": 0.6})["H7"]["pass"]
    assert run_verdicts(wins=windows(beaten=27))["H8"]["pass"] and not run_verdicts(wins=windows(beaten=26))["H8"]["pass"]     # 27 of 29 = 93% passes, 26 of 29 = 89.7% does not
    assert not run_verdicts(wins=windows(wins=28))["H8"]["pass"]


def test_a_missing_row_raises_with_the_key_and_panel():
    rows = [r for r in table() if not (r["key"] == "S|0.3" and r["panel"] == "real")]
    with pytest.raises(KeyError, match=r"S\|0.3.*real"):
        run_verdicts(rows)


# ---- the files of the other studies ------------------------------------------------------------------

def test_the_loaders_give_back_core_and_sys_path_as_they_were():
    before_path, before_core = list(sys.path), sys.modules.get("core")
    run_c1 = C.load_run_c001()
    assert sys.path == before_path and sys.modules.get("core") is before_core and before_core is C
    assert run_c1.C is C.load_c001() and C.load_c001() is C.load_c001() and hasattr(C.load_c001(), "m4ux_weights") and hasattr(run_c1, "load")
    assert hasattr(C.load_rs000(), "build_funds") and C.load_rs000() is C.load_rs000()


# ---- the two identities ------------------------------------------------------------------------------

def test_identity_i_the_sleeve_alone_is_the_simulator_and_identity_ii_the_core_alone_is_buy_and_hold():
    from oq_tools.core.sim import simulate
    rng = np.random.default_rng(3)
    idx = pd.bdate_range("2019-01-01", periods=700)
    cl = pd.DataFrame({k: 100 * np.cumprod(1 + rng.normal(0.0004, 0.012, len(idx))) for k in C.SLEEVE}, idx).assign(QQQ=100.0, SPY=100.0)
    op = cl[C.SLEEVE] * (1 + rng.normal(0, 0.002, (len(idx), 4)))
    funds = pd.DataFrame({k: 100 * np.cumprod(1 + rng.normal(0.0003, 0.008, len(idx))) for k in ("GDE", "RSST")}, idx)
    W = pd.DataFrame(0.0, idx, C.SLEEVE)
    W["TQQQ"] = (np.arange(len(idx)) // 40 % 2).astype(float) * 0.6
    W["BIL"] = 1 - W["TQQQ"]
    prices = C.account_prices(cl, op, funds)
    ref = simulate(W, op, cl[C.SLEEVE], start=idx[0], exec="next_open", cost=C.ACCOUNT["cost"], tax_rate=C.ACCOUNT["tax_rate"], initial=C.ACCOUNT["initial"])
    sole = C.run_account(prices, W, idx[0], target=1.0, contrib=0.0)
    assert C.rel_gap(sole.net.equity, ref.net.equity) < 1e-9
    core = C.run_account(prices, W, idx[0], target=0.0, contrib=0.0, tax_rate=0.0, cost=0.0)
    assert C.rel_gap(core.net.equity, C.buy_and_hold(funds, idx)) < 1e-12
    assert C.rel_gap(pd.Series([1.0, 2.0]), pd.Series([1.0, 2.1])) == pytest.approx(abs(2 / 2.1 - 1), rel=1e-12)
