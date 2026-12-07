"""Block permutation of a strategy's target weights."""

import numpy as np
import pandas as pd

from oq_tools.validation.permutation import block_permutation

DAYS = pd.bdate_range("2000-01-03", periods=600)
RET = pd.Series(np.where(np.arange(600) % 2 == 0, 0.01, -0.0095), DAYS)


def simulate(w: pd.DataFrame) -> pd.Series:
    return 10_000 * (1 + w["X"] * RET).cumprod()


def test_constant_weights_have_no_timing():
    out = block_permutation(pd.DataFrame({"X": 1.0}, DAYS), simulate, block=20, n_perm=50, seed=0)
    assert out["p_value_sharpe"] > 0.5 and out["p_value_cagr"] > 0.5
    assert out["sharpe_perm_median"] == out["sharpe_real"]


def test_perfect_foresight_gets_the_smallest_p():
    w = pd.DataFrame({"X": (RET > 0).astype(float)})
    out = block_permutation(w, simulate, block=1, n_perm=50, seed=0)
    assert out["p_value_sharpe"] == 1 / 51 and out["p_value_cagr"] == 1 / 51
    assert out["cagr_real"] > out["cagr_perm_median"] and out["sharpe_perm_p95"] < out["sharpe_real"]
