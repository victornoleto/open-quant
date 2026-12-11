"""Study static-leverage/007: stacking a diversifier on the S&P 500 against levering the S&P itself, at the same risk.

`uv run python studies/static-leverage/007-spy-leverage-stack-vs-letf/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, costs, trial counts and the draft's parity
cells come from meta.yaml, written before the first run. Run it inside `systemd-run ... MemoryMax=10G` (the Monte Carlo works in blocks of 500 paths). The stacked funds, the synthetic carry
leg and the CART-F5 setup are loaded from the sibling studies' files (core.py), never copied.
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store
from oq_tools.core import sim
from oq_tools.core.backtest import load_prices
from oq_tools.core.market import load_ptax
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.gates import REQUIRED, run_gates

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
BARS, SEED = META["bars"], META["seed"]
LAST = str(META["datasets"]["last_session"])
P1, P1C = C.load_p001_run(), C.load_p001()
R1, P3 = C.load_001(), C.load_003()
C15 = P1C.load_015()
TAX = 0.15
PARITY = META["post_parity"]
TOL = BARS["parity_tolerance"]
ER = {k: v / 100 for k, v in META["costs"]["er"].items()}
HAIRCUT_PP = 2.0
HORIZONS = {"10y": 10, "20y": 20}
TICKERS = META["datasets"]["tickers"]
EPISODES = {k: [str(d) for d in v] for k, v in META["strategies"]["episodes"].items()}
NAMES_B = ["SPY", "SSO", "UPRO", "SSO60", "RSST", "GDE", "RSST/GDE", "STACK-F5", "SPLIT-TREND", "SPLIT-GOLD", "LEV=RSST/GDE"]


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


# ---- the series ----------------------------------------------------------------------------------

def long_returns(px: pd.DataFrame, pp: float = HAIRCUT_PP, spread: float = C.SPREAD) -> pd.DataFrame:
    """Daily returns on the SPYSIM calendar from 1987-12-31 (a column is empty before its series starts): SPY, SPYG, CASH, SSO, UPRO, IEF, GLD, GLDG, KMLM, DBMF, RSST (less `pp`
    points a year on the whole series), RSSTRAW, GDE, RSSX, BTC, GB1X, the legs L_TREND, L_GOLD, L_GB, TREND1X."""
    sessions = px["SPYSIM"].dropna().loc["1987-12-31":].index
    pct = lambda t: px[t].dropna().pct_change().reindex(sessions)  # noqa: E731
    spyg, cash, gldg = pct("SPYSIM"), pct("CASHX"), pct("GLDSIM")
    sim_r = pct("RSSTSIM")
    raw = sim_r.where(sim_r.index >= pd.Timestamp("2000-01-03"), P1C.long_rsst(spyg, pct("KMLMSIM"), cash))
    rsst = P1C.rsst_discount(raw, pp) if pp else raw
    base = pd.DataFrame({"SPY": spyg, "GOLD": gldg, "CASH": cash})
    gde = R1.gde(base, spread).pct_change().reindex(sessions)
    btc = R1.align_btc(px["BTC-USD"].dropna(), sessions).pct_change()
    rb = pd.DataFrame({"SPY": spyg, "GOLD": gldg, "BTC": btc, "CASH": cash}).loc[btc.first_valid_index():]
    nav, w = R1.rssx(rb, spread, 60, "W")
    spy = spyg - C.FEE["SPY"] / C.TRADING_DAYS
    gld = gldg - C.FEE["GLD"] / C.TRADING_DAYS
    wb = w.reindex(sessions)
    df = pd.DataFrame({"SPY": spy, "SPYG": spyg, "CASH": cash, "SSO": pct("SSOSIM"), "UPRO": pct("UPROSIM"), "IEF": pct("IEFSIM"), "GLD": gld, "GLDG": gldg,
                       "KMLM": pct("KMLMSIM") - C.FEE["KMLM"] / C.TRADING_DAYS, "DBMF": pct("DBMFSIM"), "RSST": rsst, "RSSTRAW": sim_r, "GDE": gde,
                       "RSSX": nav.pct_change().reindex(sessions), "BTC": btc - C.FEE["BTC"] / C.TRADING_DAYS})
    df["GB1X"] = (1 - wb) * df["GLD"] + wb * df["BTC"]
    df["L_TREND"] = df["RSST"] - df["SPY"]
    df["TREND1X"] = df["CASH"] + df["L_TREND"]
    df["L_GOLD"] = df["GLDG"] - df["CASH"] - (spread + C.FEE["GDE"]) / C.TRADING_DAYS
    df["L_GB"] = df["RSSX"] - df["SPY"]
    return df.loc[:LAST]


def on_sessions(px: pd.DataFrame) -> pd.DataFrame:
    """The prices on the S&P's sessions only: the store's union calendar carries the weekend rows of BTC-USD, and a return taken across a Saturday and a Sunday row of NaN would drop every Monday."""
    return px.reindex(px["SPYSIM"].dropna().index)


def window(df: pd.DataFrame, name: str, cols: list[str]) -> pd.DataFrame:
    """The registered window's rows: the first row is the base day (its return is ignored, so it may be empty, as DBMFSIM's on its first day) and every later row must have every column of `cols`."""
    w = df.loc[C.WINDOWS[name][0]:C.WINDOWS[name][1], cols]
    if w.iloc[1:].isna().any().any():
        raise ValueError(f"missing returns inside window {name} after its base day {w.index[0].date()}: {w.columns[w.iloc[1:].isna().any()].tolist()}")
    return w.fillna({c: 0.0 for c in cols}) if w.iloc[0].isna().any() else w


def portfolios(win: str) -> dict[str, dict]:
    out = dict(C.LETF)
    for n, a in {**C.STACKS, **C.SPLITS}.items():
        if n in C.NEEDS_LONG and win != "long":
            continue
        if n == "SPLIT-DBMF" and win == "L1988":
            continue
        out[n] = a
    return out


def alloc_cols(allocs) -> list[str]:
    return sorted({c for a in allocs for c in a} | {"CASH", "SPY", "SSO", "UPRO", "IEF"})


# ---- Parts A and B: portfolios, same risk, decomposition ------------------------------------------

class WinRun:
    """One window: the daily returns and price levels of the assets, the equity of every portfolio and of the levered S&P found for each stack."""

    def __init__(self, df: pd.DataFrame, win: str, boot: C.Boot, cost: float = C.COST, d1: bool = False, extra_drag: float = 0.0):
        self.win, self.boot, self.cost = win, boot, cost
        self.ports = portfolios(win)
        self.cols = alloc_cols(self.ports.values())
        R = window(df, win, self.cols)
        if extra_drag:
            R = R.sub(pd.Series({c: extra_drag * ER.get(c, 0.0) / C.TRADING_DAYS for c in R.columns}), axis=1)
        self.R, self.index, self.d1 = R, R.index, d1
        self.L = C.levels_from(R.to_numpy())
        self.pos = C.month_end_pos(self.index, d1)

    def nav(self, alloc: dict) -> pd.Series:
        return pd.Series(C.mix_equity(self.L, C.weight_row(alloc, self.cols), self.pos, self.cost)[0], self.index)

    def ret(self, alloc: dict) -> np.ndarray:
        return self.nav(alloc).pct_change().iloc[1:].to_numpy()


def run_window(df: pd.DataFrame, win: str, boot: C.Boot) -> tuple[dict, dict[str, pd.Series]]:
    w = WinRun(df, win, boot)
    navs = {n: w.nav(a) for n, a in w.ports.items()}
    cash = w.R["CASH"]
    res = {"start": str(w.index[0].date()), "end": str(w.index[-1].date()), "n_days": len(w.index), "metrics": {n: C.metrics(v, cash) for n, v in navs.items()}, "lev": {}, "vs": {}, "decomp": {}}
    spy_r = navs["SPY"].pct_change().iloc[1:].to_numpy()
    for x in [s for s in C.STACKS if s in w.ports]:
        nv = navs[x].to_numpy()
        tv, tm = float(C.vol_rows(nv[None])[0]), res["metrics"][x]["max_drawdown"]
        lev = {}
        for mode in C.LEV_MODES:
            k = C.match_k(w.L, w.cols, w.pos, tv, mode, "vol", w.cost)
            ln = w.nav(C.lev_alloc(k, mode))
            navs[f"LEV={x} [{mode}]"] = ln
            lev[mode] = {"k": k, "alloc": C.lev_alloc(k, mode), **C.metrics(ln, cash), "vs": C.compare(nv, ln.to_numpy(), boot)}
        km = C.match_k(w.L, w.cols, w.pos, tm, "SPY/SSO", "mdd", w.cost)
        ln = w.nav(C.lev_alloc(km))
        navs[f"LEV={x} [MDD]"] = ln
        lev["MDD"] = {"k": km, "alloc": C.lev_alloc(km), **C.metrics(ln, cash), "vs": C.compare(nv, ln.to_numpy(), boot)}
        res["lev"][x] = lev
        res["vs"][x] = {"SPY": C.compare(nv, navs["SPY"].to_numpy(), boot), "SSO": C.compare(nv, navs["SSO"].to_numpy(), boot)}
        if x in C.PAIR and C.PAIR[x] in navs:
            res["vs"][x]["SPLIT"] = C.compare(nv, navs[C.PAIR[x]].to_numpy(), boot)
        res["decomp"][x] = C.decomposition(navs[x].pct_change().iloc[1:].to_numpy(), spy_r)
    for n in ["SSO", "UPRO", "SSO60", *[f"LEV={x} [SPY/SSO]" for x in C.STACKS if x in w.ports], *[s for s in C.SPLITS if s in w.ports]]:
        res["decomp"][n] = C.decomposition(navs[n].pct_change().iloc[1:].to_numpy(), spy_r)
    for s in [s for s in C.SPLITS if s in w.ports]:
        res["vs"][s] = {"SPY": C.compare(navs[s].to_numpy(), navs["SPY"].to_numpy(), boot)}
    return res, navs


# ---- RSSY and the carry splits ---------------------------------------------------------------------

def carry_inputs(px: pd.DataFrame, df: pd.DataFrame) -> dict:
    """The fit of the real carry leg and the synthetic base on L2000."""
    real = on_sessions(px)[["RSSY", "RSST", "SPYSIM", "CASHX"]].loc["2024-05-29":].pct_change().iloc[1:].rename(columns={"SPYSIM": "SPY", "CASHX": "CASH"})
    fit = C.carry_fit(real)
    w = window(df, "L2000", ["SPYG", "CASH", "RSSTRAW"])
    base = C.carry_base(fit, (w["SPYG"] - w["CASH"]).to_numpy(), (w["RSSTRAW"] - w["SPYG"]).to_numpy(), META["strategies"]["carry_seeds"], BARS["boot_mu"]["seed"])
    return {"fit": fit, "base": base, "index": w.index, "window": w, "live": [str(real.index[0].date()), str(real.index[-1].date())]}


def carry_block(df: pd.DataFrame, ci: dict, boot: C.Boot) -> dict:
    """RSSY and SPLIT-CARRY at each premium scenario over L2000: per seed CAGR, volatility, Sharpe and drawdown (monthly restore, 5 bps), against SPY, LEV at the median volatility and the split."""
    w, base, idx = ci["window"], ci["base"], ci["index"]
    ww = window(df, "L2000", ["SPY", "SPYG", "CASH", "SSO", "UPRO", "IEF"])
    spy, cash = ww["SPY"].to_numpy(), ww["CASH"].to_numpy()
    T = len(idx)
    sched = idx[C.month_end_pos(idx)[1:]]
    lv = lambda r: C.levels_from(np.asarray(r))  # noqa: E731
    cash_lv, spy_lv = lv(cash), lv(spy)
    spy_eq = C.mix_equity(lv(ww[["SPY", "CASH", "SSO", "UPRO", "IEF"]].to_numpy()), np.array([[1.0, 0, 0, 0, 0]]), C.month_end_pos(idx))[0]
    q = lambda a: {"median": float(np.median(a)), "p5": float(np.percentile(a, 5)), "p95": float(np.percentile(a, 95))}  # noqa: E731

    def stats(res):
        return {"cagr": (res["equity_final"] / 10_000.0) ** (C.TRADING_DAYS / (T - 1)) - 1, "vol": res["vol"], "sharpe": res["sharpe"], "mdd": res["mdd"]}

    out = {"fit": {k: v for k, v in ci["fit"].items() if k != "resid"}, "live": ci["live"], "scenarios": {}}
    lv_all = lv(ww[["SPY", "CASH", "SSO", "UPRO", "IEF"]].to_numpy())
    g_spy = C.cagr_of(spy_eq)
    for tag, mu in C.SCENARIOS.items():
        c = C.carry_leg(base, mu)                                           # (T, seeds)
        rssy = stats(P3.book([lv(ww["SPYG"].to_numpy()[:, None] + c)], [1.0], idx, sched, C.COST, rf=cash))
        split = stats(P3.book([spy_lv, lv(cash[:, None] + c)], [0.5, 0.5], idx, sched, C.COST, rf=cash))
        tv = float(np.median(rssy["vol"]))
        cols = ["SPY", "CASH", "SSO", "UPRO", "IEF"]
        k = C.match_k(lv_all, cols, C.month_end_pos(idx), tv)
        g_lev = C.cagr_of(C.mix_equity(lv_all, C.weight_row(C.lev_alloc(k), cols), C.month_end_pos(idx))[0])
        out["scenarios"][tag] = {"mu": mu, "k_lev": k, "lev_cagr": g_lev, "spy_cagr": g_spy, "rssy": {m: q(v) for m, v in rssy.items()}, "split": {m: q(v) for m, v in split.items()},
                                 "d_vs_split": {**q(rssy["cagr"] - split["cagr"]), "p_win_seeds": float((rssy["cagr"] > split["cagr"]).mean())},
                                 "d_vs_lev": {**q(rssy["cagr"] - g_lev), "p_win_seeds": float((rssy["cagr"] > g_lev).mean())},
                                 "d_vs_spy": {**q(rssy["cagr"] - g_spy), "p_win_seeds": float((rssy["cagr"] > g_spy).mean())}}
    return out


# ---- the break-even premium ------------------------------------------------------------------------

def breakeven_block(df: pd.DataFrame, ci: dict) -> dict:
    out = {"grid": C.GRID.tolist(), "legs": {}}
    bm = BARS["boot_mu"]
    for name, col, wins in (("trend", "L_TREND", ["L2000", "L1988"]), ("gold", "L_GOLD", ["L2000", "L1988"]), ("gold+btc", "L_GB", ["long"])):
        for win in wins:
            R = window(df, win, ["SPY", "CASH", "SSO", "UPRO", col] + (["GLDG"] if col == "L_GOLD" else []))
            res = C.leg_block(*(R[c].to_numpy() for c in ("SPY", "CASH", "SSO", "UPRO", col)), paths=bm["paths"], block=bm["block"], seed=bm["seed"])
            res.update({"start": str(R.index[0].date()), "end": str(R.index[-1].date())})
            if col == "L_GOLD":
                res["gross_premium"] = float((R["GLDG"] - R["CASH"]).mean() * C.TRADING_DAYS)
                res["financing_fee"] = C.SPREAD + C.FEE["GDE"]
            out["legs"][f"{name}_{win}"] = res
    out["legs"]["carry_L2000"] = carry_breakeven(df, ci)
    return out


def carry_breakeven(df: pd.DataFrame, ci: dict) -> dict:
    """Carry has no historical path: every seed of the synthetic leg is a path (mu only shifts the mean)."""
    base = ci["base"].T                                                        # (seeds, T)
    R = window(df, "L2000", ["SPY", "CASH", "SSO", "UPRO"])
    spy, cash, sso, upro = (R[c].to_numpy() for c in ("SPY", "CASH", "SSO", "UPRO"))
    k, lev_r = C.lev_k_daily({"SPY": spy, "SSO": sso, "UPRO": upro, "CASH": cash}, float(np.median((spy + base).std(axis=1))) * np.sqrt(C.TRADING_DAYS))
    d_split, d_lev = C.premium_curves(spy, cash, base, lev_r)
    cf = C.closed_form(spy, cash, base, lev_r)
    return {"start": str(R.index[0].date()), "end": str(R.index[-1].date()), "k_lev": float(k), "mu_realized": None,
            "mu_scenarios_net": {t: m - C.FEE["RSSY"] for t, m in C.SCENARIOS.items()}, "corr_spy_leg": float(np.median([np.corrcoef(spy, b)[0, 1] for b in base[:200]])),
            "split": C.summarize_curves(None, d_split, cf["split"]), "lev": C.summarize_curves(None, d_lev, cf["lev"])}


# ---- Monte Carlo -----------------------------------------------------------------------------------

def mc_block(df: pd.DataFrame, k_lev: float) -> dict:
    cols = ["SPY", "SSO", "UPRO", "CASH", "RSST", "GDE", "TREND1X", "GLD"]
    R = window(df, "L2000", cols)
    X = R.to_numpy()
    ports = {"SPY": {"SPY": 1.0}, "SSO": {"SSO": 1.0}, "UPRO": {"UPRO": 1.0}, "SSO60": {"SSO": 0.6, "CASH": 0.4}, "RSST": {"RSST": 1.0}, "GDE": {"GDE": 1.0},
             "RSST/GDE": {"RSST": 0.5, "GDE": 0.5}, "STACK-F5": C.STACKS["STACK-F5"], "SPLIT-TREND": {"SPY": 0.5, "TREND1X": 0.5}, "SPLIT-GOLD": {"SPY": 0.5, "GLD": 0.5},
             "LEV=RSST/GDE": C.lev_alloc(k_lev)}
    W = np.array([C.weight_row(a, cols) for a in ports.values()])
    mc = BARS["mc"]
    out = {"k_lev": k_lev, "window": [str(R.index[0].date()), str(R.index[-1].date())], "horizons": {}}
    for h, yrs in HORIZONS.items():
        res = C.mc_part_b(X, W, yrs, mc["paths"], mc["block"], mc["seed"])
        out["horizons"][h] = C.part_b_summary(res, list(ports))
    return out


def part_c_primitives(df: pd.DataFrame, win: str) -> np.ndarray:
    w = window(df.assign(LT=df["L_TREND"]), win, ["SPYG", "CASH", "LT", "GLDG"])
    return w.to_numpy()


def part_c_runs(p88: np.ndarray, p00: np.ndarray, base: dict, hmm: dict) -> list[dict]:
    be = {"trend": 0.0180, "gold": 0.0281}                      # the break-even premia of the legacy's L1988 run, as registered in meta.yaml (trend 1.80%, gold 2.81% a year)
    return [{"variant": "C1_L1988_b21", "p": p88, "block": 21}, {"variant": "C1_L1988_b63", "p": p88, "block": 63},
            {"variant": "C1_L2000_b21", "p": p00, "block": 21}, {"variant": "C1_L2000_b63", "p": p00, "block": 63},
            {"variant": "C2_zero", "p": C.recenter(p88, 0.0, 0.0), "block": 21}, {"variant": "C2_breakeven", "p": C.recenter(p88, be["trend"], be["gold"]), "block": 21},
            {"variant": "C3_t", "p": p88, "sampler": "t"}, {"variant": "C3_hmm", "p": p88, "sampler": "hmm"}, {"variant": "C3_hmm_crash2x", "p": p88, "sampler": "hmm2"},
            {"variant": "C4_fin", "p": p88, "block": 21, "fin": True}]


def part_c_block(df: pd.DataFrame, t0: float) -> dict:
    p88, p00 = part_c_primitives(df, "L1988"), part_c_primitives(df, "L2000")
    w88 = window(df, "L1988", ["SPYG", "CASH", "SSO", "UPRO"])
    costs = C.letf_costs(*(w88[c].to_numpy() for c in ("SPYG", "CASH", "SSO", "UPRO")))
    base = C.param_base(p88)
    hmm = C.fit_hmm(p88, seed=SEED)
    t0 = tick(f"hmm fitted (loglik {hmm['loglik']:.1f})", t0)
    names = list(C.C_PORTS)
    W = np.array([C.weight_row(a, list(C.VEHICLES)) for a in C.C_PORTS.values()])
    mc = BARS["mc"]
    summary = {}
    for spec in part_c_runs(p88, p00, base, hmm):
        for h, yrs in HORIZONS.items():
            n = yrs * C.TRADING_DAYS
            rng = np.random.default_rng(mc["seed"])
            cagr, mdd = [], []
            for s0 in range(0, mc["paths"], 500):
                m = min(500, mc["paths"] - s0)
                fin = lm = None
                if "sampler" in spec:
                    prim = {"t": lambda: C.sample_t(base, n, m, rng), "hmm": lambda: C.sample_hmm_primitives(base, hmm, n, m, rng),
                            "hmm2": lambda: C.sample_hmm_primitives(base, hmm, n, m, rng, 2.0)}[spec["sampler"]]()
                else:
                    prim = C.bootstrap_primitives(spec["p"], n, m, spec["block"], rng)
                    if spec.get("fin"):
                        fin, lm = rng.uniform(0.005, 0.015, (m, 1)), rng.uniform(0.5, 1.5, (m, 1))
                eq = C.mix_paths(C.derive(prim, costs, fin, lm), W)
                st = C.path_stats(eq, yrs)
                cagr.append(st["cagr"]), mdd.append(st["mdd"])
            summary[f"{spec['variant']}|{h}"] = C.part_c_summary({"cagr": np.concatenate(cagr), "mdd": np.concatenate(mdd)}, names)
            t0 = tick(f"part C {spec['variant']} {h}", t0)
    return {"letf_costs": costs, "param": {k: v for k, v in base.items() if k not in ("mu", "cov")},
            "hmm": {"transmat": hmm["transmat"].tolist(), "pi": hmm["pi"].tolist(), "loglik": hmm["loglik"], "means_ann": (hmm["means"] * C.TRADING_DAYS).tolist(),
                    "vol_ann": [np.sqrt(np.diag(c) * C.TRADING_DAYS).tolist() for c in hmm["covars"]]}, "summary": summary}


# ---- the real funds and the episodes ---------------------------------------------------------------

def real_block(px: pd.DataFrame, df: pd.DataFrame, boot_cls) -> dict:
    r = on_sessions(px)[["SPY", "SSO", "UPRO", "RSST", "RSSY", "RSSX", "GDE", "DBMF", "KMLM", "GLD", "CASHX"]].pct_change(fill_method=None).rename(columns={"CASHX": "CASH"})
    out = {"sim_check": {}, "stacks": {}}
    sims = df
    for etf in ("SSO", "UPRO"):
        d = pd.DataFrame({"sim": sims[etf], "real": r[etf]}).dropna()
        wk = (1 + d).resample("W-FRI").prod() - 1
        yrs = len(d) / C.TRADING_DAYS
        s = {"start": str(d.index[0].date()), "end": str(d.index[-1].date()), "corr_weekly": float(wk.corr().iloc[0, 1]), "cagr_sim": float((1 + d["sim"]).prod() ** (1 / yrs) - 1),
             "cagr_real": float((1 + d["real"]).prod() ** (1 / yrs) - 1)}
        s["gap_pp"] = (s["cagr_sim"] - s["cagr_real"]) * 100
        out["sim_check"][etf] = s
    splits = {"RSST": ["DBMF", "KMLM"], "GDE": ["GLD"], "RSSY": [], "RSSX": []}
    for x, sp in splits.items():
        cols = ["SPY", "SSO", "UPRO", "CASH", x, *sp]
        R = r[cols].loc[r[x].first_valid_index():].iloc[1:].dropna()
        L = C.levels_from(np.vstack([np.zeros((1, len(cols))), R.to_numpy()]))
        idx = pd.DatetimeIndex([R.index[0] - pd.Timedelta(days=1), *R.index])
        pos = C.month_end_pos(idx)
        nav = lambda a: pd.Series(C.mix_equity(L, C.weight_row(a, cols), pos)[0], idx)  # noqa: E731
        navs = {n: nav({n: 1.0}) for n in ["SPY", "SSO", x]}
        k = C.match_k(L, cols, pos, float(C.vol_rows(navs[x].to_numpy()[None])[0]))
        navs["LEV"] = nav(C.lev_alloc(k))
        for s_ in sp:
            navs[f"50 SPY + 50 {s_}"] = nav({"SPY": 0.5, s_: 0.5})
        boot = boot_cls(len(R))
        cash = pd.Series(np.r_[0.0, R["CASH"].to_numpy()], idx)
        out["stacks"][x] = {"start": str(R.index[0].date()), "end": str(R.index[-1].date()), "sessions": len(R), "k_lev": k,
                            "metrics": {n: C.metrics(v, cash) for n, v in navs.items()}, "vs": {n: C.compare(navs[x].to_numpy(), v.to_numpy(), boot) for n, v in navs.items() if n != x}}
    return out


def episodes_block(px: pd.DataFrame, navs: dict[str, pd.Series]) -> dict:
    show = ["SPY", "SSO", "UPRO", "SSO60", "RSST", "GDE", "RSST/GDE", "STACK-F5", "SPLIT-TREND", "SPLIT-GOLD", "LEV=RSST/GDE [SPY/SSO]"]
    real = ["SPY", "SSO", "UPRO", "RSST", "RSSY", "RSSX", "GDE", "DBMF", "KMLM", "GLD"]
    out = {"sim": {}, "real": {}}
    for ep, (a, b) in EPISODES.items():
        out["sim"][ep] = {k: C.episode_return(navs[k], a, b) for k in show}
        out["real"][ep] = {k: C.episode_return(px[k].dropna(), a, b) for k in real}
    return out


# ---- CART-F5 ---------------------------------------------------------------------------------------

class FS2(P1.FS):
    """Portfolio/001's setup with this study's two portfolios (yearly restore, as CART-F5)."""

    MINE: dict = {}

    def weights(self, name: str, lag: int = 1) -> pd.DataFrame:
        if name in self.MINE:
            return P1C.load_013().fixed_weights(self.idx, self.MINE[name])
        return super().weights(name, lag)

    def curve(self, name: str, *, tax: float = 0.0, **kw) -> pd.Series:
        kw.setdefault("freq", "Y")
        return super().curve(name, tax=tax, **kw)


def f5_funds(px: pd.DataFrame, mom: pd.Series):
    S13, _, _, info = P1.R13.build(px, mom)
    long_f = P1.long_funds(px, mom, info)
    ssor = px["SSOSIM"].dropna().pct_change()
    sso = C15.splice_real(px["SSO"].dropna(), ssor)
    spyn = (1 + px["SPYSIM"].dropna().pct_change() - C.FEE["SPY"] / C.TRADING_DAYS).cumprod()

    def extend(f: pd.DataFrame) -> pd.DataFrame:
        g = f.copy()
        g["SSO"], g["SPYN"] = sso.reindex(g.index), spyn.reindex(g.index)
        return g / g.iloc[0]
    return P1.with_rsst(extend(S13.funds), HAIRCUT_PP), P1.with_rsst(extend(long_f), HAIRCUT_PP), info


def f5_block(px: pd.DataFrame, mom: pd.Series) -> dict:
    funds, long_f, info = f5_funds(px, mom)
    end = LAST
    S, L = FS2("base", P1.cut(funds, end), px), FS2("long", P1.cut(long_f, end), px)
    # the slice's k: the volatility of 35 RSST / 30 GDE (daily restore) in L2000, the LEV(k) of SPY (net) and SSO at that volatility
    r = funds.loc["2000-01-03":end].pct_change().dropna()
    slice_r = (35 * r["RSST"] + 30 * r["GDE"]) / 65
    k, _ = C.lev_k_daily({"SPY": r["SPYN"].to_numpy(), "SSO": r["SSO"].to_numpy(), "UPRO": r["UPRO"].to_numpy(), "CASH": r["TBILL"].to_numpy()}, float(slice_r.std() * np.sqrt(C.TRADING_DAYS)))
    a = C.lev_alloc(k)
    lev = {"SPYN": 65 * a["SPY"] / 100, "SSO": 65 * a["SSO"] / 100}
    FS2.MINE = {"F5LEV": {"SPMO": 0.20, "AVUV": 0.15, **lev}}
    boot = C.Boot(5000, 63, 7)
    out = {"k": k, "alloc_lev": {"SPMO": 0.20, "AVUV": 0.15, **lev}, "windows": {}}
    wins = {"L2000": (S, "2000-01-03"), "L1988": (L, "1988-01-04")}
    for name, (setup, start) in wins.items():
        eq = {n: setup.curve(n, tax=TAX).loc[start:] for n in ("F5", "F5LEV")}
        pre = {n: setup.curve(n).loc[start:] for n in ("F5", "F5LEV")}
        cash = setup.cash.pct_change().loc[start:]
        out["windows"][name] = {"metrics": {n: C.metrics(v / v.iloc[0], cash) for n, v in eq.items()}, "metrics_pre_tax": {n: C.metrics(v / v.iloc[0], cash) for n, v in pre.items()},
                                "vs": C.compare((eq["F5LEV"] / eq["F5LEV"].iloc[0]).to_numpy(), (eq["F5"] / eq["F5"].iloc[0]).to_numpy(), boot)}
    out["criterion"] = {"c1_p_win_L2000": bool(out["windows"]["L2000"]["vs"]["p_win"] >= BARS["h7"]["p_win_min"]), "c2_median_L1988": bool(out["windows"]["L1988"]["vs"]["median_excess"] >= BARS["h7"]["l1988_median_min"])}
    out["criterion"]["change"] = bool(out["criterion"]["c1_p_win_L2000"] and out["criterion"]["c2_median_L1988"])
    out["brl"] = f5_brl(S, "2000-01-03")
    return out


def f5_brl(S: FS2, start: str) -> dict:
    """The same two portfolios through core.sim with the 15% tax computed in reais (PTAX, loss carried forward) against the same run in dollars."""
    ptax = load_ptax().reindex(S.idx).ffill()
    sched = P3.period_ends(S.idx, "Y") if hasattr(P3, "period_ends") else P1C.load_013().load_003().period_ends(S.idx, "Y")
    res = {}
    for n in ("F5", "F5LEV"):
        w = S.weights(n)
        cols = [c for c in w.columns if (w[c] != 0).any()]
        px = S.funds[cols]
        kw = dict(exec="close", cost=C.COST, min_change=0.0, schedule=sched, tax_rate=TAX, initial=10_000.0, start=start)
        usd, brl = sim.simulate(w[cols], px, px, **kw), sim.simulate(w[cols], px, px, fx=ptax, carry_loss=True, **kw)
        res[n] = {k: {"final_net": float(r.net.equity.iloc[-1]), "liquidation_after_tax": float(r.net.liquidation_after_tax), "tax_paid": float(r.net.taxes["tax"].sum())} for k, r in (("usd_tax", usd), ("brl_tax", brl))}
        yrs = (S.idx[-1] - pd.Timestamp(start)).days / 365.25
        for k in res[n]:
            res[n][k]["cagr_liquidated"] = float((res[n][k]["liquidation_after_tax"] / 10_000.0) ** (1 / yrs) - 1)
    res["cagr_gap_brl_pp"] = {k: 100 * (res["F5LEV"]["brl_tax"]["cagr_liquidated"] - res["F5"]["brl_tax"]["cagr_liquidated"]) for k in ("F5LEV minus F5",)}
    return res


# ---- relative lens, gates and robustness -----------------------------------------------------------

def relative_block(navs: dict[str, dict[str, pd.Series]]) -> dict:
    out = {}
    for win, nv in navs.items():
        out[win] = {}
        for label, key in (("RSST/GDE", "RSST/GDE"), ("LEV(k*) of RSST/GDE", "LEV=RSST/GDE [SPY/SSO]")):
            s, b = nv[key], nv["SPY"]
            out[win][label] = {"relative_summary": relative_summary(relative_equity(s, b), warmup=BARS["warmup"]),
                               "telltale": {str(h): telltale(windows(s, b, h, warmup=BARS["warmup"]), h) for h in BARS["rolling_windows_years"]}}
    return out


def gates_block(df: pd.DataFrame, boot: C.Boot, k_stack: dict) -> dict:
    """The seven gates on the 50/50, RSST, GDE, STACK-F5 and the levered S&P of the 50/50, on L2000; the PBO over the daily returns of every L2000 portfolio."""
    w = WinRun(df, "L2000", boot)
    allocs = {**w.ports, "LEV=RSST/GDE": C.lev_alloc(k_stack["RSST/GDE"])}
    mat = np.column_stack([w.nav(a).pct_change().fillna(0.0).to_numpy() for a in allocs.values()])
    cfg = {k: v for k, v in META["validation"].items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
    out = {"pbo_configurations": list(allocs), "window": [str(w.index[0].date()), str(w.index[-1].date())], "family_n": trials.family_n(META["validation"]["dsr"]["family"], rows=META["validation"]["dsr"]["ledger_rows"])}
    for n in ("RSST/GDE", "RSST", "GDE", "STACK-F5", "LEV=RSST/GDE"):
        alloc = allocs[n]

        def rerun(mult: float, alloc=alloc) -> pd.Series:
            return WinRun(df, "L2000", boot, cost=C.COST * mult, extra_drag=mult - 1).nav(alloc)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            g = run_gates(w.nav(alloc) * 10_000.0, config=cfg, seed=SEED, rerun=rerun, pbo_returns=mat)
        req = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
        out[n] = {"passes": g["passes"], "required": req, "required_passed": int(sum(req.values())), "overall_pass": all(req.values()), "detail": g["gates"]}
    return out


def robustness_block(df: pd.DataFrame, boot: C.Boot, k: float, k_f: dict) -> dict:
    """50/50 RSST/GDE against LEV(k*) (k frozen from the base run) under D+1, 2x and 3x costs."""
    out = {}
    for tag, kw in (("base", {}), ("d_plus_1", {"d1": True}), ("cost_2x", {"cost": C.COST * 2, "extra_drag": 1}), ("cost_3x", {"cost": C.COST * 3, "extra_drag": 2})):
        w = WinRun(df, "L2000", boot, **kw)
        st, lv, spy = w.nav(C.STACKS["RSST/GDE"]), w.nav(C.lev_alloc(k)), w.nav({"SPY": 1.0})
        out[tag] = {"stack": C.metrics(st, w.R["CASH"]), "lev": C.metrics(lv, w.R["CASH"]), "vs_lev": C.compare(st.to_numpy(), lv.to_numpy(), boot), "vs_spy": C.compare(st.to_numpy(), spy.to_numpy(), boot)}
    return out


# ---- parity ----------------------------------------------------------------------------------------

def parity_block(s: dict) -> dict:
    cells = []

    def add(group: str, label: str, post, got, tol_key: str, scale: float = 1.0) -> None:
        if post is None or got is None:
            return
        c = C.parity_label(post, got * scale, TOL[tol_key])
        cells.append({"group": group, "label": label, "tolerance_key": tol_key, **c})

    t2 = s["windows"]["L2000"]
    key = {"LEV_RSST_GDE": "LEV=RSST/GDE [SPY/SSO]"}
    for name, vals in PARITY["table_2000"].items():
        m = t2["metrics"].get(key.get(name, name))
        if m is None:
            continue
        for metric, post in vals.items():
            if metric == "k":
                add("table_2000", f"{name} k", post, t2["lev"]["RSST/GDE"]["SPY/SSO"]["k"], "k")
            else:
                add("table_2000", f"{name} {metric}", post, m[metric], metric)
    for x, byw in PARITY["same_risk_pp"].items():
        for win, (pt, lo, hi) in byw.items():
            v = s["windows"][win]["lev"].get(x, {}).get("SPY/SSO", {}).get("vs")
            if v is None:
                continue
            add("same_risk", f"{x} {win} point", pt, v["excess_ann"], "excess_pp", 100)
            add("same_risk", f"{x} {win} ci_low", lo, v["ci_low"], "ci_bound_pp", 100)
            add("same_risk", f"{x} {win} ci_high", hi, v["ci_high"], "ci_bound_pp", 100)
    for x, post in PARITY["stack_minus_split_pp"].items():
        win = "long" if x == "RSSX" else "L2000"
        add("stack_vs_split", x, post, s["windows"][win]["vs"][x]["SPLIT"]["excess_ann"], "excess_pp", 100)
    mm = PARITY["mdd_matching"]
    add("mdd_matching", "k", mm["k"], t2["lev"]["RSST/GDE"]["MDD"]["k"], "k")
    add("mdd_matching", "excess", mm["rsst_gde_excess_pp"], t2["lev"]["RSST/GDE"]["MDD"]["vs"]["excess_ann"], "excess_pp", 100)
    add("mdd_matching", "p_win", mm["p_win"], t2["lev"]["RSST/GDE"]["MDD"]["vs"]["p_win"], "probability")
    dmap = {"LEV_RSST_GDE": "LEV=RSST/GDE [SPY/SSO]"}
    for name, (a, b, c) in PARITY["decomposition_pp"].items():
        d = t2["decomp"][dmap.get(name, name)]
        add("decomposition", f"{name} premium", a, d["premium"], "decomp_pp", 100)
        add("decomposition", f"{name} drag", b, d["drag"], "decomp_pp", 100)
        add("decomposition", f"{name} growth", c, d["realized"], "decomp_pp", 100)
    for tag, (be, p95, earned) in PARITY["break_even_pct"].items():
        leg, win = tag.rsplit("_", 1) if tag.startswith("gold_btc") is False else ("gold+btc", "long")
        leg = {"gold_btc": "gold+btc"}.get(leg, leg)
        b = s["breakeven"]["legs"].get(f"{leg}_{win}")
        if b is None:
            continue
        add("break_even", f"{tag} break-even", be, b["lev"]["hist"]["value"] if b["lev"]["hist"] else b["lev"]["boot_median"]["value"], "mu_star_pp", 100)
        add("break_even", f"{tag} p95", p95, b["lev"]["boot_p95"]["value"], "mu_star_pp", 100)
        add("break_even", f"{tag} earned", earned, b["mu_realized"], "mu_star_pp", 100)
    for tag, vals in {**{k: v for k, v in PARITY["break_even_vs_split_pct"].items()}}.items():
        b = s["breakeven"]["legs"][f"{tag}_L2000"]["split"]["hist"]["value"]
        add("break_even", f"{tag} against the split", vals, b, "mu_star_pp", 100)
    mb = s["mc"]["horizons"]["20y"]
    for n, (med, p5, pbeat, p40, p60) in PARITY["mc_20y"].items():
        m = mb[n]
        add("mc_20y", f"{n} median", med, m["cagr_median"], "mc_cagr")
        add("mc_20y", f"{n} p5", p5, m["cagr_p5"], "mc_cagr")
        add("mc_20y", f"{n} P(beats SPY)", pbeat, m["p_beat_spy"], "probability")
        add("mc_20y", f"{n} P(DD<-40%)", p40, m["p_mdd_40"], "probability")
        add("mc_20y", f"{n} P(DD<-60%)", p60, m["p_mdd_60"], "probability")
    pc = s["mc_stress"]["summary"]
    for var, (cs, cl, csp, d_s, d_l, pw, gap) in PARITY["part_c_20y"].items():
        x = pc[f"{var}|20y"]
        add("part_c_20y", f"{var} median stack", cs, x["ports"]["RSST/GDE"]["cagr"]["p50"], "mc_cagr")
        add("part_c_20y", f"{var} median levered", cl, x["ports"]["LEV-RSST/GDE"]["cagr"]["p50"], "mc_cagr")
        add("part_c_20y", f"{var} median SPY", csp, x["ports"]["SPY"]["cagr"]["p50"], "mc_cagr")
        add("part_c_20y", f"{var} P(DD<-40%) stack", d_s, x["ports"]["RSST/GDE"]["p_mdd_40"], "probability")
        add("part_c_20y", f"{var} P(DD<-40%) levered", d_l, x["ports"]["LEV-RSST/GDE"]["p_mdd_40"], "probability")
        add("part_c_20y", f"{var} P(stack wins)", pw, x["pairs"]["RSST/GDE > LEV-RSST/GDE"]["p"], "probability")
        add("part_c_20y", f"{var} median gap", gap, x["pairs"]["RSST/GDE > LEV-RSST/GDE"]["d_p50"], "mc_cagr")
    order = ["SPY", "SSO", "SPY/SSO same vol", "RSST", "GDE", "RSST/GDE"]
    keys = ["SPY", "SSO", "LEV=RSST/GDE [SPY/SSO]", "RSST", "GDE", "RSST/GDE"]
    for ep, vals in PARITY["episodes_pct"].items():
        for lab, k_, post in zip(order, keys, vals):
            add("episodes", f"{ep} {lab}", post / 100, s["episodes"]["sim"][ep][k_], "episode")
    f5 = s["f5"]["windows"]
    for win, v in PARITY["cart_f5"].items():
        for n, key_ in (("cart_f5", "F5"), ("cart_f5_lev", "F5LEV")):
            add("cart_f5", f"{win} {n} cagr", v[n][0], f5[win]["metrics"][key_]["cagr"], "cagr")
            add("cart_f5", f"{win} {n} max drawdown", v[n][1], f5[win]["metrics"][key_]["max_drawdown"], "max_drawdown")
        add("cart_f5", f"{win} cagr difference", v["d_cagr_pp"], f5[win]["vs"]["d_cagr"], "excess_pp", 100)
        if "p_win" in v:
            add("cart_f5", f"{win} P(win)", v["p_win"], f5[win]["vs"]["p_win"], "probability")
    real = s["real"]["stacks"]["RSST"]["vs"]["LEV"]
    add("real", "RSST against LEV, point", PARITY["real_pp"]["RSST_vs_lev"][0], real["excess_ann"], "excess_pp", 100)
    add("real", "RSST against LEV, ci_low", PARITY["real_pp"]["RSST_vs_lev"][1], real["ci_low"], "ci_bound_pp", 100)
    add("real", "RSST against LEV, ci_high", PARITY["real_pp"]["RSST_vs_lev"][2], real["ci_high"], "ci_bound_pp", 100)
    lc = s["mc_stress"]["letf_costs"]
    add("letf_costs", "c2", PARITY["t_costs"]["sso_implied_pct"] / 100, lc["c2"], "mc_cagr")
    add("letf_costs", "c3", PARITY["t_costs"]["upro_implied_pct"] / 100, lc["c3"], "mc_cagr")
    add("letf_costs", "corr with SSOSIM", PARITY["t_costs"]["sso_corr"], lc["corr_sso"], "probability")
    return {"cells": cells, "within": sum(c["within"] for c in cells), "total": len(cells),
            "by_group": {g: {"within": sum(c["within"] for c in cells if c["group"] == g), "total": sum(c["group"] == g for c in cells)} for g in dict.fromkeys(c["group"] for c in cells)}}


# ---- hypotheses ------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    b = BARS
    wl = s["windows"]
    h = {}
    cells = {}
    for x, pair in b["h1"]["pairs"].items():
        v, v88 = wl["L2000"]["vs"][x]["SPLIT"], wl["L1988"]["vs"][x]["SPLIT"]
        cells[x] = {"ci_low_L2000": v["ci_low"], "d_cagr_L2000": v["d_cagr"], "d_cagr_L1988": v88["d_cagr"], "pass": bool(v["ci_low"] > 0 and v88["d_cagr"] > 0)}
    h["H1"] = {"cells": cells, "pass": all(c["pass"] for c in cells.values())}
    v = wl["L2000"]["lev"]["RSST/GDE"]["SPY/SSO"]["vs"]
    h["H2"] = {"ci_low": v["ci_low"], "excess": v["excess_ann"], "ci_high": v["ci_high"], "pass": bool(v["ci_low"] > b["h2"]["ci_low_min"])}
    h3 = {}
    for win, xs in (("L2000", ["RSST", "GDE", "RSST/GDE", "STACK-F5"]), ("L1988", ["RSST", "GDE", "RSST/GDE", "STACK-F5"]), ("long", ["RSSX", "TRIO", "RSST/GDE"])):
        for x in xs:
            h3[f"{x} {win}"] = wl[win]["lev"][x]["SPY/SSO"]["vs"]["ci_high"]
    rssy = s["carry"]["scenarios"]["aqr_2000"]["d_vs_lev"]
    h3["RSSY aqr_2000 L2000 (p95 over seeds)"] = rssy["p95"]
    h["H3"] = {"upper_bounds": h3, "losing_cells": [k for k, u in h3.items() if u < b["h3"]["upper_not_below"]], "pass": bool(all(u >= b["h3"]["upper_not_below"] for u in h3.values()))}
    gaps = {x: wl["L2000"]["metrics"][x]["max_drawdown"] - wl["L2000"]["lev"][x]["SPY/SSO"]["max_drawdown"] for x in b["h4"]["portfolios"]}
    h["H4"] = {"mdd_advantage": gaps, "bar": b["h4"]["shallower_by_min"], "pass": bool(all(g >= b["h4"]["shallower_by_min"] for g in gaps.values()))}
    legs = s["breakeven"]["legs"]
    h5 = {}
    for leg, mx in (("trend", b["h5"]["trend_max"]), ("gold", b["h5"]["gold_max"])):
        for win in b["h5"]["windows"]:
            r = legs[f"{leg}_{win}"]["lev"]
            hist = r["hist"]["value"] if r["hist"]["value"] is not None else None
            h5[f"{leg} {win}"] = {"hist": hist, "bound": r["hist"]["bound"], "closed": r["closed"], "bar": mx,
                                  "pass": bool(hist is not None and r["hist"]["bound"] is None and hist <= mx and abs(r["closed"] - hist) <= b["h5"]["closed_form_tolerance"])}
    h["H5"] = {"cells": h5, "pass": all(c["pass"] for c in h5.values())}
    gap = {n: d["gap"] for n, d in wl["L2000"]["decomp"].items()}
    worst = max(gap, key=lambda n: abs(gap[n]))
    h["H6"] = {"max_abs_gap": abs(gap[worst]), "worst": worst, "bar": b["h6"]["tolerance_per_year"], "pass": bool(abs(gap[worst]) <= b["h6"]["tolerance_per_year"])}
    c = s["f5"]["criterion"]
    h["H7"] = {"p_win_L2000": s["f5"]["windows"]["L2000"]["vs"]["p_win"], "median_excess_L1988": s["f5"]["windows"]["L1988"]["vs"]["median_excess"], "criterion_changes_portfolio": c["change"], "pass": bool(not c["change"])}
    pc = s["mc_stress"]["summary"]
    tail = {k.split("|")[0]: v["ports"]["RSST/GDE"]["p_mdd_40"] < v["ports"]["LEV-RSST/GDE"]["p_mdd_40"] for k, v in pc.items() if k.endswith("|20y")}
    h["H8"] = {"by_variant": tail, "pass": bool(len(tail) == b["h8"]["variants"] and all(tail.values()))}
    z = pc[f"{b['h9']['variant']}|20y"]["pairs"]["RSST/GDE > LEV-RSST/GDE"]["p"]
    h["H9"] = {"p_stack_wins_zero": z, "pass": bool(z < b["h9"]["p_stack_wins_below"])}
    ep = s["episodes"]["sim"]
    st, lv = "RSST/GDE", "LEV=RSST/GDE [SPY/SSO]"
    slow = {e: ep[e][st] - ep[e][lv] for e in b["h10"]["slow"]}
    fast = {e: ep[e][st] - ep[e][lv] for e in b["h10"]["fast"]}
    h["H10"] = {"slow_gap": slow, "fast_gap": fast, "pass": bool(all(g > 0 for g in slow.values()) and all(g <= b["h10"]["fast_advantage_max"] for g in fast.values()))}
    g = s["gates"]["RSST/GDE"]
    h["H11"] = {"required_passed": g["required_passed"], "dsr_pass": bool(g["passes"].get("dsr", False)), "pass": bool(not g["overall_pass"] and not g["passes"].get("dsr", False))}
    return h


# ---- the run ---------------------------------------------------------------------------------------

def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = load_prices(TICKERS, ("1800-01-01", "2100-01-01")).loc[:LAST]
    df = long_returns(px)
    boot = C.Boot()
    out = {"first_dates": {t: str(px[t].dropna().index[0].date()) for t in TICKERS if t in px}}
    t0 = tick("prices and funds", t0)
    out["windows"], navs = {}, {}
    for win in ("L2000", "L1988", "long"):
        out["windows"][win], navs[win] = run_window(df, win, boot)
        t0 = tick(f"window {win}", t0)
    k_stack = {x: out["windows"]["L2000"]["lev"][x]["SPY/SSO"]["k"] for x in out["windows"]["L2000"]["lev"]}
    ci = carry_inputs(px, df)
    out["carry"] = carry_block(df, ci, boot)
    t0 = tick("carry", t0)
    out["breakeven"] = breakeven_block(df, ci)
    t0 = tick("break-even", t0)
    out["mc"] = mc_block(df, k_stack["RSST/GDE"])
    t0 = tick("Monte Carlo part B", t0)
    out["mc_stress"] = part_c_block(df, t0)
    t0 = tick("Monte Carlo part C", t0)
    out["real"] = real_block(px, df, lambda n: C.Boot())
    out["episodes"] = episodes_block(px, navs["L2000"])
    t0 = tick("real funds and episodes", t0)
    mom = store.read("factor", "MOM") / 100
    px_f = load_prices(P1.META["datasets"]["tickers"]).loc[:LAST]
    out["f5"] = f5_block(px_f, mom)
    t0 = tick("CART-F5", t0)
    out["relative"] = relative_block({w: navs[w] for w in ("L2000", "L1988")})
    out["gates"] = gates_block(df, boot, k_stack)
    out["robustness"] = robustness_block(df, boot, k_stack["RSST/GDE"], k_stack)
    t0 = tick("relative, gates, robustness", t0)
    sens = {}
    sens["rsst_no_discount"] = run_window(long_returns(px, 0.0), "L2000", boot)[0]
    sens["spread_0_70"] = run_window(long_returns(px, HAIRCUT_PP, META["costs"]["spread"]["sensitivity"]), "L2000", boot)[0]
    C.WINDOWS["L2000_next"] = ("2000-01-04", C.WINDOWS["L2000"][1])         # the base day one session later: the registered L2000 drops the first session's return, this keeps it out (the first run's window)
    sens["base_day_2000_01_04"] = run_window(df, "L2000_next", boot)[0]
    out["sensitivity"] = {k: {"metrics": {n: v for n, v in r["metrics"].items() if n in C.STACKS}, "lev": {x: {m: {"k": d["k"], "vs": d["vs"]} for m, d in lv.items()} for x, lv in r["lev"].items()}} for k, r in sens.items()}
    t0 = tick("sensitivities", t0)
    out["n_trials"], out["n_trials_family"], out["seed"] = META["n_trials"], trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]), SEED
    out["parity"] = parity_block(out)
    out["hypotheses"] = hypotheses(out)
    return out, navs


# ---- figures ---------------------------------------------------------------------------------------

def figures(s: dict, navs: dict) -> None:
    from oq_tools.report import charts
    nv = navs["L2000"]
    g = pd.DataFrame({"50/50 RSST/GDE": nv["RSST/GDE"], "SSO": nv["SSO"], "SPY/SSO at the same vol": nv["LEV=RSST/GDE [SPY/SSO]"], "SPY": nv["SPY"], "50 SPY / 50 trend": nv["SPLIT-TREND"]})
    charts.save(charts.line(g / g.iloc[0], title="$1 in 2000: the stack, the levered S&P and the split", subtitle="monthly restore, 5 bps a side, pre-tax; log scale", log=True, y_title="growth of $1", dashes=True), ASSETS / "fig01-growth.png")
    rows = {}
    for win, label in (("L2000", "2000-2026"), ("L1988", "1988-2026"), ("long", "2015-2026")):
        for x, d in s["windows"][win]["lev"].items():
            v = d["SPY/SSO"]["vs"]
            rows[f"{x} {label}"] = {"ci low": 100 * v["ci_low"], "point": 100 * v["excess_ann"], "ci high": 100 * v["ci_high"]}
    charts.save(charts.dot(pd.DataFrame(rows).T, title="Stack minus the levered S&P at the same volatility, points a year", subtitle="90% bootstrap interval; the tie is zero", x_title="points of CAGR"), ASSETS / "fig02-same-risk.png")
    sp = {f"{x} - {s['windows']['L2000']['vs'][x]['SPLIT'] and 'split'}": 100 * s["windows"]["L2000"]["vs"][x]["SPLIT"]["excess_ann"] for x in ("RSST", "GDE")}
    be = {}
    for tag, b in s["breakeven"]["legs"].items():
        be[tag] = {"break-even against LEV": 100 * (b["lev"]["hist"]["value"] if b["lev"]["hist"] else b["lev"]["boot_median"]["value"]), "needed for P 0.95": 100 * (b["lev"]["boot_p95"]["value"] if b["lev"]["boot_p95"]["value"] is not None else np.nan), "earned": 100 * (b["mu_realized"] if b["mu_realized"] is not None else np.nan)}
    charts.save(charts.bar(pd.DataFrame(be).T.fillna(0), title="The break-even premium of each leg against the levered S&P", subtitle="percent a year over cash, net of fund costs; zero stands for none reached or not applicable", y_title="% a year", value_format="{:.1f}"), ASSETS / "fig03-breakeven.png")
    dec = pd.DataFrame({n: {"extra return": 100 * d["premium"], "extra drag": 100 * d["drag"], "extra growth": 100 * d["realized"]} for n, d in s["windows"]["L2000"]["decomp"].items() if n in ("SSO", "UPRO", "RSST", "GDE", "RSST/GDE", "LEV=RSST/GDE [SPY/SSO]")}).T
    charts.save(charts.bar(dec, title="Where the growth over SPY comes from, 2000-2026", subtitle="points a year; g = m - sigma^2/2", y_title="points a year", value_format="{:.1f}"), ASSETS / "fig04-decomposition.png")
    sm = s["mc_stress"]["summary"]
    var = [k.split("|")[0] for k in sm if k.endswith("|20y")]
    mc = pd.DataFrame({"P(DD < -40%) stack": [100 * sm[f"{v}|20y"]["ports"]["RSST/GDE"]["p_mdd_40"] for v in var], "P(DD < -40%) levered S&P": [100 * sm[f"{v}|20y"]["ports"]["LEV-RSST/GDE"]["p_mdd_40"] for v in var],
                       "P(stack ends ahead)": [100 * sm[f"{v}|20y"]["pairs"]["RSST/GDE > LEV-RSST/GDE"]["p"] for v in var]}, index=var)
    charts.save(charts.dot(mc, title="Ten Monte Carlo variants, 20 years: the tail and the return", subtitle="5,000 paths each; percent", x_title="percent"), ASSETS / "fig05-monte-carlo.png")
    ep = pd.DataFrame({e: {n: 100 * v for n, v in d.items() if n in ("SPY", "SSO", "RSST", "GDE", "RSST/GDE", "LEV=RSST/GDE [SPY/SSO]") and v is not None} for e, d in s["episodes"]["sim"].items()}).T
    charts.save(charts.bar(ep.rename(columns={"LEV=RSST/GDE [SPY/SSO]": "SPY/SSO same vol"}), title="Crisis episodes: return from peak to trough", subtitle="stacks help in slow bears, not in fast crashes", y_title="%", value_format="{:.0f}"), ASSETS / "fig06-episodes.png")
    f5 = s["f5"]["windows"]
    cf = pd.DataFrame({w: {"CART-F5": 100 * f5[w]["metrics"]["F5"]["cagr"], "CART-F5-LEV": 100 * f5[w]["metrics"]["F5LEV"]["cagr"]} for w in f5}).T
    charts.save(charts.bar(cf, title="CART-F5 against the same portfolio with SPY/SSO in place of the stack", subtitle="after the 15% tax, CAGR in percent", y_title="% a year", value_format="{:.1f}"), ASSETS / "fig07-cart-f5.png")


# ---- tables ----------------------------------------------------------------------------------------

def pct(x, d: int = 1) -> str:
    return "n/a" if x is None else f"{100 * x:.{d}f}%"


def tables(s: dict) -> str:
    out = []
    for win in ("L2000", "L1988", "long"):
        w = s["windows"][win]
        rows = [{"portfolio": n, "CAGR": pct(m["cagr"]), "vol": pct(m["vol"]), "Sharpe": m["sharpe"], "max DD": pct(m["max_drawdown"], 0), "underwater (yr)": m["underwater_years"], "worst 10y": pct(m["worst_10y"])} for n, m in w["metrics"].items() if "[" not in n or "SPY/SSO" in n]
        out.append(f"## Portfolios, {win} ({w['start']} to {w['end']})\n\n" + markdown_table(rows, list(rows[0]), {"Sharpe": "{:.2f}", "underwater (yr)": "{:.1f}"}))
        rows = []
        for x, d in w["lev"].items():
            for mode, v in d.items():
                vs = v["vs"]
                rows.append({"stack": x, "matching": mode, "k": v["k"], "excess (pp)": 100 * vs["excess_ann"], "ci low": 100 * vs["ci_low"], "ci high": 100 * vs["ci_high"], "P(win)": vs["p_win"], "verdict": C.verdict(vs)})
        out.append(f"## Stack against the levered S&P, {win}\n\n" + markdown_table(rows, list(rows[0]), {"k": "{:.2f}", "excess (pp)": "{:+.1f}", "ci low": "{:+.1f}", "ci high": "{:+.1f}", "P(win)": "{:.2f}"}))
    rows = [{"leg": k, "mu realised": pct(v["mu_realized"]), "k": v["k_lev"], "vs LEV (hist)": pct(v["lev"]["hist"]["value"] if v["lev"]["hist"] else None), "vs LEV (P 0.95)": pct(v["lev"]["boot_p95"]["value"]), "closed form": pct(v["lev"]["closed"]),
             "vs split (hist)": pct(v["split"]["hist"]["value"] if v["split"]["hist"] else None)} for k, v in s["breakeven"]["legs"].items()]
    out.append("## Break-even premium\n\n" + markdown_table(rows, list(rows[0]), {"k": "{:.2f}"}))
    for h, d in s["mc"]["horizons"].items():
        rows = [{"portfolio": n, "median CAGR": pct(v["cagr_median"]), "p5": pct(v["cagr_p5"]), "P(beats SPY)": pct(v["p_beat_spy"], 0), "P(DD<-40%)": pct(v["p_mdd_40"], 0), "P(DD<-60%)": pct(v["p_mdd_60"], 0)} for n, v in d.items()]
        out.append(f"## Monte Carlo part B, {h}\n\n" + markdown_table(rows, list(rows[0])))
    rows = []
    for k, v in s["mc_stress"]["summary"].items():
        if k.endswith("|20y"):
            p, pr = v["ports"], v["pairs"]["RSST/GDE > LEV-RSST/GDE"]
            rows.append({"variant": k.split("|")[0], "median stack": pct(p["RSST/GDE"]["cagr"]["p50"]), "median levered": pct(p["LEV-RSST/GDE"]["cagr"]["p50"]), "median SPY": pct(p["SPY"]["cagr"]["p50"]),
                         "P(DD<-40%) stack": pct(p["RSST/GDE"]["p_mdd_40"], 0), "levered": pct(p["LEV-RSST/GDE"]["p_mdd_40"], 0), "P(stack wins)": pct(pr["p"], 0), "median gap (pp)": 100 * pr["d_p50"]})
    out.append("## Monte Carlo part C, 20 years\n\n" + markdown_table(rows, list(rows[0]), {"median gap (pp)": "{:+.1f}"}))
    rows = [{"episode": e, **{n: pct(v, 0) for n, v in d.items()}} for e, d in s["episodes"]["sim"].items()]
    out.append("## Episodes\n\n" + markdown_table(rows, list(rows[0])))
    rows = [{"hypothesis": k, "pass": "yes" if v["pass"] else "no"} for k, v in s["hypotheses"].items()]
    out.append("## Hypotheses\n\n" + markdown_table(rows, ["hypothesis", "pass"]))
    rows = [{"group": g, "within": v["within"], "total": v["total"]} for g, v in s["parity"]["by_group"].items()]
    out.append("## Parity with the draft\n\n" + markdown_table(rows, ["group", "within", "total"]))
    return "\n\n".join(out) + "\n"


def main() -> None:
    s, navs = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    cells = s["parity"].pop("cells")
    pd.DataFrame(cells).to_csv(RESULTS / "parity_cells.csv", index=False, float_format="%.6g")
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True, default=float, allow_nan=False) + "\n")
    (RESULTS / "tables.md").write_text(tables(s))
    s["parity"]["cells"] = cells
    figures(s, navs)
    for k, v in s["hypotheses"].items():
        print(k, "PASS" if v["pass"] else "FAIL", {a: b for a, b in v.items() if a != "pass"})


if __name__ == "__main__":
    main()
