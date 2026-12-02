"""AQR Data Library, "Century of Factor Premia: Monthly" (Ilmanen, Israel, Moskowitz, Thapar, Wang). Research use
with attribution. Every column of the workbook is a monthly factor return, stored as kind `factor` in % (the
workbook's decimals × 100) under `AQR_<column>` with spaces as underscores, e.g. `AQR_All_Macro_Carry`. Keyless.
"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import http_get

name = "aqr"
URL = "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Century-of-Factor-Premia-Monthly.xlsx"
SHEET = "Century of Factor Premia"
HEADER_ROW = 18


def datasets() -> list[str]:
    return ["series/factor"]


def parse(data: bytes) -> dict[str, pd.Series]:
    df = pd.read_excel(io.BytesIO(data), sheet_name=SHEET, header=HEADER_ROW).dropna(subset=["Date"])
    df.index = pd.to_datetime(df.pop("Date"), format="%m/%d/%Y")
    return {f"AQR_{c.strip().replace(' ', '_')}": df[c].astype(float) * 100 for c in df.columns}


def _write(con, data: bytes) -> dict[str, int]:
    return {"series/factor": sum(store.put_series(con, name, "factor", k, s) for k, s in parse(data).items())}


def import_local(root: Path, con) -> dict[str, int]:
    # carry_monthly.csv next to it is a five-column extract of this workbook: not imported again
    return _write(con, (root / "quantlab/data/factors/external/aqr/century_factor_premia_monthly.xlsx").read_bytes())


def sync(con, since=None, symbols=None) -> dict[str, int]:
    return _write(con, http_get(URL))
