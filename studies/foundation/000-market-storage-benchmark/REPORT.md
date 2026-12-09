---
title: "Where should market data live? Parquet vs DuckDB vs Postgres vs TimescaleDB vs SQLite on 57M real rows"
slug: foundation/000-market-storage-benchmark
date: 2026-12-04
status: published
language: en
series: foundation
asset_class: [us-etf, us-equity, fx, options]
topics: [infrastructure, storage, performance, duckdb, postgres]
related: [foundation/001-engine-parity]
---

# Where should market data live?

**TL;DR**

- I planned to move open-quant's market data to **PostgreSQL 18 + TimescaleDB**, then tested that plan against parquet files, DuckDB and SQLite before building it. **The plan lost.**
- **DuckDB** (one local file, run inside the Python process) is the fastest overall. Across 13 queries that mirror real studies, the other engines are slower on average (geometric mean): **parquet+DuckDB 2.3×, plain parquet 3.5×, Postgres 6.4×, TimescaleDB 7.8×, SQLite 12×**.
- Postgres and TimescaleDB win **none** of the 13 queries. On the analytical ones (1m → 1h resample, cross-asset daily close, option-chain scans) they are **20–120× slower** than DuckDB.
- DuckDB also loads 57M rows in **2 s** (Postgres: 99 s, TimescaleDB: 155 s) and takes **0.66 GB** on disk (Postgres: 7.9 GB).
- **Decision:** open-quant keeps its market data in one DuckDB file. Parquet stays as the exchange and backup format.

![Query latency by engine](assets/fig01-query-latency.png)

## Why

Every later study reads market data: daily total-return series for the backtester, 1m bars for intraday work, a 751-stock daily panel for cross-sectional factors, and SPY option chains. Until now that data lived in loose parquet files and, briefly, in a single SQLite file. Before the repository grows to 40 studies, I wanted one store that is fast for **every** access pattern those studies use.

My first plan was Postgres 18 with TimescaleDB, tuned for this machine: hypertables, columnar compression, `time_bucket`, continuous aggregates. It looked like the "serious" choice. But the workload here is one person running Python research on one workstation, and that is exactly the case where a server database pays for features nobody uses. So I measured before building.

## Data & method

**Data:** real datasets from my research archive, not synthetic.

| Dataset | Source | Rows |
|---|---|---:|
| `daily` | the backtester's 87 daily series (total return, price-only, rates, factors, yields; 1885–2026) | 1.36M |
| `bars` | HistData 1m bars, EURUSD, GBPUSD, USDJPY, AUDUSD, 2000–2026 | 35.3M |
| `panel` | Alpaca daily OHLCV, 751 S&P 500 members, 2015–2026 | 1.79M |
| `options` | SPY end-of-day option chains, 2010–2023 (OptionsDX) | 18.8M |

**Engines**, each with the layout that suits it best:

| Engine | Layout |
|---|---|
| `parquet` | zstd files read with pyarrow + pandas: one file per series or pair, one per year of options. This is how my studies worked until now. |
| `parquet+duckdb` | the same files, queried through DuckDB SQL (`read_parquet`) |
| `duckdb` | native DuckDB file, rows sorted by the read key at load so zonemaps skip blocks; no indexes |
| `postgres` | PostgreSQL 18.4, btree primary key on the read key, `CLUSTER`ed, `VACUUM ANALYZE`d |
| `timescale` | the same server with TimescaleDB 2.29: hypertables, compression `segmentby` the series key, `orderby` time |
| `sqlite` | SQLite 3.53, `WITHOUT ROWID` tables clustered on the key, dates stored as integers (its best case), WAL, 1 GB cache, mmap |

Postgres ran in Docker on the same machine with the tuning the original plan proposed: `shared_buffers` 4 GB, `work_mem` 128 MB, 8 parallel workers per query, `jit` off, `synchronous_commit` off, `io_method = worker`. Python reads Postgres through ADBC, which returns Arrow and is the fastest client path into pandas.

**Queries:** 13 queries, each producing the pandas object a study would actually use, not a bare cursor:

| Query | What a study does |
|---|---|
| `daily_one` / `daily_all` | the backtester's `store.read`: one series, then all 87 one by one |
| `bars_full` | a whole 9M-row 1m history into a DataFrame |
| `bars_year` | one year of 1m bars |
| `bars_1h` | 11 years of 1m bars resampled to 1h OHLC |
| `bars_daily4` | daily close of 4 pairs, aligned as a wide table |
| `panel_wide` | 751-stock close matrix |
| `panel_one` / `panel_xsec` | one stock's history / every stock on one day |
| `panel_monthly` | month-end returns for every stock |
| `opt_chain` / `opt_contract` | one day's full chain / one contract's history |
| `opt_agg` | mean IV of ~40-delta puts by year × tenor (full scan) |

Where an engine can do the work in SQL (bucketing, last value of the month, aggregation), it does. SQLite has no time-bucket aggregates, so its resamples run in pandas. Each query runs once to warm up and then 5 more times, and I report the **median**.

**Correctness:** every engine returns the same row count and the same checksum (the sum of every numeric value) on all 13 queries, so the speed comparison is between identical answers.

## Results

| Query (median ms) | parquet | parquet+duckdb | **duckdb** | postgres | timescale | sqlite |
|---|---:|---:|---:|---:|---:|---:|
| `daily_one` | **3.8** | 4.5 | 4.3 | 12.2 | 10.9 | 14.2 |
| `daily_all` (87 series) | 216 | 145 | **130** | 531 | 597 | 549 |
| `bars_full` (9M rows) | **93** | 736 | 700 | 3,080 | 3,039 | 9,475 |
| `bars_year` | **17** | 35 | 19 | 139 | 142 | 359 |
| `bars_1h` | 107 | 57 | **13** | 424 | 270 | 3,603 |
| `bars_daily4` | 447 | 65 | **22** | 2,662 | 633 | 24,964 |
| `panel_wide` | **254** | 326 | 336 | 451 | 443 | 1,347 |
| `panel_one` | 5.5 | 6.2 | **1.3** | 3.9 | 3.2 | 2.4 |
| `panel_xsec` | 19 | 10 | 3.8 | 5.3 | 12.7 | **1.3** |
| `panel_monthly` | 275 | 18 | **16** | 441 | 427 | 1,348 |
| `opt_chain` | 6.7 | 6.4 | **1.9** | 10.5 | 51.9 | 15.0 |
| `opt_contract` | 53 | 23 | 2.4 | 2.1 | 11.6 | **1.3** |
| `opt_agg` | 165 | 39 | **8.4** | 246 | 405 | 891 |
| **Geomean vs DuckDB** | 3.5× | 2.3× | **1.0×** | 6.4× | 7.8× | 12× |
| Queries won | 4 | 0 | **7** | 0 | 0 | 2 |

![Slowdown matrix](assets/fig02-slowdown-matrix.png)

Three patterns:

1. **Pushing work into the engine is where DuckDB wins big.** When the result is much smaller than the input (resample, month-end, group-by), DuckDB scans in parallel on all 24 cores with vectorized execution and returns only the answer. Pandas over parquet has to materialize everything first, and Postgres executes row by row.
2. **"Give me the whole file" favors plain parquet.** `bars_full`, `bars_year` and `panel_wide` are pure transfers, and pyarrow reading its own format into pandas is hard to beat. DuckDB pays a conversion here (700 ms vs 93 ms for 9M rows). It is the one place where keeping a raw parquet path matters.
3. **Point lookups are a wash.** On ~1 ms queries (one stock, one contract, one day), SQLite's btree wins by a fraction of a millisecond. Nobody will feel that difference.

### Load time and disk

![Load time](assets/fig03-load-time.png)

![Size on disk](assets/fig04-disk-size.png)

| | duckdb | parquet | sqlite | postgres | timescale |
|---|---:|---:|---:|---:|---:|
| Load 57M rows | **2 s** | 7 s | 65 s | 99 s | 155 s |
| Disk | **0.66 GB** | 0.74 GB | 3.64 GB | 7.89 GB | 1.71 GB |

TimescaleDB's compression does its job on disk: 4.6× smaller than plain Postgres. But it pays for it in load time, and at query time it still decompresses into Postgres's row executor.

## Why Postgres loses here

- **The wire.** Every row crosses a socket in Postgres's protocol and gets converted into Arrow and then pandas. DuckDB runs in-process and hands over columns without copying. That alone makes `bars_full` 4× slower on Postgres than on DuckDB, before any computation.
- **The executor.** Postgres runs row-at-a-time. DuckDB runs columnar and vectorized. TimescaleDB adds columnar storage, not columnar execution.
- **What Postgres is for**, and this workload does not need: many concurrent writers, transactional isolation between users, serving an application. Here there is one writer (the data sync) and one reader (me).

## Robustness

- **Reruns:** the full benchmark ran three times. The winner changed only where the top two were within ~20% of each other: `daily_one` and `bars_year` (DuckDB vs parquet), and `panel_one` and `panel_xsec` (DuckDB vs SQLite). DuckDB won between 7 and 9 queries depending on the run. That instability is why the headline metric is the geometric mean, not the win count. Comparing the first and last runs, every gap of 2× or more kept the same order, with one exception: plain parquet on `daily_one` took 18 ms in the first run and 3.8 ms in the last.
- **Spread:** DuckDB's 5 runs stay within −13% / +12% of the median on the queries above 20 ms. Sub-20 ms queries reach +30% (a single slow run). Raw runs are in `results/bench.json` (`runs_ms`).
- **Postgres given every advantage:** clustered tables, fresh statistics, parallel workers, JIT off, and the TimescaleDB `first()`/`last()` aggregates even on "plain" Postgres. Without them, its OHLC resample would need window functions and would be slower.

## Conclusion / what I'd run

open-quant stores market data in **one DuckDB file** (`data/db/market.duckdb`, read through `oq_data.store`; `OPEN_QUANT_DB` moves it):

- Every table is rewritten sorted by the key studies read by (`series_id, d`; `instrument_id, ts`; `instrument_id, d`; `instrument_id, quote_date, expiry, strike, kind`). No indexes: zonemaps skip the rest.
- The store API pushes reductions into SQL (resample, month-end, aggregations) and returns pandas only at the end.
- Readers share one `read_only` connection per process. DuckDB allows many readers or one writer, and only the sync job writes.
- Every connection is capped in memory (`OQ_DUCKDB_MEMORY`, 6 GB by default) and spills to disk, so a full-table sort cannot exhaust the machine.
- Parquet stays as the exchange and backup format. `COPY … TO 'x.parquet'` is near-instant, and whole-history reads can use parquet directly if that 7× matters.

What would change the decision: several processes writing at once, or a service exposing the data over a network. Then Postgres's concurrency becomes worth its cost.

## Caveats

- **Warm OS cache** for every engine (no `drop_caches`). This reflects repeated research runs, not the first read after a reboot.
- **One machine:** Intel Core Ultra 9 275HX, 24 cores, 31 GB RAM, NVMe, Linux 7.0 (`results/environment.json`). The ratios should hold on similar hardware, but the absolute numbers are this machine's.
- **Postgres in Docker:** TCP on localhost, and `io_uring` was unavailable under Docker's seccomp profile. A native server over a Unix socket would save a few milliseconds per query, mostly on `daily_*`. It would not touch the transfer or executor costs that dominate the large queries.
- **SQLite at its best:** integer dates, clustered keys. With the text dates the backtester used before, it would be slower.
- Option and panel data cover 2010–2023 and 2015–2026 respectively, so they are smaller than a full-universe intraday store would be. The gap grows with size, it does not shrink.

## Reproduce

```bash
studies/foundation/000-market-storage-benchmark/src/postgres.sh            # once: Postgres 18 + TimescaleDB in Docker (port 5499)
uv run studies/foundation/000-market-storage-benchmark/src/run.py          # load (~6 min), time, figures; --skip-load reuses stores
uv run --with pytest pytest studies/foundation/000-market-storage-benchmark/tests
```

The source paths are set by `QUANTLAB_DATA_DIR`, `OQT_MARKET_SQLITE`, `BENCH_STORES` and `BENCH_PG_URI` (see `src/common.py`). The 87 daily series come from `data/market.sqlite` in the archived legacy backtester repository (the store this benchmark replaced); extract it and point `OQT_MARKET_SQLITE` at it in the study's `.env`. The other three datasets come from the quantlab research archive. The committed `results/` are the measured run; `tests/` check them without rerunning. The stores take about 13 GB, including Postgres.

## References

- DuckDB: *Execution format* and *zonemaps* — https://duckdb.org/docs/
- TimescaleDB: *Compression* (`segmentby`, `orderby`) — https://docs.timescale.com/
- Apache Arrow ADBC PostgreSQL driver — https://arrow.apache.org/adbc/
- PostgreSQL 18 release notes: asynchronous I/O (`io_method`) — https://www.postgresql.org/docs/18/release-18.html
