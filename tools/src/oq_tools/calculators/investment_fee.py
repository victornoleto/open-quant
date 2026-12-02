"""Investment Fee Calculator.

Simulates month by month a contribution (at month end, after growth and fees) with a fund fee, an
advisory fee (both % a year of the balance, 1/12 a month) and a flat fee (US$ a year in 12 instalments, capped at the month's balance).
Compares three scenarios (no fee, A, B) and finds the return the loser needs to tie with the winner.
`run(state)` takes `{shared, a, b}` and returns `{baseline, a, b, breakEven, heatmap}`.
"""

from __future__ import annotations

import math
import sys

from oq_tools.calculators.calculators import js_pow

SHARED = {"initial": 1e5, "monthly": 1e3, "years": 30, "annualReturn": 9}
LOW_COST = {"name": "Low-cost index fund", "expense": 0.05, "advisory": 0, "flat": 0}
FUND_PLUS_ADVISOR = {"name": "Fund plus advisor", "expense": 0.05, "advisory": 1, "flat": 0}
FEE_FREE = {"name": "Fee-free", "expense": 0, "advisory": 0, "flat": 0}

SHARED_FIELDS = (("initial", 0, 1e9), ("monthly", 0, 1e9), ("years", 1, 100), ("annualReturn", -100, 100))
SCENARIO_FIELDS = (("expense", 0, 100), ("advisory", 0, 100), ("flat", 0, 1e9))


def default_state() -> dict:  # h
    return {"shared": dict(SHARED), "a": dict(LOW_COST), "b": dict(FUND_PLUS_ADVISOR)}


def monthly_growth(annual_return: float) -> float:  # i
    return js_pow(1 + annual_return / 100, 1 / 12)


def _net(scenario: dict) -> float:  # a
    return 1 - (scenario["expense"] + scenario["advisory"]) / 1200


def _next_balance(after_fees: float, flat: float, monthly: float) -> float:  # o
    return max(0, after_fees - flat) + monthly


def simulate(shared: dict, scenario: dict) -> list[dict]:  # s
    """Yearly rows {year, balance, fees, lostGrowth, cost, fundFees, advisoryFees, flatFees}; row 0 is the start."""
    n = monthly_growth(shared["annualReturn"])
    r = _net(scenario)
    s = scenario["expense"] / 1200
    c = scenario["advisory"] / 1200
    flat = scenario["flat"] / 12
    u = shared["initial"]
    d = f = p = m = 0
    rows = [{"year": 0, "balance": u, "fees": 0, "lostGrowth": 0, "cost": 0, "fundFees": d, "advisoryFees": f,
             "flatFees": p}]
    for year in range(1, shared["years"] + 1):
        for _ in range(12):
            grown = u * n
            after = grown * r
            fund = grown * s
            adv = grown * c
            fixed = min(flat, after)
            d += fund
            f += adv
            p += fixed
            m = m * n + fund + adv + fixed
            u = _next_balance(after, flat, shared["monthly"])
        fees = d + f + p
        lost = 0 if n == 1 else m - fees
        rows.append({"year": year, "balance": u, "fees": fees, "lostGrowth": lost, "cost": m, "fundFees": d,
                     "advisoryFees": f, "flatFees": p})
    return rows


def required_return(shared: dict, scenario: dict, target: float) -> float | None:  # c
    """Lowest yearly return (bisection over floats) whose final scenario balance reaches `target`."""
    months = shared["years"] * 12
    r = _net(scenario)
    flat = scenario["flat"] / 12

    def reaches(rate: float) -> bool:
        g = monthly_growth(rate)
        bal = shared["initial"]
        for _ in range(months):
            bal = _next_balance(bal * g * r, flat, shared["monthly"])
        return bal >= target

    u = shared["annualReturn"]
    d = max(100, u + 1)
    while not reaches(d):
        if d == sys.float_info.max:
            return None
        u = d
        d = min(sys.float_info.max, d * d)
    f = u / 2 + d / 2
    while u < f < d:
        if reaches(f):
            d = f
        else:
            u = f
        f = u / 2 + d / 2
    return d


def compare(shared: dict, a: dict, b: dict) -> dict:  # l
    base, ra, rb = simulate(shared, FEE_FREE), simulate(shared, a), simulate(shared, b)
    la, lb = ra[-1]["balance"], rb[-1]["balance"]
    be = {"scenario": None, "requiredReturn": shared["annualReturn"], "extraReturn": 0}
    if la != lb:
        be["scenario"] = "a" if la < lb else "b"
        be["requiredReturn"] = required_return(shared, a if la < lb else b, max(la, lb))
        be["extraReturn"] = None if be["requiredReturn"] is None else be["requiredReturn"] - shared["annualReturn"]
    return {"baseline": base, "a": ra, "b": rb, "breakEven": be}


def heatmap(shared: dict) -> dict:  # feeSensitivity.n
    """Grid of 61 rows (expense 0 to 3% in steps of 0.05) × years, with the cumulative cost of each."""
    r = 5 if shared["years"] <= 40 else 10 if shared["years"] <= 80 else 20
    end = math.ceil(max(40, shared["years"]) / r) * r
    a = {**shared, "years": end}
    zero = {"name": "", "expense": 0, "advisory": 0, "flat": 0}
    base = simulate(a, zero)
    dollars = [[row["cost"] for row in (base if n == 0 else simulate(a, {**zero, "expense": n / 20}))]
               for n in range(61)]
    percent = [[(e / base[t]["balance"] * 100) if base[t]["balance"] > 0 else None for t, e in enumerate(row)]
               for row in dollars]
    return {"dollars": dollars, "percent": percent, "end": end, "ticks": [t * r for t in range(end // r + 1)]}


def run(state: dict) -> dict:
    return {**compare(state["shared"], state["a"], state["b"]), "heatmap": heatmap(state["shared"])}


def _coerce(field: tuple, value):  # x
    key, lo, hi = field
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return 0 if key == "flat" else None
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        n = float(value)
    except ValueError:
        return None
    if not math.isfinite(n) or not lo <= n <= hi or (key == "years" and not n.is_integer()):
        return None
    return int(n) if key == "years" else n


def parse_state(d) -> dict | None:  # C
    """Validates the state; None when it is refused (the caller then falls back to the default)."""
    if not isinstance(d, dict) or not isinstance(d.get("shared"), dict):
        return None
    shared = {}
    for fld in SHARED_FIELDS:
        v = _coerce(fld, d["shared"].get(fld[0]))
        if v is None:
            return None
        shared[fld[0]] = v

    def scenario(e, fallback):
        if not isinstance(e, dict) or not isinstance(e.get("name"), str) or len(e["name"]) > 50:
            return None
        out = {"name": e["name"].strip() or fallback, "expense": 0, "advisory": 0, "flat": 0}
        for fld in SCENARIO_FIELDS:
            v = _coerce(fld, e.get(fld[0]))
            if v is None:
                return None
            out[fld[0]] = v
        return out

    a, b = scenario(d.get("a"), "Scenario A"), scenario(d.get("b"), "Scenario B")
    return {"shared": shared, "a": a, "b": b} if a and b else None
