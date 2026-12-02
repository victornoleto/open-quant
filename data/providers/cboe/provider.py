"""Cboe, from its public CDN. Keyless.

- Indexes, `bar_1d` (Cboe's own daily files): strategy benchmarks PUT, BXM, PPUT, CNDR and SKEW are close-only
  (o = h = l = c); VIX, VIX9D, VIX3M, VIX6M have OHLC.
- VIX futures (VX), `future_eod`: one row per monthly contract per day. Prices before 2007-03-26 are divided by
  10 (the contract was quoted at 10× the VIX until then); `settle` falls back to `close` in the 2013 files that
  carry 0; `expiry` is the final settlement date.
"""

from __future__ import annotations

import datetime as dt
import io
import json
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import http_get

name = "cboe"
CDN_URL = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{sym}_History.csv"
STRATEGY = ("PUT", "BXM", "PPUT", "CNDR", "SKEW")
VOL = ("VIX", "VIX9D", "VIX3M", "VIX6M")
LEGACY_URL = "https://cdn.cboe.com/resources/futures/archive/volume-and-price/CFE_{code}_VX.csv"
CURRENT_URL = "https://cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX/VX_{date}.csv"
MONTH_CODES = "FGHJKMNQUVXZ"
RESCALE_DATE = pd.Timestamp("2007-03-26")


def datasets() -> list[str]:
    return ["bar_1d/index", "future_eod/VX"]


def import_local(root: Path, con) -> dict[str, int]:
    """Only series whose metadata says they came from the Cboe CDN (the legacy sync could fall back to Yahoo)."""
    bench = root / "quantlab/data/us/cboe_benchmarks"
    meta = json.loads((bench / "metadata.json").read_text()) if (bench / "metadata.json").exists() else {"series": []}
    n = 0
    for s in meta["series"]:
        if s["source"] != "cboe_cdn":
            print(f"cboe:{s['symbol']}: came from {s['source']}, not imported")
            continue
        n += store.put_bars_query(con, name, "index", "1d", f"""
            select '{s["symbol"]}' symbol, Date::date d, Open o, High h, Low l, Close c
            from read_parquet('{bench / (s["symbol"].lower() + "_1d.parquet")}')""")
    vx = root / "quantlab/data/us/cboe_vx/vx_contracts.parquet"
    m = 0
    if vx.exists():
        df = pd.read_parquet(vx)
        m = store.put_futures(con, name, "VX", _future_frame(df))
    return {"bar_1d/index": n, "future_eod/VX": m}


def _future_frame(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"trade_date": pd.to_datetime(df["trade_date"]).dt.date, "expiry": pd.to_datetime(df["expiry"]).dt.date,
                         "contract": df["contract"], "o": df["open"], "h": df["high"], "l": df["low"],
                         "c": df["close"], "settle": df["settle"], "v": df["volume"].astype(float),
                         "oi": df["open_interest"].astype(float)})


def fetch_index(sym: str) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(http_get(CDN_URL.format(sym=sym))))
    df.columns = [str(c).strip().upper() for c in df.columns]
    d = pd.to_datetime(df["DATE"], format="%m/%d/%Y")
    if sym in VOL:
        return pd.DataFrame({"d": d, "o": df["OPEN"], "h": df["HIGH"], "l": df["LOW"], "c": df["CLOSE"]}).dropna()
    close = pd.to_numeric(df[sym], errors="coerce")
    return pd.DataFrame({"d": d, "o": close, "h": close, "l": close, "c": close}).dropna()


def _third_friday(year: int, month: int) -> dt.date:
    d = dt.date(year, month, 1)
    d += dt.timedelta(days=(4 - d.weekday()) % 7)
    return d + dt.timedelta(days=14)


def nominal_expiry(year: int, month: int) -> dt.date:
    """Wednesday 30 days before the 3rd Friday of the month after the contract month."""
    ny, nm = (year + 1, 1) if month == 12 else (year, month + 1)
    return _third_friday(ny, nm) - dt.timedelta(days=30)


def parse_vx(text: str) -> pd.DataFrame:
    text = "\n".join(line.rstrip().rstrip(",") for line in text.splitlines())
    df = pd.read_csv(io.StringIO(text))
    df.columns = [c.strip() for c in df.columns]
    df = df.rename(columns={"Trade Date": "trade_date", "Open": "open", "High": "high", "Low": "low", "Close": "close",
                            "Settle": "settle", "Total Volume": "volume", "Open Interest": "open_interest"})
    df["trade_date"] = pd.to_datetime(df["trade_date"], format="mixed")
    for c in ("open", "high", "low", "close", "settle", "volume", "open_interest"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["settle"] = df["settle"].where(df["settle"] > 0, df["close"])
    df = df[df["settle"] > 0].copy()
    old = df["trade_date"] < RESCALE_DATE
    df.loc[old, ["open", "high", "low", "close", "settle"]] /= 10.0
    return df


def _get_text(url: str) -> str | None:
    try:
        text = http_get(url, timeout=60).decode()
    except OSError:
        return None
    return text if text.startswith("Trade Date") else None


def fetch_vx(first: tuple[int, int]) -> pd.DataFrame:
    """Monthly contracts from `first` (year, month) to ~9 months out, from the current CDN layout (2013+)."""
    today = dt.date.today()
    y, m = first
    rows = []
    while (y, m) <= (today.year + 1, today.month):
        base = nominal_expiry(y, m)
        for back in (0, 1, 2):         # a holiday moves settlement to the prior business day
            date = base - dt.timedelta(days=back)
            text = _get_text(CURRENT_URL.format(date=date.isoformat()))
            if text:
                df = parse_vx(text)
                if len(df):
                    rows.append(df.assign(expiry=pd.Timestamp(date), contract=f"VX {date.isoformat()}"))
                break
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Indexes are rewritten whole; VX contracts from `since` (default: 3 months before today)."""
    n = 0
    for sym in symbols or (STRATEGY + VOL):
        if sym == "VX":
            continue
        n += store.put_bars(con, name, sym, "index", "1d", fetch_index(sym))
    m = 0
    if not symbols or "VX" in symbols:
        start = pd.Timestamp(since) if since else pd.Timestamp.today() - pd.DateOffset(months=3)
        vx = fetch_vx((start.year, start.month))
        if len(vx):
            m = store.put_futures(con, name, "VX", _future_frame(vx))
    return {"bar_1d/index": n, "future_eod/VX": m}
