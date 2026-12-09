"""Study trend-sleeve/000: the Reddit rule as published (SPY against its SMA200, +4% to enter, -3% to leave, TQQQ on, QQQ or cash off), the author's
own 25-cell search, the V-DCA exit, the five periods of the post's table and the neighbourhood of the rule. Delay 1 is the base
(decide at the close, trade at the next); delay 0 is the author's own habit.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import grid as G

RULE = ("sma", 200, 0.04, 0.03, 1, "Daily")
PLAIN = ("sma", 200, 0.0, 0.0, 1, "Daily")
AUTHOR = [(e / 100, x / 100) for e in range(6) for x in range(2, 6)] + [(0.0, 0.0)]
OFF = {"U9": "QQQSIM", "U10": "CASHX", "VDCA": "CASHX"}


def vdca_weights(pos: np.ndarray, window: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    """Weights of TQQQ and QQQ on each day: on = all TQQQ; off = QQQ in min(1, m / 12) of the sleeve, m the month ends since the sale,
    the rest in T-bills."""
    pos = np.asarray(pos)
    key = window.year * 12 + window.month
    month_end = np.r_[np.diff(key) != 0, False].astype(np.int64)
    seen = np.r_[0, np.cumsum(month_end)]                          # month ends in [0, t)
    start = np.r_[True, pos[1:] != pos[:-1]]
    first = np.maximum.accumulate(np.where(start, np.arange(len(pos)), 0))
    m = seen[np.arange(len(pos))] - seen[first]
    return pos.astype(float), np.where(pos == 0, np.minimum(1.0, m / 12), 0.0)


def vdca_returns(setup: G.Setup, r_qqq: np.ndarray, pos: np.ndarray, cost: float = G.COST) -> np.ndarray:
    """Net daily returns of the V-DCA exit on a TQQQ / T-bills setup, `cost` per side on every purchase or sale."""
    w_on, w_q = vdca_weights(pos, setup.window)
    gross = w_on * setup.r_on + w_q * r_qqq + (1 - w_on - w_q) * setup.r_off
    nxt_on, nxt_q = np.r_[w_on[1:], w_on[-1]], np.r_[w_q[1:], w_q[-1]]
    r = (1 + gross) * (1 - cost * (np.abs(nxt_on - w_on) + np.abs(nxt_q - w_q))) - 1
    r[0] = 0.0
    if len(r) > 1 and w_on[1]:
        r[1] = (1 + r[1]) * (1 - cost) - 1
    return r


def stats(r: np.ndarray, pos: np.ndarray, rc: np.ndarray, window: pd.DatetimeIndex) -> dict:
    """CAGR, maximum drawdown, Sharpe (excess over T-bills), trades and final wealth of a daily net return series."""
    m = G.summarize(r, pos, rc, window)
    nav = np.cumprod(1 + r)
    return {"cagr": float(nav[-1] ** (1 / m["years"]) - 1), "mdd": float((nav / np.maximum.accumulate(nav) - 1).min()),
            "sharpe": m["S"], "trades": int(np.abs(np.diff(pos.astype(np.int8))).sum()), "final": float(nav[-1]), "years": m["years"]}


def run_rule(frame: pd.DataFrame, variant: str, start, end, delay: int, cell=RULE) -> tuple[dict, np.ndarray]:
    """The rule in one variant (U9: QQQ off, U10: T-bills off, VDCA) over [start, end]."""
    s = G.build_setup(frame, "SPYSIM", "TQQQSIM", OFF[variant], start, end)
    pos, r = G.cell_run(s, *cell, delay=delay)
    if variant == "VDCA":
        rq = np.nan_to_num(frame["QQQSIM"].pct_change().iloc[s.i0:s.i0 + s.T].to_numpy())
        r = vdca_returns(s, rq, pos)
    return stats(r, pos, s.rc, s.window), r


def buy_hold(frame: pd.DataFrame, col: str, start, end) -> dict:
    x = frame[col].loc[start:end].dropna()
    years = (x.index[-1] - x.index[0]).days / 365.25
    return {"cagr": float((x.iloc[-1] / x.iloc[0]) ** (1 / years) - 1), "mdd": float((x / x.cummax() - 1).min())}


def author_search(frame: pd.DataFrame, start, end, delay: int) -> dict:
    """The author's 25 cells, TQQQ / T-bills, ranked by final wealth: the winner, the rank of +4/-3, the top five."""
    final = {}
    for e, x in AUTHOR:
        final[f"{e * 100:g}/{x * 100:g}"] = run_rule(frame, "U10", start, end, delay, ("sma", 200, e, x, 1, "Daily"))[0]["final"]
    s = pd.Series(final).sort_values(ascending=False)
    return {"winner": s.index[0], "rank_4_3": int(s.index.get_loc("4/3")) + 1, "of": int(len(s)), "top5": s.head(5).round(2).to_dict(),
            "final_by_cell": {k: float(v) for k, v in final.items()}}


def neighbourhood(frame: pd.DataFrame, variant: str, start, end) -> dict:
    """CAGR of the 5 x 5 cells around +4/-3 (entry 3 to 5%, exit 2 to 4%, steps of 0.5)."""
    es, xs = [3.0, 3.5, 4.0, 4.5, 5.0], [2.0, 2.5, 3.0, 3.5, 4.0]
    return {f"+{e:g}": {f"-{x:g}": run_rule(frame, variant, start, end, 1, ("sma", 200, e / 100, x / 100, 1, "Daily"))[0]["cagr"] for x in xs} for e in es}
