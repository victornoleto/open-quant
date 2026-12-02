"""import_local of the bar, option, futures and membership providers on minimal generated files."""
import gzip
import io
import json
import zipfile

import pandas as pd
import pytest

from oq_data import store
from oq_data.provider import discover

P = discover()


def run(name, root):
    with store.writer() as con:
        return P[name].import_local(root, con)


def ohlcv(start, n, freq="min", close=1.0):
    idx = pd.date_range(start, periods=n, freq=freq, name="Date")
    c = close + pd.Series(range(n), index=idx, dtype=float) / 100
    return pd.DataFrame({"Open": c, "High": c + 0.01, "Low": c - 0.01, "Close": c, "Volume": 0}, index=idx)


def parquet(path, df, index=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=index)


def test_histdata(db, tmp_path):
    ql = tmp_path / "quantlab/data"
    parquet(ql / "fx/histdata_fx/eurusd_1m.parquet", ohlcv("2024-01-02 00:00", 5))
    parquet(ql / "cfd/histdata_idx/spxusd_1m.parquet", ohlcv("2024-01-02 00:00", 3, close=4700))
    parquet(ql / "cfd/spxusd/spxusd_1m.parquet", ohlcv("2024-01-02 00:00", 3, close=4700))   # copy: not read
    assert run("histdata", tmp_path) == {"bar_1m/fx": 5, "bar_1m/metal": 0, "bar_1m/cfd": 3}
    assert len(store.bars("EURUSD", "1m")) == 5
    assert store.sql("select tz from instrument where symbol = 'EURUSD'").tz[0] == "America/New_York"


def test_kaggle(db, tmp_path):
    ql = tmp_path / "quantlab/data"
    parquet(ql / "fx/forex/gbpusd_1m.parquet", pd.concat([ohlcv("2019-12-31 23:58", 2), ohlcv("2020-01-02", 2)]))
    parquet(ql / "fx/forex/eurcad_1m.parquet", ohlcv("2021-01-04", 3))
    parquet(ql / "fx/forex/eurusd_1m.parquet", ohlcv("2021-01-04", 3))                     # HistData copy
    (ql / "fx/xauusd").mkdir(parents=True)
    (ql / "fx/xauusd/XAU_1m_data.csv").write_text("Date;Open;High;Low;Close;Volume\n2004.06.11 07:18;384;384.1;384;384;3\n")
    opt = pd.DataFrame({"quote_date": pd.to_datetime(["2010-01-04"] * 2), "expiry": pd.to_datetime(["2010-01-15"] * 2),
                        "kind": ["C", "P"], "strike": [110.0, 110.0], "bid": [3.0, 1.0], "ask": [3.1, 1.1],
                        "underlying": ["SPY", "SPY"], "dte": [11, 11]})
    parquet(ql / "us/optionsdx/spy/spy_eod_2010.parquet", opt, index=False)
    counts = run("kaggle", tmp_path)
    assert counts["bar_1m/fx"] == 2 + 3 and counts["bar_1m/metal"] == 1 and counts["option_eod/SPY"] == 2
    assert store.bars("GBPUSD", "1m").index.max() < pd.Timestamp("2020-01-01")
    assert not store.sql("select * from instrument where symbol = 'EURUSD'").shape[0]


def test_alpaca_with_spliced_fallback(db, tmp_path):
    us = tmp_path / "quantlab/data/us"
    t = pd.to_datetime(["2024-01-02 05:00", "2024-01-03 05:00"], utc=True)
    parquet(us / "alpaca/daily.parquet", pd.DataFrame({"symbol": "AAPL", "t": t, "o": 1.0, "h": 2.0, "l": 0.5,
                                                       "c": [1.5, 1.6], "v": 10, "n": 1, "vw": 1.5}), index=False)
    parquet(us / "alpaca/m30/AAPL.parquet", pd.DataFrame({"t": pd.to_datetime(["2024-01-02 14:30"], utc=True),
                                                          "o": 1.0, "h": 1.0, "l": 1.0, "c": 1.0, "v": 5}), index=False)
    ohlc = tmp_path / "tactical-backtester/data/ohlc"
    ohlc.mkdir(parents=True)
    for sym in ("AAPL", "ZZZ"):
        (ohlc / f"{sym}.csv").write_text("date,open,high,low,close,volume\n2000-01-03,1,1,1,1,100\n")
    counts = run("alpaca", tmp_path)
    assert counts["bar_1d/daily"] == 2 and counts["bar_intraday/m30"] == 1 and counts["bar_1d/ohlc_spliced"] == 1
    assert store.bars("AAPL", "1d").c.tolist() == [1.5, 1.6]
    assert store.bars("AAPL", "30m").index[0] == pd.Timestamp("2024-01-02 14:30")
    assert store.sql("select asset_class from instrument where symbol = 'ZZZ'").asset_class[0] == "us-spliced"


def test_yfinance_prefers_the_raw_download(db, tmp_path):
    tbt = tmp_path / "tactical-backtester/data"
    (tbt / "raw").mkdir(parents=True)
    (tbt / "raw/SPY.csv").write_text("date,open,high,low,close,adj_close,volume,div,split\n"
                                     "2024-01-02,470,472,469,471,465,100,0,0\n")
    (tbt / "proxy").mkdir(parents=True)
    (tbt / "proxy/VUSTX.csv").write_text("date,close\n1986-05-19,0.80\n1986-05-20,0.81\n")
    cache = tmp_path / "quantlab/data/cache"
    parquet(cache / "SPY__1d__2010-01-04__2023-12-29.parquet", ohlcv("2023-12-28", 2, "D", 465.0))
    assert run("yfinance", tmp_path) == {"bar_1d": 3}
    spy = store.bars("SPY", "1d")
    assert spy.c.tolist() == [471.0] and spy.adj_c.tolist() == [465.0]
    assert store.bars("VUSTX", "1d").adj_c.tolist() == [0.80, 0.81]


def test_tiingo_newest_run_wins(db, tmp_path):
    raw = tmp_path / "portfolio/storage/raw/tiingo"
    row = {"date": "2024-01-02T00:00:00.000Z", "open": 1, "high": 2, "low": 0.5, "close": 1.5, "volume": 10,
           "adjClose": 1.4, "divCash": 0.0, "splitFactor": 1.0}
    for v, close in ((3, 1.5), (6, 1.7)):
        (raw / f"v{v}").mkdir(parents=True)
        (raw / f"v{v}/SPY.json.gz").write_bytes(gzip.compress(json.dumps([{**row, "close": close}]).encode()))
    assert run("tiingo", tmp_path) == {"bar_1d": 1}
    assert store.bars("SPY", "1d").c.tolist() == [1.7]


def test_cboe(db, tmp_path):
    bench = tmp_path / "quantlab/data/us/cboe_benchmarks"
    parquet(bench / "vix_1d.parquet", ohlcv("2024-01-02", 2, "D", 13.0))
    parquet(bench / "put_1d.parquet", ohlcv("2024-01-02", 2, "D", 900.0))
    (bench / "metadata.json").write_text(json.dumps({"series": [{"symbol": "VIX", "source": "cboe_cdn"},
                                                                {"symbol": "PUT", "source": "yfinance"}]}))
    vx = pd.DataFrame({"trade_date": pd.to_datetime(["2024-01-02"]), "expiry": pd.to_datetime(["2024-01-17"]),
                       "contract": ["VX 2024-01-17"], "open": 14.0, "high": 14.5, "low": 13.9, "close": 14.2,
                       "settle": 14.2, "volume": 1000, "open_interest": 5000})
    parquet(tmp_path / "quantlab/data/us/cboe_vx/vx_contracts.parquet", vx, index=False)
    assert run("cboe", tmp_path) == {"bar_1d/index": 2, "future_eod/VX": 1}
    with pytest.raises(ValueError):
        store.bars("PUT", "1d")


def test_b3_reads_cotahist(db, tmp_path):
    def line(sym, mkt, close):
        rec = list(" " * 245)
        for (a, b), v in {(0, 2): "01", (2, 10): "20240102", (12, 24): sym.ljust(12), (24, 27): mkt,
                          (56, 69): "0000000003000", (69, 82): "0000000003100", (82, 95): "0000000002900",
                          (108, 121): f"{close:013d}", (152, 170): "000000000000001000"}.items():
            rec[a:b] = v
        return "".join(rec)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("COTAHIST_A2024.TXT", "\n".join([line("PETR4", "010", 3050), line("PETR4E", "070", 10)]))
    raw = tmp_path / "quantlab/data/br/b3/raw"
    raw.mkdir(parents=True)
    (raw / "COTAHIST_A2024.ZIP").write_bytes(buf.getvalue())
    assert run("b3", tmp_path) == {"bar_1d": 1}
    assert store.bars("PETR4", "1d").c.tolist() == [30.5]


def test_sp500_membership_builds_stints(db, tmp_path):
    f = tmp_path / "quantlab/data/us/sp500/sp500_historical_members.csv"
    f.parent.mkdir(parents=True)
    f.write_text('date,tickers\n2000-01-03,"AAA,BBB"\n2001-01-02,"AAA,CCC"\n2002-01-02,"AAA,BBB"\n')
    assert run("sp500_membership", tmp_path) == {"membership/SPX": 4}
    assert store.members("SPX", "2001-06-01") == ["AAA", "CCC"]
    assert store.members("SPX", "2003-06-01") == ["AAA", "BBB"]
