"""Evaluation rules of study composer/000, pure and offline: every function takes DataFrames and trees, none reads the market
store. The interpreter, the simulator, the Sharpe, the Reality Check and the robustness tests are `oq_tools`'; this file
holds only what the study decides: the windows, the execution modes, the sample filters, the cuts and the cohorts.

Window of a symphony: from the later of its first ready session and `common_start` to the last session; the author's last
edit splits it into before = [start, edit) and after = [edit, end]. Execution modes (5 bps a side): `close` (signal and fill
at the close of t, the platform's model), `open` (signal at the close of t, fill at the open of t+1) and `late` (the target
of the previous session traded at the close: one session later than `close`).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import rankdata

from oq_tools.core.relative import relative_equity
from oq_tools.core.sim import simulate
from oq_tools.tactical.symphony import Symphony, norm_ticker
from oq_tools.tactical.symphony_robust import _prepare
from oq_tools.validation.sharpe import sharpe
from oq_tools.validation.spa import reality_check

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
COMMON_START = pd.Timestamp(META["windows"]["common_start"])
COST = META["costs"]["base_bps"] / 1e4
STRESS = tuple(META["costs"]["stress"])
TAX = META["tax"]["rate"]
INITIAL = 10_000.0
MIN_AFTER, MIN_BEFORE = 252, 250
SAMPLE = META["universe"]["decay_sample"]


# ---------------------------------------------------------------- the tree
def n_conditions(tree: dict) -> int:
    """`if` nodes of the tree (each a block of if / else-if / else)."""
    return (tree.get("step") == "if") + sum(n_conditions(c) for c in tree.get("children") or [])


def qqq_tree() -> dict:
    """QQQ bought and held, as a tree, so that the synthetic markets run it on the same paths as a symphony."""
    return {"step": "root", "rebalance": "daily", "children": [{"step": "asset", "ticker": "QQQ"}]}


def suspect(prices: pd.DataFrame) -> frozenset:
    """Tickers with a daily move above 100% in the price used (a split the adjustment missed, a broken series)."""
    return frozenset(prices.columns[(prices.pct_change().abs() > 1.0).any()])


# ---------------------------------------------------------------- one symphony over the prices
def late_kwargs(kw: dict, index: pd.DatetimeIndex) -> dict:
    """The rebalancing arguments of `late`: a periodic symphony's schedule moves one session with its weights."""
    if kw.get("schedule") is None:
        return kw
    pos = np.minimum(index.get_indexer(kw["schedule"]) + 1, len(index) - 1)
    return {**kw, "schedule": index[pos].unique()}


def _run(prep, closes: pd.DataFrame, opens: pd.DataFrame, *, start, end=None, execution: str, cost: float,
         tax: float = 0.0, late: bool = False):
    sym, W, _ = prep
    px = closes.loc[W.index]
    kw = sym.sim_kwargs(execution, px.loc[start:end].index)
    if late:
        W, kw = W.shift(1).fillna(0.0), late_kwargs(kw, px.index)
    return simulate(W, opens.reindex(px.index), px, start=start, end=end, exec=execution, cost=cost, tax_rate=tax,
                    initial=INITIAL, **kw)


def _cagr(eq: pd.Series) -> float:
    years = (eq.index[-1] - eq.index[0]).days / 365.25
    return float((eq.iloc[-1] / eq.iloc[0]) ** (1 / years) - 1) if years > 0 and eq.iloc[0] > 0 else float("nan")


def _liq_cagr(run, index: pd.DatetimeIndex) -> float:
    """CAGR of the capital liquidated after the tax: everything sold at the window's last close."""
    years = (index[-1] - index[0]).days / 365.25
    return float((run.net.liquidation_after_tax / INITIAL) ** (1 / years) - 1) if years > 0 else float("nan")


def _sharpe(r: pd.Series) -> float:
    r = r.dropna()
    return sharpe(r) if len(r) > 1 else float("nan")


def _split(index: pd.DatetimeIndex, start, edit: pd.Timestamp):
    """Sessions before the edit and sessions from it on, inside the window."""
    return index[(index >= start) & (index < edit)], index[(index >= start) & (index >= edit)]


def _qqq_frame(q_close: pd.Series, q_open: pd.Series, index: pd.DatetimeIndex):
    c = pd.DataFrame({"QQQ": q_close.reindex(index).ffill()})
    o = pd.DataFrame({"QQQ": q_open.reindex(index)}).fillna(c.shift(1))
    return pd.DataFrame({"QQQ": 1.0}, index=index), o, c


def evaluate(tree: dict, closes: pd.DataFrame, opens: pd.DataFrame, q_close: pd.Series, q_open: pd.Series,
             edit, *, common_start=COMMON_START, cost: float = COST, stress=STRESS, tax: float = TAX,
             suspects: frozenset = frozenset()) -> tuple[dict, pd.Series]:
    """The row of one symphony and its daily returns (next open, gross). `closes` and `opens`: one column per ticker of
    the tree, each with its whole history. Metrics: the whole window, before and after `edit`, the three execution modes,
    costs x `stress`, the tax (Sharpe of the net curve and the CAGR liquidated, per window) and QQQ on the same windows."""
    edit = pd.Timestamp(edit).normalize()
    prep = _prepare(tree, closes)
    sym, W, first = prep
    index = W.index
    start = index[index.searchsorted(max(first, pd.Timestamp(common_start)))]
    win = index[index >= start]
    before, after = _split(index, start, edit)
    row = {"start": start.date().isoformat(), "end": win[-1].date().isoformat(), "edit": edit.date().isoformat(),
           "years": (win[-1] - start).days / 365.25, "n_if": n_conditions(tree), "n_before": len(before),
           "n_after": len(after), "suspect": len(sym.tickers() & suspects)}

    def window_sharpes(tag: str, eq: pd.Series, suffix: str = "") -> None:
        r = eq.pct_change()
        row[f"sh_before{tag}{suffix}"], row[f"sh_after{tag}{suffix}"] = _sharpe(r.reindex(before)), _sharpe(r.reindex(after))

    opened = _run(prep, closes, opens, start=start, execution="next_open", cost=cost, tax=tax)
    gross, net = opened.gross, opened.net
    ret = gross.equity.pct_change().astype("float32")
    row |= {"open_cagr": _cagr(gross.equity), "open_sharpe": _sharpe(ret), "open_vol": float(ret.std() * np.sqrt(252)),
            "open_tpy": gross.trade_days / row["years"], "open_net_sharpe": _sharpe(net.equity.pct_change())}
    window_sharpes("", gross.equity)
    window_sharpes("_net", net.equity)
    for mode, kw in (("close", {"execution": "close"}), ("late", {"execution": "close", "late": True})):
        run = _run(prep, closes, opens, start=start, cost=cost, **kw).gross
        row |= {f"{mode}_cagr": _cagr(run.equity), f"{mode}_sharpe": _sharpe(run.equity.pct_change()),
                f"{mode}_tpy": run.trade_days / row["years"]}
    for m in stress:
        run = _run(prep, closes, opens, start=start, execution="next_open", cost=cost * m).gross
        row |= {f"open_cagr_c{m}": _cagr(run.equity), f"open_sharpe_c{m}": _sharpe(run.equity.pct_change())}
        window_sharpes("", run.equity, f"_c{m}")

    wq, oq, cq = _qqq_frame(q_close, q_open, index)
    qeq = simulate(wq, oq, cq, start=start, exec="close", cost=0.0, initial=INITIAL).gross.equity
    qr = qeq.pct_change()
    row |= {"q_sharpe": _sharpe(qr), "q_cagr": _cagr(qeq), "q_sh_before": _sharpe(qr.reindex(before)),
            "q_sh_after": _sharpe(qr.reindex(after))}
    for tag, sess in (("before", before), ("after", after)):
        if len(sess) < 2:
            row[f"liq_{tag}"] = row[f"q_liq_{tag}"] = float("nan")
            continue
        s, e = sess[0], sess[-1]
        row[f"liq_{tag}"] = _liq_cagr(_run(prep, closes, opens, start=s, end=e, execution="next_open", cost=cost, tax=tax), sess)
        row[f"q_liq_{tag}"] = _liq_cagr(simulate(wq, oq, cq, start=s, end=e, exec="close", cost=0.0, tax_rate=tax, initial=INITIAL), sess)
    if len(after) > 1:  # growth of the symphony over QQQ's after the edit: the telltale of one symphony
        row["rel_after"] = float(relative_equity(gross.equity.reindex(after), qeq.reindex(after)).iloc[-1])
    else:
        row["rel_after"] = float("nan")
    return row, ret


# ---------------------------------------------------------------- reproduction of the official backtest
def reproduction(tree: dict, closes: pd.DataFrame, opens: pd.DataFrame, official_w: pd.DataFrame,
                 official_eq: pd.Series, *, l1: float = 0.05) -> dict:
    """Our target allocation against the official one on the common sessions (equal when the L1 distance is below `l1`;
    the official columns that start with `$` are placeholders and go) and our CAGR (same close, no cost) against the
    official curve's over the same dates. `gap` is ours less the official: the study aggregates it and never writes it per
    symphony."""
    prep = _prepare(tree, closes)
    W = prep[1]
    ow = official_w.drop(columns=[c for c in official_w if c.startswith("$")]).rename(columns=norm_ticker)
    common = ow.index.intersection(W.index)
    cols = W.columns.union(ow.columns)
    dist = (W.reindex(columns=cols, fill_value=0.0).loc[common] - ow.reindex(columns=cols, fill_value=0.0).loc[common]).abs().sum(axis=1)
    run = _run(prep, closes, opens, start=common[0], end=common[-1], execution="close", cost=0.0).gross
    ours = _cagr(run.equity)
    theirs = _cagr(official_eq.reindex(common).dropna())
    return {"sessions": len(common), "equal": float((dist < l1).mean()), "cagr": ours, "gap": ours - theirs}


# ---------------------------------------------------------------- the sample, the cuts and the cohorts
def decay_sample(rows: pd.DataFrame, f: dict = SAMPLE) -> pd.Series:
    """Boolean mask (aligned to `rows`) of the decay sample (the filters of the meta's `universe.decay_sample`: the run, the
    years, an `if`, the volatility, no suspect ticker, the sessions after the edit). The duplicates are read last, among the
    rows that pass every other filter (twins differ in their edit date, so a twin that fails a filter must not hide the
    other), and the lowest `symphony_id` stays."""
    keep = ((rows["status"] == "ok") & (rows["years"] >= 5.0) & (rows["n_if"] >= 1) & (rows["open_vol"] >= 0.08)
            & (rows["suspect"] == 0) & (rows["n_after"] >= MIN_AFTER)).fillna(False).to_numpy().copy()
    key = list(zip(*(rows[c].round(9).tolist() for c in ("open_cagr", "open_sharpe", "open_tpy"))))
    seen = set()
    for i in np.argsort(rows["symphony_id"].to_numpy(), kind="stable"):
        if keep[i] and key[i] in seen:
            keep[i] = False
        elif keep[i]:
            seen.add(key[i])
    return pd.Series(keep, index=rows.index)


def paired(rows: pd.DataFrame) -> pd.Series:
    """Sample rows with at least `MIN_BEFORE` sessions before the edit: the ones that have both measures."""
    return rows["n_before"] >= MIN_BEFORE


def deciles(df: pd.DataFrame, by: str = "sh_before") -> pd.DataFrame:
    """D1 (lowest `by`) to D10 by rank (ties in the order of the rows), with the medians and the share that beats QQQ after
    the edit. Adds the column `decile` to a copy and returns the table."""
    d = df.copy()
    d["decile"] = pd.qcut(d[by].rank(method="first"), 10, labels=[f"D{i}" for i in range(1, 11)])
    g = d.groupby("decile", observed=True)
    return pd.DataFrame({"n": g.size(), "sh_before": g["sh_before"].median(), "sh_after": g["sh_after"].median(),
                         "q_sh_after": g["q_sh_after"].median(),
                         "beats_after": g.apply(lambda x: float((x["sh_after"] > x["q_sh_after"]).mean()), include_groups=False)})


BUCKETS = (("<=5", 0, 5), ("6-20", 6, 20), ("21-60", 21, 60), ("61-200", 61, 200), (">200", 201, 10**9))


def complexity_buckets(df: pd.DataFrame) -> pd.DataFrame:
    """The sample by the number of `if` nodes: the median Sharpe after the edit and the share that beats QQQ."""
    rows = {}
    for name, lo, hi in BUCKETS:
        x = df[(df["n_if"] >= lo) & (df["n_if"] <= hi)]
        rows[name] = {"n": len(x), "sh_before": x["sh_before"].median(), "sh_after": x["sh_after"].median(),
                      "beats_after": float((x["sh_after"] > x["q_sh_after"]).mean()) if len(x) else float("nan")}
    return pd.DataFrame(rows).T


def spearman(x, y) -> float:
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


def partial_spearman(x, y, z) -> float:
    """Spearman correlation of `x` and `y` with the rank effect of `z` removed (the partial correlation of the ranks)."""
    xy, xz, yz = spearman(x, y), spearman(x, z), spearman(y, z)
    return float((xy - xz * yz) / np.sqrt((1 - xz**2) * (1 - yz**2)))


def spearman_ci(x, y, resamples: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """Spearman correlation and the 95% percentile interval of a bootstrap of the pairs (symphonies)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    rng = np.random.default_rng(seed)
    boot = [spearman(x[i], y[i]) for i in (rng.integers(0, len(x), len(x)) for _ in range(resamples))]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return spearman(x, y), float(lo), float(hi)


def rc_matrix(R: pd.DataFrame, q: pd.Series, *, vol_min: float = 0.08) -> tuple[np.ndarray, list]:
    """T x N of Sharpe-normalised excess daily returns over QQQ (r / std - q / std) for the symphonies of `R` with no gap
    and an annual volatility of at least `vol_min`, identical columns removed (the first stays), and their ids."""
    X = R.dropna(how="all").dropna(axis=1, how="any")
    X = X.loc[:, X.std() * np.sqrt(252) >= vol_min]
    X = X.loc[:, ~X.T.duplicated()]
    qq = q.reindex(X.index).fillna(0.0)
    return ((X / X.std()).sub(qq / qq.std(), axis=0)).to_numpy(float), list(X.columns)


def cohort_rc(R: pd.DataFrame, q: pd.Series, starts: pd.Series, edits: pd.Series, spec: dict, *, resamples: int, block_mean: float,
              seed: int) -> dict:
    """White's Reality Check and Hansen's SPA on one cohort of `windows.reality_check`: `spec` is `{starts_by, from}` (the
    in-sample cohort, judged on [from, end]) or `{edited_by, from}` (edited and started by that date, judged from it)."""
    if "starts_by" in spec:
        ids = starts.index[starts <= pd.Timestamp(spec["starts_by"])]
    else:
        by = pd.Timestamp(spec["edited_by"])
        ids = starts.index[(edits.reindex(starts.index) <= by) & (starts <= by)]
    X = R.loc[pd.Timestamp(spec["from"]):, [i for i in ids if i in R.columns]]
    D, kept = rc_matrix(X, q)
    if D.shape[1] == 0:
        return {"N": 0, "T": len(X), "rc_p": float("nan"), "spa_p": float("nan"), "best": None, "n_ids": len(ids)}
    r = reality_check(D, resamples=resamples, block_mean=block_mean, seed=seed)
    return {"N": r["N"], "T": r["T"], "rc_p": r["rc_p"], "spa_p": r["spa_p"], "best": kept[r["k_best"]], "n_ids": len(ids)}


def robust_sample(rows: pd.DataFrame, *, per_decile: int, max_nodes: int, seed: int) -> list[str]:
    """`per_decile` symphonies per decile of the Sharpe before the edit, among the paired rows with at most `max_nodes`
    nodes; the deciles are the ones of the whole paired sample. Ids sorted, then `default_rng(seed)`: deterministic."""
    rows = rows.assign(decile=pd.qcut(rows["sh_before"].rank(method="first"), 10, labels=False))
    pool = rows[rows["node_count"] <= max_nodes]
    rng = np.random.default_rng(seed)
    out = []
    for k in range(10):
        ids = sorted(pool.loc[pool["decile"] == k, "symphony_id"])
        out += sorted(rng.choice(ids, size=min(per_decile, len(ids)), replace=False).tolist()) if ids else []
    return out
