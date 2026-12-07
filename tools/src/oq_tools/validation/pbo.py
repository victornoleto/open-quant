"""Probability of Backtest Overfitting by CSCV (Lopez de Prado, *Advances in Financial Machine Learning*, p.208-211;
Bailey, Borwein, Lopez de Prado & Zhu 2017; Masters' CSCV_CORE.CPP as the reference translation).

The rows (time) are cut into `n_blocks` contiguous blocks. For every balanced split of the blocks into in-sample and
out-of-sample halves, the configuration with the best in-sample Sharpe is located in the out-of-sample ranking. PBO
is the share of splits where it lands at or below the out-of-sample median: the in-sample winner is as likely to lose
as to win out of sample. A gate rejects at PBO >= 0.5. Ported from the legacy `mlab/validation/pbo.py`.
"""

from __future__ import annotations

import warnings
from itertools import combinations

import numpy as np

MIN_HONEST_N = 4  # with fewer configurations one CSCV run swings between ~0.02 and ~0.9 on pure noise
_EPS = 1e-10


def _sharpe_columns(m: np.ndarray) -> np.ndarray:
    sd = m.std(axis=0)
    return np.divide(m.mean(axis=0), sd, out=np.zeros(m.shape[1]), where=sd > 1e-12)


def pbo(returns: np.ndarray, n_blocks: int = 16) -> dict:
    """`returns`: T × N, one column per configuration tried. Odd `n_blocks` round down (Masters)."""
    r = np.asarray(returns, dtype=float)
    if r.ndim != 2:
        raise ValueError(f"returns must be 2-D (time × configurations), got shape {r.shape}")
    T, N = r.shape
    if N < 2:
        raise ValueError("PBO needs at least 2 configurations (columns); with one there is no selection to judge")
    if N < MIN_HONEST_N:
        warnings.warn(f"PBO with N={N} configurations (< {MIN_HONEST_N}) is unstable: read it as a diagnostic",
                      UserWarning, stacklevel=2)
    n_blocks -= n_blocks % 2
    if n_blocks < 2:
        raise ValueError("n_blocks must round down to an even number >= 2")
    blocks = np.array_split(np.arange(T), n_blocks)
    logits, below = [], 0
    for combo in combinations(range(n_blocks), n_blocks // 2):
        ins = np.concatenate([blocks[b] for b in combo])
        oos = np.concatenate([blocks[b] for b in range(n_blocks) if b not in combo])
        oos_sr = _sharpe_columns(r[oos])
        best = int(np.argmax(_sharpe_columns(r[ins])))
        rank = np.count_nonzero(oos_sr <= oos_sr[best]) / (N + 1)  # counts the winner itself (Masters)
        below += rank <= 0.5
        rr = min(max(rank, _EPS), 1 - _EPS)
        logits.append(float(np.log(rr / (1 - rr))))
    return {"pbo": below / len(logits), "logits": logits, "n_blocks": n_blocks, "n_combinations": len(logits)}
