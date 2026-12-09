"""Loads the four datasets into parquet, sqlite, duckdb, postgres (plain) and postgres+timescale; records ingest time and size."""
import json
import shutil
import sqlite3
import sys
import time

import adbc_driver_postgresql.dbapi as pgdb
import duckdb
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from common import OUT, PG_URI, RESULTS, dir_size, src_bars, src_daily, src_options, src_panel

DATASETS = {"daily": src_daily, "bars": src_bars, "panel": src_panel, "options": src_options}
KEYS = {"daily": "series_id, d", "bars": "sym, ts", "panel": "symbol, d", "options": "quote_date, expiry, strike, kind"}
results = {}


def timed(label):
    def deco(fn):
        def run(*a):
            t0 = time.perf_counter()
            fn(*a)
            results.setdefault(label, {})[a[0]] = round(time.perf_counter() - t0, 2)
            print(label, a[0], results[label][a[0]], flush=True)
        return run
    return deco


# ---------- parquet: one file per series / pair, one file per year of options, panel single file
@timed("parquet")
def load_parquet(name, t):
    root = OUT / "parquet" / name
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    if name in ("daily", "bars"):
        key = "series_id" if name == "daily" else "sym"
        for k in pc.unique(t[key]).to_pylist():
            pq.write_table(t.filter(pc.equal(t[key], k)).drop_columns([key] + (["kind", "name"] if name == "daily" else [])),
                           root / f"{k}.parquet", compression="zstd")
        if name == "daily":
            pq.write_table(t.group_by(["series_id", "kind", "name"]).aggregate([]), root / "_catalog.parquet")
    elif name == "options":
        year = pc.year(t["quote_date"])
        for y in pc.unique(year).to_pylist():
            pq.write_table(t.filter(pc.equal(year, y)), root / f"{y}.parquet", compression="zstd", row_group_size=100_000)
    else:
        pq.write_table(t, root / "all.parquet", compression="zstd", row_group_size=100_000)


# ---------- sqlite: WITHOUT ROWID clustered on the key; time as integer (best case); WAL
def sqlite_batches(t, size=500_000):
    for off in range(0, len(t), size):
        b = t.slice(off, size)
        cols = []
        for c in b.column_names:
            col = b[c]
            if pa.types.is_date32(col.type):
                col = pc.cast(col, pa.int32())
            elif pa.types.is_timestamp(col.type):
                col = pc.divide(pc.cast(col, pa.int64()), 1_000_000)
            cols.append(col.to_pylist())
        yield zip(*cols)


@timed("sqlite")
def load_sqlite(name, t):
    path = OUT / "sqlite.db"
    con = sqlite3.connect(path)
    con.executescript("pragma journal_mode=wal; pragma synchronous=off; pragma cache_size=-1000000;")
    tbl = t.drop_columns(["kind", "name"]) if name == "daily" else t
    cols = tbl.column_names
    types = {"symbol": "text", "kind": "text"}
    ddl = ", ".join(f"{c} {types.get(c, 'real' if c in ('o','h','l','c','v','strike','underlying_last','bid','ask','iv','delta','volume','open_interest') else 'integer')}" for c in cols)
    con.execute(f"drop table if exists {name}")
    con.execute(f"create table {name} ({ddl}, primary key ({KEYS[name]})) without rowid")
    for rows in sqlite_batches(tbl):
        con.executemany(f"insert into {name} values ({','.join('?' * len(cols))})", rows)
    if name == "daily":
        con.execute("drop table if exists catalog")
        con.execute("create table catalog (series_id integer primary key, kind text, name text)")
        cat = t.group_by(["series_id", "kind", "name"]).aggregate([])
        con.executemany("insert into catalog values (?,?,?)", zip(*(cat[c].to_pylist() for c in ("series_id", "kind", "name"))))
    if name == "options":
        con.execute("create index options_contract on options (expiry, strike, kind, quote_date)")
    con.commit()
    con.execute("analyze")
    con.close()


# ---------- duckdb: sorted insert (zonemaps prune), no ART index
@timed("duckdb")
def load_duckdb(name, t):
    con = duckdb.connect(str(OUT / "duck.db"))
    tbl = t.drop_columns(["kind", "name"]) if name == "daily" else t
    con.register("src", tbl)
    con.execute(f"create or replace table {name} as select * from src order by {KEYS[name]}")
    if name == "daily":
        con.register("cat", t.group_by(["series_id", "kind", "name"]).aggregate([]))
        con.execute("create or replace table catalog as select * from cat")
    con.execute("checkpoint")
    con.close()


# ---------- postgres plain (btree PK) and timescale (compressed hypertable)
PG_TYPES = {"date32[day]": "date", "timestamp[us]": "timestamp", "double": "float8", "int64": "int8", "int32": "int4",
            "int16": "int2", "string": "text", "large_string": "text"}
TS_OPTS = {
    "daily": ("d", "interval '10 years'", "series_id", "d"),
    "bars": ("ts", "interval '1 year'", "sym", "ts"),
    "panel": ("d", "interval '2 years'", "symbol", "d"),
    "options": ("quote_date", "interval '3 months'", "expiry", "strike, kind, quote_date"),
}


def pg_load(name, t, schema):
    tbl = t.drop_columns(["kind", "name"]) if name == "daily" else t
    ddl = ", ".join(f"{f.name} {PG_TYPES[str(f.type)]} not null" if f.name in KEYS[name] else f"{f.name} {PG_TYPES[str(f.type)]}"
                    for f in tbl.schema)
    with pgdb.connect(PG_URI) as con, con.cursor() as cur:
        cur.execute(f"create schema if not exists {schema}")
        cur.execute(f"drop table if exists {schema}.{name} cascade")
        cur.execute(f"create table {schema}.{name} ({ddl})")
        if schema == "ts":
            tcol, chunk, seg, order = TS_OPTS[name]
            cur.execute(f"select create_hypertable('{schema}.{name}', by_range('{tcol}', {chunk}))")
        con.commit()
        cur.adbc_ingest(name, tbl, mode="append", db_schema_name=schema)
        con.commit()
        if schema == "plain":
            cur.execute(f"alter table {schema}.{name} add primary key ({KEYS[name]})")
            if name == "options":
                cur.execute(f"create index on {schema}.{name} (expiry, strike, kind, quote_date)")
            cur.execute(f"cluster {schema}.{name} using {name}_pkey")
        else:
            tcol, chunk, seg, order = TS_OPTS[name]
            cur.execute(f"alter table {schema}.{name} set (timescaledb.compress, timescaledb.compress_segmentby = '{seg}', "
                        f"timescaledb.compress_orderby = '{order}')")
            cur.execute(f"select count(compress_chunk(c)) from show_chunks('{schema}.{name}') c")
            cur.fetchall()
        if name == "daily":
            cur.execute(f"drop table if exists {schema}.catalog")
            cur.execute(f"create table {schema}.catalog (series_id int4 primary key, kind text, name text, unique (kind, name))")
            con.commit()
            cur.adbc_ingest("catalog", t.group_by(["series_id", "kind", "name"]).aggregate([]), mode="append", db_schema_name=schema)
        con.commit()
    # vacuum must run outside a transaction
    import psycopg
    with psycopg.connect(PG_URI, autocommit=True) as c:
        c.execute(f"vacuum (analyze) {schema}.{name}")


@timed("postgres")
def load_pg(name, t):
    pg_load(name, t, "plain")


@timed("timescale")
def load_ts(name, t):
    pg_load(name, t, "ts")


def pg_sizes():
    import psycopg
    with psycopg.connect(PG_URI) as c:
        out = {}
        for name in DATASETS:
            out.setdefault("postgres", {})[name] = c.execute(f"select pg_total_relation_size('plain.{name}')").fetchone()[0]
            out.setdefault("timescale", {})[name] = c.execute(f"select hypertable_size('ts.{name}')").fetchone()[0]
        return out


if __name__ == "__main__":
    only = sys.argv[1:] or list(DATASETS)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in only:
        t0 = time.perf_counter()
        t = DATASETS[name]()
        print(f"source {name}: {len(t):,} rows in {time.perf_counter() - t0:.1f}s", flush=True)
        for fn in (load_parquet, load_duckdb, load_pg, load_ts, load_sqlite):
            fn(name, t)
    sizes = pg_sizes()
    sizes["parquet"] = {n: dir_size(OUT / "parquet" / n) for n in DATASETS}
    sizes["duckdb"] = {"total": dir_size(OUT / "duck.db")}
    sizes["sqlite"] = {"total": dir_size(OUT / "sqlite.db")}
    (RESULTS / "ingest.json").write_text(json.dumps({"seconds": results, "bytes": sizes}, indent=1))
    print(json.dumps(sizes, indent=1))
