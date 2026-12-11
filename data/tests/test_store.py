import pandas as pd
import pytest

from oq_data import store


def series(values, start="2020-01-01"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq="B"), dtype=float)


def test_round_trip_keeps_shape_and_values(db):
    s = series([1.0, 2.5, 3.25])
    store.write("total", "SPY", s, provider="alpha")
    out = store.read("total", "SPY")
    assert out.name == "value" and out.index.name == "date"
    assert isinstance(out.index, pd.DatetimeIndex)
    assert out.tolist() == [1.0, 2.5, 3.25]
    assert list(out.index) == list(s.index)


def test_rewrite_replaces_the_series(db):
    store.write("total", "SPY", series([1.0, 2.0, 3.0]), provider="alpha")
    store.write("total", "SPY", series([9.0, 8.0], start="2021-01-01"), provider="alpha")
    out = store.read("total", "SPY")
    assert out.tolist() == [9.0, 8.0]
    assert store.names("total") == ["SPY"]


def test_missing_values_are_dropped(db):
    store.write("rate", "DGS10", series([1.0, float("nan"), 3.0]), provider="alpha")
    assert store.read("rate", "DGS10").tolist() == [1.0, 3.0]


def test_invalid_kind(db):
    with pytest.raises(ValueError, match="unknown kind 'bogus'"):
        store.write("bogus", "X", series([1.0]), provider="alpha")


def test_dividend_and_split_kinds(db):
    store.write("dividend", "BBAS3", series([0.25, 0.5]), provider="b3")
    store.write("split", "BBAS3", series([2.0]), provider="b3")
    assert store.read("dividend", "BBAS3").tolist() == [0.25, 0.5]
    assert store.read("split", "BBAS3").tolist() == [2.0]


def test_unknown_series_message(db):
    with pytest.raises(ValueError, match="unknown ticker 'NOPE': no total series in the market database"):
        store.read("total", "NOPE")
    with pytest.raises(ValueError, match="unknown rate 'NOPE': no rate series"):
        store.read("rate", "NOPE")
    assert not store.has("total", "NOPE")


def test_missing_database(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "absent.duckdb")
    store.reset()
    with pytest.raises(ValueError, match="market database not found at .*absent.duckdb"):
        store.read("total", "SPY")
    with pytest.raises(ValueError, match="market database not found"):
        store.names("total")
    store.reset()


def test_provider_preference(db):
    store.write("total", "SPY", series([1.0]), provider="beta")
    store.write("total", "SPY", series([2.0]), provider="alpha")
    # no priority file: providers in alphabetical order
    assert store.read("total", "SPY").tolist() == [2.0]
    (db.parent / "priority.toml").write_text('order = ["beta", "alpha"]\n')
    store.reset()
    assert store.read("total", "SPY").tolist() == [1.0]
    assert store.read("total", "SPY", provider="alpha").tolist() == [2.0]
    with pytest.raises(ValueError, match="unknown ticker 'SPY'"):
        store.read("total", "SPY", provider="gamma")


def test_read_returns_a_copy(db):
    store.write("total", "SPY", series([1.0, 2.0]), provider="alpha")
    out = store.read("total", "SPY")
    out.iloc[0] = 99.0
    assert store.read("total", "SPY").iloc[0] == 1.0


def minute_bars():
    ts = pd.date_range("2024-01-02 09:00", periods=120, freq="min")
    close = pd.Series(range(120), index=ts, dtype=float) + 100
    return pd.DataFrame({"ts": ts, "o": close.values, "h": close.values + 1, "l": close.values - 1,
                         "c": close.values, "v": 1.0})


def test_bars_minute_and_resample(db):
    with store.writer() as con:
        store.put_bars(con, "alpha", "EURUSD", "fx", "1m", minute_bars(), tz="America/New_York")
    m1 = store.bars("EURUSD", "1m")
    assert len(m1) == 120 and list(m1.columns) == ["o", "h", "l", "c", "v"]
    h1 = store.bars("EURUSD", "1h")
    assert len(h1) == 2
    first = h1.iloc[0]
    assert (first.o, first.h, first.l, first.c, first.v) == (100.0, 160.0, 99.0, 159.0, 60.0)
    part = store.bars("EURUSD", "1m", start="2024-01-02 10:00", end="2024-01-02 10:09")
    assert len(part) == 10


def test_bars_daily_and_provider_choice(db):
    d = pd.DataFrame({"d": pd.date_range("2024-01-02", periods=3, freq="B"), "o": 1.0, "h": 2.0, "l": 0.5,
                      "c": [1.0, 1.1, 1.2], "v": 10.0})
    with store.writer() as con:
        store.put_bars(con, "beta", "SPY", "us-etf", "1d", d)
        store.put_bars(con, "alpha", "SPY", "us-etf", "1d", d.assign(c=[5.0, 5.1, 5.2]))
    assert store.bars("SPY", "1d")["c"].tolist() == [5.0, 5.1, 5.2]
    assert store.bars("SPY", "1d", provider="beta")["c"].tolist() == [1.0, 1.1, 1.2]
    with pytest.raises(ValueError, match="no 1d bars for 'QQQ'"):
        store.bars("QQQ", "1d")


def test_daily_bars_from_minutes_when_no_daily_table_rows(db):
    with store.writer() as con:
        store.put_bars(con, "alpha", "EURUSD", "fx", "1m", minute_bars())
    daily = store.bars("EURUSD", "1d")
    assert len(daily) == 1 and daily.iloc[0].c == 219.0


def test_put_bars_replaces_the_covered_range(db):
    bars = minute_bars()
    with store.writer() as con:
        store.put_bars(con, "alpha", "EURUSD", "fx", "1m", bars)
        store.put_bars(con, "alpha", "EURUSD", "fx", "1m", bars.iloc[60:].assign(c=0.0))
    out = store.bars("EURUSD", "1m")
    assert len(out) == 120 and (out.c.iloc[60:] == 0).all() and (out.c.iloc[:60] > 0).all()


def test_members_on_a_date(db):
    m = pd.DataFrame({"symbol": ["AAA", "BBB", "CCC"], "start_d": pd.to_datetime(["2000-01-01", "2005-01-01", "2000-01-01"]),
                      "end_d": pd.to_datetime([None, None, "2004-12-31"])})
    with store.writer() as con:
        store.put_membership(con, "alpha", "SPX", m)
    assert store.members("SPX", "2003-06-30") == ["AAA", "CCC"]
    assert store.members("SPX", "2010-01-04") == ["AAA", "BBB"]


def test_sql_pushes_reductions(db):
    store.write("total", "SPY", series([1.0, 2.0, 3.0]), provider="alpha")
    out = store.sql("select count(*) n, sum(v) s from series_point")
    assert out.n[0] == 3 and out.s[0] == 6.0


def test_sync_log_records_runs(db):
    with store.writer() as con:
        store.log_sync(con, "alpha", "daily", rows=3, first="2020-01-01", last="2020-01-03")
    log = store.sql("select provider, dataset, rows, status from sync_log")
    assert log.iloc[0].tolist() == ["alpha", "daily", 3, "ok"]


def test_has_and_series_in(db):
    store.write("total", "SPY", series([1.0, 2.0]), provider="alpha")
    assert store.has("total", "SPY") and not store.has("total", "NOPE")
    with store.writer() as con:
        assert store.series_in(con, "alpha", "total", "SPY").tolist() == [1.0, 2.0]
        assert store.series_in(con, "alpha", "total", "NOPE").empty


def test_bars_rejects_an_unknown_freq_and_a_symbol_without_rows(db):
    with pytest.raises(ValueError, match="unknown freq '2x'"):
        store.bars("SPY", "2x")
    with store.writer() as con:
        store.instrument(con, "alpha", "SPY", "us-etf")
    with pytest.raises(ValueError, match="no 1d bars for 'SPY'"):
        store.bars("SPY", "1d")


def test_members_of_an_unknown_index(db):
    with pytest.raises(ValueError, match="no membership for index 'NOPE'"):
        store.members("NOPE", "2020-01-01")


def test_empty_bar_writes_change_nothing(db):
    with store.writer() as con:
        assert store.put_bars(con, "alpha", "SPY", "us-etf", "1d", pd.DataFrame()) == 0
        assert store.put_bars_query(con, "alpha", "us-etf", "1d", "select 'SPY' symbol, current_date d where false") == 0
        assert con.execute("select count(*) from instrument").fetchone()[0] == 0
