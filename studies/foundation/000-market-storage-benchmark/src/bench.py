"""Query benchmark: each test produces the pandas object a study would use. Median of N warm runs after one warm-up.

Backends: parquet (pyarrow + pandas), parquet+duckdb (duckdb SQL over the parquet files), duckdb (native file),
sqlite, postgres (btree PK, clustered) and timescale (compressed hypertable). Postgres "plain" uses timescaledb's
first()/last() aggregates where an OHLC bucket needs them (the extension is installed database-wide).
"""
import json
import sqlite3
import statistics
import sys
import time
from datetime import date

import adbc_driver_postgresql.dbapi as pgdb
import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq

from common import OUT, PG_URI, RESULTS

N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
PQ = OUT / "parquet"
D2020 = date(2020, 3, 16)


# ---------------------------------------------------------------- shared shaping
def ohlc_index(df, col):
    return df.set_index(col).sort_index()


def resample_1h(df):
    return df.resample("1h").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()


def monthly_returns(wide):
    return wide.resample("ME").last().pct_change(fill_method=None)


# ---------------------------------------------------------------- SQL backends
class Sql:
    """Common runner: `q(sql, params)` returns a pandas DataFrame."""
    name = ""
    ph = "?"
    bucket_1h = ""      # expression giving the 1h bucket of `ts`
    first_last = True   # engine has first/last-by-time aggregates
    day_of = ""         # expression giving the day of `ts`
    month_of = ""       # expression giving the month start of `d`
    year_of = ""
    days_between = ""
    div = "/"

    def p(self, i):
        return self.ph if self.ph == "?" else f"${i}"

    # --- daily series
    def daily_one(self):
        return ohlc_index(self.q(f"select d, v from daily where series_id = (select series_id from catalog where kind = {self.p(1)} "
                                 f"and name = {self.p(2)}) order by d", ("total", "SPYSIM")), "d")["v"]

    def daily_all(self):
        ids = self.q("select series_id from catalog order by series_id")["series_id"].tolist()
        return [ohlc_index(self.q(f"select d, v from daily where series_id = {self.p(1)} order by d", (int(i),)), "d")["v"] for i in ids]

    # --- 1m bars
    def bars_full(self):
        return ohlc_index(self.q(f"select ts, o, h, l, c, v from bars where sym = {self.p(1)} order by ts", (1,)), "ts")

    def bars_year(self):
        return ohlc_index(self.q(f"select ts, o, h, l, c, v from bars where sym = {self.p(1)} and ts >= {self.p(2)} and ts < {self.p(3)} "
                                 "order by ts", (1, *self.ts_args("2020-01-01", "2021-01-01"))), "ts")

    def bars_1h(self):
        if not self.first_last:  # load the slice and resample in pandas
            return resample_1h(ohlc_index(self.q(f"select ts, o, h, l, c from bars where sym = {self.p(1)} and ts >= {self.p(2)} "
                                                 f"and ts < {self.p(3)}", (1, *self.ts_args("2015-01-01", "2026-01-01"))), "ts"))
        return ohlc_index(self.q(f"select {self.bucket_1h} as ts, {self.first('o', 'ts')} o, max(h) h, min(l) l, {self.last('c', 'ts')} c "
                                 f"from bars where sym = {self.p(1)} and ts >= {self.p(2)} and ts < {self.p(3)} group by 1 order by 1",
                                 (1, *self.ts_args("2015-01-01", "2026-01-01"))), "ts")

    def bars_daily4(self):
        if not self.first_last:
            df = self.q("select sym, ts, c from bars")
            df["ts"] = pd.to_datetime(df["ts"], unit="s")
            return df.set_index("ts").groupby("sym")["c"].resample("1D").last().unstack(0).dropna(how="all")
        df = self.q(f"select sym, {self.day_of} d, {self.last('c', 'ts')} c from bars group by 1, 2")
        return df.pivot(index="d", columns="sym", values="c").sort_index()

    # --- panel
    def panel_wide(self):
        return self.q("select symbol, d, c from panel").pivot(index="d", columns="symbol", values="c").sort_index()

    def panel_one(self):
        return ohlc_index(self.q(f"select d, o, h, l, c, v from panel where symbol = {self.p(1)} order by d", ("AAPL",)), "d")

    def panel_xsec(self):
        return self.q(f"select symbol, o, h, l, c, v from panel where d = {self.p(1)}", (self.d_arg(D2020),)).set_index("symbol")

    def panel_monthly(self):
        if not self.first_last:
            return monthly_returns(self.panel_wide())
        df = self.q(f"select symbol, {self.month_of} m, {self.last('c', 'd')} c from panel group by 1, 2")
        return df.pivot(index="m", columns="symbol", values="c").sort_index().pct_change(fill_method=None)

    # --- options
    def opt_chain(self):
        return self.q(f"select * from options where quote_date = {self.p(1)}", (self.d_arg(D2020),))

    def opt_contract(self):
        return ohlc_index(self.q(f"select quote_date, bid, ask, iv, delta, underlying_last from options where expiry = {self.p(1)} "
                                 f"and strike = {self.p(2)} and kind = {self.p(3)} order by quote_date",
                                 (self.d_arg(date(2023, 12, 15)), 300.0, "P")), "quote_date")

    def opt_agg(self):
        return self.q(f"select {self.year_of} y, ({self.days_between}) {self.div} 30 dte_m, avg(iv) iv, count(*) n from options "
                      "where kind = 'P' and delta between -0.6 and -0.4 group by 1, 2 order by 1, 2")

    # hooks
    def ts_args(self, a, b):
        return a, b

    def d_arg(self, d):
        return d

    def first(self, x, t):
        return f"first({x}, {t})"

    def last(self, x, t):
        return f"last({x}, {t})"


class DuckSql(Sql):
    name = "duckdb"
    ph = "$"
    bucket_1h = "time_bucket(interval '1 hour', ts)"
    day_of = "ts::date"
    month_of = "date_trunc('month', d)"
    year_of = "year(quote_date)"
    days_between = "(expiry - quote_date)"
    div = "//"

    def __init__(self, path=None):
        self.con = duckdb.connect(str(path or OUT / "duck.db"), read_only=True)

    def q(self, sql, params=()):
        return self.con.execute(sql, list(params)).df()

    def first(self, x, t):
        return f"arg_min({x}, {t})"

    def last(self, x, t):
        return f"arg_max({x}, {t})"

    def ts_args(self, a, b):
        return pd.Timestamp(a).to_pydatetime(), pd.Timestamp(b).to_pydatetime()


class ParquetDuck(DuckSql):
    """DuckDB over the parquet files: views map the table names onto the files."""
    name = "parquet+duckdb"

    def __init__(self):
        self.con = duckdb.connect()
        self.con.execute(f"create view daily as select cast(regexp_extract(filename, '(\\d+)\\.parquet$', 1) as int) series_id, d, v "
                         f"from read_parquet('{PQ}/daily/[0-9]*.parquet', filename = true)")
        self.con.execute(f"create view catalog as select * from read_parquet('{PQ}/daily/_catalog.parquet')")
        self.con.execute(f"create view bars as select cast(regexp_extract(filename, '(\\d+)\\.parquet$', 1) as smallint) sym, * exclude (filename) "
                         f"from read_parquet('{PQ}/bars/*.parquet', filename = true)")
        self.con.execute(f"create view panel as select * from read_parquet('{PQ}/panel/all.parquet')")
        self.con.execute(f"create view options as select * from read_parquet('{PQ}/options/*.parquet')")

    # direct file access where a study would just open the file
    def daily_one(self):
        cid = self.con.execute("select series_id from catalog where kind = 'total' and name = 'SPYSIM'").fetchone()[0]
        return self.con.execute(f"select d, v from read_parquet('{PQ}/daily/{cid}.parquet') order by d").df().set_index("d")["v"]

    def daily_all(self):
        ids = [r[0] for r in self.con.execute("select series_id from catalog order by 1").fetchall()]
        return [self.con.execute(f"select d, v from read_parquet('{PQ}/daily/{i}.parquet') order by d").df().set_index("d")["v"] for i in ids]

    def q(self, sql, params=()):
        return self.con.execute(sql, list(params)).df()


class SqliteSql(Sql):
    name = "sqlite"
    first_last = False
    year_of = "cast(strftime('%Y', quote_date * 86400, 'unixepoch') as int)"
    days_between = "expiry - quote_date"

    def __init__(self):
        self.con = sqlite3.connect(OUT / "sqlite.db")
        self.con.execute("pragma cache_size=-1000000")
        self.con.execute("pragma mmap_size=8000000000")

    def q(self, sql, params=()):
        cur = self.con.execute(sql, params)
        df = pd.DataFrame.from_records(cur.fetchall(), columns=[c[0] for c in cur.description])
        for c in ("d", "quote_date", "expiry"):
            if c in df.columns:
                df[c] = pd.to_datetime(df[c], unit="D")
        if "ts" in df.columns and df["ts"].dtype.kind in "iu":
            df["ts"] = pd.to_datetime(df["ts"], unit="s")
        return df

    def ts_args(self, a, b):
        return int(pd.Timestamp(a).timestamp()), int(pd.Timestamp(b).timestamp())

    def d_arg(self, d):
        return (d - date(1970, 1, 1)).days

    def bars_daily4(self):
        cur = self.con.execute("select sym, ts, c from bars")
        df = pd.DataFrame.from_records(cur.fetchall(), columns=["sym", "ts", "c"])
        df["ts"] = pd.to_datetime(df["ts"], unit="s")
        return df.set_index("ts").groupby("sym")["c"].resample("1D").last().unstack(0).dropna(how="all")


class PgSql(Sql):
    ph = "$"
    day_of = "ts::date"
    month_of = "date_trunc('month', d)::date"
    year_of = "extract(year from quote_date)::int"
    days_between = "expiry - quote_date"

    def __init__(self, schema, name, bucket):
        self.name, self.bucket_1h = name, bucket
        self.con = pgdb.connect(PG_URI)
        with self.con.cursor() as cur:
            cur.execute(f"set search_path = {schema}, public")
        self.con.commit()

    def q(self, sql, params=()):
        with self.con.cursor() as cur:
            cur.execute(sql, params or None)
            t = cur.fetch_arrow_table()
        self.con.commit()
        return t.to_pandas()

    def ts_args(self, a, b):
        return pd.Timestamp(a).to_pydatetime(), pd.Timestamp(b).to_pydatetime()


# ---------------------------------------------------------------- pure parquet (pyarrow + pandas, what quantlab does)
class Parquet:
    name = "parquet"

    def __init__(self):
        self.cat = pq.read_table(PQ / "daily/_catalog.parquet").to_pandas()
        self.opt = ds.dataset(PQ / "options", format="parquet")
        self.panel = ds.dataset(PQ / "panel/all.parquet", format="parquet")

    def _daily(self, i):
        return pq.read_table(PQ / f"daily/{i}.parquet").to_pandas().set_index("d")["v"]

    def daily_one(self):
        i = self.cat.query("kind == 'total' and name == 'SPYSIM'")["series_id"].iloc[0]
        return self._daily(i)

    def daily_all(self):
        return [self._daily(i) for i in self.cat["series_id"]]

    def bars_full(self, cols=None):
        return pq.read_table(PQ / "bars/1.parquet", columns=cols).to_pandas().set_index("ts")

    def bars_year(self):
        t = pq.read_table(PQ / "bars/1.parquet", filters=[("ts", ">=", pd.Timestamp("2020-01-01")), ("ts", "<", pd.Timestamp("2021-01-01"))])
        return t.to_pandas().set_index("ts")

    def bars_1h(self):
        t = pq.read_table(PQ / "bars/1.parquet", columns=["ts", "o", "h", "l", "c"],
                          filters=[("ts", ">=", pd.Timestamp("2015-01-01")), ("ts", "<", pd.Timestamp("2026-01-01"))])
        return resample_1h(t.to_pandas().set_index("ts"))

    def bars_daily4(self):
        return pd.DataFrame({s: pq.read_table(PQ / f"bars/{s}.parquet", columns=["ts", "c"]).to_pandas().set_index("ts")["c"]
                             .resample("1D").last() for s in range(1, 5)}).dropna(how="all")

    def panel_wide(self):
        return self.panel.to_table(columns=["symbol", "d", "c"]).to_pandas().pivot(index="d", columns="symbol", values="c")

    def panel_one(self):
        return self.panel.to_table(filter=pc.field("symbol") == "AAPL").to_pandas().set_index("d")

    def panel_xsec(self):
        return self.panel.to_table(filter=pc.field("d") == pa.scalar(D2020)).to_pandas().set_index("symbol")

    def panel_monthly(self):
        w = self.panel_wide()
        w.index = pd.to_datetime(w.index)
        return monthly_returns(w)

    def opt_chain(self):
        return self.opt.to_table(filter=pc.field("quote_date") == pa.scalar(D2020)).to_pandas()

    def opt_contract(self):
        f = (pc.field("expiry") == pa.scalar(date(2023, 12, 15))) & (pc.field("strike") == 300.0) & (pc.field("kind") == "P")
        return self.opt.to_table(columns=["quote_date", "bid", "ask", "iv", "delta", "underlying_last"], filter=f).to_pandas() \
            .set_index("quote_date").sort_index()

    def opt_agg(self):
        f = (pc.field("kind") == "P") & (pc.field("delta") >= -0.6) & (pc.field("delta") <= -0.4)
        df = self.opt.to_table(columns=["quote_date", "expiry", "iv"], filter=f).to_pandas()
        qd = pd.to_datetime(df["quote_date"])
        df = df.assign(y=qd.dt.year, dte_m=(pd.to_datetime(df["expiry"]) - qd).dt.days // 30)
        return df.groupby(["y", "dte_m"])["iv"].agg(["mean", "count"]).reset_index()


TESTS = ["daily_one", "daily_all", "bars_full", "bars_year", "bars_1h", "bars_daily4", "panel_wide", "panel_one",
         "panel_xsec", "panel_monthly", "opt_chain", "opt_contract", "opt_agg"]


def backends():
    yield "parquet", Parquet
    yield "parquet+duckdb", ParquetDuck
    yield "duckdb", DuckSql
    yield "postgres", lambda: PgSql("plain", "postgres", "date_bin('1 hour', ts, timestamp '2000-01-01')")
    yield "timescale", lambda: PgSql("ts", "timescale", "time_bucket('1 hour', ts)")
    yield "sqlite", SqliteSql


def size_of(r):
    return len(r) if isinstance(r, list) else r.shape[0]


def checksum(r):
    """Sum of every numeric value (prices, volumes, counts): equal across backends means they returned the same numbers.
    Integers count too, because SQLite returns a volume stored as REAL as float where the others return int64."""
    frames = r if isinstance(r, list) else [r]
    total = 0.0
    for f in frames:
        f = f.to_frame() if isinstance(f, pd.Series) else f
        total += float(f.select_dtypes("number").astype("float64").sum().sum())
    return float(f"{total:.9g}")


if __name__ == "__main__":
    only = set(sys.argv[2:]) if len(sys.argv) > 2 else None
    res = {}
    for name, make in backends():
        if only and name not in only:
            continue
        t0 = time.perf_counter()
        b = make()
        res.setdefault("_connect", {})[name] = round((time.perf_counter() - t0) * 1000, 2)
        for test in TESTS:
            fn = getattr(b, test)
            t0 = time.perf_counter(); r = fn(); first = time.perf_counter() - t0
            runs = []
            for _ in range(N):
                t0 = time.perf_counter(); fn(); runs.append(time.perf_counter() - t0)
            med = statistics.median(runs)
            res.setdefault(test, {})[name] = {"ms": round(med * 1000, 2), "first_ms": round(first * 1000, 2), "rows": size_of(r),
                                              "checksum": checksum(r), "runs_ms": [round(x * 1000, 2) for x in runs]}
            print(f"{name:15} {test:14} {med * 1000:10.1f} ms  first {first * 1000:10.1f} ms  rows {size_of(r)}", flush=True)
    raw = RESULTS / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / f"bench-{'-'.join(sorted(only)) if only else 'all'}.json").write_text(json.dumps(res, indent=1))
