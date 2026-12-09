"""Static stacks that beat SPY: the funds (real series spliced onto the simulated ones, with explicit expense ratios),
the RSST proxy, the dual criterion by entry date, the walk-forward check against static weights and the parity requests
of the two posts. The rules of study static-leverage/000 (NTSX proxy, splice, schedules) are imported, not copied.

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
NAMES = ("SPY", "B2", "T1", "B4", "L1", "50/25/25")
FUNDS = ("SPY", "NTSX", "GDE", "RSST", "KMLM", "ZROZ", "TLT", "TMF", "SSO", "GLD")
WEIGHTS = {"SPY": {"SPY": 1.0},
           "B2": {"NTSX": 0.30, "GDE": 0.30, "RSST": 0.30, "TMF": 0.10},
           "T1": {"NTSX": 0.20, "GDE": 0.35, "RSST": 0.25, "TMF": 0.20},
           "B4": {"NTSX": 0.25, "GDE": 0.25, "RSST": 0.25, "ZROZ": 0.25},
           "L1": {"NTSX": 0.40, "GDE": 0.25, "KMLM": 0.175, "TLT": 0.175},
           "50/25/25": {"SSO": 0.50, "GLD": 0.25, "ZROZ": 0.25}}
UNIVERSES = {"B4": ("NTSX", "GDE", "RSST", "ZROZ"), "B2": ("NTSX", "GDE", "RSST", "TMF"), "T1": ("NTSX", "GDE", "RSST", "TMF")}
SIM = {"GDE": "GDESIM", "KMLM": "KMLMSIM", "ZROZ": "ZROZSIM", "TLT": "TLTSIM", "TMF": "TMFSIM", "SSO": "SSOSIM",
       "GLD": "GLDSIM"}                       # the simulated series that stands for each fund before its launch
RSST_VERSIONS = ("kmlm", "dbmf70_kmlm30", "rsstsim")
TMF_57 = "TLTSIM?L=3&E=1.05"


@cache
def load_003():
    """The rules of study static-leverage/000 loaded from its file, so NTSX and the splice are exactly the ones it published."""
    spec = importlib.util.spec_from_file_location("ntsx_gde_003", STUDIES / "static-leverage/000-ntsx-gde-shootout" / "src" / "portfolios.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- the expense-ratio rule ------------------------------------------------------------------------

def er_rule(real: pd.Series, simulated: pd.Series, er: float) -> dict:
    """Does the part of a fund before its launch pay its expense ratio `er` (% a year)? Measured on the days both series
    exist: yes when the simulation is the fund itself (correlation above 0.9999 and CAGR gap below 0.01 points: the
    store already splices it, so before launch it is an index), or when its CAGR exceeds the fund's by at least half
    the expense ratio; otherwise it already carries the cost."""
    a = pd.concat([real.pct_change(), simulated.pct_change()], axis=1, keys=["real", "sim"], sort=False).dropna()
    days = (a.index[-1] - a.index[0]).days
    cagr = lambda x: float((1 + x).prod() ** (365.25 / days) - 1)  # noqa: E731
    gap = cagr(a["sim"]) - cagr(a["real"])
    corr = float(a["real"].corr(a["sim"]))
    identical = bool(corr > 0.9999 and abs(gap) < 1e-4)
    return {"overlap_from": a.index[0].strftime("%Y-%m-%d"), "n": int(len(a)), "corr": corr, "cagr_gap": gap,
            "identical": identical, "er": er, "deducted": er if identical or gap >= er / 100 / 2 else 0.0}


def er_rules(px: pd.DataFrame) -> dict:
    """The rule for each fund that has a simulated series (the data check of the registration)."""
    return {fund: er_rule(px[fund].dropna(), px[sim].dropna(), ER[fund]) for fund, sim in SIM.items()}


# ---- fund series -----------------------------------------------------------------------------------

def rsst_proxy(spy: pd.Series, kmlm: pd.Series, cash: pd.Series, er: float = ER["RSST"], dbmf: pd.Series | None = None) -> pd.Series:
    """Daily returns of the stand-in for RSST (100% equity and 100% managed futures on cash): SPY + KMLM - cash less the
    expense ratio (the second post's proxy); with `dbmf`, the sensitivity of the post: SPY + 0.7 DBMF + 0.3 KMLM - cash."""
    sleeve = kmlm if dbmf is None else 0.7 * dbmf + 0.3 * kmlm
    return spy + sleeve - cash - er / 100 / TRADING_DAYS


def rsst_before(px: pd.DataFrame, kind: str = "kmlm", er: float = ER["RSST"]) -> pd.Series:
    """Daily returns of the stand-in `kind` for RSST (`RSST_VERSIONS`), from the first day all its legs exist (that day's
    own return is the missing base day), over the whole history: the real fund is not spliced in. `er` (% a year) is the
    cost the proxy pays (not `rsstsim`, a series of the store)."""
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "KMLMSIM", "CASHX", "DBMFSIM", "RSSTSIM")}
    if kind == "rsstsim":
        return r["RSSTSIM"]
    if kind not in ("kmlm", "dbmf70_kmlm30"):
        raise ValueError(f"unknown RSST version {kind!r}: use one of {RSST_VERSIONS}")
    dbmf = r["DBMFSIM"] if kind == "dbmf70_kmlm30" else None
    legs = [r["KMLMSIM"]] + ([dbmf] if dbmf is not None else [])
    return rsst_proxy(r["SPYSIM"], r["KMLMSIM"], r["CASHX"], er=er, dbmf=dbmf).loc[max(s.index[0] for s in legs):]


def rsst_series(px: pd.DataFrame, kind: str = "kmlm", er: float = ER["RSST"]) -> pd.Series:
    """Level series of RSST: the real fund from 2023-09-06 on the stand-in `kind` before it."""
    return load_003().splice(px["RSST"].dropna(), rsst_before(px, kind, er))


def build_funds(px: pd.DataFrame, er_pre: dict, rsst: str = "kmlm", rsst_er: float = ER["RSST"]) -> pd.DataFrame:
    """The ten fund series (columns `FUNDS`, levels) from the `load_prices` frame: each real fund from its launch, spliced
    by returns onto its simulated series less the expense ratio `er_pre[fund]` (% a year, 0 when absent) before the
    launch. NTSX is study static-leverage/000's proxy; RSST is `rsst_series` (its stand-in pays `rsst_er`); SPY is SPYSIM, the benchmark itself (no expense ratio)."""
    p3 = load_003()
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "IEFSIM", "CASHX", *SIM.values())}
    spy = px["SPYSIM"].dropna()
    funds = {"SPY": spy / spy.iloc[0],
             "NTSX": p3.splice(px["NTSX"].dropna(), p3.ntsx_proxy(r["SPYSIM"], r["IEFSIM"], r["CASHX"])),
             "RSST": rsst_series(px, rsst, rsst_er)}
    for fund, sim in SIM.items():
        funds[fund] = p3.splice(px[fund].dropna(), p3.less_er(r[sim], er_pre.get(fund, 0.0) / 100))
    return pd.DataFrame(funds)[list(FUNDS)]


# ---- the dual criterion by entry date --------------------------------------------------------------

def _max_drawdown(level: np.ndarray) -> float:
    return float((level / np.maximum.accumulate(level) - 1).min())


def dual_gaps(a: pd.Series, b: pd.Series, years: int) -> pd.DataFrame:
    """For every entry session with a full window of `years · 252` sessions: the CAGR of `a` minus that of `b`, and the
    maximum drawdown of `a` minus that of `b` inside the window (positive: `a` has the shallower drawdown)."""
    w = years * TRADING_DAYS
    if len(a) - 1 < w:
        raise ValueError(f"{len(a)} sessions do not cover one window of {years} years ({w} sessions)")
    A, B = a.to_numpy(float), b.to_numpy(float)
    n = len(A) - w
    cagr = (A[w:] / A[:n]) ** (1 / years) - (B[w:] / B[:n]) ** (1 / years)
    dd = [_max_drawdown(A[i:i + w + 1]) - _max_drawdown(B[i:i + w + 1]) for i in range(n)]
    return pd.DataFrame({"cagr_gap": cagr, "drawdown_gap": dd}, a.index[:n])


def rolling_dual(a: pd.Series, b: pd.Series, years: int) -> dict:
    """Share of entry dates where `a` beats `b` on CAGR and on the window's maximum drawdown at once (strictly), and the
    shares of each criterion alone, of the first only, of the second only and of neither."""
    g = dual_gaps(a, b, years)
    c, d = g["cagr_gap"] > 0, g["drawdown_gap"] > 0
    return {"n": int(len(g)), "share": float((c & d).mean()), "share_cagr": float(c.mean()), "share_drawdown": float(d.mean()),
            "cagr_only": float((c & ~d).mean()), "drawdown_only": float((~c & d).mean()), "neither": float((~c & ~d).mean())}


# ---- walk-forward weights against the static ones --------------------------------------------------

def walk_forward_g8(px: pd.DataFrame, universe, static: dict, cfg: dict, seed: int = 0, decided: tuple | None = None) -> dict:
    """The second post's G8: the Sharpe-maximising weights of a rolling training window, reoptimised on a schedule, against
    the static weights `static` over the same out-of-sample dates. `px` holds the fund levels of `universe` and CASHX;
    `cfg` is the registered `walk_forward` block. Both paths come from `oq_tools.optimization.walk_forward.simulate`
    (monthly rebalancing, the same cost), the static one as its benchmark. Two portfolios of one universe differ only in
    the static weights: pass the first one's `decided` (windows, weights, solver info) to skip the optimisation."""
    from oq_tools.optimization import walk_forward as wf

    universe = list(universe)
    px = px[universe + ["CASHX"]].dropna()
    px.attrs["next_day"] = None
    body = {"tickers": universe, "objective": cfg["objective"], "window_mode": cfg.get("window_mode", "rolling"),
            "lookback_years": cfg["lookback_years"], "reopt_frequency": cfg["reopt_frequency"],
            "transaction_cost_bps": cfg["transaction_cost_bps"], "rebalance_freq": "Monthly", "seed": seed,
            "start_val": 10_000, "benchmark_weights": [static[f] * 100 for f in universe]}
    if decided is None:
        wins = wf.schedule(body, px)
        decided = (wins, *wf.decide(body, px, wins))
    wins, weights, info = decided
    sim = wf.simulate(body, px, wins, weights)
    idx = sim["index"]
    w = pd.DataFrame(np.array(weights), px.index[[x["impl"] for x in wins]], universe)
    target = pd.Series(static)[universe]
    return {"strategy": pd.Series(sim["strategy"]["v"], idx), "static": pd.Series(sim["benchmark"]["v"], idx), "weights": w,
            "n_reoptimizations": len(wins), "max_drift": float((w - target).abs().to_numpy().max()),
            "n_previous": sum(i["status"] == "previous" for i in info), "decided": (wins, weights, info)}


# ---- parity ----------------------------------------------------------------------------------------

def parity_request(name: str, version: str, freq: str | None = None) -> dict:
    """Request of `oq_tools.core.backtest.run` for the post's allocation by component, no cost, no inflation. `version`
    is "post_57" (monthly, the portfolio's drag) or "post_58" (yearly, no drag, TMF as the site's default `?L=3`, the mix
    on SSO); `freq` ("Yearly", "Monthly", "Daily") overrides the cadence (the table of the change in drawdown)."""
    alloc = dict(META["parity"]["post_57"][name])
    drag = alloc.pop("drag")
    post = META["parity"][version]
    if version == "post_58":
        drag = 0
        alloc = dict(post["mix_50_25_25"]) if name == "50/25/25" else {post["tmf"] if k == TMF_57 else k: v for k, v in alloc.items()}
    req = load_003().parity_request("SPY", *(str(d) for d in post["window"]))
    req["backtests"][0].update(rebalance_freq=freq or post["rebalance"], allocation=alloc, drag=drag)
    return req
