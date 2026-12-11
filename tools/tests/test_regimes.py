import numpy as np
import pytest

from oq_tools.retirement import regimes

TRANS = np.array([[0.90, 0.10], [0.05, 0.95]])
MEANS = np.array([[-0.02, 0.01], [0.01, 0.00]])
COVARS = np.array([[[4e-4, 1e-4], [1e-4, 3e-4]], [[1e-4, 0.0], [0.0, 1e-4]]])
PARAMS = {"transmat": TRANS, "means": MEANS, "covars": COVARS}


@pytest.fixture(scope="module")
def chain():
    X, s = regimes.sample_hmm(PARAMS, 4000, 1, np.random.default_rng(3))
    return X[0], s[0]


def test_fit_recovers_two_planted_regimes(chain):
    X, _ = chain
    fit = regimes.fit_gaussian_hmm(X, 2, seed=1, n_init=2)
    assert np.allclose(fit["means"], MEANS, atol=0.004)
    assert np.allclose(fit["transmat"], TRANS, atol=0.04)
    assert np.allclose(fit["covars"], COVARS, atol=1.5e-4)
    assert fit["means"][0, 0] < fit["means"][1, 0]                         # ordered by the mean of column 0
    assert np.allclose(fit["transmat"].sum(axis=1), 1.0) and np.isclose(fit["startprob"].sum(), 1.0)
    assert np.isfinite(fit["loglik"])


def test_fit_is_reproducible_and_stops_at_the_tolerance(chain):
    X, _ = chain
    a = regimes.fit_gaussian_hmm(X, 2, seed=5, iters=3, tol=1e-6)
    b = regimes.fit_gaussian_hmm(X, 2, seed=5, iters=3, tol=1e-6)
    assert np.array_equal(a["means"], b["means"]) and a["loglik"] == b["loglik"]
    loose = regimes.fit_gaussian_hmm(X, 2, seed=5, tol=1e9)               # the first step already improves less than the tolerance
    assert loose["loglik"] <= regimes.fit_gaussian_hmm(X, 2, seed=5)["loglik"] + 1e-9


@pytest.mark.parametrize("X, states, match", [(np.zeros(30), 2, "2-D"), (np.zeros((30, 2)), 1, "at least 2"), (np.zeros((15, 2)), 2, "at least 20 rows")])
def test_fit_rejects_bad_input(X, states, match):
    with pytest.raises(ValueError, match=match):
        regimes.fit_gaussian_hmm(X, states, seed=0)


def test_stationary_solves_the_balance_equation():
    pi = regimes.stationary(TRANS)
    assert np.allclose(pi @ TRANS, pi) and np.isclose(pi.sum(), 1.0)
    assert np.allclose(pi, [1 / 3, 2 / 3])


def test_sample_shapes_seed_and_state_frequencies():
    X, s = regimes.sample_hmm(PARAMS, 500, 40, np.random.default_rng(9))
    X2, s2 = regimes.sample_hmm(PARAMS, 500, 40, np.random.default_rng(9))
    assert X.shape == (40, 500, 2) and s.shape == (40, 500)
    assert np.array_equal(X, X2) and np.array_equal(s, s2)
    assert abs((s == 0).mean() - 1 / 3) < 0.08
    assert abs(X[s == 0, 0].mean() - MEANS[0, 0]) < 0.003 and abs(X[s == 1, 0].mean() - MEANS[1, 0]) < 0.003


def test_sample_overrides_replace_means_and_transitions_only():
    shifted = MEANS + 0.5
    X, s = regimes.sample_hmm(PARAMS, 300, 30, np.random.default_rng(2), means=shifted)
    assert abs(X[s == 1, 0].mean() - 0.51) < 0.01
    sticky = np.array([[1.0, 0.0], [0.0, 1.0]])
    _, s2 = regimes.sample_hmm(PARAMS, 50, 20, np.random.default_rng(2), transmat=sticky)
    assert (s2 == s2[:, :1]).all()                                          # an absorbing chain never changes state
    with pytest.raises(ValueError, match="means must have shape"):
        regimes.sample_hmm(PARAMS, 10, 2, np.random.default_rng(0), means=np.zeros((3, 2)))


def test_crash_boost_changes_only_the_entry_into_the_state():
    t = np.array([[0.90, 0.05, 0.05], [0.10, 0.80, 0.10], [0.20, 0.30, 0.50]])
    b = regimes.crash_boost(t, 0, 2.0)
    assert np.allclose(b.sum(axis=1), 1.0)
    assert np.allclose(b[0], t[0])                                          # the crash row is untouched
    assert np.allclose(b[1:, 0], 2 * t[1:, 0])
    assert np.allclose(b[1, 1:] / b[1, 1:].sum(), t[1, 1:] / t[1, 1:].sum())   # the rest keeps its proportions
    assert np.array_equal(regimes.crash_boost(t, 0, 1.0), t)


def test_crash_boost_rejects_impossible_factors():
    t = np.array([[0.5, 0.5], [0.6, 0.4]])
    with pytest.raises(ValueError, match="at least 1"):
        regimes.crash_boost(t, 0, 0.5)
    with pytest.raises(ValueError, match="must stay below 1"):
        regimes.crash_boost(t, 0, 2.0)
