"""Dynamic Withdrawal Optimizer: withdrawal and allocation policy by **dynamic programming (Bellman)** on a
time × wealth grid.


It is not a withdrawal engine like the SWR one: it does not reuse `withdrawal_policies` (fixed-rule policies per
session). What comes from the backtest is only the data: `backtest.ticker_series` (`?L=` modifier, CASHX for zero
leverage) and the INFLATION index.

- **Periods**: calendar period ends (month, quarter, year) over the common history; the base day is the last
  session before `start_date`. Only complete periods count: the base day's period (if `start_date` falls inside it)
  and the last one, if `end_date` falls inside it, are left out (`effective_start_date` = 1st period end after the
  end of the base day's period). The multiplier is `end_price / previous_end_price`; with `adjust_inflation` it is
  divided by the same quotient of the INFLATION index. Allocation held through the period, no rebalance: `Σ wᵢ·Mᵢ`.
- **State**: wealth ÷ `current_wealth`, on 231 nodes (0..2 by 0.01; up to 5 by 0.2; up to 10 by 0.5; up to 20 by
  2). Values off the grid are linearly interpolated (beyond the ends, the end value). The response shows the
  **midpoints** between neighbouring nodes (230 rows): values = mean of the two nodes; action = that of the nearest
  node (tie: the lower one, decided in float: `(upper − w) < (w − lower)`).
- **Action** = allocation × withdrawal (min/max or min/target/max). The withdrawal leaves at the start of the period:
  `c_t = yearly × (1+g)^(t/P) / P / current_wealth`, `t` = period index. `w − c ≤ floor` is a breach (the withdrawal
  does not count); so is `(w − c)·M ≤ floor`. A breach is absorbing: survival 0, future withdrawals 0 and final
  wealth = floor. A state with `w ≤ floor` is `floor` (no action).
- **Recursion** (backwards, `V[T]`: survives if `w > floor`, final wealth `max(w, floor)`): for each node and action,
  plain mean over the samples of `S` (survival), `R` (expected remaining withdrawals) and `W` (expected final
  wealth). Objectives: `SURVIVAL_TARGET_MAX_WITHDRAWALS` (largest `R` among actions with `S ≥ target`; if none, the
  one with the largest `S`), `…_SURVIVAL_PENALTY` (`R − penalty·(1−S)`, in fractions of the initial wealth) and
  `…_TERMINAL_WEALTH` (`R + weight·W`). Tie (difference < `TIE`): the lowest index.
- **Simulations**: the solved policy (or one fixed action over the whole horizon) applied to multiplier paths:
  rolling historical windows (deterministic), i.i.d. draws (forward) and contiguous blocks (block).

Forward and block paths are drawn by this module's own generator, deterministic per seed.
"""

from __future__ import annotations

import itertools
import math

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.core.tickers import native_start
from oq_tools.core.validate import checked

PERIODS = {"MONTHLY": 12, "QUARTERLY": 4, "ANNUAL": 1}
KEYS = {"MONTHLY": lambda d: d.to_period("M"), "QUARTERLY": lambda d: d.to_period("Q"), "ANNUAL": lambda d: d.year}
NODES = np.r_[np.arange(0, 201) / 100, np.arange(11, 26) / 5, np.arange(11, 21) / 2, np.arange(6, 11) * 2.0]
TIE = 1e-14  # objective difference below which two actions tie (floating-point noise)
WD_LABELS = {2: ("Minimum", "Maximum"), 3: ("Minimum", "Target", "Maximum")}
PERCENTILES = (("minimum", 0), ("p1", 1), ("p5", 5), ("p10", 10), ("p25", 25), ("median", 50), ("p75", 75),
               ("p90", 90), ("p95", 95), ("p99", 99), ("maximum", 100))
SCENARIOS = (("best", "Best", 100), ("p90", "90th", 90), ("p80", "80th", 80), ("p70", "70th", 70), ("p60", "60th", 60),
             ("p50", "Median", 50), ("p40", "40th", 40), ("p30", "30th", 30), ("p20", "20th", 20), ("p10", "10th", 10),
             ("worst", "Worst", 0))
SIMULATIONS = 10_000


def _pct(x: float) -> str:
    return f"{round(x * 100):g}%"


# --- mercado -------------------------------------------------------------------------------------------------------

def _tickers(body: dict) -> list[str]:
    """Assets of the mode (in request order)."""
    mode = body["optimization_mode"]
    if mode == "LEVERAGE_1_ASSET":
        return [body["base_ticker"]]
    if mode == "CHOICE_OF_ASSETS":
        return list(body["choice_tickers"])
    return [body[f"ticker_{i + 1}"] for i in range(int(mode.split("_")[1]))]


def allocations(body: dict) -> list[dict]:
    """Allocation actions, in order: increasing leverages, weights (ticker_1 increasing) or one asset at a time."""
    mode, out = body["optimization_mode"], []
    if mode == "LEVERAGE_1_ASSET":
        inc = body["leverage_increment"]
        lo, hi = round(body["min_leverage"] / inc), round(body["max_leverage"] / inc)
        for lev in (np.arange(lo, hi + 1) * inc).tolist():
            tick = "TBILL" if lev == 0 else body["base_ticker"] + ("" if lev == 1 else f"?L={lev:g}")
            out.append({"key": f"{lev:g}x", "label": "TBILL" if lev == 0 else f"{lev:g}x", "leverage": float(lev),
                        "ticker": tick, "color": float(lev), "series": "CASHX" if lev == 0 else tick, "weights": None})
    elif mode == "CHOICE_OF_ASSETS":
        for i, t in enumerate(body["choice_tickers"]):
            out.append({"key": f"choice_{i + 1}", "label": t, "ticker": t, "choice_index": i, "color": float(i),
                        "series": t, "weights": None})
    else:
        n, k = int(mode.split("_")[1]), round(1 / body["allocation_increment"])
        for comp in itertools.product(range(k + 1), repeat=n):
            if sum(comp) == k:
                w = [c / k for c in comp]
                out.append({"key": f"{round(w[0] * 100)}pct_ticker1", "label": "/".join(_pct(x) for x in w),
                            "color": w[0], "weights": w})
    return out


def withdrawals(body: dict) -> list[float]:
    return ([body["min_annual_withdrawal"], body["max_annual_withdrawal"]] if body["withdrawal_choice_count"] == 2
            else [body["min_annual_withdrawal"], body["target_annual_withdrawal"], body["max_annual_withdrawal"]])


def action_set(body: dict) -> list[dict]:
    """`action_set` of the response: allocation (outer) × withdrawal (inner)."""
    out = []
    wds, labels = withdrawals(body), WD_LABELS[body["withdrawal_choice_count"]]
    for ai, al in enumerate(allocations(body)):
        for wi, (wd, lab) in enumerate(zip(wds, labels)):
            w = al["weights"] or []
            out.append({
                "key": f"{al['key']}_{lab.lower()}", "action_index": len(out), "label": f"{al['label']} / {lab}",
                "color_value": al["color"], "leverage": al.get("leverage"), "ticker": al.get("ticker"),
                **{f"ticker_{i + 1}_weight": (w[i] if i < len(w) else None) for i in range(5)},
                "choice_ticker_index": al.get("choice_index"), "annual_withdrawal": float(wd),
                "withdrawal_label": lab, "allocation_action_index": ai, "withdrawal_action_index": wi})
    return out


def _period_ends(index: pd.DatetimeIndex, freq: str, end: pd.Timestamp) -> np.ndarray:
    """Position of the last session of each period whose end falls on or before `end` (complete periods)."""
    key = pd.Index(KEYS[freq](index))
    pos = np.nonzero(np.r_[key[1:] != key[:-1], False])[0]
    return pos[index[pos] <= end]


def market(body: dict) -> dict:
    """Period multipliers of each allocation action (`mult`, rows = allocations) and of the underlying assets
    (`under`, for `reference_paths`), the dates of the period ends (the first is the base day) and metadata."""
    names = _tickers(body)
    allocs = allocations(body)
    if allocs[0]["weights"]:
        series = set(names)
    else:
        series = {a["series"] for a in allocs} | ({body["base_ticker"]} if body["optimization_mode"] == "LEVERAGE_1_ASSET" else set())
    series = sorted(series)
    window = (body["start_date"], body["end_date"])
    cols = {t: bt.ticker_series(t, window) for t in series}
    if body["adjust_inflation"]:
        cols["INFLATION"] = bt.ticker_series("INFLATION", window)
    df = pd.concat(cols, axis=1, sort=True).dropna()
    base = df.index[df.index < pd.Timestamp(body["start_date"])]
    df = df.loc[base[-1] if len(base) else df.index[0]:]
    pos = _period_ends(df.index, body["period_frequency"], pd.Timestamp(body["end_date"]))
    if len(pos) < 2:
        raise ValueError("history without complete periods")
    v = df.to_numpy()[pos]
    m = dict(zip(df.columns, (v[1:] / v[:-1]).T))
    if body["adjust_inflation"]:
        m = {t: x / m["INFLATION"] for t, x in m.items() if t != "INFLATION"}
    if allocs[0]["weights"]:
        mult = np.array([sum(w * m[t] for w, t in zip(a["weights"], names)) for a in allocs])
        under = {f"ticker_{i + 1}": (names[i], m[names[i]]) for i in range(len(names))}
    elif body["optimization_mode"] == "CHOICE_OF_ASSETS":
        mult = np.array([m[a["series"]] for a in allocs])
        under = {f"choice_{i + 1}": (t, m[t]) for i, t in enumerate(names)}
    else:
        mult = np.array([m[a["series"]] for a in allocs])
        under = {"underlying_1x": (body["base_ticker"], m[body["base_ticker"]])}
    firsts = {t: native_start(t) for t in names}
    limiting = max(firsts, key=lambda t: firsts[t]) if pd.Timestamp(body["start_date"]) < max(firsts.values()) else ""
    cur = body["target_currency"]
    return {"mult": mult, "under": under, "dates": df.index[pos], "limiting": limiting,
            "usage": [{"ticker": t, "native_currency": "USD", "target_currency": cur, "converted": cur != "USD"}
                      for t in names]}


# --- solver --------------------------------------------------------------------------------------------------------

def _interp(x: np.ndarray, tables: np.ndarray) -> np.ndarray:
    """Linear interpolation on the `NODES` grid (constant ends) of several tables at once: (3, K) → (3, ...)."""
    return np.stack([np.interp(x, NODES, t) for t in tables])


def withdrawal_fraction(body: dict, t: int) -> np.ndarray:
    """Withdrawal of each choice in period `t`, in fractions of the initial wealth (continuous growth per period)."""
    p = PERIODS[body["period_frequency"]]
    return np.array(withdrawals(body)) * (1 + body["withdrawal_growth_rate"] / 100) ** (t / p) / p / body["current_wealth"]


def horizon(body: dict) -> int:
    return round(body["horizon_years"] * PERIODS[body["period_frequency"]])


def solve(mult: np.ndarray, body: dict, only: int | None = None) -> dict:
    """Backward Bellman. `mult`: (allocations, samples). `only`: index of a fixed action (the recursion of that
    action, for the recursive columns of `comparison_rows`); without it, the optimal policy. Returns tables by (t,
    node): `S`, `R`, `W` (T+1 rows; the last is terminal), `A` (optimal action, T rows) and `score` (for ties)."""
    n_wd = body["withdrawal_choice_count"]
    T, K, J = horizon(body), len(NODES), mult.shape[1]
    floor = (body["wealth_floor"] or 0) / body["current_wealth"]
    acts = [(a, w) for a in range(len(mult)) for w in range(n_wd)]
    if only is not None:
        acts = [acts[only]]
    obj, target = body["bellman_objective"], body["survival_target"]
    V = np.zeros((3, T + 1, K))  # S, R, W
    V[0, T], V[2, T] = NODES > floor, np.maximum(NODES, floor)
    A = np.zeros((T, K), int)
    scores = np.zeros((T, len(acts), K))
    for t in range(T - 1, -1, -1):
        c = withdrawal_fraction(body, t)
        out = np.zeros((len(acts), 3, K))
        for i, (a, w) in enumerate(acts):
            x = NODES - c[w]
            alive = x > floor
            wn = x[:, None] * mult[a][None, :]
            ok = alive[:, None] & (wn > floor)
            s, r, wt = _interp(wn, V[:, t + 1])
            out[i, 0] = np.where(ok, s, 0).mean(1)
            out[i, 1] = np.where(alive, c[w], 0) + np.where(ok, r, 0).mean(1)
            out[i, 2] = np.where(ok, wt, floor).mean(1)
        S, R, W = out[:, 0], out[:, 1], out[:, 2]
        if obj == "SURVIVAL_TARGET_MAX_WITHDRAWALS":
            score = np.where(S >= target, 1e6 + R, S)
        elif obj == "MAX_WITHDRAWALS_SURVIVAL_PENALTY":
            score = R - body["floor_breach_penalty"] * (1 - S)
        else:
            score = R + body["terminal_wealth_weight"] * W
        scores[t] = score
        best = (score >= score.max(0) - TIE).argmax(0)
        k = np.arange(K)
        A[t] = best if only is None else only
        V[:, t] = out[best, :, k].T
    return {"S": V[0], "R": V[1], "W": V[2], "A": A, "floor": floor, "score": scores}


def nearest(w: np.ndarray | float, nodes: np.ndarray = NODES) -> np.ndarray:
    """Node nearest to `w` (tie: the lower one; `w` off the grid goes to the end)."""
    w = np.asarray(w, float)
    i = np.clip(np.searchsorted(nodes, w, side="right") - 1, 0, len(nodes) - 2)
    return np.where((nodes[i + 1] - w) < (w - nodes[i]), i + 1, i)


def policy_rows(pol: dict, body: dict) -> list[dict]:
    """`policy_rows`: midpoints between nodes (230 rows), one cell per period."""
    wd = body["current_wealth"]
    mid = (NODES[:-1] + NODES[1:]) / 2
    mid = np.round(mid, 12)  # midpoints are the "round" decimals (0.005, 0.015 …)
    pick = nearest(mid)
    rows, T, p = [], horizon(body), PERIODS[body["period_frequency"]]
    avg = {k: (pol[k][:, :-1] + pol[k][:, 1:]) / 2 for k in "SRW"}
    for i, w in enumerate(mid):
        cells = []
        for t in range(T):
            left = (T - t) / p
            if w <= pol["floor"]:
                cells.append({"action_index": None, "state": "floor", "survival_probability": 0.0,
                              "floor_breach_probability": 1.0, "expected_remaining_withdrawals": 0.0,
                              "expected_future_withdrawals_per_year": 0.0,
                              "expected_terminal_wealth_fraction": pol["floor"]})
                continue
            j = pick[i]
            if NODES[j] <= pol["floor"]:  # a floor node has no action: the other one holds
                j = i + 1
            s, r = avg["S"][t, i], avg["R"][t, i] * wd
            cells.append({"action_index": int(pol["A"][t, j]), "state": "active", "survival_probability": float(s),
                          "floor_breach_probability": float(1 - s), "expected_remaining_withdrawals": float(r),
                          "expected_future_withdrawals_per_year": float(r / left),
                          "expected_terminal_wealth_fraction": float(avg["W"][t, i])})
        rows.append({"wealth_fraction": float(w), "cells": cells})
    return rows


def policy_periods(body: dict) -> list[dict]:
    p, T = PERIODS[body["period_frequency"]], horizon(body)
    out = []
    for t in range(T):
        f = withdrawal_fraction(body, t)
        lo, hi = f[0], f[-1]
        out.append({"period": t, "year": round(t / p, 4), "years_remaining": round((T - t) / p, 4),
                    "min_withdrawal_fraction": round(float(lo), 8),
                    "target_withdrawal_fraction": round(float(f[1] if len(f) == 3 else hi), 8),
                    "max_withdrawal_fraction": round(float(hi), 8)})
    return out


# --- simulation ----------------------------------------------------------------------------------------------------

def lookup(pol: dict, t: int, w: np.ndarray) -> np.ndarray:
    return pol["A"][t][nearest(w)]


def simulate(mult: np.ndarray, paths: np.ndarray, body: dict, pol: dict | None = None, fixed: int | None = None) -> dict:
    """Applies the policy (or the fixed action `fixed`) to period paths. `paths`: (n, T) sample indices.
    Breach: at the start of the period with `w − c ≤ floor` or after the return with `w ≤ floor`; it stays at the floor."""
    n, T = paths.shape
    n_wd = body["withdrawal_choice_count"]
    floor = (body["wealth_floor"] or 0) / body["current_wealth"]
    w = np.ones(n)  # wealth in fractions of the initial one
    val = np.empty((n, T + 1))
    val[:, 0] = w
    act = np.zeros((n, T), int)
    paid = np.zeros(n)
    breach = np.full(n, -1)  # period (1-based) of the breach
    for t in range(T):
        alive = breach < 0
        a = np.full(n, fixed) if fixed is not None else lookup(pol, t, w)
        c = withdrawal_fraction(body, t)[a % n_wd]
        x = w - c
        start_broke = alive & (x <= floor)  # the withdrawal does not fit: it is not paid
        nxt = x * mult[a // n_wd, paths[:, t]]
        broke = start_broke | (alive & (nxt <= floor))
        paid += np.where(alive & ~start_broke, c, 0)
        breach = np.where(broke, t + 1, breach)
        w = np.where(broke, floor, np.where(alive, nxt, w))
        act[:, t] = a
        val[:, t + 1] = w
    return {"values": val, "actions": act, "paid": paid * body["current_wealth"], "breach": breach}


def distributions(sim: dict, body: dict) -> tuple[list[dict], list[dict]]:
    """`distributions` (one value per path) and `distribution_summaries`."""
    p = PERIODS[body["period_frequency"]]
    T = sim["values"].shape[1] - 1
    years = T / p
    breached = sim["breach"] >= 0
    cols = [("total_withdrawals", "Total withdrawals", "currency", sim["paid"]),
            ("withdrawals_per_year", "Withdrawals per year", "currency", sim["paid"] / years),
            ("final_wealth", "Final wealth", "fraction_percent", sim["values"][:, -1]),
            ("time_to_breach", "Time to floor breach", "years", sim["breach"][breached] / p)]
    dist, summ = [], []
    for key, label, fmt, v in cols:
        dist.append({"key": key, "label": label, "format": fmt, "values": [float(x) for x in v]})
        s = {"key": key, "label": label, "format": fmt, "count": len(v)}
        if len(v):
            s.update({name: float(np.percentile(v, q)) for name, q in PERCENTILES})
            s.update({"mean": float(np.mean(v)), "std": float(np.std(v))})
        else:
            s.update({name: None for name, _ in (*PERCENTILES, ("mean", 0), ("std", 0))})
        summ.append(s)
    return dist, summ


def scenario_order(sim: dict) -> np.ndarray:
    """Ascending ranking of the paths: final wealth and, on a tie (breaches all sit at the floor), the earlier breach
    first; otherwise path order."""
    n = len(sim["breach"])
    ttb = np.where(sim["breach"] >= 0, sim["breach"], np.iinfo(int).max)
    return np.lexsort((np.arange(n), ttb, sim["values"][:, -1]))


def scenario_rank(order: np.ndarray, q: int) -> int:
    """Path of percentile `q` (0 = worst, 100 = best): position `round(q/100 · (n−1))` of the ascending ranking, as
    in Sequence Risk (Python's `round`: 5.5 → 6)."""
    return int(order[round(q / 100 * (len(order) - 1))])


def summarize(sim: dict, mult: np.ndarray, paths: np.ndarray, body: dict, mkt: dict, label: str, windows: list | None,
              acts: list[dict]) -> dict:
    """Result of one strategy: probabilities, distributions, path percentiles and the 11 scenarios."""
    p, n = PERIODS[body["period_frequency"]], len(paths)
    T = paths.shape[1]
    breached = sim["breach"] >= 0
    dist, summ = distributions(sim, body)
    order = scenario_order(sim)
    labels = {"minimum": "Minimum", "p1": "1st percentile", "p5": "5th percentile", "p10": "10th percentile",
              "p25": "25th percentile", "median": "Median", "p75": "75th percentile", "p90": "90th percentile",
              "p95": "95th percentile", "p99": "99th percentile", "maximum": "Maximum"}
    pct = [{"key": k, "label": labels[k],
            "path_series": {"values": [float(x) for x in np.percentile(sim["values"], q, axis=0)], "timestamps": []}}
           for k, q in PERCENTILES]
    scen = []
    for key, name, q in SCENARIOS:
        i = scenario_rank(order, q)
        scen.append(_scenario(key, name, i, sim, mult, paths, body, mkt, label, windows, acts))
    return {"outcome_probabilities": {"survived": float(1 - breached.mean()), "floor_breached": float(breached.mean())},
            "distributions": dist, "distribution_summaries": summ, "percentile_paths": pct, "scenarios": scen}


def window_and_refs(i: int, ids: np.ndarray, mkt: dict, body: dict, T: int, windows: list | None) -> tuple:
    """Dates of the historical window (None for drawn paths), timestamps and `reference_paths` (plain return of each
    underlying asset) of path `i`, whose samples are `ids`. Shared with Dynamic Allocation Goal."""
    p = PERIODS[body["period_frequency"]]
    start_date = end_date = None
    ts: list = []
    if windows is not None:
        start = windows[i]  # index of the window's first sample; period ends = mkt["dates"][start+1 .. start+T]
        ends = mkt["dates"][start + 1: start + T + 1]
        start_date, end_date = ends[0].strftime("%Y-%m-%d"), ends[-1].strftime("%Y-%m-%d")
        first = mkt["dates"][start] if start > 0 else ends[0] - _offset(body)  # 1st window: no previous end, 1 period back
        ts = [float((x.tz_localize("UTC") if x.tzinfo is None else x).timestamp()) for x in [first, *ends]]
    refs = []
    for rk, (rl, m) in mkt["under"].items():
        pv = np.r_[1.0, np.cumprod(m[ids])]
        refs.append({"key": rk, "label": rl, "cagr": float(pv[-1] ** (1 / (T / p)) - 1),
                     "path_series": {"values": [float(x) for x in pv], "timestamps": ts}})
    return start_date, end_date, ts, refs


def _scenario(key: str, name: str, i: int, sim: dict, mult: np.ndarray, paths: np.ndarray, body: dict, mkt: dict,
              label: str, windows: list | None, acts: list[dict]) -> dict:
    p = PERIODS[body["period_frequency"]]
    T = paths.shape[1]
    v, ids = sim["values"][i], paths[i]
    br = int(sim["breach"][i])
    stats = {"outcome": "survived" if br < 0 else "floor_breached", "strategy_label": label,
             "leverage_strategy_label": label, "window_start_date": None, "window_end_date": None,
             "time_to_breach_years": None if br < 0 else br / p, "total_withdrawals": float(sim["paid"][i]),
             "withdrawals_per_year": float(sim["paid"][i] / (T / p)), "min_wealth_fraction": float(v.min()),
             "final_wealth_fraction": float(v[-1])}
    stats["window_start_date"], stats["window_end_date"], ts, refs = window_and_refs(i, ids, mkt, body, T, windows)
    a = sim["actions"][i][: br if br >= 0 else T]  # the series stops at the breach (its period included)
    return {"key": key, "name": name, "stats": stats, "path_series": {"values": [float(x) for x in v], "timestamps": ts},
            "action_series": {"years": [(t + 1) / p for t in range(len(a))], "values": [int(x) for x in a],
                              "labels": [acts[x]["label"] for x in a]},
            "reference_paths": refs}


def _offset(body: dict) -> pd.DateOffset:
    return pd.DateOffset(**{"MONTHLY": {"months": 1}, "QUARTERLY": {"months": 3}, "ANNUAL": {"years": 1}}[body["period_frequency"]])


# --- paths ---------------------------------------------------------------------------------------------------------

def historical_paths(n_samples: int, T: int) -> np.ndarray:
    """Rolling contiguous windows of T periods."""
    starts = np.arange(n_samples - T + 1)
    return starts[:, None] + np.arange(T)


def draw_iid(rng: np.random.Generator, n_samples: int, T: int, count: int = SIMULATIONS) -> np.ndarray:
    return rng.integers(0, n_samples, (count, T))


def draw_blocks(rng: np.random.Generator, n_samples: int, T: int, count: int = SIMULATIONS) -> np.ndarray:
    """Contiguous blocks of random size (T/8 to T/2 periods) with replacement, until the horizon is filled; the
    last one is cut."""
    lo, hi = max(2, math.ceil(T / 8)), max(3, math.ceil(T / 2))
    hi = min(hi, n_samples)
    out = np.empty((count, T), int)
    for r in range(count):
        row: list[int] = []
        while len(row) < T:
            size = int(rng.integers(min(lo, hi), hi + 1))
            start = int(rng.integers(0, n_samples - size + 1))
            row.extend(range(start, start + size))
        out[r] = row[:T]
    return out


# --- response ------------------------------------------------------------------------------------------------------

def comparison_row(key: str, label: str, act: dict, pol: dict, sim: dict, body: dict, node: int) -> dict:
    p, T = PERIODS[body["period_frequency"]], horizon(body)
    s, r, w = pol["S"][0, node], pol["R"][0, node] * body["current_wealth"], pol["W"][0, node]
    row = {"key": key, "label": label, "action_index": act["action_index"], "action_label": act["label"],
           "leverage": act["leverage"], **{f"ticker_{i + 1}_weight": act[f"ticker_{i + 1}_weight"] for i in range(5)},
           "ticker": act["ticker"], "choice_ticker_index": act["choice_ticker_index"],
           "annual_withdrawal": act["annual_withdrawal"], "survival_probability": float(s),
           "floor_breach_probability": float(1 - s), "expected_remaining_withdrawals": float(r),
           "expected_future_withdrawals_per_year": float(r / (T / p)), "expected_terminal_wealth_fraction": float(w)}
    years, fin = T / p, sim["values"][:, -1]
    breached = sim["breach"] >= 0
    row.update({"mean_total_withdrawals": float(sim["paid"].mean()), "median_total_withdrawals": float(np.median(sim["paid"])),
                "mean_withdrawals_per_year": float(sim["paid"].mean() / years),
                "median_withdrawals_per_year": float(np.median(sim["paid"]) / years),
                "mean_final_wealth_fraction": float(fin.mean()), "median_final_wealth_fraction": float(np.median(fin)),
                "median_breach_year": float(np.median(sim["breach"][breached]) / p) if breached.any() else None})
    return row


LEVELS = (("survival", 0.5, "50%", "#1d4ed8"), ("survival", 0.9, "90%", "#7c3aed"), ("survival", 0.99, "99%", "#be185d"),
          ("floor_breach", 0.01, "1%", "#0f766e"), ("floor_breach", 0.1, "10%", "#2563eb"),
          ("floor_breach", 0.5, "50%", "#4c1d95"))


def march(x: np.ndarray, y: np.ndarray, v: np.ndarray, level: float, above: bool = True) -> list[dict]:
    """Contour line (marching squares, linear interpolation on the edges). Cells in row order (increasing wealth)
    and then column; inside a cell, edges in the order bottom, right, top, left. A corner equal to the level counts
    as inside: `>=` for survival (`above`), `<=` for breach."""
    inside = v >= level if above else v <= level
    a, b, c, d = inside[:-1, :-1], inside[:-1, 1:], inside[1:, 1:], inside[1:, :-1]
    mixed = np.nonzero((a | b | c | d) & ~(a & b & c & d))
    out = []
    for i, j in zip(*mixed):
        corners = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
        pts = []
        for k in range(4):
            p, q = corners[k], corners[(k + 1) % 4]
            if inside[p] != inside[q]:
                f = (level - v[p]) / (v[q] - v[p])
                pts.append((x[p[1]] + f * (x[q[1]] - x[p[1]]), y[p[0]] + f * (y[q[0]] - y[p[0]])))
        for m in range(0, len(pts), 2):  # 4 crossings (saddle): two segments, paired in order
            (x1, y1), (x2, y2) = pts[m], pts[m + 1]
            out.append({"x1": round(float(x1), 6), "y1": round(float(y1), 6), "x2": round(float(x2), 6),
                        "y2": round(float(y2), 6)})
    return out


def contours(rows: list[dict], body: dict) -> list[dict]:
    """`policy_contours`: survival and breach levels over the map (period × wealth). The x of each column is the
    middle of the period between the years rounded to 4 decimals (those of `policy_periods`)."""
    p, T = PERIODS[body["period_frequency"]], horizon(body)
    yr = np.array([round(t / p, 4) for t in range(T + 1)])
    x = (yr[:-1] + yr[1:]) / 2
    y = np.array([r["wealth_fraction"] for r in rows])
    s = np.array([[c["survival_probability"] for c in r["cells"]] for r in rows])
    return [{"mode": mode, "value": level, "label": label, "segments": march(x, y, s if mode == "survival" else 1 - s, level, mode == "survival"),
             "stroke_width": 1.7, "stroke_color": color} for mode, level, label, color in LEVELS]


@checked
def run(body: dict, seed: int = 42) -> dict:
    """Full response. Forward and block use this module's own draw, per seed."""
    mkt = market(body)
    mult = mkt["mult"]
    acts = action_set(body)
    T, p = horizon(body), PERIODS[body["period_frequency"]]
    pol = solve(mult, body)
    node = int(np.argmin(np.abs(NODES - body["current_wealth"] / body["current_wealth"])))
    n_samples = mult.shape[1]
    rng = np.random.default_rng(seed)
    path_sets = {"simulation_results": draw_iid(rng, n_samples, T), "block_simulation_results": draw_blocks(rng, n_samples, T),
                 "historical_backtest_results": historical_paths(n_samples, T)}
    rows = policy_rows(pol, body)
    out = {"target_currency": body["target_currency"], "currency_usage": mkt["usage"],
           "effective_start_date": mkt["dates"][1].strftime("%Y-%m-%d"),
           "effective_end_date": mkt["dates"][-1].strftime("%Y-%m-%d"), "limiting_ticker": mkt["limiting"],
           **{k: body[k] for k in ("base_ticker", "ticker_1", "ticker_2", "ticker_3", "ticker_4", "ticker_5", "choice_tickers")},
           "simulation_count": SIMULATIONS, "historical_backtest_count": len(path_sets["historical_backtest_results"]),
           "block_simulation_count": SIMULATIONS, "horizon_years": float(body["horizon_years"]),
           "current_wealth": float(body["current_wealth"]), "current_wealth_fraction": 1.0,
           "wealth_floor_fraction": pol["floor"], "survival_target": body["survival_target"],
           "path_years": [t / p for t in range(T + 1)], "action_set": acts, "policy_periods": policy_periods(body),
           "policy_rows": rows, "policy_contours": contours(rows, body), "errors": []}
    strategies = [("dynamic", "Dynamic policy", None)] + [
        (f"fixed_{a['key']}", f"Fixed {a['label']}", a["action_index"]) for a in acts]
    sims = {}
    for field, paths in path_sets.items():
        hist = field == "historical_backtest_results"
        res = []
        for key, label, fx in strategies:
            sim = simulate(mult, paths, body, pol=pol, fixed=fx)
            sims[(field, key)] = sim
            item = {"key": key, "label": label, "action_index": acts[fx]["action_index"] if fx is not None else
                    int(pol["A"][0, node]), "action_label": None, "leverage": None, "annual_withdrawal": None,
                    "is_dynamic_policy": fx is None}
            a0 = acts[item["action_index"]]
            item.update({"action_label": a0["label"], "leverage": a0["leverage"], "annual_withdrawal": a0["annual_withdrawal"]})
            item.update(summarize(sim, mult, paths, body, mkt, label, list(range(len(paths))) if hist else None, acts))
            res.append(item)
        out[field] = res
    comp = [comparison_row("dynamic", "Dynamic policy", acts[int(pol["A"][0, node])], pol,
                           sims[("simulation_results", "dynamic")], body, node)]
    if body["include_fixed_recursive_comparisons"]:
        for a in acts:
            comp.append(comparison_row(f"fixed_{a['key']}", f"Fixed {a['label']}", a, solve(mult, body, only=a["action_index"]),
                                       sims[("simulation_results", f"fixed_{a['key']}")], body, node))
    out["comparison_rows"] = comp
    return out
