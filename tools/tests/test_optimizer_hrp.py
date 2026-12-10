"""Hierarchical risk parity: weights by hand on covariances where the tree is known."""

import numpy as np
import pytest

from oq_tools.optimization.optimizer import hrp


def test_two_assets_are_inverse_variance():
    w = hrp(np.diag([0.04, 0.01]))
    np.testing.assert_allclose(w, [0.2, 0.8])


def test_a_diagonal_covariance_is_inverse_variance():
    variances = np.array([0.04, 0.01, 0.09, 0.02, 0.05])
    w = hrp(np.diag(variances))
    np.testing.assert_allclose(w, (1 / variances) / (1 / variances).sum())


def test_a_correlated_pair_shares_one_branch():
    # A and B (rho 0.9) merge first; C joins last. C takes 1 - var_AB/(1 + var_AB) of the book against the pair's
    # inverse-variance variance 0.95, then A and B split the rest equally.
    S = np.array([[1, 0.9, 0], [0.9, 1, 0], [0, 0, 1.0]])
    w = hrp(S)
    np.testing.assert_allclose(w, [0.25641025641, 0.25641025641, 0.48717948718])


def test_weights_are_a_long_only_partition_in_the_input_order():
    rng = np.random.default_rng(3)
    x = rng.normal(size=(300, 6)) @ rng.normal(size=(6, 6))
    w = hrp(np.cov(x, rowvar=False))
    assert w.shape == (6,) and (w > 0).all() and w.sum() == pytest.approx(1.0)


def test_weights_follow_the_input_order():
    S = np.array([[1.0, 0, 0], [0, 1, 0.9], [0, 0.9, 1]])  # the independent asset listed first this time
    np.testing.assert_allclose(hrp(S), [0.48717948718, 0.25641025641, 0.25641025641])


def test_a_single_asset_takes_everything():
    np.testing.assert_allclose(hrp(np.array([[0.04]])), [1.0])


def test_hrp_validates():
    with pytest.raises(ValueError, match="square"):
        hrp(np.ones((2, 3)))
    with pytest.raises(ValueError, match="positive"):
        hrp(np.diag([0.04, 0.0]))
    with pytest.raises(ValueError, match="finite"):
        hrp(np.array([[0.04, np.nan], [np.nan, 0.01]]))
