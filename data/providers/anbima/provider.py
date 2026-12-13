"""ANBIMA: IMA index levels (kind `total`), from the public IMA summary table. Keyless.

IMA-B, IMA-B 5, IMA-B 5+, IMA-S, IRF-M, IMA-C, IMA-C 5 and IMA-C 5+. `import_local` reads the legacy archives:
month ends since 2001-12 (IMA-B family since 2003-09) and Fridays since 2023-05-19; `sync` asks for every business
day. The table answers one reference date per request, from 2001-12-28 on. The IMA-B family span the central bank
republished (see the `bcb` provider) is left out here.

Shortcut: before 2023-05-19 only month ends are stored for the indexes the central bank does not carry. For the daily
history, run `sync anbima --since 2001-12-28` (about 6,200 requests).
"""

from __future__ import annotations

import urllib.parse
from datetime import datetime
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import http_get

name = "anbima"
URL = "https://www.anbima.com.br/informacoes/ima/ima-sh-down.asp"
INDEXES = ("IMA-B", "IMA-B 5", "IMA-B 5+", "IMA-S", "IRF-M", "IMA-C", "IMA-C 5", "IMA-C 5+")
# The central bank republishes these as SGS 12466/7/8 over this span (`bcb` provider): each value enters once.
BCB_COPIES = ("IMA-B", "IMA-B 5", "IMA-B 5+")
BCB_SPAN = (pd.Timestamp("2004-04-30"), pd.Timestamp("2023-05-18"))


def datasets() -> list[str]:
    return ["series/total"]


def parse_day(text: str) -> dict[str, tuple[datetime, float]]:
    """One day's `;`-separated summary (latin-1, comma decimals) → {index: (reference date, level)}."""
    out = {}
    for line in text.splitlines():
        p = line.split(";")
        if len(p) > 3 and p[0] in INDEXES:
            out[p[0]] = (datetime.strptime(p[1], "%d/%m/%Y"), float(p[2].replace(".", "").replace(",", ".")))
    return out


def _merge_write(con, points: dict[str, dict]) -> int:
    """Each index's new points over the stored ones (`put_series` replaces the whole series); the new value wins."""
    n = 0
    for idx, p in points.items():
        merged = pd.concat([store.series_in(con, name, "total", idx), pd.Series(p, dtype=float)])
        merged = merged[~merged.index.duplicated(keep="last")].sort_index()
        if idx in BCB_COPIES:
            merged = merged[(merged.index < BCB_SPAN[0]) | (merged.index > BCB_SPAN[1])]
        if len(merged):
            n += store.put_series(con, name, "total", idx, merged)
    return n


def _by_index(days: list[dict]) -> dict[str, dict]:
    points: dict[str, dict] = {}
    for day in days:
        for idx, (d, v) in day.items():
            points.setdefault(idx, {})[d] = v
    return points


def import_local(root: Path, con) -> dict[str, int]:
    files = sorted((root / "tactical-backtester/data/anbima").glob("[0-9]" * 8 + ".csv"))
    points = _by_index([parse_day(f.read_text(encoding="latin1")) for f in files])
    monthly = root / "estudo-ciclo-de-vida/data/raw/anbima_ima_mensal.csv"
    if monthly.exists():
        df = pd.read_csv(monthly, parse_dates=["data"])
        for idx, g in df[df["indice"].isin(INDEXES)].groupby("indice"):
            points[idx] = dict(zip(g["data"], g["nivel"])) | points.get(idx, {})
    return {"series/total": _merge_write(con, points)}


def fetch_day(d: pd.Timestamp) -> dict[str, tuple[datetime, float]]:
    body = urllib.parse.urlencode({"Tipo": "", "DataRef": "", "Pai": "ima", "escolha": "2", "Idioma": "PT",
                                   "saida": "csv", "Dt_Ref_Ver": f"{d:%Y%m%d}", "Dt_Ref": f"{d:%d/%m/%Y}"}).encode()
    return parse_day(http_get(URL, data=body, timeout=60).decode("latin1"))


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Business days from `since` (default: the last stored date) to today, merged into the stored series.

    A holiday answers an empty table and writes nothing for that day.
    """
    stored = [store.series_in(con, name, "total", idx) for idx in INDEXES]
    last = max((s.index[-1] for s in stored if len(s)), default=pd.Timestamp("2023-05-19"))
    days = [fetch_day(d) for d in pd.date_range(pd.Timestamp(since) if since else last, pd.Timestamp.today(),
                                                freq="B")]
    return {"series/total": _merge_write(con, _by_index(days))}
