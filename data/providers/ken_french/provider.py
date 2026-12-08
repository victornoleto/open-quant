"""Kenneth French Data Library: daily Fama-French 3 factors, momentum and the profitability (RMW) and
investment (CMA) factors of the 5-factor file, in % a day. Keyless.

Names follow the backtester's contract: `MKT-RF`, `SMB`, `HML`, `RF`, `MOM`, `RMW`, `CMA` (kind `factor`).
The 5-factor file also carries Mkt-RF, SMB, HML and RF built on a different size sort; those columns are not
written, so the first four names keep coming from the 3-factor file alone.
"""

from __future__ import annotations

import csv
import io
import zipfile
from datetime import datetime
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import gunzip, http_get, raw_versions, write_merged

name = "ken_french"
BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FILE_COLUMNS = {
    "F-F_Research_Data_Factors_daily": {"Mkt-RF": "MKT-RF", "SMB": "SMB", "HML": "HML", "RF": "RF"},
    "F-F_Momentum_Factor_daily": {"Mom": "MOM"},
    "F-F_Research_Data_5_Factors_2x3_daily": {"RMW": "RMW", "CMA": "CMA"},
}
FILES = list(FILE_COLUMNS)


def datasets() -> list[str]:
    return ["series/factor"]


def parse_daily(data: bytes) -> pd.DataFrame:
    """A daily file of the library (zip or the CSV inside it) → one column per factor, indexed by date."""
    if data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            data = zf.read(zf.namelist()[0])
    lines = list(csv.reader(io.StringIO(data.decode("latin-1"))))
    first = next(i for i, row in enumerate(lines) if row and row[0].strip().isdigit() and len(row[0].strip()) == 8)
    header = next(row for row in reversed(lines[:first]) if any(c.strip() for c in row))
    columns = [c.strip() for c in header[1:]]
    index, rows = [], []
    for row in lines[first:]:
        key = row[0].strip() if row else ""
        if not (key.isdigit() and len(key) == 8):
            break
        index.append(datetime.strptime(key, "%Y%m%d"))
        rows.append([float(v) for v in row[1:len(columns) + 1]])
    return pd.DataFrame(rows, index=pd.DatetimeIndex(index), columns=columns)


def _write(con, frames: dict[str, list[pd.DataFrame]], log: list[str]) -> int:
    n = 0
    for f, columns in FILE_COLUMNS.items():
        for col, key in columns.items():
            n += write_merged(con, name, "factor", key, [fr[col] for fr in frames[f] if col in fr], log)
    return n


def import_local(root: Path, con) -> dict[str, int]:
    frames: dict[str, list[pd.DataFrame]] = {f: [] for f in FILES}
    raw = root / "portfolio/storage/raw/kenfrench"
    for f in FILES:
        frames[f] += [parse_daily(gunzip(p)) for p in raw_versions(raw, f"{f}.zip.gz")]
        local = root / f"quantlab/data/factors/ken_french/{f}.csv"
        if local.exists():
            frames[f].append(parse_daily(local.read_bytes()))
    log: list[str] = []
    n = _write(con, frames, log)
    print("\n".join(log))
    return {"series/factor": n}


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Downloads the three files whole; `symbols` limits which factor names are written."""
    n = 0
    for f, columns in FILE_COLUMNS.items():
        if symbols and not set(columns.values()) & set(symbols):
            continue
        frame = parse_daily(http_get(f"{BASE}{f}_CSV.zip"))
        for col, key in columns.items():
            if not symbols or key in symbols:
                n += store.put_series(con, name, "factor", key, frame[col])
    return {"series/factor": n}
