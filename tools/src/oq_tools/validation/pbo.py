"""Probability of Backtest Overfitting by CSCV (Lopez de Prado, *Advances in Financial Machine Learning*, p.208-211;
Bailey, Borwein, Lopez de Prado & Zhu 2017; Masters' CSCV_CORE.CPP as the reference translation).

The rows (time) are cut into `n_blocks` contiguous blocks. For every balanced split of the blocks into in-sample and
out-of-sample halves, the configuration with the best in-sample Sharpe is located in the out-of-sample ranking. PBO
is the share of splits where it lands at or below the out-of-sample median: the in-sample winner is as likely to lose
as to win out of sample. A gate rejects at PBO >= 0.5. Ported from the legacy `mlab/validation/pbo.py`.

`stat` picks what "best" means: "sharpe" (the default) or "mean", the average of the returns, which for log returns is
the log growth. The memory is `C(n_blocks, n_blocks / 2) × N` floats per array: 12,870 splits (16 blocks) × 76,296
configurations is ~8 GB each, 252 splits (10 blocks) ~150 MB; cut the configurations or the blocks for a wide matrix.
"""

from __future__ import annotations

import warnings
from itertools import combinations

import numpy as np

MIN_HONEST_N = 4  # with fewer configurations one CSCV run swings between ~0.02 and ~0.9 on pure noise
_EPS = 1e-10


def _stat(s1: np.ndarray, s2: np.ndarray | None, k: np.ndarray) -> np.ndarray:
    """Per-column average (`s2` is None) or Sharpe (population std) from counts, sums and sums of squares; 0 for a
    flat column's Sharpe."""
    mu = s1 / k[:, None]
    if s2 is None:
        return mu
    sd = np.sqrt(np.maximum(s2 / k[:, None] - mu * mu, 0.0))
    return np.divide(mu, sd, out=np.zeros_like(mu), where=sd > 1e-12)


def pbo(returns: np.ndarray, n_blocks: int = 16, *, stat: str = "sharpe") -> dict:
    """`returns`: T × N, one column per configuration tried. Odd `n_blocks` round down (Masters). `is_best` and
    `oos_best` are the statistic of the in-sample winner in each split, in sample and out of sample."""
    if stat not in ("sharpe", "mean"):
        raise ValueError(f"stat must be 'sharpe' or 'mean', got {stat!r}")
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
    # Every split's in-sample and out-of-sample Sharpe follows from per-block statistics: no pass over the rows per split.
    blocks = np.array_split(np.arange(T), n_blocks)
    cnt = np.array([len(b) for b in blocks], dtype=float)
    s1 = np.stack([r[b].sum(axis=0) for b in blocks])
    s2 = np.stack([(r[b] ** 2).sum(axis=0) for b in blocks]) if stat == "sharpe" else None
    combos = list(combinations(range(n_blocks), n_blocks // 2))
    m = np.zeros((len(combos), n_blocks))
    for i, c in enumerate(combos):
        m[i, list(c)] = 1.0
    is1, is2, k_is = m @ s1, None if s2 is None else m @ s2, m @ cnt
    ins = _stat(is1, is2, k_is)
    oos = _stat(s1.sum(axis=0) - is1, None if s2 is None else s2.sum(axis=0) - is2, cnt.sum() - k_is)
    winner = ins.argmax(axis=1)
    best = oos[np.arange(len(m)), winner]
    rank = (oos <= best[:, None]).sum(axis=1) / (N + 1)  # counts the winner itself (Masters)
    rr = np.clip(rank, _EPS, 1 - _EPS)
    return {"pbo": float((rank <= 0.5).mean()), "logits": np.log(rr / (1 - rr)).tolist(), "n_blocks": n_blocks,
            "n_combinations": len(combos), "is_best": ins[np.arange(len(m)), winner].tolist(), "oos_best": best.tolist()}
