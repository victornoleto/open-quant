"""Ticker series from daily bars: real ETFs that have bars but no total-return series."""

import numpy as np
import pandas as pd
import pytest

from oq_data import store
from oq_tools.core import market

DAYS = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"])


@pytest.fixture
def db(tmp_path, monkeypatch):
    """A temporary market database: a total series (AAA), bars with an adjusted close (BBB, as Yahoo stores them) and
    bars already adjusted, with `adj_c` empty (CCC, as Alpaca stores them)."""
    monkeypatch.setattr(store, "DB", tmp_path / "market.duckdb")
    with store.writer() as con:
        store.put_series(con, "fred", "total", "AAA", pd.Series([100.0, 101.0], index=DAYS[:2]))
        store.put_bars(con, "yfinance", "BBB", "us-etf", "1d", pd.DataFrame(
            {"d": DAYS, "o": [10.0, 11.0, 12.0], "h": [11.0, 12.0, 13.0], "l": [9.0, 10.0, 11.0],
             "c": [10.5, 11.5, 12.5], "v": [1.0, 1.0, 1.0], "adj_c": [10.0, 11.0, 12.0]}))
        store.put_bars(con, "alpaca", "CCC", "us-etf", "1d", pd.DataFrame(
            {"d": DAYS, "o": [19.0, 20.0, 21.0], "h": [21.0, 22.0, 23.0], "l": [18.0, 19.0, 20.0],
             "c": [20.0, 21.0, 22.0], "v": [1.0, 1.0, 1.0]}))
    store.reset()
    yield
    store.reset()


def values(ticker: str) -> list[float]:
    return market.load(ticker).set_index("date").value.tolist()


def test_bars_stand_in_for_a_missing_total_series(db):
    assert values("BBB") == [10.0, 11.0, 12.0]  # the adjusted close, not the raw one
    assert values("CCC") == [20.0, 21.0, 22.0]  # the provider adjusts the close itself


def test_a_total_series_wins_over_bars(db):
    assert values("AAA") == [100.0, 101.0]


def test_a_ticker_with_neither_is_unknown(db):
    with pytest.raises(ValueError, match="unknown ticker 'ZZZ'"):
        market.load("ZZZ")


def test_open_ratio_is_the_open_over_the_close_of_the_same_bar(db):
    ratio = market.open_ratio("BBB")
    assert list(ratio.index) == list(DAYS)
    assert np.allclose(ratio.to_numpy(), [10 / 10.5, 11 / 11.5, 12 / 12.5], rtol=0, atol=1e-15)
    assert market.open_ratio("AAA") is None  # no bars: no open


def test_ptax_is_flat_before_the_real(db):
    # the series is in cruzeiros before 1994-07-01 (2,750 the day before): those days take the first Real value
    with store.writer() as con:
        store.put_series(con, "bcb", "price", "SGS1",
                         pd.Series([2750.0, 1.0, 0.94], index=pd.to_datetime(["1994-06-30", "1994-07-01", "1994-07-04"])))
    store.reset()
    assert market.load_ptax().tolist() == [1.0, 1.0, 0.94]
