"""Chart: validation, corporate-action adjustment and weekly aggregation."""

import pytest

from open_quant_tools.features import chart



@pytest.mark.parametrize("body", [
    {"symbol": "SPYSIM", "interval": "1d", "adjustment": "split"},
    {"symbol": "TBILL", "interval": "1d", "adjustment": "raw"},
    {"symbol": "SPY?L=2", "interval": "1d", "adjustment": "raw"},
    {"symbol": "SPY", "interval": "1d", "adjustment": "native"},      # native bars are not computed
    {"symbol": "SPY", "interval": "1h", "adjustment": "split"},
    {"symbol": "SPY", "interval": "1d", "adjustment": "bogus"},
])
def test_rejects_sim_and_bad_adjustment(body):
    with pytest.raises(ValueError):
        chart.validate(body)


def test_accepts_valid():
    chart.validate({"symbol": "SCHD", "interval": "1d", "adjustment": "total"})
    chart.validate({"symbol": "SCHD", "interval": "1h", "adjustment": "native"})


