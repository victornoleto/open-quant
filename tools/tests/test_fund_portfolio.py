"""Two/Three-Fund calculators: validation messages, uncertainty defaults and scenario filters not reached by the
parity cases in test_calculators.py."""

import math

import pytest

from open_quant_tools.features import fund_portfolio as fp

TWO, THREE = fp.two_default_plan(), fp.three_default_plan()
EXPOSURES_2 = {"mode": "exposures", "exposureA": 120, "exposureB": 60, "expense": 0}
EXPOSURES_3 = {"mode": "exposures", "exposureA": 100, "exposureB": 50, "exposureC": 25, "expense": 0}


def _two(**change) -> str:
    return fp.validate_two({**TWO, **change})["error"]


def _three(**change) -> str:
    return fp.validate_three({**THREE, **change})["error"]


def test_basis_cagr_edges():
    assert fp.basis_cagr({"riskPremium": None}, 3) is None and fp.basis_cagr({"riskPremium": 2}, None) is None
    assert fp.basis_cagr({"riskPremium": -102}, 3) == -99 and fp.basis_cagr({"riskPremium": 97}, 3) == 100
    assert fp.basis_cagr({"cagr": 7}, 3) == 7 and fp.basis_cagr({"riskPremium": 2}, 3) == 5


def test_correlation_helpers():
    assert not fp.corr_valid(1.5, 0, 0)
    assert fp.corr_message(1, 1, "B–C") == "Given the other correlations, set the B–C correlation to 1."
    # zero exposure to A: variance of the B/C pair alone
    assert fp.three_variance(0, 0.2, 0.1, 0.3, 0.4, 0.5) == pytest.approx((0.2 - 0.1) ** 2 + 2 * 0.2 * 0.1 * 1.5)


def test_number_parsing():
    assert fp._to_num(None) is None and fp._to_num("  ") is None and fp._to_num("x") is None
    assert fp._to_num("inf") is None and fp._to_num("2.5") == 2.5
    with pytest.raises(ValueError, match="Enter leverage."):
        fp._bounded(True, 0, 10, "Leverage")


def test_two_fund_messages():
    assert fp.validate_two(None)["error"] == "Enter the portfolio assumptions."
    assert _two(fundA={"name": " ", "cagr": 1, "volatility": 1}) == "Give each asset a name of 1–50 characters."
    assert _two(fundA={"name": "x", "cagr": 101, "volatility": 1}) == "x CAGR must be between -99 and 100."
    assert _two(fundA={"name": "x", "cagr": 5, "volatility": 10}) == ""
    assert _two(portfolios=[{"mode": "x"}, TWO["portfolios"][1]]) == "Choose allocations or exposures for each portfolio."
    assert _two(portfolios=[{**EXPOSURES_2, "exposureA": 900, "exposureB": 200}, TWO["portfolios"][1]]) \
        == "Combined fund exposure cannot exceed 1,000%."
    plan = fp.validate_two({**TWO, "portfolios": [{**EXPOSURES_2, "allocation": 70}, {**EXPOSURES_2, "allocation": True}]})
    first, second = plan["plan"]["portfolios"]
    assert first["leverage"] == pytest.approx(1.8) and first["allocation"] == pytest.approx(120 / 180 * 100)
    assert second["exposureB"] == 60
    zero = fp.validate_two({**TWO, "portfolios": [{**EXPOSURES_2, "exposureA": 0, "exposureB": 0, "allocation": 70},
                                                 TWO["portfolios"][1]]})["plan"]["portfolios"][0]
    assert zero["allocation"] == 70 and zero["leverage"] == 0  # no exposure: the stored allocation is kept


def test_three_fund_messages():
    assert fp.validate_three(None)["error"] == "Enter the portfolio assumptions."
    assert _three(portfolios=[]) == "Define both comparison portfolios."
    alloc = {"mode": "allocations", "allocationA": 70, "allocationB": 40, "leverage": 1, "expense": 0}
    assert _three(portfolios=[alloc, THREE["portfolios"][1]]) == "Combined A and B allocation cannot exceed 100%."
    assert _three(portfolios=[{**EXPOSURES_3, "exposureA": 900, "exposureB": 200}, THREE["portfolios"][1]]) \
        == "Combined fund exposure cannot exceed 1,000%."
    none = {**EXPOSURES_3, "exposureA": 0, "exposureB": 0, "exposureC": 0}
    assert _three(portfolios=[{**none, "allocationA": 70, "allocationB": 40}, THREE["portfolios"][1]]) \
        == "Combined A and B allocation cannot exceed 100%."
    assert _three(portfolios=[none, THREE["portfolios"][1]]) == ""  # defaults 45/40 when nothing is exposed
    plan = fp.validate_three({**THREE, "portfolios": [EXPOSURES_3, THREE["portfolios"][1]]})["plan"]
    assert plan["portfolios"][0]["exposureC"] == 25 and plan["portfolios"][0]["mode"] == "exposures"


def test_default_fields_by_shape():
    assert fp.default_field("aVol", "fixed", 18) == {"shape": "fixed", "value": 18}
    normal = fp.default_field("aVol", "normal", 18)
    assert normal["mean"] == 18 and normal["sd"] == fp.HALF_WIDTH["aVol"] / 2
    assert fp.field_bounds("aReturn", "riskPremium") == (-149, 120) and fp.field_bounds("spread") == (0, 50)


def test_three_fund_uncertainty_defaults_follow_the_plan_and_the_settings():
    s = fp.default_uncertainty_three(THREE)
    assert s["cBasis"] == "riskPremium" and s["fields"]["cReturn"]["mode"] == 2 and fp.check_settings_three(s) == ""
    cagr = fp.default_uncertainty_three({**THREE, "fundC": {"name": "Gold", "cagr": 5, "volatility": 19}})
    assert cagr["cBasis"] == "cagr" and cagr["fields"]["cReturn"]["mode"] == 5
    kept = fp.default_uncertainty_three(THREE, {**s, "fields": {k: {**v, "shape": "fixed"} for k, v in s["fields"].items()}})
    assert all(v["shape"] == "fixed" for v in kept["fields"].values())


def test_field_messages():
    s = fp.default_uncertainty_two(TWO)
    with_field = lambda name, value: fp.check_settings({**s, "fields": {**s["fields"], name: value}})
    assert with_field("aVol", {"shape": "x"}) == "Choose a distribution for Asset A volatility."
    assert with_field("aVol", {"shape": "fixed", "value": None}) == "Enter value for Asset A volatility."
    assert with_field("aVol", {"shape": "normal", "mean": 10, "sd": 0}) \
        == "Asset A volatility standard deviation must be positive and at most 150."
    assert with_field("aVol", {"shape": "fixed", "value": 200}) == "Asset A volatility must be between 0 and 150."
    assert with_field("aVol", {"shape": "triangular", "low": 5, "mode": 20, "high": 10}) \
        == "Asset A volatility mode must lie between low and high."


def test_three_fund_settings_messages():
    s = fp.default_uncertainty_three(THREE)
    assert fp.check_settings_three({**s, "seed": -1}) == "Check the uncertainty settings."
    assert fp.check_settings_three({**s, "cBasis": "x"}) == "Choose a return basis for asset C."
    assert fp.check_settings_three({**s, "fields": {**s["fields"], "cVol": {"shape": "x"}}}) \
        == "Choose a distribution for Asset C volatility."
    fixed = lambda v: {"shape": "fixed", "value": v}
    bad = {**s, "fields": {**s["fields"], "correlation": fixed(0.9), "correlationAC": fixed(0.9), "correlationBC": fixed(-0.5)}}
    assert fp.check_settings_three(bad).startswith("Given the other correlations, set the B–C correlation between")
    with pytest.raises(ValueError, match="Choose a return basis"):
        fp.uncertainty_three(THREE, {**s, "cBasis": "x"}, 10)
    with pytest.raises(ValueError, match="Check the uncertainty settings."):
        fp.uncertainty_two(TWO, {**fp.default_uncertainty_two(TWO), "seed": -1}, 10)


def _fixed(settings: dict, **values) -> dict:
    return {**settings, "fields": {**settings["fields"], **{k: {"shape": "fixed", "value": v} for k, v in values.items()}}}


def test_scenarios_outside_the_bounds_are_dropped():
    s = fp.default_uncertainty_two(TWO)
    ok = fp.uncertainty_two(TWO, s, 50)
    assert ok["attempted"] == 50 and 0 < ok["valid"] <= 50 and "invalidCorrelations" not in ok
    # a draw outside the field bounds, an inflation (cash + spread) outside its range, a CAGR beyond 100%
    normal_wide = {**s, "fields": {**s["fields"], "aVol": {"shape": "normal", "mean": 149, "sd": 100}}}
    assert fp.uncertainty_two(TWO, normal_wide, 200)["valid"] < 200
    assert fp.uncertainty_two(TWO, _fixed(s, cashRate=50, inflation=10), 5)["valid"] == 0
    assert fp.uncertainty_two(TWO, _fixed(s, cashRate=50, inflation=-30, aReturn=110), 5)["valid"] == 0


def test_three_fund_scenarios_count_invalid_correlations():
    s = fp.default_uncertainty_three(THREE)
    ok = fp.uncertainty_three(THREE, s, 50)
    assert ok["valid"] + ok["invalidCorrelations"] <= 50 and ok["valid"] > 0
    wide = {**s, "fields": {**s["fields"], **{k: {"shape": "uniform", "low": -1, "high": 1}
                                              for k in ("correlation", "correlationAC", "correlationBC")}}}
    assert fp.uncertainty_three(THREE, wide, 300)["invalidCorrelations"] > 0
    assert fp.uncertainty_three(THREE, _fixed(s, cashRate=50, inflation=-30, cReturn=110), 5)["valid"] == 0
    assert math.isfinite(ok["distributions"]["gap"]["series"][0]["average"])


def test_grid_skips_a_tick_that_rounds_onto_the_lower_edge():
    # floor(0.3 / 0.1) is 2 in floating point, so the first candidate tick is the edge itself
    assert fp._grid(0.3, 0.6, 0.1) == [0.3, 0.4, 0.5, 0.6]
