"""Client-side calculators: JS arithmetic edges, empty inputs and the validation messages the pages show."""

import math

import pytest

from oq_tools.calculators import bond_etf, calculators as calc, investment_fee as fee, tvm
from oq_tools.retirement import retirement_savings as rs


# --- calculators ---

def test_js_arithmetic_never_raises():
    assert math.isnan(calc.js_div(0, 0)) and math.isnan(calc.js_div(math.nan, 0))
    assert calc.js_div(1, 0) == math.inf and calc.js_div(-1, 0) == -math.inf
    assert calc.js_pow(10.0, 400) == math.inf and calc.js_pow(0.0, -1) == math.inf and math.isnan(calc.js_pow(-8.0, 1 / 3))
    assert math.isnan(calc.js_log(-1)) and calc.js_log(0) == -math.inf
    assert calc._exp(1000) == math.inf and math.isnan(calc._sqrt(-1))


@pytest.mark.parametrize("calc_id,params,outputs", [
    ("calculator-bond-cagr", {"bondNYears": None}, ["bondCagrResult"]),
    ("calculator-optimal-leverage", {"tbillRate": None}, ["optLeverage"]),
    ("calculator-two-fund-portfolio", {"stockEtfCagr": None}, ["portfolioCagr", "portfolioVol"]),
    ("calculator-two-fund-portfolio", {"allocStock": None}, ["portfolioCagr", "portfolioVol"]),
    ("calculator-two-fund-portfolio", {"allowLeverage": True, "leverTbillRate": None}, ["portfolioCagr", "portfolioVol"]),
])
def test_empty_input_gives_empty_result(calc_id, params, outputs):
    out = calc.run(calc_id, params)
    assert all(out[k] is None for k in outputs)


def test_cagr_calculator_rejects_unknown_fundamental_basis():
    with pytest.raises(ValueError, match="Invalid FundamentalValue"):
        calc.validate("calculator-cagr", {"FundamentalValue": "x"})


# --- TVM surface ---

TVM = {"start": 10000.0, "end": 500000.0, "cagr": 0.08, "contribution": 500.0, "years": 25.0,
       "contribution_frequency": "MONTHLY", "contribution_timing": "END"}


@pytest.mark.parametrize("y_var,lo,hi", [("START", 0.0, 400000.0), ("CAGR", 0.0, 0.5), ("CONTRIBUTION", 0.0, 20000.0)])
def test_tvm_solved_variable_reproduces_the_end_value(y_var, lo, hi):
    """Any Y other than END is solved by bisection: plugging it back must give the requested end value."""
    body = {**TVM, "x_var": "YEARS", "y_var": y_var, "x_min": 10.0, "x_max": 12.0, "y_min": lo, "y_max": hi}
    points = tvm.run(body)["series"][0]["points"]
    assert len(points) == 25
    for years, y in points:
        values = {**{k: TVM[k] for k in ("start", "cagr", "contribution")}, "years": years, tvm.VARS[y_var]: y}
        assert tvm.future_value(**values, f=12, begin=False) == pytest.approx(TVM["end"], rel=1e-9)


def test_tvm_points_without_a_root_in_range_are_invalid_and_other_x_is_sampled_linearly():
    body = {**TVM, "x_var": "CAGR", "y_var": "START", "x_min": 0.01, "x_max": 0.2, "y_min": 0.0, "y_max": 100.0,
            "x_samples": 5}
    out = tvm.run(body)
    assert out["points_total"] == 5 and out["points_valid"] == 0 and out["points_invalid"] == 5
    begin = tvm.future_value(100, 0.0, 10, 2, 12, True)
    assert begin == 100 + 10 * 24  # zero rate: the annuity is the number of contributions


# --- retirement savings ---

def test_rate_and_amount_conversion_between_real_and_nominal():
    assert rs.convert_rate(rs.convert_rate(5, 3, "nominal"), 3, "real") == pytest.approx(5)
    assert rs.convert_rate(5, 3, "nominal") == pytest.approx((1.05 * 1.03 - 1) * 100)
    assert rs.convert_amount(100, 3, 10, "nominal") == pytest.approx(100 * 1.03 ** 10)
    assert rs.convert_amount(100, 3, 10, "real") == pytest.approx(100 / 1.03 ** 10)


def test_age_grid_edges():
    plan = rs.default_plan()
    assert rs.age_grid({**plan, "retirementAge": plan["currentAge"]}, 1) == [plan["currentAge"]]
    monthly = rs.age_grid({**plan, "currentAge": 54, "coastAge": 54.75, "retirementAge": 56}, 12)
    assert monthly == sorted(monthly) and 54.75 in monthly and len(monthly) == 25  # already on the grid: not added
    off_grid = rs.age_grid({**plan, "currentAge": 54, "coastAge": 54.8, "retirementAge": 56}, 12)
    assert off_grid == sorted(off_grid) and 54.8 in off_grid and len(off_grid) == 26


def test_axis_skips_subdivisions_that_round_onto_a_tick():
    a = rs.axis(65, 1, 35, 100, 8)
    assert a["values"] == sorted(set(a["values"])) and a["values"][a["selected"]] == 65
    tight = rs.axis(1.0, 5e-10, 0, 2, 8)  # ticks 1e-10 apart: every subdivision rounds (10 places) onto a tick
    assert len(tight["values"]) == 11 and tight["ticks"] == list(range(11))


def test_retirement_messages():
    plan = rs.default_plan()
    error = lambda **change: rs.validate({**plan, **change})["error"]
    assert rs.validate(None)["error"] == "Enter your retirement assumptions."
    assert error(retirementAge=20) == "Retirement age must be between your current age and 100."
    assert error(coastAge=10) == "Coasting age must be between your current age and 100."
    assert error(initial=-1) == "Starting savings and contributions must be zero or more."
    assert error(goal=" ").startswith("Enter ") and error(goal="x").startswith("Enter ") and error(goal=True).startswith("Enter ")
    assert error(goal="1e400").startswith("Enter ")
    assert rs.validate({**plan, "goal": "2000000"})["plan"]["goal"] == 2000000
    # fields the chosen mode does not use fall back to their defaults
    kept = rs.validate({**plan, "stop": "retirement", "coastAge": None, "increase": None})["plan"]
    assert kept["coastAge"] == plan["coastAge"] and kept["increase"] == plan["increase"]


# --- bond ETF ---

ASSUMPTIONS = {"years": 5, "maturity": 20, "expense": 0.1, "mode": "coupon"}


def test_bond_etf_input_errors():
    with pytest.raises(ValueError, match="whole year"):
        bond_etf.linear_cagr({**ASSUMPTIONS, "years": 2.5}, 4, 4)
    with pytest.raises(ValueError, match="Choose coupon or zero-coupon."):
        bond_etf.linear_cagr({**ASSUMPTIONS, "mode": "x"}, 4, 4)
    with pytest.raises(ValueError, match="Starting yield must be between 0 and 20."):
        bond_etf.linear_cagr(ASSUMPTIONS, 25, 4)
    with pytest.raises(ValueError, match="Excursion must be"):
        bond_etf.scenario(ASSUMPTIONS, 4, 4, -1)


def test_bond_etf_excursion_that_would_leave_the_yield_range_has_no_cagr():
    paths = {p["path"]: p["cagr"] for p in bond_etf.scenario(ASSUMPTIONS, 0, 0, 1)["paths"]}
    assert paths["fall"] is None and paths["rise"] is not None  # yields cannot go below 0
    assert not bond_etf._feasible(20, 20, 1) and bond_etf._feasible(4, 6, 0.1)
    flat = bond_etf.scenario(ASSUMPTIONS, 4, 5, 0)["paths"]
    assert flat[3]["cagr"] == flat[4]["cagr"] == flat[0]["cagr"]  # zero excursion: rise and fall are the linear path


def test_bond_etf_draft_parsing_and_messages():
    assert math.isnan(bond_etf._num(True)) and math.isnan(bond_etf._num("x")) and math.isnan(bond_etf._num(" "))
    assert math.isnan(bond_etf._num(None)) and bond_etf._num("4.5") == 4.5
    draft = bond_etf.default_draft()
    errors = lambda **change: bond_etf.resolve({**draft, **change})["errors"]
    assert errors(includeTemporary=True, excursionSize=-1) == ["Enter a nonnegative excursion size in percentage points."]
    assert errors(analysisMode="fixed-start", startingYield=9) == ["Enter a starting yield from 0% to 8%."]
    assert errors(years=2.5) == ["Enter a whole investment horizon from 1 to 50 years."]
    assert errors(maturity=0) == ["Enter an average maturity from 1 to 50 years."]
    assert errors(expense=2) == ["Enter an annual expense ratio from 0% to 1%."]
    assert errors(startMin=4, startMax=4.5) == \
        ["Starting yields must be between 0% and 20%, with a span of at least 1 percentage point."]
    # an invalid horizon in fixed-start mode falls back to 5 years; an invalid start in fixed-horizon mode to 4%
    assert bond_etf.resolve({**draft, "analysisMode": "fixed-start", "years": "x"})["assumptions"]["years"] == 5
    assert bond_etf.resolve({**draft, "startingYield": 9})["startingYield"] == 4


# --- investment fee ---

def test_fee_comparison_of_equal_scenarios_has_no_break_even():
    state = fee.default_state()
    same = fee.compare(state["shared"], state["a"], state["a"])["breakEven"]
    assert same == {"scenario": None, "requiredReturn": state["shared"]["annualReturn"], "extraReturn": 0}


def test_fee_state_parsing_rejects_what_the_page_rejects():
    state = fee.default_state()
    assert fee.parse_state(state) == state
    assert fee.parse_state(None) is None and fee.parse_state({"shared": 1}) is None
    with_shared = lambda **change: fee.parse_state({**state, "shared": {**state["shared"], **change}})
    assert with_shared(years=None) is None and with_shared(years=True) is None and with_shared(years="x") is None
    assert with_shared(years=2.5) is None and with_shared(years=101) is None and with_shared(years="10")["shared"]["years"] == 10
    with_a = lambda **change: fee.parse_state({**state, "a": {**state["a"], **change}})
    assert with_a(name=1) is None and with_a(name="x" * 51) is None and with_a(expense=None) is None
    assert with_a(flat="")["a"]["flat"] == 0 and with_a(name="  ")["a"]["name"] == "Scenario A"
