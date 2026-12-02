import numpy as np
import pytest

import snapshot
from open_quant_tools.features.tactical import run






def test_loop_extend_continues_returns_in_circular_order():
    """LOOP projection: after the last session the 1st, 2nd… returns of the series come again."""
    from open_quant_tools.features.backtest import loop_extend

    v = np.array([100.0, 110.0, 99.0, 108.9])  # returns +10%, −10%, +10%
    out = loop_extend(v, 4)
    assert np.allclose(out[4:] / out[3:-1], [1.10, 0.90, 1.10, 1.10])
    assert loop_extend(v, 0) is v


def test_cagr_extend_keeps_the_real_factor_constant():
    """CAGR projection: the tail grows by the daily real factor of the whole series, inflation frozen at the end."""
    from open_quant_tools.features.backtest import cagr_extend

    v, infl = np.array([100.0, 110.0, 99.0, 121.0]), np.array([1.0, 1.0, 1.1, 1.1])
    out_v, out_i = cagr_extend(v, infl, 3)
    real = out_v / out_i
    g = (real[3] / real[0]) ** (1 / 3)
    assert len(out_v) == len(out_i) == 7 and np.allclose(out_i[4:], 1.1)
    assert np.allclose(real[4:] / real[3:-1], g)
    same = cagr_extend(v, infl, 0)
    assert same[0] is v and same[1] is infl


def test_ranked_unsupported_cases_raise():
    """Rebalancing bands in ranked allocations and the efficient frontier of OPTIMIZE raise a clear error."""
    body = snapshot.request("tactical/ranked_basic")
    banded = {**body, "allocations": [{**body["allocations"][0], "absolute_dev": 5}, body["allocations"][1]]}
    with pytest.raises(NotImplementedError, match="bands"):
        run(banded)
    opt = snapshot.request("tactical/optimize_cagr")
    with pytest.raises(NotImplementedError, match="efficient frontier"):
        run({**opt, "include_efficient_frontier": True})


