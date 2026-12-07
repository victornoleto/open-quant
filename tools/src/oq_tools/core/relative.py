"""A strategy judged against the benchmark its investor would otherwise hold.

`relative_equity` is the strategy curve over the benchmark curve, both renormalised to 1 on their first common date
(the "telltale" chart): above 1 the strategy is ahead of buy-and-hold, below 1 it is behind. The level of that
curve depends on the start date, so `windows` and `telltale` also measure the final ratio of every holding period
of a given length, entering on each session: P(ratio > 1), its quantiles and the annualised excess.

Ported from the legacy rolling comparison (letf-rotation research) and the telltale study's ratio statistics.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def _check(series: pd.Series, name: str) -> None:
    bad = ~np.isfinite(series.to_numpy(float)) | (series.to_numpy(float) <= 0)
    if bad.any():
        day = series.index[bad.argmax()]
        raise ValueError(f"{name} curve has a non-positive or missing value on {day:%Y-%m-%d}: "
                         "pass equity values (> 0), not returns, and drop dates before the series starts")


def _common(strategy: pd.Series, benchmark: pd.Series) -> pd.DataFrame:
    df = pd.concat({"s": strategy, "b": benchmark}, axis=1, join="inner")
    _check(df["s"], "strategy")
    _check(df["b"], "benchmark")
    if len(df) < 2:
        raise ValueError(f"strategy and benchmark share {len(df)} common dates; at least 2 are needed")
    return df


def relative_equity(strategy: pd.Series, benchmark: pd.Series) -> pd.Series:
    """Strategy ÷ benchmark on their common dates, both renormalised to 1 on the first one."""
    df = _common(strategy, benchmark)
    ratio = (df["s"] / df["s"].iloc[0]) / (df["b"] / df["b"].iloc[0])
    return ratio.rename("relative")


def relative_summary(ratio: pd.Series, *, warmup: int = TRADING_DAYS) -> dict:
    """Level statistics after `warmup` sessions; `end`, `excess_cagr` and the relative drawdown use the whole curve."""
    if warmup >= len(ratio):
        raise ValueError(f"warmup of {warmup} sessions leaves nothing of a {len(ratio)}-session curve")
    level = ratio.iloc[warmup:]
    days = (ratio.index[-1] - ratio.index[0]).days
    end = float(ratio.iloc[-1])
    return {"pct_above": float((level > 1).mean()), "min": float(level.min()),
            "min_date": level.idxmin().strftime("%Y-%m-%d"), "max": float(level.max()), "end": end,
            "excess_cagr": end ** (365.25 / days) - 1,
            "max_relative_drawdown": float((ratio / ratio.cummax() - 1).min()),
            "n_days": len(ratio), "warmup": warmup}


def windows(strategy: pd.Series, benchmark: pd.Series, years: int, *, warmup: int = 0) -> pd.DataFrame:
    """Every holding period of `years · 252` returns on the common dates, entering on each session from `warmup`."""
    df = _common(strategy, benchmark)
    w = years * TRADING_DAYS
    n = len(df)
    if n - 1 - warmup < w:
        raise ValueError(f"{n} common sessions (warmup {warmup}) do not cover one window of {years} years "
                         f"({w} returns)")
    s, b = df["s"].to_numpy(float), df["b"].to_numpy(float)
    gs, gb = s[warmup + w:] / s[warmup:n - w], b[warmup + w:] / b[warmup:n - w]
    return pd.DataFrame({"start": df.index[warmup:n - w], "end": df.index[warmup + w:], "growth_s": gs,
                         "growth_b": gb, "ratio": gs / gb})


def telltale(win: pd.DataFrame, years: int) -> dict:
    """Distribution of the final ratio over the windows of one horizon (from `windows`)."""
    q = win["ratio"].to_numpy(float)
    if not q.size:
        raise ValueError("no windows to summarise: the horizon is longer than the history")
    w = years * TRADING_DAYS
    p10, p25, median, p75, p90 = (float(v) for v in np.quantile(q, [.10, .25, .50, .75, .90]))
    lose = q[q < 1]
    return {"n_windows": int(q.size), "independent": round((q.size - 1 + w) / w, 1), "p_gt1": float((q > 1).mean()),
            "mean": float(q.mean()), "median": median, "gmean": float(np.exp(np.log(q).mean())),
            "p10": p10, "p25": p25, "p75": p75, "p90": p90,
            "excess_ann_p50": median ** (1 / years) - 1, "excess_ann_p10": p10 ** (1 / years) - 1,
            "mean_when_lose": float(lose.mean()) if lose.size else None,
            "worst": float(q.min()), "best": float(q.max())}
