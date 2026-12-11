"""Banco Central do Brasil, SGS time series API. Keyless.

Series are named `SGS<code>`:

| code  | what                          | kind      | unit            |
| ----- | ----------------------------- | --------- | --------------- |
| 1     | PTAX sell, BRL per USD        | price     | BRL             |
| 10813 | PTAX buy, BRL per USD         | price     | BRL             |
| 12    | CDI                           | rate      | % a **day**     |
| 433   | IPCA                          | indicator | % a month       |
| 11    | Selic, daily                  | rate      | % a **day**     |
| 432   | Selic target (Copom)          | rate      | % a year        |
| 21620 | EUR PTAX sell, BRL per EUR    | price     | BRL             |
| 12466 | IMA-B (until 2023-05-22)      | total     | index level     |
| 12467 | IMA-B 5 (until 2023-05-22)    | total     | index level     |
| 12468 | IMA-B 5+ (until 2023-05-22)   | total     | index level     |
"""

from __future__ import annotations

import json
import urllib.error
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import gunzip, http_get, raw_versions, write_merged

name = "bcb"
CODES = {1: "price", 10813: "price", 12: "rate", 433: "indicator", 11: "rate", 432: "rate", 21620: "price",
         12466: "total", 12467: "total", 12468: "total"}
URL = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?formato=json"
       "&dataInicial={start}&dataFinal={end}")


def datasets() -> list[str]:
    return [f"series/{k}" for k in sorted(set(CODES.values()))]


def parse_json(text: str) -> pd.Series:
    items = [i for i in (json.loads(text) if text.strip() else []) if i.get("valor") not in (None, "")]
    return pd.Series([float(i["valor"]) for i in items],
                     index=pd.DatetimeIndex([datetime.strptime(i["data"], "%d/%m/%Y") for i in items]), dtype=float)


def _csv(path: Path) -> pd.Series:
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    return df.iloc[:, 0].astype(float)


def _dedupe(s: pd.Series) -> pd.Series:
    return s[~s.index.duplicated(keep="last")].sort_index()


def import_local(root: Path, con) -> dict[str, int]:
    found: dict[int, list[pd.Series]] = {}
    raw = root / "portfolio/storage/raw/bcb"
    versions = sorted({int(p.parent.name[1:]) for p in raw.glob("v*/*.json.gz")}, reverse=True)
    for v in versions:                                  # each version is one download, split in 10-year chunks
        for code in sorted({int(p.name.split("-")[0]) for p in (raw / f"v{v}").glob("*.json.gz")}):
            parts = [parse_json(gunzip(p).decode()) for p in sorted((raw / f"v{v}").glob(f"{code}-*.json.gz"))]
            found.setdefault(code, []).append(_dedupe(pd.concat(parts)))
    tbt = root / "tactical-backtester/data"
    for p in sorted((tbt / "bcb").glob("sgs_*.csv")):
        found.setdefault(int(p.stem.removeprefix("sgs_")), []).append(_dedupe(_csv(p)))
    if (tbt / "ptax.csv").exists():
        found.setdefault(1, []).append(_dedupe(_csv(tbt / "ptax.csv")))
    log: list[str] = []
    counts = {d: 0 for d in datasets()}
    for code, candidates in sorted(found.items()):
        kind = CODES.get(code, "indicator")
        counts[f"series/{kind}"] += write_merged(con, name, kind, f"SGS{code}", candidates, log)
    print("\n".join(log))
    return counts


def fetch(code: int, start: date = date(1986, 1, 1), end: date | None = None) -> pd.Series:
    """The API caps daily series at 10 years per query; a window without data answers 404 (skipped); any other error raises."""
    end = end or date.today()
    parts, s = [], start
    while s <= end:
        nxt = date(s.year + 10, s.month, s.day)
        url = URL.format(code=code, start=s.strftime("%d/%m/%Y"), end=min(nxt - timedelta(days=1), end).strftime("%d/%m/%Y"))
        try:
            parts.append(parse_json(http_get(url, headers={"accept": "application/json"}, timeout=60).decode()))
        except urllib.error.HTTPError as e:
            if e.code != 404:              # only "no data in this window" is skipped; any other failure must not leave a silent gap
                raise
        s = nxt
    return _dedupe(pd.concat(parts)) if parts else pd.Series(dtype=float)


def sync(con, since=None, symbols=None) -> dict[str, int]:
    counts = {d: 0 for d in datasets()}
    for code in [int(str(s).removeprefix("SGS")) for s in symbols] if symbols else CODES:
        kind = CODES.get(code, "indicator")
        counts[f"series/{kind}"] += store.put_series(con, name, kind, f"SGS{code}", fetch(code))
    return counts
