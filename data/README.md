# data — market database

One DuckDB file (`data/db/market.duckdb`, untracked) holds every market series, bar, option chain and index
membership the studies read. Providers import files already on disk (`import`) and fetch new data (`sync`).
`tools` and the studies read it only through `oq_data.store`.

```bash
uv run oq-data init                 # create the file and schema
uv run oq-data import <provider>    # load what is already on disk (no network)
uv run oq-data sync <provider> [--symbols A,B] [--since YYYY-MM-DD]
uv run oq-data status               # rows and date range per dataset and provider
uv run oq-data check                # duplicates and gaps per item
uv run oq-data compact              # rewrite the file without free blocks
uv run oq-data providers            # discovered providers and their datasets
```

## Memory safety — read before running heavy commands

The desktop session runs under systemd-oomd, which kills the **whole terminal scope** when memory pressure in
the user session passes 50%. An unbounded DuckDB sort over the 1m tables is enough to trigger it.

- Every connection the store opens is capped: `memory_limit` from `OQ_DUCKDB_MEMORY` (default `6GB`),
  `threads=8`, `preserve_insertion_order=false`, spills to `data/db/.duckdb_tmp/`.
- Run `import`, `sync` of bars, `check`, `compact` and full test runs in their own cgroup, so the kernel stops
  that unit instead of the terminal:

```bash
systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0 \
  --working-directory="$PWD" -E PATH="$PATH" uv run oq-data check
```

Use `MemoryMax=12G` for imports. Measured peaks: `status` ≈ 1.5 GB, `check` ≈ 2 GB, `compact` ≈ 6.2 GB.
Ad-hoc SQL must filter by item (`instrument_id`, `series_id`) before any window function; a window over a whole
1m table does not fit.

## Reading

```python
from oq_data import store
store.read("total", "SPYSIM")                 # pandas Series indexed by date
store.bars("EURUSD", "1h", "2024-01-01")      # resampled from bar_1m with time_bucket
store.members("SPX", "2010-06-30")            # point-in-time S&P 500 constituents
store.sql("select count(*) from bar_1m")
```

Without `provider=`, a read takes the first provider in `data/db/priority.toml` (falls back to
`src/oq_data/priority.default.toml`) that has the item, then every other provider alphabetically.

## Schema (`src/oq_data/schema.sql`)

No indexes; every table is rewritten sorted by its read key, so DuckDB zonemaps skip other items.

| table | key | content |
|---|---|---|
| `series`, `series_point` | `series_id, d` | daily/monthly values, one `kind` per series |
| `instrument` | `provider, symbol` | asset class and exchange time zone |
| `bar_1d` | `instrument_id, d` | o, h, l, c, v, adj_c, div, split |
| `bar_1m` | `instrument_id, ts` | 1-minute bars (UTC) |
| `bar_intraday` | `instrument_id, freq, ts` | vendor-built intraday bars other than 1m (30m, session 1h) |
| `option_eod` | `instrument_id, quote_date, expiry, strike, kind` | end-of-day option chains |
| `future_eod` | `contract, trade_date` | futures settlements (VX) |
| `membership` | `index_symbol, symbol, start_d` | index constituent stints |
| `symphony` | `provider, symphony_id` | public symphony catalog: metadata, `record` and `tree` as JSON (`store.symphony_tree`) |
| `symphony_backtest` | `provider, symphony_id, d` | official backtest equity curve (`store.symphony_backtest`) |
| `symphony_weight` | `provider, symphony_id, d, symbol` | official backtest non-zero daily weights |
| `sync_log` | — | one row per import/sync run |

Kinds: `total` (total-return index), `price`, `indicator`, `rate` (percent), `factor` (percent returns),
`yield` (percent, per tenor), `dividend` (gross cash per share on the ex date, as paid), `split` (share-count
multiplier on the ex date).

## Providers

| provider | datasets | kinds / tables | source and terms |
|---|---|---|---|
| fred | DGS*, DTB3, DFF, CPI, UNRATE, VIX family, H.10 exchange rates (DEX*)… | rate, indicator | St. Louis Fed; public, cite FRED |
| ken_french | MKT-RF, SMB, HML, RF, MOM, RMW, CMA daily | factor | Kenneth French data library; free with citation |
| aqr | `AQR_<col>` century of factor premia | factor (×100) | AQR data sets; personal research use |
| gfp | `GFP_TREND_EQ/FI/COM/FX/MA` (1800–2016) | factor (×100) | Global Factor Premiums (Baltussen, Swinkels, van Vliet 2021), figshare; CC BY 4.0 |
| shiller | SHILLER_SPX, _DIV, _CAPE | price, indicator | Robert Shiller data; free with citation |
| worldbank | WB_GOLD + 13 commodities (`WB_MAIZE`, `WB_COPPER`, `WB_CRUDE_OIL_AVG`…) | price | World Bank Pink Sheet; CC BY 4.0 |
| bcb | `SGS<code>` (PTAX, EUR PTAX, CDI, Selic, Selic target, IPCA, IMA) | price, rate, indicator, total | Banco Central do Brasil SGS; open data |
| anbima | IMA-B, IMA-B 5, IMA-B 5+, IMA-S, IRF-M, IMA-C, IMA-C 5, IMA-C 5+ | total | ANBIMA public downloads; attribution |
| tesouro | `BRPRE_<tenor>`, `BRREAL_<tenor>` | yield | Tesouro Transparente; open data |
| alpaca | US daily panel, 30m, session 1h, SPY 1m, spliced OHLC | bar_1d, bar_intraday, bar_1m | Alpaca Market Data; account terms, no redistribution |
| tiingo | US daily with dividends and splits | bar_1d | Tiingo; account terms, no redistribution |
| yfinance | US daily, ^IRX/^TNX/^TYX | bar_1d | Yahoo Finance; personal use only |
| histdata | 12 FX pairs, XAU/XAG, SPX/NSX/BCO CFDs | bar_1m | HistData.com; free, no redistribution |
| kaggle | FX/metals before 2020, BTC, SPY options, Brazil stocks | bar_1m, option_eod, bar_1d | Kaggle datasets; each dataset's license |
| cboe | PUT, BXM, PPUT, CNDR, SKEW, VIX family; VX futures | bar_1d, future_eod | Cboe public CDN; Cboe terms |
| b3 | COTAHIST daily; cash dividends and splits per ticker | bar_1d, dividend, split | B3 historical quotes and listed-companies API; public |
| sp500_membership | SPX constituents 1996– | membership | github.com/fja05680/sp500; public repository |

`data/providers/private/` (untracked) holds vendors that need private access or forbid redistribution; see its
README.

## Credentials

Copy `data/.env.example` to `data/.env`. The module loads it without overriding variables already set.

| variable | unlocks |
|---|---|
| `ALPACA_API_KEY`, `ALPACA_SECRET_KEY` (or `_ID` / `_API_SECRET_KEY`) | `sync alpaca` |
| `TIINGO_API_KEY` | `sync tiingo` |
| `KAGGLE_API_TOKEN` or `KAGGLE_USERNAME` + `KAGGLE_KEY` | `sync kaggle` |
| `OPEN_QUANT_DB` | another database file |
| `OQ_LEGACY_ROOT` | where `import` looks for the legacy repositories |
| `OQ_DUCKDB_MEMORY` | DuckDB memory cap per connection (default `6GB`) |

`fred`, `ken_french`, `yfinance`, `cboe`, `b3`, `bcb`, `anbima`, `tesouro`, `shiller`, `worldbank`, `aqr`, `gfp` and
`sp500_membership` sync without a key. Syncs that spend a key, a quota or credits run only on request.

## Deduplication

Rule: the same vendor's data enters once, under the provider of the vendor that produced it. Different vendors
for the same instrument coexist, and `priority.toml` picks which one readers get (`oq-data status` lists the
symbols held by more than one provider). Overlaps were measured as shared keys and share of identical values.

| overlap | finding | kept |
|---|---|---|
| Kaggle forex × HistData FX | from 2020 the Kaggle files are exact HistData copies; earlier they are another vendor (≤1.3% equal closes at any ±8 h shift) | HistData whole; Kaggle only before 2020-01-01, plus the pairs only it has |
| Kaggle forex XAU/XAG × HistData metals | XAU 2020+ is an exact HistData subset | HistData whole; Kaggle XAG before the seam |
| leveraged-gold copy × Kaggle XAUUSD | exact copy | Kaggle XAUUSD only |
| SPX/NSX CFD files × HistData indices | exact copy, HistData has 360 more rows | HistData |
| Same series in several legacy repos (FRED, Ken French, BCB, Shiller…) | same code, different vintages | newest/longest copy; an older one only extends it backwards when they agree on ≥99% of shared points |
| `cmt_*` yields | Yahoo ^IRX/^TNX/^TYX, not FRED | under yfinance |
| Spliced OHLC (Yahoo + Alpaca) | derived | only tickers no raw provider covers (`ohlc_spliced`) |
| Kaggle Brazil CSV, SPY 1m CSV | repeated rows with identical values | one row per key |

## Known gaps (`oq-data check`)

Zero duplicate keys. Every reported gap has a known cause: market closures (1914, 1933, 2001-09-11), DGS20
discontinued 1987–1993, renamed or delisted tickers in Alpaca intraday (FB, MON), illiquid B3 stocks, missing
HistData monthly chunks, Tesouro tenors outside the traded curve (no extrapolation), a hole in the Cboe PUT file.

## Not migrated

Left out on purpose: MyFxBook, Morningstar, etfdb, sentiment scrapes, the yfinance Postgres mirror, and
derived files that the studies rebuild from raw data — near-close/15:45 snapshots, the yfinance screener
`monthly_metrics`, the tally price cache, Kaggle Brazil `economic_indicators`, AQR `carry_monthly.csv`, the SPY/QQQ
dividend-yield files, the leveraged-gold-trend copy and the blend `alpaca_close`.
