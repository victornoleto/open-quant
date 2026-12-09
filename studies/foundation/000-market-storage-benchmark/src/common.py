"""Paths and source readers shared by load.py and bench.py.

Every path can be overridden from the environment or from the study's `.env` (see `.env.example`):

| Variable | Default | What |
|---|---|---|
| `QUANTLAB_DATA_DIR` | `/var/www/victor/financas/quantlab/data` | 1m FX bars, Alpaca daily panel, SPY options |
| `OQT_MARKET_SQLITE` | none, set it in `.env` | `data/market.sqlite` of the archived legacy backtester: the 87 daily series |
| `BENCH_STORES` | `~/.cache/openquant/foundation/000-market-storage-benchmark` | where the five stores are built (~13 GB) |
| `BENCH_PG_URI` | `postgresql://postgres:bench@127.0.0.1:5499/market` | the Postgres + TimescaleDB of `postgres.sh` |
"""
import os
import sqlite3
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

STUDY = Path(__file__).resolve().parents[1]
# The study's own .env, without overriding what the environment already sets.
for _line in (STUDY / ".env").read_text().splitlines() if (STUDY / ".env").exists() else []:
    _key, _sep, _value = _line.partition("=")
    if _sep and not _key.lstrip().startswith("#"):
        os.environ.setdefault(_key.strip(), _value.strip())
RESULTS = STUDY / "results"
QL = Path(os.environ.get("QUANTLAB_DATA_DIR", "/var/www/victor/financas/quantlab/data"))
OQT_SQLITE = os.environ.get("OQT_MARKET_SQLITE")
OUT = Path(os.environ.get("BENCH_STORES", Path.home() / ".cache/openquant/foundation/000-market-storage-benchmark"))
PG_URI = os.environ.get("BENCH_PG_URI", "postgresql://postgres:bench@127.0.0.1:5499/market")
PAIRS = ["eurusd", "gbpusd", "usdjpy", "audusd"]


def src_daily() -> pa.Table:
    """(series_id int32, kind, name, d date32, v float64), sorted by series_id, d."""
    if not OQT_SQLITE or not Path(OQT_SQLITE).exists():
        raise FileNotFoundError(f"OQT_MARKET_SQLITE={OQT_SQLITE!r}: extract data/market.sqlite from the archived "
                                f"legacy backtester repository and point it there in {STUDY / '.env'} (see .env.example)")
    con = sqlite3.connect(OQT_SQLITE)
    rows = con.execute("select kind, name, date, value from series order by kind, name, date").fetchall()
    kinds, names, dates, vals = zip(*rows)
    t = pa.table({"kind": kinds, "name": names, "d": pc.cast(pc.strptime(pa.array(dates), "%Y-%m-%d", "s"), pa.date32()), "v": vals})
    keys = sorted(set(zip(kinds, names)))
    ids = {k: i + 1 for i, k in enumerate(keys)}
    sid = pa.array([ids[(k, n)] for k, n in zip(kinds, names)], pa.int32())
    return t.add_column(0, "series_id", sid)


def src_bars() -> pa.Table:
    """(sym int16, ts timestamp[us], o, h, l, c float64, v int64), sorted by sym, ts."""
    parts = []
    for i, p in enumerate(PAIRS, 1):
        t = pq.read_table(QL / "fx/histdata_fx" / f"{p}_1m.parquet", columns=["Date", "Open", "High", "Low", "Close", "Volume"])
        t = t.rename_columns(["ts", "o", "h", "l", "c", "v"]).sort_by("ts")
        t = t.set_column(0, "ts", pc.cast(t["ts"], pa.timestamp("us")))
        parts.append(t.add_column(0, "sym", pa.array([i] * len(t), pa.int16())))
    return pa.concat_tables(parts)


def src_panel() -> pa.Table:
    """(symbol str, d date32, o, h, l, c float64, v int64), sorted by symbol, d."""
    t = pq.read_table(QL / "us/alpaca/daily.parquet", columns=["symbol", "t", "o", "h", "l", "c", "v"])
    d = pc.cast(pc.cast(t["t"], pa.timestamp("us", tz="UTC")).cast(pa.timestamp("us")), pa.date32())
    t = t.set_column(1, "d", d)
    return t.sort_by([("symbol", "ascending"), ("d", "ascending")])


def src_options() -> pa.Table:
    cols = ["quote_date", "expiry", "kind", "strike", "underlying_last", "bid", "ask", "iv", "delta", "volume", "open_interest"]
    parts = []
    for f in sorted((QL / "us/optionsdx/spy").glob("*.parquet")):
        t = pq.read_table(f, columns=cols)
        t = t.set_column(0, "quote_date", pc.cast(pc.cast(t["quote_date"], pa.timestamp("us")), pa.date32()))
        t = t.set_column(1, "expiry", pc.cast(pc.cast(t["expiry"], pa.timestamp("us")), pa.date32()))
        parts.append(t)
    t = pa.concat_tables(parts)
    return t.sort_by([("quote_date", "ascending"), ("expiry", "ascending"), ("strike", "ascending")])


def dir_size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else p.stat().st_size
