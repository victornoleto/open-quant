"""World Bank Commodity Price Data (Pink Sheet), monthly averages in the sheet's own units (kind `price`), dated on
the first of the month: gold (`WB_GOLD`, US$/troy oz) and the commodities of the trend replica (`COLUMNS`). Keyless.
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
# series name → exact header of the Pink Sheet column. Wheat is US HRW, not SRW: the sheet's SRW only starts in 1979.
COLUMNS = {"WB_GOLD": "Gold", "WB_MAIZE": "Maize", "WB_SOYBEANS": "Soybeans", "WB_SOYBEAN_MEAL": "Soybean meal",
           "WB_SOYBEAN_OIL": "Soybean oil", "WB_WHEAT_US_HRW": "Wheat, US HRW",
           "WB_CRUDE_OIL_AVG": "Crude oil, average", "WB_NATURAL_GAS_US": "Natural gas, US", "WB_BEEF": "Beef **",
           "WB_COPPER": "Copper", "WB_SILVER": "Silver", "WB_COFFEE_ARABICA": "Coffee, Arabica",
           "WB_COTTON_A": "Cotton, A Index", "WB_SUGAR_WORLD": "Sugar, world"}
MONTH = re.compile(r"^(\d{4})M(\d{2})$")


def datasets() -> list[str]:
    return ["series/price"]


def parse(data: bytes) -> dict[str, pd.Series]:
    """`Monthly Prices` sheet, rows `YYYYMmm`; `..` (missing) is skipped. One series per entry of `COLUMNS`."""
    sheet = pd.read_excel(io.BytesIO(data), sheet_name="Monthly Prices", header=None)
    cells: dict[str, int] = {}
    for _, row in sheet.iterrows():
        for j, c in enumerate(row):
            cells.setdefault(str(c).strip(), j)  # first match wins, as the gold-only parser did
    absent = [h for h in COLUMNS.values() if h not in cells]
    if absent:
        raise ValueError(f"Pink Sheet has no column {absent}: the layout changed, check the header row of "
                         f"`Monthly Prices` in {URL}")
    out = {}
    for series, header in COLUMNS.items():
        points = {}
        for _, row in sheet.iterrows():
            m = MONTH.match(str(row.iloc[0]).strip())
            v = row.iloc[cells[header]]
            if m and isinstance(v, numbers.Real) and pd.notna(v):
                points[pd.Timestamp(int(m[1]), int(m[2]), 1)] = float(v)
        out[series] = pd.Series(points, dtype=float).sort_index()
    return out


def import_local(root: Path, con) -> dict[str, int]:
    copies = [parse(gunzip(p)) for p in
              raw_versions(root / "portfolio/storage/raw/worldbank", "pink_sheet_monthly.xlsx.gz")]
    log: list[str] = []
    n = sum(write_merged(con, name, "price", series, [c[series] for c in copies], log) for series in COLUMNS)
    print("\n".join(log))
    return {"series/price": n}


def sync(con, since=None, symbols=None) -> dict[str, int]:
    return {"series/price": sum(store.put_series(con, name, "price", k, v) for k, v in parse(http_get(URL)).items())}
