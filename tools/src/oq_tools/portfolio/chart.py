"""Chart: OHLC bars of US stocks/ETFs (never simulated tickers), adjusted for corporate actions.

What is **data** (supplied by the caller, from a market data provider): the `raw` and `native` bars, the asset
name, `source`, `fetched_at`, `stale`, `market_open`, `next_refresh_at`, the session calendar (`opens_at`,
`closes_at`, `previous_closes_at`) and the corporate actions themselves (splits and distributions).

What is **computed** here, from the `raw` bars plus the corporate actions:
- `split`: prices ÷ ratio and volume × ratio for every bar before the split;
- `total`: `split` and, for every bar before an ex-distribution date, prices × C/(C + D), with D the distribution (in
  `raw` units) and C the `raw` close of the ex-date itself (volume as in `split`);
- `1w`: aggregation of the adjusted daily bars (open of the 1st, high, low, close of the last, summed volume;
  calendar week, label = Monday), with the last week `partial` until Friday closes.

`native` (and intraday bars) are provider data as is. Indicators (SMA/EMA/RSI/VWAP…) are not implemented
here.
"""
from __future__ import annotations

import datetime as dt
from fractions import Fraction
from zoneinfo import ZoneInfo
from oq_tools.core.validate import checked

ADJUSTMENTS = ("raw", "split", "total", "native")
INTRADAY = ("15m", "30m", "1h", "4h")
_NOT_SIM = ("CASHX", "TBILL", "INFLATION")
_NY = ZoneInfo("America/New_York")
_PRICES = ("open", "high", "low", "close")


def validate(body: dict) -> None:
    """Trust boundary: requests that are refused."""
    sym = str(body.get("symbol", "")).strip().upper()
    if not sym or "?" in sym or sym.endswith("SIM") or sym in _NOT_SIM:
        raise ValueError(f"Chart does not accept simulated tickers: {sym!r}")
    interval, adj = body.get("interval", "1d"), body.get("adjustment", "split")
    if adj not in ADJUSTMENTS:
        raise ValueError(f"invalid adjustment: {adj!r}")
    if interval in INTRADAY:
        if adj != "native":
            raise ValueError("Intraday requires native adjustment")
    elif interval in ("1d", "1w", "1mo"):
        if adj == "native":
            raise ValueError("daily requires raw, split, or total")
    else:
        raise ValueError(f"invalid interval: {interval!r}")


def infer_actions(raw: list[dict], split: list[dict], total: list[dict]) -> dict:
    """Corporate actions implied by a set of bars (same dates in the three lists).

    Split: step of raw.close/split.close, a simple rational ratio. Distribution: step k = f_prev/f_ex of
    f = split/total, with D = C_ex·(k − 1) in `raw` units (C_ex = `raw` close of the ex-date), rounded to 4 decimals
    (raw D is already within ~1e-12 of the declared distribution; rounding only clears floating-point noise)."""
    assert [b["time"] for b in raw] == [b["time"] for b in split] == [b["time"] for b in total]
    splits, dividends = [], []
    for i in range(1, len(raw)):
        r0, r1 = raw[i - 1]["close"] / split[i - 1]["close"], raw[i]["close"] / split[i]["close"]
        if abs(r1 / r0 - 1) > 1e-6:
            splits.append((raw[i]["time"], float(Fraction(r0 / r1).limit_denominator(100))))
        f0, f1 = split[i - 1]["close"] / total[i - 1]["close"], split[i]["close"] / total[i]["close"]
        if abs(f1 / f0 - 1) > 1e-9:
            dividends.append((raw[i]["time"], round(raw[i]["close"] * (f0 / f1 - 1), 4)))
    return {"splits": splits, "dividends": dividends}


def adjust(raw: list[dict], actions: dict, adjustment: str) -> list[dict]:
    """Daily `raw` bars → `split` or `total`. The action's date is the ex-date: only earlier bars change."""
    if adjustment == "raw":
        return [dict(b) for b in raw]
    if adjustment == "native":
        raise NotImplementedError("native bars are provider data, not computed")
    if adjustment not in ("split", "total"):
        raise ValueError(f"invalid adjustment: {adjustment!r}")
    close = {b["time"]: b["close"] for b in raw}
    out = []
    for b in raw:
        t, ratio, fac = b["time"], 1.0, 1.0
        for day, r in actions["splits"]:
            if t < day:
                ratio *= r
        if adjustment == "total":
            for day, d in actions["dividends"]:
                if t < day and day in close:
                    fac *= close[day] / (close[day] + d)
        nb = dict(b)
        for k in _PRICES:
            nb[k] = b[k] / ratio * fac
        nb["volume"] = b["volume"] * ratio
        out.append(nb)
    return out


def _week_end_epoch(monday: dt.date) -> int:
    return int(dt.datetime.combine(monday + dt.timedelta(days=4), dt.time(16, 0), tzinfo=_NY).timestamp())


def aggregate(bars: list[dict], interval: str, now: int | None = None) -> list[dict]:
    """Daily → `1w`. `now` (epoch) decides whether the last week is still in progress (`partial`)."""
    if interval == "1d":
        return bars
    if interval != "1w":
        raise NotImplementedError(f"interval {interval!r}: only 1d and 1w are supported")
    weeks: dict[str, list[dict]] = {}
    for b in bars:
        d = dt.date.fromisoformat(b["time"])
        weeks.setdefault((d - dt.timedelta(days=d.weekday())).isoformat(), []).append(b)
    out = []
    for monday, g in weeks.items():
        partial = now is not None and now < _week_end_epoch(dt.date.fromisoformat(monday))
        row = {"time": monday, "open": g[0]["open"], "high": max(b["high"] for b in g),
               "low": min(b["low"] for b in g), "close": g[-1]["close"], "volume": sum(b["volume"] for b in g),
               "partial": partial, "is_closed": not partial}
        for k in ("opens_at", "previous_closes_at"):
            if k in g[0]:
                row[k] = g[0][k]
        out.append(row)
    return out


@checked
def run(body: dict, raw: list[dict], actions: dict, now: int | None = None, anchor: str | None = None) -> dict:
    """Deterministic response. `raw` and `actions` are the input data; `now` and `anchor` (day of the query;
    the adjustment is always anchored on the most recent data, even with an old `end_date`) come from the caller's clock."""
    validate(body)
    interval, adj = body.get("interval", "1d"), body.get("adjustment", "split")
    bars = aggregate(adjust(raw, actions, adj), interval, now)
    first = dt.date.fromisoformat(bars[0]["time"]) if bars else None
    out = {"symbol": body["symbol"].upper(), "interval": interval, "adjustment": adj, "bars": bars,
           "next_end_date": (first - dt.timedelta(days=1)).isoformat() if first else None}
    if anchor is not None:
        out["adjustment_anchor"] = anchor
    return out
