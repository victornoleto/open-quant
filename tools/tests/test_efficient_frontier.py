import numpy as np

from open_quant_tools.features import efficient_frontier as ef

_cache: dict = {}


def test_rolling_label_and_percentile_rule():
    """Axis label of the rolling CAGR objective and the two percentile rules:
    SWR `N·pct//100`, rolling `(N−1)·pct//100`."""
    assert ef.rolling_label(36, 10, False) == "10th Rolling 3y-CAGR"
    assert ef.rolling_label(120, 5, True) == "5th Rolling 10y Excess CAGR"
    assert ef.rolling_label(18, 0, False) == "Min Rolling 1.5y-CAGR"
    assert ef._pick(np.sort(np.arange(100.0))[:, None], 5)[0] == 5.0
    x = np.arange(10.0)[:, None]  # N=10, pct 10: rolling uses index 0, SWR index 1
    assert ef._pick(x, 10, rolling=True)[0] == 0.0 and ef._pick(x, 10)[0] == 1.0
