"""Alpaca market data (Basic plan: SIP feed since 2016, 200 calls/min, no last 15 min). US stocks and ETFs.

Credentials: `ALPACA_API_KEY` + `ALPACA_SECRET_KEY`, or `ALPACA_API_KEY_ID` + `ALPACA_API_SECRET_KEY`.
Prices are split- and dividend-adjusted (`adjustment=all`); timestamps are UTC.

| dataset            | table                     | content                                                     |
| ------------------ | ------------------------- | ----------------------------------------------------------- |
| daily              | bar_1d                    | every S&P 500 member since 2015 (751 symbols) and SPY       |
| m30, h1_session    | bar_intraday (30m, 1h)    | 225 symbols, regular session; 1h bars start at 09:30 NY     |
| spy_1m             | bar_1m                    | SPY 2021→, extended hours                                   |
| ohlc_spliced       | bar_1d (`us-spliced`)     | tickers no raw provider covers: Yahoo history before 2016 rescaled onto Alpaca after (derived) |
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

from oq_data import store

name = "alpaca"
URL = "https://data.alpaca.markets/v2/stocks/bars"
TIMEFRAMES = {"1d": "1Day", "1m": "1Min", "30m": "30Min"}


def datasets() -> list[str]:
    return ["bar_1d/daily", "bar_intraday/m30", "bar_intraday/h1_session", "bar_1m/spy", "bar_1d/ohlc_spliced"]


def import_local(root: Path, con) -> dict[str, int]:
    ql = root / "quantlab/data/us"
    counts = {d: 0 for d in datasets()}
    daily = [f"'{p}'" for p in (ql / "alpaca/daily.parquet", ql / "alpaca/spy_daily.parquet") if p.exists()]
    if daily:   # spy_daily holds only SPY, which daily.parquet lacks
        counts["bar_1d/daily"] += store.put_bars_query(con, name, "us-equity", "1d", f"""
            select symbol, t::timestamp::date d, o, h, l, c, v::double v from read_parquet([{', '.join(daily)}])""")
        con.execute("update instrument set asset_class = 'us-etf' where provider = ? and symbol = 'SPY'", [name])
    if (ql / "alpaca/m30").is_dir():
        counts["bar_intraday/m30"] += store.put_bars_query(con, name, "us-equity", "30m", f"""
            select regexp_extract(filename, '([^/]+)\\.parquet$', 1) symbol, t::timestamp ts, o, h, l, c, v::double v
            from read_parquet('{ql / "alpaca/m30"}/*.parquet', filename=true)""", tz="UTC")
    if (ql / "alpaca/h1_session.parquet").exists():
        counts["bar_intraday/h1_session"] += store.put_bars_query(con, name, "us-equity", "1h", f"""
            select symbol, t::timestamp ts, o, h, l, c, v::double v
            from read_parquet('{ql / "alpaca/h1_session.parquet"}')""", tz="UTC")
    spy = ql / "spy/spy_1min_alpaca_2021_2026.parquet"
    if spy.exists():
        counts["bar_1m/spy"] += store.put_bars_query(con, name, "us-etf", "1m", f"""
            select 'SPY' symbol, "timestamp"::timestamp ts, o, h, l, c, v::double v from read_parquet('{spy}')""",
                                                     tz="UTC")
    counts["bar_1d/ohlc_spliced"] += import_spliced(root, con)
    return counts


def import_spliced(root: Path, con) -> int:
    """The legacy backtester's adjusted daily OHLC, only for tickers no provider holds raw daily bars for.

    Run after every other provider's import, so their symbols are known. Earlier spliced rows are dropped first,
    so a ticker that a raw provider now covers leaves this dataset."""
    con.execute("delete from bar_1d where instrument_id in (select id from instrument where provider = ? "
                "and asset_class = 'us-spliced')", [name])
    con.execute("delete from instrument where provider = ? and asset_class = 'us-spliced'", [name])
    covered = {r[0] for r in con.execute("select distinct i.symbol from instrument i join bar_1d b on "
                                         "b.instrument_id = i.id where i.asset_class <> 'us-spliced'").fetchall()}
    files = [p for p in sorted((root / "tactical-backtester/data/ohlc").glob("*.csv")) if p.stem not in covered]
    if not files:
        return 0
    paths = ", ".join(f"'{p}'" for p in files)
    return store.put_bars_query(con, name, "us-spliced", "1d", f"""
        select regexp_extract(filename, '([^/]+)\\.csv$', 1) symbol, "date"::date d, "open" o, "high" h, "low" l,
               "close" c, "volume"::double v
        from read_csv([{paths}], filename=true, union_by_name=true) where "close" is not null""")


def _headers() -> dict[str, str]:
    key = os.environ.get("ALPACA_API_KEY") or os.environ.get("ALPACA_API_KEY_ID")
    secret = os.environ.get("ALPACA_SECRET_KEY") or os.environ.get("ALPACA_API_SECRET_KEY")
    if not (key and secret):
        raise RuntimeError("Alpaca credentials not found: set ALPACA_API_KEY and ALPACA_SECRET_KEY (or "
                           "ALPACA_API_KEY_ID and ALPACA_API_SECRET_KEY) in data/.env; see data/.env.example")
    return {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}


def _get(params: dict, headers: dict) -> dict:
    full = URL + "?" + urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(full, headers=headers), timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(15 * (attempt + 1))
                continue
            raise
        except urllib.error.URLError:
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"Alpaca: failed 5 times: {full[:200]}")


def fetch_bars(symbols, timeframe: str, start: str, end: str, *, adjustment: str = "all", feed: str = "sip",
               chunk: int = 100) -> pd.DataFrame:
    """Bars of several symbols, UTC. Columns: symbol, t, o, h, l, c, v, n, vw."""
    headers, rows = _headers(), []
    symbols = list(dict.fromkeys(symbols))
    for i in range(0, len(symbols), chunk):
        params = {"symbols": ",".join(symbols[i:i + chunk]), "timeframe": timeframe, "start": start, "end": end,
                  "adjustment": adjustment, "feed": feed, "limit": 10000}
        while True:
            data = _get(params, headers)
            for sym, bars in (data.get("bars") or {}).items():
                rows.extend({"symbol": sym, **b} for b in bars)
            token = data.get("next_page_token")
            if not token:
                break
            params["page_token"] = token
            time.sleep(0.31)        # 200 calls/min
    df = pd.DataFrame(rows, columns=["symbol", "t", "o", "h", "l", "c", "v", "n", "vw"])
    df["t"] = pd.to_datetime(df["t"], utc=True).dt.tz_localize(None)
    return df


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Daily bars from `since` (default: the day after the last stored bar) for `symbols` (default: every stored
    alpaca stock or ETF)."""
    symbols = symbols or [r[0] for r in con.execute(
        "select symbol from instrument where provider = ? and asset_class in ('us-equity', 'us-etf')", [name]).fetchall()]
    last = con.execute("select max(d) from bar_1d b join instrument i on i.id = b.instrument_id where i.provider = ?",
                       [name]).fetchone()[0]
    start = pd.Timestamp(since or (last + pd.Timedelta(days=1) if last else "2016-01-01"))
    end = pd.Timestamp.now(tz="UTC").normalize() - pd.Timedelta(days=1)
    df = fetch_bars(symbols, "1Day", f"{start:%Y-%m-%d}T00:00:00Z", f"{end:%Y-%m-%d}T00:00:00Z")
    if df.empty:
        return {"bar_1d/daily": 0}
    con.register("_alpaca", df.assign(d=df.t.dt.date))
    n = store.put_bars_query(con, name, "us-equity", "1d", "select symbol, d, o, h, l, c, v::double v from _alpaca")
    con.unregister("_alpaca")
    return {"bar_1d/daily": n}
