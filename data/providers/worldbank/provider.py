"""World Bank Commodity Price Data (Pink Sheet), monthly: gold in US$/troy oz as `WB_GOLD` (kind `price`), the
monthly average dated on the first of the month. Keyless.
"""

from __future__ import annotations

import io
import numbers
import re
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import gunzip, http_get, raw_versions, write_merged

name = "worldbank"
URL = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/"
       "CMO-Historical-Data-Monthly.xlsx")
MONTH = re.compile(r"^(\d{4})M(\d{2})$")


def datasets() -> list[str]:
    return ["series/price"]


def parse_gold(data: bytes) -> pd.Series:
    """`Monthly Prices` sheet, rows `YYYYMmm`; `..` (missing) is skipped."""
    sheet = pd.read_excel(io.BytesIO(data), sheet_name="Monthly Prices", header=None)
    col = next(j for _, row in sheet.iterrows() for j, c in enumerate(row) if str(c).strip() == "Gold")
    points = {}
    for _, row in sheet.iterrows():
        m = MONTH.match(str(row.iloc[0]).strip())
        v = row.iloc[col]
        if m and isinstance(v, numbers.Real) and pd.notna(v):
            points[pd.Timestamp(int(m[1]), int(m[2]), 1)] = float(v)
    return pd.Series(points, dtype=float).sort_index()


def import_local(root: Path, con) -> dict[str, int]:
    copies = [parse_gold(gunzip(p)) for p in
              raw_versions(root / "portfolio/storage/raw/worldbank", "pink_sheet_monthly.xlsx.gz")]
    log: list[str] = []
    n = write_merged(con, name, "price", "WB_GOLD", copies, log)
    print("\n".join(log))
    return {"series/price": n}


def sync(con, since=None, symbols=None) -> dict[str, int]:
    return {"series/price": store.put_series(con, name, "price", "WB_GOLD", parse_gold(http_get(URL)))}
