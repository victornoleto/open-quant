"""Study trend-sleeve/002: the rules that compare the asset the 20% slice (SMA200 +-2% on SPY -> UPRO) holds while it is off: the exit funds (KMLM, DBMF, RSBT with its explicit proxy before the launch,
RSBT with a decay, half IEF and half KMLM, cash), the calibration of the proxy, the paired monthly difference against IEF with its bootstrap, the profile of the off sessions, the calendar-year
concentration and the frozen decision rule.

Study return-stacking/004's code (the signal, the position, the target weights of a slice, the portfolio curve), study portfolio/000's (the portfolio and its `FS` setup) and study trend-sleeve/001's (the slice alone, the difference
curve of the gates, the splice) are loaded from their files, never copied and never edited; the signals come from `oq_tools.signals`. The ideas are ported from the legacy `sleeve-off-mf`,
adapted, not imported.

Everything takes plain arrays or series, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
import math
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import brentq

from oq_tools.validation.bootstrap import stationary_indices

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
EXITS = ("IEF", "KMLM", "DBMF", "RSBT", "RSBT_DECAY", "IEF_KMLM", "CASH")
CHALLENGERS = ("KMLM", "DBMF", "RSBT", "RSBT_DECAY", "IEF_KMLM")        # CASH is the control, never a candidate


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_017():
    """Study trend-sleeve/001's core (the slice alone, `diff_equity`, `splice_returns`, `monthly_excess`, `sharpe_p`), under another module name; it also loads studies return-stacking/004 and portfolio/000's code."""
    return _load("core_017", STUDIES / "trend-sleeve/001-sleeve-verification" / "src" / "core.py")


def load_015():
    return load_017().load_015()


def load_013():
    return load_017().load_013()


def load_run_013():
    return load_017().load_run_013()


def load_run_015():
    """Study portfolio/000's run (`FS`, `extended`, `long_funds`, `BASE_F`), loaded by study trend-sleeve/001's loader (it points the sibling `core` module at study portfolio/000's while it loads and puts it back)."""
    return load_017().load_run_015()


# ---- the exit funds ---------------------------------------------------------------------------------------

def levels(r: pd.Series) -> pd.Series:
    """Level series (1 on the first session) of daily returns; a missing return (before the series starts) is flat."""
    r = r.fillna(0.0).copy()
    r.iloc[0] = 0.0
    return (1.0 + r).cumprod()


def rsbt_model(ief: pd.Series, mf: pd.Series, cash: pd.Series, d: float) -> pd.Series:
    """Daily return of the explicit proxy of the bonds-and-managed-futures stack: IEF + managed futures - cash (the financing of the second dollar) - `d` a year (the fee, the spread and the
    difference between the funds' bond and trend legs and these)."""
    return ief + mf - cash - d / TRADING_DAYS


def calibrate_d(model: pd.Series, target: pd.Series) -> float:
    """The yearly `d` for which the log growth of `model - d / 252` equals the target's over their common sessions (a missing return on either side drops the session)."""
    both = pd.concat([model, target], axis=1, keys=["m", "t"]).dropna()
    if len(both) < 2:
        raise ValueError("the proxy and the target have no overlap of at least two sessions: pick another calibration window")
    want = float(np.log1p(both["t"]).sum())

    def gap(d: float) -> float:
        return float(np.log1p(both["m"] - d / TRADING_DAYS).sum() - want)

    lo, hi = -1.0, 1.0
    if gap(lo) * gap(hi) > 0:
        raise ValueError(f"no d between {lo:+.0%} and {hi:+.0%} a year makes the proxy grow like the target: the two series are too far apart to calibrate")
    return float(brentq(gap, lo, hi, xtol=1e-14, rtol=1e-14))


def mix_returns(a: pd.Series, b: pd.Series, w: float = 0.5) -> pd.Series:
    """Daily return of `w` in `a` and the rest in `b`, rebalanced every day."""
    return w * a + (1.0 - w) * b


def splice(first: pd.Series, second: pd.Series, cut) -> pd.Series:
    """Daily returns of `first` up to and including `cut` and of `second` after it; returns before the first one of the result stay missing, a gap after it raises."""
    r = first.where(first.index <= pd.Timestamp(cut), second)
    start = r.first_valid_index()
    if start is not None and r.loc[start:].isna().any():
        raise ValueError(f"the spliced series has a gap on {r.loc[start:].index[r.loc[start:].isna().to_numpy()][0].date()}: check the cut {pd.Timestamp(cut).date()}")
    return r


def exit_returns(idx: pd.DatetimeIndex, *, ief: pd.Series, cash: pd.Series, kmlm: pd.Series, dbmf_sim: pd.Series, dbmf_real: pd.Series, rsbt_real: pd.Series, dbmf_cut, rsbt_cut,
                 er_dbmf: float, decay: float, rsbt_d: float, mf_cut="2000-01-03") -> pd.DataFrame:
    """Daily returns of the seven exit assets on the sessions `idx` (each input a daily-return series, any index): IEF and CASH as given, KMLM as given, DBMF = the simulation less `er_dbmf`
    a year until `dbmf_cut` and the real fund after, RSBT = the proxy (managed futures = `kmlm` until `mf_cut`, `dbmf_sim` as it is after) until `rsbt_cut` and the real fund after,
    RSBT_DECAY = RSBT less `decay` a year, IEF_KMLM = half and half. A return before an asset's first one is missing."""
    ief, cash, kmlm, dbmf_sim, dbmf_real, rsbt_real = (x.reindex(idx) for x in (ief, cash, kmlm, dbmf_sim, dbmf_real, rsbt_real))
    mf = kmlm.where(idx <= pd.Timestamp(mf_cut), dbmf_sim)
    rsbt = splice(rsbt_model(ief, mf, cash, rsbt_d), rsbt_real, rsbt_cut)
    return pd.DataFrame({"IEF": ief, "KMLM": kmlm, "DBMF": splice(dbmf_sim - er_dbmf / TRADING_DAYS, dbmf_real, dbmf_cut), "RSBT": rsbt, "RSBT_DECAY": rsbt - decay / TRADING_DAYS,
                         "IEF_KMLM": mix_returns(ief, kmlm), "CASH": cash}, idx)


def available(r: pd.Series, max_gap: int = 5) -> bool:
    """Whether an exit has a return inside the first `max_gap` sessions of its ruler (one that starts later is left out of that ruler)."""
    first = r.first_valid_index()
    return first is not None and r.index.get_loc(first) <= max_gap


# ---- the paired difference ----------------------------------------------------------------------------------

def monthly_log(eq: pd.Series) -> np.ndarray:
    """Monthly log-returns of a curve, read at the base day and each month end (the first is the partial month after the base day)."""
    pos = load_013().month_end_positions(eq.index)
    return np.diff(np.log(eq.to_numpy(float)[pos]))


def log_diff_monthly(a: pd.Series, b: pd.Series) -> np.ndarray:
    """Monthly log-return of `a` less `b`'s, on the same sessions."""
    if not a.index.equals(b.index):
        raise ValueError("the two curves must share the same sessions: align them before taking the difference")
    return monthly_log(a) - monthly_log(b)


def delta_annual(d) -> float:
    """The average yearly gain of a monthly log-difference series: exp(12 x the mean) - 1."""
    return float(np.expm1(12.0 * np.mean(d)))


def p_beats(d, *, paths: int = 5000, block: float = 12, seed: int = 0):
    """P(the exit ends ahead): the share of `paths` paired stationary-bootstrap resamples (the same months for every column) whose summed monthly difference is above zero; `d` is T or
    T x k, the answer a float or k floats."""
    x = np.asarray(d, dtype=float)
    one = x.ndim == 1
    x = x.reshape(len(x), -1)
    rng = np.random.default_rng(seed)
    wins = np.zeros(x.shape[1])
    for _ in range(paths):
        wins += x[stationary_indices(len(x), len(x), block, rng)].sum(axis=0) > 0
    out = wins / paths
    return float(out[0]) if one else out


# ---- the proxy against the real fund ---------------------------------------------------------------------------

def monthly_returns(r: pd.Series) -> pd.Series:
    """Compounded monthly returns of daily returns, indexed by month (a missing return is dropped first)."""
    r = r.dropna()
    return (1.0 + r).groupby(r.index.to_period("M")).prod() - 1.0


def fidelity(model: pd.Series, real: pd.Series, start=None) -> dict:
    """The model's monthly returns against the real fund's on their common full months (from `start` on): correlation, tracking error (yearly, sample deviation of the difference) and the
    yearly growth of each. Descriptive."""
    both = pd.concat([model, real], axis=1, keys=["m", "r"]).dropna()
    if start is not None:
        both = both.loc[pd.Timestamp(start):]
    mm, mr = monthly_returns(both["m"]), monthly_returns(both["r"])
    months = both.index.to_period("M")
    full = [p for p in mm.index if (months == p).sum() >= 15]          # a month with fewer than 15 sessions in the window is partial
    mm, mr = mm.loc[full], mr.loc[full]
    if len(mm) < 3:
        raise ValueError("fewer than three full months in common: widen the window")
    years = (both.index[-1] - both.index[0]).days / 365.25
    grow = lambda x: float(np.exp(np.log1p(x).sum() / years) - 1)  # noqa: E731
    return {"months": int(len(mm)), "corr": float(mm.corr(mr)), "te": float((mm - mr).std(ddof=1) * math.sqrt(12)), "cagr_model": grow(both["m"]), "cagr_real": grow(both["r"]),
            "from": str(both.index[0].date()), "to": str(both.index[-1].date())}


# ---- the off sessions and the calendar years ------------------------------------------------------------------

def off_profile(held: pd.Series, rets: dict) -> dict:
    """The share of sessions on which the slice holds the exit (`held` 0) and the annualised geometric return of each asset on those sessions only (gross of cost and tax)."""
    off = held == 0
    out = {"off_share": float(off.mean()), "off_days": int(off.sum())}
    for k, r in rets.items():
        x = r.reindex(held.index)[off].dropna()
        out[k] = {"days": int(len(x)), "ann": float(np.expm1(np.log1p(x).mean() * TRADING_DAYS)) if len(x) else None}
    return out


def year_diffs(a: pd.Series, b: pd.Series) -> pd.Series:
    """Calendar-year log-return of `a` less `b`'s, the first year from the base day (the last may be partial)."""
    if not a.index.equals(b.index):
        raise ValueError("the two curves must share the same sessions: align them before taking the difference")
    d = np.log(a) - np.log(b)
    last = d.groupby(d.index.year).last()
    prev = pd.concat([pd.Series([float(d.iloc[0])], [last.index[0] - 1]), last]).shift(1).iloc[1:]
    return last - prev


def top_k_share(yd: pd.Series, k: int = 3) -> dict:
    """The `k` best years of a calendar-year difference series, their sum, the total over all years and whether the best years alone are worth more than the whole."""
    top = yd.nlargest(k)
    return {"years": [int(y) for y in top.index], "top": float(top.sum()), "total": float(yd.sum()), "exceeds": bool(top.sum() > yd.sum()), "k": int(k)}


# ---- the decision -------------------------------------------------------------------------------------------

def decide(row: dict, rule: dict) -> dict:
    """The frozen decision rule on one challenger: `row` holds `spa_p`, `p_primary`, `p_long` (None when it has no history on the long ruler: not penalised), `mdd_gap` (its maximum drawdown
    less IEF's, negative = deeper), `switches_per_year` and `required_passed` (of the five). Each clause is reported; the swap needs them all."""
    p_long = 1.0 if row.get("p_long") is None else row["p_long"]
    clauses = {"spa": row["spa_p"] < rule["spa_p_below"], "p_primary": row["p_primary"] >= rule["p_primary_min"], "p_long": p_long >= rule["p_long_min"],
               "drawdown": row["mdd_gap"] >= -rule["mdd_worse_max"], "switches": row["switches_per_year"] <= rule["switches_per_year_max"], "gates": row["required_passed"] >= rule["required_gates_passed"]}
    return {"swap": bool(all(clauses.values())), "clauses": {k: bool(v) for k, v in clauses.items()}, "failed": [k for k, v in clauses.items() if not v]}
