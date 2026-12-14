"""FRED (Federal Reserve Bank of St. Louis): rates, inflation, activity and volatility indexes. Keyless CSV.

Codes that are rates (`DGS*`, `DTB*`, `DFF`, `DFII*`) are kind `rate` (% a year); everything else is
`indicator` (CPI, GDP, unemployment, dollar index, VIX family, BRL per USD), stored in FRED's own units.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import gunzip, http_get, raw_versions, write_merged

name = "fred"
# What `sync` fetches when no symbols are given (portfolio engine's list plus the ones the studies read).
CODES = ["DTB3", "DFF", "CPIAUCNS", "CPIAUCSL", "DEXBZUS", "DFII10", "DTWEXBGS", "GDPC1", "UNRATE",
         "VIXCLS", "VXNCLS", "VXOCLS", "VXVCLS",
         # Fed H.10 noon rates, republished by FRED, in FRED's units: USD per unit for AUD, GBP, EUR; units per USD
         # for CAD, JPY, CHF, DKK
         "DEXUSAL", "DEXUSUK", "DEXCAUS", "DEXJPUS", "DEXSZUS", "DEXDNUS", "DEXUSEU",
         *[f"DGS{t}" for t in ("1MO", "3MO", "6MO", "1", "2", "3", "5", "7", "10", "20", "30")]]
# fredgraph stalls requests whose User-Agent is not a plain client (the default "Mozilla/5.0 (…)" read times out
# after 120 s; "Python-urllib" or curl answer in ~9 s). Limit: FRED's firewall may change; the cure is another name.
PLAIN_CLIENT = {"User-Agent": "Python-urllib/3"}
RATE_PREFIXES = ("DGS", "DTB", "DFF", "DFII")
# quantlab parquet copies: file → code (the column holds FRED's value)
QUANTLAB_FILES = {
    "factors/external/macro/cpiaucsl.parquet": "CPIAUCSL",
    "factors/external/macro/dfii10_daily.parquet": "DFII10",
    "factors/external/macro/dgs2_2y_yield.parquet": "DGS2",
    "factors/external/macro/dtwexbgs_daily.parquet": "DTWEXBGS",
    "factors/external/macro/gdpc1_real_gdp.parquet": "GDPC1",
    "factors/external/macro/unrate_monthly.parquet": "UNRATE",
    "us/phase3_7/vix/VIXCLS.parquet": "VIXCLS",
    "us/phase3_7/vix/VXNCLS.parquet": "VXNCLS",
    "us/phase3_7/vix/VXOCLS.parquet": "VXOCLS",
}


def datasets() -> list[str]:
    return ["series/rate", "series/indicator"]


def kind_of(code: str) -> str:
    return "rate" if code.startswith(RATE_PREFIXES) else "indicator"


def fred_csv_url(code: str) -> str:
    return f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}"


def parse_fred_csv(text: str) -> pd.Series:
    """fredgraph CSV (`observation_date,<CODE>`; "." or blank for missing) → series indexed by date."""
    rows = []
    for line in list(csv.reader(io.StringIO(text)))[1:]:
        if len(line) < 2 or line[1].strip() in ("", "."):
            continue
        rows.append((datetime.strptime(line[0].strip(), "%Y-%m-%d"), float(line[1])))
    d, v = zip(*rows) if rows else ((), ())
    return pd.Series(v, index=pd.DatetimeIndex(d), dtype=float)


def _parquet(path: Path) -> pd.Series:
    df = pd.read_parquet(path)
    return df.iloc[:, 0].astype(float).set_axis(pd.DatetimeIndex(df.index).tz_localize(None))


def import_local(root: Path, con) -> dict[str, int]:
    found: dict[str, list[pd.Series]] = {}
    raw = root / "portfolio/storage/raw/fred"
    for code in sorted({p.name.split(".")[0] for p in raw.glob("v*/*.csv.gz")}):
        found.setdefault(code, []).extend(parse_fred_csv(gunzip(p).decode()) for p in raw_versions(raw, f"{code}.csv.gz"))
    for p in sorted((root / "tactical-backtester/data/proxy").glob("FRED_*.csv")):
        found.setdefault(p.stem.removeprefix("FRED_"), []).append(parse_fred_csv(p.read_text()))
    ql = root / "quantlab/data"
    for rel, code in QUANTLAB_FILES.items():
        if (ql / rel).exists():
            found.setdefault(code, []).append(_parquet(ql / rel))
    log: list[str] = []
    counts = {"series/rate": 0, "series/indicator": 0}
    for code, candidates in sorted(found.items()):
        counts[f"series/{kind_of(code)}"] += write_merged(con, name, kind_of(code), code, candidates, log)
    for line in log:
        print(line)
    return counts


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """fredgraph always returns the full history, so each code is rewritten whole (`since` is not needed)."""
    counts = {"series/rate": 0, "series/indicator": 0}
    for code in symbols or CODES:
        series = parse_fred_csv(http_get(fred_csv_url(code), headers=PLAIN_CLIENT).decode())
        counts[f"series/{kind_of(code)}"] += store.put_series(con, name, kind_of(code), code, series)
    return counts
