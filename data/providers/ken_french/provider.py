"""Kenneth French Data Library: daily Fama-French 3 factors and momentum, in % a day. Keyless.

Names follow the backtester's contract: `MKT-RF`, `SMB`, `HML`, `RF`, `MOM` (kind `factor`).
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
FILES = ["F-F_Research_Data_Factors_daily", "F-F_Momentum_Factor_daily"]
NAMES = {"Mkt-RF": "MKT-RF", "SMB": "SMB", "HML": "HML", "RF": "RF", "Mom": "MOM"}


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


def _write(con, frames: list[pd.DataFrame], log: list[str]) -> int:
    n = 0
    for col, key in NAMES.items():
        n += write_merged(con, name, "factor", key, [f[col] for f in frames if col in f], log)
    return n


def import_local(root: Path, con) -> dict[str, int]:
    frames = []
    raw = root / "portfolio/storage/raw/kenfrench"
    for f in FILES:
        frames += [parse_daily(gunzip(p)) for p in raw_versions(raw, f"{f}.zip.gz")]
        local = root / f"quantlab/data/factors/ken_french/{f}.csv"
        if local.exists():
            frames.append(parse_daily(local.read_bytes()))
    log: list[str] = []
    n = _write(con, frames, log)
    print("\n".join(log))
    return {"series/factor": n}


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Downloads both files whole; `symbols` limits which factor names are written."""
    frames = [parse_daily(http_get(f"{BASE}{f}_CSV.zip")) for f in FILES]
    n = 0
    for col, key in NAMES.items():
        if symbols and key not in symbols:
            continue
        n += store.put_series(con, name, "factor", key, next(f[col] for f in frames if col in f))
    return {"series/factor": n}
