"""Study return-stacking/003: RSST (S&P 500 plus trend) against RSSY (S&P 500 plus carry), the break-even carry premium and the proxy of the carry leg.

`systemd-run --user --scope -p MemoryMax=10G -p MemorySwapMax=0 uv run python studies/return-stacking/003-rsst-vs-rssy/src/run.py` writes results/ and assets/ and prints the verdicts
(the figures need a session where the browser opens: not under `--pipe`). Bars, windows, weights, expense ratios and the family come from meta.yaml, written before
the first run. Part A is the live window (2024-05-29 to 2026-11-27, the real funds); Part B turns the question round on 2000 to 2026 with a synthetic carry leg;
Part C tests AQR's carry series as a proxy of the leg.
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
from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.gates import REQUIRED, run_gates

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C10, C11 = C.load_010(), C.load_011()
BARS, SEED = META["bars"], META["seed"]
BOOT = BARS["bootstrap"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["costs"]["tax_rate"]
INITIAL = 10_000.0
TICKERS = list(META["datasets"]["tickers"])
LAST = str(META["datasets"]["last_session"])
FACTOR_END = "2026-09-30"
WIN = {k: [str(d) for d in META["windows"][k]] for k in ("live", "post_live", "long", "post_long", "long_2010")}
EPISODES = {k: [str(d) for d in v] for k, v in META["windows"]["episodes"].items() if k != "E7_on"}
SC = META["synthetic_carry"]
SEEDS = SC["seeds"]
LIVE_NAMES = (*C.ISOLATED, *C.SLICES)
GATE_LIVE = ("RSST100", "MIX50_50", "RSSY100", "F5", "F5_RSSY17")
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
CARRY_CLASSES = ("Equity_indices", "Fixed_income", "Currencies", "Commodities")
DAYS_LABEL = {"M": "monthly", "Y": "yearly"}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


# ---- the series --------------------------------------------------------------------------------------

def build(px: pd.DataFrame, mom: pd.Series) -> dict:
    """Study static-leverage/005's legs (GDE, small-cap value and momentum, real in the live window) on the sessions of SPYSIM, the two real funds and RSSTSIM on them."""
    spy = px["SPYSIM"].dropna().loc[C11.FROM:]
    spmo = px["SPMO"].dropna()
    fit = C10.fit(spy, spmo, mom, str((spmo.index[0] + pd.Timedelta(days=1)).date()), FACTOR_END)
    legs, filled = C11.on_sessions(C11.build_legs(px, mom, fit))
    on = lambda t: px[t].dropna().reindex(legs.index)  # noqa: E731
    return {"legs": legs, "filled": filled, "rsst": on("RSST"), "rssy": on("RSSY"), "rsstsim": on("RSSTSIM"), "spy": legs["SPY"], "cash": legs["CASH"], "fit": fit}


def live_levels(b: dict, a: str, z: str) -> pd.DataFrame:
    """The seven series of the live window, each rebased to 1 on the base day; every one must have a price on every session."""
    idx = b["legs"].loc[a:z].index
    df = pd.DataFrame({"RSST": b["rsst"], "RSSY": b["rssy"], "SPY": b["spy"], "CASH": b["cash"], "GDE": b["legs"]["GDE"], "MOM": b["legs"]["MOM"], "SCV": b["legs"]["SCV"]}).loc[idx]
    if df.isna().any().any():
        raise ValueError(f"missing prices in the live window {a}..{z}: {df.isna().sum()[df.isna().sum() > 0].to_dict()}")
    return df / df.iloc[0]


def curve(name: str, lv: pd.DataFrame, cost: float = COST, freq: str = "M", d1: bool = False) -> pd.Series:
    """The equity of a registered portfolio (10,000 at the base day); SPY is buy-and-hold."""
    if name == "SPY":
        return INITIAL * lv["SPY"]
    w = C.WEIGHTS[name]
    out = C.book([lv[k].to_numpy() for k in w], list(w.values()), lv.index, C.rebalance_dates(lv.index, freq, d1), cost, path=True)
    return pd.Series(out["equity"][:, 0], lv.index)


def cagr(eq: pd.Series) -> float:
    return float((eq.iloc[-1] / eq.iloc[0]) ** (365.25 / (eq.index[-1] - eq.index[0]).days) - 1)


def headline(eq: pd.Series, cash: pd.Series) -> dict:
    """CAGR, volatility, maximum drawdown, the Sharpe in excess of CASHX from daily returns times sqrt(252), the growth of 10,000 and the longest stretch under water."""
    r = eq.pct_change().dropna()
    ex = r - cash.reindex(eq.index).pct_change().reindex(r.index)
    return {"cagr": cagr(eq), "vol": float(r.std(ddof=1) * np.sqrt(C.TRADING_DAYS)), "max_drawdown": float((eq / eq.cummax() - 1).min()), "sharpe": C.sharpe_daily(ex), "end_value": float(eq.iloc[-1]),
            "underwater_years": C10.longest_underwater(eq)["years"], "recovery": C10.recovery_years(eq)}


def daily(lv: pd.DataFrame) -> pd.DataFrame:
    return lv.pct_change().iloc[1:]


# ---- Part A: the live window --------------------------------------------------------------------------

def portfolios_block(lv: pd.DataFrame, cost: float = COST, freq: str = "M", d1: bool = False, names=(*LIVE_NAMES, "SPY")) -> tuple[dict, pd.DataFrame]:
    eq = pd.DataFrame({n: curve(n, lv, cost, freq, d1) for n in names})
    return {"window": [str(lv.index[0].date()), str(lv.index[-1].date())], "n_sessions": int(len(lv)), "headline": {n: headline(eq[n], lv["CASH"]) for n in eq}}, eq


def legs_block(lv: pd.DataFrame) -> dict:
    r = daily(lv)
    trend, carry = C.leg(r["RSST"], r["SPY"]), C.leg(r["RSSY"], r["SPY"])
    wk = {k: C.weekly(lv[k]) for k in ("RSST", "RSSY", "SPY", "CASH")}
    tw, cw, ew = wk["RSST"] - wk["SPY"], wk["RSSY"] - wk["SPY"], wk["SPY"] - wk["CASH"]
    rc = C.rolling_corr(trend, carry, BARS["rolling_corr_sessions"])
    base, end = str(lv.index[0].date()), str(lv.index[-1].date())
    b_t, leg_t = C.beta_leg(wk["RSST"], wk["SPY"], wk["CASH"])
    b_c, leg_c = C.beta_leg(wk["RSSY"], wk["SPY"], wk["CASH"])
    grid = {f"{kt}/{kc}": float(((wk["RSST"] - kt * wk["SPY"]).corr(wk["RSSY"] - kc * wk["SPY"]))) for kt in (0.9, 1.0, 1.1) for kc in (0.9, 1.0, 1.1)}
    mar_apr = rc.loc["2026-03-01":"2026-04-30"]
    return {"trend": {"mean_x252": float(trend.mean() * C.TRADING_DAYS), "vol": float(trend.std(ddof=1) * np.sqrt(C.TRADING_DAYS)), "cumulative": C.compounded(trend, base, end)},
            "carry": {"mean_x252": float(carry.mean() * C.TRADING_DAYS), "vol": float(carry.std(ddof=1) * np.sqrt(C.TRADING_DAYS)), "cumulative": C.compounded(carry, base, end)},
            "corr_weekly": C.corr_ci(tw, cw, BOOT["block_mean_weekly"], BOOT["draws"], SEED, BOOT["ci"]),
            "corr_daily": C.corr_ci(trend, carry, BOOT["block_mean"], BOOT["draws"], SEED, BOOT["ci"]),
            "corr_monthly": {"corr": float(C.monthly_leg(trend).corr(C.monthly_leg(carry))), "n_months": int(len(C.monthly_leg(trend)))},
            "rolling": {"sessions": BARS["rolling_corr_sessions"], "min": float(rc.min()), "min_date": str(rc.idxmin().date()), "max": float(rc.max()), "max_date": str(rc.idxmax().date()),
                        "share_below_zero": float((rc < 0).mean()), "mean_mar_apr_2026": float(mar_apr.mean()), "latest": float(rc.iloc[-1]), "n": int(len(rc))},
            "beta_ols": {"RSST": b_t, "RSSY": b_c, "corr_weekly": float(leg_t.corr(leg_c))},
            "beta_grid": grid, "corr_carry_spy_weekly": float(cw.corr(ew)), "corr_trend_spy_weekly": float(tw.corr(ew)), "n_weeks": int(len(tw))}, {"trend": trend, "carry": carry, "tw": tw, "cw": cw}


def episodes_block(lv: pd.DataFrame, eq: pd.DataFrame, legs: dict) -> dict:
    r = daily(lv)
    trend, carry = C.leg(r["RSST"], r["SPY"]), C.leg(r["RSSY"], r["SPY"])
    found = C.drawdown_episodes(lv["SPY"], BARS["h4"]["drawdown_min"])
    spans = dict(EPISODES)
    for i, e in enumerate(found):
        spans[f"E{7 + i}"] = [str(e["peak"].date()), str(e["trough"].date())]
    out = {}
    for name, (a, z) in spans.items():
        sl = lambda s: s.loc[:z].iloc[-1] / s.loc[:a].iloc[-1] - 1  # noqa: E731
        win = lambda s: s.loc[(s.index >= pd.Timestamp(a)) & (s.index <= pd.Timestamp(z))]  # noqa: E731
        mdd = lambda s: float((win(s) / win(s).cummax() - 1).min())  # noqa: E731
        t, c = C.compounded(trend, a, z), C.compounded(carry, a, z)
        out[name] = {"window": [a, z], "spy": float(sl(lv["SPY"])), "RSST": float(sl(lv["RSST"])), "RSSY": float(sl(lv["RSSY"])), "MIX50_50": float(sl(eq["MIX50_50"])), "trend_leg": t, "carry_leg": c,
                     "saved_by": "trend" if t > c else "carry", "mdd": {n: mdd(lv[n] if n != "MIX50_50" else eq["MIX50_50"]) for n in ("RSST", "RSSY", "MIX50_50")},
                     "mix_shallower_than_both": bool(mdd(eq["MIX50_50"]) > max(mdd(lv["RSST"]), mdd(lv["RSSY"]))), "by_rule": name not in EPISODES}
    return out


def claims_block(lv: pd.DataFrame, eq: pd.DataFrame, legs: dict, ser: dict, eps: dict) -> dict:
    cl, w = META["claims"], META["windows"]
    a1a, a1z = (str(d) for d in w["claim_a1_window"])
    ret = lambda s, a, z: float(s.loc[:z].iloc[-1] / s.loc[:a].iloc[-1] - 1)  # noqa: E731
    a1 = {k: ret(lv[k], a1a, a1z) for k in ("RSST", "RSSY", "SPY")}
    cw = legs["corr_weekly"]
    rolling = legs["rolling"]["mean_mar_apr_2026"]
    by_rule = [k for k, v in eps.items() if v["by_rule"]]
    carry_eps = [eps[k]["carry_leg"] for k in ("E1", "E2", *by_rule)]
    a4 = _a4(lv)
    e6 = eps["E6"]["window"]
    e6c = C.corr_ci(ser["tw"].loc[e6[0]:e6[1]], ser["cw"].loc[e6[0]:e6[1]], BOOT["block_mean_weekly"], 200, SEED, BOOT["ci"])["corr"]
    z0, z1 = (str(d) for d in w["claim_a6_window"])
    wk_spy = C.weekly(lv["SPY"]).loc[z0:z1]
    b6 = {"carry": C.beta(ser["cw"].loc[z0:z1], wk_spy), "trend": C.beta(ser["tw"].loc[z0:z1], wk_spy)}
    best = "RSST" if headline(eq["RSST100"], lv["CASH"])["sharpe"] >= headline(eq["RSSY100"], lv["CASH"])["sharpe"] else "RSSY"
    exs = {n: eq[n].pct_change().dropna() - lv["CASH"].pct_change().reindex(eq.index[1:]) for n in ("MIX50_50", "RSST100", "RSSY100")}
    sd = C.sharpe_diff_ci(exs["MIX50_50"], exs[f"{best}100"], BOOT["block_mean"], BOOT["draws"], SEED, BOOT["ci"])
    carry_cum_2025 = C.compounded(ser["carry"], str(lv.index[0].date()), "2025-12-31")
    return {"A1": {"claim": cl["A1"]["claim"], "got": a1, "verdict": C.claim_a1(a1["RSST"], a1["RSSY"], 0.5706, 0.4848, BARS_TOL("leg_return"))},
            "A2": {"claim": cl["A2"]["claim"], "weekly_corr": cw["corr"], "ci": [cw["ci_low"], cw["ci_high"]], "rolling_mar_apr_2026": rolling, "verdict": C.claim_a2(cw["ci_low"], cw["ci_high"], rolling, 0.30, 0.50)},
            "A3": {"claim": cl["A3"]["claim"], "corr_carry_spy_weekly": legs["corr_carry_spy_weekly"], "carry_in_episodes": dict(zip(("E1", "E2", *by_rule), carry_eps)),
                   "positive": int(sum(x > 0 for x in carry_eps)), "of": len(carry_eps), "verdict": C.claim_a3(legs["corr_carry_spy_weekly"], carry_eps, 0.30)},
            "A4": {"claim": cl["A4"]["claim"], **a4, "verdict": C.claim_a4(a4["mdd"]["MIX50_50"], a4["mdd"]["RSST"], a4["mdd"]["RSSY"], a4["vol"]["MIX50_50"], (a4["vol"]["RSST"] + a4["vol"]["RSSY"]) / 2)},
            "A5": {"claim": cl["A5"]["claim"], "trend_leg": eps["E6"]["trend_leg"], "carry_leg": eps["E6"]["carry_leg"], "mix": eps["E6"]["MIX50_50"], "spy": eps["E6"]["spy"], "weekly_corr_e6": e6c,
                   "verdict": C.claim_a5(eps["E6"]["trend_leg"], eps["E6"]["carry_leg"], e6c, 0.30)},
            "A6": {"claim": cl["A6"]["claim"], "beta_weekly": b6, "e2_legs": {"trend": eps["E2"]["trend_leg"], "carry": eps["E2"]["carry_leg"]}, "verdict": C.claim_a6(b6["carry"], b6["trend"])},
            "A7": {"claim": cl["A7"]["claim"], "carry_leg_to_2025_end": carry_cum_2025, "verdict": C.claim_a7(carry_cum_2025)},
            "A8": {"claim": cl["A8"]["claim"], "better_fund": best, "sharpe_diff": sd, "verdict": C.claim_a8(sd["ci_low"], sd["ci_high"])}}


def BARS_TOL(key: str) -> float:
    return META["parity"]["tolerance"][key]


def _a4(lv: pd.DataFrame) -> dict:
    """Claim A4: the 50/50 restored at the last session of each calendar year (5 bps a side) over E5, against the two funds over the same sessions."""
    a, z = EPISODES["E5"]
    sub = lv.loc[a:z]
    sub = sub / sub.iloc[0]
    mix = curve("MIX50_50", sub, COST, "Y")
    stat = {"MIX50_50": mix, "RSST": INITIAL * sub["RSST"], "RSSY": INITIAL * sub["RSSY"]}
    return {"vol": {k: float(v.pct_change().std(ddof=1) * np.sqrt(C.TRADING_DAYS)) for k, v in stat.items()}, "mdd": {k: float((v / v.cummax() - 1).min()) for k, v in stat.items()}}


def boot_block(eq: pd.DataFrame, cash: pd.Series) -> dict:
    ex = lambda n: eq[n].pct_change().dropna() - cash.reindex(eq.index).pct_change().reindex(eq.index[1:])  # noqa: E731
    out = {}
    for a, c in (("MIX50_50", "RSST100"), ("MIX50_50", "RSSY100"), ("F5_RSSY17", "F5"), ("RSST100", "SPY"), ("MIX50_50", "SPY")):
        out[f"{a}>{c}"] = {"cagr": C.cagr_diff_ci(eq[a].pct_change().dropna(), eq[c].pct_change().dropna(), BOOT["block_mean"], BOOT["draws"], SEED, BOOT["ci"]),
                           "sharpe": C.sharpe_diff_ci(ex(a), ex(c), BOOT["block_mean"], BOOT["draws"], SEED, BOOT["ci"])}
    return out


def relative_block(eq: pd.DataFrame, names, years, warmup: int) -> dict:
    out = {}
    for n in names:
        out[n] = {}
        for h in years:
            try:
                out[n][str(h)] = telltale(windows(eq[n], eq["SPY"], h, warmup=warmup), h)
            except ValueError as e:
                out[n][str(h)] = {"error": str(e)}
    return out


def live_variants(lv: pd.DataFrame) -> dict:
    out = {}
    for label, kw in (("base", {}), ("no_cost", {"cost": 0.0}), ("cost_2x", {"cost": 2 * COST}), ("cost_3x", {"cost": 3 * COST}), ("d_plus_1", {"d1": True}), ("yearly", {"freq": "Y"})):
        blk, _ = portfolios_block(lv, **kw)
        h = blk["headline"]
        out[label] = {n: {k: h[n][k] for k in ("cagr", "sharpe", "max_drawdown", "vol")} for n in h} | {"h2_cagr_below": bool(h["MIX50_50"]["cagr"] < h["RSST100"]["cagr"])}
    return out


def live_pack(b: dict, a: str, z: str, full: bool) -> dict:
    """Everything of Part A on the window [a, z]: the portfolios, the legs, the episodes, the claims, the bootstraps and (with `full`) the lens and the variants."""
    lv = live_levels(b, a, z)
    blk, eq = portfolios_block(lv)
    legs, ser = legs_block(lv)
    eps = episodes_block(lv, eq, legs)
    out = {"portfolios": blk, "legs": legs, "episodes": eps, "claims": claims_block(lv, eq, legs, ser, eps)}
    if full:
        out["bootstrap"] = boot_block(eq, lv["CASH"])
        out["relative"] = relative_block(eq, ("RSST100", "MIX50_50", "RSSY100"), BARS["rolling_windows_years"], BARS["warmup"])
        out["variants"] = live_variants(lv)
        out["calendar"] = {n: {str(y): float(v) for y, v in C10.calendar_returns(eq[n]).items()} for n in ("SPY", "RSST100", "MIX50_50", "RSSY100")}
    return {"pack": out, "lv": lv, "eq": eq, "ser": ser}


# ---- Part B: the long window without RSSYSIM -------------------------------------------------------------

def lvl(r: np.ndarray) -> np.ndarray:
    """Price levels from daily returns that start the session after the base day (the base day is level 1)."""
    return C.levels_from(np.concatenate([np.zeros((1,) + r.shape[1:]), r]))


def long_inputs(b: dict, a: str, z: str) -> dict:
    idx = b["legs"].loc[a:z].index
    r = lambda s: s.loc[idx].pct_change().iloc[1:].to_numpy(float)  # noqa: E731
    inp = {"idx": idx, "r_spy": r(b["spy"]), "r_cash": r(b["cash"]), "r_rsst": r(b["rsstsim"])}
    if np.isnan(inp["r_rsst"]).any() or np.isnan(inp["r_spy"]).any() or np.isnan(inp["r_cash"]).any():
        raise ValueError(f"missing returns of SPYSIM, CASHX or RSSTSIM in {a}..{z}")
    inp["trend"], inp["exc"] = inp["r_rsst"] - inp["r_spy"], inp["r_spy"] - inp["r_cash"]
    for k in ("GDE", "MOM", "SCV"):
        s = b["legs"][k].loc[idx]
        inp[k] = (s / s.iloc[0]).to_numpy(float)
    return inp


def synth_fit(lv: pd.DataFrame, ser: dict) -> dict:
    """The betas (weekly least squares of the real carry leg on SPYSIM minus CASHX and the real trend leg), the demeaned daily residuals and the volatility the synthetic leg copies."""
    wk = {k: C.weekly(lv[k]) for k in ("SPY", "CASH")}
    fit = C.ols(ser["cw"], pd.DataFrame({"exc": wk["SPY"] - wk["CASH"], "trend": ser["tw"]}))
    r = daily(lv)
    resid = C.residuals(ser["carry"], pd.DataFrame({"exc": r["SPY"] - r["CASH"], "trend": ser["trend"]}), fit["coef"])
    return {"coef": fit["coef"], "r2": fit["r2"], "n_weeks": fit["n"], "resid": resid.to_numpy(float), "vol_daily": float(ser["carry"].std(ddof=1)), "resid_vol_annual": float(resid.std(ddof=1) * np.sqrt(C.TRADING_DAYS))}


def x_part(fit: dict, inp: dict, beta_t: float | None = None) -> np.ndarray:
    return fit["coef"]["exc"] * inp["exc"] + (fit["coef"]["trend"] if beta_t is None else beta_t) * inp["trend"]


def synth_corr(e0: np.ndarray, inp: dict) -> float:
    """Median over the seeds of the weekly correlation (sums of the daily legs by Friday week) of the synthetic carry leg with the trend leg."""
    week = pd.Series(inp["idx"][1:]).dt.to_period("W-FRI").to_numpy()
    start = np.r_[0, np.flatnonzero(week[1:] != week[:-1]) + 1]
    tw = np.add.reduceat(inp["trend"], start)
    cw = np.add.reduceat(e0, start, axis=0)
    tc, cc = tw - tw.mean(), cw - cw.mean(axis=0)
    return float(np.median((cc * tc[:, None]).sum(axis=0) / np.sqrt((cc**2).sum(axis=0) * (tc**2).sum())))


def stress_beta_t(fit: dict, inp: dict, target: float, seeds: int = 200) -> dict:
    """Raise beta_T by bisection until the median weekly correlation of the synthetic carry with the trend leg equals `target` (the upper end of H1's interval)."""
    f = lambda bt: synth_corr(C.synthetic_carry(x_part(fit, inp, bt), fit["resid"], fit["vol_daily"], seeds, 21, seed=SEED), inp) - target  # noqa: E731
    lo, hi = fit["coef"]["trend"], 2.0
    base = f(lo)
    if base >= 0:
        return {"beta_t": lo, "corr": base + target, "raised": False}
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return {"beta_t": (lo + hi) / 2, "corr": f((lo + hi) / 2) + target, "raised": True}


def _dist(x: np.ndarray) -> dict:
    return {"p5": float(np.quantile(x, 0.05)), "p50": float(np.median(x)), "p95": float(np.quantile(x, 0.95))}


def _delta(x: np.ndarray, base: np.ndarray) -> dict:
    d = x - base
    return {"median": float(np.median(d)), "p5": float(np.quantile(d, 0.05)), "p95": float(np.quantile(d, 0.95)), "p_pos": float((d > 0).mean())}


def mu_key(mu: float) -> str:
    return f"{mu:.4f}"


def grid_run(inp: dict, e0: np.ndarray, mus, h: float, *, iso=C.ISOLATED, slices=C.SLICES, cost: float = COST, iso_freq: str = "M", iso_d1: bool = False, tax: float = TAX, t0: float | None = None) -> dict:
    """For every premium in `mus`: the isolated portfolios (monthly, no tax, the CAGR of the equity) and the slices (yearly D+1 and tax, the CAGR of the liquidation value) on the
    synthetic carry leg, with the distributions over the seeds and the gains over 100% RSST and over F5 (paired by seed)."""
    idx, rf = inp["idx"], np.r_[0.0, inp["r_cash"]]
    span = (idx[-1] - idx[0]).days / 365.25
    rsst = lvl(inp["r_rsst"] - h / C.TRADING_DAYS)
    sched_i, sched_s = C.rebalance_dates(idx, iso_freq, iso_d1), C.rebalance_dates(idx, "Y", True)
    fixed = {"RSST": rsst, "GDE": inp["GDE"], "MOM": inp["MOM"], "SCV": inp["SCV"]}
    cg_eq = lambda o: (o["equity_final"] / INITIAL) ** (1 / span) - 1  # noqa: E731

    def run(name, extra, kind):
        w = C.WEIGHTS[name]
        lv = {**fixed, **extra}
        o = C.book([lv[k] for k in w], list(w.values()), idx, sched_i if kind == "iso" else sched_s, cost, tax_rate=0.0 if kind == "iso" else tax, rf=rf)
        return o, (cg_eq(o) if kind == "iso" else o["cagr"])

    solo, solo_cg = {}, {}
    if "RSST100" in iso:
        solo["RSST100"], solo_cg["RSST100"] = run("RSST100", {}, "iso")
    if slices:
        solo["F5"], solo_cg["F5"] = run("F5", {}, "slice")
    res = {}
    for i, mu in enumerate(mus):
        rssy = lvl(inp["r_spy"][:, None] + C.carry_at(e0, mu))
        cur = {"iso": {}, "iso_delta": {}, "slice": {}, "slice_delta": {}}
        for n in iso:
            o, c = (solo[n], solo_cg[n]) if n == "RSST100" else run(n, {"RSSY": rssy}, "iso")
            cur["iso"][n] = {"cagr": _dist(c), "vol_p50": float(np.median(o["vol"])), "sharpe_p50": float(np.median(o["sharpe"])), "mdd_p50": float(np.median(o["mdd"]))}
            if n != "RSST100":
                cur["iso_delta"][n] = _delta(c, solo_cg["RSST100"])
        for n in slices:
            o, c = (solo[n], solo_cg[n]) if n == "F5" else run(n, {"RSSY": rssy}, "slice")
            cur["slice"][n] = {"cagr": _dist(c), "tax_paid_p50": float(np.median(o["tax_paid"]))}
            if n != "F5":
                cur["slice_delta"][n] = _delta(c, solo_cg["F5"])
        res[mu_key(mu)] = cur
        if t0 is not None and i % 6 == 0:
            tick(f"  h={h} mu={mu:+.4f} ({i + 1}/{len(mus)})", t0)
    return res


def star(res: dict, grid, delta_key: str, name: str) -> dict:
    med = np.array([res[mu_key(m)][delta_key][name]["median"] for m in grid])
    p = np.array([res[mu_key(m)][delta_key][name]["p_pos"] for m in grid])
    return {"median_rule": C.crossing(np.asarray(grid), med, 0.0), "p95_rule": C.crossing(np.asarray(grid), p, BARS["p_threshold"])}


def curves_of(res: dict, grid, delta_key: str, name: str) -> dict:
    g = lambda k: [res[mu_key(m)][delta_key][name][k] for m in grid]  # noqa: E731
    return {"mu": [float(m) for m in grid], "p5": g("p5"), "median": g("median"), "p95": g("p95"), "p_pos": g("p_pos")}


def aqr_block() -> dict:
    """AQR's carry series (monthly, decimals), the premia by the registered convention and the two proxy candidates."""
    raw = {c: store.read("factor", f"AQR_{c}_Carry") / 100 for c in CARRY_CLASSES}
    allm = store.read("factor", "AQR_All_Macro_Carry") / 100
    per = lambda s: s.set_axis(s.index.to_period("M"))  # noqa: E731
    allm = per(allm)
    scaled = C.aqr_scale(allm)
    prem = {k: C.aqr_premium(scaled, str(v)) for k, v in META["aqr_premia"]["windows"].items()}
    classes = pd.DataFrame({c: per(s) for c, s in raw.items()})
    c1 = C.risk_parity_carry(classes, 36, 0.10)
    return {"premia": prem, "c0": scaled, "c1": c1, "classes": classes}


def proxy_block(aqr: dict, ser: dict) -> tuple[dict, dict]:
    real = C.monthly_leg(ser["carry"])
    a, z = (str(m) for m in META["windows"]["proxy_months"])
    real = real.loc[a:z]
    out, series = {}, {"real": real}
    for name in C.PROXIES:
        x = aqr["c0" if name == "C0" else "c1"].loc[a:z]
        net = x - C.FEE / 12
        j = pd.concat([net, real], axis=1, keys=["cand", "real"]).dropna()
        series[name] = net
        yr = lambda s, y: float((1 + s[s.index.year == y]).prod() - 1)  # noqa: E731
        out[name] = {"n_months": int(len(j)), "corr": float(j["cand"].corr(j["real"])), "gap_a_year": float(12 * (j["cand"].mean() - j["real"].mean())), "te_a_year": float((j["cand"] - j["real"]).std(ddof=1) * np.sqrt(12)),
                     "candidate_2025": yr(j["cand"], 2025), "real_2025": yr(j["real"], 2025), "candidate_janfeb_2026": float((1 + j["cand"].loc["2026-01":"2026-02"]).prod() - 1),
                     "real_janfeb_2026": float((1 + j["real"].loc["2026-01":"2026-02"]).prod() - 1), "same_sign_2025": bool(np.sign(yr(j["cand"], 2025)) == np.sign(yr(j["real"], 2025))),
                     "passes_corr_bar": bool(j["cand"].corr(j["real"]) >= BARS["h9"]["corr_min"])}
    out["real_leg"] = {"n_months": int(len(real)), "mean_a_year": float(12 * real.mean()), "first": str(real.index[0]), "last": str(real.index[-1])}
    return out, series


def long_block(b: dict, fit: dict, aqr: dict, h1_upper: float, t0: float) -> tuple[dict, dict]:
    grid = [float(m) for m in C.MU_GRID]
    prem = aqr["premia"]
    named = {"aqr_2016": prem["aqr_2016"], "zero": 0.0, "aqr_2000": prem["aqr_2000"], "aqr_1926": prem["aqr_1926"]}
    mus = sorted({*grid, *named.values()})
    inp = long_inputs(b, *WIN["long"])
    e0 = C.synthetic_carry(x_part(fit, inp), fit["resid"], fit["vol_daily"], SEEDS, 21, seed=SEED)
    out = {"window": [str(inp["idx"][0].date()), str(inp["idx"][-1].date())], "n_sessions": int(len(inp["idx"])), "premia": prem, "named": named,
           "synthetic": {"corr_weekly_median": synth_corr(e0, inp), "seeds": SEEDS, "vol_annual": float(e0.std(axis=0, ddof=1).mean() * np.sqrt(C.TRADING_DAYS)), "beta_S": fit["coef"]["exc"], "beta_T": fit["coef"]["trend"], "r2_weekly": fit["r2"]},
           "trend_leg": {"mean_x252": float(C.TRADING_DAYS * inp["trend"].mean()), "vol": float(inp["trend"].std(ddof=1) * np.sqrt(C.TRADING_DAYS))}, "by_haircut": {}}
    spy_lv = lvl(inp["r_spy"])
    spy_eq = pd.Series(INITIAL * spy_lv, inp["idx"])
    out["spy"] = headline(spy_eq, pd.Series(lvl(inp["r_cash"]), inp["idx"]))
    runs = {}
    for h in C.HAIRCUTS:
        res = grid_run(inp, e0, mus, h, t0=t0)
        runs[h] = res
        blk = {"trend_premium": C.trend_premium(inp["trend"], h), "closed_form_mu": C.closed_form_mu(inp["r_spy"], inp["trend"], e0, C.FEE, h),
               "iso": star(res, grid, "iso_delta", "MIX50_50"), "slice": star(res, grid, "slice_delta", "F5_RSSY17"),
               "curve_iso": curves_of(res, grid, "iso_delta", "MIX50_50"), "curve_slice": curves_of(res, grid, "slice_delta", "F5_RSSY17"),
               "iso_all": {n: star(res, grid, "iso_delta", n) for n in C.ISOLATED if n not in ("RSST100",)}, "slice_all": {n: star(res, grid, "slice_delta", n) for n in C.SLICES if n != "F5"},
               "named": {k: res[mu_key(m)] for k, m in named.items()}, "grid_iso_medians": {mu_key(m): {n: res[mu_key(m)]["iso"][n]["cagr"]["p50"] for n in res[mu_key(m)]["iso"]} for m in grid}}
        mu_i = blk["iso"]["median_rule"]["value"]
        blk["sharpe_break_even"] = None if mu_i is None else mu_i / out["synthetic"]["vol_annual"]
        out["by_haircut"][str(h)] = blk
    t = tick("long: main grid", t0)
    main = str(C.MAIN_HAIRCUT)
    dr = META["decision_rule"]
    named_res = out["by_haircut"][main]["named"]
    out["decision"] = {"c1_p": named_res["aqr_2000"]["slice_delta"]["F5_RSSY17"]["p_pos"], "c1_median_gain": named_res["aqr_2000"]["slice_delta"]["F5_RSSY17"]["median"],
                       "c2_gain": named_res["zero"]["slice_delta"]["F5_RSSY17"]["median"], "c3_upper": h1_upper, **C.decision(named_res["aqr_2000"]["slice_delta"]["F5_RSSY17"]["p_pos"], named_res["zero"]["slice_delta"]["F5_RSSY17"]["median"], h1_upper, BARS["h8"]["c1_p_min"], BARS["h8"]["c3_upper_max"]),
                       "haircut": dr["haircut"], "tax_rate": dr["tax_rate"]}
    # sensitivities (isolated, the two haircuts): normal noise, correlation stress, the 2010+ window
    sens = {}
    e_norm = C.synthetic_carry(x_part(fit, inp), fit["resid"], fit["vol_daily"], SEEDS, 21, seed=SEED, normal=True)
    stress = stress_beta_t(fit, inp, h1_upper)
    e_stress = C.synthetic_carry(x_part(fit, inp, stress["beta_t"]), fit["resid"], fit["vol_daily"], SEEDS, 21, seed=SEED)
    inp10 = long_inputs(b, *WIN["long_2010"])
    e_10 = C.synthetic_carry(x_part(fit, inp10), fit["resid"], fit["vol_daily"], SEEDS, 21, seed=SEED)
    for label, i_, e_ in (("normal_noise", inp, e_norm), ("correlation_stress", inp, e_stress), ("window_2010", inp10, e_10)):
        sens[label] = {}
        for h in C.HAIRCUTS:
            res = grid_run(i_, e_, grid, h, iso=("RSST100", "MIX50_50"), slices=())
            sens[label][str(h)] = star(res, grid, "iso_delta", "MIX50_50")["median_rule"]
        if label == "window_2010":
            sens[label]["trend_premium"] = {str(h): C.trend_premium(i_["trend"], h) for h in C.HAIRCUTS}
        if label == "correlation_stress":
            sens[label]["beta_t"], sens[label]["synthetic_corr"] = stress, synth_corr(e_stress, i_)
    out["sensitivities"] = sens
    t = tick("long: sensitivities", t0)
    # robustness of the main haircut: costs, D+1, yearly, the slice before tax
    rob = {}
    h = C.MAIN_HAIRCUT
    for label, kw in (("no_cost", {"cost": 0.0}), ("cost_2x", {"cost": 2 * COST}), ("cost_3x", {"cost": 3 * COST}), ("d_plus_1", {"iso_d1": True}), ("yearly", {"iso_freq": "Y"})):
        res = grid_run(inp, e0, grid, h, iso=("RSST100", "MIX50_50"), slices=(), **kw)
        rob[label] = star(res, grid, "iso_delta", "MIX50_50")["median_rule"]
    res = grid_run(inp, e0, grid, h, iso=(), slices=("F5", "F5_RSSY17"), tax=0.0)
    rob["slice_pre_tax"] = star(res, grid, "slice_delta", "F5_RSSY17")["median_rule"]
    out["robustness"] = rob
    t = tick("long: robustness", t0)
    # the post's own long window (parity)
    ip = long_inputs(b, *WIN["post_long"])
    ep = C.synthetic_carry(x_part(fit, ip), fit["resid"], fit["vol_daily"], SEEDS, 21, seed=SEED)
    par = {"window": [str(ip["idx"][0].date()), str(ip["idx"][-1].date())]}
    for hh in C.HAIRCUTS:
        res = grid_run(ip, ep, grid, hh, iso=("RSST100", "MIX50_50"), slices=("F5", "F5_RSSY17"))
        par[str(hh)] = {"iso": star(res, grid, "iso_delta", "MIX50_50"), "slice": star(res, grid, "slice_delta", "F5_RSSY17"), "closed_form_mu": C.closed_form_mu(ip["r_spy"], ip["trend"], ep, C.FEE, hh),
                        "trend_premium": C.trend_premium(ip["trend"], hh)}
    out["post_window"] = par
    tick("long: post window", t0)
    # the equity curves the gates and the figures use (RSST less the main haircut, F5 without the carry leg)
    return out, {"inp": inp, "e0": e0, "runs": runs}


# ---- gates ----------------------------------------------------------------------------------------------

def gate_one(base: pd.Series, rerun, mat: np.ndarray) -> dict:
    cfg = {k: META["validation"][k] for k in GATE_KEYS}
    g = run_gates(base, config=cfg, seed=SEED, rerun=rerun, pbo_returns=mat)
    return {"passes": g["passes"], "overall_pass": all(g["passes"].get(x, False) for x in REQUIRED), "detail": g["gates"]}


def gates_block(lv: pd.DataFrame, eq: pd.DataFrame, b: dict) -> dict:
    mat = np.column_stack([eq[n].pct_change().fillna(0.0).to_numpy() for n in LIVE_NAMES])
    out = {"live": {"pbo_configurations": list(LIVE_NAMES), "window": [str(lv.index[0].date()), str(lv.index[-1].date())]}, "long": {}}
    for n in GATE_LIVE:
        out["live"][n] = gate_one(eq[n], lambda m, n=n: curve(n, lv, COST * m), mat)
    inp = long_inputs(b, *WIN["long"])
    idx, h = inp["idx"], C.MAIN_HAIRCUT
    fixed = lambda hh: {"RSST": lvl(inp["r_rsst"] - hh / C.TRADING_DAYS), "GDE": inp["GDE"], "MOM": inp["MOM"], "SCV": inp["SCV"]}  # noqa: E731

    def eq_of(name, hh, cost, freq, d1):
        w = C.WEIGHTS[name]
        lv_ = fixed(hh)
        o = C.book([lv_[k] for k in w], list(w.values()), idx, C.rebalance_dates(idx, freq, d1), cost, path=True)
        return pd.Series(o["equity"][:, 0], idx)

    spy = pd.Series(INITIAL * lvl(inp["r_spy"]), idx)
    cfgs = {"SPY": spy, "RSST100_h0": eq_of("RSST100", 0.0, COST, "M", False), "RSST100_h2": eq_of("RSST100", h, COST, "M", False), "F5_h0": eq_of("F5", 0.0, COST, "Y", True), "F5_h2": eq_of("F5", h, COST, "Y", True)}
    mat_l = np.column_stack([v.pct_change().fillna(0.0).to_numpy() for v in cfgs.values()])
    out["long"]["pbo_configurations"] = list(cfgs)
    out["long"]["RSST100"] = gate_one(cfgs["RSST100_h2"], lambda m: eq_of("RSST100", h, COST * m, "M", False), mat_l)
    out["long"]["F5"] = gate_one(cfgs["F5_h2"], lambda m: eq_of("F5", h, COST * m, "Y", True), mat_l)
    return out


# ---- parity with post #3 --------------------------------------------------------------------------------

def parity_block(post_pack: dict, long_out: dict, h1: dict, aqr: dict, fit: dict) -> dict:
    p, tol = META["parity"]["post"], META["parity"]["tolerance"]
    hd = post_pack["pack"]["portfolios"]["headline"]
    legs, cl, ep = post_pack["pack"]["legs"], post_pack["pack"]["claims"], post_pack["pack"]["episodes"]
    cells = []

    def add(cell, post, got, key):
        cells.append({"cell": cell, "post": float(post), "got": None if got is None else float(got), "tolerance": tol[key], "label": "within" if got is not None and abs(got - post) <= tol[key] + 1e-12 else "outside"})

    for n in ("RSST100", "MIX50_50", "RSSY100", "SPY"):
        add(f"live CAGR {n}", p["live"]["cagr"][n], hd[n]["cagr"], "cagr")
    for n in ("MIX50_50", "RSST100"):
        add(f"live Sharpe {n}", p["live"]["sharpe"][n], hd[n]["sharpe"], "sharpe")
    for n, v in p["live"]["growth_of_10k"].items():
        add(f"live growth of $10k {n} (thousands)", v / 1000, hd[n]["end_value"] / 1000, "leg_return")
    cw = legs["corr_weekly"]
    add("weekly correlation of the legs", p["legs"]["corr_weekly"], cw["corr"], "corr")
    add("... interval low", p["legs"]["corr_weekly_ci90"][0], cw["ci_low"], "corr")
    add("... interval high", p["legs"]["corr_weekly_ci90"][1], cw["ci_high"], "corr")
    add("carry leg a year", p["legs"]["carry_a_year"], legs["carry"]["mean_x252"], "leg_return")
    add("trend leg a year", p["legs"]["trend_a_year"], legs["trend"]["mean_x252"], "leg_return")
    add("rolling 63 min", p["legs"]["rolling63_range"][0], legs["rolling"]["min"], "corr")
    add("rolling 63 max", p["legs"]["rolling63_range"][1], legs["rolling"]["max"], "corr")
    add("rolling 63 share below zero", p["legs"]["rolling63_share_below_zero"], legs["rolling"]["share_below_zero"], "corr")
    add("rolling 63 mean Mar-Apr 2026", p["legs"]["rolling63_mar_apr_2026_mean"], legs["rolling"]["mean_mar_apr_2026"], "corr")
    add("beta OLS RSST", p["legs"]["beta_ols"]["RSST"], legs["beta_ols"]["RSST"], "beta")
    add("beta OLS RSSY", p["legs"]["beta_ols"]["RSSY"], legs["beta_ols"]["RSSY"], "beta")
    add("weekly correlation with OLS betas", p["legs"]["corr_weekly_ols_beta"], legs["beta_ols"]["corr_weekly"], "corr")
    c = p["claims"]
    for k, v, n in zip(("RSST", "RSSY", "SPY"), c["A1"], ("A1 RSST", "A1 RSSY", "A1 SPY")):
        add(n, v, cl["A1"]["got"][k], "leg_return")
    add("A3 correlation carry with SPY", c["A3_corr_spy"], cl["A3"]["corr_carry_spy_weekly"], "corr")
    for n, v in zip(("MIX50_50", "RSST", "RSSY"), c["A4_mdd"]):
        add(f"A4 max drawdown {n}", v, cl["A4"]["mdd"][n], "max_drawdown")
    for n, v, g in zip(("trend", "carry", "mix", "spy"), c["A5"], (cl["A5"]["trend_leg"], cl["A5"]["carry_leg"], cl["A5"]["mix"], cl["A5"]["spy"])):
        add(f"A5 E6 {n}", v, g, "leg_return")
    add("A6 beta carry", c["A6_beta"][0], cl["A6"]["beta_weekly"]["carry"], "beta")
    add("A6 beta trend", c["A6_beta"][1], cl["A6"]["beta_weekly"]["trend"], "beta")
    add("A7 carry leg to 2025-12-31", c["A7"], cl["A7"]["carry_leg_to_2025_end"], "leg_return")
    for n, v, g in zip(("diff", "low", "high"), c["A8_dsharpe"], (cl["A8"]["sharpe_diff"]["diff"], cl["A8"]["sharpe_diff"]["ci_low"], cl["A8"]["sharpe_diff"]["ci_high"])):
        add(f"A8 Sharpe difference {n}", v, g, "sharpe")
    legacy = ("E1", "E2", "E2r", "E3", "E4", "E5", "E6", "E7", "E8", "E9")
    for k in legacy:
        e = ep.get(k)
        for n, v, g in zip(("trend", "carry"), p["episodes_leg_returns"][k], (None if e is None else e["trend_leg"], None if e is None else e["carry_leg"])):
            add(f"{k} {n} leg", v, g, "leg_return")
    f5 = post_pack["pack"]["portfolios"]["headline"]
    for i, n in enumerate(("F5", "F5_RSSY17")):
        add(f"{n} vol", p["f5_live"]["vol"][i], f5[n]["vol"], "vol")
        add(f"{n} max drawdown", p["f5_live"]["max_drawdown"][i], f5[n]["max_drawdown"], "max_drawdown")
        add(f"{n} CAGR", p["f5_live"]["cagr"][i], f5[n]["cagr"], "cagr")
        add(f"{n} Sharpe", p["f5_live"]["sharpe"][i], f5[n]["sharpe"], "sharpe")
    L = p["long"]
    add("beta_S", L["betas"]["beta_S"], fit["coef"]["exc"], "beta")
    add("beta_T", L["betas"]["beta_T"], fit["coef"]["trend"], "beta")
    add("carry leg volatility a year", L["vol"], legs["carry"]["vol"], "vol")
    pw = long_out["post_window"]
    for key, post in (("isolated_h2", ("0.02", "iso", "median_rule")), ("isolated_h0", ("0.0", "iso", "median_rule")), ("f5_h2", ("0.02", "slice", "median_rule")), ("f5_h0", ("0.0", "slice", "median_rule"))):
        h_, w_, r_ = post
        add(f"mu* {key} (median rule, post window)", L["mu_star"][key], pw[h_][w_][r_]["value"], "mu_star")
    for key, post in (("isolated_h2", ("0.02", "iso", "p95_rule")), ("isolated_h0", ("0.0", "iso", "p95_rule")), ("f5_h2", ("0.02", "slice", "p95_rule")), ("f5_h0", ("0.0", "slice", "p95_rule"))):
        h_, w_, r_ = post
        add(f"mu* {key} (P>=0.95, post window)", L["mu_star_p95"][key], pw[h_][w_][r_]["value"], "mu_star")
    add("closed form mu* h2", L["closed_form"]["h2"], pw["0.02"]["closed_form_mu"], "mu_star")
    add("closed form mu* h0", L["closed_form"]["h0"], pw["0.0"]["closed_form_mu"], "mu_star")
    add("trend premium before fee h2", L["trend_premium_net_h2"], pw["0.02"]["trend_premium"], "mu_star")
    add("trend premium before fee h0", L["trend_premium_net_h0"], pw["0.0"]["trend_premium"], "mu_star")
    for i, k in enumerate(("aqr_1926", "aqr_2000", "aqr_2016")):
        add(f"AQR premium {k}", L["aqr"][i], aqr["premia"][k], "mu_star")
    sd = long_out["sensitivities"]["window_2010"]["0.02"]["value"]
    add("mu* 2010+ h2", L["mu_star_2010_h2"], sd, "mu_star")
    r = p["rule"]
    d = long_out["decision"]
    add("rule c1 P", r["c1_p"], d["c1_p"], "corr")
    add("rule c1 median gain", r["c1_median_gain"], d["c1_median_gain"], "cagr")
    add("rule c2 gain", r["c2_gain"], d["c2_gain"], "cagr")
    add("rule c3 upper", r["c3_upper"], h1["ci_high"], "corr")
    within = sum(c["label"] == "within" for c in cells)
    return {"cells": cells, "n_cells": len(cells), "n_within": within, "not_reproducible": list(p["not_reproducible"]), "post_live_window": post_pack["pack"]["portfolios"]["window"], "post_long_window": pw["window"]}


# ---- trials and verdicts ----------------------------------------------------------------------------------

def n_trials() -> dict:
    n = len(C.CONFIGURATIONS)
    return {"total": n, "legacy": 11, "family": n + 11, "configurations": list(C.CONFIGURATIONS)}


def verdicts(s: dict) -> dict:
    """H1 to H9 recomputed from the summary and the bars of meta.yaml."""
    bar = BARS
    A = s["live"]
    hd, legs = A["portfolios"]["headline"], A["legs"]
    cw = legs["corr_weekly"]
    h1 = bool(bar["h1"]["point"][0] <= cw["corr"] <= bar["h1"]["point"][1] and cw["ci_high"] < bar["h1"]["ci_upper_max"])
    sd = A["bootstrap"]["MIX50_50>RSST100"]["sharpe"]
    h2 = bool(hd["MIX50_50"]["cagr"] < hd["RSST100"]["cagr"] and sd["ci_low"] <= 0 <= sd["ci_high"])
    h3 = bool(legs["carry"]["mean_x252"] < bar["h3"]["mean_times_252_below"])
    by_rule = [v for v in A["episodes"].values() if v["by_rule"]]
    h4 = bool(len(by_rule) > 0 and all(e["trend_leg"] < 0 for e in by_rule))
    L = s["long"]["by_haircut"][str(C.MAIN_HAIRCUT)]
    mu = L["iso"]["median_rule"]["value"]
    prem = s["long"]["premia"]
    h5 = bool(mu is not None and prem["aqr_2016"] < mu < prem["aqr_2000"])
    h6 = bool(mu is not None and L["trend_premium"] - mu >= bar["h6"]["gap_min"])
    h7 = all(s["long"]["by_haircut"][str(h)]["iso"]["median_rule"]["value"] is not None and abs(s["long"]["by_haircut"][str(h)]["closed_form_mu"] - s["long"]["by_haircut"][str(h)]["iso"]["median_rule"]["value"]) <= bar["h7"]["gap_max"]
             for h in bar["h7"]["haircuts"])
    d = s["long"]["decision"]
    h8 = bool(d["verdict"] == bar["h8"]["expected_verdict"] and d["c1"] == bar["h8"]["expected_c1"] and d["c2"] == bar["h8"]["expected_c2"] and d["c3"] == bar["h8"]["expected_c3"])
    h9 = bool(all(s["proxy"][c]["corr"] < bar["h9"]["corr_min"] for c in bar["h9"]["candidates"]))
    return {"H1": h1, "H2": h2, "H3": h3, "H4": h4, "H5": h5, "H6": h6, "H7": h7, "H8": h8, "H9": h9}


# ---- the run -------------------------------------------------------------------------------------------

def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.ndarray):
        return [_plain(v) for v in o.tolist()]
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, (pd.Timestamp, pd.Period)):
        return str(o.date()) if isinstance(o, pd.Timestamp) else str(o)
    return o


def data_block(px: pd.DataFrame, b: dict) -> dict:
    first = {t: str(px[t].dropna().index[0].date()) for t in TICKERS}
    return {"first_date": first, "last_date": {t: str(px[t].dropna().index[-1].date()) for t in TICKERS}, "last_session": str(b["spy"].index[-1].date()), "filled_sessions": b["filled"],
            "n_sessions": {"live": int(len(b["legs"].loc[WIN["live"][0]:WIN["live"][1]])), "long": int(len(b["legs"].loc[WIN["long"][0]:WIN["long"][1]]))},
            "aqr": {k: {"first": str(v["first"]), "last": str(v["last"])} for k, v in META["datasets"]["factors"].items()}}


def run(t0: float | None = None) -> tuple[dict, dict]:
    t0 = t0 or time.time()
    px = load_prices(TICKERS).loc[:LAST]
    mom = store.read("factor", "MOM") / 100
    b = build(px, mom)
    t = tick("legs", t0)
    main = live_pack(b, *WIN["live"], full=True)
    post = live_pack(b, *WIN["post_live"], full=False)
    t = tick("live", t0)
    fit = synth_fit(main["lv"], main["ser"])
    aqr = aqr_block()
    legs = main["pack"]["legs"]
    long_out, long_x = long_block(b, fit, aqr, legs["corr_weekly"]["ci_high"], t0)
    prox, prox_series = proxy_block(aqr, main["ser"])
    t = tick("long and proxy", t0)
    gates = gates_block(main["lv"], main["eq"], b)
    t = tick("gates", t0)
    out = {"data": data_block(px, b), "live": main["pack"], "synthetic_fit": {k: v for k, v in fit.items() if k != "resid"}, "long": long_out, "proxy": prox,
           "aqr_premia": aqr["premia"], "gates": gates}
    out["parity"] = parity_block(post, long_out, legs["corr_weekly"], aqr, fit)
    out = _plain(out)
    out["n_trials"], out["n_trials_family"], out["seed"] = n_trials(), trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]), SEED
    out["verdicts"] = verdicts(out)
    return out, {"b": b, "main": main, "prox": prox_series, "aqr": aqr, "long_x": long_x}


# ---- figures ----------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, x: dict) -> None:
    from oq_tools.report import charts
    eq, lv, ser = x["main"]["eq"], x["main"]["lv"], x["main"]["ser"]
    g = eq[["RSST100", "MIX50_50", "RSSY100", "SPY"]].rename(columns={"RSST100": "100% RSST", "MIX50_50": "50/50 RSST and RSSY", "RSSY100": "100% RSSY", "SPY": "S&P 500 (SPYSIM)"})
    _save(charts.line(g, title="Growth of $10,000 since RSSY's launch: RSST, RSSY, the 50/50 and the S&P 500", benchmark="S&P 500 (SPYSIM)", dashes=True, y_title="value ($)", x_title="date",
                      subtitle="2024-05-29 to 2026-11-27, real funds, monthly rebalancing, 5 bps a side, no tax"), "fig01-growth-live.png")
    cum = pd.DataFrame({"Trend leg (RSST minus S&P 500)": (1 + ser["trend"]).cumprod(), "Carry leg (RSSY minus S&P 500)": (1 + ser["carry"]).cumprod()})
    _save(charts.line(cum, title="The two overlays on their own: daily legs compounded since 2024-05-29", dashes=True, y_title="growth of 1", x_title="date",
                      subtitle="A leg is the fund's daily return minus the S&P 500's (beta 1), before any rebalancing"), "fig02-legs.png")
    rc = C.rolling_corr(ser["trend"], ser["carry"], BARS["rolling_corr_sessions"]).to_frame("63-session correlation of the two legs")
    f = charts.line(rc, title="Trend leg and carry leg: rolling correlation over 63 sessions", y_title="correlation", x_title="date",
                    subtitle=f"Weekly correlation over the whole window {s['live']['legs']['corr_weekly']['corr']:+.2f} (90% interval {s['live']['legs']['corr_weekly']['ci_low']:+.2f} to {s['live']['legs']['corr_weekly']['ci_high']:+.2f}); the dotted line is zero")
    f.add_hline(y=0, line_dash="dot")
    _save(f, "fig03-rolling-corr.png")
    eps = s["live"]["episodes"]
    ed = pd.DataFrame({"Trend leg": {k: 100 * v["trend_leg"] for k, v in eps.items()}, "Carry leg": {k: 100 * v["carry_leg"] for k, v in eps.items()}})
    f = charts.bar(ed, title="What each overlay added in the episodes, percent", value_format="{:+.1f}", y_title="leg return (%)",
                   subtitle="E1 yen unwind, E2 tariff fall, E2r recovery, E3 2025, E4 Q1 2026, E5 issuer's 12 months, E6 year before; E7+ S&P 500 drawdowns of 8%+")
    f.update_traces(marker_pattern_shape="/", selector=dict(name="Carry leg"))  # a second channel besides colour
    _save(f, "fig04-episodes.png")
    dd = g / g.cummax() - 1
    _save(charts.line(dd, title="Drawdown from the previous peak, daily, live window", percent=True, benchmark="S&P 500 (SPYSIM)", dashes=True, y_title="drawdown", x_title="date",
                      subtitle="Same portfolios as the growth chart"), "fig05-drawdowns.png")
    c = s["long"]["by_haircut"]
    cv = {}
    for h, lab in (("0.02", "RSST 2 points below its simulation"), ("0.0", "RSST as simulated")):
        d = c[h]["curve_iso"]
        cv[f"median gain, {lab}"] = pd.Series(d["median"], d["mu"])
        cv[f"5th percentile, {lab}"] = pd.Series(d["p5"], d["mu"])
        cv[f"95th percentile, {lab}"] = pd.Series(d["p95"], d["mu"])
    f = charts.line(pd.DataFrame(cv), title="CAGR gain of the 50/50 over 100% RSST by carry premium, 2000 to 2026 (1,000 synthetic carry paths)", percent=True, dashes=True,
                    y_title="gain in CAGR", x_title="average carry premium a year, before the 0.99% fee",
                    subtitle="Above zero the 50/50 wins; the break-even is where the median line crosses zero. Isolated portfolios, monthly rebalancing, 5 bps a side, no tax")
    f.add_hline(y=0, line_dash="dot")
    f.update_traces(mode="lines+markers", marker=dict(symbol="circle", size=5), selector=lambda tr: "as simulated" in tr.name)  # markers separate the two haircuts besides the dash
    _save(f, "fig06-break-even.png")
    cumul = pd.DataFrame({"Real carry leg": (1 + x["prox"]["real"]).cumprod()})
    for n in C.PROXIES:
        cumul[f"{n} less the fee"] = (1 + x["prox"][n]).cumprod()
    cumul.index = cumul.index.to_timestamp("M")
    _save(charts.line(cumul, title="AQR's carry series against the real carry leg, monthly, since mid-2024", dashes=True, y_title="growth of 1", x_title="month",
                      subtitle=f"C0 monthly correlation {s['proxy']['C0']['corr']:+.2f}, C1 {s['proxy']['C1']['corr']:+.2f}; the bar was 0.70 (21 months, AQR ends in February 2026)"), "fig07-proxy.png")


# ---- tables ----------------------------------------------------------------------------------------------

def _p(x, d=1):
    return None if x is None else f"{100 * x:.{d}f}%"


def _n(x, d=2):
    return None if x is None else f"{x:.{d}f}"


def _tab(rows):
    return markdown_table(rows, list(rows[0]))


def data_table(s):
    d = s["data"]
    return _tab([{"Series": t, "First date": d["first_date"][t], "Last date": d["last_date"][t]} for t in d["first_date"]])


def live_table(s):
    h = s["live"]["portfolios"]["headline"]
    return _tab([{"Portfolio": n, "CAGR": _p(v["cagr"], 2), "Vol": _p(v["vol"]), "Sharpe": _n(v["sharpe"]), "Max DD": _p(v["max_drawdown"]), "Years under water": _n(v["underwater_years"]), "$10,000 became": f"{v['end_value']:,.0f}"} for n, v in h.items()])


def boot_table(s):
    return _tab([{"Pair": k, "CAGR gap (pp)": f"{100 * v['cagr']['diff']:+.2f}", "90% interval (pp)": f"{100 * v['cagr']['ci_low']:+.1f} to {100 * v['cagr']['ci_high']:+.1f}", "P(gap > 0)": _n(v["cagr"]["p_better"]),
                  "Sharpe gap": f"{v['sharpe']['diff']:+.2f}", "Sharpe 90% interval": f"{v['sharpe']['ci_low']:+.2f} to {v['sharpe']['ci_high']:+.2f}"} for k, v in s["live"]["bootstrap"].items()])


def legs_table(s):
    L = s["live"]["legs"]
    return _tab([{"Measure": "Trend leg: mean a year / volatility / compounded", "Value": f"{_p(L['trend']['mean_x252'])} / {_p(L['trend']['vol'])} / {_p(L['trend']['cumulative'])}"},
                 {"Measure": "Carry leg: mean a year / volatility / compounded", "Value": f"{_p(L['carry']['mean_x252'])} / {_p(L['carry']['vol'])} / {_p(L['carry']['cumulative'])}"},
                 {"Measure": "Correlation, weekly (90% interval)", "Value": f"{L['corr_weekly']['corr']:+.2f} ({L['corr_weekly']['ci_low']:+.2f} to {L['corr_weekly']['ci_high']:+.2f}), {L['n_weeks']} weeks"},
                 {"Measure": "Correlation, daily (90% interval)", "Value": f"{L['corr_daily']['corr']:+.2f} ({L['corr_daily']['ci_low']:+.2f} to {L['corr_daily']['ci_high']:+.2f})"},
                 {"Measure": "Correlation, monthly", "Value": f"{L['corr_monthly']['corr']:+.2f} ({L['corr_monthly']['n_months']} months)"},
                 {"Measure": "Rolling 63-session correlation: min / max / share below zero / March-April 2026 mean / latest",
                  "Value": f"{L['rolling']['min']:+.2f} ({L['rolling']['min_date']}) / {L['rolling']['max']:+.2f} ({L['rolling']['max_date']}) / {_p(L['rolling']['share_below_zero'], 0)} / {L['rolling']['mean_mar_apr_2026']:+.2f} / {L['rolling']['latest']:+.2f}"},
                 {"Measure": "Beta to the S&P 500 by least squares: RSST / RSSY; weekly correlation of the legs with those betas", "Value": f"{L['beta_ols']['RSST']:.2f} / {L['beta_ols']['RSSY']:.2f}; {L['beta_ols']['corr_weekly']:+.2f}"},
                 {"Measure": "Weekly correlation of each leg with the S&P 500 (trend / carry)", "Value": f"{L['corr_trend_spy_weekly']:+.2f} / {L['corr_carry_spy_weekly']:+.2f}"}])


def beta_grid_table(s):
    g = s["live"]["legs"]["beta_grid"]
    return _tab([{"Trend leg subtracts": f"{kt}x SPY", **{f"Carry leg {kc}x": f"{g[f'{kt}/{kc}']:+.2f}" for kc in ("0.9", "1.0", "1.1")}} for kt in ("0.9", "1.0", "1.1")])


def episodes_table(s):
    return _tab([{"Episode": k, "Window": f"{v['window'][0]} to {v['window'][1]}", "S&P 500": _p(v["spy"]), "RSST": _p(v["RSST"]), "RSSY": _p(v["RSSY"]), "50/50": _p(v["MIX50_50"]),
                  "Trend leg": _p(v["trend_leg"]), "Carry leg": _p(v["carry_leg"]), "Better leg": v["saved_by"], "50/50 drawdown shallower than both": "yes" if v["mix_shallower_than_both"] else "no"} for k, v in s["live"]["episodes"].items()])


def claims_table(s):
    c = s["live"]["claims"]
    data = {"A1": f"RSST {_p(c['A1']['got']['RSST'])}, RSSY {_p(c['A1']['got']['RSSY'])}, S&P 500 {_p(c['A1']['got']['SPY'])}",
            "A2": f"weekly {c['A2']['weekly_corr']:+.2f} ({c['A2']['ci'][0]:+.2f} to {c['A2']['ci'][1]:+.2f}); rolling March-April 2026 mean {c['A2']['rolling_mar_apr_2026']:+.2f}",
            "A3": f"correlation with the S&P 500 {c['A3']['corr_carry_spy_weekly']:+.2f}; carry leg positive in {c['A3']['positive']} of {c['A3']['of']} episodes",
            "A4": f"max drawdown 50/50 {_p(c['A4']['mdd']['MIX50_50'])}, RSST {_p(c['A4']['mdd']['RSST'])}, RSSY {_p(c['A4']['mdd']['RSSY'])}; vol {_p(c['A4']['vol']['MIX50_50'])}, {_p(c['A4']['vol']['RSST'])}, {_p(c['A4']['vol']['RSSY'])}",
            "A5": f"E6 legs: trend {_p(c['A5']['trend_leg'])}, carry {_p(c['A5']['carry_leg'])}; 50/50 {_p(c['A5']['mix'])} against the S&P 500 {_p(c['A5']['spy'])}; weekly correlation {c['A5']['weekly_corr_e6']:+.2f}",
            "A6": f"weekly beta: carry {c['A6']['beta_weekly']['carry']:+.2f}, trend {c['A6']['beta_weekly']['trend']:+.2f}",
            "A7": f"carry leg to 2025-12-31 {_p(c['A7']['carry_leg_to_2025_end'])}",
            "A8": f"Sharpe gap of the 50/50 against {c['A8']['better_fund']} {c['A8']['sharpe_diff']['diff']:+.2f} (90% {c['A8']['sharpe_diff']['ci_low']:+.2f} to {c['A8']['sharpe_diff']['ci_high']:+.2f})"}
    return _tab([{"Claim": k, "What the issuer says": v["claim"], "Data": data[k], "Verdict": "confirmed" if v["verdict"] else "not confirmed"} for k, v in c.items()])


def live_variants_table(s):
    return _tab([{"Variant": k, **{f"{n} CAGR": _p(v[n]["cagr"]) for n in ("RSST100", "MIX50_50", "RSSY100", "F5", "F5_RSSY17")}, "50/50 CAGR below RSST": "yes" if v["h2_cagr_below"] else "no"} for k, v in s["live"]["variants"].items()])


def f5_table(s):
    h = s["live"]["portfolios"]["headline"]
    return _tab([{"Slice": n, "RSST / RSSY in the slot": f"{100 * C.WEIGHTS[n].get('RSST', 0):g} / {100 * C.WEIGHTS[n].get('RSSY', 0):g}", "CAGR": _p(h[n]["cagr"], 2), "Vol": _p(h[n]["vol"]), "Sharpe": _n(h[n]["sharpe"]), "Max DD": _p(h[n]["max_drawdown"])} for n in C.SLICES])


def calendar_table(s):
    cal = s["live"]["calendar"]
    return _tab([{"Year": y, **{n: _p(cal[n][y]) for n in cal}} for y in sorted(cal["SPY"], key=int)])


def telltale_table(s):
    rows = []
    for n, v in s["live"]["relative"].items():
        for h, t in v.items():
            rows.append({"Fund": n, "Years": h, "Windows": t.get("n_windows"), "Share > 1": _n(t.get("p_gt1")), "P10 ratio": _n(t.get("p10")), "Median ratio": _n(t.get("median")), "Worst": _n(t.get("worst")), "Note": t.get("error")})
    return _tab(rows)


def mu_table(s):
    rows = []
    for h, lab in (("0.02", "RSST 2 points below its simulation (planning case)"), ("0.0", "RSST as simulated")):
        b = s["long"]["by_haircut"][h]
        f = lambda r: None if r["value"] is None else _p(r["value"], 2)  # noqa: E731
        rows.append({"RSST assumption": lab, "Isolated, median rule": f(b["iso"]["median_rule"]), "Isolated, P >= 0.95": f(b["iso"]["p95_rule"]), "F5 slice, median rule (tax)": f(b["slice"]["median_rule"]),
                     "F5 slice, P >= 0.95": f(b["slice"]["p95_rule"]), "Closed form": _p(b["closed_form_mu"], 2), "Trend premium before the fee": _p(b["trend_premium"], 2), "Break-even Sharpe": _n(b["sharpe_break_even"])})
    return _tab(rows)


def scenarios_table(s):
    L = s["long"]
    rows = []
    for k, m in L["named"].items():
        r = L["by_haircut"][str(C.MAIN_HAIRCUT)]["named"][k]["iso"]
        rows.append({"Premium scenario": f"{k} ({_p(m, 2)})", **{f"{n} CAGR (median)": _p(r[n]["cagr"]["p50"]) for n in ("RSST100", "MIX50_50", "RSSY100")},
                     "Sharpe RSST / 50-50 / RSSY": " / ".join(_n(r[n]["sharpe_p50"]) for n in ("RSST100", "MIX50_50", "RSSY100")), "Max DD RSST / 50-50 / RSSY": " / ".join(_p(r[n]["mdd_p50"]) for n in ("RSST100", "MIX50_50", "RSSY100"))})
    sp = L["spy"]
    rows.append({"Premium scenario": "S&P 500 over the same days", "RSST100 CAGR (median)": _p(sp["cagr"]), "MIX50_50 CAGR (median)": None, "RSSY100 CAGR (median)": None, "Sharpe RSST / 50-50 / RSSY": _n(sp["sharpe"]), "Max DD RSST / 50-50 / RSSY": _p(sp["max_drawdown"])})
    return _tab(rows)


def slice_scenarios_table(s):
    L = s["long"]["by_haircut"][str(C.MAIN_HAIRCUT)]["named"]
    rows = []
    for k, r in L.items():
        for n in ("F5_RSSY10", "F5_RSSY17", "F5_RSSY25", "F5_RSSY35"):
            d = r["slice_delta"][n]
            rows.append({"Scenario": k, "Slice": n, "F5 CAGR after tax (median)": _p(r["slice"]["F5"]["cagr"]["p50"], 2), "Slice CAGR": _p(r["slice"][n]["cagr"]["p50"], 2), "Gain (pp)": f"{100 * d['median']:+.2f}", "P(beats F5)": _n(d["p_pos"])})
    return _tab(rows)


def sens_table(s):
    rows = []
    for k, v in s["long"]["sensitivities"].items():
        rows.append({"Sensitivity": k, "mu* with RSST 2 points below": None if v["0.02"]["value"] is None else _p(v["0.02"]["value"], 2), "mu* with RSST as simulated": None if v["0.0"]["value"] is None else _p(v["0.0"]["value"], 2)})
    for k, v in s["long"]["robustness"].items():
        rows.append({"Sensitivity": f"{k} (RSST 2 points below)", "mu* with RSST 2 points below": None if v["value"] is None else _p(v["value"], 2), "mu* with RSST as simulated": None})
    return _tab(rows)


def decision_table(s):
    d = s["long"]["decision"]
    return _tab([{"Condition": "1. F5_RSSY17 beats F5 in at least 95% of paths at the AQR 2000+ premium", "Value": f"P = {d['c1_p']:.2f} (median gain {100 * d['c1_median_gain']:+.2f} pp)", "Holds": "yes" if d["c1"] else "no"},
                 {"Condition": "2. median gain at a zero premium is at least zero", "Value": f"{100 * d['c2_gain']:+.2f} pp", "Holds": "yes" if d["c2"] else "no"},
                 {"Condition": "3. the 90% interval of the weekly correlation of the legs stays below 0.50", "Value": f"upper end {d['c3_upper']:+.2f}", "Holds": "yes" if d["c3"] else "no"},
                 {"Condition": "Verdict", "Value": d["verdict"], "Holds": None}])


def proxy_table(s):
    P = s["proxy"]
    rows = [{"Candidate": n, "Months": P[n]["n_months"], "Monthly correlation": _n(P[n]["corr"]), "Gap in the mean (pp a year)": f"{100 * P[n]['gap_a_year']:+.1f}", "Tracking error": _p(P[n]["te_a_year"]),
             "2025: candidate / real": f"{_p(P[n]['candidate_2025'])} / {_p(P[n]['real_2025'])}", "Jan-Feb 2026: candidate / real": f"{_p(P[n]['candidate_janfeb_2026'])} / {_p(P[n]['real_janfeb_2026'])}", "Passes 0.70": "yes" if P[n]["passes_corr_bar"] else "no"} for n in C.PROXIES]
    prem = s["aqr_premia"]
    rows.append({"Candidate": "AQR premium (scaled to 10% vol) 1926+ / 2000+ / 2016-11+", "Months": None, "Monthly correlation": None, "Gap in the mean (pp a year)": None, "Tracking error": None,
                 "2025: candidate / real": f"{_p(prem['aqr_1926'], 2)} / {_p(prem['aqr_2000'], 2)} / {_p(prem['aqr_2016'], 2)}", "Jan-Feb 2026: candidate / real": None, "Passes 0.70": None})
    return _tab(rows)


def gates_table(s):
    rows = []
    for w in ("live", "long"):
        for n, g in s["gates"][w].items():
            if not isinstance(g, dict) or "detail" not in g:
                continue
            d = g["detail"]
            rows.append({"Window": w, "Series": n, "PBO": _n(d["pbo"].get("pbo"), 3), "DSR p (family n)": _n(d["dsr"]["p_value_family"], 3), "Walk-forward": f"{d['walk_forward'].get('positive_windows')}/{d['walk_forward'].get('n_windows')}",
                         "Passes": ", ".join(k for k, v in g["passes"].items() if v) or "none", "Required five pass": "yes" if g["overall_pass"] else "no"})
    return _tab(rows)


def parity_table(s):
    return _tab([{"Cell": c["cell"], "Post": f"{c['post']:.4f}", "Rebuilt": None if c["got"] is None else f"{c['got']:.4f}", "Tolerance": f"{c['tolerance']:g}", "Label": c["label"]} for c in s["parity"]["cells"]])


TABLES = (data_table, live_table, boot_table, legs_table, beta_grid_table, episodes_table, claims_table, live_variants_table, f5_table, calendar_table, telltale_table, mu_table, scenarios_table,
          slice_scenarios_table, sens_table, decision_table, proxy_table, gates_table, parity_table)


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
