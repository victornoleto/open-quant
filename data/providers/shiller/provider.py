"""Robert Shiller's monthly S&P composite (`ie_data.xls`): price `SHILLER_SPX` (kind `price`), dividends
`SHILLER_SPX_DIV` and CAPE `SHILLER_CAPE` (kind `indicator`), dated on the first of the month. Keyless.
"""

from __future__ import annotations

import io
import numbers
from datetime import date
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import gunzip, http_get, raw_versions, write_merged

name = "shiller"
# shillerdata.com serves the file from its site builder's storage; the link changes when the page is republished.
URL = ("https://img1.wsimg.com/blobby/go/e5e77e0b-59d1-44d9-ab25-4763ac982e53/downloads/"
       "249997aa-1eef-4237-93ec-2d319f7881ab/ie_data.xls")
COLUMNS = {"P": ("price", "SHILLER_SPX"), "D": ("indicator", "SHILLER_SPX_DIV"), "CAPE": ("indicator", "SHILLER_CAPE")}


def datasets() -> list[str]:
    return ["series/price", "series/indicator"]


def _header(sheet: pd.DataFrame, *names: str) -> tuple[int, dict[str, int]]:
    """The first row holding every name (a "Date" above "Fraction" precedes the real header)."""
    for i, row in sheet.iterrows():
        cells = [str(c).strip() if pd.notna(c) else "" for c in row]
        if set(names) <= set(cells):
            return int(i), {c: j for j, c in reversed(list(enumerate(cells))) if c}
    raise ValueError(f"header {names!r} not found")


def parse(data: bytes) -> dict[str, pd.Series]:
    """`Data` sheet → series per column. Dates are floats (`1871.01` … `1871.1` = October … `1871.12`)."""
    sheet = pd.read_excel(io.BytesIO(data), sheet_name="Data", header=None)
    at, cols = _header(sheet, "Date", "P", "D")
    out: dict[str, dict] = {c: {} for c in COLUMNS if c in cols}
    for _, row in sheet.iloc[at + 1:].iterrows():
        x = row.iloc[cols["Date"]]
        if not isinstance(x, numbers.Real) or pd.isna(x) or not 1800 < x < 2200:
            continue
        d = date(int(x), round((x - int(x)) * 100), 1)
        for c in out:
            v = row.iloc[cols[c]]
            if isinstance(v, numbers.Real) and not isinstance(v, bool) and pd.notna(v):
                out[c][pd.Timestamp(d)] = float(v)
    return {c: pd.Series(p, dtype=float).sort_index() for c, p in out.items()}


def import_local(root: Path, con) -> dict[str, int]:
    copies = [parse(gunzip(p)) for p in raw_versions(root / "portfolio/storage/raw/shiller", "ie_data.xls.gz")]
    log: list[str] = []
    counts = {d: 0 for d in datasets()}
    for col, (kind, key) in COLUMNS.items():
        counts[f"series/{kind}"] += write_merged(con, name, kind, key, [c[col] for c in copies if col in c], log)
    print("\n".join(log))
    return counts


def sync(con, since=None, symbols=None) -> dict[str, int]:
    parsed = parse(http_get(URL))
    counts = {d: 0 for d in datasets()}
    for col, (kind, key) in COLUMNS.items():
        if col in parsed:
            counts[f"series/{kind}"] += store.put_series(con, name, kind, key, parsed[col])
    return counts
