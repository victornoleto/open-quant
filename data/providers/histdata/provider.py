"""HistData.com free 1-minute bars: 12 FX pairs, gold and silver, and 5 index CFDs. Keyless.

Timestamps are HistData's own stamp, stored as naive New York wall clock (`instrument.tz`): HistData follows the
European daylight-saving calendar, so in the weeks when only the US has switched (2nd → last Sunday of March;
last Sunday of October → 1st Sunday of November) the stamp runs 1 h behind New York. `ny_clock` corrects it.
"""

from __future__ import annotations

import datetime as dt
import io
import re
import time
import zipfile
from pathlib import Path

import pandas as pd

from oq_data import store
from oq_data.provider import http_get

name = "histdata"
TZ = "America/New_York"
FX = ("EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDCAD", "USDCHF", "USDJPY", "EURJPY", "GBPJPY", "AUDJPY", "CHFJPY",
      "NZDJPY")
METALS = ("XAUUSD", "XAGUSD")
CFD = ("SPXUSD", "NSXUSD", "GRXEUR", "UKXGBP", "JPXJPY", "BCOUSD")
# on-disk copies in quantlab/data; cfd/spxusd and cfd/nsxusd are exact copies of cfd/histdata_idx (not read)
FOLDERS = {"fx/histdata_fx": ("fx", FX), "fx/histdata_metals": ("metal", METALS),
           "cfd/histdata_idx": ("cfd", CFD[:5]), "cfd/bcousd": ("cfd", ("BCOUSD",))}
START = {"fx": 2000, "metal": 2009, "cfd": 2010}
PAUSE_S = 2.0          # between downloads: HistData is a free site


def datasets() -> list[str]:
    return ["bar_1m/fx", "bar_1m/metal", "bar_1m/cfd"]


def asset_class(symbol: str) -> str:
    return "fx" if symbol in FX else "metal" if symbol in METALS else "cfd"


def _parquet_query(path: Path) -> str:
    return (f"select Date::timestamp ts, Open o, High h, Low l, Close c, Volume::double v "
            f"from read_parquet('{path}') where Close is not null")


def import_local(root: Path, con) -> dict[str, int]:
    counts = {d: 0 for d in datasets()}
    ql = root / "quantlab/data"
    for folder, (cls, symbols) in FOLDERS.items():
        for sym in symbols:
            path = ql / folder / f"{sym.lower()}_1m.parquet"
            if path.exists():
                counts[f"bar_1m/{cls}"] += store.put_bars_query(
                    con, name, cls, "1m", f"select '{sym}' symbol, * from ({_parquet_query(path)})", tz=TZ)
    return counts


def ny_clock(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """HistData stamp → New York wall clock (+1 h in the US/EU daylight-saving gap weeks)."""
    late = pd.Series(False, index=index)
    for y in sorted(set(index.year)):
        mar, octo, nov = pd.Timestamp(y, 3, 1), pd.Timestamp(y, 10, 31), pd.Timestamp(y, 11, 1)
        us_on = mar + pd.Timedelta(days=(6 - mar.dayofweek) % 7 + 7)
        eu_on = pd.Timestamp(y, 3, 31) - pd.Timedelta(days=(pd.Timestamp(y, 3, 31).dayofweek + 1) % 7)
        eu_off = octo - pd.Timedelta(days=(octo.dayofweek + 1) % 7)
        us_off = nov + pd.Timedelta(days=(6 - nov.dayofweek) % 7)
        late |= ((index >= us_on) & (index < eu_on)) | ((index >= eu_off) & (index < us_off))
    return index + pd.to_timedelta(late.to_numpy().astype(int), unit="h")


def periods(start_year: int, today: dt.date | None = None) -> list[tuple[int, int | None]]:
    """A completed year downloads as one file; the current year month by month (completed months only)."""
    today = today or dt.date.today()
    out: list[tuple[int, int | None]] = []
    for year in range(start_year, today.year + 1):
        out += [(year, None)] if year < today.year else [(year, m) for m in range(1, today.month)]
    return out


def download(pair: str, year: int, month: int | None = None) -> bytes:
    """One free MetaTrader 1m zip, using the token the public download page embeds in its form."""
    page = ("https://www.histdata.com/download-free-forex-historical-data/"
            f"?/metatrader/1-minute-bar-quotes/{pair.lower()}/{year}" + (f"/{month}" if month else ""))
    ua = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
    html = http_get(page, headers=ua).decode("utf-8", "replace")
    form = re.search(r'<form[^>]*id="file_down".*?</form>', html, re.S)
    if not form:
        raise RuntimeError(f"HistData download form not found for {pair} {year} {month or ''}")
    payload = dict(re.findall(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', form.group(0)))
    if not payload.get("tk"):
        raise RuntimeError(f"HistData has no file for {pair} {year} {month or ''} (empty token)")
    import urllib.parse
    data = http_get("https://www.histdata.com/get.php", data=urllib.parse.urlencode(payload).encode(),
                    headers={**ua, "Referer": page}, timeout=180)
    if not data.startswith(b"PK"):
        raise RuntimeError(f"HistData did not return a zip for {pair} {year} {month or ''}")
    return data


def parse_zip(data: bytes) -> pd.DataFrame:
    """MetaTrader CSV inside the zip: no header, `YYYY.MM.DD,HH:MM,Open,High,Low,Close,Volume`."""
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        df = pd.read_csv(zf.open(csv_name), header=None, names=["d", "t", "o", "h", "l", "c", "v"])
    df["ts"] = pd.to_datetime(df.pop("d") + " " + df.pop("t"), format="%Y.%m.%d %H:%M")
    return df.astype({"v": float})


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Downloads the periods from `since` (default: the year of the last stored bar) for each symbol."""
    counts = {d: 0 for d in datasets()}
    for sym in symbols or (FX + METALS + CFD):
        cls = asset_class(sym)
        last = con.execute("select max(ts) from bar_1m b join instrument i on i.id = b.instrument_id "
                           "where i.provider = ? and i.symbol = ?", [name, sym]).fetchone()[0]
        start = pd.Timestamp(since).year if since else (last.year if last else START[cls])
        for year, month in periods(start):
            try:
                frame = parse_zip(download(sym, year, month))
            except RuntimeError as exc:
                print(f"histdata {sym} {year} {month or ''}: {exc}")
                continue
            counts[f"bar_1m/{cls}"] += store.put_bars(con, name, sym, cls, "1m", frame, tz=TZ)
            time.sleep(PAUSE_S)
    return counts
