"""B3 (the Brazilian exchange) COTAHIST annual files: official daily quotes of the cash equity market (market type
010: stocks, units, ETFs, FIIs, BDRs), prices in BRL as traded, **not** adjusted for corporate actions; `v` is the
number of shares traded. Keyless.
"""

from __future__ import annotations

import io
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from oq_data import store
from oq_data.provider import http_get

name = "b3"
URL = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{year}.ZIP"
COLSPECS = [(0, 2), (2, 10), (12, 24), (24, 27), (56, 69), (69, 82), (82, 95), (108, 121), (152, 170)]
NAMES = ["record_type", "date", "symbol", "market_type", "o", "h", "l", "c", "v"]


def datasets() -> list[str]:
    return ["bar_1d"]


def read_year(payload: bytes) -> pd.DataFrame:
    """One COTAHIST zip → cash-market daily bars (`symbol, d, o, h, l, c, v`)."""
    with ZipFile(io.BytesIO(payload)) as zf:
        text = zf.read(next(n for n in zf.namelist() if n.upper().endswith((".TXT", ".CSV"))))
    df = pd.read_fwf(io.BytesIO(text), colspecs=COLSPECS, names=NAMES, dtype=str, encoding="latin1")
    df = df[(df["record_type"] == "01") & (df["market_type"] == "010")].copy()
    df["symbol"] = df["symbol"].str.strip()
    df["d"] = pd.to_datetime(df["date"], format="%Y%m%d", errors="coerce")
    for c in ("o", "h", "l", "c"):
        df[c] = pd.to_numeric(df[c], errors="coerce") / 100.0
    df["v"] = pd.to_numeric(df["v"], errors="coerce").astype(float)
    df = df.dropna(subset=["d", "o", "h", "l", "c"]).drop_duplicates(["symbol", "d"], keep="last")
    return df[["symbol", "d", "o", "h", "l", "c", "v"]]


def _write(con, frame: pd.DataFrame) -> int:
    con.register("_b3", frame)
    try:
        return store.put_bars_query(con, name, "br-equity", "1d", "select * from _b3")
    finally:
        con.unregister("_b3")


def import_local(root: Path, con) -> dict[str, int]:
    """The raw yearly zips hold every symbol; the per-symbol parquets beside them are extracts (not read)."""
    n = 0
    for p in sorted((root / "quantlab/data/br/b3/raw").glob("COTAHIST_A*.ZIP")):
        n += _write(con, read_year(p.read_bytes()))
    return {"bar_1d": n}


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Yearly files from `since` (default: the current year) to this year; `symbols` filters what is written."""
    this = pd.Timestamp.today().year
    n = 0
    for year in range(pd.Timestamp(since).year if since else this, this + 1):
        frame = read_year(http_get(URL.format(year=year), timeout=300))
        if symbols:
            frame = frame[frame.symbol.isin(symbols)]
        n += _write(con, frame)
    return {"bar_1d": n}
