"""9Sig Backtester: review calendar, purchase limits and defaults."""


import pytest

from open_quant_tools import store
from open_quant_tools.features import nine_sig as ns


pytestmark = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (docs/data.md)")



def test_reviews_include_the_last_day_only_when_it_closes_the_period():
    import pandas as pd

    full = pd.bdate_range("2020-01-01", "2020-12-31")
    cut = full[full <= "2020-06-30"]  # Jun 30 is the last session of the quarter
    assert ns.reviews_mask(cut, full, "Quarterly", 0)[-1]
    cut = full[full <= "2020-06-26"]  # Jun 26 does not close the quarter yet (Jun 29 and 30 exist)
    assert not ns.reviews_mask(cut, full, "Quarterly", 0)[-1]
    assert not ns.reviews_mask(cut, full, "Quarterly", 0)[0]  # the base day is never a review


def test_buy_limits_report_each_binding_limit():
    p = {"reserve_purchase_cap_pct": 90.0, "reserve_floor_pct": 20.0, "risky_max_pct": 70.0}
    # total 10,000, risk 3,000, reserve 7,000: cap 6,300, floor 20% → 5,000 left, maximum risk 70% → 4,000
    assert ns._buy_limits(p, 3500.0, 3000.0, 7000.0, 10000.0) == (3500.0, [])
    assert ns._buy_limits(p, 4500.0, 3000.0, 7000.0, 10000.0) == (4000.0, ["RISKY_MAX"])
    assert ns._buy_limits({**p, "risky_max_pct": 100.0}, 9000.0, 3000.0, 7000.0, 10000.0) == (
        5000.0, ["INSUFFICIENT_RESERVE", "PURCHASE_BUDGET", "RESERVE_FLOOR"])
    # with no floor or risk ceiling, only the purchase cap and the existing reserve limit it
    q = {"reserve_purchase_cap_pct": 50.0, "reserve_floor_pct": 0.0, "risky_max_pct": 100.0}
    assert ns._buy_limits(q, 5000.0, 3000.0, 7000.0, 10000.0) == (3500.0, ["PURCHASE_BUDGET"])


def test_defaults_fill_the_body_like_the_page():
    """The minimal request (only the strategy's `id`/`name`) resolves to the defaults."""
    out = ns.resolve_portfolio({"id": "x", "name": "9Sig"})
    assert (out["risky_asset"], out["reserve_asset"], out["target_growth_pct"], out["review_frequency"]) == (
        "TQQQSIM", "BNDSIM", 9.0, "Quarterly")
    assert out["recovery"]["skip_sells"] == 2 and out["spike"]["gain_pct"] == 100.0
