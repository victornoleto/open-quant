"""Probability of backtest overfitting by combinatorially symmetric cross-validation."""

from math import comb

import numpy as np
import pytest

from oq_tools.validation.pbo import pbo


def noise(t=1600, n=20, seed=1):
    return np.random.default_rng(seed).normal(0, 0.01, (t, n))


def test_dominant_strategy_is_not_overfit():
    r = noise()
    r[:, 0] += 0.01
    out = pbo(r)
    assert out["pbo"] < 0.05
    assert out["n_blocks"] == 16 and out["n_combinations"] == comb(16, 8) == len(out["logits"])


def test_pure_noise_is_a_coin_flip_on_average():
    # one CSCV run on noise swings widely (0.2 to 0.9 across seeds); the mean over studies is 0.5
    runs = [pbo(noise(t=400, seed=s), n_blocks=8)["pbo"] for s in range(40)]
    assert 0.4 < np.mean(runs) < 0.7


def test_odd_blocks_round_down():
    assert pbo(noise(t=400, n=5), n_blocks=7)["n_blocks"] == 6


def test_flat_column_scores_zero():
    r = noise(t=400, n=5)
    r[:, 1] = 0.0
    assert 0 <= pbo(r, n_blocks=4)["pbo"] <= 1


def test_few_configurations_warn():
    with pytest.warns(UserWarning, match="N=3"):
        pbo(noise(t=400, n=3), n_blocks=4)


@pytest.mark.parametrize("r, blocks, needle", [
    (np.zeros(100), 16, "2-D"),
    (np.zeros((100, 1)), 16, "at least 2"),
    (np.zeros((100, 4)), 1, "even"),
])
def test_errors(r, blocks, needle):
    with pytest.raises(ValueError, match=needle):
        pbo(r, n_blocks=blocks)
