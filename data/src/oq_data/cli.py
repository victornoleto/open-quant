"""`uv run oq-data <command>`: init, import, sync, status, check."""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import store
from .paths import LEGACY_ROOT
from .provider import discover, get

pd.set_option("display.width", 200, "display.max_rows", 500, "display.max_columns", 20)


def _run(provider: str, action, label: str) -> None:
    started = datetime.now()
    t0 = time.perf_counter()
    with store.writer() as con:
        counts = action(get(provider), con) or {}
        for dataset, rows in counts.items():
            store.log_sync(con, provider, dataset, rows, status=label, started_at=started)
    for dataset, rows in counts.items():
        print(f"{provider:18} {dataset:32} {rows:>13,}")
    print(f"{label} {provider}: {sum(counts.values()):,} rows in {time.perf_counter() - t0:.1f}s")


STATUS_SQL = """
select 'series/' || s.kind dataset, s.provider, count(distinct s.id) items, count(*) rows_, min(p.d)::varchar first, max(p.d)::varchar last
  from series s join series_point p on p.series_id = s.id group by all
union all
select t.tbl, i.provider || ':' || i.asset_class, count(distinct t.instrument_id), count(*), min(t.k)::varchar, max(t.k)::varchar
  from (select 'bar_1d' tbl, instrument_id, d::timestamp k from bar_1d
        union all select 'bar_1m', instrument_id, ts from bar_1m
        union all select 'bar_intraday/' || freq, instrument_id, ts from bar_intraday) t
  join instrument i on i.id = t.instrument_id group by all
union all
select 'option_eod', i.provider || ':' || i.symbol, count(distinct contract_), count(*), min(quote_date)::varchar, max(quote_date)::varchar
  from (select *, expiry || kind || strike contract_ from option_eod) o join instrument i on i.id = o.instrument_id group by all
union all
select 'future_eod', i.provider || ':' || i.symbol, count(distinct contract), count(*), min(trade_date)::varchar, max(trade_date)::varchar
  from future_eod f join instrument i on i.id = f.instrument_id group by all
union all
select 'membership/' || index_symbol, provider, count(distinct symbol), count(*), min(start_d)::varchar, max(coalesce(end_d, start_d))::varchar
  from membership group by all
order by 1, 2
"""

# Per item: rows, duplicate keys, and gaps. A gap is a jump longer than `limit` between consecutive points of an
# item whose typical spacing (median) is at most `cadence`: daily items skipping > 5 calendar days, minute bars
# skipping > 4 days (a weekend is ~2.3). Items are checked one at a time, so memory stays bounded by the largest
# single item (~10M rows) instead of the whole table.
ITEM_SQL = """
with steps as (select k, k - lag(k) over (order by k) step from ({src}) where item_id = ?)
select count(*) rows_, count(*) - count(distinct k) dups, median(step) <= interval {cadence} regular,
       count(*) filter (where step > interval {limit}) gaps, max(step)::varchar widest from steps
"""
CHECKS = {
    "series_point": ("select series_id item_id, d::timestamp k from series_point",
                     "select id, provider || ':' || kind || ':' || name from series", "5 days", "3 days"),
    "bar_1d": ("select instrument_id item_id, d::timestamp k from bar_1d",
               "select distinct i.id, i.provider || ':' || i.symbol from instrument i join bar_1d b on b.instrument_id = i.id",
               "5 days", "3 days"),
    "bar_1m": ("select instrument_id item_id, ts k from bar_1m",
               "select distinct i.id, i.provider || ':' || i.symbol from instrument i join bar_1m b on b.instrument_id = i.id",
               "4 days", "1 hour"),
    "bar_intraday": ("select instrument_id * 100 + (freq = '1h')::int item_id, ts k from bar_intraday",
                     "select distinct i.id * 100 + (b.freq = '1h')::int, i.provider || ':' || i.symbol || ':' || b.freq "
                     "from instrument i join bar_intraday b on b.instrument_id = i.id", "5 days", "1 day"),
}
UNIQUE = {
    "option_eod": "instrument_id, quote_date, expiry, kind, strike",
    "future_eod": "instrument_id, contract, trade_date",
    "membership": "provider, index_symbol, symbol, start_d",
}


def status() -> None:
    df = store.sql(STATUS_SQL).rename(columns={"rows_": "rows"})
    print(df.to_string(index=False))
    print(f"\n{store.DB}: {Path(store.DB).stat().st_size / 2**30:.2f} GiB")
    multi = store.sql("select symbol, list(provider order by provider) providers from instrument "
                      "group by symbol having count(*) > 1 order by symbol")
    if len(multi):
        order = store._priority()
        multi["reads_from"] = [min(p, key=lambda x: (order.index(x) if x in order else len(order), x))
                               for p in multi.providers]
        print(f"\n{len(multi)} symbols in more than one provider (readers get `reads_from`):")
        print(multi.to_string(index=False))


def check() -> int:
    rows = []
    for table, (src, items, limit, cadence) in CHECKS.items():
        sql = ITEM_SQL.format(src=src, limit=limit, cadence=cadence)
        for item_id, label in store.sql(items).itertuples(index=False):
            n, dups, regular, gaps, widest = store._con().execute(sql, [item_id]).fetchone()
            rows.append((table, label, n, dups, gaps if regular else 0, widest))
    report = pd.DataFrame(rows, columns=["dataset", "item", "rows", "dups", "gaps", "widest"])
    for table, key in UNIQUE.items():
        dups = store.sql(f"select count(*) - (select count(*) from (select distinct {key} from {table})) n from {table}").n[0]
        print(f"{table}: {dups} duplicate keys")
    flagged = report[(report.dups > 0) | (report.gaps > 0)]
    print(f"{len(report)} items checked, {int((report.dups > 0).sum())} with duplicates, "
          f"{int((report.gaps > 0).sum())} with gaps")
    if len(flagged):
        print(flagged.sort_values(["dataset", "gaps"], ascending=[True, False]).to_string(index=False))
    return 1 if (report.dups > 0).any() else 0


def compact() -> None:
    """Rewrites the file without the free blocks that table rewrites leave behind. The copy replaces the original
    only after every table's row count matches."""
    src = Path(store.DB)
    tmp = src.with_name(src.stem + ".compact.duckdb")
    tmp.unlink(missing_ok=True)
    store.reset()
    con = __import__("duckdb").connect(str(tmp), config=store._config())
    try:
        con.execute(f"attach '{src}' as old (read_only)")
        con.execute("copy from database old to " + con.execute("select current_database()").fetchone()[0])
        for (table,) in con.execute("select table_name from duckdb_tables() where database_name = 'old'").fetchall():
            a = con.execute(f"select count(*) from old.{table}").fetchone()[0]
            b = con.execute(f"select count(*) from {table}").fetchone()[0]
            if a != b:
                raise SystemExit(f"compact aborted: {table} has {a} rows, the copy {b}; {src} untouched")
        con.execute("detach old")
        con.execute("checkpoint")
    finally:
        con.close()
    before = src.stat().st_size
    tmp.replace(src)
    print(f"{src}: {before / 2**30:.2f} → {src.stat().st_size / 2**30:.2f} GiB")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="oq-data", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="create the database file and schema")
    imp = sub.add_parser("import", help="import files already on disk")
    imp.add_argument("provider")
    imp.add_argument("path", nargs="?", type=Path, default=LEGACY_ROOT,
                     help=f"folder holding the legacy repositories (default {LEGACY_ROOT})")
    syn = sub.add_parser("sync", help="fetch new data from the network")
    syn.add_argument("provider")
    syn.add_argument("--symbols", type=lambda s: s.split(","), default=None)
    syn.add_argument("--since", default=None)
    sub.add_parser("status", help="rows and date range per dataset and provider")
    sub.add_parser("check", help="duplicates and gaps per dataset")
    sub.add_parser("providers", help="list discovered providers and their datasets")
    sub.add_parser("compact", help="rewrite the file without free blocks")
    a = ap.parse_args(argv)
    if a.cmd == "init":
        with store.writer():
            pass
        print(f"schema ready at {store.DB}")
    elif a.cmd == "import":
        _run(a.provider, lambda p, con: p.import_local(a.path, con), "import")
    elif a.cmd == "sync":
        _run(a.provider, lambda p, con: p.sync(con, since=a.since, symbols=a.symbols), "sync")
    elif a.cmd == "status":
        status()
    elif a.cmd == "check":
        return check()
    elif a.cmd == "compact":
        compact()
    else:  # providers
        for name, mod in discover().items():
            print(f"{name:18} {', '.join(mod.datasets())}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
