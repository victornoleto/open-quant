"""Read and write the market database (one DuckDB file).

Daily series (`series` + `series_point`) keep the contract the backtester has always read:

| kind        | name                         | value                                                     |
| ----------- | ---------------------------- | --------------------------------------------------------- |
| `total`     | ticker                       | total-return index (dividends reinvested), any positive base |
| `price`     | ticker                       | price-only index, same base convention                    |
| `indicator` | `VIX`, `T10Y`, `CPIAUCSL`…   | level of the indicator                                    |
| `rate`      | FRED code (`DGS10`…)         | rate in % a year                                          |
| `factor`    | `MKT-RF`, `SMB`, `HML`, `RF`… | factor return in %                                       |
| `yield`     | curve point (`DGS10EXT`…)    | yield in % a year, long history                           |
| `dividend`  | ticker                       | cash paid per share on the ex date, gross, as paid (not split-adjusted) |
| `split`     | ticker                       | share-count multiplier on the ex date (2.0 = 1:2 split, 0.1 = 10:1 reverse split) |

The same series or symbol can come from several providers. Readers that do not name one get the first provider
in `priority.toml` (next to the database, else `priority.default.toml`), then the rest alphabetically.

Symphony tables (`symphony`, `symphony_backtest`, `symphony_weight`) hold the public catalog, each symphony's tree
and its official backtest; read the tree and the backtest with `symphony_tree` and `symphony_backtest`.

Readers share one `read_only` connection per process. `writer()` closes it and opens the file for writing: one
writer at a time, across processes too. See data/README.md for the full schema.
"""

from __future__ import annotations

import contextlib
import os
import functools
import json
import re
import tomllib
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import duckdb
import pandas as pd

from .paths import DB



# Writes sort whole tables (hundreds of millions of rows): cap DuckDB's memory and let it spill to disk, so a load
# cannot exhaust the machine (systemd-oomd kills the whole terminal session when it does).
MEMORY_LIMIT = os.environ.get("OQ_DUCKDB_MEMORY", "6GB")


def _config() -> dict:
    """Every connection, reader or writer, is capped: a full-table query must spill to disk, never exhaust RAM."""
    return {"TimeZone": "UTC", "memory_limit": MEMORY_LIMIT, "threads": 8, "preserve_insertion_order": False,
            "temp_directory": str(Path(DB).parent / ".duckdb_tmp")}

KINDS = ("total", "price", "indicator", "rate", "factor", "yield", "dividend", "split")
HERE = Path(__file__).parent
SORT_KEYS = {
    "series_point": "series_id, d",
    "bar_1d": "instrument_id, d",
    "bar_1m": "instrument_id, ts",
    "bar_intraday": "instrument_id, freq, ts",
    "option_eod": "instrument_id, quote_date, expiry, strike, kind",
    "future_eod": "instrument_id, contract, trade_date",
    "membership": "index_symbol, symbol, start_d",
    "symphony": "provider, symphony_id",
    "symphony_backtest": "provider, symphony_id, d",
    "symphony_weight": "provider, symphony_id, d, symbol",
}
BAR_COLUMNS = ["o", "h", "l", "c", "v"]
DAILY_COLUMNS = BAR_COLUMNS + ["adj_c", "div", "split"]
_FREQ = re.compile(r"^(\d+)(m|h|d|w)$")
_UNITS = {"m": "minutes", "h": "hours", "d": "days", "w": "weeks"}

_reader: duckdb.DuckDBPyConnection | None = None
_dirty: set[str] = set()


def _missing() -> ValueError:
    return ValueError(f"market database not found at {DB}: see data/README.md")


def _con() -> duckdb.DuckDBPyConnection:
    global _reader
    if _reader is None:
        if not Path(DB).exists():
            raise _missing()
        _reader = duckdb.connect(str(DB), read_only=True, config=_config())
    return _reader


def reset() -> None:
    """Closes the read connection and clears every cache (after a write, or when `DB` changes)."""
    global _reader
    if _reader is not None:
        _reader.close()
        _reader = None
    _read.cache_clear()
    _priority.cache_clear()


@functools.cache
def _priority() -> tuple[str, ...]:
    local = Path(DB).parent / "priority.toml"
    path = local if local.is_file() else HERE / "priority.default.toml"
    return tuple(tomllib.loads(path.read_text()).get("order", []))


def _rank(providers: list[str]) -> list[str]:
    order = _priority()
    return sorted(providers, key=lambda p: (order.index(p) if p in order else len(order), p))


# ---------------------------------------------------------------- daily series

@functools.cache
def _read(kind: str, name: str, provider: str | None) -> pd.Series:
    con = _con()
    found = dict(con.execute("select provider, id from series where kind = ? and name = ?"
                             + (" and provider = ?" if provider else ""),
                             [kind, name] + ([provider] if provider else [])).fetchall())
    if not found:
        raise ValueError(f"unknown {'ticker' if kind in ('total', 'price') else kind} {name!r}: "
                         f"no {kind} series in the market database")
    sid = found[_rank(list(found))[0]]
    df = con.execute("select d, v from series_point where series_id = ? order by d", [sid]).df()
    return pd.Series(df["v"].to_numpy(dtype=float), index=pd.DatetimeIndex(df["d"], name="date"), name="value")


def read(kind: str, name: str, provider: str | None = None) -> pd.Series:
    """The series, indexed by date. Raises `ValueError` when the database does not have it."""
    return _read(kind, name, provider).copy()


def names(kind: str) -> list[str]:
    """Every series name of a kind, across providers."""
    return [r[0] for r in _con().execute("select distinct name from series where kind = ? order by name",
                                         [kind]).fetchall()]


def has(kind: str, name: str) -> bool:
    try:
        _read(kind, name, None)
    except ValueError:
        return False
    return True


def write(kind: str, name: str, series: pd.Series, provider: str) -> None:
    """Replaces the whole series of `provider` (`series` indexed by date; missing values are dropped)."""
    with writer() as con:
        put_series(con, provider, kind, name, series)


# ---------------------------------------------------------------- bars and other tables

def _instruments(symbol: str, provider: str | None) -> list[tuple[str, int]]:
    rows = dict(_con().execute("select provider, id from instrument where symbol = ?"
                               + (" and provider = ?" if provider else ""),
                               [symbol] + ([provider] if provider else [])).fetchall())
    return [(p, rows[p]) for p in _rank(list(rows))]


def _exists(table: str, iid: int, freq: str | None = None) -> bool:
    extra = " and freq = ?" if freq else ""
    return _con().execute(f"select 1 from {table} where instrument_id = ?{extra} limit 1",
                          [iid] + ([freq] if freq else [])).fetchone() is not None


def bars(symbol: str, freq: str = "1d", start=None, end=None, provider: str | None = None) -> pd.DataFrame:
    """OHLCV bars of `symbol` at `freq` (`1m`, `5m`, `1h`, `1d`, `1w`…), from the first provider that can serve them.

    Native rows are returned as stored (`1d` adds `adj_c, div, split`). Coarser frequencies come from `bar_1m`,
    resampled in DuckDB into calendar buckets of the instrument's own clock (`instrument.tz`): a daily bar here
    is a calendar day, not an exchange session. `start`/`end` are inclusive.
    """
    m = _FREQ.match(freq)
    if not m:
        raise ValueError(f"unknown freq {freq!r}: use a number and m, h, d or w (e.g. 1m, 30m, 1h, 1d)")
    con = _con()
    for _, iid in _instruments(symbol, provider):
        if freq == "1d" and _exists("bar_1d", iid):
            sql, key, cols = f"select d, {', '.join(DAILY_COLUMNS)} from bar_1d where instrument_id = ?", "d", None
        elif freq == "1m" and _exists("bar_1m", iid):
            sql, key, cols = f"select ts, {', '.join(BAR_COLUMNS)} from bar_1m where instrument_id = ?", "ts", None
        elif _exists("bar_intraday", iid, freq):
            sql, key, cols = (f"select ts, {', '.join(BAR_COLUMNS)} from bar_intraday where instrument_id = ? "
                              f"and freq = '{freq}'", "ts", None)
        elif freq != "1m" and _exists("bar_1m", iid):
            n, unit = m.groups()
            bucket = f"time_bucket(interval {int(n)} {_UNITS[unit]}, ts)"
            where = "instrument_id = ?" + (" and ts >= ?" if start is not None else "") + \
                    (" and ts <= ?" if end is not None else "")
            sql = (f"select {bucket} ts, arg_min(o, ts) o, max(h) h, min(l) l, arg_max(c, ts) c, sum(v) v "
                   f"from bar_1m where {where} group by all order by ts")
            params = [iid] + [pd.Timestamp(x) for x in (start, end) if x is not None]
            return con.execute(sql, params).df().set_index("ts")
        else:
            continue
        params = [iid]
        if start is not None:
            sql += f" and {key} >= ?"
            params.append(pd.Timestamp(start))
        if end is not None:
            sql += f" and {key} <= ?"
            params.append(pd.Timestamp(end))
        df = con.execute(sql + f" order by {key}", params).df()
        df[key] = pd.to_datetime(df[key])
        return df.set_index(key).rename_axis("date" if key == "d" else "ts")
    raise ValueError(f"no {freq} bars for {symbol!r}" + (f" from provider {provider!r}" if provider else "")
                     + " in the market database")


def members(index_symbol: str, on, provider: str | None = None) -> list[str]:
    """Constituents of `index_symbol` on date `on` (point in time)."""
    con = _con()
    found = [r[0] for r in con.execute("select distinct provider from membership where index_symbol = ?"
                                       + (" and provider = ?" if provider else ""),
                                       [index_symbol] + ([provider] if provider else [])).fetchall()]
    if not found:
        raise ValueError(f"no membership for index {index_symbol!r} in the market database")
    return [r[0] for r in con.execute(
        "select symbol from membership where provider = ? and index_symbol = ? and start_d <= ? "
        "and (end_d is null or end_d >= ?) order by symbol",
        [_rank(found)[0], index_symbol, pd.Timestamp(on).date(), pd.Timestamp(on).date()]).fetchall()]


def _symphony_provider(table: str, symphony_id: str, provider: str | None, problem: str) -> str:
    found = [r[0] for r in _con().execute(f"select distinct provider from {table} where symphony_id = ?"
                                          + (" and provider = ?" if provider else ""),
                                          [symphony_id] + ([provider] if provider else [])).fetchall()]
    if not found:
        raise ValueError(problem + (f" from provider {provider!r}" if provider else "") + " in the market database")
    return _rank(found)[0]


def symphony_tree(symphony_id: str, provider: str | None = None) -> dict:
    """The symphony definition (the tree the author built) as the dict it was stored from."""
    row = _con().execute("select tree::varchar from symphony where provider = ? and symphony_id = ?",
                         [_symphony_provider("symphony", symphony_id, provider, f"unknown symphony {symphony_id!r}"), symphony_id]
                         ).fetchone()
    if row[0] is None:
        raise ValueError(f"symphony {symphony_id!r} has no tree: the source did not provide it")
    return json.loads(row[0])


def symphony_backtest(symphony_id: str, provider: str | None = None) -> tuple[pd.Series, pd.DataFrame]:
    """The official backtest: the daily equity curve (`equity`, indexed by `date`) and the daily weights (dates ×
    symbols, 0 where the symphony held nothing), reindexed to the curve's dates."""
    who = _symphony_provider("symphony_backtest", symphony_id, provider,
                              f"symphony {symphony_id!r} has no official backtest")
    con = _con()
    curve = con.execute("select d, equity from symphony_backtest where provider = ? and symphony_id = ? order by d",
                        [who, symphony_id]).df()
    equity = pd.Series(curve["equity"].to_numpy(dtype=float), index=pd.DatetimeIndex(curve["d"], name="date"),
                       name="equity")
    long = con.execute("select d, symbol, w from symphony_weight where provider = ? and symphony_id = ?",
                       [who, symphony_id]).df()
    wide = long.pivot(index="d", columns="symbol", values="w")
    wide.index = pd.DatetimeIndex(wide.index, name="date")
    wide.columns.name = None
    return equity, wide.reindex(equity.index).fillna(0.0).sort_index(axis=1)


def sql(query: str, params: list | dict | None = None) -> pd.DataFrame:
    """Runs a read-only query on the database; push reductions here and get pandas only at the end."""
    return _con().execute(query, params or []).df()


# ---------------------------------------------------------------- writing (providers and the CLI)

@contextlib.contextmanager
def writer() -> Iterator[duckdb.DuckDBPyConnection]:
    """A read-write connection with the schema applied. On exit, tables written through the `put_*` helpers are
    rewritten sorted by their read key, and the file is checkpointed."""
    reset()
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), config=_config())
    _dirty.clear()
    try:
        con.execute((HERE / "schema.sql").read_text())
        yield con
        for table in sorted(_dirty):
            con.execute(f"create or replace table {table} as select * from {table} order by {SORT_KEYS[table]}")
        con.execute("checkpoint")
    finally:
        _dirty.clear()
        con.close()
        reset()


def _insert(con: duckdb.DuckDBPyConnection, table: str, df: pd.DataFrame, fixed: dict) -> None:
    con.register("_src", df)
    try:
        _insert_from(con, table, "_src", fixed)
    finally:
        con.unregister("_src")


def _insert_from(con: duckdb.DuckDBPyConnection, table: str, source: str, fixed: dict, joins: str = "",
                 exprs: dict | None = None) -> None:
    """insert into `table` from relation `source`: fixed values, then given expressions, then same-name columns,
    else null."""
    cols = con.execute(f"select * from {table} limit 0").df().columns
    have = set(con.execute(f"select * from {source} limit 0").df().columns)
    exprs = exprs or {}
    select = ["?" if c in fixed else exprs[c] if c in exprs else f'src."{c}"' if c in have else "null" for c in cols]
    con.execute(f"insert into {table} select {', '.join(select)} from {source} src {joins}",
                [fixed[c] for c in cols if c in fixed])
    _dirty.add(table)


def put_series(con: duckdb.DuckDBPyConnection, provider: str, kind: str, name: str, series: pd.Series) -> int:
    """Replaces one provider's series; returns the number of points written."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}: one of {KINDS}")
    clean = series.dropna()
    con.execute("insert into series (provider, kind, name) values (?, ?, ?) on conflict (provider, kind, name) do nothing",
                [provider, kind, name])
    sid = con.execute("select id from series where provider = ? and kind = ? and name = ?",
                      [provider, kind, name]).fetchone()[0]
    con.execute("delete from series_point where series_id = ?", [sid])
    df = pd.DataFrame({"d": pd.DatetimeIndex(clean.index).date, "v": clean.to_numpy(dtype=float)})
    _insert(con, "series_point", df, {"series_id": sid})
    return len(df)


def series_in(con: duckdb.DuckDBPyConnection, provider: str, kind: str, name: str) -> pd.Series:
    """One provider's stored series through a writer connection (for incremental syncs); empty if absent."""
    df = con.execute("select p.d, p.v from series_point p join series s on s.id = p.series_id "
                     "where s.provider = ? and s.kind = ? and s.name = ? order by p.d", [provider, kind, name]).df()
    return pd.Series(df["v"].to_numpy(dtype=float), index=pd.DatetimeIndex(df["d"]), dtype=float)


def instrument(con: duckdb.DuckDBPyConnection, provider: str, symbol: str, asset_class: str,
               tz: str | None = None) -> int:
    con.execute("insert into instrument (provider, symbol, asset_class, tz) values (?, ?, ?, ?) "
                "on conflict (provider, symbol) do update set tz = coalesce(excluded.tz, instrument.tz)",
                [provider, symbol, asset_class, tz])
    return con.execute("select id from instrument where provider = ? and symbol = ?", [provider, symbol]).fetchone()[0]


BAR_TABLES = {"1d": ("bar_1d", "d"), "1m": ("bar_1m", "ts")}


def put_bars(con: duckdb.DuckDBPyConnection, provider: str, symbol: str, asset_class: str, freq: str,
             df: pd.DataFrame, tz: str | None = None) -> int:
    """Writes one symbol's bars, replacing its rows inside the time range `df` covers.

    `df` has `d` (for `1d`) or `ts`, plus any of o, h, l, c, v (and adj_c, div, split for `1d`)."""
    if df.empty:
        return 0
    con.register("_df", df)
    try:
        return put_bars_query(con, provider, asset_class, freq, "select ? symbol, * from _df", [symbol], tz)
    finally:
        con.unregister("_df")


def put_bars_query(con: duckdb.DuckDBPyConnection, provider: str, asset_class: str, freq: str, query: str,
                   params: list | None = None, tz: str | None = None) -> int:
    """Writes the bars a query returns (`symbol` plus the bar table's column names), for any number of symbols.

    Each symbol's rows inside the time range the query covers are replaced; rows outside it stay."""
    table, key = BAR_TABLES.get(freq, ("bar_intraday", "ts"))
    con.execute(f"create or replace temp table _bars as {query}", params or [])
    if key == "d":
        con.execute("update _bars set d = d::date")
    n = con.execute("select count(*) from _bars").fetchone()[0]
    if n:
        for (sym,) in con.execute("select distinct symbol from _bars").fetchall():
            instrument(con, provider, sym, asset_class, tz)
        freq_cond = f" and t.freq = '{freq}'" if table == "bar_intraday" else ""
        con.execute(f"""delete from {table} t using (
            select i.id, min(b.{key}) lo, max(b.{key}) hi from _bars b join instrument i
              on i.provider = ? and i.symbol = b.symbol group by i.id) r
            where t.instrument_id = r.id and t.{key} between r.lo and r.hi{freq_cond}""", [provider])
        exprs = {"instrument_id": "i.id"} | ({"freq": f"'{freq}'"} if table == "bar_intraday" else {})
        _insert_from(con, table, "_bars", {}, f"join instrument i on i.provider = '{provider}' and i.symbol = src.symbol",
                     exprs)
    con.execute("drop table _bars")
    return n


def put_options(con: duckdb.DuckDBPyConnection, provider: str, underlying: str, df: pd.DataFrame) -> int:
    """End-of-day option quotes; replaces the underlying's rows on the quote dates `df` covers."""
    iid = instrument(con, provider, underlying, "us-etf")
    con.execute("delete from option_eod where instrument_id = ? and quote_date between ? and ?",
                [iid, df["quote_date"].min(), df["quote_date"].max()])
    _insert(con, "option_eod", df, {"instrument_id": iid})
    return len(df)


def put_futures(con: duckdb.DuckDBPyConnection, provider: str, root: str, df: pd.DataFrame) -> int:
    """End-of-day futures by contract; replaces the root's rows on the trade dates `df` covers."""
    iid = instrument(con, provider, root, "future")
    con.execute("delete from future_eod where instrument_id = ? and trade_date between ? and ?",
                [iid, df["trade_date"].min(), df["trade_date"].max()])
    _insert(con, "future_eod", df, {"instrument_id": iid})
    return len(df)


def put_membership(con: duckdb.DuckDBPyConnection, provider: str, index_symbol: str, df: pd.DataFrame) -> int:
    """Replaces the index's membership: one row per stint (`symbol, start_d, end_d`; open stints have no end)."""
    con.execute("delete from membership where provider = ? and index_symbol = ?", [provider, index_symbol])
    _insert(con, "membership", df, {"provider": provider, "index_symbol": index_symbol})
    return len(df)


def put_symphonies(con: duckdb.DuckDBPyConnection, provider: str, df: pd.DataFrame) -> int:
    """Replaces every symphony of `provider`: the `symphony` columns minus `provider` (`record` and `tree` as JSON
    text, `tree` null when the source has none)."""
    con.execute("delete from symphony where provider = ?", [provider])
    _insert(con, "symphony", df, {"provider": provider})
    return len(df)


def put_symphony_backtests(con: duckdb.DuckDBPyConnection, provider: str, curves: pd.DataFrame,
                           weights: pd.DataFrame) -> tuple[int, int]:
    """Replaces every official backtest of `provider`: `curves` (`symphony_id, d, equity`) and the non-zero
    `weights` (`symphony_id, d, symbol, w`). Returns the rows written to each table."""
    for table, df in (("symphony_backtest", curves), ("symphony_weight", weights)):
        con.execute(f"delete from {table} where provider = ?", [provider])
        _insert(con, table, df.assign(d=pd.to_datetime(df["d"]).dt.date), {"provider": provider})
    return len(curves), len(weights)


def log_sync(con: duckdb.DuckDBPyConnection, provider: str, dataset: str, rows: int, first=None, last=None,
             status: str = "ok", started_at: datetime | None = None) -> None:
    now = datetime.now()
    con.execute("insert into sync_log values (?, ?, ?, ?, ?, ?, ?, ?)",
                [provider, dataset, started_at or now, now, rows,
                 None if first is None else str(first), None if last is None else str(last), status])
