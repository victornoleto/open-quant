"""Leveraged ETF Slippage: the fits and their two modes."""

import math

import numpy as np
import pytest

from open_quant_tools import store
from open_quant_tools.features import letf_slippage as ls

pytestmark = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (docs/data.md)")



def test_ols_matches_polyfit():
    rng = np.random.default_rng(1)
    x = rng.normal(size=400)
    y = 2.5 * x + 0.3 + rng.normal(scale=0.1, size=400)
    o = ls.ols(x, y)
    assert (o["slope"], o["intercept_daily"]) == pytest.approx(tuple(np.polyfit(x, y, 1)))
    assert o["rmse"] == pytest.approx(math.sqrt((o["res"] ** 2).sum() / 398))


def test_fmt_like_the_site():
    assert [ls.fmt(v) for v in (3, 0.5, 1.10, -0.5, 0, 2.9589110047)] == ["3", "0.5", "1.1", "-0.5", "0", "2.958911"]
    assert ls.fmt(2.95891, 3) == "2.959"
    assert ls.synthetic_ticker("QQQ", -2, 0.5, 1.1, "EFFRX", 0.9, 0) == "QQQ?L=-2&SP=-0.5&SW=1.1&FR=EFFRX&E=0.9"


