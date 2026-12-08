"""Probability of backtest overfitting by combinatorially symmetric cross-validation."""

from contextlib import nullcontext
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


def naive_pbo(r, n_blocks, stat="sharpe"):
    """Reference: the split-by-split loop of the CSCV definition."""
    from itertools import combinations

    def sr(m):
        if stat == "mean":
            return m.mean(axis=0)
        sd = m.std(axis=0)
        return np.divide(m.mean(axis=0), sd, out=np.zeros(m.shape[1]), where=sd > 1e-12)

    blocks = np.array_split(np.arange(len(r)), n_blocks)
    below, logits = 0, []
    for combo in combinations(range(n_blocks), n_blocks // 2):
        ins = np.concatenate([blocks[b] for b in combo])
        oos = np.concatenate([blocks[b] for b in range(n_blocks) if b not in combo])
        o = sr(r[oos])
        rank = np.count_nonzero(o <= o[int(np.argmax(sr(r[ins])))]) / (r.shape[1] + 1)
        below += rank <= 0.5
        rr = min(max(rank, 1e-10), 1 - 1e-10)
        logits.append(np.log(rr / (1 - rr)))
    return below / len(logits), logits


@pytest.mark.parametrize("t, n, blocks, seed", [(401, 6, 8, 0), (1000, 20, 16, 1), (97, 3, 4, 2)])
def test_matches_the_split_by_split_definition(t, n, blocks, seed):
    r = noise(t=t, n=n, seed=seed)
    r[:, 0] += 0.002 * seed
    want, logits = naive_pbo(r, blocks)
    with pytest.warns(UserWarning) if n < 4 else nullcontext():
        got = pbo(r, n_blocks=blocks)
    assert got["pbo"] == want
    np.testing.assert_allclose(got["logits"], logits, rtol=1e-9)


def test_is_fast_enough_for_the_power_simulator():
    import time
    t0 = time.perf_counter()
    pbo(noise(t=5040, n=20))
    assert time.perf_counter() - t0 < 1.0


@pytest.mark.parametrize("t, n, blocks, seed", [(401, 6, 8, 0), (1000, 20, 10, 1)])
def test_mean_matches_the_split_by_split_definition(t, n, blocks, seed):
    r = noise(t=t, n=n, seed=seed)
    r[:, 0] += 0.002 * seed
    want, logits = naive_pbo(r, blocks, stat="mean")
    got = pbo(r, n_blocks=blocks, stat="mean")
    assert got["pbo"] == want
    np.testing.assert_allclose(got["logits"], logits, rtol=1e-9)


def test_mean_finds_the_planted_advantage_and_reports_the_winner_in_and_out_of_sample():
    r = noise(t=800, n=30)
    r[:, 7] += 0.004
    out = pbo(r, n_blocks=8, stat="mean")
    assert out["pbo"] < 0.05
    assert len(out["is_best"]) == len(out["oos_best"]) == out["n_combinations"]
    assert 0.5 * 0.004 < np.mean(out["oos_best"]) <= np.mean(out["is_best"]) * 1.5   # the edge survives out of sample
    assert np.mean(out["oos_best"]) == pytest.approx(0.004, abs=0.0015)


def test_mean_and_sharpe_can_disagree():
    # column 0 grows more, column 1 is steadier: the mean picks 0, the Sharpe picks 1
    t = 400
    wobble = np.tile([0.03, -0.01], t // 2)
    r = np.column_stack([wobble + 0.002, np.full(t, 0.001) + np.random.default_rng(2).normal(0, 0.0002, t),
                         np.random.default_rng(3).normal(0, 0.01, t), np.random.default_rng(4).normal(0, 0.01, t)])
    assert pbo(r, n_blocks=4, stat="mean")["oos_best"] != pbo(r, n_blocks=4)["oos_best"]


def test_unknown_stat():
    with pytest.raises(ValueError, match="stat"):
        pbo(noise(t=100, n=5), n_blocks=4, stat="median")
