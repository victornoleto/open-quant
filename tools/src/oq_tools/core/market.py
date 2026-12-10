"""Thin adapter over `oq_data.store`: the table shapes the tools read, plus where the local files live.

`LOCAL` holds files that sit beside the market database but are not market series: stored requests that carry
third-party data (`cases/`) and the value investing texts. `OQ_TOOLS_LOCAL` moves it; by default it is the folder of
the database (`data/db/`).
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from oq_data import store

LOCAL = Path(os.environ.get("OQ_TOOLS_LOCAL") or Path(store.DB).parent)
FF3_COLUMNS = ["MKT-RF", "SMB", "HML", "RF"]


def load(ticker: str, price_only: bool = False) -> pd.DataFrame:
    """Ticker series as a `date, value` table (total return, or price-only). A real ETF with daily bars but no total
    series gets the bars' adjusted close."""
    kind = "price" if price_only else "total"
    if price_only or store.has(kind, ticker):
        return store.read(kind, ticker).reset_index()
    try:
        bars = daily_bars(ticker)
    except ValueError:
        return store.read(kind, ticker).reset_index()  # neither: the store's "unknown ticker" error
    # `adj_c` is empty where the provider stores adjusted prices already (Alpaca).
    return bars.adj_c.fillna(bars.c).dropna().rename("value").reset_index()


def daily_bars(ticker: str) -> pd.DataFrame:
    """Daily bars of `ticker`. Limit: they come from the first provider in the priority order that holds the symbol,
    so its coverage is the coverage (SPY from Alpaca starts in 2016). Upgrade: splice providers in oq_data."""
    return store.bars(ticker, "1d")


def open_ratio(ticker: str) -> pd.Series | None:
    """Open ÷ close of each daily bar (the same raw or adjusted), or None when the ticker has no bars."""
    try:
        bars = daily_bars(ticker)
    except ValueError:
        return None
    return (bars.o / bars.c).rename("value")


def load_indicator(kind: str) -> pd.Series:
    return store.read("indicator", kind)


def load_fred(code: str) -> pd.Series:
    """FRED series in %, indexed by date."""
    return store.read("rate", code)


def load_ptax() -> pd.Series:
    """PTAX sell rate (BCB SGS series 1), BRL per USD, indexed by date, for the BRL tax of `core.sim` (`fx=`). Before the
    Real of 1994-07-01 the series is in cruzeiros (10,560 in 1986), so those days take the first Real value: the rate is
    flat there and the tax in BRL equals the tax in USD."""
    ptax = store.read("price", "SGS1", provider="bcb")
    first = ptax.index.searchsorted(pd.Timestamp("1994-07-01"))
    return ptax.where(ptax.index >= "1994-07-01", ptax.iloc[first])


def load_ff3() -> pd.DataFrame:
    """Daily Fama-French 3 factors in %, indexed by session."""
    return pd.concat({c: store.read("factor", c) for c in FF3_COLUMNS}, axis=1)
