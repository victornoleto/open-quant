"""Dynamic Allocation Goal Optimizer: allocation policy to **reach a wealth target by a deadline**, by dynamic
programming (Bellman) on a time × wealth grid. The "accumulation" sibling of Dynamic Withdrawal
(`dynamic_withdrawal.py`, which provides the market, the actions, the contours and the draws).


- **Market and actions**: identical to DW's (`dw.market`, `dw.allocations`): complete calendar periods, allocation
  held through the period, action = allocation (no withdrawal dimension).
- **State**: wealth ÷ `target_wealth` (not the initial wealth). Grid of **241 nodes**: the 240 midpoints of step
  0.005 (0.0025 … 1.1975) plus the target node (1.0) and, with a floor, the floor node. The rows of `policy_rows` are
  the nodes themselves (no averaging of neighbours, unlike DW). Values off the nodes are linearly interpolated; beyond
  the ends the end value holds. Node ≥ 1 is `target` (S = 1, time 0, credit 1, period reward); node ≤ floor is
  `floor` (S = 0, breach 1); the others are `active`.
- **Contribution**: `first_contribution` is **per period** (not yearly): `c_t = first × (1+g)^(t/P) / target`, at the
  start of the period, before the multiplier. The next period is `wn = (w + c)·M`; the target is hit (and absorbs) if
  `wn ≥ 1`, the floor breaks (and absorbs) if `wn ≤ floor`. No explicit test: both enter through node interpolation.
- **Recursion** (backwards): tables by (t, node) of `S` (prob. of hitting the target), `B` (prob. of a floor breach),
  `H` (E[time to hit · 1(hit)], in periods), `P` (partial credit: at the deadline `min(w, 1)`, 0 at the floor, 1 at
  the target) and `E` (reward for hitting early, `(T−t)/T` in the period t where the target is seen). Each action is
  the mean over the period samples. **Objective = (1−λ)·S + λ·P + ε·E**, λ = `terminal_partial_credit_weight`
  and ε = `early_hit_reward_weight` with `use_objective_shaping`. The floor is **not** in the objective (only in B).
  Tie (< `TIE`): the lowest index.
- **Response**: `success_probability` = S, `floor_breach_probability` = B (None without a floor), `expected_hit_year` =
  H / S / periods a year (conditional on hitting; None if S ≤ 1e-12). `comparison_rows`: the value at current wealth
  is **one Bellman step** from V[1] (not the row interpolation), with the optimal (or fixed) action of that step.
- **Simulations** (forward, block and historical windows): the policy (or fixed action) applied to period paths; the
  path's wealth is pinned at 1 after hitting the target and at the floor after a breach. The action of each state is
  that of the nearest midpoint (tie: the lower one).

Forward and block paths are drawn by this package's own generator, deterministic per seed.
"""

from __future__ import annotations

import numpy as np

from oq_tools.retirement import dynamic_withdrawal as dw
from oq_tools.retirement.dynamic_withdrawal import PERCENTILES, PERIODS, SCENARIOS, SIMULATIONS
from oq_tools.core.validate import checked

MIDS = np.round(0.0025 + np.arange(240) * 0.005, 10)
TIE = dw.TIE
OUTCOMES = ("target_hit", "missed_without_floor_breach", "floor_breached")


# --- actions and parameters ----------------------------------------------------------------------------------------

def horizon(body: dict) -> int:
    return round(body["deadline_years"] * PERIODS[body["period_frequency"]])


def floor_fraction(body: dict) -> float | None:
    """Floor in fractions of the target; None without a floor."""
    return body["wealth_floor"] / body["target_wealth"] if body["use_wealth_floor"] and body["wealth_floor"] else None


def nodes(body: dict) -> np.ndarray:
    floor = floor_fraction(body)
    return np.unique(np.r_[MIDS, 1.0, [] if floor is None else [floor]])


def contribution(body: dict, t: int) -> float:
    """Contribution of period `t` in fractions of the target (continuous growth per period)."""
    return body["first_contribution"] * (1 + body["contribution_growth_rate"] / 100) ** (t / PERIODS[body["period_frequency"]]) / body["target_wealth"]


def action_set(body: dict) -> list[dict]:
    out = []
    for i, al in enumerate(dw.allocations(body)):
        w = al["weights"] or []
        out.append({"key": al["key"], "action_index": i, "label": al["label"], "color_value": al["color"],
                    "leverage": al.get("leverage"), "ticker": al.get("ticker"),
                    **{f"ticker_{k + 1}_weight": (w[k] if k < len(w) else None) for k in range(5)},
                    "choice_ticker_index": al.get("choice_index")})
    return out


def policy_periods(body: dict) -> list[dict]:
    p, T = PERIODS[body["period_frequency"]], horizon(body)
    return [{"period": t, "year": round(t / p, 4), "years_remaining": round((T - t) / p, 4),
             "contribution_fraction": round(float(contribution(body, t)), 8)} for t in range(T)]


# --- solver --------------------------------------------------------------------------------------------------------

S_, B_, H_, P_, E_ = range(5)  # tables: success, breach, time to hit, partial credit, early-hit reward


def _backup(V: np.ndarray, nd: np.ndarray, mult: np.ndarray, acts: list[int], t: int, w: np.ndarray, body: dict) -> np.ndarray:
    """One Bellman step: (actions, 5 tables, states) at `w` in period `t`, without choosing the action."""
    wn0 = w + contribution(body, t)
    out = np.empty((len(acts), 5, len(w)))
    for n, a in enumerate(acts):
        wn = wn0[:, None] * mult[a][None, :]
        s, b, h, p, e = (np.interp(wn, nd, V[i, t + 1]) for i in range(5))
        out[n] = [s.mean(1), b.mean(1), (s + h).mean(1), p.mean(1), e.mean(1)]
    return out


def _objective(out: np.ndarray, body: dict) -> np.ndarray:
    lam = body["terminal_partial_credit_weight"]
    eps = body["early_hit_reward_weight"] if body["use_objective_shaping"] else 0.0
    return (1 - lam) * out[:, S_] + lam * out[:, P_] + eps * out[:, E_]


def solve(mult: np.ndarray, body: dict, only: int | None = None) -> dict:
    """Backward Bellman. `mult`: (actions, samples). `only`: index of a fixed action (its recursion, for the recursive
    columns of `comparison_rows`); without it, the optimal policy. Returns `V` (tables, (5, T+1, nodes)), `A` (optimal
    action, T × nodes) and the grid."""
    T, nd, floor = horizon(body), nodes(body), floor_fraction(body)
    K = len(nd)
    tgt = nd >= 1
    fl = np.zeros(K, bool) if floor is None else nd <= floor
    acts = list(range(len(mult))) if only is None else [only]
    V = np.zeros((5, T + 1, K))
    V[S_, T], V[B_, T], V[P_, T] = tgt, fl, np.where(fl, 0, np.minimum(nd, 1))
    V[P_, T, tgt] = 1
    A = np.zeros((T, K), int)
    k = np.arange(K)
    for t in range(T - 1, -1, -1):
        out = _backup(V, nd, mult, acts, t, nd, body)
        obj = _objective(out, body)
        best = (obj >= obj.max(0) - TIE).argmax(0)
        A[t] = np.array(acts)[best]
        V[:, t] = out[best, :, k].T
        V[:, t, fl] = np.array([0, 1, 0, 0, 0.0])[:, None]
        V[:, t, tgt] = np.array([1, 0, 0, 1, (T - t) / T])[:, None]
    return {"V": V, "A": A, "nodes": nd, "floor": floor, "mid": np.searchsorted(nd, MIDS)}


def current(pol: dict, mult: np.ndarray, body: dict, only: int | None = None) -> dict:
    """Value and action at current wealth: **one Bellman step** from V[1] (the current-wealth node is not on the
    grid; interpolating the row gives another number)."""
    w0 = np.array([body["current_wealth"] / body["target_wealth"]])
    acts = list(range(len(mult))) if only is None else [only]
    out = _backup(pol["V"], pol["nodes"], mult, acts, 0, w0, body)
    obj = _objective(out, body)[:, 0]
    best = int((obj >= obj.max() - TIE).argmax())
    s, b, h = out[best, S_, 0], out[best, B_, 0], out[best, H_, 0]
    return {"action": acts[best], "S": float(s), "B": float(b), "H": float(h)}


MIN_S = 1e-12  # below this the time to hit is not reported


def hit_years(s: float, h: float, p: int) -> float | None:
    return float(h / s / p) if s > MIN_S else None


def policy_rows(pol: dict, body: dict) -> list[dict]:
    """`policy_rows`: one node at a time (240 rows), one cell per period."""
    T, p, floor = horizon(body), PERIODS[body["period_frequency"]], pol["floor"]
    V, rows = pol["V"], []
    for i, w in enumerate(MIDS):
        j, cells = pol["mid"][i], []
        for t in range(T):
            if floor is not None and w <= floor:
                cells.append({"action_index": None, "state": "floor", "success_probability": 0.0,
                              "floor_breach_probability": 1.0, "expected_hit_year": None})
            elif w >= 1:
                cells.append({"action_index": None, "state": "target", "success_probability": 1.0,
                              "floor_breach_probability": None if floor is None else 0.0, "expected_hit_year": 0.0})
            else:
                s = float(V[S_, t, j])
                cells.append({"action_index": int(pol["A"][t, j]), "state": "active", "success_probability": s,
                              "floor_breach_probability": None if floor is None else float(V[B_, t, j]),
                              "expected_hit_year": hit_years(s, float(V[H_, t, j]), p)})
        rows.append({"wealth_fraction": float(w), "cells": cells})
    return rows


def contours(rows: list[dict], body: dict) -> list[dict]:
    """`policy_contours`: success and (with a floor) breach levels over the period × wealth map; same geometry and
    colours as DW."""
    p, T = PERIODS[body["period_frequency"]], horizon(body)
    yr = np.array([round(t / p, 4) for t in range(T + 1)])
    x = (yr[:-1] + yr[1:]) / 2
    y = np.array([r["wealth_fraction"] for r in rows])
    s = np.array([[c["success_probability"] for c in r["cells"]] for r in rows])
    out = []
    for mode, level, label, color in dw.LEVELS:
        if mode == "survival":
            v, mode = s, "success"
        elif floor_fraction(body) is None:
            continue
        else:
            v = np.array([[c["floor_breach_probability"] for c in r["cells"]] for r in rows])
        out.append({"mode": mode, "value": level, "label": label,
                    "segments": dw.march(x, y, v, level, mode == "success"), "stroke_width": 1.7, "stroke_color": color})
    return out


# --- simulation ----------------------------------------------------------------------------------------------------

def lookup(pol: dict, t: int, w: np.ndarray) -> np.ndarray:
    """Action of the midpoint nearest to `w` (a floor midpoint has no action: the one above holds)."""
    i = dw.nearest(w, MIDS)
    if pol["floor"] is not None:
        i = np.where(MIDS[i] <= pol["floor"], i + 1, i)
    return pol["A"][t][pol["mid"][i]]


def simulate(mult: np.ndarray, paths: np.ndarray, body: dict, pol: dict | None = None, fixed: int | None = None) -> dict:
    """Applies the policy (or the fixed action `fixed`) to period paths (`paths`: (n, T) sample indices). The path
    becomes 1 on hitting the target and the floor on a breach (and stays); `hit`/`breach` keep the period (1-based) or −1."""
    n, T = paths.shape
    floor = floor_fraction(body)
    w = np.full(n, body["current_wealth"] / body["target_wealth"])
    val = np.empty((n, T + 1))
    val[:, 0] = w
    act = np.zeros((n, T), int)
    hit, breach = np.full(n, -1), np.full(n, -1)
    for t in range(T):
        alive = (hit < 0) & (breach < 0)
        a = np.full(n, fixed) if fixed is not None else lookup(pol, t, w)
        nxt = (w + contribution(body, t)) * mult[a, paths[:, t]]
        h = alive & (nxt >= 1)
        b = alive & (nxt <= floor) if floor is not None else np.zeros(n, bool)
        hit, breach = np.where(h, t + 1, hit), np.where(b, t + 1, breach)
        w = np.where(h, 1.0, np.where(b, floor if floor is not None else 0.0, np.where(alive, nxt, w)))
        act[:, t], val[:, t + 1] = a, w
    return {"values": val, "actions": act, "hit": hit, "breach": breach}


def _outcome(sim: dict) -> np.ndarray:
    """0 = hit the target, 1 = missed without breaking the floor, 2 = broke the floor."""
    return np.where(sim["hit"] >= 0, 0, np.where(sim["breach"] >= 0, 2, 1))


def distributions(sim: dict, body: dict) -> tuple[list[dict], list[dict]]:
    """`distributions` (one value per path that falls in the group) and `distribution_summaries`."""
    p, oc = PERIODS[body["period_frequency"]], _outcome(sim)
    cols = [("time_to_target", "Time to target", "years", sim["hit"][oc == 0] / p),
            ("wealth_at_deadline", "Deadline wealth after missed target", "fraction_percent", sim["values"][oc == 1, -1])]
    if floor_fraction(body) is not None:
        cols.append(("time_to_breach", "Time to floor breach", "years", sim["breach"][oc == 2] / p))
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
    """Ascending ranking (worst first): breaches (earliest is worst), misses by increasing final wealth, hits from
    the latest to the earliest; ties stay in path order."""
    oc = _outcome(sim)
    sec = np.where(oc == 2, sim["breach"], np.where(oc == 1, sim["values"][:, -1], -sim["hit"].astype(float)))
    return np.lexsort((np.arange(len(oc)), sec, -oc))


def summarize(sim: dict, mult: np.ndarray, paths: np.ndarray, body: dict, mkt: dict, label: str, windows: list | None,
              acts: list[dict]) -> dict:
    """Result of one strategy: probabilities, distributions, path percentiles and the 11 scenarios."""
    oc = _outcome(sim)
    dist, summ = distributions(sim, body)
    order = scenario_order(sim)
    labels = {"minimum": "Minimum", "p1": "1st percentile", "p5": "5th percentile", "p10": "10th percentile",
              "p25": "25th percentile", "median": "Median", "p75": "75th percentile", "p90": "90th percentile",
              "p95": "95th percentile", "p99": "99th percentile", "maximum": "Maximum"}
    pct = [{"key": k, "label": labels[k],
            "path_series": {"values": [float(x) for x in np.percentile(sim["values"], q, axis=0)], "timestamps": []}}
           for k, q in PERCENTILES]
    scen = [_scenario(key, name, dw.scenario_rank(order, q), sim, paths, body, mkt, label, windows, acts)
            for key, name, q in SCENARIOS]
    probs = {k: float((oc == i).mean()) for i, k in enumerate(OUTCOMES)}
    if floor_fraction(body) is None:
        probs["floor_breached"] = None
    return {"outcome_probabilities": probs, "percentile_paths": pct, "distributions": dist,
            "distribution_summaries": summ, "scenarios": scen}


def _scenario(key: str, name: str, i: int, sim: dict, paths: np.ndarray, body: dict, mkt: dict, label: str,
              windows: list | None, acts: list[dict]) -> dict:
    p, T = PERIODS[body["period_frequency"]], paths.shape[1]
    v = sim["values"][i]
    hit, br = int(sim["hit"][i]), int(sim["breach"][i])
    oc = int(_outcome(sim)[i])
    stats = {"outcome": OUTCOMES[oc], "strategy_label": label, "leverage_strategy_label": label,
             "window_start_date": None, "window_end_date": None,
             "time_to_target_years": hit / p if oc == 0 else None,
             "deadline_wealth_fraction": float(v[-1]) if oc == 1 else None,
             "time_to_breach_years": br / p if oc == 2 else None, "min_wealth_fraction": float(v.min()),
             "final_wealth_fraction": float(v[-1])}
    stats["window_start_date"], stats["window_end_date"], _, refs = dw.window_and_refs(i, paths[i], mkt, body, T, windows)
    a = sim["actions"][i][: {0: hit, 2: br}.get(oc, T)]  # the series stops in the period it hits or breaks (inclusive)
    return {"key": key, "name": name, "stats": stats, "path_series": {"values": [float(x) for x in v], "timestamps": []},
            "action_series": {"years": [(t + 1) / p for t in range(len(a))], "values": [int(x) for x in a],
                              "labels": [acts[x]["label"] for x in a]},
            "reference_paths": refs}


# --- response ------------------------------------------------------------------------------------------------------

def comparison_row(key: str, label: str, act: dict, cur: dict, sim: dict, body: dict) -> dict:
    p = PERIODS[body["period_frequency"]]
    s, fin, years = cur["S"], sim["values"][:, -1], sim["hit"][sim["hit"] >= 0] / PERIODS[body["period_frequency"]]
    return {"key": key, "label": label, "action_index": act["action_index"], "action_label": act["label"],
            "leverage": act["leverage"], **{f"ticker_{i + 1}_weight": act[f"ticker_{i + 1}_weight"] for i in range(5)},
            "ticker": act["ticker"], "choice_ticker_index": act["choice_ticker_index"], "success_probability": s,
            "floor_breach_probability": None if floor_fraction(body) is None else cur["B"],
            "expected_hit_periods": float(cur["H"] / s) if s > MIN_S else None, "expected_hit_year": hit_years(s, cur["H"], p),
            "median_hit_year": float(np.median(years)) if len(years) else None,
            "mean_final_wealth_fraction": float(fin.mean()), "median_final_wealth_fraction": float(np.median(fin))}


def strategies(body: dict, acts: list[dict]) -> list[tuple[str, str, int | None]]:
    """(key, label, fixed action) of the compared strategies: the policy and each fixed action."""
    pre = "" if body["optimization_mode"] == "CHOICE_OF_ASSETS" else "Fixed "
    return [("dynamic", "Dynamic policy", None)] + [(f"fixed_{a['key']}", f"{pre}{a['label']}", a["action_index"]) for a in acts]


@checked
def run(body: dict, seed: int = 42) -> dict:
    """Full response. Forward and block use this package's own draw, per seed."""
    mkt = dw.market(body)
    mult, acts = mkt["mult"], action_set(body)
    T, p, floor = horizon(body), PERIODS[body["period_frequency"]], floor_fraction(body)
    pol = solve(mult, body)
    cur = current(pol, mult, body)
    n_samples = mult.shape[1]
    rng = np.random.default_rng(seed)
    path_sets = {"simulation_results": dw.draw_iid(rng, n_samples, T), "block_simulation_results": dw.draw_blocks(rng, n_samples, T),
                 "historical_backtest_results": dw.historical_paths(n_samples, T)}
    rows = policy_rows(pol, body)
    out = {"target_currency": body["target_currency"], "currency_usage": mkt["usage"],
           "effective_start_date": mkt["dates"][1].strftime("%Y-%m-%d"),
           "effective_end_date": mkt["dates"][-1].strftime("%Y-%m-%d"), "limiting_ticker": mkt["limiting"],
           **{k: body[k] for k in ("base_ticker", "ticker_1", "ticker_2", "ticker_3", "ticker_4", "ticker_5", "choice_tickers")},
           "simulation_count": SIMULATIONS, "historical_backtest_count": len(path_sets["historical_backtest_results"]),
           "block_simulation_count": SIMULATIONS, "horizon_years": float(body["deadline_years"]),
           "current_wealth_fraction": body["current_wealth"] / body["target_wealth"], "wealth_floor_fraction": floor,
           "path_years": [t / p for t in range(T + 1)], "action_set": acts, "policy_periods": policy_periods(body),
           "policy_rows": rows, "policy_contours": contours(rows, body), "errors": []}
    strat = strategies(body, acts)
    sims = {}
    for field, paths in path_sets.items():
        hist, res = field == "historical_backtest_results", []
        for key, label, fx in strat:
            sim = simulate(mult, paths, body, pol=pol, fixed=fx)
            sims[(field, key)] = sim
            a0 = acts[cur["action"] if fx is None else fx]
            item = {"key": key, "label": label, "action_index": a0["action_index"], "action_label": a0["label"],
                    "leverage": a0["leverage"], "is_dynamic_policy": fx is None}
            item.update(summarize(sim, mult, paths, body, mkt, label, list(range(len(paths))) if hist else None, acts))
            res.append(item)
        out[field] = res
    comp = [comparison_row("dynamic", "Dynamic policy", acts[cur["action"]], cur, sims[("simulation_results", "dynamic")], body)]
    if body["include_fixed_recursive_comparisons"]:
        for key, label, fx in strat[1:]:
            comp.append(comparison_row(key, label, acts[fx], current(solve(mult, body, only=fx), mult, body, only=fx),
                                       sims[("simulation_results", key)], body))
    out["comparison_rows"] = comp
    return out
