"""Global Factor Premiums (Baltussen, Swinkels, van Vliet 2021, Journal of Financial Economics), figshare article
14237024, CC BY 4.0: the monthly return of the time-series momentum ("trend") strategy in equities, fixed income,
commodities and currencies, 1800-01 to 2016-12 (`Data BSV_JFE` sheet). The rule is the sign of the 12-month return
minus the last month, at a constant ex-ante volatility, excess of the local funding rate, in USD, gross of costs.

Series `GFP_TREND_EQ`, `_FI`, `_COM`, `_FX` and `_MA` (multi-asset), kind `factor` in % (the sheet's decimals
× 100, like `aqr`), dated on the last day of the month. The dataset is frozen at 2016-12. Keyless.
"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import http_get

name = "gfp"
URL = "https://ndownloader.figshare.com/files/26879918"
SHEET = "Data BSV_JFE"
MARKETS = ["EQ", "FI", "COM", "FX", "MA"]
LEGACY_EXTRACT = "quantlab/studies/etf/mf-long-proxy/data/gfp_trend.csv"


def datasets() -> list[str]:
    return ["series/factor"]


def parse_workbook(data: bytes) -> pd.DataFrame:
    """Sheet `Data BSV_JFE`: six header rows, then year, month and the five trend returns ("NA" is empty)."""
    x = pd.read_excel(io.BytesIO(data), sheet_name=SHEET, header=None, skiprows=6, usecols=range(7), na_values="NA")
    x = x.dropna(subset=[0])
    index = pd.to_datetime(dict(year=x[0].astype(int), month=x[1].astype(int), day=1)) + pd.offsets.MonthEnd(0)
    return pd.DataFrame(x.iloc[:, 2:7].to_numpy(dtype=float), index=pd.DatetimeIndex(index), columns=MARKETS)


def _write(con, frame: pd.DataFrame) -> dict[str, int]:
    return {"series/factor": sum(store.put_series(con, name, "factor", f"GFP_TREND_{m}", frame[m].dropna() * 100)
                                 for m in MARKETS)}


def import_local(root: Path, con) -> dict[str, int]:
    """The legacy extract is the five columns of the sheet written by quantlab's `fetch_mf.py` on 2026-11-01. The
    direct download can be refused by figshare's firewall (403/202); this is the same data."""
    return _write(con, pd.read_csv(root / LEGACY_EXTRACT, index_col="date", parse_dates=True))


def sync(con, since=None, symbols=None) -> dict[str, int]:
    return _write(con, parse_workbook(http_get(URL)))
