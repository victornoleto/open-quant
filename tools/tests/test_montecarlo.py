
import numpy as np

from oq_tools.retirement import montecarlo as mc


def test_without_replacement_never_repeats_history():
    body = {"simulations": 30, "min_block_length_years": 1.0, "max_block_length_years": 3.0,
            "block_sampling_method": "WITHOUT_REPLACEMENT"}
    idx = mc.draw(np.random.default_rng(1), 9000, 20 * 252, body)
    assert all(len(np.unique(row)) == len(row) for row in idx)


# --- rules the stored scenarios do not pin down (each kills mutants that survived the stored cases) -----------------

import pytest  # noqa: E402

import snapshot  # noqa: E402
from oq_data import store  # noqa: E402


class _ScriptedRng:
    """Block lengths come back as the minimum; starts follow `starts`, then repeat the lowest allowed value. Records
    every (low, high) asked for a start."""

    def __init__(self, length: int, starts=()):
        self.length, self.starts, self.asked = length, list(starts), []

    def integers(self, low, high=None):
        low, high = (0, low) if high is None else (low, high)
        if (low, high) == (self.length, self.length + 1):
            return self.length
        self.asked.append((low, high))
        assert len(self.asked) < 5000, "start redrawn without end"
        return self.starts.pop(0) if self.starts else low


def _blocks(length: int, sims: int = 1) -> dict:
    years = length / 252
    return {"simulations": sims, "min_block_length_years": years, "max_block_length_years": years,
            "block_sampling_method": "WITHOUT_REPLACEMENT"}


def test_without_replacement_accepts_adjacent_blocks():
    rng = _ScriptedRng(3, starts=[0, 3, 3, 0])  # block [0, 3) then [3, 6), and the other way round
    np.testing.assert_array_equal(mc.draw(rng, 10, 6, _blocks(3, sims=2)), [[0, 1, 2, 3, 4, 5], [3, 4, 5, 0, 1, 2]])
    assert len(rng.asked) == 4  # no redraw


def test_without_replacement_gives_up_after_1000_redraws_over_every_start():
    rng = _ScriptedRng(3)  # the whole sample is one block: the second block always overlaps the first
    np.testing.assert_array_equal(mc.draw(rng, 3, 6, _blocks(3)), [[0, 1, 2, 0, 1, 2]])
    assert rng.asked == [(0, 1)] * 1002  # two blocks + 1000 redraws, each over all feasible starts


def test_depleted_wealth_stays_at_zero_and_pays_nothing():
    paid = np.zeros((1, 4))
    v = mc.values(np.zeros((1, 4, 1)), np.array([1.0]), None, 100, np.full((1, 4), -60.0), paid=paid)
    np.testing.assert_array_equal(v, [[100, 40, 0, 0, 0]])
    np.testing.assert_array_equal(paid, [[-60, -40, 0, 0]])


def test_flow_on_wealth_of_one_unit_keeps_the_holdings():
    v = mc.values(np.zeros((1, 2, 1)), np.array([1.0]), None, 1, np.array([[1.0, 0.0]]))
    np.testing.assert_array_equal(v, [[1, 2, 2]])


def test_no_cashflow_mode_means_no_schedule():
    assert mc.schedule({}, np.ones((1, 3))) == (None, None)


def test_success_thresholds():
    v = np.full((2, 22), 100.0)
    v[0, 21] = 0.5  # alive below the start; the other path ends exactly at the start
    groups = {s["key"]: s["path_series"]["values"] for g in mc._success(v, v, 100) for s in g["series"]}
    assert groups == {"survival": [100.0], "preservation_nominal": [50.0], "preservation_real": [50.0],
                      "profit_nominal": [0.0], "profit_real": [0.0]}


def test_first_shortfall_day_and_fully_funded_share():
    paid, scheduled = np.zeros((2, 252)), np.zeros((2, 252))
    scheduled[:, 20], paid[0, 20] = 0.5, -0.5  # both owe 0.5 on day 21: the first pays it, the second pays nothing
    r = mc.withdrawal_report({"start_val": 100, "cashflow_mode": "WITHDRAW_PERCENT_OF_PORTFOLIO"}, paid,
                             np.ones((2, 253)), scheduled, np.inf)
    assert [p["first_shortfall_day"] for p in r["per_scenario"]] == [None, 21]
    assert r["summary"]["fully_funded_pct"] == 50 and r["summary"]["scheduled_payment_count"] == 1


def test_policy_report_reads_the_annualized_level_and_the_level3_diagnostics():
    out = np.zeros((3, 252))
    cols = np.arange(20, 252, 21)  # 12 monthly payments
    out[0, cols[:6]], out[0, cols[6:]], out[2, cols[0]] = 1, 2, 0.5
    policy = {"level3": True, "reserve_paid": np.array([9, 0, 0.25]), "reserve_exhausted": np.array([True, False, False]),
              "forced_growth_sales": np.array([True, True, True]), "cuts": np.zeros(3), "increases": np.zeros(3),
              "first_cut_limit_day": np.array([1, -1, 5])}
    r = mc.withdrawal_report({"start_val": 100, "cashflow_mode": "WITHDRAW_LEVEL3", "cashflow_freq": "Monthly"}, -out,
                             np.ones((3, 253)), np.zeros((3, 252)), np.inf, policy)
    assert r["per_scenario"][0]["lowest_annual_rate_pct"] == 12  # lowest payment × 12, not the year's sum (18)
    assert [p["first_cut_limit_day"] for p in r["per_scenario"]] == [1, None, 5]
    assert r["summary"]["level3_diagnostics"] == {"reserve_exhausted_pct": pytest.approx(100 / 3),
                                                  "forced_growth_sales_pct": 100, "median_reserve_funding_pct": 50}


def test_two_portfolios_with_withdrawals_report_both():
    rng = np.random.default_rng(0)
    data = {"R": rng.normal(0.0003, 0.01, (300, 2)), "rf": np.zeros(300), "infl": np.zeros(300),
            "tickers": ["A", "B"], "ws": [np.array([1.0, 0.0]), np.array([0.0, 1.0])]}
    body = {"start_val": 10, "portfolio": {"allocation": {"A": 100}}, "portfolio_2": {"allocation": {"B": 100}},
            "cashflow_mode": "WITHDRAW_PERCENT_OF_PORTFOLIO", "cashflow_freq": "Monthly", "cashflow_percent": 1}
    idx = np.array([np.arange(s, s + 252) for s in range(0, 40, 4)])
    out = mc.evaluate(body, data, idx)
    alone = mc.evaluate({**body, "portfolio": body["portfolio_2"], "portfolio_2": None},
                        {**data, "ws": data["ws"][1:]}, idx)
    assert out["portfolio_2_withdrawals"] == alone["withdrawals"]
    assert out["withdrawals"]["fully_funded_pct"] == 100  # payments of 0.1 are not shortfalls
    assert all(row["portfolio_2_withdrawals"] is not None for row in out["scenarios"]["rows"])
    assert list(out["distributions"]) == [f"{p}{k}" for k in ("metrics", "real_metrics")
                                          for p in ("", "portfolio_2_", "difference_", "ratio_")]


@pytest.mark.skipif(not store.DB.exists(), reason="market database not found (data/README.md)")
def test_sample_starts_at_start_date_and_takes_a_single_ticker():
    body = {**snapshot.request("montecarlo/one_block_20y"), "portfolio_2": None}
    late = mc.sample({**body, "start_date": "2000-01-01"})
    assert late["index"][1] >= np.datetime64("2000-01-01") > mc.sample(body)["index"][1]  # [0]: the base session
    one = mc.sample({**body, "portfolio": {**body["portfolio"], "allocation": {"SPYSIM": 100}}})
    assert one["tickers"] == ["SPYSIM"] and one["R"].shape[1] == 1
