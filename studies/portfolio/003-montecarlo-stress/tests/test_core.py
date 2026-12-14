"""Rules of study portfolio/003, offline: synthetic series, hand-made stress tables, the verdicts at their bars' edges."""

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import core as C  # noqa: E402

B = C.BARS


# ---- the registered plan -----------------------------------------------------------------------------

def test_portfolios_weights_sum_to_one_and_the_current_one_is_the_core_plus_thirty_percent_m4ux():
    for name, w in C.PORTFOLIOS.items():
        assert sum(w.values()) == pytest.approx(1.0), name
    cur = C.PORTFOLIOS["CUR"]
    assert cur["M4UX"] == 0.30 and cur["GDE"] / cur["RSST"] == pytest.approx(55 / 45) and cur["GDE"] + cur["RSST"] == pytest.approx(0.70)
    assert set(C.PORTFOLIOS["P3_BTCN"]) - set(C.PORTFOLIOS["P3"]) == {"RSSX_BTCN"}
    assert set(C.PORTFOLIOS["P1"]) == set(C.UNIVERSES["P1"]) and set(C.PORTFOLIOS["CUR"]) - {"M4UX"} == set(C.UNIVERSES["CUR"]) - {"M4UX"}


def test_counted_configurations_are_the_registered_n_once_each():
    cfgs = C.counted()
    assert len(cfgs) == C.META["n_trials"] == 27 and len(set(cfgs)) == 27
    assert sum(1 for c in cfgs if "|" not in c[0]) == 15 and sum(1 for c in cfgs if c[0].startswith("P1|")) == 7 and sum(1 for c in cfgs if c[0].startswith("CUR|")) == 5
    assert ("P3", "long", 21) not in cfgs and ("P3_BTCN", "main", 63) not in cfgs


def test_allocator_sets_and_unknown_universe():
    p1, cur = C.allocator_set("P1"), C.allocator_set("CUR")
    assert list(p1["deterministic"]) == ["inverse_vol", "min_variance", "max_sharpe", "min_cvar", "hrp"] and list(p1["bootstrap"]) == ["boot_hrp", "boot_max_sharpe"]
    assert list(cur["deterministic"]) == list(p1["deterministic"]) and cur["bootstrap"] == {}
    r = pd.DataFrame(np.random.default_rng(0).standard_normal((300, 3)) * 0.01, columns=list("ABC"))
    w = p1["bootstrap"]["boot_hrp"](r)
    assert w.sum() == pytest.approx(1.0) and (w >= 0).all()
    with pytest.raises(ValueError, match="unknown allocator universe"):
        C.allocator_set("X")


def test_weights_fill_zeros_and_reject_unknown_columns():
    w = C.weights("P2", C.MAIN_COLS)
    assert list(w) == C.MAIN_COLS and w["RSST"] == 0.55 and w["GDE"] == 0.45 and sum(w.values()) == pytest.approx(1.0)
    with pytest.raises(ValueError, match="does not have"):
        C.weights("P3", C.LONG_COLS)
    assert C.equal_weight(list("ABCD")) == {c: 0.25 for c in "ABCD"}


# ---- the legs ----------------------------------------------------------------------------------------

def synthetic_px(n=2600, seed=0):
    idx = pd.bdate_range("2010-01-04", periods=n)
    rng = np.random.default_rng(seed)

    def walk(drift, vol, start=None):
        s = pd.Series(100 * np.cumprod(1 + drift + vol * rng.standard_normal(n)), idx)
        return s.loc[start:] if start else s

    px = pd.DataFrame({"RSSTSIM": walk(0.0004, 0.010), "GDESIM": walk(0.0004, 0.010), "SPMOSIM": walk(0.0005, 0.011), "VBRSIM": walk(0.0004, 0.012),
                       "AVUV": walk(0.0004, 0.012, "2015-01-02"), "SPYSIM": walk(0.0004, 0.010), "UPROSIM": walk(0.0010, 0.030), "IEFSIM": walk(0.0001, 0.004),
                       "GLDSIM": walk(0.0002, 0.009), "BTCSIM": walk(0.002, 0.04, "2010-07-19"), "BTC-USD": walk(0.002, 0.04, "2014-09-17"),
                       "CASHX": 100 * (1 + 0.00005) ** np.arange(n)}, index=idx)
    return px


def test_less_er_levels_and_the_btc_splice():
    r = pd.Series(0.001, pd.bdate_range("2020-01-01", periods=10))
    assert (C.less_er(r, 0.0252) == 0.001 - 0.0001).all()
    cut = C.less_er(r, 0.0252, until=r.index[3])
    assert (cut.iloc[:4] == 0.001 - 0.0001).all() and (cut.iloc[4:] == 0.001).all()
    assert C.levels(pd.Series([np.nan, 0.1, 0.1])).tolist() == pytest.approx([1.0, 1.1, 1.21])
    with pytest.raises(ValueError, match="no return on 2020-01-03"):
        C.levels(pd.Series([np.nan, 0.1, np.nan], pd.bdate_range("2020-01-01", periods=3)))
    idx = pd.bdate_range("2020-01-01", periods=6)
    sim = pd.Series([1.0, 1.1, 1.21, 1.331, 1.4641, 1.61051], idx)                   # +10% a day
    usd = pd.Series([5.0, 4.5, 4.05], idx[3:])                                      # -10% a day, from the 4th session
    out = C.splice_btc(sim, usd)
    assert out.loc[idx[1]:idx[3]].tolist() == pytest.approx([0.1] * 3) and out.loc[idx[4]:].tolist() == pytest.approx([-0.1, -0.1])
    assert out.index.is_unique and out.iloc[1:].notna().all() and np.isnan(out.iloc[0])


def test_legs_follow_the_registered_recipes():
    px = synthetic_px()
    m4ux = pd.Series(np.linspace(1, 3, len(px)), px.index, name="m4ux")
    legs = C.build_legs(px, m4ux, 0.007, neutral_end=px.index[-1])
    assert set(legs) == set(C.MAIN_COLS)
    rr = lambda s: s.pct_change().dropna()  # noqa: E731
    # RSST gives up 2 points a year: over 252 sessions the level ratio to RSSTSIM is exp(-0.02)
    kept = (1 + rr(legs["RSST"])) / (1 + rr(px["RSSTSIM"]))
    assert np.prod(kept.iloc[:252]) == pytest.approx(np.exp(-0.02), rel=1e-12)
    assert rr(legs["GDE"]).to_numpy() == pytest.approx(rr(px["GDESIM"]).to_numpy())
    assert (rr(px["SPMOSIM"]) - rr(legs["SPMO"])).to_numpy() == pytest.approx(0.0013 / 252)
    assert (rr(px["SPYSIM"]) - rr(legs["SPY"])).to_numpy() == pytest.approx(0.000945 / 252)
    scv, first = rr(legs["SCV"]), px["AVUV"].dropna().index[0]
    before, after = scv.loc[:first], scv.loc[first:].iloc[1:]
    assert (rr(px["VBRSIM"]).loc[before.index] - before).to_numpy() == pytest.approx(0.0025 / 252)
    assert after.to_numpy() == pytest.approx(rr(px["AVUV"]).loc[after.index].to_numpy())              # the real fund after the splice, no fee added
    assert legs["M4UX"] is m4ux
    sma = rr(legs["SMA_UPRO"])
    assert set(np.round(sma, 9)) - set(np.round(rr(px["UPROSIM"]), 9)) - set(np.round(rr(px["IEFSIM"]), 9)) != set()  # switch days carry the 10 bps of both legs
    assert legs["RSSX"].dropna().iloc[0] == pytest.approx(1.0) and legs["RSSX_BTCN"].dropna().iloc[0] == pytest.approx(1.0)
    assert legs["RSSX"].dropna().index[0] > pd.Timestamp("2010-07-19") + pd.Timedelta(days=60)           # 60 sessions of bitcoin before the first weight
    assert not np.allclose(legs["RSSX"].dropna().to_numpy(), legs["RSSX_BTCN"].reindex(legs["RSSX"].dropna().index).to_numpy())


def test_stack_inputs_carries_bitcoin_to_the_session_and_starts_with_it():
    px = synthetic_px()
    r = C.stack_inputs(px)
    assert list(r.columns) == ["SPY", "GOLD", "BTC", "CASH"] and r.index[0] == pd.Timestamp("2010-07-19")
    assert r.iloc[1:].notna().all().all()


# ---- the panel ---------------------------------------------------------------------------------------

def test_panel_prefixes_the_legs_and_returns_columns_in_order(monkeypatch):
    seen = {}

    def fake_sample(body, ports, synthetic=None):
        seen.update(body=body, ports=ports, synthetic=synthetic)
        idx = pd.bdate_range("2020-01-01", periods=11)
        return {"index": idx, "R": np.full((10, 2), 0.01) * [1, 2], "rf": np.full(10, 0.0001), "tickers": ["LEG_B", "LEG_A"]}

    monkeypatch.setattr(C.montecarlo, "sample", fake_sample)
    legs = {"A": pd.Series([1.0]), "B": pd.Series([2.0])}
    r, rf = C.panel(legs, ["A", "B"], start=None, end="2026-11-06")
    assert list(r.columns) == ["A", "B"] and r["B"].iloc[0] == 0.01 and r["A"].iloc[0] == 0.02 and len(r) == 10 and (rf == 0.0001).all()
    assert r.index[0] == pd.Timestamp("2020-01-02") and seen["body"]["start_date"] is None and seen["body"]["end_date"] == "2026-11-06"
    assert set(seen["synthetic"]) == {"LEG_A", "LEG_B"}
    C.panel(legs, ["A", "B"], start="2010-10-28")
    assert seen["body"]["start_date"] == "2010-10-28"


# ---- the summary of a stress table -------------------------------------------------------------------

def stress_table(cagrs: dict[str, list[float]], mdd=-0.35, extra=None):
    rows = []
    for cfg, xs in cagrs.items():
        for i, x in enumerate(xs):
            more = {col: vals[i] for col, vals in (extra or {}).get(cfg, {}).items()}
            rows.append({"config": cfg, "path": i, "cagr": x, "mdd": mdd, "sharpe": 0.9, **more})
    return pd.DataFrame(rows)


def test_summarize_pairs_by_path_and_counts_the_tails():
    df = stress_table({"A": [0.10, 0.20, 0.30, 0.40], "SPY": [0.15, 0.15, 0.15, 0.15]})
    df.loc[(df.config == "A") & (df.path < 3), "mdd"] = -0.45
    df.loc[(df.config == "A") & (df.path == 3), "mdd"] = -0.25
    s = C.summarize(df, {"spy": "SPY"})
    assert s["A"]["p_beats_spy"] == 0.75 and s["SPY"]["p_beats_spy"] is None
    assert s["A"]["p_mdd_below_40"] == 0.75 and s["A"]["p_mdd_below_30"] == 0.75 and s["SPY"]["p_mdd_below_30"] == 1.0 and s["A"]["n_paths"] == 4
    assert s["A"]["cagr_p50"] == pytest.approx(0.25) and s["A"]["cagr_p5"] == pytest.approx(0.115) and "weights" not in s["A"]
    assert C.summarize(df)["A"].keys() == s["A"].keys() - {"p_beats_spy"}


def test_summarize_reports_weight_ranges_and_refuses_unpaired_configs():
    w = {"X": {"w_a": [0.1, 0.2, 0.3], "w_b": [0.6, 0.5, 0.4]}}
    df = stress_table({"X": [0.1, 0.2, 0.3], "EW": [0.1, 0.1, 0.1]}, extra=w)
    s = C.summarize(df, {"ew": "EW"})
    assert s["X"]["weights"]["a"] == pytest.approx({"p5": 0.11, "p50": 0.2, "p95": 0.29}) and "weights" not in s["EW"]
    assert C.widest_range(s["X"]["weights"])[0] in ("a", "b") and C.widest_range(s["X"]["weights"])[1] == pytest.approx(0.18)
    with pytest.raises(ValueError, match="share the same paths"):
        C.summarize(df.iloc[:-1], {"ew": "EW"})


def test_excess_sharpe_uses_the_same_days_cash():
    idx = pd.bdate_range("2020-01-01", periods=300)
    r = np.random.default_rng(3).standard_normal(300) * 0.01 + 0.0005
    nav = pd.Series(np.cumprod(1 + r), idx)
    rf = pd.Series(0.0002, idx)
    ex = C.excess_sharpe(nav, rf)
    assert ex == pytest.approx(((r[1:] - 0.0002).mean() / (r[1:] - 0.0002).std(ddof=1)) * np.sqrt(252))
    assert C.excess_sharpe(nav, rf.iloc[:0]) != ex          # a missing cash day counts as zero, not as a dropped day


# ---- the verdicts ------------------------------------------------------------------------------------

def row(cagr=0.16, mdd=-0.34, sharpe=0.9, p40=0.2, **p):
    return {"cagr_p50": cagr, "mdd_p50": mdd, "sharpe_p50": sharpe, "p_mdd_below_40": p40, **p}


def good():
    main21 = {"P1": row(p_beats_spy=0.86), "P2": row(p_beats_spy=0.78, sharpe=0.87), "P3": row(cagr=0.233, p_beats_spy=0.999),
              "P3_BTCN": row(cagr=0.196, p_beats_spy=0.96), "CUR": row(cagr=0.25, p_beats_spy=0.97, p_beats_p2=0.9), "SPY": row(cagr=0.145, sharpe=0.89, p40=0.13)}
    main63 = {k: dict(v, cagr_p50=v["cagr_p50"] + 0.005, mdd_p50=v["mdd_p50"] - 0.01) for k, v in main21.items() if k != "P3_BTCN"}
    long21 = {"P1": row(p_beats_spy=0.99), "P2": row(p_beats_spy=0.97), "CUR": row(p_beats_spy=0.99), "SPY": row()}
    long63 = {k: dict(v, cagr_p50=v["cagr_p50"] - 0.004) for k, v in long21.items()}
    mc = {"main|21": main21, "main|63": main63, "long|21": long21, "long|63": long63}
    p1 = {"EW": row(), "EW_200": row(), "inverse_vol": row(p_beats_ew=0.52), "hrp": row(p_beats_ew=0.53), "boot_hrp": row(p_beats_ew=0.58),
          "max_sharpe": row(sharpe=0.84, p_beats_ew=0.46, weights={"GDE": {"p5": 0.18, "p95": 0.48}, "RSST": {"p5": 0.2, "p95": 0.3}}),
          "boot_max_sharpe": row(sharpe=0.92, p_beats_ew=0.52, weights={"GDE": {"p5": 0.26, "p95": 0.35}})}
    cur = {"EW": row(), "inverse_vol": row(p_beats_ew=0.5), "max_sharpe": row(p_beats_ew=0.45)}
    hist = {"p_jkm": {"P1": 0.4, "P2": 0.4}, "required_passed": {"P1": 2, "P2": 1}}
    return mc, {"P1": p1, "CUR": cur}, hist


def test_all_bars_pass_on_the_reference_numbers():
    v = C.verdicts(*good())
    assert {k: x["pass"] for k, x in v.items()} == {f"H{i}": True for i in range(1, 11)}
    assert v["H8"]["measured"]["lowest_sharpe_p50"] == "max_sharpe" and v["H8"]["measured"]["range_ratio"] == pytest.approx(0.09 / 0.30)
    assert v["H6"]["measured"]["rows"] == 5 + 4 and v["H6"]["measured"]["max_abs_cagr_p50"] == pytest.approx(0.005)


def edit(path, value):
    mc, alloc, hist = copy.deepcopy(good())
    target = {"mc": mc, "alloc": alloc, "hist": hist}[path[0]]
    for k in path[1:-1]:
        target = target[k]
    target[path[-1]] = value
    return C.verdicts(mc, alloc, hist)


@pytest.mark.parametrize("path, ok, bad, h", [
    (("mc", "main|21", "P1", "p_beats_spy"), 0.75, 0.7499, "H1"),
    (("mc", "main|21", "P2", "sharpe_p50"), 0.94, 0.9401, "H2"),
    (("mc", "main|21", "P1", "p_mdd_below_40"), 0.18, 0.1799, "H3"),
    (("mc", "long|21", "P2", "p_beats_spy"), 0.90, 0.8999, "H4"),
    (("mc", "main|21", "P3_BTCN", "p_beats_spy"), 0.90, 0.8999, "H5"),
    (("mc", "main|21", "P3_BTCN", "cagr_p50"), 0.213, 0.2131, "H5"),
    (("mc", "main|63", "CUR", "cagr_p50"), 0.26, 0.2601, "H6"),
    (("mc", "long|63", "P1", "mdd_p50"), -0.37, -0.3701, "H6"),
    (("alloc", "P1", "inverse_vol", "p_beats_ew"), 0.60, 0.6001, "H7"),
    (("alloc", "CUR", "max_sharpe", "p_beats_ew"), 0.40, 0.3999, "H7"),
    (("alloc", "CUR", "inverse_vol", "cagr_p50"), 0.165, 0.1651, "H7"),
    (("alloc", "P1", "boot_max_sharpe", "weights"), {"GDE": {"p5": 0.2, "p95": 0.35}}, {"GDE": {"p5": 0.2, "p95": 0.36}}, "H8"),
    (("alloc", "P1", "hrp", "sharpe_p50"), 0.8401, 0.84, "H8"),
    (("mc", "main|21", "CUR", "p_beats_p2"), 0.80, 0.7999, "H9"),
    (("mc", "main|21", "CUR", "p_beats_spy"), 0.90, 0.8999, "H9"),
    (("hist", "p_jkm", "P2"), 0.0501, 0.05, "H10"),
    (("hist", "required_passed", "P1"), 4, 5, "H10"),
])
def test_each_bar_flips_at_its_edge(path, ok, bad, h):
    assert edit(path, ok)[h]["pass"], (path, ok)
    assert not edit(path, bad)[h]["pass"], (path, bad)


def test_missing_rows_name_themselves():
    mc, alloc, hist = good()
    del mc["main|21"]["P2"]
    with pytest.raises(KeyError, match="no row 'P2' in 'main\\|21'"):
        C.verdicts(mc, alloc, hist)


def test_the_financing_spread_is_read_from_the_sibling_summary():
    assert 0.0 < C.rssx_spread() < 0.05
