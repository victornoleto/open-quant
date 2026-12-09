"""Study return-stacking/000: the return-stacked core. The funds (GDE, RSST, ZROZ, NTSX; RSST is RSSTSIM before its launch), the GDE/RSST dial,
the 5% weight simplex and its plateau, the post's own proxies for parity, and account margin on top of the embedded
leverage with margin calls. The rules of study static-leverage/002 (RSST stand-ins, expense-ratio rule) and of study static-leverage/000 (NTSX proxy,
splice, schedules) are imported from their files, not copied.

Everything takes the `load_prices` frame or plain series, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
ER = META["costs"]["er"]                      # % a year, registered before the run
GROSS = META["gross"]                         # embedded leverage of each fund
FUNDS = ("SPY", "NTSX", "GDE", "RSST", "ZROZ")
WEIGHTS = {"GH": {"GDE": 0.50, "RSST": 0.25, "ZROZ": 0.25},
           "BAL": {"GDE": 0.375, "RSST": 0.375, "ZROZ": 0.25},
           "MF": {"GDE": 0.25, "RSST": 0.50, "ZROZ": 0.25},
           "CORE": {"GDE": 0.35, "RSST": 0.40, "ZROZ": 0.25},
           "ARGMAX": {"GDE": 0.45, "RSST": 0.25, "ZROZ": 0.30},
           "NTSX4": {"RSST": 0.25, "NTSX": 0.25, "GDE": 0.25, "ZROZ": 0.25},
           "NO_ZROZ": {"GDE": 35 / 75, "RSST": 40 / 75},
           "EW": {"GDE": 1 / 3, "RSST": 1 / 3, "ZROZ": 1 / 3},
           "SPY": {"SPY": 1.0}}
NAMES = tuple(WEIGHTS)
DIAL = ("GH", "BAL", "MF")
START_DATES = [str(d) for d in META["bars"]["h4"]["start_dates"]]
RSST_VERSIONS = ("rsstsim", "post_formula", "kmlm", "rsstsim_er", "long")
# What the post's `GDE`/`RSST`/`NTSX` stand for, by component, in units of the fund (percent once multiplied by its weight).
COMPONENTS = {"RSST": {"SPYSIM": 1.0, "DBMFSIM?FB=KMLMSIM": 0.7, "KMLMSIM": 0.3, "CASHX?E=-2": -1.0},
              "GDE": {"GDESIM": 1.0}, "ZROZ": {"ZROZSIM": 1.0}, "NTSX": {"SPYSIM": 0.9, "IEFSIM": 0.6, "CASHX": -0.5}}
PARITY_44 = {"RSST40/GDE35/ZROZ25": {"RSST": 0.40, "GDE": 0.35, "ZROZ": 0.25},
             "RSST25/GDE45/ZROZ30": {"RSST": 0.25, "GDE": 0.45, "ZROZ": 0.30},
             "RSST25/NTSX25/GDE25/ZROZ25": {"RSST": 0.25, "NTSX": 0.25, "GDE": 0.25, "ZROZ": 0.25}}
PARITY_44_DIRECT = {"50/25/25": ({"SSOSIM": 50, "GLDSIM": 25, "ZROZSIM": 25}, "Monthly"),
                    "HFEA": ({"UPROSIM": 55, "TMFSIM": 45}, "Quarterly")}


@cache
def load_005():
    """The rules of study static-leverage/002 loaded from its file (its RSST stand-ins and expense-ratio rule), under another module name."""
    spec = importlib.util.spec_from_file_location("stacks_005", STUDIES / "static-leverage/002-beat-spy-static-stacks" / "src" / "stacks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def gross(weights: dict) -> float:
    """Embedded leverage of a portfolio: the weighted sum of its funds' gross exposure (SPY is 1)."""
    table = {**GROSS, "SPY": 1.0}
    return float(sum(w * table[f] for f, w in weights.items()))


def simplex(step: float = 0.05) -> list[dict]:
    """Every GDE / RSST / ZROZ weight in steps of `step` that sums to one (231 nodes at 5%)."""
    n = round(1 / step)
    return [{"GDE": i / n, "RSST": j / n, "ZROZ": (n - i - j) / n} for i in range(n + 1) for j in range(n + 1 - i)]


def plateau(sharpes: pd.Series, frac: float) -> pd.Series:
    """The nodes whose Sharpe is at least `frac` of the best one's (defined for a positive best)."""
    best = float(sharpes.max())
    if best <= 0:
        raise ValueError(f"the plateau is defined for a positive maximum Sharpe, got {best:.3f}")
    return sharpes >= frac * best


# ---- the expense-ratio rule and the fund series ----------------------------------------------------

def er_rules(px: pd.DataFrame) -> dict:
    """Study static-leverage/002's rule for the two funds of this study that have a simulated series before launch."""
    s5 = load_005()
    return {fund: s5.er_rule(px[fund].dropna(), px[sim].dropna(), ER[fund]) for fund, sim in (("GDE", "GDESIM"), ("ZROZ", "ZROZSIM"))}


def rsst_before(px: pd.DataFrame, kind: str = "rsstsim") -> pd.Series:
    """Daily returns of the series that stands for RSST before its launch (`RSST_VERSIONS`), from the first day all its legs
    exist (that day's own return is the missing base day, as in study static-leverage/002): `rsstsim` the store's series (it pays nothing
    extra), `post_formula` the post's SPY + 0.7 DBMF + 0.3 KMLM - cash less 2% a year, `kmlm` study static-leverage/002's proxy, `rsstsim_er`
    RSSTSIM less the fund's 0.99% (a stress) and `long` the 005 proxy until RSSTSIM starts and RSSTSIM after."""
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "DBMFSIM", "KMLMSIM", "CASHX", "RSSTSIM")}
    if kind == "rsstsim":
        return r["RSSTSIM"]
    if kind == "rsstsim_er":
        return r["RSSTSIM"] - ER["RSST"] / 100 / TRADING_DAYS
    if kind == "kmlm":
        return load_005().rsst_before(px, "kmlm")
    if kind == "long":
        early = load_005().rsst_before(px, "kmlm")
        rs = r["RSSTSIM"].dropna()
        return pd.concat([early.loc[early.index < rs.index[0]], rs])
    if kind == "post_formula":
        expr = r["SPYSIM"] + 0.7 * r["DBMFSIM"] + 0.3 * r["KMLMSIM"] - r["CASHX"] - 0.02 / TRADING_DAYS
        return expr.loc[max(r[c].index[0] for c in ("DBMFSIM", "KMLMSIM")):]
    raise ValueError(f"unknown RSST version {kind!r}: use one of {RSST_VERSIONS}")


def build_funds(px: pd.DataFrame, er_pre: dict, rsst: str = "rsstsim") -> pd.DataFrame:
    """The five fund series (columns `FUNDS`, levels) from the `load_prices` frame: each real fund from its launch, spliced by
    returns onto its simulated series less the expense ratio `er_pre[fund]` (% a year, 0 when absent) before the launch. NTSX
    is study static-leverage/000's proxy, RSST the real fund on `rsst_before(px, rsst)`, SPY is SPYSIM (no expense ratio)."""
    p3 = load_005().load_003()
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "IEFSIM", "CASHX", "GDESIM", "ZROZSIM")}
    spy = px["SPYSIM"].dropna()
    funds = {"SPY": spy / spy.iloc[0],
             "NTSX": p3.splice(px["NTSX"].dropna(), p3.ntsx_proxy(r["SPYSIM"], r["IEFSIM"], r["CASHX"])),
             "RSST": p3.splice(px["RSST"].dropna(), rsst_before(px, rsst))}
    for fund, sim in (("GDE", "GDESIM"), ("ZROZ", "ZROZSIM")):
        funds[fund] = p3.splice(px[fund].dropna(), p3.less_er(r[sim], er_pre.get(fund, 0.0) / 100))
    return pd.DataFrame(funds)[list(FUNDS)]


def post43_funds(px: pd.DataFrame) -> pd.DataFrame:
    """The proxies of the posts' own text as fund series (levels, 1 on the first day every leg exists; columns `FUNDS`):
    GDE = 0.9 SPY + 0.9 GLD - 0.8 cash less 0.45% a year, RSST = SPY + 0.7 DBMF + 0.3 KMLM - cash less 2% a year, NTSX = 0.9 SPY +
    0.6 IEF - 0.5 cash less 0.20% a year, ZROZ and SPY as the simulated series."""
    p3 = load_005().load_003()
    cols = ("SPYSIM", "GLDSIM", "IEFSIM", "CASHX", "DBMFSIM", "KMLMSIM", "ZROZSIM")
    r = pd.DataFrame({c: px[c].dropna().pct_change() for c in cols}).dropna()
    base = max(px[c].dropna().index[0] for c in cols)
    ret = pd.DataFrame({"SPY": r["SPYSIM"],
                        "NTSX": p3.ntsx_proxy(r["SPYSIM"], r["IEFSIM"], r["CASHX"]),
                        "GDE": 0.9 * r["SPYSIM"] + 0.9 * r["GLDSIM"] - 0.8 * r["CASHX"] - 0.0045 / TRADING_DAYS,
                        "RSST": r["SPYSIM"] + 0.7 * r["DBMFSIM"] + 0.3 * r["KMLMSIM"] - r["CASHX"] - 0.02 / TRADING_DAYS,
                        "ZROZ": r["ZROZSIM"]})[list(FUNDS)]
    return pd.concat([pd.DataFrame([np.ones(len(FUNDS))], [base], list(FUNDS)), (1 + ret).cumprod()])


# ---- account margin --------------------------------------------------------------------------------

def call_drop(L: float, maintenance: float) -> float:
    """The post's formula: the drop (a positive share) in the assets of a freshly reset account at leverage `L` that brings
    equity over assets down to `maintenance`, (1 - m L) / (L (1 - m)); 0 when the account opens already at or under the
    requirement, nan without a loan (L = 1)."""
    if L <= 1.0:
        return float("nan")
    return max(0.0, (1 - maintenance * L) / (L * (1 - maintenance)))


def margin_book(mix: pd.Series, fin: pd.Series, L: float, *, reset: str | None = "M", maintenance: float | None = None,
                liquidate: bool = True, cost: float = 0.0) -> dict:
    """An account at leverage `L` on the equity curve `mix` of an unlevered portfolio. Assets are `L` times equity and the loan is
    `L - 1` times; every session assets follow the mix and the loan grows at `fin` (daily financing rate). With `reset="M"` the
    leverage goes back to `L` at the close of the last session of each month and the traded value pays `cost` (the loan taken once
    and held when `reset` is None). With a `maintenance` ratio, the account is called on the first close where equity over
    assets is under it; with `liquidate` it then sells everything, keeps what is left and follows the mix at 1x to the end
    (equity under zero is a total loss: it stays at zero). Returns the equity curve, the call date (None), and the lowest
    equity over assets until the call, or to the end without one."""
    if L < 1.0:
        raise ValueError(f"leverage must be at least 1, got {L}")
    r = mix.pct_change().to_numpy()
    f = fin.reindex(mix.index).to_numpy()
    n = len(mix)
    month = mix.index.to_period("M")
    last_of_month = np.r_[month[1:] != month[:-1], True] if reset == "M" else np.zeros(n, bool)
    eq = np.empty(n)
    eq[0] = e = float(mix.iloc[0])
    a, d = L * e, (L - 1) * e
    call, low, done = None, np.inf, False
    for i in range(1, n):
        if done:                                            # liquidated: back at 1x on the mix
            eq[i] = eq[i - 1] * (1 + r[i])
            continue
        a, d = a * (1 + r[i]), d * (1 + f[i])
        e = a - d
        if e <= 0:                                          # wiped out
            eq[i:] = 0.0
            break
        low = min(low, e / a)
        if maintenance is not None and call is None and e / a < maintenance:
            call = mix.index[i]
            if liquidate:
                eq[i], done = e, True
                continue
        if last_of_month[i]:
            e -= cost * abs(L * e - a)
            a, d = L * e, (L - 1) * e
        eq[i] = e
    return {"equity": pd.Series(eq, mix.index), "call_date": call, "min_ratio": float(low) if np.isfinite(low) else None}


def worst_month_drop(mix: pd.Series) -> float:
    """The deepest fall of `mix` inside a calendar month from the close of the previous month's last session (from the first
    close for the first month): what a monthly-reset account is exposed to between resets."""
    month = mix.index.to_period("M")
    base = mix.groupby(month).last().shift(1)
    base = base.fillna(mix.iloc[0]).reindex(month).to_numpy()
    return float((mix.to_numpy() / base - 1).min())


# ---- parity ----------------------------------------------------------------------------------------

def parity_request_44(name: str) -> dict:
    """Request of `oq_tools.core.backtest.run` for one row of post 44's table (the reference site's): the allocation by component,
    monthly rebalancing (HFEA quarterly), no drag, the registered window. Components of the same ticker add up; `CASHX` and
    `CASHX?E=-2` are different keys (the second charges 2% a year over cash)."""
    if name in PARITY_44_DIRECT:
        alloc, freq = PARITY_44_DIRECT[name]
        alloc = dict(alloc)
    else:
        alloc, freq = {}, "Monthly"
        for fund, w in PARITY_44[name].items():
            for ticker, k in COMPONENTS[fund].items():
                alloc[ticker] = round(alloc.get(ticker, 0.0) + 100 * w * k, 6)
    post = META["parity"]["post_44"]
    req = load_005().load_003().parity_request("SPY", *(str(d) for d in post["window"]))
    req["backtests"][0].update(rebalance_freq=freq, allocation=alloc, drag=0)
    return req
