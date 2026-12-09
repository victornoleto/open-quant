"""Symphony robustness: how much a symphony's result depends on the exact windows, thresholds and branches of its tree,
and on the one history it was fitted to.

Ported from the legacy backtester (tactical-backtester, `tbt/robust.py`: `perturb_overrides`, `synthetic_test`; and the
`overrides` and `force` of `tbt/composer.py`). The legacy interpreter took `overrides={node_id: {...}}`; here every
variant is a deep copy of the tree with the value changed, run by the `Symphony` as it is, so the caller's tree is
never touched and a node needs no `id` (nodes are addressed by their path: the tuple of `children` indices from the
root, `()` for the root itself).

Three tests, each a metric (`metric(SimResult) -> float`, the annual Sharpe of the gross curve by default) over a set
of trees:
- `perturbation_test`: every window and every fixed threshold of the tree moved by ±`window` / ±`threshold` (a fraction,
  `mode="grid"`: one parameter at a time, down and up; `mode="sample"`: `n` variants with every parameter drawn at the
  same time, uniform in the band, from `seed`). A window becomes `max(2, round(w * f))`; a threshold `v * f`, or
  `v ± rsi_points` for an RSI condition. Known limit, as in the legacy code: a threshold of 0 stays 0 (it is a
  percentage of itself), except on RSI. Windows are read and written in the field the interpreter reads;
- `ablation_test`: each `if` branch (not the `else`) cut out, one at a time. `replace="else"` removes the branch, so its
  days fall to the next condition or to the `else` (on an `if` with two children, exactly "take the `else`");
  `replace="cash"` empties it (weight 0, idle cash) or holds `cash` (a ticker) in it. `delta` is the metric minus the
  original's: negative means the branch helped. The greedy search of the legacy study is built on `ablate`, in the
  study;
- `synthetic_test`: block bootstrap of the daily returns of the tree's tickers (whole rows, so the correlation between
  them is kept) and the rule run again on each path, not the resampled curve. Blocks of fixed size drawn without
  wrap-around (`scheme="moving"`) or of geometric size (`"stationary"`, the Politis-Romano bootstrap of
  `oq_tools.validation.bootstrap`). The path restarts from the first real prices, the day-0 return being 0, so a block
  as long as the history reproduces it. Sessions are the ones every ticker has: indicators warm up inside the path.
  Every tree runs on the same path (a paired comparison): a blend is a `wt-cash-equal` root over the trees, buy and
  hold a root with one `asset`.

Every comparison runs over common sessions, from the latest first ready day among the trees compared: a longer window
would otherwise start later and a shorter one earlier, and the metric would change with the period and not with the
rule (an ablated branch that was never taken would not give the same result).

Left out: the bootstrap of a curve, PBO, SPA and the permutation test (`oq_tools.validation`), the greedy ablation, and
the comparison after tax of buy and hold (the study passes `tax_rate` and its own metric). `symphony.run` repeats ~8
lines of this module's `_simulate` and was not changed to use it (its output is snapshot-tested).
"""

from __future__ import annotations

import copy
import math
from collections.abc import Callable, Iterator

import numpy as np
import pandas as pd

from oq_tools.core.sim import SimResult, simulate
from oq_tools.tactical.symphony import Symphony, _whole, _window
from oq_tools.validation.bootstrap import stationary_indices
from oq_tools.validation.sharpe import sharpe

Metric = Callable[[SimResult], float]
MODES, SCHEMES, REPLACES = ("grid", "sample"), ("moving", "stationary"), ("else", "cash")


def sharpe_metric(res: SimResult) -> float:
    """Annual Sharpe of the gross curve (`oq_tools.validation.sharpe.sharpe`)."""
    return sharpe(res.gross.equity.pct_change().dropna())


# ---------------------------------------------------------------- one tree over the prices
def _prepare(tree: dict, prices: pd.DataFrame) -> tuple[Symphony, pd.DataFrame, pd.Timestamp]:
    sym = Symphony(tree)
    weights = sym.weights(prices)
    ready = weights.index[sym.ready.to_numpy()]
    if not len(ready):
        raise ValueError("the tree has no session where every condition and score is defined: shorten a window or "
                         "lengthen the prices")
    return sym, weights, ready[0]


def _simulate(prepared, prices: pd.DataFrame, start, opens, execution: str, cost: float, tax_rate: float) -> SimResult:
    sym, weights, first = prepared
    closes = prices.loc[weights.index]
    if execution == "next_open" and opens is None:
        raise ValueError("execution='next_open' needs `opens` (open prices, same tickers as `prices`)")
    start = first if start is None else max(pd.Timestamp(start), first)
    idx = closes.loc[start:].index
    return simulate(weights, closes if opens is None else opens.reindex(closes.index), closes, start=start,
                    exec=execution, cost=cost, tax_rate=tax_rate, **sym.sim_kwargs(execution, idx))


def first_ready(tree: dict, prices: pd.DataFrame) -> pd.Timestamp:
    """First session where every condition and score of the tree is defined (`ValueError` if there is none)."""
    return _prepare(tree, prices)[2]


def simulate_tree(tree: dict, prices: pd.DataFrame, *, opens: pd.DataFrame | None = None, start=None,
                  execution: str = "close", cost: float = 0.0, tax_rate: float = 0.0) -> SimResult:
    """The tree traded over `prices` (adjusted closes, one column per ticker), from the later of `start` and its first
    ready session. `cost` and `tax_rate` are fractions. Offline: the market database is not read."""
    return _simulate(_prepare(tree, prices), prices, start, opens, execution, cost, tax_rate)


def _scores(named: list[tuple[str, dict]], prices: pd.DataFrame, metric: Metric, *, start=None, opens=None,
            execution: str = "close", cost: float = 0.0, tax_rate: float = 0.0) -> list[float]:
    """The metric of each tree, all over the same sessions: from the latest first ready day (or `start`)."""
    prepared = [_prepare(t, prices) for _, t in named]
    common = max([p[2] for p in prepared] + ([] if start is None else [pd.Timestamp(start)]))
    return [float(metric(_simulate(p, prices, common, opens, execution, cost, tax_rate))) for p in prepared]


def _table(named: list[tuple[str, dict]], prices, metric: Metric, **sim) -> pd.DataFrame:
    scores = _scores(named, prices, metric, **sim)
    return pd.DataFrame({"metric": scores, "delta": [s - scores[0] for s in scores]}, index=[n for n, _ in named])


# ---------------------------------------------------------------- addressing nodes
def _walk(node: dict, path: tuple = ()) -> Iterator[tuple[tuple, dict]]:
    yield path, node
    for i, child in enumerate(node.get("children") or []):
        yield from _walk(child, (*path, i))


def _node(tree: dict, path: tuple) -> dict:
    node = tree
    for i in path:
        kids = node.get("children") or []
        if not isinstance(i, int) or not 0 <= i < len(kids):
            raise ValueError(f"no node at path {path!r} in the tree: {i!r} is not a child index there")
        node = kids[i]
    return node


def _name(path: tuple) -> str:
    return "/".join(map(str, path)) or "root"


# ---------------------------------------------------------------- perturbation
def _window_field(node: dict, prefix: str) -> str | None:
    """The field `symphony._window` reads for `prefix`, as a key (`a.b` is the `b` inside the `a` object)."""
    for key in (f"{prefix}-window-days", f"{prefix}-fn-params"):
        v = node.get(key)
        if isinstance(v, dict):
            if v.get("window") not in (None, ""):
                return f"{key}.window"
        elif v not in (None, ""):
            return key
    return None


def _read(node: dict, key: str):
    outer, _, inner = key.partition(".")
    return (node.get(outer) or {}).get(inner) if inner else node.get(outer)


def parameters(tree: dict) -> list[dict]:
    """What `perturbation_test` can move, in pre-order: `{path, key, kind, value, rsi}` with `kind` "window" (the
    window of a condition side, of a `filter` or of a `wt-inverse-vol`, when it is at least 2 and the function uses
    one) or "threshold" (the fixed number a condition compares with); `rsi` marks an RSI threshold."""
    out = []

    def add(path, key, kind, value, rsi=False):
        out.append({"path": path, "key": key, "kind": kind, "value": float(value), "rsi": rsi})

    for path, n in _walk(tree):
        step = n.get("step")
        if step == "if-child" and not n.get("is-else-condition?"):
            for side in ("lhs", "rhs"):
                no_window = (side == "rhs" and n.get("rhs-fixed-value?")) or n.get(f"{side}-fn") == "current-price"
                key = None if no_window else _window_field(n, side)
                if key and _whole(_read(n, key)) >= 2:
                    add(path, key, "window", _whole(_read(n, key)))
            if n.get("rhs-fixed-value?"):
                try:
                    add(path, "rhs-val", "threshold", float(n["rhs-val"]), n.get("lhs-fn") == "relative-strength-index")
                except (TypeError, ValueError):
                    pass  # the interpreter rejects it with its own message
        elif step == "filter" and n.get("sort-by-fn") != "current-price":
            key = "sort-by-fn-params.window" if _read(n, "sort-by-fn-params.window") else "sort-by-window-days"
            if _whole(_read(n, key)) >= 2:
                add(path, key, "window", _whole(_read(n, key)))
        elif step == "wt-inverse-vol" and _whole(n.get("window-days")) >= 2:
            add(path, "window-days", "window", _whole(n["window-days"]))
    return out


def perturb(tree: dict, changes: dict[tuple[tuple, str], float]) -> dict:
    """A copy of `tree` with each `(path, key)` set to its new value; the tree itself is not changed."""
    out = copy.deepcopy(tree)
    for (path, key), value in changes.items():
        node = _node(out, path)
        outer, _, inner = key.partition(".")
        (node[outer] if inner else node)[inner or outer] = value
    return out


def _moved(p: dict, u: float, window: float, threshold: float, rsi_points: float | None) -> float:
    """New value of parameter `p` for a position `u` in [-1, 1] of the band."""
    if p["kind"] == "window":
        return max(2, round(p["value"] * (1 + u * window)))
    return p["value"] + u * rsi_points if p["rsi"] and rsi_points is not None else p["value"] * (1 + u * threshold)


def variants(tree: dict, *, mode: str = "sample", n: int = 100, window: float = 0.20, threshold: float = 0.25,
             rsi_points: float | None = 5.0, seed: int = 0) -> list[tuple[str, dict]]:
    """`(label, tree)` perturbed copies. `grid`: each parameter alone at -k and +k (2 per parameter). `sample`: `n`
    copies with every parameter drawn at once, from `seed`. Defaults are the legacy study's: 20% on windows, 25% on
    thresholds, 5 points on an RSI threshold (`rsi_points=None`: a percentage like the others)."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}: got {mode!r}")
    if n < 1:
        raise ValueError(f"n must be at least 1: got {n!r}")
    params = parameters(tree)
    if not params:
        raise ValueError("the tree has no window or fixed threshold to perturb")
    band = (window, threshold, rsi_points)
    if mode == "grid":
        out = []
        for p in params:
            for u in (-1.0, 1.0):
                new = _moved(p, u, *band)
                out.append((f"{_name(p['path'])} {p['key']} {p['value']:g}->{new:g}",
                            perturb(tree, {(p["path"], p["key"]): new})))
        return out
    rng = np.random.default_rng(seed)
    return [(f"sample {i}", perturb(tree, {(p["path"], p["key"]): _moved(p, u, *band)
                                           for p, u in zip(params, rng.uniform(-1, 1, len(params)))}))
            for i in range(n)]


def perturbation_test(tree: dict, prices: pd.DataFrame, *, metric: Metric = sharpe_metric, mode: str = "sample",
                      n: int = 100, window: float = 0.20, threshold: float = 0.25, rsi_points: float | None = 5.0,
                      seed: int = 0, **sim) -> pd.DataFrame:
    """The metric of the tree ("original", first) and of each `variants` copy over the same sessions; `delta` is the
    metric minus the original's. `sim`: `opens`, `start`, `execution`, `cost`, `tax_rate` (`simulate_tree`)."""
    named = [("original", tree), *variants(tree, mode=mode, n=n, window=window, threshold=threshold,
                                           rsi_points=rsi_points, seed=seed)]
    return _table(named, prices, metric, **sim)


# ---------------------------------------------------------------- ablation
def _if_branches(tree: dict) -> Iterator[tuple[tuple, int]]:
    for path, n in _walk(tree):
        if n.get("step") == "if":
            for i, k in enumerate(n.get("children") or []):
                if not k.get("is-else-condition?"):
                    yield path, i


def ablate(tree: dict, path: tuple, branch: int, *, replace: str = "else", cash: str | None = None) -> dict:
    """A copy of `tree` without branch `branch` of the `if` at `path`: removed (`replace="else"`, its days go to the
    next condition or the `else`) or emptied (`"cash"`: weight 0, or `cash` (a ticker) held in it)."""
    if replace not in REPLACES:
        raise ValueError(f"replace must be one of {REPLACES}: got {replace!r}")
    out = copy.deepcopy(tree)
    node = _node(out, path)
    if node.get("step") != "if":
        raise ValueError(f"the node at path {path!r} is not an if: got step {node.get('step')!r}")
    kids = node["children"]
    if not 0 <= branch < len(kids):
        raise ValueError(f"the if at path {path!r} has no branch {branch!r} ({len(kids)} branches)")
    if kids[branch].get("is-else-condition?"):
        raise ValueError(f"branch {branch} of the if at path {path!r} is the else: only conditions are ablated")
    if replace == "else":
        del kids[branch]
    else:
        kids[branch]["children"] = [] if cash is None else [{"step": "asset", "ticker": cash}]
    return out


def ablations(tree: dict, *, replace: str = "else", cash: str | None = None) -> list[tuple[str, dict]]:
    """`(label, tree)` with each `if` condition branch ablated, one at a time, in pre-order."""
    out = [(f"{_name(path)}[{i}] -> {replace}", ablate(tree, path, i, replace=replace, cash=cash))
           for path, i in _if_branches(tree)]
    if not out:
        raise ValueError("the tree has no if branch to ablate")
    return out


def ablation_test(tree: dict, prices: pd.DataFrame, *, replace: str = "else", cash: str | None = None,
                  metric: Metric = sharpe_metric, **sim) -> pd.DataFrame:
    """The metric of the tree ("original", first) and with each branch ablated, over the same sessions; `delta` is the
    metric minus the original's (negative: the branch helped)."""
    return _table([("original", tree), *ablations(tree, replace=replace, cash=cash)], prices, metric, **sim)


# ---------------------------------------------------------------- synthetic markets
def block_indices(m: int, length: int, block: int, rng: np.random.Generator, *, scheme: str = "moving") -> np.ndarray:
    """`length` row indices into a history of `m`, in blocks. `moving`: blocks of `block` rows starting anywhere from
    0 to m - block (no wrap-around), the last cut at `length`. `stationary`: geometric blocks of mean `block`
    (`oq_tools.validation.bootstrap.stationary_indices`)."""
    if scheme not in SCHEMES:
        raise ValueError(f"scheme must be one of {SCHEMES}: got {scheme!r}")
    if block < 1 or (scheme == "moving" and block > m):
        raise ValueError(f"block must be from 1 to the {m} sessions of the history: got {block!r}")
    if scheme == "stationary":
        return stationary_indices(m, length, block, rng)
    starts = rng.integers(0, m - block + 1, size=math.ceil(length / block))
    return (starts[:, None] + np.arange(block)).ravel()[:length]


def synthetic_prices(prices: pd.DataFrame, *, block: int, rng: np.random.Generator, length: int | None = None,
                     scheme: str = "moving", opens: pd.DataFrame | None = None
                     ) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """One synthetic path: the sessions every ticker has, their daily returns resampled in blocks (whole rows) and
    compounded from the first real prices. `length` sessions (default: as many as the history, on its dates; otherwise
    business days from its first date). With `opens`, each day's open/close ratio travels with its return."""
    real = prices.dropna()
    m = len(real)
    if length is not None and length < 2:
        raise ValueError(f"length must be at least 2 sessions: got {length!r}")
    length = m if length is None else length
    idx = block_indices(m, length, block, rng, scheme=scheme)
    ret = real.pct_change().fillna(0.0).to_numpy()[idx]
    dates = real.index if length == m else pd.bdate_range(real.index[0], periods=length)
    path = pd.DataFrame(real.iloc[0].to_numpy() * np.cumprod(1 + ret, axis=0), index=dates, columns=real.columns)
    if opens is None:
        return path, None
    ratio = (opens.reindex(real.index)[real.columns] / real).to_numpy()[idx]
    return path, pd.DataFrame(path.to_numpy() * ratio, index=dates, columns=real.columns)


def synthetic_test(trees: dict[str, dict], prices: pd.DataFrame, *, paths: int = 200, block: int = 20, seed: int = 0,
                   length: int | None = None, scheme: str = "moving", opens: pd.DataFrame | None = None,
                   metric: Metric = sharpe_metric, **sim) -> pd.DataFrame:
    """The metric of each tree on each of `paths` synthetic markets (rows: paths; columns: the names of `trees`),
    every tree run again on the same path, over the same sessions. One generator seeded with `seed` draws all paths
    in order. `sim`: `start`, `execution`, `cost`, `tax_rate` (`simulate_tree`)."""
    if not trees:
        raise ValueError("synthetic_test needs at least one tree")
    if paths < 1:
        raise ValueError(f"paths must be at least 1: got {paths!r}")
    tickers = sorted(set().union(*(Symphony(t).tickers() for t in trees.values())))
    missing = set(tickers) - set(prices.columns)
    if missing:
        raise KeyError(f"missing prices for {sorted(missing)}")
    real = prices[tickers].dropna()
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(paths):
        path, path_opens = synthetic_prices(real, block=block, rng=rng, length=length, scheme=scheme,
                                            opens=None if opens is None else opens[tickers])
        rows.append(_scores(list(trees.items()), path, metric, **{**sim, "opens": path_opens}))
    return pd.DataFrame(rows, columns=list(trees))
