"""ANBIMA: IMA-B, IMA-B 5 and IMA-B 5+ index levels (kind `total`), from the public IMA summary table.

The table answers one reference date per request. The local archive from the legacy repository samples every
Friday since 2023-05-19, when the central bank stopped republishing the IMA (see the `bcb` provider for the history
before that); `sync` asks for every business day. Keyless.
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
INDEXES = ("IMA-B", "IMA-B 5", "IMA-B 5+")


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


def _write(con, days: list[dict]) -> int:
    points: dict[str, dict] = {}
    for day in days:
        for idx, (d, v) in day.items():
            points.setdefault(idx, {})[d] = v
    return sum(store.put_series(con, name, "total", idx, pd.Series(p, dtype=float).sort_index())
               for idx, p in points.items())


def import_local(root: Path, con) -> dict[str, int]:
    files = sorted((root / "tactical-backtester/data/anbima").glob("[0-9]" * 8 + ".csv"))
    return {"series/total": _write(con, [parse_day(f.read_text(encoding="latin1")) for f in files])}


def fetch_day(d: pd.Timestamp) -> dict[str, tuple[datetime, float]]:
    body = urllib.parse.urlencode({"Tipo": "", "DataRef": "", "Pai": "ima", "escolha": "2", "Idioma": "PT",
                                   "saida": "csv", "Dt_Ref_Ver": f"{d:%Y%m%d}", "Dt_Ref": f"{d:%d/%m/%Y}"}).encode()
    return parse_day(http_get(URL, data=body, timeout=60).decode("latin1"))


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Business days from `since` (default: the last stored date) to today, merged into the stored series.

    A holiday answers an empty table and writes nothing for that day.
    """
    old = {idx: store.series_in(con, name, "total", idx) for idx in INDEXES}
    last = max((s.index[-1] for s in old.values() if len(s)), default=pd.Timestamp("2023-05-19"))
    days = [fetch_day(d) for d in pd.date_range(pd.Timestamp(since) if since else last, pd.Timestamp.today(),
                                                freq="B")]
    n = 0
    for idx in INDEXES:
        new = pd.Series({d: v for day in days for k, (d, v) in day.items() if k == idx}, dtype=float)
        merged = pd.concat([old[idx], new])
        n += store.put_series(con, name, "total", idx, merged[~merged.index.duplicated(keep="last")].sort_index())
    return {"series/total": n}
