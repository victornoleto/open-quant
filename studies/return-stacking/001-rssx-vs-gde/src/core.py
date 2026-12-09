"""Study return-stacking/001: the rules of the rebuilt RSSX (S&P 500 plus a gold and bitcoin leg sized by risk parity), of the rebuilt GDE and of a
hypothetical GDE 100/100, with the financing calibrated on the real GDE, the BTC-neutral stress, the weekly fit against a real fund and
the bitcoin share implied by a regression of the real fund's returns. The portfolio funds (RSST, RSIT, the SMA sleeve) are study static-leverage/004's,
loaded from its file with the studies it imports; nothing is copied.

Everything takes plain series or frames of daily simple returns, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.validation.bootstrap import stationary_indices

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
FEES = dict(META["costs"]["fund_fees"])                       # a year, charged per session
_SLOT = {"RSST": 0.30, "RSIT": 0.15, "SLEEVE": 0.20}
PORTFOLIOS = {"CUR_GDE": {**_SLOT, "GDE": 0.35}, "CUR_GDE100": {**_SLOT, "GDE100": 0.35}, "CUR_RSSX": {**_SLOT, "RSSX": 0.35},
              "CUR_BTCN": {**_SLOT, "RSSX_BTCN": 0.35}, "SPLIT_25_10": {**_SLOT, "GDE": 0.25, "RSSX": 0.10},
              "SPLIT_20_15": {**_SLOT, "GDE": 0.20, "RSSX": 0.15}}
VARIANTS = ("20W", "20M", "60M", "120W", "120M", "252W", "252M", "504W")                 # window in sessions and target frequency
CONFIGURATIONS = ("GDE", "GDE100", "RSSX", "RSSX80_COST", "RSSX80", "RSSX_BTCN", *VARIANTS, *PORTFOLIOS, "SPY")     # the registered trials


@cache
def load_008():
    """Study static-leverage/004's core (RSIT, the SMA sleeve, the fund splices; `load_007()` reaches the funds of static-leverage/000 to static-leverage/003), under another module name."""
    path = STUDIES / "static-leverage/004-ex-us-rolling-windows" / "src" / "core.py"
    spec = importlib.util.spec_from_file_location("core_008", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- the calendar ------------------------------------------------------------------------------------

def align_btc(btc: pd.Series, sessions: pd.DatetimeIndex) -> pd.Series:
    """Bitcoin's seven-day price on the market's sessions: the last price up to each session (so Monday's return holds the weekend),
    missing before the first price."""
    return btc.reindex(btc.index.union(sessions)).ffill().reindex(sessions)


def rebal_days(idx: pd.DatetimeIndex, freq: str) -> np.ndarray:
    """Mask of the last session of each period: "D" every session, "W" each week (Monday to Friday), "M" each calendar month. The last
    session of the data is always marked."""
    if freq == "D":
        return np.ones(len(idx), bool)
    if freq not in ("W", "M"):
        raise ValueError(f"freq must be 'D', 'W' or 'M': got {freq!r}")
    key = idx.to_period("W-FRI" if freq == "W" else "M").asi8
    return np.r_[key[1:] != key[:-1], True]


# ---- the stacked funds -------------------------------------------------------------------------------

def invvol_weight(r_gold: pd.Series, r_btc: pd.Series, n: int) -> pd.Series:
    """Bitcoin's weight in the gold and bitcoin leg under equal risk contribution: (1 / sd_btc) / (1 / sd_gold + 1 / sd_btc), the
    sd of the daily simple returns of the last `n` sessions up to the previous close (the correlation cancels with two assets)."""
    sg, sb = r_gold.rolling(n).std().shift(1), r_btc.rolling(n).std().shift(1)
    return ((1 / sb) / (1 / sg + 1 / sb)).rename("w_btc")


def stacked_nav(R: pd.DataFrame, W: pd.DataFrame, rebal: np.ndarray, fee: float) -> pd.Series:
    """NAV (1 on the first row) of positions in dollars that sum to one (a borrowed leg is negative): each session every position grows
    by its return and the fee `fee / 252` is charged on all of them, and at the close of a marked session the positions are
    restored to the row of `W`. The first row of `R` is the base day."""
    r, w = R.to_numpy(float), W.to_numpy(float)
    nav = np.empty(len(r))
    pos = w[0].copy()
    nav[0] = 1.0
    for t in range(1, len(r)):
        pos = pos * (1 + r[t]) * (1 - fee / TRADING_DAYS)
        nav[t] = pos.sum()
        if rebal[t]:
            pos = w[t] * nav[t]
    return pd.Series(nav, R.index)


def stacked(r: pd.DataFrame, weights: dict, spread: float, fee: float, freq: str) -> pd.Series:
    """A stacked fund from the daily returns `r` (columns of `weights`, "CASH" the T-bill return): constant or time-varying target weights,
    the cash leg paying CASH plus `spread` a year (per session, spread / 252) when it is borrowed. It starts on the first session in which
    every return and weight exists."""
    R = r[list(weights)].copy()
    if "CASH" in R:
        R["CASH"] = R["CASH"] + spread / TRADING_DAYS
    W = pd.DataFrame({k: (v.reindex(R.index) if isinstance(v, pd.Series) else v) for k, v in weights.items()}, R.index)
    ok = (W.notna().all(axis=1) & R.notna().all(axis=1)).to_numpy()
    R, W = R[ok].copy(), W[ok]
    R.iloc[0] = 0.0
    return stacked_nav(R, W, rebal_days(R.index, freq), fee)


def gde(r: pd.DataFrame, spread: float, lev: float = 0.9) -> pd.Series:
    """GDE (`lev` 0.9: 90% SPY and 90% gold on 80% borrowed cash) or, with `lev` 1.0, the hypothetical 100/100, rebalanced daily."""
    return stacked(r, {"SPY": lev, "GOLD": lev, "CASH": 1 - 2 * lev}, spread, FEES["GDE"], "D")


def rssx(r: pd.DataFrame, spread: float, n: int = 60, freq: str = "W", fee: float | None = None, btc_hold: pd.Series | None = None) -> tuple[pd.Series, pd.Series]:
    """RSSX: 100% SPY + 100% x ((1 - w) gold + w bitcoin) - 100% cash, with w the risk-parity weight of `n` sessions, the target restored at
    the last session of each `freq` period. `btc_hold` replaces the bitcoin returns the position earns, the weights still coming from `r`
    (the BTC-neutral stress). Returns the NAV and the weight."""
    w = invvol_weight(r["GOLD"], r["BTC"], n)
    held = r if btc_hold is None else r.assign(BTC=btc_hold)
    nav = stacked(held, {"SPY": 1.0, "GOLD": 1 - w, "BTC": w, "CASH": -1.0}, spread, FEES["RSSX"] if fee is None else fee, freq)
    return nav, w


def rssx_fixed(r: pd.DataFrame, spread: float, fee: float, freq: str = "W", w_btc: float = 0.2) -> pd.Series:
    """The fixed 80/20 gold and bitcoin version of the same stack."""
    return stacked(r, {"SPY": 1.0, "GOLD": 1 - w_btc, "BTC": w_btc, "CASH": -1.0}, spread, fee, freq)


def btc_neutral(r_btc: pd.Series, r_gold: pd.Series) -> pd.Series:
    """Bitcoin's daily returns with its log returns shifted by a constant so that their mean over the days both series have equals gold's:
    the same path and volatility of log returns, without the drift. Missing returns stay missing."""
    lb, lg = np.log1p(r_btc), np.log1p(r_gold)
    both = lb.notna() & lg.notna()
    return np.expm1(lb - (lb[both].mean() - lg[both].mean()))


# ---- the proxy against the real fund -----------------------------------------------------------------

def _cagr(level: pd.Series) -> float:
    return float((level.iloc[-1] / level.iloc[0]) ** (365.25 / (level.index[-1] - level.index[0]).days) - 1)


def calibrate_spread(build, real: pd.Series, grid) -> dict:
    """The spread of `grid` (a year, as a fraction) for which the CAGR of `build(spread)` is closest to the real fund's over the real
    fund's sessions; `build` returns a NAV on its own dates. Every grid point is kept with its CAGR gap (rebuilt minus real)."""
    real = real.dropna()
    rows = []
    for s in grid:
        nav = build(float(s)).reindex(real.index).dropna()
        base = real.loc[nav.index]
        rows.append({"spread": float(s), "gap": _cagr(nav) - _cagr(base)})
    best = min(rows, key=lambda x: abs(x["gap"]))
    return {"spread": best["spread"], "gap": best["gap"], "grid": rows}


def weekly_fit(sim: pd.Series, real: pd.Series, start=None) -> dict:
    """The rebuilt level against the real one over their common sessions (from `start` when given): the correlation of the weekly returns
    (last close of each week, Friday), the annualised tracking error of those returns, the CAGR gap (rebuilt minus real) and the total
    returns."""
    q = pd.concat([sim, real], axis=1, keys=["sim", "real"]).dropna()
    q = q if start is None else q.loc[start:]
    w = q.resample("W-FRI").last().pct_change().dropna()
    tot = q.iloc[-1] / q.iloc[0]
    return {"start": str(q.index[0].date()), "end": str(q.index[-1].date()), "n_weeks": int(len(w)), "corr": float(w["sim"].corr(w["real"])),
            "te": float((w["sim"] - w["real"]).std() * np.sqrt(52)), "gap": _cagr(q["sim"]) - _cagr(q["real"]),
            "ret_sim": float(tot["sim"] - 1), "ret_real": float(tot["real"] - 1)}


def implied_btc_share(w: pd.DataFrame) -> dict:
    """Least squares, with an intercept, of the real fund's weekly returns (column RSSX) on SPY, GLD and IBIT: the betas, the R2 and the
    bitcoin share of the leg they imply, b_IBIT / (b_GLD + b_IBIT)."""
    X = np.column_stack([np.ones(len(w)), w[["SPY", "GLD", "IBIT"]].to_numpy(float)])
    y = w["RSSX"].to_numpy(float)
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    res = y - X @ coef
    return {"alpha": float(coef[0]), "b_spy": float(coef[1]), "b_gold": float(coef[2]), "b_btc": float(coef[3]), "r2": float(1 - res.var() / y.var()),
            "btc_share": float(coef[3] / (coef[2] + coef[3])), "n_weeks": int(len(w))}


def share_error(model: pd.Series, dates, real) -> float:
    """Mean absolute gap between the model's bitcoin share (as of the last session on or before each date) and the published shares."""
    return float(np.mean([abs(model.asof(pd.Timestamp(d)) - v) for d, v in zip(dates, real)]))


def cagr_diff_bootstrap(a: pd.Series, b: pd.Series, block: float, draws: int, seed: int) -> dict:
    """The CAGR of `a` minus the CAGR of `b` (252 sessions a year, from the mean log return) on paired daily simple returns, resampled with
    the stationary bootstrap (mean block `block`): the observed difference, P(difference > 0) and the 90% percentile interval."""
    j = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna()
    la, lb = np.log1p(j["a"].to_numpy(float)), np.log1p(j["b"].to_numpy(float))
    rng = np.random.default_rng(seed)
    n = len(j)
    diff = np.empty(draws)
    for i in range(draws):
        k = stationary_indices(n, n, block, rng)
        diff[i] = np.expm1(TRADING_DAYS * la[k].mean()) - np.expm1(TRADING_DAYS * lb[k].mean())
    return {"diff": float(np.expm1(TRADING_DAYS * la.mean()) - np.expm1(TRADING_DAYS * lb.mean())), "p_better": float((diff > 0).mean()),
            "ci_low": float(np.quantile(diff, 0.05)), "ci_high": float(np.quantile(diff, 0.95)), "draws": draws, "n_days": int(n)}
