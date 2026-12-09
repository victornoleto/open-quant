"""Study return-stacking/000: the GDE/RSST dial, why NTSX drops, the 35/40/25 core and account margin.

`uv run python studies/return-stacking/000-return-stacked-core/src/run.py` writes results/ and assets/ and prints the REPORT tables.
Bars, gates, dates and the family come from meta.yaml, written before the first run. Two versions of the portfolios:
*parity* (the posts' own proxies and components, no cost: the posts' numbers) and *rebuilt* (fund series spliced onto
simulated ones, RSSTSIM before the RSST launch, explicit expense ratios, monthly rebalancing at 5 bps a side), the base.
"""

from __future__ import annotations

import datetime
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_tools.core import backtest, sim
from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation.bootstrap import sharpe_diff
from oq_tools.validation.gates import run_gates

S5 = C.load_005()
P3 = S5.load_003()
META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"


def _load_run_005():
    """The headline, dual criterion and tracking helpers of study static-leverage/002's run, loaded from its file (not copied)."""
    spec = importlib.util.spec_from_file_location("run_005", STUDY.parents[1] / "static-leverage/002-beat-spy-static-stacks" / "src" / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


R5 = _load_run_005()
NAMES = C.NAMES
GATED = ("CORE", "GH", "BAL", "MF", "ARGMAX", "NTSX4", "SPY")
BENCH, CORE, MIXES = "SPY", "CORE", C.DIAL
START = str(META["datasets"]["start"])
LONG_START = str(META["datasets"]["long_window"]["start"])
POST43_START, POST43_END = (str(d) for d in META["parity"]["post_43"]["window"])
POST44_END = str(META["parity"]["post_44"]["window"][1])
LEVERAGE = META["bars"]["margin"]["leverage"]
MAINT = META["bars"]["margin"]["maintenance"]
LEVELS = [1.0, *LEVERAGE]
HORIZON = META["bars"]["rolling_windows_years"][0]
TICKERS = META["datasets"]["tickers"]
SPREAD = {"base": ("CASHX", 0.02), "variant": ("EFFRX", 0.015)}        # financing: the series and the spread a year
KEYS = ("cagr", "max_drawdown", "sharpe")

# What the posts printed. Post 43 dial: CAGR, max drawdown, Sharpe (rf = 0), Calmar, end multiple of $1.
POST43 = {"GH": (0.131, -0.331, 0.844, 0.394, 25.4), "BAL": (0.125, -0.312, 0.839, 0.400, 22.2),
          "MF": (0.118, -0.293, 0.819, 0.405, 19.2), "NTSX4": (0.112, -0.294, 0.816, 0.382, 16.5),
          "SPY": (0.085, -0.551, 0.52, 0.155, 8.7)}
POST43_GROSS = {"GH": 1.65, "BAL": 1.68, "MF": 1.70, "NTSX4": 1.58}
# Post 44's comments by the author (2000-2026, monthly, Sharpe with rf = 0): CORE, 100% GDE and SPY.
POST44_COMMENTS = {"CORE": (0.125, -0.308, 0.85), "GDE100": (0.163, -0.527, 0.75), "SPY": (0.085, -0.551, 0.52)}
POST44_SIMPLEX = {"plateau": 60, "argmax": {"GDE": 0.45, "RSST": 0.25, "ZROZ": 0.30}, "argmax_sharpe": 0.866, "core_sharpe": 0.847}
# Post 43's margin table: CAGR and max drawdown by account leverage 1, 1.25, 1.5, 1.75, 2; Sharpe at 1x and 2x.
POST43_MARGIN = {"GH": ([0.131, 0.151, 0.169, 0.187, 0.203], [-0.33, -0.40, -0.47, -0.53, -0.58], (0.84, 0.73)),
                 "BAL": ([0.125, 0.144, 0.161, 0.178, 0.193], [-0.31, -0.38, -0.44, -0.50, -0.55], None),
                 "MF": ([0.118, 0.136, 0.152, 0.168, 0.182], [-0.29, -0.36, -0.42, -0.47, -0.53], (0.82, 0.70))}
POST43_GROSS_15 = {"GH": 2.48, "BAL": 2.51, "MF": 2.55}
# Post 44's table (the reference site; Sharpe in excess of T-bills), by the registered row names.
POST44 = {"RSST40/GDE35/ZROZ25": (0.1396, -0.3016, 0.74), "RSST25/GDE45/ZROZ30": (0.1333, -0.2950, 0.71),
          "RSST25/NTSX25/GDE25/ZROZ25": (0.1314, -0.2933, 0.73), "50/25/25": (0.1285, -0.5034, 0.59), "HFEA": (0.1651, -0.7082, 0.56)}


def prices() -> pd.DataFrame:
    return load_prices(TICKERS)


# ---- curves ----------------------------------------------------------------------------------------

def simulate_weights(weights: dict, funds: pd.DataFrame, cost: float, *, freq: str = "M", d1: bool = False) -> pd.Series:
    """Equity of target weights restored at the close of the last session of each `freq` period ("Y", "M", "D"), `d1` one session
    later, `cost` per side on the traded value. `funds` is already on its common sessions."""
    px = funds[list(weights)]
    w = pd.DataFrame(weights, px.index)
    schedule = P3.period_ends(px.index, freq)
    if d1:
        schedule = P3.next_session(px.index, schedule)
    return sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, initial=R5.INITIAL).gross.equity


def curve(name: str, funds: pd.DataFrame, cost: float, **kw) -> pd.Series:
    if name == BENCH:
        return R5.equity(funds["SPY"].pct_change())
    return simulate_weights(C.WEIGHTS[name], funds, cost, **kw)


def variants(name: str, funds: pd.DataFrame, base_cost: float) -> dict:
    """The base curve and the robustness variants of one portfolio (the benchmark is buy-and-hold: only its base)."""
    if name == BENCH:
        return {"base": curve(name, funds, base_cost)}
    out = {"base": curve(name, funds, base_cost), "no_cost": curve(name, funds, 0.0)}
    out.update({f"cost_{m}x": curve(name, funds, base_cost * m) for m in META["costs"]["stress"]})
    out.update({"d_plus_1": curve(name, funds, base_cost, d1=True), "yearly_rebalance": curve(name, funds, base_cost, freq="Y"),
                "daily_rebalance": curve(name, funds, base_cost, freq="D")})
    return out


def stress_returns(eq: pd.Series) -> dict:
    """Total return of each registered stress period; one that starts on January 1 is measured from the previous close, the
    others from the close of their first day. None when the curve starts later."""
    out = {}
    for name, (a, b) in META["bars"]["stress"].items():
        a, b = pd.Timestamp(str(a)), pd.Timestamp(str(b))
        before = eq.loc[:a - pd.Timedelta(days=1) if (a.month, a.day) == (1, 1) else a]
        out[name] = None if before.empty or eq.index[0] > a else float(eq.loc[:b].iloc[-1] / before.iloc[-1] - 1)
    return out


def head(eq: pd.Series, cash: pd.Series, name: str | None = None) -> dict:
    """Headline of study static-leverage/002 plus Calmar (CAGR over the absolute maximum drawdown) and, for a named portfolio, its gross."""
    h = R5.headline(eq, cash)
    h["calmar"] = h["cagr"] / abs(h["max_drawdown"]) if h["max_drawdown"] else None
    if name is not None:
        h["gross"] = C.gross(C.WEIGHTS[name])
    return h


def lens(eq: pd.Series, bench: pd.Series) -> dict:
    """The relative view against `bench`: share of days above it, and the telltale at the registered horizon."""
    warm = META["bars"]["warmup"]
    return {"relative": relative_summary(relative_equity(eq, bench), warmup=warm),
            "telltale": telltale(windows(eq, bench, HORIZON, warmup=warm), HORIZON)}


def periods(eq: pd.Series, bench: pd.Series, cash: pd.Series, name: str) -> dict:
    """The registered sub-periods; against SPY on the same sessions the dual criterion of each."""
    out = {}
    for key, (a, b) in META["bars"]["sub_periods"].items():
        a = pd.Timestamp(str(a))
        first = eq.loc[:a].index[-1] if eq.index[0] < a else eq.index[0]
        e, bm = eq.loc[first:None if b is None else str(b)], bench.loc[first:None if b is None else str(b)]
        out[key] = head(e, cash)
        if name != BENCH:
            out[key]["dual_vs_spy"] = R5.dual(out[key], head(bm, cash))
    return out


# ---- the simplex and its plateau -------------------------------------------------------------------

def simplex_table(funds: pd.DataFrame, cash: pd.Series, start: str | None, cost: float, end: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The 231 nodes of the 5% simplex simulated from `start` to `end`: weights, CAGR, maximum drawdown and both Sharpe ratios,
    and the daily returns matrix (columns in the same order)."""
    f = funds.loc[start:end]
    rows, rets = [], {}
    for i, w in enumerate(C.simplex(META["bars"]["h4"]["grid_step"])):
        eq = simulate_weights({k: v for k, v in w.items() if v > 0}, f, cost)
        h = R5.headline(eq, cash)
        rows.append({**w, "cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "sharpe": h["sharpe"], "sharpe_rf0": h["sharpe_rf0"]})
        rets[i] = eq.pct_change().dropna()
    return pd.DataFrame(rows), pd.DataFrame(rets)


def plateau_summary(table: pd.DataFrame, col: str = "sharpe") -> dict:
    """Maximum, argmax, plateau size and the core's place in one simplex table."""
    p = C.plateau(table[col], META["bars"]["h4"]["plateau_frac"])
    best = table[col].idxmax()
    core = table.index[(table[["GDE", "RSST", "ZROZ"]].sub(pd.Series(C.WEIGHTS["CORE"])).abs() < 1e-9).all(axis=1)][0]
    return {"max": float(table[col].max()), "argmax": {k: float(table.loc[best, k]) for k in ("GDE", "RSST", "ZROZ")},
            "plateau_n": int(p.sum()), "core_sharpe": float(table.loc[core, col]), "core_ratio": float(table.loc[core, col] / table[col].max()),
            "core_in": bool(p.loc[core])}


# ---- account margin --------------------------------------------------------------------------------

def financing(px: pd.DataFrame, kind: str) -> pd.Series:
    """Daily financing rate of the loan: the series' daily return plus the spread a year over 252."""
    ticker, spread = SPREAD[kind]
    return px[ticker].dropna().pct_change() + spread / C.TRADING_DAYS


def account_head(eq: pd.Series, cash: pd.Series) -> dict:
    if (eq <= 0).any():
        return {"wiped_out": True}
    return {**R5.headline(eq, cash), "wiped_out": False}


def margin_book_summary(mixes: dict, fin: pd.Series, cash: pd.Series, cost: float) -> dict:
    """Accounts at each leverage level on each mix (monthly reset, no call: H5) and the margin calls by maintenance requirement:
    the post's formula and heuristic, the path with monthly reset, and the loan taken once and held (descriptive)."""
    out = {"accounts": {}, "calls": {}, "worst_month_drop": {}}
    for mix, eq in mixes.items():
        out["worst_month_drop"][mix] = C.worst_month_drop(eq)
        out["accounts"][mix], out["calls"][mix] = {}, {}
        for L in LEVELS:
            acct = eq if L == 1.0 else C.margin_book(eq, fin, L, reset="M", cost=cost)["equity"]
            h = account_head(acct, cash)
            h["gross"] = L * C.gross(C.WEIGHTS[mix])
            out["accounts"][mix][str(L)] = h
            if L == 1.0:
                continue
            out["calls"][mix][str(L)] = {}
            for m in MAINT:
                drop = C.call_drop(L, m)
                path = C.margin_book(eq, fin, L, reset="M", maintenance=m, liquidate=True, cost=cost)
                held = C.margin_book(eq, fin, L, reset=None, maintenance=m, liquidate=True, cost=cost)
                out["calls"][mix][str(L)][str(m)] = {
                    "call_drop": drop, "heuristic_called": bool(abs(h["max_drawdown"]) > drop),
                    "path": {"call_date": _date(path["call_date"]), "min_ratio": path["min_ratio"],
                             "realized": None if path["call_date"] is None else account_head(path["equity"], cash)},
                    "held": {"call_date": _date(held["call_date"]), "min_ratio": held["min_ratio"],
                             "realized": None if held["call_date"] is None else account_head(held["equity"], cash)}}
    return out


def _date(d) -> str | None:
    return None if d is None else d.strftime("%Y-%m-%d")


# ---- RSST ------------------------------------------------------------------------------------------

def rsst_construction(px: pd.DataFrame) -> dict:
    """What RSSTSIM is before the RSST launch: the regression of r(RSSTSIM) + r(CASHX) on r(SPYSIM), r(DBMFSIM) - r(CASHX) and
    r(KMLMSIM) - r(CASHX) (no intercept) over 2000-01-04 to the day before the launch, its R2, the lagged correlations and the
    residual of the series against the post's raw formula and against the post's formula with the 2% a year."""
    r = pd.DataFrame({c: px[c].dropna().pct_change() for c in ("SPYSIM", "DBMFSIM", "KMLMSIM", "RSSTSIM", "CASHX")}).dropna()
    d = r.loc["2000-01-04":px["RSST"].dropna().index[0] - pd.Timedelta(days=1)]
    y = (d["RSSTSIM"] + d["CASHX"]).to_numpy()
    X = np.column_stack([d["SPYSIM"], d["DBMFSIM"] - d["CASHX"], d["KMLMSIM"] - d["CASHX"]])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    res = y - X @ beta
    mf = (d["RSSTSIM"] + d["CASHX"] - d["SPYSIM"]).to_numpy()
    res_mf = mf - X[:, 1:] @ np.linalg.lstsq(X[:, 1:], mf, rcond=None)[0]
    raw = d["SPYSIM"] + 0.7 * d["DBMFSIM"] + 0.3 * d["KMLMSIM"] - d["CASHX"]
    cagr = lambda x: float((1 + x).prod() ** (365.25 / (x.index[-1] - x.index[0]).days) - 1)  # noqa: E731
    return {"from": d.index[0].strftime("%Y-%m-%d"), "to": d.index[-1].strftime("%Y-%m-%d"), "n": int(len(d)),
            "betas": {"SPYSIM": float(beta[0]), "DBMFSIM": float(beta[1]), "KMLMSIM": float(beta[2])},
            "r2": float(1 - res.var() / y.var()), "r2_mf_part_only": float(1 - res_mf.var() / mf.var()),
            "lag_corr": {"minus_1": float(d["RSSTSIM"].corr(raw.shift(-1))), "plus_1": float(d["RSSTSIM"].corr(raw.shift(1)))},
            "corr_with_raw_formula": float(d["RSSTSIM"].corr(raw)),
            "residual_vs_raw_formula": {"mean_per_year": float((d["RSSTSIM"] - raw).mean() * C.TRADING_DAYS), "daily_sd": float((d["RSSTSIM"] - raw).std())},
            "residual_vs_post_formula_minus_2pct": {"mean_per_year": float((d["RSSTSIM"] - (raw - 0.02 / C.TRADING_DAYS)).mean() * C.TRADING_DAYS)},
            "cagr": {"RSSTSIM": cagr(d["RSSTSIM"]), "SPYSIM": cagr(d["SPYSIM"])}}


def proxy_check(px: pd.DataFrame) -> dict:
    """Each stand-in for RSST (before its launch) against the real fund on its own history, from 2023-09-07."""
    real = px["RSST"].dropna()
    return {kind: R5.overlap(real, (1 + C.rsst_before(px, kind).dropna()).cumprod()) for kind in C.RSST_VERSIONS if kind != "long"}


# ---- parity ----------------------------------------------------------------------------------------

def parity_run(req: dict) -> dict:
    """One request through the parity engine (`oq_tools.core.backtest.run`)."""
    res = backtest.run(req)
    st = res["stats"][0]
    h = res["charts"]["history"]
    eq = pd.Series(h[1], pd.to_datetime(h[0], unit="s"))
    return {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100, "sharpe": float(st["sharpe"]),
            "end_multiple": float(eq.iloc[-1] / eq.iloc[0]), "window": [res["start_date"], res["end_date"]]}


def within(got: dict, post: tuple, keys: tuple = KEYS, tol: dict | None = None) -> dict:
    """Cell by cell: is the parity number within the registered tolerance of the post's?"""
    tol = tol or META["bars"]["parity_tolerance"]
    return {k: bool(abs(got[k] - v) <= tol[k] + 1e-9) for k, v in zip(keys, post) if v is not None}


def parity_post_43(px: pd.DataFrame, cash: pd.Series) -> dict:
    """The post's proxies as fund series, monthly rebalancing, no cost, 2000-01-04 to 2026-05-21: the dial table, the comments of
    the other post, the simplex and the margin table. Sharpe in the post's convention (rf = 0) and in excess of CASHX."""
    funds = C.post43_funds(px).loc[POST43_START:POST43_END]
    cash_p = cash.loc[POST43_START:POST43_END]
    cost = 0.0
    curves = {n: curve(n, funds, cost) for n in ("GH", "BAL", "MF", "NTSX4", "CORE", "SPY")}
    curves["GDE100"] = simulate_weights({"GDE": 1.0}, funds, cost)
    out = {"window": [funds.index[0].strftime("%Y-%m-%d"), funds.index[-1].strftime("%Y-%m-%d")], "portfolios": {}}
    for n, eq in curves.items():
        h = head(eq, cash_p)
        h["sharpe"], h["sharpe_excess"] = h["sharpe_rf0"], h["sharpe"]                # the post's Sharpe has no risk-free rate
        item = {"headline": h}
        if n in POST43:
            p = POST43[n]
            item["within_tolerance"] = within(h, p[:3])             # the registered tolerance covers CAGR, drawdown and Sharpe; Calmar and the multiple are shown only
        if n in ("CORE", "GDE100", "SPY") and n in POST44_COMMENTS:
            item["within_tolerance_44"] = within(h, POST44_COMMENTS[n])
        out["portfolios"][n] = item
    table, _ = simplex_table(funds, cash_p, None, cost)
    s_rf0 = plateau_summary(table, "sharpe_rf0")
    by_start = {}
    for d in C.START_DATES:                       # diagnostic added after the first validation round: the post's plateau claim by entry date
        t, _ = simplex_table(funds, cash_p, d, cost)
        by_start[d] = {"rf0": plateau_summary(t, "sharpe_rf0"), "excess": plateau_summary(t)}
    out["simplex"] = {**s_rf0, "post": {**POST44_SIMPLEX}, "excess": plateau_summary(table), "by_start": by_start}
    # the post's margin table: leverage on the three mixes, monthly reset, financing at CASHX plus 2%, no cost, no call
    fin = financing(px, "base").loc[POST43_START:POST43_END]
    out["margin"] = {}
    for mix in MIXES:
        out["margin"][mix] = {}
        for L in LEVELS:
            eq = curves[mix] if L == 1.0 else C.margin_book(curves[mix], fin, L, reset="M", cost=0.0)["equity"]
            h = head(eq, cash_p)
            out["margin"][mix][str(L)] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "sharpe_rf0": h["sharpe_rf0"], "sharpe_excess": h["sharpe"],
                                          "gross": L * C.gross(C.WEIGHTS[mix])}
    return out


def parity_post_44() -> dict:
    out = {}
    for name, post in POST44.items():
        h = parity_run(C.parity_request_44(name))
        out[name] = {"headline": h, "within_tolerance": within(h, post)}
    return out


# ---- the study -------------------------------------------------------------------------------------

def verdicts(s: dict) -> dict:
    """The six registered bars, read from a summary (so the tests can recompute them from the committed JSON). A paired Sharpe test
    counts as passed when both the Jobson-Korkie-Memmel p and the bootstrap p (one minus the share of resamples with a positive
    difference) are below the bar: the stricter of the two readings of "p < 0.05"."""
    b = META["bars"]
    st = s["strategies"]
    h1, h2, h3, h4, h5, h6 = (b[k] for k in ("h1", "h2", "h3", "h4", "h5", "h6"))
    path = [st[n]["headline"] for n in h1["path"]]
    calmar = [h["calmar"] for h in path]
    v1 = (all(x["cagr"] > y["cagr"] for x, y in zip(path, path[1:])) and all(x["max_drawdown"] < y["max_drawdown"] for x, y in zip(path, path[1:]))
          and max(calmar) - min(calmar) <= h1["calmar_range_max"])
    n, m = st[h2["portfolio"]]["headline"], st[h2["against"]]["headline"]
    wins = sum(d["against_sharpe"] > d["portfolio_sharpe"] for d in s["ntsx"]["by_start"].values())
    v2 = bool(n["cagr"] < m["cagr"] and n["sharpe"] < m["sharpe"] and n["max_drawdown"] - m["max_drawdown"] <= h2["max_drawdown_tolerance"]
              and wins >= h2["start_dates_min"])
    d3, t = st[h3["portfolio"]]["dual_vs_spy"], s["h3_test"]
    v3 = bool(d3["cagr_gap"] > h3["min_cagr_gap"] and d3["drawdown_gap"] > h3["min_drawdown_gap"] and t["diff"] > 0
              and t["p_jkm"] < h3["bootstrap_p_max"] and 1 - t["p_diff_pos"] < h3["bootstrap_p_max"])
    v4 = sum(d["core_in"] for d in s["simplex"]["by_start"].values()) >= h4["min_count"]
    acc = s["margin"]["base"]["accounts"]
    v5 = all(all(acc[mix][str(x)]["sharpe"] > acc[mix][str(y)]["sharpe"] for x, y in zip(h5["leverage"], h5["leverage"][1:])) for mix in h5["mixes"])
    calls = s["margin"]["base"]["calls"]
    called = all(calls[mix][str(L)][str(mm)]["path"]["call_date"] is not None for mix in h6["mixes"] for L, mm in h6["called"])
    not_called = all(calls[mix][str(L)][str(mm)]["path"]["call_date"] is None for mix in h6["mixes"] for L, mm in h6["not_called"])
    return {"H1": bool(v1), "H2": v2, "H3": v3, "H4": bool(v4), "H5": bool(v5), "H6": bool(called and not_called)}


def long_window(px: pd.DataFrame, er_pre: dict, cash: pd.Series, base_cost: float) -> dict:
    """Robustness: the same portfolios from 1987-12-31, with RSST the study static-leverage/002 proxy until RSSTSIM starts and RSSTSIM after it."""
    funds = C.build_funds(px, er_pre, rsst="long").dropna().loc[LONG_START:]
    eqs = {n: curve(n, funds, base_cost) for n in NAMES}
    bench = eqs[BENCH]
    bh = head(bench, cash, BENCH)
    out = {"window": [funds.index[0].strftime("%Y-%m-%d"), funds.index[-1].strftime("%Y-%m-%d")], "portfolios": {}}
    for n, eq in eqs.items():
        item = {"headline": head(eq, cash, n), "to_post_44": head(eq.loc[:POST44_END], cash)}
        if n != BENCH:
            item["dual_vs_spy"] = R5.dual(item["headline"], bh)
            item["rolling_dual"] = {str(HORIZON): S5.rolling_dual(eq, bench, HORIZON)}
        out["portfolios"][n] = item
    return out


def run() -> tuple[dict, dict]:
    px = prices()
    base_cost = META["costs"]["base_bps"] / 10_000
    cash = px["CASHX"].dropna()
    rules = C.er_rules(px)
    er_pre = {f: r["deducted"] for f, r in rules.items()}
    funds = C.build_funds(px, er_pre).dropna().loc[START:]
    curves = {n: variants(n, funds, base_cost) for n in NAMES}
    bench = curves[BENCH]["base"]
    if any(not curves[n]["base"].index.equals(bench.index) for n in NAMES):
        raise ValueError("the nine curves do not share their sessions: align the series before comparing them")
    bench_head = head(bench, cash, BENCH)
    for kind in ("post_formula", "kmlm", "rsstsim_er"):                       # RSST alternatives over the same sessions from 2000
        alt = C.build_funds(px, er_pre, rsst=kind).dropna().loc[START:]
        for n in NAMES:
            if n != BENCH:
                curves[n][f"rsst_{kind}"] = curve(n, alt, base_cost)
    table, matrix = simplex_table(funds, cash, None, base_cost)               # the simplex from the base window and from each entry date
    by_start, entry = {}, {}
    for d in C.START_DATES:
        t, _ = simplex_table(funds, cash, d, base_cost)
        by_start[d] = {**plateau_summary(t), "n_nodes": int(len(t)), "rf0": plateau_summary(t, "sharpe_rf0")}
        f = funds.loc[d:]
        entry[d] = {"portfolio_sharpe": R5.headline(curve("NTSX4", f, base_cost), cash)["sharpe"],
                    "against_sharpe": R5.headline(curve("MF", f, base_cost), cash)["sharpe"]}
    out = {"window": [START, bench.index[-1].strftime("%Y-%m-%d")], "strategies": {}}

    def rerun(name):
        return lambda m: curve(name, funds, base_cost * m)

    for name in NAMES:
        eq = curves[name]["base"]
        item = {"headline": head(eq, cash, name), "stress": stress_returns(eq), "periods": periods(eq, bench, cash, name)}
        item["robustness"] = {v: R5.lite(c, bench, cash, name) for v, c in curves[name].items()}
        if name != BENCH:
            item["dual_vs_spy"] = R5.dual(item["headline"], bench_head)
            item["rolling_dual"] = {str(HORIZON): S5.rolling_dual(eq, bench, HORIZON)}
            item.update(lens(eq, bench))
        if name in GATED:
            g = run_gates(eq, config=META["validation"], pbo_returns=matrix.to_numpy(), seed=META["seed"], rerun=rerun(name))
            item["gates"] = {"passes": g["passes"], "overall_pass": g["overall_pass"], "detail": g["gates"]}
        out["strategies"][name] = item
    st = out["strategies"]
    calmars = [st[n]["headline"]["calmar"] for n in MIXES]
    out["dial"] = {"path": list(MIXES), "calmar_range": max(calmars) - min(calmars)}
    out["ntsx"] = {"by_start": entry}
    out["simplex"] = {"by_start": by_start, "base": plateau_summary(table),
                      "nodes": table[["GDE", "RSST", "ZROZ", "cagr", "max_drawdown", "sharpe"]].to_dict("records")}
    excess = lambda n: P3.excess_returns(curves[n]["base"], cash)  # noqa: E731
    out["h3_test"] = sharpe_diff(excess(CORE), excess(BENCH), seed=META["seed"])
    mixes = {m: curves[m]["base"] for m in MIXES}
    out["margin"] = {kind: margin_book_summary(mixes, financing(px, kind), cash, base_cost) for kind in SPREAD}
    out["rsst_proxy"] = {"construction": rsst_construction(px), "tracking": proxy_check(px)}
    out["long_window"] = long_window(px, er_pre, cash, base_cost)
    out["parity"] = {"post_43": parity_post_43(px, cash), "post_44": parity_post_44()}
    out["er_rule"] = {"rules": rules, "registered": META["costs"]["er_result"]}
    out["n_trials"], out["n_trials_family"] = META["n_trials"], META["n_trials_family"]
    out = _plain(out)
    out["verdicts"] = verdicts(out)
    return out, {"curves": curves, "bench": bench, "table": table, "by_start": by_start}


# ---- REPORT tables ---------------------------------------------------------------------------------

PCT, PCT2, SH = "{:.1%}", "{:.2%}", "{:.2f}"
LABEL = {"sharpe": "Sharpe", "cagr": "CAGR", "vol": "Vol", "max_drawdown": "Max DD", "calmar": "Calmar", "end_multiple": "End × start"}


def _cell(k: str, v) -> str:
    if v is None:
        return "—"
    return f"{v:.2f}" if k in ("sharpe", "calmar") else (f"{v:.1f}" if k == "end_multiple" else f"{v:.2%}")


def _w(w: dict) -> str:
    return " / ".join(f"{k} {w[k] * 100:g}" for k in w)


def headline_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Gross": v["headline"]["gross"], "CAGR": v["headline"]["cagr"], "Vol": v["headline"]["vol"],
             "Sharpe (excess of CASHX)": v["headline"]["sharpe"], "Sharpe (no risk-free)": v["headline"]["sharpe_rf0"],
             "Max DD": v["headline"]["max_drawdown"], "Calmar": v["headline"]["calmar"], "End × start": v["headline"]["end_multiple"]}
            for n, v in s["strategies"].items()]
    return markdown_table(rows, list(rows[0]), {"Gross": "{:.2f}x", "CAGR": PCT2, "Vol": PCT, "Sharpe (excess of CASHX)": SH,
                                                "Sharpe (no risk-free)": SH, "Max DD": PCT2, "Calmar": "{:.3f}", "End × start": "{:.1f}"})


def dial_table(s: dict) -> str:
    rows = [{"Mix": n, "Weights": _w(C.WEIGHTS[n]), "Gross": s["strategies"][n]["headline"]["gross"], "CAGR": s["strategies"][n]["headline"]["cagr"],
             "Max DD": s["strategies"][n]["headline"]["max_drawdown"], "Calmar": s["strategies"][n]["headline"]["calmar"],
             "Sharpe (excess)": s["strategies"][n]["headline"]["sharpe"]} for n in MIXES]
    return markdown_table(rows, list(rows[0]), {"Gross": "{:.3f}x", "CAGR": PCT2, "Max DD": PCT2, "Calmar": "{:.3f}", "Sharpe (excess)": "{:.3f}"})


def ntsx_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Weights": _w(C.WEIGHTS[n]), "Gross": s["strategies"][n]["headline"]["gross"], "CAGR": s["strategies"][n]["headline"]["cagr"],
             "Max DD": s["strategies"][n]["headline"]["max_drawdown"], "Calmar": s["strategies"][n]["headline"]["calmar"],
             "Sharpe (excess)": s["strategies"][n]["headline"]["sharpe"]} for n in ("MF", "NTSX4")]
    return markdown_table(rows, list(rows[0]), {"Gross": "{:.3f}x", "CAGR": PCT2, "Max DD": PCT2, "Calmar": "{:.3f}", "Sharpe (excess)": "{:.3f}"})


def ntsx_start_table(s: dict) -> str:
    rows = [{"Entry date": d, "Sharpe MF": v["against_sharpe"], "Sharpe NTSX4": v["portfolio_sharpe"],
             "MF higher": "yes" if v["against_sharpe"] > v["portfolio_sharpe"] else "no"} for d, v in s["ntsx"]["by_start"].items()]
    return markdown_table(rows, list(rows[0]), {"Sharpe MF": "{:.3f}", "Sharpe NTSX4": "{:.3f}"})


def dual_table(s: dict) -> str:
    rows = [{"Portfolio": n, "CAGR gap vs SPY (pp)": v["dual_vs_spy"]["cagr_gap"] * 100, "Max DD gap vs SPY (pp)": v["dual_vs_spy"]["drawdown_gap"] * 100,
             "Better CAGR": "yes" if v["dual_vs_spy"]["beats_cagr"] else "no", "Shallower DD": "yes" if v["dual_vs_spy"]["beats_drawdown"] else "no",
             "Both": "yes" if v["dual_vs_spy"]["dual"] else "no"} for n, v in s["strategies"].items() if n != BENCH]
    return markdown_table(rows, list(rows[0]), {"CAGR gap vs SPY (pp)": "{:+.2f}", "Max DD gap vs SPY (pp)": "{:+.2f}"})


def by_entry_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Entry dates": v["rolling_dual"]["10"]["n"], "Both criteria": v["rolling_dual"]["10"]["share"],
             "CAGR alone": v["rolling_dual"]["10"]["cagr_only"], "Drawdown alone": v["rolling_dual"]["10"]["drawdown_only"],
             "Neither": v["rolling_dual"]["10"]["neither"], "Better CAGR": v["rolling_dual"]["10"]["share_cagr"],
             "Shallower DD": v["rolling_dual"]["10"]["share_drawdown"]} for n, v in s["strategies"].items() if n != BENCH]
    return markdown_table(rows, list(rows[0]), {c: PCT for c in list(rows[0])[2:]})


def telltale_table(s: dict) -> str:
    rows = [{"Portfolio": n, "Windows": v["telltale"]["n_windows"], "Independent": v["telltale"]["independent"], "P(ratio > 1)": v["telltale"]["p_gt1"],
             "Median ratio": v["telltale"]["median"], "p10 ratio": v["telltale"]["p10"], "Excess / yr (median)": v["telltale"]["excess_ann_p50"]}
            for n, v in s["strategies"].items() if n != BENCH]
    return markdown_table(rows, list(rows[0]), {"P(ratio > 1)": PCT, "Median ratio": SH, "p10 ratio": SH, "Excess / yr (median)": PCT})


def stress_table(s: dict) -> str:
    rows = [{"Period": p, **{n: s["strategies"][n]["stress"][p] for n in NAMES}} for p in META["bars"]["stress"]]
    return markdown_table(rows, list(rows[0]), {n: "{:.0%}" for n in NAMES})


def periods_table(s: dict) -> str:
    labels = {"full": "Full window", "since_2010": "Since 2010-01-01", "to_post_43": "To 2026-05-21 (post 43's window)"}
    rows = []
    for n, v in s["strategies"].items():
        for key, label in labels.items():
            h = v["headline"] if key == "full" else v["periods"][key]
            d = (v["dual_vs_spy"] if key == "full" else h.get("dual_vs_spy")) if n != BENCH else None
            rows.append({"Portfolio": n, "Window": label, "CAGR": h["cagr"], "Sharpe (excess)": h["sharpe"], "Max DD": h["max_drawdown"],
                         "Both vs SPY": "—" if d is None else ("yes" if d["dual"] else "no")})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT})


def robustness_table(s: dict) -> str:
    rows = []
    for n, v in s["strategies"].items():
        if n not in ("GH", "BAL", "MF", "CORE", "NTSX4", "SPY"):
            continue
        for k, r in v["robustness"].items():
            d = r.get("dual_vs_spy")
            rows.append({"Portfolio": n, "Variant": k, "CAGR": r["cagr"], "Sharpe (excess)": r["sharpe"], "Max DD": r["max_drawdown"],
                         "10y 5th pct": r["rolling_10y_p5"], "Both vs SPY": "—" if d is None else ("yes" if d["dual"] else "no")})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT, "Sharpe (excess)": SH, "Max DD": PCT, "10y 5th pct": PCT})


def gates_table(s: dict) -> str:
    names = list(s["strategies"]["CORE"]["gates"]["passes"])
    rows = [{"Portfolio": n, **{g: "pass" if v["gates"]["passes"][g] else "fail" for g in names},
             "Required 5": "pass" if v["gates"]["overall_pass"] else "fail"} for n, v in s["strategies"].items() if "gates" in v]
    return markdown_table(rows, list(rows[0]))


def dsr_table(s: dict) -> str:
    rows = [{"Portfolio": n, "n (family, with the legacy rejections)": v["gates"]["detail"]["dsr"]["n_trials_family"],
             "DSR p (family)": v["gates"]["detail"]["dsr"]["p_value_family"], "DSR p (program)": v["gates"]["detail"]["dsr"]["p_value_program"],
             "PBO (231 nodes)": v["gates"]["detail"]["pbo"]["pbo"]} for n, v in s["strategies"].items() if "gates" in v]
    return markdown_table(rows, list(rows[0]), {"DSR p (family)": "{:.3f}", "DSR p (program)": "{:.3f}", "PBO (231 nodes)": "{:.3f}"})


def verdict_table(s: dict) -> str:
    st, v, t, m = s["strategies"], s["verdicts"], s["h3_test"], s["margin"]["base"]
    h = {n: st[n]["headline"] for n in NAMES}
    wins = sum(d["against_sharpe"] > d["portfolio_sharpe"] for d in s["ntsx"]["by_start"].values())
    inn = sum(d["core_in"] for d in s["simplex"]["by_start"].values())
    d3 = st[CORE]["dual_vs_spy"]
    sh = lambda mix: " → ".join(f"{m['accounts'][mix][str(x)]['sharpe']:.3f}" for x in LEVELS)  # noqa: E731
    called = lambda L, mm: sum(m["calls"][x][str(L)][str(mm)]["path"]["call_date"] is not None for x in MIXES)  # noqa: E731
    rows = [{"Hypothesis": "H1 the dial: CAGR down, drawdown shallower at each step GH → BAL → MF, Calmar range <= 0.05",
             "Measured": "CAGR " + " → ".join(f"{h[n]['cagr']:.2%}" for n in MIXES) + "; max DD " + " → ".join(f"{h[n]['max_drawdown']:.1%}" for n in MIXES)
             + f"; Calmar range {s['dial']['calmar_range']:.3f}", "Result": "pass" if v["H1"] else "fail"},
            {"Hypothesis": "H2 NTSX4 below MF on CAGR and Sharpe, drawdown not shallower by more than 1 pp, MF's Sharpe higher in >= 6 of 8 entry dates",
             "Measured": f"CAGR {h['NTSX4']['cagr']:.2%} vs {h['MF']['cagr']:.2%}; Sharpe {h['NTSX4']['sharpe']:.3f} vs {h['MF']['sharpe']:.3f}; max DD "
             f"{h['NTSX4']['max_drawdown']:.1%} vs {h['MF']['max_drawdown']:.1%}; MF higher in {wins} of 8", "Result": "pass" if v["H2"] else "fail"},
            {"Hypothesis": "H3 CORE beats SPY on CAGR and max drawdown and the paired Sharpe test has p < 0.05", "Measured":
             f"CAGR {d3['cagr_gap'] * 100:+.2f} pp, max DD {d3['drawdown_gap'] * 100:+.2f} pp; Sharpe diff {t['diff']:+.3f}, p = {t['p_jkm']:.4f} "
             f"(Jobson-Korkie-Memmel), {1 - t['p_diff_pos']:.4f} (bootstrap)", "Result": "pass" if v["H3"] else "fail"},
            {"Hypothesis": "H4 CORE within 95% of the best simplex Sharpe at all 8 entry dates", "Measured": f"in the plateau at {inn} of 8", "Result": "pass" if v["H4"] else "fail"},
            {"Hypothesis": "H5 Sharpe falls at every step of account leverage 1 → 2", "Measured": "; ".join(f"{x} {sh(x)}" for x in MIXES),
             "Result": "pass" if v["H5"] else "fail"},
            {"Hypothesis": "H6 monthly-reset account called at 1.5x / 50% and 1.75x / 25% in all three mixes, not at 1.25x", "Measured":
             f"called at 1.5x/50%: {called(1.5, 0.5)} of 3; 1.75x/25%: {called(1.75, 0.25)} of 3; 1.25x: " + ", ".join(f"{called(1.25, mm)} of 3 at {mm:.0%}" for mm in MAINT),
             "Result": "pass" if v["H6"] else "fail"}]
    return markdown_table(rows, list(rows[0]))


def simplex_table_md(s: dict) -> str:
    rows = [{"Entry date": d, "Best Sharpe": v["max"], "Best weights (GDE / RSST / ZROZ)": f"{v['argmax']['GDE'] * 100:.0f} / {v['argmax']['RSST'] * 100:.0f} / {v['argmax']['ZROZ'] * 100:.0f}",
             "Plateau nodes": v["plateau_n"], "CORE Sharpe": v["core_sharpe"], "CORE / best": v["core_ratio"], "CORE in plateau": "yes" if v["core_in"] else "no"}
            for d, v in s["simplex"]["by_start"].items()]
    b = s["simplex"]["base"]
    rows.append({"Entry date": "base window", "Best Sharpe": b["max"], "Best weights (GDE / RSST / ZROZ)": f"{b['argmax']['GDE'] * 100:.0f} / {b['argmax']['RSST'] * 100:.0f} / {b['argmax']['ZROZ'] * 100:.0f}",
                 "Plateau nodes": b["plateau_n"], "CORE Sharpe": b["core_sharpe"], "CORE / best": b["core_ratio"], "CORE in plateau": "yes" if b["core_in"] else "no"})
    return markdown_table(rows, list(rows[0]), {"Best Sharpe": "{:.3f}", "CORE Sharpe": "{:.3f}", "CORE / best": "{:.3f}"})


def simplex_convention_table(s: dict) -> str:
    """Diagnostic added after the first validation round: the plateau by entry date under both Sharpe conventions, on the rebuilt
    series and on the post's proxies (parity). Not a trial: the same simplex, another way of reading its Sharpe."""
    par = s["parity"]["post_43"]["simplex"]["by_start"]
    yn = lambda x: "yes" if x else "no"  # noqa: E731
    rows = []
    for d, v in s["simplex"]["by_start"].items():
        rows.append({"Entry date": d, "Rebuilt, excess (registered): CORE / best": v["core_ratio"], "in plateau": yn(v["core_in"]),
                     "Rebuilt, no risk-free: CORE / best": v["rf0"]["core_ratio"], "in plateau (rf0)": yn(v["rf0"]["core_in"]),
                     "Parity, no risk-free: CORE / best": par[d]["rf0"]["core_ratio"], "in plateau (parity rf0)": yn(par[d]["rf0"]["core_in"]),
                     "Parity, excess: CORE / best": par[d]["excess"]["core_ratio"], "in plateau (parity excess)": yn(par[d]["excess"]["core_in"])})
    return markdown_table(rows, list(rows[0]), {c: "{:.3f}" for c in list(rows[0]) if "CORE / best" in c})


def margin_table(s: dict) -> str:
    rows = []
    for kind, label in (("base", "CASHX + 2%"), ("variant", "EFFRX + 1.5%")):
        for mix in MIXES:
            for L in LEVELS:
                a = s["margin"][kind]["accounts"][mix][str(L)]
                rows.append({"Financing": label, "Mix": mix, "Account leverage": L, "Gross": a["gross"], "CAGR": a["cagr"], "Max DD": a["max_drawdown"],
                             "Sharpe (excess)": a["sharpe"], "Sharpe (no risk-free)": a["sharpe_rf0"]})
    return markdown_table(rows, list(rows[0]), {"Account leverage": "{:.2f}x", "Gross": "{:.2f}x", "CAGR": PCT, "Max DD": PCT, "Sharpe (excess)": SH, "Sharpe (no risk-free)": SH})


def calls_path_table(s: dict) -> str:
    rows = []
    for mix in MIXES:
        for L in LEVERAGE:
            c = s["margin"]["base"]["calls"][mix][str(L)]
            row = {"Mix": mix, "Account leverage": L, "Max DD with reset": s["margin"]["base"]["accounts"][mix][str(L)]["max_drawdown"],
                   "Worst drop in a month": s["margin"]["base"]["worst_month_drop"][mix], "Lowest equity / assets": c[str(MAINT[0])]["path"]["min_ratio"]}
            for mm in MAINT:
                row[f"Called at {mm:.0%}"] = c[str(mm)]["path"]["call_date"] or "no"
            rows.append(row)
    return markdown_table(rows, list(rows[0]), {"Account leverage": "{:.2f}x", "Max DD with reset": PCT, "Worst drop in a month": PCT, "Lowest equity / assets": "{:.3f}"})


def calls_heuristic_table(s: dict) -> str:
    rows = []
    for L in LEVERAGE:
        for mm in MAINT:
            row = {"Account leverage": L, "Maintenance": mm, "Drop that calls": s["margin"]["base"]["calls"]["GH"][str(L)][str(mm)]["call_drop"]}
            for mix in MIXES:
                c = s["margin"]["base"]["calls"][mix][str(L)][str(mm)]
                row[f"{mix}: post's rule"] = "called" if c["heuristic_called"] else "safe"
                row[f"{mix}: loan held"] = c["held"]["call_date"] or "no"
            rows.append(row)
    return markdown_table(rows, list(rows[0]), {"Account leverage": "{:.2f}x", "Maintenance": "{:.0%}", "Drop that calls": PCT})


def held_outcome_table(s: dict) -> str:
    rows = []
    for mix in MIXES:
        for L in LEVERAGE:
            for mm in MAINT:
                c = s["margin"]["base"]["calls"][mix][str(L)][str(mm)]["held"]
                r = c["realized"]
                if r is not None:
                    rows.append({"Mix": mix, "Account leverage": L, "Maintenance": mm, "Called": c["call_date"], "Lowest equity / assets": c["min_ratio"],
                                 "Account CAGR, whole window": None if r["wiped_out"] else r["cagr"], "Max DD": None if r["wiped_out"] else r["max_drawdown"],
                                 "End × start": None if r["wiped_out"] else r["end_multiple"]})
    return markdown_table(rows, list(rows[0]), {"Account leverage": "{:.2f}x", "Maintenance": "{:.0%}", "Lowest equity / assets": "{:.3f}", "Account CAGR, whole window": PCT,
                                                "Max DD": PCT, "End × start": "{:.1f}"}) if rows else "No loan held without reset is called."


def rsst_construction_table(s: dict) -> str:
    c = s["rsst_proxy"]["construction"]
    rows = [{"Measure": "Betas on SPYSIM / DBMFSIM / KMLMSIM (excess of cash)", "Value": " / ".join(f"{c['betas'][k]:.3f}" for k in ("SPYSIM", "DBMFSIM", "KMLMSIM"))},
            {"Measure": "R2 of the regression (all three legs)", "Value": f"{c['r2']:.3f}"},
            {"Measure": "R2 of the managed-futures part alone", "Value": f"{c['r2_mf_part_only']:.2f}"},
            {"Measure": "Correlation with the post's raw formula (lag -1 / 0 / +1)", "Value": f"{c['lag_corr']['minus_1']:.3f} / {c['corr_with_raw_formula']:.3f} / {c['lag_corr']['plus_1']:.3f}"},
            {"Measure": "Mean residual against the raw formula (% a year)", "Value": f"{c['residual_vs_raw_formula']['mean_per_year'] * 100:+.2f}"},
            {"Measure": "Mean residual against the formula less 2% a year (% a year)", "Value": f"{c['residual_vs_post_formula_minus_2pct']['mean_per_year'] * 100:+.2f}"},
            {"Measure": "Daily standard deviation of the residual (raw formula)", "Value": f"{c['residual_vs_raw_formula']['daily_sd']:.2%}"},
            {"Measure": f"CAGR RSSTSIM / SPYSIM, {c['from']} to {c['to']}", "Value": f"{c['cagr']['RSSTSIM']:.2%} / {c['cagr']['SPYSIM']:.2%}"}]
    return markdown_table(rows, list(rows[0]))


def proxy_table(s: dict) -> str:
    rows = [{"RSST stand-in": k, "From": v["from"], "Sessions": v["n"], "Correlation": v["corr"], "CAGR RSST": v["cagr_real"], "CAGR stand-in": v["cagr_sim"],
             "Tracking error (daily)": v["tracking_error"], "Tracking error (monthly)": v["tracking_error_monthly"]} for k, v in s["rsst_proxy"]["tracking"].items()]
    return markdown_table(rows, list(rows[0]), {"Correlation": "{:.4f}", "CAGR RSST": PCT2, "CAGR stand-in": PCT2, "Tracking error (daily)": PCT2,
                                                "Tracking error (monthly)": PCT2})


def er_table(s: dict) -> str:
    rows = [{"Fund": f, "ER (% a year)": r["er"], "Overlap from": r["overlap_from"], "Correlation": r["corr"], "CAGR gap (sim − fund)": r["cagr_gap"],
             "Identical": "yes" if r["identical"] else "no", "Paid before launch (% a year)": r["deducted"]} for f, r in s["er_rule"]["rules"].items()]
    return markdown_table(rows, list(rows[0]), {"ER (% a year)": "{:.2f}", "Correlation": "{:.4f}", "CAGR gap (sim − fund)": PCT2, "Paid before launch (% a year)": "{:.2f}"})


def long_window_table(s: dict) -> str:
    w = s["long_window"]["portfolios"]
    rows = [{"Portfolio": n, "CAGR": v["headline"]["cagr"], "Max DD": v["headline"]["max_drawdown"], "Sharpe (excess)": v["headline"]["sharpe"],
             "Both vs SPY": "—" if n == BENCH else ("yes" if v["dual_vs_spy"]["dual"] else "no"),
             "10y both-criteria share": None if n == BENCH else v["rolling_dual"]["10"]["share"]} for n, v in w.items()]
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "Max DD": PCT2, "Sharpe (excess)": "{:.3f}", "10y both-criteria share": PCT})


def parity_dial_table(s: dict) -> str:
    rows = []
    p43 = s["parity"]["post_43"]["portfolios"]
    keys = ("cagr", "max_drawdown", "sharpe", "calmar", "end_multiple")
    for n in ("GH", "BAL", "MF", "NTSX4", "SPY"):
        h, within_ = p43[n]["headline"], p43[n]["within_tolerance"]
        rb, full = s["strategies"][n]["periods"]["to_post_43"], s["strategies"][n]["headline"]
        for k, p in zip(keys, POST43[n]):
            src = "sharpe_rf0" if k == "sharpe" else k                      # the post's Sharpe has no risk-free rate
            rows.append({"Portfolio": n, "Metric": LABEL[k], "Post's number": _cell(k, p), "Parity": _cell(k, h[k]),
                         "Within": ("yes" if within_[k] else "no") if k in within_ else "—",
                         "Rebuilt (same window)": _cell(k, rb[src]), "Rebuilt to 2026-11-27": _cell(k, full[src])})
    return markdown_table(rows, list(rows[0]))


def parity_comments_table(s: dict) -> str:
    rows = []
    p43 = s["parity"]["post_43"]["portfolios"]
    for n in ("CORE", "GDE100", "SPY"):
        h, within_ = p43[n]["headline"], p43[n]["within_tolerance_44"]
        for k, p in zip(KEYS, POST44_COMMENTS[n]):
            rows.append({"Portfolio": "100% GDE" if n == "GDE100" else n, "Metric": LABEL[k], "Post's number": _cell(k, p), "Parity": _cell(k, h[k]),
                         "Within": "yes" if within_[k] else "no"})
    return markdown_table(rows, list(rows[0]))


def parity_simplex_table(s: dict) -> str:
    p = s["parity"]["post_43"]["simplex"]
    post = p["post"]
    wt = lambda a: f"{a['GDE'] * 100:.0f} / {a['RSST'] * 100:.0f} / {a['ZROZ'] * 100:.0f}"  # noqa: E731
    rows = [{"Measure": "Plateau nodes (95% of the best, Sharpe with no risk-free)", "Post": post["plateau"], "Parity": p["plateau_n"]},
            {"Measure": "Best weights (GDE / RSST / ZROZ)", "Post": wt(post["argmax"]), "Parity": wt(p["argmax"])},
            {"Measure": "Best Sharpe", "Post": f"{post['argmax_sharpe']:.3f}", "Parity": f"{p['max']:.3f}"},
            {"Measure": "CORE's Sharpe", "Post": f"{post['core_sharpe']:.3f}", "Parity": f"{p['core_sharpe']:.3f}"},
            {"Measure": "Plateau nodes, Sharpe in excess of CASHX", "Post": None, "Parity": p["excess"]["plateau_n"]}]
    return markdown_table(rows, list(rows[0]))


def parity_margin_table(s: dict) -> str:
    rows = []
    m = s["parity"]["post_43"]["margin"]
    for mix in MIXES:
        cagr, mdd, sh = POST43_MARGIN[mix]
        for i, L in enumerate(LEVELS):
            g = m[mix][str(L)]
            w = within(g, (cagr[i], mdd[i]), ("cagr", "max_drawdown"))
            rows.append({"Mix": mix, "Account leverage": L, "Post CAGR": cagr[i], "Parity CAGR": g["cagr"], "CAGR within": "yes" if w["cagr"] else "no",
                         "Post max DD": mdd[i], "Parity max DD": g["max_drawdown"], "Max DD within": "yes" if w["max_drawdown"] else "no",
                         "Parity gross": g["gross"], "Rebuilt CAGR": s["margin"]["base"]["accounts"][mix][str(L)]["cagr"],
                         "Rebuilt max DD": s["margin"]["base"]["accounts"][mix][str(L)]["max_drawdown"]})
    return markdown_table(rows, list(rows[0]), {"Account leverage": "{:.2f}x", "Post CAGR": PCT, "Parity CAGR": PCT, "Post max DD": "{:.0%}", "Parity max DD": "{:.1%}",
                                                "Parity gross": "{:.2f}x", "Rebuilt CAGR": PCT, "Rebuilt max DD": "{:.1%}"})


def parity_margin_sharpe_table(s: dict) -> str:
    m = s["parity"]["post_43"]["margin"]
    rows = [{"Mix": mix, "Post Sharpe 1x → 2x": "—" if POST43_MARGIN[mix][2] is None else f"{POST43_MARGIN[mix][2][0]:.2f} → {POST43_MARGIN[mix][2][1]:.2f}",
             "Parity Sharpe 1x → 2x (no risk-free)": f"{m[mix]['1.0']['sharpe_rf0']:.3f} → {m[mix]['2.0']['sharpe_rf0']:.3f}",
             "Parity Sharpe 1x → 2x (excess)": f"{m[mix]['1.0']['sharpe_excess']:.3f} → {m[mix]['2.0']['sharpe_excess']:.3f}",
             "Post gross at 1.5x": POST43_GROSS_15[mix], "Parity gross at 1.5x": m[mix]["1.5"]["gross"]} for mix in MIXES]
    return markdown_table(rows, list(rows[0]), {"Post gross at 1.5x": "{:.2f}x", "Parity gross at 1.5x": "{:.2f}x"})


def parity_44_table(s: dict) -> str:
    rows = []
    for name, post in POST44.items():
        h, within_ = s["parity"]["post_44"][name]["headline"], s["parity"]["post_44"][name]["within_tolerance"]
        for k, p in zip(KEYS, post):
            rows.append({"Row": name, "Metric": LABEL[k], "Post's number": _cell(k, p), "Parity": _cell(k, h[k]), "Within": "yes" if within_[k] else "no"})
    return markdown_table(rows, list(rows[0]))


def parity_44_rebuilt_table(s: dict) -> str:
    rows = []
    for name, port in (("RSST40/GDE35/ZROZ25", "CORE"), ("RSST25/GDE45/ZROZ30", "ARGMAX"), ("RSST25/NTSX25/GDE25/ZROZ25", "NTSX4")):
        post, w = POST44[name], s["long_window"]["portfolios"][port]
        for k, p in zip(KEYS, post):
            rows.append({"Row": name, "Metric": LABEL[k], "Post's number": _cell(k, p), "Rebuilt, 1987-12-31 to 2026-06-10": _cell(k, w["to_post_44"][k]),
                         "Rebuilt, to 2026-11-27": _cell(k, w["headline"][k])})
    return markdown_table(rows, list(rows[0]))


def rsst_alt_table(s: dict) -> str:
    rows = []
    for n in ("GH", "BAL", "MF", "CORE", "NTSX4"):
        for k, label in (("base", "RSSTSIM (base)"), ("rsst_post_formula", "post formula, 2% a year"), ("rsst_kmlm", "study static-leverage/002 proxy"), ("rsst_rsstsim_er", "RSSTSIM less 0.99%")):
            r = s["strategies"][n]["robustness"][k]
            rows.append({"Portfolio": n, "RSST before 2023-09-06": label, "CAGR": r["cagr"], "Max DD": r["max_drawdown"], "Sharpe (excess)": r["sharpe"],
                         "Both vs SPY": "yes" if r["dual_vs_spy"]["dual"] else "no"})
    return markdown_table(rows, list(rows[0]), {"CAGR": PCT2, "Max DD": PCT2, "Sharpe (excess)": "{:.3f}"})


TABLES = (headline_table, dial_table, ntsx_table, ntsx_start_table, dual_table, by_entry_table, telltale_table, stress_table, periods_table, robustness_table,
          gates_table, dsr_table, verdict_table, simplex_table_md, simplex_convention_table, margin_table, calls_path_table, calls_heuristic_table, held_outcome_table,
          rsst_construction_table, proxy_table, er_table, long_window_table, parity_dial_table, parity_comments_table, parity_simplex_table,
          parity_margin_table, parity_margin_sharpe_table, parity_44_table, parity_44_rebuilt_table, rsst_alt_table)


# ---- figures ---------------------------------------------------------------------------------------

def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    curves, bench, table = extra["curves"], extra["bench"], extra["table"]
    sub = "Rebuilt: fund series spliced onto simulations, RSSTSIM before 2023, monthly rebalancing, 5 bps a side"
    show = ["GH", "BAL", "MF", "CORE", "NTSX4", BENCH]
    eq = pd.DataFrame({n: curves[n]["base"] for n in show})
    charts.save(charts.line(eq / eq.iloc[0], title="Growth of 1, 2000-2026", log=True, benchmark=BENCH, y_title="growth of 1 (log)", x_title="date", subtitle=sub),
                ASSETS / "fig01-dial-equity.png")
    pts = pd.concat([pd.DataFrame({"name": "", "cagr": table["cagr"] * 100, "depth": -table["max_drawdown"] * 100, "group": "231 simplex nodes (5% steps)"}),
                     pd.DataFrame({"name": [n for n in NAMES if n != BENCH and n not in ("NO_ZROZ", "EW")] + [BENCH],
                                   "cagr": [s["strategies"][n]["headline"]["cagr"] * 100 for n in NAMES if n not in ("NO_ZROZ", "EW")],
                                   "depth": [-s["strategies"][n]["headline"]["max_drawdown"] * 100 for n in NAMES if n not in ("NO_ZROZ", "EW")],
                                   "group": ["named portfolios"] * 6 + ["SPY"]})], ignore_index=True)
    fig = charts.scatter(pts, x="depth", y="cagr", label="name", color="group", title="CAGR against maximum drawdown, full window",
                         subtitle="Each dot is a GDE / RSST / ZROZ mix; up and to the left of SPY's dashed lines beats it on both criteria",
                         x_title="maximum drawdown (%, deeper to the right)", y_title="CAGR (%)")
    spy = pts[pts["group"] == "SPY"].iloc[0]
    fig.add_hline(y=spy["cagr"], line_dash="dash", line_color="#444444")
    fig.add_vline(x=spy["depth"], line_dash="dash", line_color="#444444")
    charts.save(fig, ASSETS / "fig02-cagr-vs-drawdown.png")
    # the simplex as a grid of GDE (rows) by RSST (columns), ZROZ the rest; markers say what each cell is, never only its shade
    step = META["bars"]["h4"]["grid_step"]
    grid = table.assign(g=(table["GDE"] / step).round().astype(int), r=(table["RSST"] / step).round().astype(int))
    z = grid.pivot(index="g", columns="r", values="sharpe").sort_index()
    z.index, z.columns = [f"{i * step:.0%}" for i in z.index], [f"{i * step:.0%}" for i in z.columns]
    plate = C.plateau(table["sharpe"], META["bars"]["h4"]["plateau_frac"])
    best = table["sharpe"].idxmax()
    core = table.index[(table[["GDE", "RSST", "ZROZ"]].sub(pd.Series(C.WEIGHTS["CORE"])).abs() < 1e-9).all(axis=1)][0]
    mark = pd.Series("", table.index)
    mark[plate] = "●"
    mark[best] = "◆"
    mark[core] = "★"
    txt = grid.assign(t=mark.to_numpy()).pivot(index="g", columns="r", values="t").sort_index()
    txt.index, txt.columns = z.index, z.columns
    fig = charts.heatmap(z, text=txt.fillna(""), title="Sharpe over the 5% simplex, full window",
                         subtitle="Rows GDE weight, columns RSST weight, ZROZ the rest. ● plateau (>= 95% of the best), ◆ best node, ★ the 35/40/25 core; darker is higher")
    fig.update_xaxes(title_text="RSST weight")
    fig.update_yaxes(title_text="GDE weight")
    charts.save(fig, ASSETS / "fig03-simplex-sharpe.png")
    bs = s["simplex"]["by_start"]
    ratio = pd.DataFrame({"CORE Sharpe / best simplex Sharpe": [bs[d]["core_ratio"] for d in bs]}, index=list(bs))
    fig = charts.bar(ratio, title="The core against the best node, by entry date", value_format="{:.3f}", y_title="ratio",
                     subtitle="Bars at or above the dashed line (0.95) are inside the plateau")
    fig.add_hline(y=META["bars"]["h4"]["plateau_frac"], line_dash="dash", line_color="#444444")
    fig.update_yaxes(range=[0.8, 1.02])
    charts.save(fig, ASSETS / "fig04-plateau-by-start.png")
    acc = s["margin"]["base"]["accounts"]
    rows = [{"mix": mix, "label": f"{L:g}x", "sharpe": acc[mix][str(L)]["sharpe"], "depth": -acc[mix][str(L)]["max_drawdown"] * 100} for mix in MIXES for L in LEVELS]
    fig = charts.scatter(pd.DataFrame(rows), x="depth", y="sharpe", label="label", color="mix", title="Account margin: Sharpe against maximum drawdown",
                         subtitle="Each mix at account leverage 1x to 2x, monthly reset, financing at CASHX + 2%; to the right is a deeper drawdown",
                         x_title="maximum drawdown (%, deeper to the right)", y_title="Sharpe (excess of CASHX)")
    charts.save(fig, ASSETS / "fig05-margin-sharpe-drawdown.png")
    calls = s["margin"]["base"]
    cols = {f"drop that calls at {mm:.0%} maintenance": [C.call_drop(L, mm) for L in LEVERAGE] for mm in MAINT}
    cols["worst drop in a month (GH)"] = [-calls["worst_month_drop"]["GH"]] * len(LEVERAGE)
    cols["max drawdown with monthly reset (GH)"] = [-calls["accounts"]["GH"][str(L)]["max_drawdown"] for L in LEVERAGE]
    cols["max drawdown with monthly reset (MF)"] = [-calls["accounts"]["MF"][str(L)]["max_drawdown"] for L in LEVERAGE]
    charts.save(charts.line(pd.DataFrame(cols, index=LEVERAGE), title="Margin calls: the drop that calls against what the mixes lose", percent=True, dashes=True,
                            y_title="drop in assets (positive)", x_title="account leverage", subtitle="A mix is called when its drop since the last reset passes the drop that calls"),
                ASSETS / "fig06-margin-calls.png")
    uw = eq / eq.cummax() - 1
    charts.save(charts.line(uw, title="Drawdown from the previous peak", percent=True, benchmark=BENCH, y_title="drawdown", x_title="date", subtitle=sub),
                ASSETS / "fig07-underwater.png")


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, np.floating)):
        return o.item()
    if isinstance(o, datetime.date):
        return o.isoformat()
    return o


def main() -> None:
    summary, extra = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    figures(summary, extra)
    print("\n\n".join(t(summary) for t in TABLES))


if __name__ == "__main__":
    main()
