"""Research Charts.

Observations (by date, by asset or by event) with measures computed over the market series, filters, a summary and
a fit (poly, bins, 2D grid). The request is a `study`.


Implemented: `parity: "independent"`; observations `date`, `asset` and `event`; sources `market` (return/level/
drawdown), `vix` (level), `signal` (a Signal Analyzer expression, `at_date`) and `derived` (difference/ratio); fits
`none`, `poly`, `bins` and `grid`. Raise `NotImplementedError`: `issuer`/`company`/`fiscal_period` (company
fundamentals, no local source), `synthetic` (illustrative series, no local source), `parity` ≠ independent and
currency ≠ USD.

Rules:
- calendar windows use the last session of each month/year; return = v[end]/v[base] − 1 in %, unrounded;
  the base day is not an observation; the 1st observation is the 1st period end ≥ `start_date`;
- `concurrent` and `trailing` look back `window` months/years/sessions; `forward` looks ahead and **does not go past
  `end_date`** (it stays `null`, `missing` = "incomplete forward window", and counts in `exclusions`);
- `drawdown`: worst drop of the close below the running peak inside the window, the peak starts at the anchor;
- a failing condition removes the observation ("condition not satisfied"); event: a crossing between consecutive
  closes, with a cooldown in sessions from the last retained crossing ("cooldown crossings");
- `asset`: one row per ticker on the last period date ≤ `end_date`, sorted by decreasing `y`;
- `poly`: `np.polyfit` (highest degree first), 100 points between min and max of X; `bins`: steps (2 points per
  band) with the statistic of Y; `grid`: cells `bin-i-j` (i = Y band, j = X band) with each outcome's statistic.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np
import pandas as pd

from oq_tools.core import market as data
from oq_tools.core.backtest import PERIOD_KEYS
from oq_tools.tactical.dual_signal import _bin, edges
from oq_tools.tactical.signal import expression
from oq_tools.core.tickers import native_start, series as ticker_series
from oq_tools.core.validate import checked

SAMPLING = ("Daily", "Weekly", "Monthly", "Yearly")
UNSUPPORTED_SOURCES = {"issuer": "company fundamentals (no local source)",
                       "synthetic": "illustrative generated series (no local source)"}

M_BASE = [
    "A return is end value over start value minus one, in percent, computed before rounding. Calendar periods run "
    "between the last closes of their sessions.",
    "All values are in USD. Every outcome is measured on the observations it has, with its own count.",
    "Returns follow the chosen basis, price only or with dividends reinvested. A regular security needs a real close "
    "on both ends of the window; built and uploaded series keep their own history.",
]
M_YEARS = ("A full calendar year runs from the last close of the year before. A partial first year and the current year "
           "use the dates actually observed, without annualizing.")
M_DRAWDOWN = "Drawdown is the deepest fall from the highest close so far, counted from the first close of each window."
M_VIX = "VIX comes from the Cboe closes published by FRED (VIXCLS); days without a quote stay empty."
M_EVENT = ("A crossing compares two consecutive closes. Each kept crossing blocks the next {n} sessions. Returns "
           "from the event close describe what followed; they are not a forecast.")

OPS = {"gt": lambda a, b: a > b, "gte": lambda a, b: a >= b, "lt": lambda a, b: a < b, "lte": lambda a, b: a <= b,
       "eq": lambda a, b: a == b}
INCOMPLETE = "incomplete forward window"


def _check(body: dict) -> None:
    if body.get("parity", "independent") != "independent":
        raise NotImplementedError("parity signal/dual is delegated to the Signal/Dual Analyzer and is not "
                                  "implemented here")
    if body.get("target_currency", "USD") != "USD":
        raise NotImplementedError("currency ≠ USD is not supported")
    obs = body.get("observation", "date")
    if obs in ("company", "fiscal_period"):
        raise NotImplementedError(f"observation {obs}: company fundamentals (no local source)")
    if obs not in ("date", "asset", "event"):
        raise ValueError(f"invalid observation: {obs}")
    if body.get("sampling", "Monthly") not in SAMPLING:
        raise ValueError(f"invalid sampling: {body.get('sampling')}")
    ids = [m["id"] for m in body["measures"]]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate measure id")
    for m in body["measures"]:
        if m.get("source", "market") in UNSUPPORTED_SOURCES:
            raise NotImplementedError(f"source {m['source']}: {UNSUPPORTED_SOURCES[m['source']]}")
        if m.get("source", "market") not in ("market", "vix", "signal", "derived"):
            raise ValueError(f"invalid source: {m.get('source')}")
    if obs == "event" and not body.get("event"):
        raise ValueError("observation event needs `event`")


# --- series ------------------------------------------------------------------------------------------------------


@cache
def _price(ticker: str) -> pd.Series:
    return data.load(ticker, price_only=True).set_index("date").value


def _series(m: dict, ticker: str) -> pd.Series:
    if m.get("source") == "vix":
        return data.load_indicator("VIX")
    return _price(ticker) if m.get("basis", "total") == "price" else ticker_series(ticker)


def _last_on_or_before(index: pd.DatetimeIndex, ts: pd.Timestamp) -> int:
    """Position of the last session ≤ ts (−1 if there is none)."""
    return int(index.searchsorted(ts, side="right")) - 1


def _month_end(t: pd.Timestamp, k: int) -> pd.Timestamp:
    """End of the calendar month k months after (or before, k < 0) the month of t."""
    return (t.to_period("M") + k).end_time.normalize()


def _shift(index: pd.DatetimeIndex, i: int, m: dict, sign: int) -> int | None:
    """Position of the session `window` months/years/sessions after (sign=+1) or before (−1) position i; None without data."""
    n, unit = int(m.get("window", 1)), m.get("window_unit", "months")
    if unit == "sessions":
        j = i + sign * n
        return j if 0 <= j < len(index) else None
    t = index[i]
    if unit == "months":
        target = _month_end(t, sign * n)
    elif unit == "years":
        target = pd.Timestamp(year=t.year + sign * n, month=12, day=31)
    else:
        raise ValueError(f"invalid window_unit: {unit}")
    j = _last_on_or_before(index, target)
    if j < 0 or (sign < 0 and target < index[0]) or (sign > 0 and target > index[-1]):
        return None
    return j


def _drawdown(v: np.ndarray) -> tuple[float, int, int]:
    """Worst drop below the running peak (the peak starts at the 1st position): (drop in %, peak, trough)."""
    peak = np.maximum.accumulate(v)
    dd = v / peak - 1
    k = int(np.argmin(dd))
    return float(dd[k]) * 100, int(np.argmax(v[: k + 1])), k


def _iso(ts) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m-%d")


class _Ctx:
    def __init__(self, body: dict, end: pd.Timestamp):
        self.body, self.end = body, end
        self.measures = {m["id"]: m for m in body["measures"]}


def _blank(note: str = "") -> dict:
    return {"start_date": "", "end_date": "", "note": note}


def _compute(ctx: _Ctx, m: dict, ticker: str, t: pd.Timestamp, done: dict) -> tuple[float | None, dict, str | None]:
    """Value, `inputs` and reason for absence of measure m on date t (observation of `ticker`)."""
    src, metric = m.get("source", "market"), m.get("metric", "return")
    timing = m.get("timing", "concurrent")
    if src == "derived":
        a, b = done.get(m["left"]), done.get(m["right"])
        if a is None or b is None or a[0] is None or b[0] is None:
            return None, _blank(), "missing input"
        if metric == "difference":
            val, word = a[0] - b[0], "difference"
        elif metric == "ratio":
            val, word = (a[0] / b[0] if b[0] else math.nan), "ratio"
        else:
            raise ValueError(f"invalid derived metric: {metric}")
        inp = {**a[1], "note": f"{word} of {m['left']} and {m['right']}"}
        return val, inp, None
    if src == "signal":
        s = expression(m["signal"])
        v = s.get(t, np.nan)
        inp = {"start_date": _iso(t), "end_date": _iso(t), "note": ""}
        return (None, _blank(), "missing signal") if pd.isna(v) else (float(v), inp, None)
    tk = m.get("ticker") or ticker
    s = _series(m, tk)
    if src == "vix" or metric == "level":
        v = s.get(t, np.nan)
        inp = {"start_date": _iso(t), "end_date": _iso(t), "note": ""}
        return (None, _blank(), "missing quote") if pd.isna(v) else (float(v), inp, None)
    idx = s.index
    i = _last_on_or_before(idx, t)
    if i < 0 or idx[i] != t:
        return None, _blank(), "missing close"
    years = m.get("window_unit", "months") == "years"
    if timing == "forward":
        j = _shift(idx, i, m, +1)
        if j is None or idx[j] > ctx.end:
            return None, {"start_date": _iso(t), "end_date": "", "note": ""}, INCOMPLETE
        a, b, note = i, j, ""
    else:
        j = _shift(idx, i, m, -1)
        if j is None:
            return None, _blank(), "insufficient history"
        a, b = j, i
        note = "Full year" if years else ""
    inp = {"start_date": _iso(idx[a]), "end_date": _iso(idx[b]), "note": note}
    if metric == "return":
        return float(s.iloc[b] / s.iloc[a] - 1) * 100, inp, None
    if metric == "drawdown":
        dd, p, k = _drawdown(s.iloc[a: b + 1].to_numpy())
        inp["note"] = (note + " · " if note else "") + f"Peak {_iso(idx[a + p])}, trough {_iso(idx[a + k])}"
        return dd, inp, None
    raise ValueError(f"invalid metric: {metric}")


# --- sampling ----------------------------------------------------------------------------------------------------


def _universe_index(body: dict) -> pd.DatetimeIndex:
    tks = sorted({m.get("ticker") or t for m in body["measures"] if m.get("source", "market") == "market"
                  for t in ([m["ticker"]] if m.get("ticker") else body["universe"])} or set(body["universe"]))
    idx = None
    for t in tks:
        i = ticker_series(t).index
        idx = i if idx is None else idx.union(i)
    if idx is None:
        idx = data.load_indicator("VIX").index
    return idx


def _period_ends(index: pd.DatetimeIndex, freq: str, offset: int) -> pd.DatetimeIndex:
    if freq == "Daily":
        return index
    key = pd.Index(PERIOD_KEYS[freq](index))
    ends = np.r_[key[1:] != key[:-1], True]
    pos = np.nonzero(ends)[0] - offset
    return index[pos[pos >= 0]]


def _event_dates(ctx: _Ctx, body: dict, start: pd.Timestamp, exclusions: dict) -> list[pd.Timestamp]:
    ev = body["event"]
    m = ctx.measures[ev["measure"]]
    tk = m.get("ticker") or (body["universe"][0] if body["universe"] else "")
    s = _series(m, tk)
    dates = list(s.index[(s.index <= ctx.end)])
    vals = np.array([_compute(ctx, m, tk, t, {})[0] if m.get("source") != "vix" else s.loc[t] for t in dates],
                    dtype=object)
    vals = np.array([np.nan if v is None else v for v in vals], dtype=float)
    thr, above, cooldown = float(ev["threshold"]), ev.get("direction", "above") == "above", int(ev.get("cooldown", 0))
    out, last, dropped = [], None, 0
    for i in range(1, len(dates)):
        if dates[i] < start or np.isnan(vals[i]) or np.isnan(vals[i - 1]):
            continue
        cross = (vals[i - 1] <= thr < vals[i]) if above else (vals[i - 1] >= thr > vals[i])
        if not cross:
            continue
        if last is not None and i - last < cooldown:
            dropped += 1
            continue
        out.append(dates[i])
        last = i
    if dropped:
        exclusions["cooldown crossings"] = dropped
    return out


# --- fit ---------------------------------------------------------------------------------------------------------


def _stat(vals: np.ndarray, stat: str) -> float | None:
    if len(vals) == 0:
        return None
    if stat == "MEDIAN":
        return float(np.median(vals))
    if stat == "GEOM":
        return float((np.prod(1 + vals / 100) ** (1 / len(vals)) - 1) * 100)
    return float(vals.mean())


def _fit(summ: dict, rows: list[dict], measures: dict) -> tuple[list, list, list]:
    """(fit, coefficients, cells) of `summaries.fit`."""
    mode = summ.get("fit", "none")
    xi, yi = summ.get("x"), summ.get("y")
    if mode == "none" or not xi or not yi:
        return [], [], []
    use = [r for r in rows if r["values"].get(xi) is not None and r["values"].get(yi) is not None]
    if not use:
        return [], [], []
    xs = np.array([r["values"][xi] for r in use])
    ys = np.array([r["values"][yi] for r in use])
    stat = summ.get("statistic", "ARITH")
    if mode == "poly":
        deg = int(summ.get("degree", 1))
        coeffs = np.polyfit(xs, ys, deg)  # highest degree first (≠ Signal Analyzer, which puts the intercept first)
        grid = np.linspace(xs.min(), xs.max(), 100)
        return [grid.tolist(), np.polyval(coeffs, grid).tolist()], coeffs.tolist(), []
    xb = summ.get("x_bins", {})
    ex = edges(xs, xb.get("mode", "QUINTILE"), int(xb.get("count", 5)), xb.get("edges"))
    if mode == "bins":
        bx = _bin(xs, ex)
        k = len(ex) - 1
        fx, fy = [], []
        for b in range(k):
            st = _stat(ys[bx == b], stat)
            fx += [float(ex[b]), float(ex[b + 1])]
            fy += [st, st]
        return [fx, fy], [], []
    if mode == "grid":
        yb = summ.get("y_bins", {})
        ey = edges(ys, yb.get("mode", "QUINTILE"), int(yb.get("count", 5)), yb.get("edges"))
        bx, by = _bin(xs, ex), _bin(ys, ey)
        outs = summ.get("outcomes", [])
        cells = []
        for i in range(len(ey) - 1):
            for j in range(len(ex) - 1):
                sel = [n for n in range(len(use)) if by[n] == i and bx[n] == j]
                vals, counts = {}, {}
                for o in outs:
                    ov = np.array([use[n]["values"][o] for n in sel if use[n]["values"].get(o) is not None])
                    vals[o], counts[o] = _stat(ov, stat), int(len(ov))
                cells.append({"id": f"bin-{i}-{j}", "x_left": float(ex[j]), "x_right": float(ex[j + 1]),
                              "y_left": float(ey[i]), "y_right": float(ey[i + 1]), "count": len(sel),
                              "values": vals, "counts": counts, "row_ids": [use[n]["id"] for n in sel]})
        return [], [], cells
    raise ValueError(f"invalid fit: {mode}")


# --- run ---------------------------------------------------------------------------------------------------------


def _column(m: dict) -> dict:
    return {"id": m["id"], "label": m.get("label", ""), "source": m.get("source", "market"),
            "metric": m.get("metric", "return"), "ticker": m.get("ticker", ""), "unit": m.get("unit", "percent"),
            "basis": m.get("basis", "total"), "timing": m.get("timing", "concurrent"), "window": m.get("window", 1),
            "window_unit": m.get("window_unit", "months"), "left": m.get("left"), "right": m.get("right"),
            "signal": m.get("signal"), "forward": m.get("forward")}


@checked
def run(body: dict) -> dict:
    _check(body)
    mode = body.get("observation", "date")
    summ = body.get("summaries", {})
    index = _universe_index(body)
    start = pd.Timestamp(body.get("start_date") or "1800-01-01")
    end = pd.Timestamp(body["end_date"]) if body.get("end_date") else index[-1]
    ctx = _Ctx(body, end)
    freq, offset = body.get("sampling", "Monthly"), int(body.get("offset", 0))
    exclusions: dict[str, int] = {}

    # candidate rows: (date, ticker)
    if mode == "event":
        cands = [(t, "") for t in _event_dates(ctx, body, start, exclusions)]
    else:
        ends = _period_ends(index, freq, offset)
        ends = ends[ends <= end]
        if not len(ends):
            raise ValueError(f"no data up to {end.date()}: the window ends before the first period of the calendar")
        if mode == "date":
            cands = [(t, "") for t in ends[ends >= start]]
        else:
            t = ends[-1]
            cands = [(t, tk) for tk in body["universe"]]

    rows = []
    for t, tk in cands:
        done: dict = {}
        vals, inputs, missing = {}, {}, {}
        for m in body["measures"]:
            val, inp, why = _compute(ctx, m, tk, t, done)
            done[m["id"]] = (val, inp)
            vals[m["id"]], inputs[m["id"]] = val, inp
            if why:
                missing[m["id"]] = why
        oid = f"{tk}@{_iso(t)}" if mode == "asset" else _iso(t)
        rows.append({"id": oid, "date": _iso(t), "label": tk or _iso(t), "ticker": tk, "values": vals,
                     "inputs": inputs, "missing": missing})

    # conditions
    kept = []
    for r in rows:
        ok = True
        for c in body.get("conditions", []):
            a = r["values"].get(c["measure"])
            b = r["values"].get(c["other"]) if c.get("other") else c.get("value")
            if a is None or b is None or not OPS[c["op"]](a, b):
                ok = False
                break
        if ok:
            kept.append(r)
        else:
            exclusions["condition not satisfied"] = exclusions.get("condition not satisfied", 0) + 1
    rows = kept
    for r in rows:
        for mid, why in r["missing"].items():
            if why == INCOMPLETE:
                exclusions[f"{mid}: {why}"] = exclusions.get(f"{mid}: {why}", 0) + 1

    if mode == "asset" and summ.get("y"):  # order: decreasing y, missing ones last (stable)
        rows.sort(key=lambda r: (r["values"].get(summ["y"]) is None, -(r["values"].get(summ["y"]) or 0.0)))

    summaries = {}
    for m in body["measures"]:
        v = [r["values"][m["id"]] for r in rows if r["values"].get(m["id"]) is not None]
        summaries[m["id"]] = {"count": len(v), "mean": float(np.mean(v)) if v else None}
    fit, coeffs, cells = _fit(summ, rows, ctx.measures)

    meth = list(M_BASE)
    ms = body["measures"]
    if any(m.get("window_unit") == "years" and m.get("source", "market") == "market" for m in ms):
        meth.append(M_YEARS)
    if any(m.get("metric") == "drawdown" for m in ms):
        meth.append(M_DRAWDOWN)
    if any(m.get("source") == "vix" for m in ms):
        meth.append(M_VIX)
    if mode == "event":
        meth.append(M_EVENT.format(n=int(body["event"].get("cooldown", 0))))

    tickers = sorted({t for t in body["universe"]} | {m["ticker"] for m in ms
                                                       if m.get("source", "market") == "market" and m.get("ticker")})
    limiting = ""
    if mode == "date" and tickers:
        firsts = {t: native_start(t) for t in tickers}
        if start < max(firsts.values()):
            limiting = max(firsts, key=lambda t: firsts[t])
    return {
        "columns": [_column(m) for m in ms],
        "observations": rows, "summaries": summaries, "cells": cells,
        "start_date": rows[0]["date"] if rows else "", "end_date": rows[-1]["date"] if rows else "",
        "as_of": body.get("end_date") or _iso(index[-1]), "limiting_ticker": limiting,
        "methodology": meth, "exclusions": exclusions,
        "permissions": {"setup_link": True, "image": False, "csv": False}, "errors": [],
        "native_signal": None, "native_dual": None, "fit": fit, "coefficients": coeffs,
        "currency_usage": [{"ticker": t, "native_currency": "USD", "target_currency": "USD", "converted": False}
                           for t in tickers],
    }
