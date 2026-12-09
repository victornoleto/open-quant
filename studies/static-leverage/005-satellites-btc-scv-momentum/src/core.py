"""Study static-leverage/005: the rules of the satellites on the B4 stack. The legs (NTSX, GDE, RSST, ZROZ, small-cap value, momentum, bitcoin) are the real funds
spliced onto their stand-ins; the portfolios are target weights restored every month; the parity version translates the portfolios into the
components of post #56; the Monte Carlo is the legacy tail rule (a paired bootstrap of the legs with four pessimistic scenarios).

Everything takes plain series or frames, so the tests run on synthetic prices. The splices, the expense-ratio rule, the momentum proxy, the bitcoin
calendar and the paired bootstrap are the earlier studies' (static-leverage/000, static-leverage/002, return-stacking/001 and return-stacking/002), loaded from their files; nothing is copied.
"""

from __future__ import annotations

import importlib.util
import warnings
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core import sim
from oq_tools.validation.bootstrap import stationary_indices

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
ER = dict(META["costs"]["er"])                              # % a year, as registered
LEGS = ("NTSX", "GDE", "RSST", "ZROZ", "SCV", "MOM", "BTC")
FUND_OF = {"NTSX": "NTSX", "GDE": "GDE", "RSST": "RSST", "ZROZ": "ZROZ", "SCV": "AVUV", "MOM": "SPMO", "BTC": "IBIT", "SPY": None}   # the fund whose fee a leg pays
FROM = "1999-12-31"                                          # the first session of RSSTSIM: the legs are built from here on


def _weights(entry: dict) -> dict:
    return {k: v / 100 for k, v in entry.items() if v}


def grid(base: dict, b: float) -> dict:
    """The base portfolio scaled by 1 - b with bitcoin at `b` (pro rata)."""
    return dict(base) if not b else {**{k: v * (1 - b) for k, v in base.items()}, "BTC": b}


def _tag(b: float) -> str:
    return f"{100 * b:g}"


_S = META["strategies"]
BASE = _weights(_S["B4"])
BTC_GRID = tuple(_S["btc_grid"])
WEIGHTS = {"B4": BASE, **{f"B4_BTC{_tag(b)}": grid(BASE, b) for b in BTC_GRID},
           **{n: _weights(_S[n]) for n in ("SAT", "SAT_ZROZ", "FAC", "FAC_PRO", "FAC_ZROZ", "B4_SCV10", "B4_MOM10", "F5")},
           "SPY": {"SPY": 1.0}}
F5_GRID = {f"F5_BTC{_tag(b)}": grid(WEIGHTS["F5"], b) for b in BTC_GRID}
CONFIGURATIONS = (*WEIGHTS, *F5_GRID)                        # the registered trials


@cache
def _load(name: str, *parts: str):
    spec = importlib.util.spec_from_file_location(f"{name}_011", STUDIES.joinpath(*parts))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_010():
    """Study return-stacking/002's core: the momentum proxy, the fit, the paired CAGR bootstrap, the rolling gaps and the drawdown helpers."""
    return _load("core_010", "return-stacking/002-factor-etfs-momentum-and-quality", "src", "core.py")


def load_009():
    """Study return-stacking/001's core: bitcoin on the market's sessions and bitcoin without its drift."""
    return _load("core_009", "return-stacking/001-rssx-vs-gde", "src", "core.py")


def load_005():
    """Study static-leverage/002's stacks: the expense-ratio rule, the RSST stand-in and the parity components of B4."""
    return _load("stacks_005", "static-leverage/002-beat-spy-static-stacks", "src", "stacks.py")


def load_003():
    return load_005().load_003()


# ---- the legs ---------------------------------------------------------------------------------------

def er_rules(px: pd.DataFrame) -> dict:
    """Study static-leverage/002's rule for each leg that has a simulated series before launch: is the expense ratio deducted from the stand-in?"""
    s5 = load_005()
    return {fund: s5.er_rule(px[fund].dropna(), px[sim_].dropna(), ER[fund]) for fund, sim_ in (("GDE", "GDESIM"), ("ZROZ", "ZROZSIM"), ("AVUV", "VBRSIM"))}


def btc_fund(btc_usd: pd.Series, ibit: pd.Series, sessions: pd.DatetimeIndex, er: float) -> pd.Series:
    """Level series of the bitcoin leg: the real IBIT from its first session, before it BTC-USD on the market's sessions (the last price up to each session,
    so Monday's return holds the weekend) less the fund fee `er` (a fraction a year). Starts on bitcoin's first price."""
    p3 = load_003()
    price = load_009().align_btc(btc_usd, sessions).dropna()
    return p3.splice(ibit.dropna(), p3.less_er(price.pct_change(), er))


def mom_fund(spy: pd.Series, spmo: pd.Series, mom: pd.Series, fit: dict, er: float, alpha: bool = False) -> pd.Series:
    """Level series of the momentum leg: the real SPMO from its first session, before it study return-stacking/002's proxy SPY + beta x MOM less the fee (alpha 0), or with the
    fitted alpha and no fee (`alpha` True: the intercept is already net of the fee)."""
    return load_010().proxy_fund(spy, spmo, mom, fit["beta"], 0.0 if alpha else er, fit["alpha_day"] if alpha else 0.0)


def build_legs(px: pd.DataFrame, mom: pd.Series, fit: dict | None = None, *, rsst: str = "rsstsim", mom_alpha: bool = False, btc_fee: bool = True) -> pd.DataFrame:
    """The legs (columns LEGS, SPY and CASH; levels) on the sessions of SPYSIM from FROM, each rebased to 1 on its own first session (a leg that does not
    exist yet is NaN). Each real fund is spliced by returns onto its stand-in: NTSX study static-leverage/000's proxy, GDE, ZROZ and AVUV the simulated series less the
    expense ratio where study static-leverage/002's rule says so, RSST RSSTSIM (or `rsst` "kmlm": study static-leverage/002's stand-in), SPMO the proxy of study return-stacking/002, IBIT BTC-USD (`btc_fee`
    False drops the fee). SPY is SPYSIM, no fee."""
    p3, s5, c10 = load_003(), load_005(), load_010()
    spy = px["SPYSIM"].dropna().loc[FROM:]
    r = {c: px[c].dropna().pct_change().loc[FROM:] for c in ("SPYSIM", "IEFSIM", "CASHX", "GDESIM", "ZROZSIM", "VBRSIM")}
    er_pre = {f: x["deducted"] for f, x in er_rules(px).items()}
    if fit is None:
        spmo = px["SPMO"].dropna()
        fit = c10.fit(spy, spmo, mom, str((spmo.index[0] + pd.Timedelta(days=1)).date()), "2026-09-30")
    funds = {"NTSX": p3.splice(px["NTSX"].dropna(), p3.ntsx_proxy(r["SPYSIM"], r["IEFSIM"], r["CASHX"])),
             "GDE": p3.splice(px["GDE"].dropna(), p3.less_er(r["GDESIM"], er_pre["GDE"] / 100)),
             "RSST": s5.rsst_series(px, "kmlm") if rsst == "kmlm" else p3.splice(px["RSST"].dropna(), px["RSSTSIM"].dropna().pct_change().loc[FROM:]),
             "ZROZ": p3.splice(px["ZROZ"].dropna(), p3.less_er(r["ZROZSIM"], er_pre["ZROZ"] / 100)),
             "SCV": p3.splice(px["AVUV"].dropna(), p3.less_er(r["VBRSIM"], er_pre["AVUV"] / 100)),
             "MOM": mom_fund(spy, px["SPMO"].dropna(), mom, fit, ER["SPMO"] / 100, mom_alpha),
             "BTC": btc_fund(px["BTC-USD"].dropna(), px["IBIT"].dropna(), spy.index, ER["IBIT"] / 100 if btc_fee else 0.0),
             "SPY": spy / spy.iloc[0], "CASH": px["CASHX"].dropna().loc[FROM:]}
    return pd.DataFrame(funds).reindex(spy.index)


def on_sessions(levels: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """A fund that misses one session in the middle of its history (a vendor gap) carries the last close for that one day; the days are returned so the run can
    record them. Longer gaps stay missing. Upgrade: a second vendor for the funds with a gap."""
    filled = levels.ffill(limit=1, limit_area="inside")
    gaps = {c: [str(d.date()) for d in levels.index[levels[c].isna() & filled[c].notna()]] for c in levels}
    return filled, {c: g for c, g in gaps.items() if g}


# ---- portfolios ------------------------------------------------------------------------------------

def simulate_portfolio(weights: dict, levels: pd.DataFrame, cost: float, *, freq: str = "M", d1: bool = False, initial: float = 10_000.0) -> pd.Series:
    """Equity of one portfolio: the target weights restored at the close of the last session of each `freq` period ("M", "Y", "D"), one session later when `d1`,
    `cost` per side on the traded value. `levels` holds the legs of `weights` on their common sessions (no gaps)."""
    p3 = load_003()
    px = levels[list(weights)]
    w = pd.DataFrame(weights, px.index)
    schedule = p3.period_ends(px.index, freq)
    if d1:
        schedule = p3.next_session(px.index, schedule)
    return sim.simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, initial=initial).gross.equity


def sharpe_monthly(level: pd.Series, cash: pd.Series) -> float:
    """Sharpe in excess of CASHX from the returns between the last sessions of the calendar months (the first and the last month may be partial), times sqrt(12)."""
    last = level.groupby(level.index.to_period("M")).tail(1).index
    dates = last if level.index[0] in last else last.insert(0, level.index[0])
    lv, cs = level.loc[dates], cash.reindex(dates).ffill()
    ex = (lv.pct_change() - cs.pct_change()).dropna()
    return float(ex.mean() / ex.std(ddof=1) * np.sqrt(12))


# ---- parity with the post ---------------------------------------------------------------------------

_PARTS = {"NTSX": {"SPYSIM": 0.9, "IEFSIM": 0.6, "CASHX": -0.5}, "RSST": {"SPYSIM": 1.0, "KMLMSIM": 1.0, "CASHX": -1.0}, "GDE": {"GDESIM": 1.0}, "ZROZ": {"ZROZSIM": 1.0},
          "SCV": {"VBRSIM": 1.0}, "MOM": {"MOMP": 1.0}, "BTC": {"BTC": 1.0}, "SPY": {"SPYSIM": 1.0}}


def components(weights: dict) -> dict:
    """The portfolio in the post's own components, in percent of each series: NTSX = 90 SPYSIM + 60 IEFSIM - 50 CASHX, RSST = SPYSIM + KMLMSIM - CASHX, the
    others one series each (SCV is VBRSIM, MOM the proxy `MOMP`, BTC the bitcoin series)."""
    out: dict = {}
    for leg, w in weights.items():
        for part, k in _PARTS[leg].items():
            out[part] = out.get(part, 0.0) + 100 * w * k
    return {k: round(v, 8) for k, v in out.items()}


def drag(weights: dict) -> float:
    """The weighted expense ratios in % a year (the post's `drag`): B4 gives 0.385."""
    return round(sum(w * ER[FUND_OF[leg]] for leg, w in weights.items() if FUND_OF[leg]), 8)


def parity_request(weights: dict, start: str, end: str) -> dict:
    """Request of `oq_tools.core.backtest.run` for the post's allocation by component: monthly, no trade cost, no inflation, the weighted expense drag."""
    req = load_003().parity_request("SPY", start, end)
    req["backtests"][0].update(rebalance_freq="Monthly", allocation=components(weights), drag=drag(weights))
    return req


# ---- the role of bitcoin ----------------------------------------------------------------------------

def baur_lucey(r_btc: pd.Series, r_spy: pd.Series, quantiles=(0.10, 0.05, 0.01)) -> dict:
    """Baur and Lucey's regression: r_BTC = a + b r_SPY + sum_q c_q r_SPY 1[r_SPY <= the q-quantile of r_SPY], least squares with White (HC0) standard errors. The dummies
    are nested (the 1% tail lies inside the 5% and the 10% ones), so the slope on the worst 1% of days is b + c_10 + c_5 + c_1, with its own standard error."""
    d = pd.concat([r_btc, r_spy], axis=1, keys=["y", "x"]).dropna()
    x, y = d["x"].to_numpy(float), d["y"].to_numpy(float)
    cuts = {q: float(np.quantile(x, q)) for q in quantiles}
    X = np.column_stack([np.ones(len(x)), x, *[x * (x <= c) for c in cuts.values()]])
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    res = y - X @ coef
    xtx = np.linalg.inv(X.T @ X)
    cov = xtx @ (X.T * res**2) @ X @ xtx
    se = np.sqrt(np.diag(cov))
    names = ["a", "b", *[f"c{int(round(100 * q))}" for q in quantiles]]
    tail = {}
    for i, q in enumerate(quantiles):
        v = np.zeros(len(coef))
        v[1:3 + i] = 1.0
        tail[f"{int(round(100 * q))}%"] = {"beta": float(v @ coef), "se": float(np.sqrt(v @ cov @ v)), "t": float(v @ coef / np.sqrt(v @ cov @ v)), "cut": cuts[q]}
    return {"coef": dict(zip(names, map(float, coef))), "se": dict(zip(names, map(float, se))), "tail_beta": tail, "n": int(len(d)),
            "r2": float(1 - res.var() / y.var())}


def risk_share(cov: np.ndarray, w: np.ndarray, i: int) -> float:
    """Euler share of position `i` in the portfolio's variance: w_i (Sigma w)_i / (w' Sigma w). The shares sum to 1."""
    return float(w[i] * (cov @ w)[i] / (w @ cov @ w))


# ---- the Monte Carlo of the tail rule ---------------------------------------------------------------

def mc_paths(n: int, n_paths: int, horizon: int, block: float, rng: np.random.Generator) -> np.ndarray:
    """Session indices (n_paths x horizon) of a stationary bootstrap of a history of `n` sessions."""
    return np.stack([stationary_indices(n, horizon, block, rng) for _ in range(n_paths)])


def crash_overlay(R: np.ndarray, starts: np.ndarray, add_log: np.ndarray, length: int = 252) -> np.ndarray:
    """Paths R (paths x sessions x legs, simple returns) with `add_log` (a daily log return per leg) added on the `length` sessions that begin at `starts` (one
    start a path): the stretch's cumulative log return moves by `length` x add_log."""
    t = np.arange(R.shape[1])[None, :]
    inside = (t >= starts[:, None]) & (t < starts[:, None] + length)
    return (1 + R) * np.exp(inside[:, :, None] * add_log[None, None, :]) - 1


def death_overlay(R: np.ndarray, starts: np.ndarray, leg: int, rng: np.random.Generator, drop: float = 0.05, days: int = 63, vol: float = 0.30) -> np.ndarray:
    """Paths R with leg `leg` replaced from `starts` on: a steady fall to `drop` of its value in `days` sessions, then log returns Normal(0, vol / sqrt(252))."""
    out = R.copy()
    t = np.arange(R.shape[1])[None, :]
    since = t - starts[:, None]
    fall = np.expm1(np.log(drop) / days)
    noise = np.expm1(rng.normal(0.0, vol / np.sqrt(TRADING_DAYS), size=since.shape))
    out[:, :, leg] = np.where(since < 0, R[:, :, leg], np.where(since < days, fall, noise))
    return out


def cap_rule(stats: dict, weights, scenarios, p5_worse_max: float, p_mdd40_up_max: float) -> dict:
    """The legacy rule. `stats[scenario][b]` holds `p5_cagr` and `p_mdd40` (fractions); b = 0 is the portfolio without bitcoin on the same paths. A weight passes when,
    in every scenario, its fifth-percentile CAGR is no more than `p5_worse_max` below the b = 0 one and its chance of a drawdown deeper than 40% no more than
    `p_mdd40_up_max` above. The cap is the largest weight that passes (0 when none does)."""
    passes = {}
    for b in weights:
        if b == 0:
            continue
        passes[b] = all(stats[s][b]["p5_cagr"] >= stats[s][0.0]["p5_cagr"] - p5_worse_max - 1e-12 and stats[s][b]["p_mdd40"] <= stats[s][0.0]["p_mdd40"] + p_mdd40_up_max + 1e-12
                        for s in scenarios)
    return {"cap": max((b for b, ok in passes.items() if ok), default=0.0), "passes": passes}


def mc_portfolio(R: np.ndarray, w: np.ndarray, reb: int = 21) -> tuple[np.ndarray, np.ndarray]:
    """CAGR and maximum drawdown (fractions) of each path of R (paths x sessions x legs) for the weights `w` (over the legs), restored every `reb` sessions, no cost."""
    from oq_tools.retirement import montecarlo as mc

    v = mc.values(R, w, reb, 1.0)
    with warnings.catch_warnings():                  # the metrics we do not use divide by zero on flat paths
        warnings.simplefilter("ignore", RuntimeWarning)
        m = mc.metrics(v, np.zeros(R.shape[:2]))
    return m["cagr"] / 100, m["max_drawdown"] / 100


def tail_stats(cagr: np.ndarray, mdd: np.ndarray, base_cagr: np.ndarray | None = None) -> dict:
    """The percentiles of the CAGR and of the maximum drawdown over the paths, the chances of a drawdown deeper than 30, 40 and 50%, and, against the same
    paths without bitcoin (`base_cagr`), the median of the paired CAGR difference and the share of paths ahead."""
    q = lambda x, p: float(np.quantile(x, p))  # noqa: E731
    out = {"p5_cagr": q(cagr, 0.05), "p50_cagr": q(cagr, 0.5), "p95_cagr": q(cagr, 0.95), "p5_mdd": q(mdd, 0.05), "p50_mdd": q(mdd, 0.5), "p95_mdd": q(mdd, 0.95),
           "p_mdd30": float((mdd < -0.30).mean()), "p_mdd40": float((mdd < -0.40).mean()), "p_mdd50": float((mdd < -0.50).mean()), "n_paths": int(len(cagr))}
    if base_cagr is not None:
        out["median_diff"] = float(np.median(cagr - base_cagr))
        out["p_ahead"] = float((cagr > base_cagr).mean())
    return out
