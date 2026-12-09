"""Study static-leverage/005: bitcoin, small-cap value and momentum satellites on the B4 stack, and the legacy tail rule on a paired Monte Carlo.

`uv run python studies/static-leverage/005-satellites-btc-scv-momentum/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, weights, expense
ratios and the family come from meta.yaml, written before the first run. The legs are the real funds spliced onto their stand-ins (core.build_legs);
the portfolios are rebalanced monthly at 5 bps a side. The parity version runs the post's own components through the reference engine.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store
from oq_tools.core import backtest
from oq_tools.core.backtest import load_prices, stats
from oq_tools.core.relative import relative_equity, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.bootstrap import sharpe_diff
from oq_tools.validation.gates import REQUIRED, run_gates

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C9, C10 = C.load_009(), C.load_010()
BARS, SEED = META["bars"], META["seed"]
COST = META["costs"]["base_bps"] / 10_000
INITIAL = 10_000.0
BOOT = BARS["bootstrap"]
MC = META["montecarlo"]
TICKERS = list(META["datasets"]["tickers"])
LAST = str(META["datasets"]["last_session"])
FACTOR_END = "2026-09-30"
MTUM_ER = 0.0015                                           # a year; the proxy of the post's MTUMSIM (meta: parity.post.components.MOM)
WIN = {k: [str(d) for d in META["windows"][k]] for k in ("btc", "no_btc", "post_2010", "post_btc", "post_2000")}
SUBS = {k: [str(d) for d in v] for k, v in META["windows"]["sub_periods"].items()}
HIST = list(C.WEIGHTS)                                     # the sixteen historical portfolios
NO_BTC = [n for n, w in C.WEIGHTS.items() if "BTC" not in w]
KEY = ("SPY", "B4", "B4_BTC5", "SAT", "SAT_ZROZ", "FAC")
GATE_NAMES = ("B4", "B4_BTC5", "SAT", "FAC", "F5", "SPY")
SCENARIOS = ("S1", "S2", "S3", "S4", "S5")
EQUITY_BETA = {"NTSX": 0.9, "GDE": 0.9, "RSST": 1.0, "SCV": 1.0, "MOM": 1.0}      # the joint crash of S4: the beta of each equity leg


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


# ---- the series ------------------------------------------------------------------------------------

def prices() -> pd.DataFrame:
    return load_prices(TICKERS).loc[:LAST]


def build(px: pd.DataFrame, mom: pd.Series) -> dict:
    """The legs and their variants (the base, the SPMO proxy with its alpha, the RSST stand-in of study static-leverage/002, bitcoin without the fee), the fits of the momentum proxies."""
    spy = px["SPYSIM"].dropna().loc[C.FROM:]
    fits = {}
    for f in ("SPMO", "MTUM"):
        r = px[f].dropna()
        fits[f] = C10.fit(spy, r, mom, str((r.index[0] + pd.Timedelta(days=1)).date()), FACTOR_END)
    base_raw = C.build_legs(px, mom, fits["SPMO"])
    base, filled = C.on_sessions(base_raw)
    variants = {"base": base,
                "mom_alpha": C.on_sessions(C.build_legs(px, mom, fits["SPMO"], mom_alpha=True))[0],
                "rsst_kmlm": C.on_sessions(C.build_legs(px, mom, fits["SPMO"], rsst="kmlm"))[0],
                "btc_no_fee": C.on_sessions(C.build_legs(px, mom, fits["SPMO"], btc_fee=False))[0]}
    return {"spy": spy, "cash": px["CASHX"].dropna(), "gold": px["GLDSIM"].dropna().pct_change(), "legs": variants, "raw": base_raw, "filled": filled, "fits": fits, "mom": mom}


def cut(df: pd.DataFrame, a: str, b: str, cols=None) -> pd.DataFrame:
    """The columns on [a, b] rebased to 1 on the window's first session, which every column must have."""
    q = df.loc[a:b] if cols is None else df.loc[a:b, list(cols)]
    if q.iloc[0].isna().any():
        raise ValueError(f"no price on the first session {q.index[0].date()} of {a}..{b} for {q.iloc[0][q.iloc[0].isna()].index.tolist()}")
    return q / q.iloc[0]


def cagr(level: pd.Series) -> float:
    return float((level.iloc[-1] / level.iloc[0]) ** (365.25 / (level.index[-1] - level.index[0]).days) - 1)


def headline(level: pd.Series, cash: pd.Series) -> dict:
    """CAGR, volatility, maximum drawdown (daily), the Sharpe in excess of CASHX from month-end returns (the registered one) and from daily returns, Calmar, the growth of 1."""
    eq = INITIAL * level
    rf = cash.reindex(eq.index).ffill().pct_change().to_numpy()[1:]
    st = stats(eq, float(eq.iloc[-1]), rf, float(eq.iloc[0]))
    out = {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100, "sharpe": C.sharpe_monthly(level, cash), "sharpe_daily": float(st["sharpe"]),
           "calmar": float(st["calmar"]), "end_multiple": float(eq.iloc[-1] / eq.iloc[0])}
    if len(level) > 5 * C.TRADING_DAYS:
        out["worst_5y"] = C10.worst_window(level, 5)
    return out


def curves(names, a: str, b: str, legs: pd.DataFrame, cost: float = COST, d1: bool = False, freq: str = "M") -> pd.DataFrame:
    """The levels (1 on the window's first session) of the portfolios `names` over [a, b]; SPY is the buy-and-hold leg, the others restore their weights each `freq`."""
    out = {}
    for n in names:
        w = C.WEIGHTS.get(n) or C.F5_GRID[n]
        lv = cut(legs, a, b, list(w))
        if n == "SPY":
            out[n] = lv["SPY"]
        else:
            eq = C.simulate_portfolio(w, lv, cost, freq=freq, d1=d1, initial=INITIAL)
            out[n] = eq / eq.iloc[0]
    return pd.DataFrame(out)


def heads(df: pd.DataFrame, cash: pd.Series) -> dict:
    return {"window": [str(df.index[0].date()), str(df.index[-1].date())], "years": round((df.index[-1] - df.index[0]).days / 365.25, 2),
            "headline": {n: headline(df[n], cash) for n in df}, "recovery": {n: C10.recovery_years(df[n]) for n in df},
            "calendar": {n: {str(y): float(v) for y, v in C10.calendar_returns(df[n]).items()} for n in df}}


def boot(a: pd.Series, b: pd.Series) -> dict:
    return C10.cagr_diff_bootstrap(a.pct_change().dropna(), b.pct_change().dropna(), BOOT["block_mean"], BOOT["draws"], SEED)


def sharpe_pair(a: pd.Series, b: pd.Series, cash: pd.Series) -> dict:
    ex = lambda x: x.pct_change() - cash.reindex(x.index).ffill().pct_change()  # noqa: E731
    return sharpe_diff(ex(a).dropna(), ex(b).dropna(), seed=SEED)


def pairs_block(df: pd.DataFrame, cash: pd.Series, pairs) -> dict:
    out = {}
    for a, b in pairs:
        if a in df and b in df:
            out[f"{a}>{b}"] = {**boot(df[a], df[b]), "sharpe_daily": {k: v for k, v in sharpe_pair(df[a], df[b], cash).items() if k in ("sharpe_s", "sharpe_b", "diff", "p_diff_pos", "ci95")}}
    return out


# ---- blocks ----------------------------------------------------------------------------------------

def data_block(px: pd.DataFrame, b: dict) -> dict:
    first = {t: str(px[t].dropna().index[0].date()) for t in TICKERS}
    sessions = {k: int(len(cut(b["legs"]["base"], *WIN[k], ["SPY"]))) for k in ("btc", "no_btc", "post_2010", "post_btc", "post_2000")}
    return {"first_date": first, "last_date": {t: str(px[t].dropna().index[-1].date()) for t in TICKERS}, "last_session": str(b["spy"].index[-1].date()), "n_sessions": sessions,
            "filled_sessions": b["filled"], "bitcoin_first_return": str(b["legs"]["base"]["BTC"].dropna().index[1].date()),
            "er_rule": {f: {k: v for k, v in x.items() if k in ("overlap_from", "n", "corr", "cagr_gap", "identical", "er", "deducted")} for f, x in C.er_rules(px).items()}}


def proxy_block(px: pd.DataFrame, b: dict) -> dict:
    """The fits of the momentum proxies on their real funds and, for each stand-in, the weekly fit of the stand-in against the real fund over their common sessions."""
    out = {"momentum_fits": {f: {k: v for k, v in fit.items()} for f, fit in b["fits"].items()}, "stand_in_vs_real": {}}
    spy = b["spy"]
    btc_price = C9.align_btc(px["BTC-USD"].dropna(), spy.index).dropna()
    pairs = {"AVUV": (px["VBRSIM"].dropna(), px["AVUV"].dropna()), "IBIT": (btc_price, px["IBIT"].dropna()), "RSST": (px["RSSTSIM"].dropna(), px["RSST"].dropna()),
             "GDE": (px["GDESIM"].dropna(), px["GDE"].dropna()), "ZROZ": (px["ZROZSIM"].dropna(), px["ZROZ"].dropna())}
    for f, (s, r) in pairs.items():
        out["stand_in_vs_real"][f] = C9.weekly_fit(s, r)
    return out


def window_block(a: str, b: str, names, legs: pd.DataFrame, cash: pd.Series) -> tuple[dict, pd.DataFrame]:
    df = curves(names, a, b, legs)
    return heads(df, cash), df


def grid_block(df: pd.DataFrame, cash: pd.Series, legs: pd.DataFrame) -> dict:
    """The bitcoin grid on B4: CAGR, Sharpe, drawdown, the gain over B4 and bitcoin's Euler share of the variance (the daily covariance of the legs in window btc)."""
    r = cut(legs, *WIN["btc"], list(C.LEGS)).pct_change().iloc[1:]
    cov = np.cov(r.to_numpy().T)
    base = headline(df["B4"], cash)
    out = {}
    for b in (0.0, *C.BTC_GRID):
        name = "B4" if not b else f"B4_BTC{100 * b:g}"
        h = headline(df[name], cash)
        w = np.array([C.grid(C.BASE, b).get(leg, 0.0) for leg in C.LEGS])
        out[f"{b:g}"] = {"portfolio": name, **h, "cagr_gain": h["cagr"] - base["cagr"], "sharpe_gain": h["sharpe"] - base["sharpe"], "mdd_change": h["max_drawdown"] - base["max_drawdown"],
                         "btc_risk_share": C.risk_share(cov, w, C.LEGS.index("BTC")) if b else 0.0}
    return out


def drift_block(df: pd.DataFrame, cash: pd.Series, b: dict) -> tuple[dict, pd.DataFrame]:
    """H2: B4_BTC5 with bitcoin's log returns shifted to gold's mean (same path and volatility, no drift). `legs` of window btc with the bitcoin column replaced."""
    legs = b["legs"]["base"]
    lv = cut(legs, *WIN["btc"], list(C.LEGS))
    r = lv["BTC"].pct_change()
    neutral = C9.btc_neutral(r, b["gold"].reindex(r.index))
    lv_n = lv.copy()
    lv_n["BTC"] = (1 + neutral.fillna(0.0)).cumprod()
    w = C.WEIGHTS["B4_BTC5"]
    eq = C.simulate_portfolio(w, lv_n[list(w)], COST, initial=INITIAL)
    n = eq / eq.iloc[0]
    full = headline(df["B4_BTC5"], cash)
    base = headline(df["B4"], cash)
    hn = headline(n, cash)
    gain, gain_n = full["cagr"] - base["cagr"], hn["cagr"] - base["cagr"]
    gold = cut(pd.DataFrame({"G": (1 + b["gold"].reindex(lv.index).fillna(0.0)).cumprod()}), *WIN["btc"])["G"]
    out = {"B4_BTC5N": hn, "gain_b4_btc5": gain, "gain_b4_btc5n": gain_n, "share": gain_n / gain if gain else None, "sharpe_gain_b4_btc5": full["sharpe"] - base["sharpe"],
           "sharpe_gain_b4_btc5n": hn["sharpe"] - base["sharpe"], "btc_leg_cagr": cagr(lv["BTC"]), "btc_neutral_cagr": cagr(lv_n["BTC"]), "gold_cagr": cagr(gold),
           "btc_vol": float(lv["BTC"].pct_change().std() * np.sqrt(C.TRADING_DAYS)), "boot_n_vs_b4": boot(n, df["B4"]), "boot_full_vs_b4": boot(df["B4_BTC5"], df["B4"])}
    return out, n


def role_block(legs: pd.DataFrame) -> dict:
    """H8 and the descriptive role: the Baur and Lucey regression and the correlations, on the whole window and by sub-period (daily returns of the bitcoin leg and SPY)."""
    lv = legs.loc[WIN["btc"][0]:WIN["btc"][1], ["BTC", "SPY"]]
    r = lv.pct_change().iloc[1:]
    out = {"whole": C.baur_lucey(r["BTC"], r["SPY"]), "corr_whole": float(r["BTC"].corr(r["SPY"])), "beta_whole": float(r["BTC"].cov(r["SPY"]) / r["SPY"].var()),
           "vol_btc": float(r["BTC"].std() * np.sqrt(C.TRADING_DAYS)), "vol_spy": float(r["SPY"].std() * np.sqrt(C.TRADING_DAYS))}
    c0 = str(BARS["h8"]["corr_from"])
    s = r.loc[c0:]
    out["corr_from"] = {"from": c0, "corr": float(s["BTC"].corr(s["SPY"])), "beta": float(s["BTC"].cov(s["SPY"]) / s["SPY"].var()), "n": int(len(s))}
    out["by_sub_period"] = {}
    for name, (a, z) in SUBS.items():
        x = r.loc[a:z]
        bl = C.baur_lucey(x["BTC"], x["SPY"])
        out["by_sub_period"][name] = {"corr": float(x["BTC"].corr(x["SPY"])), "beta": float(x["BTC"].cov(x["SPY"]) / x["SPY"].var()), "n": int(len(x)),
                                      "tail_beta_1pct": bl["tail_beta"]["1%"], "vol_btc": float(x["BTC"].std() * np.sqrt(C.TRADING_DAYS))}
    return out


def sub_block(legs: pd.DataFrame, cash: pd.Series) -> dict:
    out = {}
    for name, (a, z) in SUBS.items():
        d = curves(KEY, a, z, legs)
        out[name] = {n: {"cagr": cagr(d[n]), "max_drawdown": headline(d[n], cash)["max_drawdown"]} for n in d}
    return out


def rolling_block(df: pd.DataFrame, pairs) -> dict:
    out = {}
    for a, c in pairs:
        out[f"{a} vs {c}"] = {}
        for y in BARS["rolling_windows_years"]:
            g = C10.rolling_cagr_diff(df[a], df[c], y)
            out[f"{a} vs {c}"][str(y)] = {"n": int(len(g)), "share_ahead": float((g > 0).mean()), "median": float(g.median()), "min": float(g.min()), "max": float(g.max()), "latest": float(g.iloc[-1])}
    return out


def relative_block(df: pd.DataFrame, pairs) -> dict:
    eq = INITIAL * df
    return {f"{a} vs {c}": {str(h): telltale(windows(eq[a], eq[c], h, warmup=BARS["warmup"]), h) for h in BARS["rolling_windows_years"]} for a, c in pairs}


# ---- the Monte Carlo of the tail rule ----------------------------------------------------------------

def mc_sources(legs: pd.DataFrame, gold: pd.Series) -> tuple[dict, np.ndarray]:
    """The daily returns of the legs in window btc (rows x LEGS) for S1 and the variants with a changed bitcoin column (S2: gold's drift, S3: a mean log return of 0)."""
    r = cut(legs, *WIN["btc"], list(C.LEGS)).pct_change().iloc[1:]
    lb = np.log1p(r["BTC"])
    s2, s3 = r.copy(), r.copy()
    s2["BTC"] = C9.btc_neutral(r["BTC"], gold.reindex(r.index))
    s3["BTC"] = np.expm1(lb - lb.mean())
    return {"S1": r.to_numpy(float), "S2": s2.to_numpy(float), "S3": s3.to_numpy(float)}, r.to_numpy(float)


def mc_weights() -> dict:
    """The portfolios of the Monte Carlo as vectors over C.LEGS: the grid on B4 and on F5 (b = 0 is the base itself)."""
    out = {}
    for base, w in (("B4", C.BASE), ("F5", C.WEIGHTS["F5"])):
        for b in MC["grid"]:
            out[(base, float(b))] = np.array([C.grid(w, b).get(leg, 0.0) for leg in C.LEGS])
    return out


def mc_run(src: dict, years: int, weights: dict, t0: float) -> dict:
    """Per (base, scenario, b): the CAGR and the maximum drawdown of every path. The paths are the same for every scenario and weight: batch k draws its indices with
    the seed SEED + k; the crash and death starts have their own generators."""
    horizon = years * C.TRADING_DAYS
    n, paths, batch = len(src["S1"]), MC["paths"], MC["batch"]
    add = np.array([EQUITY_BETA.get(leg, 0.0) * np.log(0.65) for leg in C.LEGS]) / C.TRADING_DAYS
    add[C.LEGS.index("BTC")] = np.log(0.20) / C.TRADING_DAYS
    acc = {(base, s, b): ([], []) for (base, b) in weights for s in SCENARIOS}
    for k in range(paths // batch):
        idx = C.mc_paths(n, batch, horizon, MC["block_mean"], np.random.default_rng(SEED + k))
        for si, s in enumerate(SCENARIOS):
            R = src["S2"][idx] if s == "S2" else src["S3"][idx] if s == "S3" else src["S1"][idx]
            if s == "S4":
                R = C.crash_overlay(R, np.random.default_rng(SEED + 10_000 + k).integers(0, horizon - 252 + 1, size=batch), add)
            elif s == "S5":
                rng = np.random.default_rng(SEED + 20_000 + k)
                R = C.death_overlay(R, rng.integers(0, horizon - 63 + 1, size=batch), C.LEGS.index("BTC"), rng)
            for (base, b), w in weights.items():
                c, m = C.mc_portfolio(R, w, MC["rebalance_every"])
                acc[(base, s, b)][0].append(c)
                acc[(base, s, b)][1].append(m)
        tick(f"monte carlo {years}y batch {k + 1}/{paths // batch}", t0)
    return {key: (np.concatenate(c), np.concatenate(m)) for key, (c, m) in acc.items()}


def mc_block(paths_by_key: dict, years: int, keep_all: bool) -> dict:
    cfg = BARS["h3"]
    out = {}
    for base in ("B4", "F5"):
        scen, tbl = {}, {}
        for s in SCENARIOS:
            c0 = paths_by_key[(base, s, 0.0)][0]
            scen[s] = {}
            for b in MC["grid"]:
                c, m = paths_by_key[(base, s, float(b))]
                st = C.tail_stats(c, m, None if not b else c0)
                scen[s][float(b)] = st if keep_all else {k: v for k, v in st.items() if k in ("p5_cagr", "p_mdd40", "median_diff", "p_ahead", "p50_cagr")}
            tbl[s] = {float(b): scen[s][float(b)] for b in MC["grid"]}
        weights = [float(b) for b in MC["grid"]]
        rule = C.cap_rule(tbl, weights, cfg["scenarios"], cfg["p5_cagr_worse_max"], cfg["p_mdd40_up_max"])
        s1 = scen["S1"]
        worth = {b: bool(rule["cap"] > 0 and b == rule["cap"] and s1[b]["median_diff"] > 0 and s1[b]["p_ahead"] >= 0.60) for b in weights if b}
        out[base] = {"horizon_years": years, "n_paths": MC["paths"], "scenarios": scen, "cap": rule["cap"], "passes": rule["passes"], "worth_it": bool(any(worth.values())),
                     "deltas": {s: {b: {"p5_cagr": scen[s][b]["p5_cagr"] - scen[s][0.0]["p5_cagr"], "p_mdd40": scen[s][b]["p_mdd40"] - scen[s][0.0]["p_mdd40"]} for b in weights if b}
                                for s in cfg["scenarios"]}}
    return out


# ---- robustness -------------------------------------------------------------------------------------

def h_flags(hb: dict, hn: dict, p6: dict) -> dict:
    """H1, H4, H5, H6 and H7 on the headlines of window btc (`hb`) and window no_btc (`hn`) and the H6 bootstrap probabilities `p6`."""
    b = BARS
    h1 = (hb["B4_BTC5"]["cagr"] - hb["B4"]["cagr"] >= b["h1"]["cagr_gain_min"] and hb["B4_BTC5"]["sharpe"] > hb["B4"]["sharpe"]
          and hb["B4_BTC5"]["max_drawdown"] >= hb["B4"]["max_drawdown"] - b["h1"]["mdd_worse_max"])
    h4 = hb["SAT"]["cagr"] > hb["B4_BTC5"]["cagr"] and hb["SAT"]["sharpe"] < hb["B4_BTC5"]["sharpe"] and hb["SAT"]["max_drawdown"] < hb["B4_BTC5"]["max_drawdown"]
    h5 = hn["FAC"]["sharpe"] < hn["B4"]["sharpe"] and hn["FAC"]["max_drawdown"] < hn["B4"]["max_drawdown"]
    h6 = all(hn[p]["sharpe"] >= hn["B4"]["sharpe"] and p6[p] >= b["h6"]["p_min"] for p in b["h6"]["portfolios"])
    h7 = hb["SAT_ZROZ"]["cagr"] > hb["SAT"]["cagr"] and hb["SAT_ZROZ"]["max_drawdown"] <= hb["SAT"]["max_drawdown"] - b["h7"]["mdd_deeper_min"]
    return {"H1": bool(h1), "H4": bool(h4), "H5": bool(h5), "H6": bool(h6), "H7": bool(h7)}


def variant_run(name: str, legs: pd.DataFrame, cash: pd.Series, **kw) -> dict:
    """The headlines of the five portfolios of the bars under one variant, in both windows, with the H6 probabilities and the flags of the five bars."""
    cost = kw.pop("cost", COST)
    nb = ("B4", "FAC", "B4_SCV10", "B4_MOM10")
    db = curves(("B4", "B4_BTC5", "SAT", "SAT_ZROZ", "FAC", "SPY"), *WIN["btc"], legs, cost, **kw)
    dn = curves(nb, *WIN["no_btc"], legs, cost, **kw)
    hb = {n: headline(db[n], cash) for n in db}
    hn = {n: headline(dn[n], cash) for n in dn}
    p6 = {p: boot(dn[p], dn["B4"])["p_better"] for p in BARS["h6"]["portfolios"]}
    return {"btc": {n: {k: hb[n][k] for k in ("cagr", "sharpe", "max_drawdown")} for n in hb}, "no_btc": {n: {k: hn[n][k] for k in ("cagr", "sharpe", "max_drawdown")} for n in hn},
            "p_better_vs_b4": p6, "flags": h_flags(hb, hn, p6)}


def robustness_block(b: dict) -> dict:
    cash, base = b["cash"], b["legs"]["base"]
    out = {"base": variant_run("base", base, cash)}
    for label, m in (("no_cost", 0.0), ("cost_2x", 2.0), ("cost_3x", 3.0)):
        out[label] = variant_run(label, base, cash, cost=COST * m)
    out["d_plus_1"] = variant_run("d_plus_1", base, cash, d1=True)
    out["yearly"] = variant_run("yearly", base, cash, freq="Y")
    for label in ("mom_alpha", "rsst_kmlm", "btc_no_fee"):
        out[label] = variant_run(label, b["legs"][label], cash)
    return out


def zroz_block(b: dict) -> dict:
    """A comment of post #56 asks what happens when long duration stops hedging: the ZROZ leg is replaced by T-bills (CASHX) in window btc, every other leg and the rules the same."""
    cash = b["cash"]
    legs = b["legs"]["base"].copy()
    legs["ZROZ"] = legs["CASH"]
    names = ("B4", "B4_BTC5", "SAT", "FAC")
    base = curves(names, *WIN["btc"], b["legs"]["base"])
    stress = curves(names, *WIN["btc"], legs)
    return {n: {"base": {k: headline(base[n], cash)[k] for k in ("cagr", "sharpe", "max_drawdown")}, "zroz_as_cash": {k: headline(stress[n], cash)[k] for k in ("cagr", "sharpe", "max_drawdown")}} for n in names}


# ---- gates ------------------------------------------------------------------------------------------

def gates_block(b: dict, df: pd.DataFrame) -> dict:
    cash, legs = b["cash"], b["legs"]["base"]
    mat = np.column_stack([df[n].pct_change().fillna(0.0).to_numpy() for n in HIST])
    out = {"pbo_configurations": HIST, "pbo_window": [str(df.index[0].date()), str(df.index[-1].date())]}
    for n in GATE_NAMES:
        base = INITIAL * df[n]
        rerun = (lambda m: None) if n == "SPY" else (lambda m, n=n: INITIAL * curves([n], *WIN["btc"], legs, COST * m)[n])
        g = run_gates(base, config=META["validation"], seed=SEED, rerun=rerun, pbo_returns=mat)
        out[n] = {"passes": g["passes"], "overall_pass": all(g["passes"].get(x, False) for x in REQUIRED), "detail": g["gates"]}
    return out


# ---- parity with post #56 ----------------------------------------------------------------------------

def parity_run(name: str, a: str, z: str, synthetic: dict) -> dict:
    """One portfolio of the post through the engine over the window [a, z] (the engine trims it to the common sessions of the series)."""
    w = C.WEIGHTS[name]
    res = backtest.run(C.parity_request(w, a, z), synthetic={k: v for k, v in synthetic.items() if k in C.components(w)})
    st = res["stats"][0]
    return {"cagr": st["cagr"] / 100, "vol": st["std"] / 100, "max_drawdown": st["max_drawdown"] / 100, "sharpe": float(st["sharpe"]), "window": [res["start_date"], res["end_date"]]}


def parity_block(px: pd.DataFrame, b: dict) -> dict:
    p = META["parity"]["post"]
    mtum = px["MTUM"].dropna()
    momp = C10.proxy_fund(b["spy"], mtum, b["mom"], b["fits"]["MTUM"]["beta"], MTUM_ER)
    btc = C9.align_btc(px["BTC-USD"].dropna(), b["spy"].index)
    synthetic = {"MOMP": momp, "BTC": btc}
    cash, legs = b["cash"], b["legs"]["base"]
    plan = [("post_2010", "rows_2010", ("SPY", "B4")), ("post_btc", "rows_2010", ("B4_BTC5", "SAT", "SAT_ZROZ")), ("post_btc", None, ("SPY", "B4")),
            ("post_2000", "rows_2000", ("B4", "FAC", "FAC_PRO", "FAC_ZROZ", "SPY"))]
    cells, runs = [], []
    for wkey, rows, names in plan:
        for n in names:
            eng = parity_run(n, *WIN[wkey], synthetic)
            reb = headline(curves([n], *eng["window"], legs)[n], cash)
            post = p[rows][n] if rows else None
            differs = bool(rows and n in p["window_differs"])
            runs.append({"portfolio": n, "window_key": wkey, "engine": eng, "rebuilt": {k: reb[k] for k in ("cagr", "vol", "max_drawdown", "sharpe", "sharpe_daily")},
                         "post": post, "window_differs": differs})
            for k, i, tol in (("cagr", 0, "cagr"), ("max_drawdown", 1, "max_drawdown"), ("sharpe", 2, "sharpe")):
                if post is None:
                    continue
                cells.append({"cell": f"{n} {k}, {wkey}", "post": post[i], "got": eng[k], "rebuilt": reb["sharpe_daily" if k == "sharpe" else k], "kind": "window_differs" if differs else "comparable",
                              "within": bool(abs(eng[k] - post[i]) <= BARS["parity_tolerance"][tol] + 1e-12)})
    comp = [c for c in cells if c["kind"] == "comparable"]
    return {"runs": runs, "cells": cells, "n_comparable": len(comp), "n_comparable_within": sum(c["within"] for c in comp), "n_window_differs": len(cells) - len(comp),
            "n_window_differs_within": sum(c["within"] for c in cells if c["kind"] == "window_differs"), "not_reproducible": list(p["not_reproducible"])}


# ---- trials and verdicts ---------------------------------------------------------------------------

def n_trials() -> dict:
    n = len(C.CONFIGURATIONS)
    return {"total": n, "legacy": 35, "family": n + 35, "configurations": list(C.CONFIGURATIONS)}


def verdicts(s: dict) -> dict:
    """H1 to H8 recomputed from the summary and the bars of meta.yaml."""
    bar = BARS
    hb = {n: s["btc"]["headline"][n] for n in s["btc"]["headline"]}
    hn = {n: s["no_btc"]["headline"][n] for n in s["no_btc"]["headline"]}
    p6 = {p: s["bootstrap"]["no_btc"][f"{p}>B4"]["p_better"] for p in bar["h6"]["portfolios"]}
    flags = h_flags({**hb}, {**hn}, p6)
    d = s["drift"]
    h2 = d["gain_b4_btc5n"] < bar["h2"]["share_max"] * d["gain_b4_btc5"]
    h3 = s["montecarlo"]["B4"]["10y"]["cap"] == bar["h3"]["expected_cap"]
    role = s["role"]
    h8 = role["whole"]["tail_beta"]["1%"]["beta"] > 0 and role["corr_from"]["corr"] >= bar["h8"]["corr_min"]
    return {"H1": flags["H1"], "H2": bool(h2), "H3": bool(h3), "H4": flags["H4"], "H5": flags["H5"], "H6": flags["H6"], "H7": flags["H7"], "H8": bool(h8)}


# ---- the run ---------------------------------------------------------------------------------------

def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, (pd.Timestamp, pd.Period)):
        return str(o.date()) if isinstance(o, pd.Timestamp) else str(o)
    return o


def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = prices()
    mom = store.read("factor", "MOM") / 100
    b = build(px, mom)
    cash, legs = b["cash"], b["legs"]["base"]
    t = tick("legs and variants", t0)
    out = {"data": data_block(px, b), "proxy_check": proxy_block(px, b)}
    out["btc"], dfb = window_block(*WIN["btc"], HIST, legs, cash)
    out["no_btc"], dfn = window_block(*WIN["no_btc"], NO_BTC, legs, cash)
    out["grid"] = grid_block(dfb, cash, legs)
    out["drift"], neutral = drift_block(dfb, cash, b)
    out["role"] = role_block(legs)
    out["zroz_stress"] = zroz_block(b)
    out["sub_periods"] = sub_block(legs, cash)
    out["rolling"] = {"btc": rolling_block(dfb, (("B4_BTC5", "B4"), ("SAT", "B4_BTC5"), ("SAT", "B4"), ("B4_BTC5", "SPY"), ("B4", "SPY"), ("FAC", "B4"))),
                      "no_btc": rolling_block(dfn, (("FAC", "B4"), ("B4_SCV10", "B4"), ("B4_MOM10", "B4"), ("F5", "B4"), ("B4", "SPY")))}
    out["relative"] = {"btc": relative_block(dfb, (("B4_BTC5", "B4"), ("SAT", "B4"), ("B4_BTC5", "SPY"), ("B4", "SPY"))), "no_btc": relative_block(dfn, (("FAC", "B4"), ("B4", "SPY"), ("B4_SCV10", "B4"), ("B4_MOM10", "B4")))}
    out["bootstrap"] = {"btc": pairs_block(pd.concat([dfb, neutral.rename("B4_BTC5N")], axis=1), cash, (("B4_BTC5", "B4"), ("SAT", "B4_BTC5"), ("SAT_ZROZ", "SAT"), ("B4_BTC5", "SPY"), ("B4", "SPY"), ("SAT", "B4"), ("FAC", "B4"), ("B4_BTC5N", "B4"))),
                        "no_btc": pairs_block(dfn, cash, (("B4_SCV10", "B4"), ("B4_MOM10", "B4"), ("FAC", "B4"), ("FAC_PRO", "B4"), ("FAC_ZROZ", "B4"), ("F5", "B4"), ("B4", "SPY")))}
    t = tick("blocks", t0)
    out["robustness"] = robustness_block(b)
    t = tick("robustness", t0)
    src, _ = mc_sources(legs, b["gold"])
    weights = mc_weights()
    mc = {}
    for years in (10, 16):
        paths = mc_run(src, years, weights, t0)
        blk = mc_block(paths, years, keep_all=years == 10)
        for base in blk:
            mc.setdefault(base, {})[f"{years}y"] = blk[base]
    out["montecarlo"] = mc
    t = tick("monte carlo", t0)
    out["gates"] = gates_block(b, dfb)
    t = tick("gates", t0)
    out["parity"] = parity_block(px, b)
    tick("parity", t0)
    out = _plain(out)
    out["n_trials"], out["n_trials_family"], out["seed"] = n_trials(), trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]), SEED
    out["verdicts"] = verdicts(out)
    return out, {"b": b, "dfb": dfb, "dfn": dfn, "neutral": neutral}


# ---- figures ---------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def _shade(fig, x0: str, x1: str, label: str):
    fig.add_vrect(x0=x0, x1=x1, fillcolor="#999999", opacity=0.14, line_width=0, annotation_text=label, annotation_position="top left", annotation_font_size=12)
    return fig


STAND_IN = "stand-ins before each launch (list in Data & method)"


def figures(s: dict, x: dict) -> None:
    from oq_tools.report import charts
    dfb, dfn, b = x["dfb"], x["dfn"], x["b"]
    first = str(dfb.index[0].date())
    rsst = s["data"]["first_date"]["RSST"]
    g = dfb[["B4", "B4_BTC5", "SAT", "FAC", "SPY"]]
    f = charts.line(g, title="Growth of 1: B4, B4 with 5% bitcoin, SAT (all satellites), FAC (no bitcoin) and the S&P 500", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                    subtitle="September 2014 to November 2026, monthly rebalancing, 5 bps a side; " + STAND_IN)
    _save(_shade(f, first, rsst, "RSST is RSSTSIM here"), "fig01-growth-btc.png")

    dd = g / g.cummax() - 1
    _save(charts.line(dd, title="Drawdown from the previous peak, daily", percent=True, benchmark="SPY", dashes=True, y_title="drawdown", x_title="date",
                      subtitle="Same portfolios as the growth chart, window of bitcoin (2014-09 to 2026-11)"), "fig02-drawdowns.png")

    gr = s["grid"]
    rows = {f"{float(k):.1%} bitcoin": v for k, v in gr.items()}
    raw = pd.DataFrame({"CAGR": {k: v["cagr"] for k, v in rows.items()}, "Sharpe": {k: v["sharpe"] for k, v in rows.items()}, "Max drawdown": {k: v["max_drawdown"] for k, v in rows.items()},
                        "Bitcoin's share of risk": {k: v["btc_risk_share"] for k, v in rows.items()}})
    norm = (raw - raw.min()) / (raw.max() - raw.min())
    text = pd.DataFrame({"CAGR": raw["CAGR"].map("{:.1%}".format), "Sharpe": raw["Sharpe"].map("{:.2f}".format), "Max drawdown": raw["Max drawdown"].map("{:.1%}".format),
                         "Bitcoin's share of risk": raw["Bitcoin's share of risk"].map("{:.0%}".format)})
    _save(charts.heatmap(norm, title="B4 with bitcoin from 0% to 20%: the four numbers of each weight", text=text,
                         subtitle="Values written in the cells; colour is only the rank inside each column (darker = higher value; for drawdown, shallower)"), "fig03-btc-grid.png")

    pts = pd.DataFrame([{"portfolio": n, "Maximum drawdown (depth, %)": -100 * v["max_drawdown"], "CAGR (%)": 100 * v["cagr"],
                         "group": "benchmark" if n == "SPY" else ("with bitcoin" if "BTC" in C.WEIGHTS[n] else "no bitcoin")} for n, v in s["btc"]["headline"].items()
                        if n not in ("B4_SCV10", "B4_MOM10", "FAC_PRO")])
    _save(charts.scatter(pts, x="Maximum drawdown (depth, %)", y="CAGR (%)", label="portfolio", color="group", title="CAGR against maximum drawdown, window of bitcoin",
                         subtitle="2014-09 to 2026-11; B4_SCV10, B4_MOM10 and FAC_PRO sit next to B4 and are left out of the labels (see the table)"), "fig04-cagr-vs-mdd.png")

    roll = pd.DataFrame({"B4 + 5% bitcoin minus B4": C10.rolling_cagr_diff(dfb["B4_BTC5"], dfb["B4"], 5), "SAT minus B4": C10.rolling_cagr_diff(dfb["SAT"], dfb["B4"], 5),
                         "FAC minus B4": C10.rolling_cagr_diff(dfb["FAC"], dfb["B4"], 5)})
    _save(charts.line(roll, title="Return gap against B4 over every 5-year window, a year", percent=True, dashes=True, y_title="annualised return gap", x_title="end of the window",
                      subtitle="Above zero the portfolio beat B4 over the five years that end on that date"), "fig05-rolling5y-vs-b4.png")

    cells, text_cells = {}, {}
    mc10 = {base: s["montecarlo"][base]["10y"] for base in ("B4", "F5")}
    for base, blk in mc10.items():
        for sc in ("S2", "S3", "S4", "S5"):
            row = f"{base} · {sc}"
            cells[row], text_cells[row] = {}, {}
            for bw, d in blk["deltas"][sc].items():
                ok = d["p5_cagr"] >= -BARS["h3"]["p5_cagr_worse_max"] - 1e-12 and d["p_mdd40"] <= BARS["h3"]["p_mdd40_up_max"] + 1e-12
                cells[row][f"BTC {float(bw):.1%}"] = 1.0 if ok else 0.0
                text_cells[row][f"BTC {float(bw):.1%}"] = f"{'pass' if ok else 'fail'} {100 * d['p5_cagr']:+.1f} / {100 * d['p_mdd40']:+.0f}"
    _save(charts.heatmap(pd.DataFrame(cells).T, text=pd.DataFrame(text_cells).T, title="The legacy tail rule, 10 years: change in p5 CAGR (pp) / in P(drawdown > 40%) (pp)",
                         subtitle="Pass: first number no worse than -0.5, second no higher than +5 (darker = pass). S2 gold's drift, S3 zero drift, S4 joint crash, S5 bitcoin death"), "fig06-mc-tail-rule.png")

    sc = mc10["B4"]["scenarios"]
    gain = pd.DataFrame({k: {float(bw): sc[k][bw]["median_diff"] for bw in sc[k] if float(bw) > 0} for k in sc})
    gain.index = [f"BTC {w:.1%}" for w in gain.index]
    gain.columns = ["S1 history", "S2 gold's drift", "S3 zero drift", "S4 joint crash", "S5 death"]
    _save(charts.line(gain, title="Median CAGR gain over B4 on the same paths, by bitcoin weight (10 years, 5,000 paths)", percent=True, dashes=True, y_title="median paired CAGR difference", x_title="bitcoin weight",
                      subtitle="Each line is one scenario of the Monte Carlo; above zero bitcoin adds return in the median path"), "fig07-mc-gain.png")

    lv = b["legs"]["base"].loc[WIN["btc"][0]:WIN["btc"][1], ["BTC", "SPY"]].pct_change().iloc[1:]
    cor = lv["BTC"].rolling(252).corr(lv["SPY"]).dropna().to_frame("correlation of daily returns, 1 year")
    f = charts.line(cor, title="Bitcoin and the S&P 500: correlation of daily returns over the last year", y_title="correlation", x_title="date",
                    subtitle=f"The bar of H8 is {BARS['h8']['corr_min']:.2f} (dotted line); whole window {s['role']['corr_whole']:.2f}, since 2020 {s['role']['corr_from']['corr']:.2f}")
    f.add_hline(y=BARS["h8"]["corr_min"], line_dash="dot", annotation_text=f"bar {BARS['h8']['corr_min']:.2f}", annotation_position="top left")
    _save(f, "fig08-btc-role.png")

    _save(_shade(charts.line(dfn, title="Growth of 1 without bitcoin, 2000 to 2026: B4, the factor versions, F5 and the S&P 500", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                             subtitle="Monthly rebalancing, 5 bps a side; RSST is RSSTSIM, GDE and AVUV and SPMO are stand-ins before their launches (shaded to RSST's launch)"), str(dfn.index[0].date()), rsst, "stand-ins"),
          "fig09-no-btc-2000.png")


# ---- tables ----------------------------------------------------------------------------------------

def _p(x, d=1):
    return None if x is None else f"{100 * x:.{d}f}%"


def _n(x, d=2):
    return None if x is None else f"{x:.{d}f}"


def _head_rows(blk: dict, names) -> list[dict]:
    return [{"Portfolio": n, "CAGR": _p(blk["headline"][n]["cagr"], 2), "Vol": _p(blk["headline"][n]["vol"]), "Sharpe": _n(blk["headline"][n]["sharpe"]), "Max DD": _p(blk["headline"][n]["max_drawdown"]),
             "Calmar": _n(blk["headline"][n]["calmar"]), "Worst 5 years a year": _p(blk["headline"][n].get("worst_5y")), "Growth of 1": f"{blk['headline'][n]['end_multiple']:.1f}"} for n in names]


def data_table(s: dict) -> str:
    d = s["data"]
    rows = [{"Series": t, "First date": d["first_date"][t], "Last date": d["last_date"][t]} for t in d["first_date"]]
    return markdown_table(rows, list(rows[0]))


def proxy_table(s: dict) -> str:
    rows = []
    for f, v in s["proxy_check"]["momentum_fits"].items():
        rows.append({"Fit": f"{f} on MOM", "From": None, "To": None, "Beta": f"{v['beta']:.3f}", "Alpha a year": _p(v["alpha_per_year"]), "R²": _n(v["r2"], 3), "Weekly corr.": None, "Tracking error": _p(v["tracking_error_monthly"]),
                     "Gap in CAGR (pp)": f"{100 * (v['cagr_proxy'] - v['cagr_actual']):+.2f}"})
    for f, v in s["proxy_check"]["stand_in_vs_real"].items():
        rows.append({"Fit": f"{f}: stand-in against real", "From": v["start"], "To": v["end"], "Beta": None, "Alpha a year": None, "R²": None, "Weekly corr.": _n(v["corr"], 3), "Tracking error": _p(v["te"]),
                     "Gap in CAGR (pp)": f"{100 * v['gap']:+.2f}"})
    return markdown_table(rows, list(rows[0]))


def btc_table(s: dict) -> str:
    return markdown_table(_head_rows(s["btc"], HIST), list(_head_rows(s["btc"], ["B4"])[0]))


def no_btc_table(s: dict) -> str:
    return markdown_table(_head_rows(s["no_btc"], NO_BTC), list(_head_rows(s["no_btc"], ["B4"])[0]))


def grid_table(s: dict) -> str:
    rows = [{"Bitcoin": f"{float(k):.1%}", "CAGR": _p(v["cagr"], 2), "Gain over B4 (pp)": f"{100 * v['cagr_gain']:+.2f}", "Sharpe": _n(v["sharpe"]), "Max DD": _p(v["max_drawdown"]), "DD change (pp)": f"{100 * v['mdd_change']:+.2f}",
             "Bitcoin's share of risk": _p(v["btc_risk_share"], 0)} for k, v in s["grid"].items()]
    return markdown_table(rows, list(rows[0]))


def drift_table(s: dict) -> str:
    d = s["drift"]
    rows = [{"Measure": "CAGR of the bitcoin leg / of the same path at gold's drift / of gold", "Value": f"{_p(d['btc_leg_cagr'], 1)} / {_p(d['btc_neutral_cagr'], 1)} / {_p(d['gold_cagr'], 1)}"},
            {"Measure": "Gain in CAGR over B4: B4_BTC5 / B4_BTC5N (pp)", "Value": f"{100 * d['gain_b4_btc5']:+.2f} / {100 * d['gain_b4_btc5n']:+.2f}"},
            {"Measure": "Share of the gain left without the drift", "Value": _p(d["share"], 0)},
            {"Measure": "Gain in Sharpe over B4: B4_BTC5 / B4_BTC5N", "Value": f"{d['sharpe_gain_b4_btc5']:+.2f} / {d['sharpe_gain_b4_btc5n']:+.2f}"},
            {"Measure": "B4_BTC5N: CAGR / Sharpe / max DD", "Value": f"{_p(d['B4_BTC5N']['cagr'], 2)} / {_n(d['B4_BTC5N']['sharpe'])} / {_p(d['B4_BTC5N']['max_drawdown'])}"},
            {"Measure": "P(B4_BTC5 beats B4) / P(B4_BTC5N beats B4) in the paired bootstrap", "Value": f"{d['boot_full_vs_b4']['p_better']:.3f} / {d['boot_n_vs_b4']['p_better']:.3f}"}]
    return markdown_table(rows, ["Measure", "Value"])


def role_table(s: dict) -> str:
    r = s["role"]
    rows = [{"Period": "whole window", "Correlation": _n(r["corr_whole"]), "Beta": _n(r["beta_whole"]), "Beta, worst 1% of days": f"{r['whole']['tail_beta']['1%']['beta']:+.2f} (t {r['whole']['tail_beta']['1%']['t']:.1f})",
             "Bitcoin vol": _p(r["vol_btc"], 0)},
            {"Period": f"from {r['corr_from']['from']}", "Correlation": _n(r["corr_from"]["corr"]), "Beta": _n(r["corr_from"]["beta"]), "Beta, worst 1% of days": None, "Bitcoin vol": None}]
    rows += [{"Period": k, "Correlation": _n(v["corr"]), "Beta": _n(v["beta"]), "Beta, worst 1% of days": f"{v['tail_beta_1pct']['beta']:+.2f} (t {v['tail_beta_1pct']['t']:.1f})", "Bitcoin vol": _p(v["vol_btc"], 0)}
             for k, v in r["by_sub_period"].items()]
    return markdown_table(rows, list(rows[0]))


def sub_table(s: dict) -> str:
    rows = [{"Period": k, **{f"{n} CAGR / max DD": f"{_p(v[n]['cagr'])} / {_p(v[n]['max_drawdown'])}" for n in KEY}} for k, v in s["sub_periods"].items()]
    return markdown_table(rows, list(rows[0]))


def calendar_table(s: dict) -> str:
    cal = s["btc"]["calendar"]
    names = ("SPY", "B4", "B4_BTC5", "SAT", "FAC")
    rows = [{"Year": y, **{n: _p(cal[n][y]) for n in names}} for y in sorted(cal["B4"], key=int)]
    return markdown_table(rows, list(rows[0]))


def rolling_table(s: dict) -> str:
    rows = []
    for tag in ("btc", "no_btc"):
        for pair, v in s["rolling"][tag].items():
            for y, x in v.items():
                rows.append({"Window": tag, "Pair": pair, "Years": y, "Share ahead": _p(x["share_ahead"], 0), "Median gap (pp)": f"{100 * x['median']:+.2f}", "Worst (pp)": f"{100 * x['min']:+.2f}", "Latest (pp)": f"{100 * x['latest']:+.2f}", "Windows": x["n"]})
    return markdown_table(rows, list(rows[0]))


def telltale_table(s: dict) -> str:
    rows = []
    for tag in ("btc", "no_btc"):
        for pair, v in s["relative"][tag].items():
            for h, t in v.items():
                rows.append({"Window": tag, "Pair": pair, "Years": h, "Windows": t["n_windows"], "Share > 1": _n(t["p_gt1"]), "P10 ratio": _n(t["p10"]), "Median ratio": _n(t["median"]), "Worst": _n(t["worst"])})
    return markdown_table(rows, list(rows[0]))


def bootstrap_table(s: dict) -> str:
    rows = [{"Window": tag, "Pair": k, "CAGR gap (pp)": f"{100 * v['diff']:+.2f}", "P(gap > 0)": f"{v['p_better']:.3f}", "90% interval (pp)": f"{100 * v['ci_low']:+.1f} to {100 * v['ci_high']:+.1f}",
             "Sharpe gap (daily)": f"{v['sharpe_daily']['diff']:+.2f}"} for tag in ("btc", "no_btc") for k, v in s["bootstrap"][tag].items()]
    return markdown_table(rows, list(rows[0]))


def zroz_table(s: dict) -> str:
    rows = [{"Portfolio": n, "CAGR": f"{_p(v['base']['cagr'], 2)} → {_p(v['zroz_as_cash']['cagr'], 2)}", "Sharpe": f"{_n(v['base']['sharpe'])} → {_n(v['zroz_as_cash']['sharpe'])}",
             "Max DD": f"{_p(v['base']['max_drawdown'])} → {_p(v['zroz_as_cash']['max_drawdown'])}"} for n, v in s["zroz_stress"].items()]
    return markdown_table(rows, list(rows[0]))


def mc_cap_table(s: dict) -> str:
    rows = []
    for base in ("B4", "F5"):
        for y in ("10y", "16y"):
            blk = s["montecarlo"][base][y]
            for bw in ("0.025", "0.05", "0.075", "0.1", "0.15", "0.2"):
                cell = {"Base": base, "Horizon": y, "Bitcoin": f"{float(bw):.1%}"}
                for sc in ("S2", "S3", "S4", "S5"):
                    d = blk["deltas"][sc][bw]
                    cell[f"{sc}: p5 CAGR (pp) / P(DD>40%) (pp)"] = f"{100 * d['p5_cagr']:+.1f} / {100 * d['p_mdd40']:+.0f}"
                cell["Passes"] = "yes" if blk["passes"][bw] else "no"
                rows.append(cell)
            rows.append({"Base": base, "Horizon": y, "Bitcoin": "cap", **{k: None for k in list(rows[-1])[3:-1]}, "Passes": f"{float(blk['cap']):.1%}"})
    return markdown_table(rows, list(rows[0]))


def mc_scenario_table(s: dict) -> str:
    rows = []
    for base in ("B4", "F5"):
        blk = s["montecarlo"][base]["10y"]["scenarios"]
        for sc in ("S1", "S2", "S3", "S4", "S5"):
            for bw in ("0.0", "0.05"):
                v = blk[sc][bw]
                rows.append({"Base": base, "Scenario": sc, "Bitcoin": f"{float(bw):.0%}", "CAGR p5 / p50 / p95": f"{_p(v['p5_cagr'])} / {_p(v['p50_cagr'])} / {_p(v['p95_cagr'])}",
                             "Max DD p5 / p50": f"{_p(v['p5_mdd'], 0)} / {_p(v['p50_mdd'], 0)}", "P(DD > 30 / 40 / 50%)": f"{_p(v['p_mdd30'], 0)} / {_p(v['p_mdd40'], 0)} / {_p(v['p_mdd50'], 0)}",
                             "Median gain over 0% (pp)": None if "median_diff" not in v else f"{100 * v['median_diff']:+.2f}", "P(ahead)": None if "p_ahead" not in v else _n(v["p_ahead"])})
    return markdown_table(rows, list(rows[0]))


def robustness_table(s: dict) -> str:
    rows = []
    for k, v in s["robustness"].items():
        hb, hn = v["btc"], v["no_btc"]
        rows.append({"Variant": k, "B4_BTC5 − B4 CAGR (pp)": f"{100 * (hb['B4_BTC5']['cagr'] - hb['B4']['cagr']):+.2f}", "B4_BTC5 − B4 Sharpe": f"{hb['B4_BTC5']['sharpe'] - hb['B4']['sharpe']:+.2f}",
                     "SAT − B4_BTC5 CAGR (pp)": f"{100 * (hb['SAT']['cagr'] - hb['B4_BTC5']['cagr']):+.2f}", "FAC − B4 Sharpe": f"{hn['FAC']['sharpe'] - hn['B4']['sharpe']:+.2f}",
                     "P(SCV10 > B4) / P(MOM10 > B4)": f"{v['p_better_vs_b4']['B4_SCV10']:.2f} / {v['p_better_vs_b4']['B4_MOM10']:.2f}", "Bars H1 / H4 / H5 / H6 / H7": " / ".join("yes" if v["flags"][h] else "no" for h in ("H1", "H4", "H5", "H6", "H7"))})
    return markdown_table(rows, list(rows[0]))


def gates_table(s: dict) -> str:
    rows = []
    for n, g in s["gates"].items():
        if not isinstance(g, dict) or "detail" not in g:
            continue
        d = g["detail"]
        rows.append({"Series": n, "PBO": f"{d['pbo']['pbo']:.3f}", "DSR p (family n)": f"{d['dsr']['p_value_family']:.3f}", "Walk-forward": f"{d['walk_forward']['positive_windows']}/{d['walk_forward']['n_windows']}",
                     "Passes": ", ".join(k for k, v in g["passes"].items() if v) or "none", "Required five pass": "yes" if g["overall_pass"] else "no"})
    return markdown_table(rows, list(rows[0]))


def parity_table(s: dict) -> str:
    rows = [{"Cell": c["cell"], "Post": f"{c['post']:.3f}", "Engine (post's components)": _n(c["got"], 3), "Rebuilt (5 bps)": _n(c["rebuilt"], 3), "Kind": c["kind"], "Within tolerance": "yes" if c["within"] else "no"} for c in s["parity"]["cells"]]
    return markdown_table(rows, list(rows[0]))


def parity_windows_table(s: dict) -> str:
    rows = [{"Portfolio": r["portfolio"], "Window of the engine": f"{r['engine']['window'][0]} to {r['engine']['window'][1]}", "Engine CAGR / max DD / Sharpe": f"{_p(r['engine']['cagr'], 2)} / {_p(r['engine']['max_drawdown'])} / {_n(r['engine']['sharpe'])}",
             "Rebuilt CAGR / max DD / Sharpe (daily)": f"{_p(r['rebuilt']['cagr'], 2)} / {_p(r['rebuilt']['max_drawdown'])} / {_n(r['rebuilt']['sharpe_daily'])}"} for r in s["parity"]["runs"]]
    return markdown_table(rows, list(rows[0]))


TABLES = (data_table, proxy_table, btc_table, no_btc_table, grid_table, drift_table, role_table, zroz_table, sub_table, calendar_table, rolling_table, telltale_table, bootstrap_table, mc_cap_table, mc_scenario_table,
          robustness_table, gates_table, parity_table, parity_windows_table)


def main() -> None:
    summary, extra = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    figures(summary, extra)
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
