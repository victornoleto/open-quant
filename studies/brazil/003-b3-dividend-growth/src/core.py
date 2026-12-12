"""Rules of study brazil/003: dividend-growth selection on the B3.

The exchange's bars are raw and its split series is incomplete, so the rules here (all in meta.yaml before the first run) are: find the jumps of the tape and
class them (bad print, recorded event, inferred split, residual), build a total-return index per share from price, share multipliers and gross cash, put the
yearly dividends per share on a constant share basis, rank by their growth on the universe of each year and hold the top names at equal weight through
`oq_tools.core.sim.simulate`. Everything takes plain series, so the tests run on synthetic bars.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core.sim import simulate

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS = META["bars"]
RULES = META["split_rule"]
FIRST_YEAR = 1998
FIRST_DAY = pd.Timestamp(f"{FIRST_YEAR}-01-01")
INITIAL = 10_000.0
EPS = 1e-12
SHARE = re.compile(r"([A-Z0-9]{4})([3-8]|11)")


def is_candidate(ratio: float) -> bool:
    """A close over close ratio large enough to be looked at as a possible share event."""
    return ratio <= RULES["candidate"]["low"] + EPS or ratio >= RULES["candidate"]["high"] - EPS


# ---- the jumps of the tape -----------------------------------------------------------------------------------

def _drop_bad_prints(c: np.ndarray) -> list[int]:
    """Positions of the one-day quote errors: a candidate jump whose next close is back near the close before it."""
    low, high = RULES["bad_print"]["low"], RULES["bad_print"]["high"]
    ratio = c[1:] / c[:-1]
    flagged = np.flatnonzero((ratio <= RULES["candidate"]["low"] + EPS) | (ratio >= RULES["candidate"]["high"] - EPS)) + 1
    dropped: list[int] = []
    for i in flagged:
        prev = i - 1
        while prev in dropped:
            prev -= 1
        if i + 1 < len(c) and is_candidate(c[i] / c[prev]) and low <= c[i + 1] / c[prev] <= high:
            dropped.append(int(i))
    return dropped


def _infer(c: np.ndarray, v: np.ndarray, j: int) -> float | None:
    """The share multiplier of an unrecorded split at position `j`, or None when the price level or the volume does not confirm one."""
    r = RULES["inferred"]
    k = c[j - 1] / c[j]
    factor = min(r["factors"], key=lambda f: abs(np.log(k / f)))
    if abs(np.log(k / factor)) > np.log(r["factor_log_tolerance"]) + EPS:
        return None
    before, after = c[max(j - r["level_bars"], 0):j], c[j:j + r["level_bars"]]
    if min(len(before), len(after)) < r["level_min_bars"]:
        return None
    if abs(np.log(np.median(after) / np.median(before) * factor)) > np.log(r["level_log_tolerance"]) + EPS:
        return None
    vb, va = v[max(j - r["volume_bars"], 0):j], v[j:j + r["volume_bars"]]
    if min(len(vb), len(va)) < r["volume_min_bars"] or not (np.nanmedian(vb) > 0 and np.nanmedian(va) > 0):
        return None
    moved = np.log(np.nanmedian(va) / np.nanmedian(vb))
    if moved * np.sign(np.log(factor)) < r["volume_share"] * abs(np.log(factor)) - EPS:
        return None
    return float(factor)


def detect_jumps(bars: pd.DataFrame, splits: pd.Series | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """`bars` (columns c, v, by date) of one ticker and its recorded `splits` (date -> multiplier) -> the bars without the quote errors and one row per
    jump: date, kind (bad_print, registered, inferred, residual), ratio (close over the close before), factor, events (the recorded dates used)."""
    bars = bars[bars["c"] > 0]
    rows: list[dict] = []
    c = bars["c"].to_numpy(float)
    if len(c) > 1:
        bad = _drop_bad_prints(c)
        rows = [{"date": bars.index[i], "kind": "bad_print", "ratio": float(c[i] / c[i - 1]), "factor": np.nan, "events": ()} for i in bad]
        if bad:
            keep = np.ones(len(c), bool)
            keep[bad] = False
            bars = bars[keep]
            c = bars["c"].to_numpy(float)
    v, idx = bars["v"].to_numpy(float), bars.index
    found = [j for j in range(1, len(c)) if is_candidate(c[j] / c[j - 1])]
    matched: dict[int, list[tuple[pd.Timestamp, float]]] = {}
    lag = pd.offsets.BDay(RULES["registered"]["business_days"])
    if splits is not None and found:
        for day, factor in splits[splits.index >= FIRST_DAY].items():
            near = [j for j in found if idx[j - 1] < day <= idx[j] + lag or idx[j] - lag <= day <= idx[j] + lag]
            if near:
                matched.setdefault(min(near, key=lambda j: abs((idx[j] - day).days)), []).append((day, float(factor)))
    for j in found:
        row = {"date": idx[j], "ratio": float(c[j] / c[j - 1]), "events": ()}
        if j in matched:
            row |= {"kind": "registered", "factor": float(np.prod([f for _, f in matched[j]])), "events": tuple(d for d, _ in matched[j])}
        else:
            factor = _infer(c, v, j)
            row |= {"kind": "residual", "factor": np.nan} if factor is None else {"kind": "inferred", "factor": factor}
        rows.append(row)
    jumps = pd.DataFrame(rows, columns=["date", "kind", "ratio", "factor", "events"])
    return bars, jumps.sort_values("date", ignore_index=True)


def effective_events(index: pd.DatetimeIndex, splits: pd.Series | None, jumps: pd.DataFrame, *, inferred: bool = True) -> pd.Series:
    """Date -> share multiplier: recorded events (moved to their jump day when they explain one, else on their own date) and, with `inferred`, the
    inferred ones. Events before 1998 are ignored."""
    events: dict[pd.Timestamp, float] = {}
    used: set[pd.Timestamp] = set()
    for row in jumps.itertuples():
        if row.kind == "registered":
            events[row.date] = events.get(row.date, 1.0) * row.factor
            used |= set(row.events)
        elif row.kind == "inferred" and inferred:
            events[row.date] = events.get(row.date, 1.0) * row.factor
    if splits is not None:
        for day, factor in splits[splits.index >= FIRST_DAY].items():
            if day not in used:
                events[day] = events.get(day, 1.0) * float(factor)
    return pd.Series(events, pd.DatetimeIndex(list(events)), dtype=float).sort_index()


# ---- total return and dividends per share -----------------------------------------------------------------------

def total_return_index(close: pd.Series, events: pd.Series, cash: pd.Series | None = None, *, zero=()) -> pd.Series:
    """r[t] = m[t] (c[t] + d[t]) / c[t-1] - 1 over consecutive bars. An event or a dividend dated between two bars counts on the second; a dividend paid
    before a split that falls on the same bar is restated per new share. `zero`: days whose return is set to 0 (H7)."""
    idx = close.index
    events = events.set_axis(pd.DatetimeIndex(events.index))
    m, d = np.ones(len(idx)), np.zeros(len(idx))
    for day, factor in events.items():
        p = idx.searchsorted(day)
        if 0 < p < len(idx):
            m[p] *= factor
    if cash is not None:
        for day, amount in cash.items():
            p = idx.searchsorted(day)
            if 0 < p < len(idx):
                d[p] += amount / float(np.prod(events[(events.index > day) & (events.index <= idx[p])].to_numpy()))
    c = close.to_numpy(float)
    r = np.zeros(len(idx))
    r[1:] = m[1:] * (c[1:] + d[1:]) / c[:-1] - 1.0
    r[idx.isin(pd.DatetimeIndex(list(zero)))] = 0.0
    return pd.Series(np.cumprod(1.0 + r), idx)


def annual_dps(dividends: pd.Series, events: pd.Series, *, upto: pd.Timestamp | None = None) -> pd.Series:
    """Calendar year of the ex date -> gross dividends per share from 1998 on, each amount divided by every multiplier after it."""
    events = events.set_axis(pd.DatetimeIndex(events.index))
    d = dividends[dividends.index >= FIRST_DAY]
    if upto is not None:
        d = d[d.index <= upto]
    basis = np.array([float(np.prod(events[events.index > day].to_numpy())) for day in d.index])
    out = d / basis if len(d) else d
    return out.groupby(out.index.year).sum()


def endpoint_cagr(dps: pd.Series, year: int, lookback: int) -> float:
    """The post's formula between year - lookback and year; NaN without a payment in both."""
    first, last = dps.get(year - lookback, 0.0), dps.get(year, 0.0)
    if year - lookback < FIRST_YEAR or not (first > 0 and last > 0):
        return np.nan
    return float((last / first) ** (1.0 / lookback) - 1.0)


def loglinear_growth(dps: pd.Series, year: int, lookback: int) -> float:
    """Least-squares slope of log(DPS) on the year, over the years of the lookback with a payment."""
    years = [y for y in range(year - lookback, year + 1) if dps.get(y, 0.0) > 0]
    if year - lookback < FIRST_YEAR or len(years) < -(-lookback // 2) + 1:
        return np.nan
    return float(np.polyfit(np.array(years, float) - year, np.log([dps[y] for y in years]), 1)[0])


METRICS = {"endpoint": endpoint_cagr, "loglinear": loglinear_growth}


def signal(dps: pd.Series, year: int, metric: str, lookback: int, consistency: bool) -> float:
    if consistency and not all(dps.get(y, 0.0) > 0 for y in range(year - lookback, year + 1)):
        return np.nan
    return METRICS[metric](dps, year, lookback)


# ---- universe, selection, portfolio -----------------------------------------------------------------------------

def ticker_class(symbol: str) -> tuple[str, int] | None:
    """(issuer code, class) of a share or unit ticker; None for anything else (BDRs, receipts, rights, odd lots)."""
    m = SHARE.fullmatch(symbol)
    return (m[1], int(m[2])) if m else None


def eligible_universe(stats: pd.DataFrame, *, sessions: int, issuers: set[str], size: int = 100, min_share: float = 0.8,
                      allowed: set[str] | None = None) -> list[str]:
    """The universe of one year, most liquid first. `stats` (by ticker: days traded, liquidity); `issuers`: the codes with a class 3 to 8 ticker,
    the only ones whose class 11 counts; one ticker per issuer."""
    s = stats[stats["days"] >= min_share * sessions - EPS].sort_values("liquidity", ascending=False, kind="stable")
    out, seen = [], set()
    for symbol in s.index:
        parsed = ticker_class(symbol)
        if parsed is None or (allowed is not None and symbol not in allowed):
            continue
        issuer, cls = parsed
        if issuer in seen or (cls == 11 and issuer not in issuers):
            continue
        seen.add(issuer)
        out.append(symbol)
        if len(out) == size:
            break
    return out


def select_top(signals: dict[str, float], order: list[str], top: int) -> list[str]:
    """The `top` highest signals; ties go to the name that comes first in `order` (the liquidity rank)."""
    ranked = [t for t in order if np.isfinite(signals.get(t, np.nan))]
    return sorted(ranked, key=lambda t: -signals[t])[:top]


def target_weights(formations: dict[pd.Timestamp, list[str]]) -> pd.DataFrame:
    """Formation day x ticker, equal weight over the names chosen that day."""
    cols = sorted({t for names in formations.values() for t in names})
    w = pd.DataFrame(0.0, pd.DatetimeIndex(sorted(formations)), cols)
    for day, names in formations.items():
        if names:
            w.loc[day, list(names)] = 1.0 / len(names)
    return w


def run_portfolio(weights: pd.DataFrame, closes: pd.DataFrame, opens: pd.DataFrame, *, cost: float = 0.0, exec: str = "close", start=None,
                  end=None) -> pd.Series:
    """Equity (1 before the first trade) of the formations in `weights`, traded at each of its days. `closes` must be forward filled, so a stock that
    stops trading is sold at its last value."""
    start = weights.index[0] if start is None else start
    sim = simulate(weights, opens, closes, start=start, end=end, exec=exec, cost=cost, min_change=0.0, schedule=weights.index, initial=INITIAL)
    return sim.gross.equity / INITIAL


# ---- parity with the post and the verdicts ----------------------------------------------------------------------

def rank_growth(dps: dict[str, pd.Series], min_years: int, *, last_year: int = 2022) -> list[dict]:
    """The post's ranking: endpoint growth from the first paying year to `last_year`, for tickers with at least `min_years` between them."""
    rows = []
    for t, s in dps.items():
        paid = s[s > 0]
        if paid.empty or last_year - paid.index[0] < min_years or not s.get(last_year, 0.0) > 0:
            continue
        first = int(paid.index[0])
        rows.append({"ticker": t, "first": first, "first_total": float(paid.iloc[0]), "last_total": float(s[last_year]),
                     "cagr": float((s[last_year] / paid.iloc[0]) ** (1.0 / (last_year - first)) - 1.0)})
    return sorted(rows, key=lambda r: (-r["cagr"], r["ticker"]))


def parity(dps: dict[str, pd.Series], post: dict, *, top: int = 10, last_year: int = 2022) -> dict:
    """H1: the post's ten tickers over the post's own years, and the post's rule applied to every ticker with dividends."""
    bar = BARS["h1"]
    tickers = {}
    for t, p in post.items():
        s = dps.get(t, pd.Series(dtype=float))
        a, b = s.get(p["first"], 0.0), s.get(last_year, 0.0)
        mine = float((b / a) ** (1.0 / (last_year - p["first"])) - 1.0) if a > 0 and b > 0 else None
        tickers[t] = {"first": p["first"], "post": p["cagr"], "rebuilt": mine, "diff": None if mine is None else mine - p["cagr"],
                      "first_total": float(a), "last_total": float(b)}
    rows = rank_growth(dps, bar["min_years"], last_year=last_year)
    within = sum(v["diff"] is not None and abs(v["diff"]) <= bar["ticker_tolerance"] + EPS for v in tickers.values())
    return {"tickers": tickers, "within": int(within), "ranked": len(rows), "rebuilt_top": rows[:top],
            "in_top": len({r["ticker"] for r in rows[:top]} & set(post))}


def verdicts(parts: dict, bars: dict | None = None) -> dict:
    """H1 to H8 from the measured `parts` against the registered `bars`: each is {"pass": bool, ...the numbers it read}."""
    b = BARS if bars is None else bars
    out = {"H1": {"within": parts["within"], "in_top": parts["in_top"],
                  "pass": parts["within"] >= b["h1"]["min_tickers_within"] and parts["in_top"] >= b["h1"]["min_in_top10"]},
           "H2": {"gap": parts["gap_ibov"], "pass": parts["gap_ibov"] > b["h2"]["cagr_gap_min"]},
           "H3": {"gap": parts["gap_divo"], "pass": parts["gap_divo"] > b["h3"]["cagr_gap_min"]},
           "H4": {"gap": parts["gap_h4"], "pass": parts["gap_h4"] > b["h4"]["cagr_gap_min"]},
           "H5": {"p_gt1": parts["p_gt1"], "pass": parts["p_gt1"] >= b["h5"]["p_gt1_min"] - EPS},
           "H6": {"gap": parts["gap_today"], "pass": parts["gap_today"] >= b["h6"]["cagr_gap_min"] - EPS}}
    ok = abs(parts["gap_neutral"]) < b["h7"]["cagr_abs_max"]
    out["H7"] = {"gap": parts["gap_neutral"], "residual_share": parts["residual_share"], "pass": ok,
                 "large": bool(not ok or parts["residual_share"] > b["h7"]["residual_share_large"])}
    out["H8"] = {"passed_required": parts["passed_required"], "pass": parts["passed_required"] <= b["h8"]["max_passed_required"]}
    return out
