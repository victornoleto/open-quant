"""Multi Signal Tree: regression tree over several signals to predict a future metric.

Rules:
- signals and future metric as in the Signal Analyzer; `Volatility` = population standard deviation (ddof 0) of
  the daily returns over the last N sessions × √252, in %;
- threshold candidates per feature, on the node's subset: `np.quantile(x, linspace(0, 1, 34))` (step 1/33,
  linear); x ≤ t goes left; each side needs ≥ ceil(min_leaf_pct% · N) samples (N of the whole training set);
- MSE criterion with COMP: SSE of log(1 + r) around the mean; MAE: absolute deviations around the median;
  best-first growth up to `max_leaves`: expands the leaf with the highest gain ÷ n of the node; ids in creation
  order;
- displayed mean (COMP) = geometric mean of the node's returns; CAGR = (1+g)^(252/h) − 1;
- `train_split_date`: training = dates ≤ split, test = the rest (only the 1st forward trains the tree); leaf
  prediction: compound mean (COMP), mean (ARITH) or median (MAE); secondary forwards are only reported;
- importance = SSE reduction per feature, normalized; training metrics with each leaf's COMP prediction.
Test, MAE, ARITH and cross-validation: see the functions below.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from oq_tools.tactical.signal import expression, forward, forward_moments, sample_dates, window_dates
from oq_tools.core.tickers import series as ticker_series
from oq_tools.core.validate import checked

QUANTILES = np.linspace(0, 1, 34)


def signal(s: dict) -> pd.Series:
    return expression(s)


def _cost(y: np.ndarray, criterion: str) -> float:
    """Node impurity: MSE = SSE around the mean; MAE = sum of absolute deviations around the median. With COMP,
    `y` already arrives as log(1 + r)."""
    if not len(y):
        return 0.0
    if criterion == "MAE":
        return float(np.abs(y - np.median(y)).sum())
    return float(((y - y.mean()) ** 2).sum())


def _geo(y: np.ndarray) -> float:
    return float(np.expm1(np.log1p(y / 100).mean()) * 100)


def best_split(X: np.ndarray, y: np.ndarray, min_leaf: int, criterion: str = "MSE"):
    """(gain, feature, threshold) of the best split, or None."""
    base, best = _cost(y, criterion), None
    for j in range(X.shape[1]):
        x = X[:, j]
        for t in np.unique(np.quantile(x, QUANTILES)):
            m = x <= t
            k = int(m.sum())
            if k < min_leaf or len(y) - k < min_leaf:
                continue
            gain = base - _cost(y[m], criterion) - _cost(y[~m], criterion)
            if best is None or gain > best[0]:
                best = (gain, j, float(t))
    return best


def grow(X: np.ndarray, target: np.ndarray, max_leaves: int, min_leaf: int, criterion: str,
         extra: np.ndarray | None = None):
    """Grows the tree up to `max_leaves`, always expanding the leaf with the highest gain per sample (gain ÷ n of the
    node; tie: lower id). Returns (nodes, importance per feature); each node carries the mask of the training rows
    and, if `extra` (test X) is given, that of the test rows in `tmask`."""
    n = len(target)
    nodes = [{"id": 0, "depth": 0, "mask": np.ones(n, bool)}]
    if extra is not None:
        nodes[0]["tmask"] = np.ones(len(extra), bool)
    importance = np.zeros(X.shape[1])
    cand = {0: best_split(X, target, min_leaf, criterion)}  # leaves still expandable → best split
    leaves = 1
    while leaves < max_leaves:
        ok = [i for i, sp in cand.items() if sp is not None]
        if not ok:
            break
        i = max(ok, key=lambda k: (cand[k][0] / nodes[k]["mask"].sum(), -k))
        gain, j, t = cand.pop(i)
        node, m = nodes[i], nodes[i]["mask"]
        importance[j] += gain
        node.update(feature=j, threshold=t)
        for side, keep in (("left", X[:, j] <= t), ("right", X[:, j] > t)):
            child = {"id": len(nodes), "depth": node["depth"] + 1, "mask": m & keep}
            if extra is not None:
                child["tmask"] = node["tmask"] & ((extra[:, j] <= t) if side == "left" else (extra[:, j] > t))
            node[side] = child["id"]
            nodes.append(child)
            cand[child["id"]] = best_split(X[child["mask"]], target[child["mask"]], min_leaf, criterion)
        leaves += 1
    return nodes, importance


@checked(required=("signals", "forwards"))
def run(body: dict) -> dict:
    sigs, fwds = body["signals"], body["forwards"]
    criterion, mode = body.get("criterion", "MSE"), body.get("averaging_mode", "COMP")
    if criterion not in ("MSE", "MAE"):
        raise NotImplementedError(f"multi-tree: criterion {criterion}")
    if mode not in ("COMP", "ARITH"):
        raise NotImplementedError(f"multi-tree: averaging_mode {mode}")
    cols = {i: signal(s) for i, s in enumerate(sigs)} | {f"y{k}": forward(f) for k, f in enumerate(fwds)}
    for k, f in enumerate(fwds):
        if f["metric"] == "VOLATILITY":
            cols[f"a{k}"], cols[f"b{k}"] = forward_moments(f)
    df = pd.concat(cols, axis=1)
    data = df.loc[sample_dates(df.index, body)].dropna()
    if len(data) < 2:
        raise ValueError(f"no data in the window: {len(data)} observation(s) with the signal and the forward metric")
    split = body.get("train_split_date")
    is_train = (data.index <= pd.Timestamp(split)) if split else np.ones(len(data), bool)
    fcols = [f"y{k}" for k in range(len(fwds))]
    X, Y = data[list(range(len(sigs)))].to_numpy(), data[fcols].to_numpy()
    Xtr, Ytr, Xte, Yte = X[is_train], Y[is_train], X[~is_train], Y[~is_train]
    mom = {k: data[[f"a{k}", f"b{k}"]].to_numpy() for k, f in enumerate(fwds) if f["metric"] == "VOLATILITY"}
    Mtr, Mte = {k: v[is_train] for k, v in mom.items()}, {k: v[~is_train] for k, v in mom.items()}
    y, comp = Ytr[:, 0], mode == "COMP"
    target = np.log1p(y / 100) if comp else y
    n, h = len(y), int(fwds[0]["horizon_days"])
    names = [s["name"] for s in sigs]
    hyper = {"criterion": criterion, "averaging_mode": mode}
    pct, leaves_cap = body.get("min_leaf_pct", 10), body.get("max_leaves", 4)
    if body.get("cv_folds"):
        leaves_cap, pct = cross_validate(Xtr, target, body, h)
    hyper |= {"max_leaves": leaves_cap, "min_leaf_pct": pct, "train_samples": n, "test_samples": len(Yte)}
    if body.get("cv_folds"):
        hyper |= {"cv_folds": body["cv_folds"], "purge_days": body.get("purge_days")}
    min_leaf = math.ceil(pct / 100 * n)
    has_test = len(Yte) > 0
    nodes, importance = grow(Xtr, target, leaves_cap, min_leaf, criterion, Xte if has_test else None)

    def leaf_pred(v: np.ndarray) -> float:
        """Leaf prediction (in %): COMP = compound mean; ARITH = mean; MAE = median."""
        t = np.log1p(v / 100) if comp else v
        c = float(np.median(t) if criterion == "MAE" else t.mean())
        return float(np.expm1(c) * 100) if comp else c

    def fwd_stats(Yv: np.ndarray, Mv: dict, mask: np.ndarray, k: int):
        """(mean, CAGR) of forward k over the rows `mask`; None if empty. RETURN: compound (COMP) or arithmetic mean
        and CAGR always from the compound one; VOLATILITY: standard deviation of all pooled daily returns × √252."""
        v = Yv[mask, k]
        if not len(v):
            return None, None
        if fwds[k]["metric"] == "RETURN":
            g = _geo(v)
            return (g if comp else float(v.mean())), ((1 + g / 100) ** (252 / int(fwds[k]["horizon_days"])) - 1) * 100
        if k in Mv:
            m1, m2 = Mv[k][mask].mean(axis=0)
            return float(np.sqrt(m2 - m1 ** 2) * np.sqrt(252) * 100), None
        return float(v.mean()), None

    pred, tpred = np.zeros(n), np.zeros(len(Yte))
    out_nodes, out_leaves = [], []
    paths = {0: []}
    for nd in nodes:
        m, leaf = nd["mask"], "feature" not in nd
        tm = nd["tmask"] if has_test else np.zeros(0, bool)
        p = leaf_pred(y[m])
        if leaf:
            pred[m] = p
            if has_test:
                tpred[tm] = p
        else:
            label = f"{names[nd['feature']]} {{}} {nd['threshold']:g}"
            paths[nd["left"]] = paths[nd["id"]] + [label.format("≤")]
            paths[nd["right"]] = paths[nd["id"]] + [label.format(">")]
        tr = [fwd_stats(Ytr, Mtr, m, k) for k in range(len(fwds))]
        te = [fwd_stats(Yte, Mte, tm, k) for k in range(len(fwds))]
        out_nodes.append({"id": nd["id"], "depth": nd["depth"], "is_leaf": leaf,
                          "feature": None if leaf else names[nd["feature"]], "op": None if leaf else "≤",
                          "threshold": None if leaf else nd["threshold"],
                          "left": nd.get("left"), "right": nd.get("right"), "n_train": int(m.sum()),
                          "pred_train": p if leaf else None,
                          "fwd_train_means": [a for a, _ in tr], "fwd_test_means": [a for a, _ in te],
                          "fwd_train_cagr": [c for _, c in tr], "fwd_test_cagr": [c for _, c in te]})
        if leaf:
            out_leaves.append({"id": nd["id"], "depth": nd["depth"], "path": " ∧ ".join(paths[nd["id"]]),
                               "n_train": int(m.sum()), "n_test": int(tm.sum()) if has_test else None,
                               "forwards": [{"train_mean": a, "test_mean": b, "train_cagr": c, "test_cagr": d}
                                            for (a, c), (b, d) in zip(tr, te)]})
    out_leaves.sort(key=lambda lf: lf["id"])
    total = importance.sum()

    def metrics(yv: np.ndarray, pv: np.ndarray) -> dict:
        res = yv - pv
        return {"r2": float(1 - (res ** 2).sum() / ((yv - yv.mean()) ** 2).sum()),
                "rmse": float(np.sqrt((res ** 2).mean())), "mae": float(np.abs(res).mean())}

    d = lambda i: data.index[is_train][i].strftime("%Y-%m-%d")
    dt = lambda i: data.index[~is_train][i].strftime("%Y-%m-%d") if has_test else ""
    first = data.index[0].strftime("%Y-%m-%d")
    return {"strategy_start_date": first, "train_start_date": d(0), "train_end_date": d(-1),
            "test_start_date": dt(0), "test_end_date": dt(-1), "hyperparams": hyper,
            "features": names, "importances": (importance / total if total else importance).tolist(),
            "leaves": out_leaves, "nodes": out_nodes,
            "metrics": {"train": metrics(y, pred)} | ({"test": metrics(Yte[:, 0], tpred)} if has_test else {}),
            "formats": ["percent"] * len(fwds), "errors": []} | window_dates(df.index, body)


def _leaf_values(nodes, target, n_pred: int, criterion: str) -> np.ndarray:
    """Prediction (in target space) of each row of `extra`, by the leaf it falls into."""
    pred = np.zeros(n_pred)
    for nd in nodes:
        if "feature" not in nd and nd["tmask"].any():
            t = target[nd["mask"]]
            pred[nd["tmask"]] = np.median(t) if criterion == "MAE" else t.mean()
    return pred


def cross_validate(X: np.ndarray, target: np.ndarray, body: dict, horizon: int) -> tuple[int, float]:
    """Picks (max_leaves, min_leaf_pct) from the grid by cross-validation over blocks contiguous in time.

    K contiguous blocks of rows, each used for validation once; `purge_days` removes from the fold's training set
    the rows (sampled rows, not days) within `purge_days` rows of the block, on both sides;
    `min_leaf` = ceil(pct · n of the fold's training set); error = mean, across
    folds, of the squared (MSE) or absolute (MAE) error of the leaf prediction in target space; tie: the first pair
    of the grid (max_leaves outer). Without `purge_days`, the longest horizon is used."""
    n, k = len(target), int(body["cv_folds"])
    purge = int(body.get("purge_days") or horizon)
    criterion = body.get("criterion", "MSE")
    grid_l = body.get("grid_max_leaves") or [body.get("max_leaves", 4)]
    grid_p = body.get("grid_min_leaf_pct") or [body.get("min_leaf_pct", 10)]
    cuts = np.linspace(0, n, k + 1).astype(int)
    folds = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        keep = np.r_[0:max(a - purge, 0), min(b + purge, n):n].astype(int)
        folds.append((keep, np.arange(a, b)))
    best = None
    for ml in grid_l:
        for pct in grid_p:
            errs = []
            for keep, val in folds:
                nodes, _ = grow(X[keep], target[keep], int(ml), math.ceil(pct / 100 * len(keep)), criterion, X[val])
                res = target[val] - _leaf_values(nodes, target[keep], len(val), criterion)
                errs.append(np.abs(res).mean() if criterion == "MAE" else (res ** 2).mean())
            score = float(np.mean(errs))
            if best is None or score < best[0]:
                best = (score, ml, pct)
    return best[1], best[2]
