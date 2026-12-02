"""Datasets published on Kaggle. Credentials (sync only): `KAGGLE_API_TOKEN`, or `KAGGLE_USERNAME` + `KAGGLE_KEY`.

| dataset (slug)                                             | table      | clock                         |
| ---------------------------------------------------------- | ---------- | ----------------------------- |
| mczielinski/bitcoin-historical-data → BTCUSD               | bar_1m     | UTC                           |
| novandraanugrah/xauusd-gold-price-historical-data-2004-2024 → XAUUSD | bar_1m | broker server, New York + 7 h |
| christiansemenov/forex-pairs (Finam) → 16 FX pairs + XAGUSD | bar_1m     | varies by pair and year       |
| SPY option chains end of day 2010-2023 (OptionsDX) → SPY   | option_eod | —                             |
| Brazilian stock market (Yahoo-sourced) → B3 stocks/indexes | bar_1d     | —                             |

Only each dataset's own rows are imported. The local forex files were extended with HistData bars from 2020 on
(exact copies of the `histdata` provider), so only bars before 2020-01-01 enter for pairs HistData also covers,
and EURUSD and XAUUSD (whole-file HistData copies) do not enter from there at all.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from oq_data import store

name = "kaggle"
SEAM = "2020-01-01"
FOREX_HISTDATA_PAIRS = {"audjpy", "audusd", "chfjpy", "eurjpy", "gbpjpy", "gbpusd", "nzdjpy", "nzdusd", "usdcad",
                        "usdchf", "usdjpy", "xagusd"}
FOREX_SKIP = {"eurusd", "xauusd"}
SLUGS = {"btcusd": "mczielinski/bitcoin-historical-data",
         "xauusd": "novandraanugrah/xauusd-gold-price-historical-data-2004-2024",
         "forex": "christiansemenov/forex-pairs"}
OPTION_COLUMNS = ["quote_date", "expiry", "kind", "strike", "underlying_last", "bid", "ask", "mid", "last", "volume",
                  "open_interest", "iv", "delta", "gamma", "theta", "vega", "rho"]


def datasets() -> list[str]:
    return ["bar_1m/crypto", "bar_1m/metal", "bar_1m/fx", "option_eod/SPY", "bar_1d/br"]


def _bars(path: Path, where: str = "") -> str:
    return (f"select Date::timestamp ts, Open o, High h, Low l, Close c, Volume::double v "
            f"from read_parquet('{path}') where Close is not null {where}")


def import_local(root: Path, con) -> dict[str, int]:
    ql = root / "quantlab/data"
    counts = {d: 0 for d in datasets()}
    btc = ql / "crypto/btcusd/btcusd_1m.parquet"
    if btc.exists():
        counts["bar_1m/crypto"] += store.put_bars_query(con, name, "crypto", "1m",
                                                        f"select 'BTCUSD' symbol, * from ({_bars(btc)})", tz="UTC")
    xau = ql / "fx/xauusd/XAU_1m_data.csv"                   # the dataset's own file, before the HistData tail
    if xau.exists():
        counts["bar_1m/metal"] += store.put_bars_query(con, name, "metal", "1m", f"""
            select 'XAUUSD' symbol, strptime("Date", '%Y.%m.%d %H:%M') ts, "Open" o, "High" h, "Low" l, "Close" c,
                   "Volume"::double v
            from read_csv('{xau}', delim=';', header=true, columns={{'Date': 'varchar', 'Open': 'double',
                 'High': 'double', 'Low': 'double', 'Close': 'double', 'Volume': 'double'}})""",
                                                       tz="America/New_York+7h (broker server)")
    for path in sorted((ql / "fx/forex").glob("*_1m.parquet")):
        pair = path.name.removesuffix("_1m.parquet")
        if pair in FOREX_SKIP:
            continue
        cls = "metal" if pair.startswith("xa") else "fx"
        where = f"and Date < '{SEAM}'" if pair in FOREX_HISTDATA_PAIRS else ""
        counts[f"bar_1m/{cls}"] += store.put_bars_query(con, name, cls, "1m",
                                                        f"select '{pair.upper()}' symbol, * from ({_bars(path, where)})")
    options = ql / "us/optionsdx/spy"
    for path in sorted(options.glob("*.parquet")):
        con.execute(f"create or replace temp table _opt as select quote_date::date quote_date, expiry::date expiry, "
                    f"* exclude (quote_date, expiry) from read_parquet('{path}')")
        counts["option_eod/SPY"] += store.put_options(con, name, "SPY", con.execute(
            f"select columns(lambda c: list_contains({OPTION_COLUMNS}, c)) from _opt").df())
        con.execute("drop table _opt")
    stocks = ql / "br/brazilian-stock-market"
    for f, cls in (("bovespa_stocks.csv", "br-equity"), ("bovespa_indexes.csv", "br-index")):
        if (stocks / f).exists():
            counts["bar_1d/br"] += store.put_bars_query(con, name, cls, "1d", f"""
                select "Symbol" symbol, "Date"::date d, "Open" o, "High" h, "Low" l, "Close" c, "Volume"::double v,
                       "Adj Close" adj_c
                from read_csv('{stocks / f}', header=true) where "Close" is not null
                qualify row_number() over (partition by "Symbol", "Date") = 1""")   # the file repeats ~37 rows a symbol
    return counts


def download(slug: str, dest: Path) -> None:
    has_token = bool(os.environ.get("KAGGLE_API_TOKEN"))
    has_legacy = bool(os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"))
    if not (has_token or has_legacy):
        raise RuntimeError("Kaggle credentials not found: set KAGGLE_API_TOKEN (or KAGGLE_USERNAME + KAGGLE_KEY) "
                           "in data/.env; see data/.env.example")
    from kaggle.api.kaggle_api_extended import KaggleApi    # authenticates on import, so only after the check
    api = KaggleApi()
    api.authenticate()
    api.dataset_download_files(slug, path=str(dest), unzip=True, quiet=False)


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Re-downloads the bar datasets whole (`symbols`: btcusd, xauusd, forex) and imports the dataset's own rows.

    The option chains were a one-off manual download; they have no sync."""
    counts = {d: 0 for d in datasets()}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for key in symbols or list(SLUGS):
            download(SLUGS[key], tmp / key)
            for csv in sorted((tmp / key).rglob("*.csv")):
                if key == "btcusd":
                    q = (f"select 'BTCUSD' symbol, to_timestamp(\"Timestamp\")::timestamp ts, \"Open\" o, \"High\" h, "
                         f"\"Low\" l, \"Close\" c, \"Volume\" v from read_csv('{csv}') where \"Close\" is not null")
                    counts["bar_1m/crypto"] += store.put_bars_query(con, name, "crypto", "1m", q, tz="UTC")
                elif key == "xauusd" and csv.name == "XAU_1m_data.csv":
                    q = (f"select 'XAUUSD' symbol, strptime(\"Date\", '%Y.%m.%d %H:%M') ts, \"Open\" o, \"High\" h, "
                         f"\"Low\" l, \"Close\" c, \"Volume\"::double v from read_csv('{csv}', delim=';')")
                    counts["bar_1m/metal"] += store.put_bars_query(con, name, "metal", "1m", q,
                                                                   tz="America/New_York+7h (broker server)")
                elif key == "forex":
                    pair = csv.stem.split("_")[0].upper()
                    q = (f"select '{pair}' symbol, * from (select columns(lambda c: lower(c) in ('date', 'datetime'))::timestamp ts, "
                         f"columns(lambda c: lower(c) = 'open') o, columns(lambda c: lower(c) = 'high') h, "
                         f"columns(lambda c: lower(c) = 'low') l, columns(lambda c: lower(c) = 'close') c "
                         f"from read_csv('{csv}'))")
                    counts["bar_1m/fx"] += store.put_bars_query(con, name, "fx", "1m", q)
    return counts
