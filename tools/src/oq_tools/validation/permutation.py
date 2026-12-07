"""Block permutation test of a strategy's timing: the target weights are cut into blocks of `block` sessions and
shuffled (average exposure and typical holding length survive, the timing does not), then re-simulated.

p = (k + 1) / (n + 1), never zero. It is not evidence for a rule chosen by its performance: on the legacy audit half
of the non-chosen candidates and most rules selected on pure noise had p < 0.05. Ported from the tactical
backtester's `robust.permutation_test`, with the simulator passed in.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

from oq_tools.validation.sharpe import sharpe


def _cagr(equity: pd.Series) -> float:
    days = (equity.index[-1] - equity.index[0]).days
    return float((equity.iloc[-1] / equity.iloc[0]) ** (365.25 / days) - 1)


def block_permutation(weights: pd.DataFrame, simulate: Callable[[pd.DataFrame], pd.Series], *, block: int = 60,
                      n_perm: int = 300, seed: int = 0) -> dict:
    """`simulate` turns a weight frame (dates × tickers) into an equity curve on the same dates."""
    rng = np.random.default_rng(seed)
    real = simulate(weights)
    n = len(weights)
    starts = np.arange(0, n, block)
    w = weights.to_numpy()
    sh, cg = np.empty(n_perm), np.empty(n_perm)
    for i in range(n_perm):
        ix = np.concatenate([np.arange(s, min(s + block, n)) for s in rng.permutation(starts)])
        eq = simulate(pd.DataFrame(w[ix], weights.index, weights.columns))
        sh[i], cg[i] = sharpe(eq.pct_change().dropna()), _cagr(eq)
    s_real, c_real = sharpe(real.pct_change().dropna()), _cagr(real)
    return {"sharpe_real": s_real, "sharpe_perm_median": float(np.median(sh)),
            "sharpe_perm_p95": float(np.quantile(sh, .95)),
            "p_value_sharpe": float(((sh >= s_real).sum() + 1) / (n_perm + 1)),
            "cagr_real": c_real, "cagr_perm_median": float(np.median(cg)),
            "p_value_cagr": float(((cg >= c_real).sum() + 1) / (n_perm + 1))}
