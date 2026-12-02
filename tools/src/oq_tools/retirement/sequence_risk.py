"""Sequence of Returns Risk: contributions to an account that starts at $0, over historical windows
with the order of returns shuffled in blocks. Compares the path's CAGR with the investor's MWRR
(`sequence_drag = MWRR − CAGR`).


Each scenario draws **its own** window of `horizon_years × 252` sessions; the window is cut into contiguous blocks
and the blocks are reordered. The draw uses `default_rng(seed)`; everything **after** the draw is
deterministic:

- `window_returns`: the portfolio is simulated **from the start of the window** (target weights on the base day,
  calendar rebalancing, `backtest.simulate`), not cut from the whole-period series. With `inflation_adjusted`, the
  return is real (TWR ÷ INFLATION index).
- CAGR adjustment: a constant daily factor that shifts the window's CAGR by exactly `adj` percentage points.
- Contributions at the **end** of each session k = 1..n: `c_k = yearly/252 × (1+g)^((k−1)/252)` (continuous growth).
- CAGR = `∏(1+r)^(252/n) − 1`; MWRR = IRR with the contributions at k/252 and the final value at n/252.
- `summarize`: `distribution_summary`/`distribution_bins` of the drag, `fit_points` (rolling windows over the
  scenarios sorted by CAGR), `equality_line` and the 5 representatives (percentiles 0, 25, 50, 75, 100 of the drag).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from oq_tools.core import backtest as bt
from oq_tools.retirement import swr_calculator as swr
from oq_tools.core.validate import checked

TD = bt.TRADING_DAYS
START_VALUE = 10_000.0  # initial value of the `asset_paths`
BLOCKS = (3, 8)  # number of blocks per scenario (inclusive)
MIN_BLOCK_FRAC = 0.05  # smallest block = 5% of the window
REPRESENTATIVE_PCTS = (0, 25, 50, 75, 100)
FIT_PCTS = (10, 25, 50, 75, 90)
MAX_BINS = 15
EQUALITY_POINTS = 101


def market(body: dict) -> tuple[dict, pd.DataFrame, pd.DataFrame, dict]:
    """(backtest request, raw prices, aligned prices, backtest portfolio) from the request."""
    bb, prices, px, ports = swr.market({**body, "portfolios": [body["portfolio"]]})
    return bb, prices, px, ports[0]


def contributions(n: int, body: dict) -> np.ndarray:
    """Contribution at the end of each session k = 1..n: continuous growth, in real terms with `inflation_adjusted`."""
    growth = 1 + body["annual_contribution_growth_rate"] / 100
    return body["starting_annual_contribution"] / TD * growth ** (np.arange(n) / TD)


def window_returns(px: pd.DataFrame, port: dict, bb: dict, starts: np.ndarray, n: int, real: bool) -> np.ndarray:
    """(scenarios, n) daily returns of each window, simulated from its start."""
    infl = px["INFLATION"]
    out = np.empty((len(starts), n))
    for j, s in enumerate(starts):
        sl = slice(int(s), int(s) + n + 1)
        twr = bt.simulate(px.iloc[sl], port, bb, infl.iloc[sl])["twr"]
        if real:
            twr = twr / infl.iloc[sl]
        out[j] = twr.pct_change().to_numpy()[1:]
    return out


def cagr_of(rets: np.ndarray) -> np.ndarray:
    """CAGR (fraction) per row; the order of the returns does not matter."""
    return np.prod(1 + rets, axis=-1) ** (TD / rets.shape[-1]) - 1


def adjust(rets: np.ndarray, adj_pct: np.ndarray) -> np.ndarray:
    """Constant daily factor that moves the window's CAGR by `adj_pct` percentage points."""
    c0 = cagr_of(rets)
    f = ((1 + c0 + adj_pct / 100) / (1 + c0)) ** (1 / TD)
    return (1 + rets) * f[:, None] - 1


def values(rets: np.ndarray, c: np.ndarray, path: bool = False) -> np.ndarray:
    """Account value, `v[k+1] = v[k]·(1+r[k]) + c[k]`, from $0. `path` returns the whole (scenarios, n)."""
    v = np.zeros(len(rets))
    out = np.empty(rets.shape) if path else None
    for k in range(rets.shape[1]):
        v = v * (1 + rets[:, k]) + c[k]
        if path:
            out[:, k] = v
    return out if path else v


def mwrr(final: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Yearly IRR (%) by bisection: `Σ c_k (1+m)^((n−k)/252) = final value`, one per scenario."""
    n = len(c)
    t = (n - np.arange(1, n + 1)) / TD
    lo, hi = np.full(len(final), -0.99), np.full(len(final), 100.0)
    for _ in range(100):
        mid = (lo + hi) / 2
        gap = (c * np.exp(t * np.log1p(mid)[:, None])).sum(axis=1) - final
        lo, hi = np.where(gap < 0, mid, lo), np.where(gap < 0, hi, mid)
    return (lo + hi) / 2 * 100


def draw_blocks(rng: np.random.Generator, n: int, blocks: tuple[int, int] = BLOCKS,
                min_frac: float = MIN_BLOCK_FRAC) -> tuple[list[tuple[int, int]], bool]:
    """Blocks (start, end) of the window in shuffled order and whether the original order came out."""
    k = int(rng.integers(blocks[0], blocks[1] + 1))
    least = math.ceil(n * min_frac)
    free = n - k * least  # what is left after the minimum size, split at random
    cuts = np.sort(rng.integers(0, free + 1, k - 1))
    sizes = np.diff(np.r_[0, cuts, free]) + least
    edges = np.r_[0, np.cumsum(sizes)]
    order = rng.permutation(k)
    return [(int(edges[j]), int(edges[j + 1])) for j in order], bool((order == np.arange(k)).all())


def block_index(blocks: list[tuple[int, int]]) -> np.ndarray:
    return np.concatenate([np.arange(a, b) for a, b in blocks])


def draw(rng: np.random.Generator, count: int, rows: int, n: int, body: dict) -> list[dict]:
    """Draw per scenario: own seed, window start, blocks and CAGR adjustment."""
    out = []
    for seed in rng.integers(0, 2**31 - 1, count):
        r = np.random.default_rng(int(seed))
        start = int(r.integers(0, rows - n))  # window [start, start+n] fits in the `rows` price rows
        blocks, original = draw_blocks(r, n)
        adj = 0.0
        if body.get("cagr_variation_enabled"):
            v = float(body.get("cagr_variation_pct_points") or 0)
            adj = float(r.uniform(-v, v))
        out.append({"scenario_seed": int(seed), "source_start_index": start, "blocks": blocks, "block_count": len(blocks),
                    "original_block_order": original, "cagr_adjustment_pct_points": adj})
    return out


def scenarios(rets: np.ndarray, order: np.ndarray, adj: np.ndarray, body: dict) -> dict:
    """Metrics of scenarios with the returns `rets` (in original order) and the permutation `order` (scenarios × n)."""
    n = rets.shape[1]
    c = contributions(n, body)
    shuffled = np.take_along_axis(adjust(rets, adj), order, axis=1)
    final = values(shuffled, c)
    cagr = cagr_of(rets) * 100 + adj
    m = mwrr(final, c)
    return {"cagr_pct": cagr, "mwrr_pct": m, "sequence_drag_pct_points": m - cagr, "ending_value": final,
            "total_contributions": np.full(len(rets), c.sum())}


def _pcts(x: np.ndarray) -> dict:
    p = np.percentile(x, [0, 10, 25, 50, 75, 90, 100])
    return dict(zip(("minimum", "p10", "p25", "median", "p75", "p90", "maximum"), map(float, p)))


def fit_windows(count: int) -> tuple[int, int]:
    """(size, step) of the rolling window: 10% of the scenarios (minimum 10), step of 2%."""
    return min(count, max(10, math.ceil(count * 0.10))), max(1, round(count * 0.02))


def summarize(sc: list[dict], body: dict) -> dict:
    """Aggregates from a list of scenarios: summary and bins of the drag, `fit_points`,
    `equality_line` and the choice of representatives (`scenario`, `percentile_pct`)."""
    n = body["horizon_years"] * TD
    drag = np.array([s["sequence_drag_pct_points"] for s in sc])
    cagr = np.array([s["cagr_pct"] for s in sc])
    mw = np.array([s["mwrr_pct"] for s in sc])
    end = np.array([s["ending_value"] for s in sc])
    count = len(sc)

    summary = {**_pcts(drag), "mean": float(drag.mean()), "positive_pct": float((drag > 0).mean() * 100)}
    nb = min(MAX_BINS, math.ceil(math.sqrt(count)))
    edges = np.linspace(drag.min(), drag.max(), nb + 1)
    bins = [{"lower": float(a), "upper": float(b), "count": int(k)}
            for a, b, k in zip(edges[:-1], edges[1:], np.histogram(drag, edges)[0])]

    order = np.argsort(cagr, kind="stable")
    cs, ms, es = cagr[order], mw[order], end[order]
    w, step = fit_windows(count)
    starts = list(range(0, count - w + 1, step))
    if starts[-1] != count - w:  # no partial window at the edge: the last window touches the end
        starts.append(count - w)
    fit = []
    for a in starts:
        sl = slice(a, a + w)
        row = {"count": w, "x_value": float(np.median(cs[sl])), "x_min": float(cs[sl][0]), "x_max": float(cs[sl][-1])}
        row.update({f"mwrr_p{q}": float(np.percentile(ms[sl], q)) for q in FIT_PCTS})
        row.update({f"ending_value_p{q}": float(np.percentile(es[sl], q)) for q in FIT_PCTS})
        fit.append(row)

    c = contributions(n, body)
    t = (n - np.arange(1, n + 1)) / TD
    grid = np.linspace(cagr.min(), cagr.max(), EQUALITY_POINTS)
    equality = [{"cagr_pct": float(g), "ending_value": float((c * (1 + g / 100) ** t).sum())} for g in grid]

    by_drag = np.argsort(drag, kind="stable")
    reps = [{"percentile_pct": float(q), "scenario": sc[int(by_drag[round(q / 100 * (count - 1))])]["scenario"]}
            for q in REPRESENTATIVE_PCTS]
    return {"distribution_summary": summary, "distribution_bins": bins, "fit_points": fit, "equality_line": equality,
            "representatives": reps}


def _ts(index: pd.DatetimeIndex) -> list[int]:
    return [int(t.timestamp()) for t in index]


def representative(rets: np.ndarray, blocks: list[tuple[int, int]], adj: float, row: dict, index: pd.DatetimeIndex,
                   start: int, body: dict) -> dict:
    """Representative scenario: account path (DCA) and growth of $10,000, shuffled × original order."""
    n = len(rets)
    c = contributions(n, body)
    r = adjust(rets[None], np.array([adj]))[0]
    shuffled = r[block_index(blocks)]
    dca = values(shuffled[None], c, path=True)[0]

    def growth(x: np.ndarray) -> list[float]:
        return [round(float(v), 2) for v in START_VALUE * np.r_[1.0, np.cumprod(1 + x)]]

    return {**row, "dca_paths": [_ts(index[start + 1:start + n + 1]), [round(float(v), 2) for v in dca],
                                 [round(float(v), 2) for v in np.cumsum(c)]],
            "asset_paths": [_ts(index[start:start + n + 1]), growth(shuffled), growth(r)]}


@checked
def run(body: dict) -> dict:
    """Full response. A null `seed` becomes a drawn seed (returned in `seed_used`)."""
    bb, prices, px, port = market(body)
    meta = bt.metadata(bb, prices, px, sorted(port["allocation"]))
    n = int(body["horizon_years"]) * TD
    count = int(body["scenario_count"])
    if len(px) - 1 < n:
        raise ValueError(f"history of {len(px) - 1} sessions is shorter than the horizon of {n}")
    seed = body.get("seed")
    seed = int(np.random.SeedSequence().entropy % 2**31) if seed is None else int(seed)
    drawn = draw(np.random.default_rng(seed), count, len(px), n, body)
    starts = np.array([d["source_start_index"] for d in drawn])
    rets = window_returns(px, port, bb, starts, n, bool(body.get("inflation_adjusted")))
    order = np.stack([block_index(d["blocks"]) for d in drawn])
    adj = np.array([d["cagr_adjustment_pct_points"] for d in drawn])
    m = scenarios(rets, order, adj, body)
    rows = [{"scenario": i + 1, "source_start_date": px.index[d["source_start_index"]].strftime("%Y-%m-%d"),
             "source_end_date": px.index[d["source_start_index"] + n].strftime("%Y-%m-%d"),
             "source_start_index": d["source_start_index"], "scenario_seed": d["scenario_seed"],
             "block_count": d["block_count"], "original_block_order": d["original_block_order"],
             "cagr_adjustment_pct_points": d["cagr_adjustment_pct_points"],
             **{k: float(m[k][i]) for k in ("cagr_pct", "mwrr_pct", "sequence_drag_pct_points", "ending_value",
                                            "total_contributions")}} for i, d in enumerate(drawn)]
    agg = summarize(rows, body)
    reps = []
    for rep in agg.pop("representatives"):
        i = rep["scenario"] - 1
        reps.append(representative(rets[i], drawn[i]["blocks"], drawn[i]["cagr_adjustment_pct_points"],
                                   {**rows[i], "percentile_pct": rep["percentile_pct"]}, px.index,
                                   drawn[i]["source_start_index"], body))
    return {"status": "ok", "target_currency": meta["target_currency"], "currency_usage": meta["currency_usage"],
            "inflation_adjusted": bool(body.get("inflation_adjusted")), "start_date": px.index[0].strftime("%Y-%m-%d"),
            "end_date": px.index[-1].strftime("%Y-%m-%d"), "limiting_ticker": meta["limiting_ticker"],
            "horizon_years": body["horizon_years"], "scenario_count": count, "seed_used": seed,
            "portfolio_name": body["portfolio"].get("name", "Portfolio"), "representative_starting_value": START_VALUE,
            "scenarios": rows, **agg, "representative_scenarios": reps, "errors": []}
