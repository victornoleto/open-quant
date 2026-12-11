"""Rules of study brazil/002: United States equity against Brazilian equity (EWZ) in fixed mixes, in dollars and in reais.

A mix is one `oq_tools.core.sim.simulate` of two series held at fixed weights and rebalanced on a schedule (the last session of each year by
default); the reais lens multiplies a dollar curve by the PTAX; the rolling windows and the telltale are `oq_tools.core.relative`. What is new here is
small: the mix wrapper with the D+1 schedule, the splice by returns for the pre-2000 extension, the month-end statistics in the style of the post's
portfolio site, the share of losing windows, the weight that minimizes it, and the verdicts of H1 to H7 from the measured numbers (so the tests can
recompute them from the written results).

Everything takes plain series, so the tests run on synthetic prices.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core import relative
from oq_tools.core.backtest import period_ends
from oq_tools.core.sim import simulate

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS = META["bars"]
EPS = 1e-12
INITIAL = 10_000.0
MONTHS = 12


# ---- mixes, lens, splice ----------------------------------------------------------------------------------

def mix(us: pd.Series, br: pd.Series, w_br: float, *, cost: float = 0.0, freq: str = "Yearly", delay: int = 0) -> pd.Series:
    """Equity (starting near 1) of `1 - w_br` in `us` and `w_br` in `br`, both price levels, over their common sessions. The target weights are bought
    at the first close and rebalanced at the close of the last session of each `freq` period (`"None"`: never), `delay` sessions later; `cost` is the
    fraction of the traded value paid on every order, the first purchase included."""
    if not 0.0 <= w_br <= 1.0:
        raise ValueError(f"the weight of the second series is a fraction between 0 and 1: got {w_br}")
    px = pd.concat({"US": us, "BR": br}, axis=1, join="inner").dropna()
    w = pd.DataFrame({"US": 1.0 - w_br, "BR": w_br}, px.index)
    pos = np.flatnonzero(period_ends(px.index, freq)) + delay
    schedule = px.index[pos[pos < len(px)]]
    return simulate(w, px, px, exec="close", cost=cost, min_change=0.0, schedule=schedule, initial=INITIAL).gross.equity / INITIAL


def to_brl(curve: pd.Series, ptax: pd.Series) -> pd.Series:
    """A dollar curve in reais: times the PTAX of the last day up to each session. Raises when the PTAX starts after the curve."""
    rate = ptax.reindex(ptax.index.union(curve.index)).ffill().reindex(curve.index)
    if rate.isna().any():
        raise ValueError(f"the PTAX starts on {ptax.index[0]:%Y-%m-%d}, after the curve's first session {curve.index[0]:%Y-%m-%d}: load an earlier PTAX")
    return curve * rate


def splice(old: pd.Series, new: pd.Series) -> pd.Series:
    """One level series (1 on `old`'s first date) that follows `old`'s returns up to `new`'s first date and `new`'s returns after it."""
    if old.index[-1] < new.index[0]:
        raise ValueError(f"the series leave a gap: old ends {old.index[-1]:%Y-%m-%d}, new starts {new.index[0]:%Y-%m-%d}; the return across it would be lost")
    r = pd.concat([old.pct_change().loc[:new.index[0]], new.pct_change().iloc[1:]])
    return (1.0 + r.fillna(0.0)).cumprod()


# ---- month-end statistics in the style of the post's site -----------------------------------------------------

def month_ends(curve: pd.Series) -> pd.Series:
    """The curve at the last session of each calendar month (the first point is the month the base day belongs to: the base day itself when it is a month end)."""
    return curve[~pd.Series(curve.index.to_period("M")).duplicated(keep="last").to_numpy()]


def monthly_returns(curve: pd.Series) -> pd.Series:
    return month_ends(curve).pct_change().dropna()


def correlation(a: pd.Series, b: pd.Series) -> float:
    """Correlation of the monthly returns of two curves."""
    return float(pd.concat([monthly_returns(a), monthly_returns(b)], axis=1, join="inner").corr().iloc[0, 1])


def rolling_correlation(a: pd.Series, b: pd.Series, months: int = 36) -> pd.Series:
    df = pd.concat([monthly_returns(a), monthly_returns(b)], axis=1, join="inner")
    return df.iloc[:, 0].rolling(months).corr(df.iloc[:, 1]).dropna()


def monthly_stats(curve: pd.Series, rf: pd.Series | None = None, market: pd.Series | None = None) -> dict:
    """What the post's table prints, from month-end values. CAGR over calendar days / 365.25; stdev of the monthly returns times the square root of 12;
    best and worst of the complete calendar years; maximum drawdown of the month-end values from their running peak; Sharpe and Sortino from the monthly
    excess over `rf` (a level curve, zero when None), the Sortino with the downside deviation sqrt(mean(min(excess, 0) ** 2)); `market` is the curve the
    correlation is read against."""
    m = month_ends(curve)
    r = m.pct_change().dropna()
    years = (curve.index[-1] - curve.index[0]).days / 365.25
    yearly = m[m.index.month == 12].pct_change().dropna()
    if len(yearly) == 0:
        raise ValueError("no complete calendar year in the window: statistics need a December month end after the first one")
    excess = r - (monthly_returns(rf).reindex(r.index).fillna(0.0) if rf is not None else 0.0)
    down = float(np.sqrt((np.minimum(excess, 0.0) ** 2).mean()))
    sd = float(r.std(ddof=1))
    out = {"final": float(curve.iloc[-1] / curve.iloc[0]), "cagr": float((curve.iloc[-1] / curve.iloc[0]) ** (1 / years) - 1), "stdev": sd * np.sqrt(MONTHS),
           "best_year": float(yearly.max()), "worst_year": float(yearly.min()), "max_dd": float((m / m.cummax() - 1).min()),
           "sharpe": float(excess.mean() / excess.std(ddof=1) * np.sqrt(MONTHS)), "sortino": float(excess.mean() / down * np.sqrt(MONTHS)) if down else None,
           "years": float(years), "months": int(len(r))}
    out["market_corr"] = None if market is None else correlation(curve, market)
    return out


def annual_returns(curve: pd.Series) -> pd.Series:
    """Calendar-year returns from month-end values; a first year that starts mid-year runs from the first month end, the last one is the year to date."""
    m = month_ends(curve)
    year = pd.Series(m.index.year, m.index)
    last = m.groupby(year.to_numpy()).last()
    ref = last.shift(1)
    ref.iloc[0] = m.iloc[0]
    out = last / ref - 1
    return out.iloc[1:] if (year == year.iloc[0]).sum() == 1 else out


# ---- losing windows and the verdicts -----------------------------------------------------------------------

def loss_share(curve: pd.Series, years: int) -> float:
    """The share of the holding periods of `years` (252 x years returns, entering on each session) that end below where they began."""
    growth = relative.windows(curve, pd.Series(1.0, curve.index), years)["growth_s"]
    return float((growth < 1.0).mean())


def min_loss_weight(grid: dict[float, float]) -> float:
    """The weight with the lowest share of losing windows; the lowest weight on a tie."""
    best = min(round(v, 12) for v in grid.values())
    return min(w for w, v in grid.items() if round(v, 12) == best)


def verdicts(parts: dict, bars: dict | None = None) -> dict:
    """H1 to H7 from the measured `parts` against the registered `bars` (meta.yaml): each is {"pass": bool, ...the numbers it read}.

    parts: parity {EWZ|US|MIX_80_20: {cagr, max_dd}} (the rebuilt post window), video {acc_mix, acc_us, acc_ewz, neg5_mix, min_weight}, p_gt1 (ten-year
    windows of the 80/20 over the United States), neg5_mix and neg5_us (the full window, dollars), corr_usd and corr_brl, min_weight_usd and
    min_weight_brl, cagr_gap_2015 (80/20 less the United States), passed_required (of the five required gates)."""
    b = BARS if bars is None else bars
    post = META["post_parity"]["portfolios"]
    h1 = {k: {"d_cagr": parts["parity"][k]["cagr"] - post[k]["cagr"], "d_max_dd": parts["parity"][k]["max_dd"] - post[k]["max_dd"]} for k in ("EWZ", "US", "MIX_80_20")}
    h1["pass"] = all(abs(v["d_cagr"]) <= b["h1"]["cagr_abs_max"] + EPS and abs(v["d_max_dd"]) <= b["h1"]["max_dd_abs_max"] + EPS for v in h1.values())
    v, h2b = parts["video"], b["h2"]
    h2 = {"a": v["acc_mix"] > v["acc_us"] and v["acc_mix"] > v["acc_ewz"],
          "b": h2b["neg5_share_low"] - EPS <= v["neg5_mix"] <= h2b["neg5_share_high"] + EPS,
          "c": h2b["min_weight_low"] - EPS <= v["min_weight"] <= h2b["min_weight_high"] + EPS}
    h2["pass"] = h2["a"] and h2["b"] and h2["c"]
    h5 = {"corr_gap": parts["corr_brl"] - parts["corr_usd"], "a": parts["corr_brl"] - parts["corr_usd"] <= b["h5"]["corr_gap_max"] + EPS,
          "b": parts["min_weight_brl"] <= parts["min_weight_usd"] + EPS}
    h5["pass"] = h5["a"] and h5["b"]
    return {"H1": h1, "H2": h2,
            "H3": {"p_gt1": parts["p_gt1"], "pass": parts["p_gt1"] >= b["h3"]["p_gt1_min"] - EPS},
            "H4": {"gap": parts["neg5_mix"] - parts["neg5_us"], "pass": parts["neg5_mix"] - parts["neg5_us"] <= b["h4"]["neg5_share_gap_max"] + EPS},
            "H5": h5,
            "H6": {"gap": parts["cagr_gap_2015"], "pass": parts["cagr_gap_2015"] < b["h6"]["cagr_gap_max"]},
            "H7": {"passed_required": parts["passed_required"], "pass": parts["passed_required"] <= b["h7"]["max_passed_required"]}}
