"""Backtester rules outside the stored cases."""


import numpy as np
import pandas as pd

import pytest

import snapshot
from open_quant_tools import store
from open_quant_tools.features.backtest import run




def test_ur_uv_needs_window_and_random_modifiers_refuse():
    from open_quant_tools.features import tickers

    with pytest.raises(ValueError, match="backtest window"):
        tickers.series("SPYSIM?UR=9&UV=20")
    with pytest.raises(NotImplementedError, match="random modifier"):
        tickers.series("SPYSIM?UC=1")


def test_bond_curve_requires_all_parameters():
    from open_quant_tools.features import tickers

    with pytest.raises(ValueError, match="YL, YH, ML and MH"):
        tickers.series("B!YL=DGS7&YH=DGS10&ML=7&M=8.4&E=0.15")


def test_glide_weights_interpolate_in_trading_days():
    from open_quant_tools.features.backtest import glide_weights, holding_label
    idx = pd.bdate_range("2020-01-01", periods=11)
    anchors = [{"date": "", "weights": [100, 0]}, {"date": str(idx[4].date()), "weights": [60, 40]},
               {"date": "", "weights": [0, 100]}]
    w = glide_weights(idx, {"anchors": anchors})
    np.testing.assert_allclose(w[:, 0], [1, .9, .8, .7, .6, .5, .4, .3, .2, .1, 0], atol=1e-12)
    np.testing.assert_allclose(w.sum(axis=1), 1)
    assert [holding_label(t) for t in ("CASHX", "TBILL", "CASHBRL", "SPYSIM")] == ["CASH", "CASH", "CASH", "SPYSIM"]


@pytest.mark.skipif(not store.DB.exists(), reason="market database not found (docs/data.md)")
def test_implicit_benchmark_hidden_but_explicit_kept():
    """Without `benchmark_ticker` SPYSIM is only the reference (outside the lists); named explicitly, it is an item."""
    body = snapshot.request("backtest/benchmark_default")
    imp, exp = run(body), run({**body, "benchmark_ticker": "SPYSIM"})
    assert imp["benchmark_explicit"] is False and exp["benchmark_explicit"] is True
    assert len(imp["stats"]) == 2 and len(exp["stats"]) == 3
    assert imp["stats"][0] == exp["stats"][0] or imp["stats"][0]["cagr"] == exp["stats"][0]["cagr"]
