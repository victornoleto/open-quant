"""Monthly series in reais: splices with proxy flags, fees, withholding and the RSST synthetic."""

import numpy as np
import pandas as pd
import pytest

from oq_tools.retirement import brl_series as bs


def series(values, dates):
    return pd.Series(values, pd.DatetimeIndex(dates), dtype=float)


def monthly(values, start):
    return pd.Series(values, pd.period_range(start, periods=len(values), freq="M"), dtype=float)


def test_concat_ima_takes_the_central_bank_only_where_anbima_has_no_point_and_up_to_its_last_day():
    anbima = series([1.0, 9.0], ["2004-03-31", "2023-05-31"])
    bcb = series([2.0, 3.0, 4.0], ["2004-04-30", "2023-05-18", "2023-05-19"])
    out = bs.concat_ima(anbima, bcb)
    assert out.tolist() == [1.0, 2.0, 3.0, 9.0] and out.index.is_unique
    overlap = bs.concat_ima(series([5.0], ["2004-04-30"]), bcb)
    assert overlap.tolist() == [5.0, 3.0]
    assert bs.concat_ima(anbima, bcb, bcb_last="2004-04-30").tolist() == [1.0, 2.0, 9.0]


def test_month_level_and_returns_leave_holes_empty():
    level = series([100, 101, 110, 121], ["2020-01-15", "2020-01-31", "2020-02-28", "2020-04-30"])
    lv = bs.month_level(level)
    assert lv.iloc[0] == 101 and np.isnan(lv.iloc[2]) and len(lv) == 4
    r = bs.month_returns(level)
    assert list(r.index.astype(str)) == ["2020-02"] and r.iloc[0] == pytest.approx(110 / 101 - 1)


def test_month_compound_of_a_daily_rate_in_percent():
    out = bs.month_compound(series([1.0, 1.0, 2.0], ["2020-01-02", "2020-01-03", "2020-02-03"]))
    assert out.tolist() == pytest.approx([1.01 ** 2 - 1, 0.02])


def test_splice_takes_each_month_from_the_first_source_that_has_it_and_marks_the_proxy():
    r, proxy = bs.splice([monthly([0.03], "2020-03"), monthly([0.02, 0.99], "2020-02"),
                          monthly([0.01, 0.99, 0.99], "2020-01")])
    assert r.tolist() == [0.01, 0.02, 0.03] and proxy.tolist() == [True, True, False]


def test_fee_and_withholding_by_hand():
    r = monthly([0.01], "2020-01")
    assert bs.net_of_fee(r, 0.02).iloc[0] == pytest.approx(1.01 * 0.98 ** (1 / 12) - 1)
    assert bs.rv_net(r, 0.0, 0.012).iloc[0] == pytest.approx(0.01 - 0.012 * 0.3 / 12)
    assert bs.rv_net(r, -0.5, 0.012, withholding=0.15).iloc[0] == pytest.approx(0.01 - 0.012 * 0.15 / 12)


def test_daily_returns_compound_into_months():
    daily = bs.daily_returns(series([100, 110, 121], ["2020-01-30", "2020-01-31", "2020-02-03"]))
    assert bs.compound_months(daily).tolist() == pytest.approx([0.1, 0.1])
    assert bs.compound_months(daily, 0.12).iloc[0] == pytest.approx(1.1 * 0.88 ** (1 / 12) - 1)


def test_managed_futures_and_rsst_synthetic_fall_back_before_the_own_series():
    days = ["2020-01-02", "2020-01-03", "2020-01-06"]
    spy = series([100, 101, 101], days)
    kmlm = series([100, 102, 104.04], days)
    dbmf = series([100, 104], days[1:])
    cash = series([100, 100, 100], days)
    assert bs.mf_daily(dbmf, kmlm).tolist() == pytest.approx([0.02, 0.04])
    out = bs.rsst_daily(spy, kmlm, dbmf, cash)
    assert out.tolist() == pytest.approx([0.01 + 0.5 * 0.02 + 0.5 * 0.02, 0.0 + 0.5 * 0.02 + 0.5 * 0.04])
