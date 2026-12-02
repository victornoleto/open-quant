"""Leveraged ETF Analysis: the deterministic rules, and shape and determinism of the shuffled DCA."""

import math

import numpy as np
import pytest

from open_quant_tools import store
from open_quant_tools.features import letf_analysis as la

pytestmark = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (docs/data.md)")



def test_vol_decay_paths_rules():
    """Low vol = geometric mean per block of 63 sessions; zero vol = geometric mean of the window; both keep the
    final value."""
    r = np.random.default_rng(0).normal(0.0006, 0.01, 200)
    for path in (la.low_vol(r), la.zero_vol(r)):
        assert math.isclose(np.prod(1 + path), np.prod(1 + r), rel_tol=1e-9)
    assert len(set(np.round(la.low_vol(r)[:63], 12))) == 1 and len(set(np.round(la.zero_vol(r), 12))) == 1
    assert la.low_vol(r)[63] != la.low_vol(r)[62]


