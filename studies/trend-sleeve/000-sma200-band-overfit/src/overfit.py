"""Study trend-sleeve/000: the overfitting battery on the grid of one universe: neighbourhood scores and isolated peaks, the two eras, the region R
and its centre, CSCV / PBO on the monthly matrix, the effective number of trials, the deflated Sharpe of the best cell, White's Reality
Check and Hansen's SPA against two benchmarks, the walk-forward with yearly re-picking and the stability of the argmax in rolling
windows. Every statistic that has a home in `oq_tools.validation` is called from there.

Takes the outputs of `grid.grid_universe` (a cells table and the monthly log-return matrix), so the tests run on a small matrix.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import grid as G
from oq_tools.validation.pbo import pbo
from oq_tools.validation.sharpe import dsr, haircut_sharpe
from oq_tools.validation.spa import reality_check

SQ12, SQ252 = np.sqrt(12), np.sqrt(252)


# ---- neighbourhood ---------------------------------------------------------------------------------

def _cube(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Sum and count of the +-1 cube over the lookback, entry and exit axes (1, 2, 3) of a grid-shaped array, cut at the edges."""
    pad = [(0, 0), (1, 1), (1, 1), (1, 1), (0, 0), (0, 0)]
    xp, ones = np.pad(x.astype(float), pad), np.pad(np.ones_like(x, float), pad)
    shape = x.shape
    total, count = np.zeros(shape), np.zeros(shape)
    for a in range(3):
        for b in range(3):
            for c in range(3):
                sl = (slice(None), slice(a, a + shape[1]), slice(b, b + shape[2]), slice(c, c + shape[3]), slice(None), slice(None))
                total += xp[sl]
                count += ones[sl]
    return total, count


def neighborhood(x: np.ndarray) -> np.ndarray:
    """The mean of a metric over the cube of +-1 step in lookback, entry and exit (up to 27 cells), same average, k and check."""
    total, count = _cube(x)
    return total / count


def smoothness(x: np.ndarray) -> np.ndarray:
    """The cell minus the mean of its neighbours (itself left out)."""
    total, count = _cube(x)
    return x - (total - x) / (count - 1)


def scores(cells: pd.DataFrame) -> pd.DataFrame:
    """Neighbourhood scores of G and S in each era, and the smoothness and isolated-peak flag of the whole-period metric."""
    out = cells[["kind", "n", "enter", "exit", "k", "check"]].copy()
    for m in ("G", "S"):
        for era in G.ERAS:
            out[f"nb{m}_{era}"] = neighborhood(cells[f"{m}_{era}"].to_numpy(float).reshape(G.SHAPE)).ravel()
        sm = smoothness(cells[f"{m}_full"].to_numpy(float).reshape(G.SHAPE)).ravel()
        mad = 1.4826 * np.median(np.abs(sm - np.median(sm)))
        out[f"smooth{m}"] = sm
        out[f"peak{m}"] = sm > 2 * mad
    return out


def pct_rank(x) -> np.ndarray:
    """Percentile (0-1, 1 = best) of each value."""
    return pd.Series(np.asarray(x, float)).rank(pct=True).to_numpy()


def spearman(a, b) -> float:
    ra, rb = pd.Series(np.asarray(a, float)).rank().to_numpy(), pd.Series(np.asarray(b, float)).rank().to_numpy()
    return float(np.corrcoef(ra, rb)[0, 1])


def label(row) -> str:
    return f"{row.kind.upper()}{int(row.n)} +{row.enter * 100:g}/-{row.exit * 100:g} k{int(row.k)} {row.check}"


def eras_block(sc: pd.DataFrame, cells: pd.DataFrame) -> dict:
    """Section 5.2: the Spearman of the two eras' neighbourhood scores, the overlap of their top quartiles, how the best of one
    era does in the other, the isolated peaks."""
    out = {}
    for m in ("G", "S"):
        a, b = sc[f"nb{m}_e1"].to_numpy(), sc[f"nb{m}_e2"].to_numpy()
        ta, tb = a >= np.quantile(a, .75), b >= np.quantile(b, .75)
        ia, ib = int(np.argmax(a)), int(np.argmax(b))
        ra, rb = cells[f"{m}_e1"].to_numpy(), cells[f"{m}_e2"].to_numpy()
        out[m] = {"spearman_nb": spearman(a, b), "spearman_raw": spearman(ra, rb), "top_quartile_overlap": float((ta & tb).sum() / ta.sum()),
                  "best_e1_pct_in_e2": float(pct_rank(b)[ia]), "best_e2_pct_in_e1": float(pct_rank(a)[ib]),
                  "best_e1": label(cells.loc[ia]), "best_e2": label(cells.loc[ib]), "peaks": int(sc[f"peak{m}"].sum())}
    return out


# ---- the robust region -------------------------------------------------------------------------------

def region(sc: dict[str, pd.DataFrame], q: float, pair=("U1", "U3")) -> np.ndarray:
    """The cells in the top `q` fraction of the neighbourhood score, in both eras, by G and by S, in both universes of `pair`."""
    ok = np.ones(G.N_CELLS, bool)
    for u in pair:
        for m in ("G", "S"):
            for era in ("e1", "e2"):
                x = sc[u][f"nb{m}_{era}"].to_numpy()
                ok &= x >= np.quantile(x, q)
    return ok


def region_with_relaxing(sc: dict[str, pd.DataFrame]) -> tuple[np.ndarray, str]:
    """R at the top quartile; if empty, the top tercile and then the top half, labelled relaxed."""
    for q, tag in ((0.75, "top quartile"), (2 / 3, "top tercile (relaxed)"), (0.5, "top half (relaxed)")):
        r = region(sc, q)
        if r.any():
            return r, tag
    return r, "empty"


def medoid(cells: pd.DataFrame, mask: np.ndarray) -> int:
    """The cell of `mask` with the smallest sum of normalised L1 distances to the others (lookback, entry, exit in steps over their
    range, k by index over 3, average and check 0/1); a tie goes to fewer switches a year."""
    r = cells[mask]
    num = np.c_[(r.n - G.LOOKBACKS[0]) / (G.LOOKBACKS[-1] - G.LOOKBACKS[0]), r.enter / G.BANDS[-1], r.exit / G.BANDS[-1],
                r.k.map({k: i for i, k in enumerate(G.KS)}) / (len(G.KS) - 1)]
    cat = np.c_[(r.kind == "ema").astype(float), r.check.map({c: i for i, c in enumerate(G.CHECKS)})]
    d = np.abs(num[:, None] - num[None]).sum(2).sum(1) + (cat[:, None] != cat[None]).sum(2).sum(1)
    best = np.flatnonzero(np.isclose(d, d.min()))
    return int(r.index[best[np.argmin(r.TPY_full.to_numpy()[best])]])


# ---- CSCV / PBO ---------------------------------------------------------------------------------------

def excess_matrix(monthly: np.ndarray, cash: np.ndarray) -> np.ndarray:
    """Monthly log returns in excess of T-bills (float64)."""
    return np.asarray(monthly, dtype=np.float64) - cash[:, None]


def pbo_block(excess: np.ndarray, blocks: int, *, bins: int = 12) -> dict:
    """CSCV of the excess-return matrix by G (the mean) and by S (the Sharpe): the PBO, the share of the in-sample winner's statistic
    that survives out of sample (mean of oos / mean of is over the splits) and a histogram of the logits."""
    out = {}
    for m, stat in (("G", "mean"), ("S", "sharpe")):
        p = pbo(excess, blocks, stat=stat)
        lg = np.asarray(p["logits"])
        counts, edges = np.histogram(lg, bins=bins)
        out[m] = {"pbo": p["pbo"], "n_blocks": p["n_blocks"], "n_combinations": p["n_combinations"], "n_configs": int(excess.shape[1]),
                  "kept": float(np.mean(p["oos_best"]) / np.mean(p["is_best"])), "is_mean": float(np.mean(p["is_best"])),
                  "oos_mean": float(np.mean(p["oos_best"])), "logit_median": float(np.median(lg)),
                  "logit_hist": {"counts": counts.tolist(), "edges": edges.tolist()}}
    return out


def sample_columns(n_cells: int, size: int, seed: int, always=()) -> np.ndarray:
    """`size` columns drawn without replacement (seed), plus `always`, sorted."""
    pick = np.random.default_rng(seed).choice(n_cells, size, replace=False)
    return np.unique(np.r_[pick, list(always)]).astype(int)


def n_effective(monthly: np.ndarray, columns: np.ndarray, against: np.ndarray | None = None) -> float:
    """Participation ratio of the eigenvalues of the correlation of the monthly returns of `columns` ((sum lambda)^2 / sum lambda^2);
    `against` (a column of the matrix) is subtracted first, which leaves only the timing part. Flat columns are dropped."""
    x = np.asarray(monthly[:, columns], dtype=np.float64)
    if against is not None:
        x = x - np.asarray(against, dtype=np.float64)[:, None]
    x = x[:, x.std(axis=0) > 0]
    lam = np.clip(np.linalg.eigvalsh(np.corrcoef(x, rowvar=False)), 0, None)
    return float(lam.sum() ** 2 / (lam ** 2).sum())


# ---- White's Reality Check and Hansen's SPA ------------------------------------------------------------

def rc_spa(monthly: np.ndarray, cash: np.ndarray, benchmark: np.ndarray, *, resamples: int, block_mean: float, seed: int) -> dict:
    """The Reality Check and SPA of the best of the cells against `benchmark` (a monthly log-return vector), by G (the difference of
    the log returns) and by S (the excess returns over their own standard deviation, minus the benchmark's)."""
    X = np.asarray(monthly, dtype=np.float64)
    out = {}
    g = reality_check(X - benchmark[:, None], resamples=resamples, block_mean=block_mean, seed=seed)
    out["G"] = {k: g[k] for k in ("rc_p", "spa_p", "k_best")}
    ex, eb = X - cash[:, None], benchmark - cash
    del X
    sd = ex.std(axis=0)
    ex = ex / np.where(sd > 0, sd, np.inf)
    s = reality_check(ex - (eb / eb.std())[:, None], resamples=resamples, block_mean=block_mean, seed=seed)
    out["S"] = {k: s[k] for k in ("rc_p", "spa_p", "k_best")}
    return out


# ---- deflation of the best cell --------------------------------------------------------------------

def deflated(excess_daily: np.ndarray, trial_sharpes: np.ndarray, n_trials: dict[str, int]) -> dict:
    """DSR p-value and Bonferroni haircut of a daily excess-return series for each trial count of `n_trials`; `trial_sharpes` (per
    day) give the variance of the Sharpe ratios tried."""
    r = pd.Series(excess_daily)
    sr = float(r.mean() / r.std()) if r.std() > 0 else 0.0
    out = {"sharpe_annual": sr * SQ252}
    for name, n in n_trials.items():
        d = dsr(r, max(2, int(n)), trial_sharpes=list(trial_sharpes))
        out[name] = {"n": int(n), "p_value": d["p_value"], "sr0_annual": d["sr0"] * SQ252,
                     "haircut": haircut_sharpe(sr, len(r), int(n)) if sr > 0 else None}
    return out


# ---- walk-forward --------------------------------------------------------------------------------------

RULES = [("G", False), ("S", False), ("G", True), ("S", True)]


def _criterion(metric: str, s1: np.ndarray, e1: np.ndarray, e2: np.ndarray, n: int, nb: bool) -> np.ndarray:
    if metric == "G":
        c = s1 / n
    else:
        mu = e1 / n
        sd = np.sqrt(np.maximum(e2 / n - mu * mu, 1e-30))
        c = mu / sd
    return neighborhood(c.reshape(G.SHAPE)).ravel() if nb else c


def curve_stats(lg: np.ndarray, cash: np.ndarray) -> dict:
    """CAGR, Sharpe and monthly maximum drawdown of a curve of monthly log returns."""
    years = len(lg) / 12
    ex = lg - cash
    cum = np.cumsum(lg)
    return {"cagr": float(np.expm1(lg.sum() / years)), "sharpe": float(ex.mean() / ex.std() * SQ12),
            "mdd_monthly": float(np.expm1((cum - np.maximum(np.maximum.accumulate(cum), 0)).min())), "months": int(len(lg))}


def walk_forward(monthly: np.ndarray, cash: np.ndarray, months: pd.DatetimeIndex, fixed: dict[str, int], first_year: int) -> dict:
    """Each 1 January, the cell the rule picks on all months so far is held for the year. `fixed` maps names to cell positions.
    Changing cell at the turn of the year is not charged (at most one switch a year, 5 bps)."""
    years = months.year.to_numpy()
    s1, e1, e2 = np.zeros(G.N_CELLS), np.zeros(G.N_CELLS), np.zeros(G.N_CELLS)
    n = 0
    picks = {r: [] for r in RULES}
    oos = {r: [] for r in RULES}
    for y in range(int(years[0]), int(years[-1]) + 1):
        rows = np.flatnonzero(years == y)
        if y >= first_year:
            for r in RULES:
                j = int(np.argmax(_criterion(r[0], s1, e1, e2, n, r[1])))
                picks[r].append((y, j))
                oos[r].append(np.asarray(monthly[rows, j], dtype=np.float64))
        blk = np.asarray(monthly[rows], dtype=np.float64)
        ex = blk - cash[rows, None]
        s1 += blk.sum(axis=0)
        e1 += ex.sum(axis=0)
        e2 += (ex ** 2).sum(axis=0)
        n += len(rows)
    test = years >= first_year
    c = cash[test]
    out = {"first_test_year": first_year, "fixed": {k: curve_stats(np.asarray(monthly[test, j], dtype=np.float64), c) for k, j in fixed.items()},
           "rules": {}}
    base = pd.Series(np.asarray(monthly[test, fixed["SMA200 0/0"]], dtype=np.float64), years[test]).groupby(level=0).sum()
    for r in RULES:
        lg = np.concatenate(oos[r])
        ann = pd.Series(lg, years[test]).groupby(level=0).sum()
        d = (ann - base).to_numpy()
        name = f"argmax{'_nb' if r[1] else ''}_{r[0]}"
        distinct = len({j for _, j in picks[r]})
        out["rules"][name] = {**curve_stats(lg, c), "mean_annual_log_diff_vs_sma200": float(d.mean()), "years_won": int((d > 0).sum()),
                              "years": int(len(d)), "distinct_cells": distinct, "last_pick": [y for y, _ in picks[r]][-1:], "picks": [j for _, j in picks[r]]}
    return out


# ---- stability of the argmax in rolling windows ------------------------------------------------------

def stability(monthly: np.ndarray, cash: np.ndarray, cells: pd.DataFrame, in_region: np.ndarray | None, horizons=(10, 20)) -> dict:
    """The argmax of G, S, and of their neighbourhood scores, in each window of `h` years shifted one month: the distinct cells it
    visits, the share of months it jumps, the lookback it likes and how often it falls in the region."""
    X = np.asarray(monthly, dtype=np.float64)
    T = len(X)
    c1 = np.vstack([np.zeros(G.N_CELLS), np.cumsum(X, axis=0)])
    ex = X - cash[:, None]
    del X
    c2 = np.vstack([np.zeros(G.N_CELLS), np.cumsum(ex, axis=0)])
    c3 = np.vstack([np.zeros(G.N_CELLS), np.cumsum(ex ** 2, axis=0)])
    del ex
    out = {}
    for h in horizons:
        w = 12 * h
        res = {}
        for e in range(w, T + 1):
            a = e - w
            for m in ("G", "S"):
                v = (c1[e] - c1[a]) / w if m == "G" else (lambda mu: mu / np.sqrt(np.maximum((c3[e] - c3[a]) / w - mu * mu, 1e-30)))((c2[e] - c2[a]) / w)
                for nb in (False, True):
                    res.setdefault((m, nb), []).append(int(np.argmax(neighborhood(v.reshape(G.SHAPE)).ravel() if nb else v)))
        summ = {}
        for (m, nb), idx in res.items():
            idx = np.asarray(idx)
            rows = cells.loc[idx]
            summ[f"{m}{'_nb' if nb else ''}"] = {
                "windows": int(len(idx)), "distinct_cells": int(len(set(idx))), "monthly_jumps": float((np.diff(idx) != 0).mean()),
                "lookback_median": float(rows.n.median()), "lookback_iqr": [float(rows.n.quantile(.25)), float(rows.n.quantile(.75))],
                "share_in_region": None if in_region is None else float(in_region[idx].mean()),
                "share_sma": float((rows.kind == "sma").mean())}
        out[f"{h}y"] = summ
    return out
