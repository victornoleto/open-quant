"""Tiingo end-of-day prices: US stocks, ETFs and mutual funds, with dividends and splits. Credential (sync only):
`TIINGO_API_KEY`. `bar_1d` holds the traded o/h/l/c/v plus `adj_c` (Tiingo's adjusted close), `div` (cash
dividend on the ex-date) and `split` (split factor, 1 when none).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import gunzip, http_get

name = "tiingo"
PRICES_URL = "https://api.tiingo.com/tiingo/daily/{ticker}/prices"


def datasets() -> list[str]:
    return ["bar_1d"]


def parse(payload: bytes) -> pd.DataFrame:
    rows = json.loads(payload)
    if not rows:
        return pd.DataFrame(columns=["d", "o", "h", "l", "c", "v", "adj_c", "div", "split"])
    raw = pd.DataFrame(rows)
    return pd.DataFrame({"d": pd.to_datetime(raw["date"], utc=True).dt.tz_localize(None).dt.normalize(),
                         "o": raw["open"], "h": raw["high"], "l": raw["low"], "c": raw["close"],
                         "v": raw["volume"].astype(float), "adj_c": raw["adjClose"], "div": raw["divCash"],
                         "split": raw["splitFactor"]})


def asset_class(symbol: str) -> str:
    return "us-fund" if len(symbol) == 5 and symbol.endswith("X") else "us-equity"


def import_local(root: Path, con) -> dict[str, int]:
    """One file per ticker per download run (`v<N>/<TICKER>.json.gz`); the newest run of each ticker wins.

    Tiingo revises adjusted closes on every corporate action, so older runs are earlier vintages, not history."""
    raw = root / "portfolio/storage/raw/tiingo"
    newest: dict[str, Path] = {}
    for p in sorted(raw.glob("v*/*.json.gz"), key=lambda p: int(p.parent.name[1:])):
        newest[p.name.removesuffix(".json.gz")] = p
    n = sum(store.put_bars(con, name, sym, asset_class(sym), "1d", parse(gunzip(p))) for sym, p in sorted(newest.items()))
    return {"bar_1d": n}


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Full history of `symbols` (default: every stored one); `since` limits the start date."""
    key = os.environ.get("TIINGO_API_KEY")
    if not key:
        raise RuntimeError("TIINGO_API_KEY is not set: add it to data/.env (see data/.env.example)")
    symbols = symbols or [r[0] for r in con.execute("select symbol from instrument where provider = ?", [name]).fetchall()]
    n = 0
    for sym in symbols:
        url = PRICES_URL.format(ticker=sym) + f"?format=json&startDate={since or '1900-01-01'}"
        n += store.put_bars(con, name, sym, asset_class(sym), "1d",
                            parse(http_get(url, headers={"Authorization": f"Token {key}"})))
    return {"bar_1d": n}
