"""Dividend Portfolio Analyzer: the matched-distribution path and its refusals."""


import numpy as np
import pandas as pd
import pytest

from open_quant_tools import store
from open_quant_tools.features.dividend_analyzer import _run_match

pytestmark = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (docs/data.md)")



def test_match_depletes_and_marks_unfunded():
    idx = pd.bdate_range("2020-01-01", periods=5)
    px = pd.DataFrame({"X": [100.0, 100.0, 100.0, 100.0, 100.0]}, index=idx)
    port = {"allocation": {"X": 100}, "rebalance_freq": "None"}
    values, paid = _run_match(px, port, np.array([0, 40.0, 40.0, 40.0, 40.0]), 100.0)
    assert values == pytest.approx([100.0, 60.0, 20.0, 0.0, 0.0])
    assert paid == pytest.approx([0, 40.0, 40.0, 20.0, 0.0])  # the 3rd withdrawal pays only the balance; the rest is unfunded


