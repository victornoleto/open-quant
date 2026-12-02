"""Closed-form calculators: unit checks of each rule."""

import math

import pytest

from oq_tools.calculators import bond_etf, calculators, fund_portfolio as fp, investment_fee
from oq_tools.retirement import retirement_savings

RTOL, ATOL = 1e-12, 1e-12




# --- Investment Fee ---


def test_investment_fee_unit():
    # Without a return (n == 1) the lost growth is 0; flat fee capped at the balance; bisection with no reachable target.
    shared = {"initial": 0, "monthly": 0, "years": 1, "annualReturn": 0}
    rows = investment_fee.simulate(shared, {"expense": 0, "advisory": 0, "flat": 1200})
    assert rows[-1]["lostGrowth"] == 0 and rows[-1]["balance"] == 0 and rows[-1]["flatFees"] == 0
    assert investment_fee.required_return({**shared, "initial": 1}, {"expense": 0, "advisory": 0, "flat": 0}, 1e300) \
        is not None
    assert investment_fee.required_return({**shared, "initial": 0}, {"expense": 0, "advisory": 0, "flat": 0}, 1.0) is None
    assert investment_fee.parse_state({"shared": {"initial": 1, "monthly": 1, "years": 2.5, "annualReturn": 1}}) is None
    s = investment_fee.default_state()
    assert investment_fee.parse_state({**s, "a": {**s["a"], "name": " "}})["a"]["name"] == "Scenario A"


# --- Retirement ---


def test_retirement_savings_unit():
    plan = retirement_savings.default_plan()
    assert retirement_savings.validate(plan)["error"] == ""
    assert retirement_savings.validate({**plan, "currentAge": 120})["error"] == "Current age must be between 0 and 100."
    assert retirement_savings.validate({**plan, "goal": 0})["error"] == "Enter a savings target greater than zero."
    assert retirement_savings.validate({**plan, "cadence": "daily"})["error"] == "Choose a valid cadence."
    assert retirement_savings.validate({**plan, "inflation": -100})["error"] == "Annual rates must be greater than −100%."
    assert retirement_savings.validate({**plan, "contribution": None})["error"] == "Enter a contribution amount."
    assert retirement_savings.validate({**plan, "goal": 1e300, "annualReturn": 50})["error"].startswith("These assumptions")
    assert retirement_savings.format_age(63.8254) == "63 yr 10 mo" and retirement_savings.format_age(40) == "40"
    # A target already met at the start and one that is never met.
    assert retirement_savings.model({**plan, "goal": 1000})[1]() == plan["currentAge"]
    assert retirement_savings.model({**plan, "goal": 1e12, "annualReturn": 0, "inflation": 0})[1]() is None


# --- Two-Fund ---


# --- Three-Fund ---


# --- mulberry32, validation and statistics (units) ---

def _mulberry32_js(seed: int):
    """Same function, with the JS int32 semantics (`Math.imul`, `^`, `>>>`) written out literally."""
    def i32(x):
        x &= 0xFFFFFFFF
        return x - (1 << 32) if x & 0x80000000 else x

    def imul(a, b):
        return i32(a * b)

    n = seed & 0xFFFFFFFF

    def r():
        nonlocal n
        n = (n + 1831565813) & 0xFFFFFFFF
        e = imul(n ^ (n >> 15), 1 | n)
        e = i32(e ^ i32(e + imul(e ^ ((e & 0xFFFFFFFF) >> 7), 61 | e)))
        return ((((e ^ ((e & 0xFFFFFFFF) >> 14)) & 0xFFFFFFFF)) + 0.5) / 4294967296
    return r


@pytest.mark.parametrize("seed", [0, 1, 9141, 12345, 2 ** 32 - 1])
def test_mulberry32(seed):
    a, b = fp.mulberry32(seed), _mulberry32_js(seed)
    xs = [a() for _ in range(50)]
    assert xs == [b() for _ in range(50)]
    assert all(0 < x < 1 for x in xs)


def test_field_seed_is_imul_xor():
    # seed ^ Math.imul(t + 1, 2654435761), seen as uint32.
    assert fp.field_seed(9141, 0) == (9141 ^ (2654435761 & 0xFFFFFFFF))
    assert fp.field_seed(2 ** 32 - 1, 7) == (0xFFFFFFFF ^ ((8 * 2654435761) & 0xFFFFFFFF))


def test_fund_portfolio_validation():
    two = fp.two_default_plan()
    assert fp.validate_two(two)["error"] == ""
    assert fp.validate_two({**two, "cashRate": 60})["error"] == "T-bill rate must be between -20 and 50."
    assert fp.validate_two({**two, "correlation": None})["error"] == "Enter correlation."
    assert fp.validate_two({**two, "fundA": {"name": "x", "cagr": 1, "riskPremium": 1, "volatility": 1}})["error"] \
        == "Choose either CAGR or risk premium for x."
    assert fp.validate_two({**two, "portfolios": [two["portfolios"][0]]})["error"] == "Define both comparison portfolios."
    three = fp.three_default_plan()
    assert fp.validate_three(three)["error"] == ""
    bad = fp.validate_three({**three, "correlation": 0.9, "correlationAC": 0.9, "correlationBC": -0.5})
    assert bad["error"].startswith("Given the other correlations, set the Bonds & Gold correlation between")
    assert fp.validate_three({**three, "portfolios": [{**three["portfolios"][0], "mode": "x"}, three["portfolios"][1]]}
                             )["error"] == "Choose allocations or exposures for each portfolio."
    s = fp.default_uncertainty_two(two)
    assert fp.check_settings(s) == ""
    assert fp.check_settings({**s, "seed": -1}) == "Check the uncertainty settings."
    assert fp.check_settings({**s, "fields": {**s["fields"], "aVol": {"shape": "uniform", "low": 5, "high": 4}}}) \
        == "Asset A volatility needs a low value below its high value."
    with pytest.raises(ValueError, match="Choose 1–50,000 scenarios."):
        fp.uncertainty_two(two, s, 0)


def test_stats_percentiles_and_bins():
    st = fp.stats([[1.0, 2.0, 3.0, 4.0]], "nominal")["series"][0]
    assert st["count"] == 4 and st["average"] == 2.5 and st["percentiles"][4] == 2.5
    assert math.isclose(st["standardDeviation"], math.sqrt(1.25)) and st["shareAboveThreshold"] == 1.0
    assert sum(st["bins"]) + st["below"] + st["above"] == 4
    assert fp.stats([[]], "sharpe")["series"][0]["average"] is None


# --- Bond ETF ---


def test_bond_etf_unit():
    d = bond_etf.default_draft()
    assert bond_etf.run({**d, "years": 0}) is None
    assert bond_etf.resolve({**d, "years": 2.5})["errors"] == ["Enter a whole investment horizon from 1 to 50 years."]
    assert bond_etf.resolve({**d, "startMax": 0.5})["errors"] == [
        "Starting yields must be between 0% and 20%, with a span of at least 1 percentage point."]
    with pytest.raises(ValueError, match="Starting yield must be between 0 and 20."):
        bond_etf.linear_cagr(bond_etf.resolve(d)["assumptions"], 25, 4)
    # Without a yield change the paths coincide; the exact end 8 of the grid is included.
    s = bond_etf.scenario(bond_etf.resolve(d)["assumptions"], 4, 4, 1)
    assert s["base"] == s["paths"][1]["cagr"] == s["paths"][2]["cagr"]
    assert bond_etf.axis(0, 8)[16] == 8 and len(bond_etf.axis(0, 8)) == 17
    assert bond_etf.preset("custom-zero")["maturity"] == 25 and bond_etf.preset("ZROZ")["mode"] == "zero"
    # A sine that leaves [0, 20] is discarded (cagr None) and stays out of lower/upper.
    big = bond_etf.scenario(bond_etf.resolve(d)["assumptions"], 0, 1, 5)
    assert big["paths"][-1]["cagr"] is None and big["lower"] <= big["base"] <= big["upper"]


# --- /calculators ---


def test_calculators_unit():
    # No clock: the expiry (16:00 New York, fixed -05:00 offset) uses the explicit `now_ms`.
    p = {"callOptionExpiry": "2027-01-15"}
    a = calculators.run("calculator-call-option-leverage", p, 1_780_315_200_000)
    b = calculators.run("calculator-call-option-leverage", p, 1_780_315_200_000 + 86_400_000)
    assert a["callUnderlyingReturnWorthless"] != b["callUnderlyingReturnWorthless"]
    assert calculators.ms_to_expiry("2027-13-40", 0) is None and calculators.ms_to_expiry("", 0) is None
    assert calculators.ms_to_expiry("1970-01-01", 0) == 21 * 3600 * 1000
    # Division by zero and out-of-domain powers give Infinity/NaN in JS, not an exception.
    assert calculators.run("calculator-cagr", {"marginCurrent": 0})["cagrResult"] == math.inf
    assert math.isnan(calculators.js_pow(-8, 1 / 3)) and calculators.js_pow(0, -1) == math.inf
    # Null field → null result; n ≤ 0 → null.
    assert calculators.run("calculator-cagr", {"nYears": None})["cagrResult"] is None
    assert calculators.run("calculator-bond-cagr", {"bondNYears": 0})["bondCagrResult"] is None
    assert calculators.run("calculator-optimal-leverage", {"underlyingEtfVolatility": 0})["optLeverage"] is None
    assert calculators.run("calculator-letf-cagr", {"letfBorrowSpread": None})["letfCagrResult"] is None
    with pytest.raises(ValueError, match="Calculator params must be an object"):
        calculators.validate("calculator-cagr", [])
    with pytest.raises(ValueError, match="FundamentalValue must be a string"):
        calculators.validate("calculator-cagr", {"FundamentalValue": 1})
    with pytest.raises(ValueError, match="Invalid GrowthValue"):
        calculators.validate("calculator-cagr", {"GrowthValue": "x"})
    with pytest.raises(ValueError, match="nYears must be a finite number or null"):
        calculators.validate("calculator-cagr", {"nYears": "10"})
