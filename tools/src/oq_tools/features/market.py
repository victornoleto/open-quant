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
    """Ticker series as a `date, value` table (total return, or price-only)."""
    return store.read("price" if price_only else "total", ticker).reset_index()


def load_indicator(kind: str) -> pd.Series:
    return store.read("indicator", kind)


def load_fred(code: str) -> pd.Series:
    """FRED series in %, indexed by date."""
    return store.read("rate", code)


def load_ff3() -> pd.DataFrame:
    """Daily Fama-French 3 factors in %, indexed by session."""
    return pd.concat({c: store.read("factor", c) for c in FF3_COLUMNS}, axis=1)
