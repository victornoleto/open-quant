"""Backtest Optimizer: constraint projection, direct weights and refusals."""


import numpy as np
import pytest

from open_quant_tools.features import backtest_optimizer as bo


def test_projection_with_caps_below_one_stays_feasible():
    """Vertex with a 60% ceiling (max_weights): a 1-asset support does not add up to 1, so the projection adds the
    next largest. It used to return [1, 0, 0], outside the limit."""
    body = {"max_weights": [60.0, None, None]}
    sp = bo.Space(body, 3)
    for x in (np.array([1.0, 0, 0]), np.array([0.9, 0.1, 0.0]), np.ones(3)):
        assert sp.feasible(sp.project(x)[None])[0]
    assert sp.project(np.array([1.0, 0, 0]))[0] == pytest.approx(0.6)


