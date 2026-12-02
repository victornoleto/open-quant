"""Six closed-form calculators (no market data).

Arithmetic follows JavaScript number semantics, in a fixed order of operations (results are stable to 1e-12).
`run(calc_id, params, now_ms)` dispatches by id; `validate` checks the parameters.

"""

from __future__ import annotations

import math
import re
import time
from datetime import datetime, timedelta, timezone

DEFAULTS = {
    "nYears": 10, "fundamentalRate": 2, "inflationRate": 2, "marginCurrent": 10, "marginFuture": 10,
    "peCurrent": 20, "peFuture": 20, "fcfPercent": 80,
    "FundamentalValue": "Revenues & Margin", "GrowthValue": "Real Growth & Inflation",
    "bondNYears": 10, "bondAvgDuration": 25, "bondZeroCoupon": False, "bondYieldNow": 4, "bondYieldFuture": 4,
    "bondAvgYield": None,
    "underlyingEtfCagr": 9, "underlyingEtfVolatility": 18, "tbillRate": 3, "borrowSpread": 0.5, "expensePerLev": 0.5,
    "letfUnderlyingEtfCagr": 9, "letfUnderlyingEtfVolatility": 18, "letfTbillRate": 3, "letfDailyLeverage": 3,
    "letfExpenseRatio": 1, "letfBorrowSpread": 0.5,
    "stockEtfCagr": 9, "bondEtfCagr": 4, "stockEtfVol": 18, "bondEtfVol": 14, "stockBondCorr": -0.2,
    "allowLeverage": False, "allocStock": 60, "allocBond": 40, "leverTbillRate": 3, "leverBorrowSpread": 0.5,
    "leverExpenseRatio": 0,
    "callUnderlyingSpot": 659.01, "callUnderlyingDividendYield": 1.1, "callOptionSpot": 187.54,
    "callOptionStrike": 500, "callOptionExpiry": "2027-01-15",
}

RESULTS_INIT = {
    "cagrResult": None, "bondCagrResult": None, "optLeverage": None, "letfCagrResult": None,
    "portfolioCagr": None, "portfolioVol": None, "callLeverageResult": None, "callBorrowRateResult": None,
    "callUnderlyingReturnWorthless": None, "callUnderlyingReturnBreakEven": None, "callReturnAtZeroUnderlying": None,
    "callUnderlyingReturnEqual": None, "callOptionValidationError": None,
}

FIELDS = {
    "calculator-cagr": ["nYears", "fundamentalRate", "inflationRate", "marginCurrent", "marginFuture", "peCurrent",
                        "peFuture", "fcfPercent", "FundamentalValue", "GrowthValue"],
    "calculator-bond-cagr": ["bondNYears", "bondAvgDuration", "bondZeroCoupon", "bondYieldNow", "bondYieldFuture",
                             "bondAvgYield"],
    "calculator-optimal-leverage": ["underlyingEtfCagr", "underlyingEtfVolatility", "tbillRate", "borrowSpread",
                                    "expensePerLev"],
    "calculator-letf-cagr": ["letfUnderlyingEtfCagr", "letfUnderlyingEtfVolatility", "letfTbillRate",
                             "letfDailyLeverage", "letfExpenseRatio", "letfBorrowSpread"],
    "calculator-two-fund-portfolio": ["stockEtfCagr", "bondEtfCagr", "stockEtfVol", "bondEtfVol", "stockBondCorr",
                                      "allowLeverage", "allocStock", "allocBond", "leverTbillRate",
                                      "leverBorrowSpread", "leverExpenseRatio"],
    "calculator-call-option-leverage": ["callUnderlyingSpot", "callUnderlyingDividendYield", "callOptionSpot",
                                        "callOptionStrike", "callOptionExpiry"],
}

OUTPUTS = {
    "calculator-cagr": ["cagrResult"],
    "calculator-bond-cagr": ["bondCagrResult"],
    "calculator-optimal-leverage": ["optLeverage"],
    "calculator-letf-cagr": ["letfCagrResult"],
    "calculator-two-fund-portfolio": ["portfolioCagr", "portfolioVol"],
    "calculator-call-option-leverage": ["callLeverageResult", "callBorrowRateResult", "callUnderlyingReturnWorthless",
                                       "callUnderlyingReturnBreakEven", "callReturnAtZeroUnderlying",
                                       "callUnderlyingReturnEqual", "callOptionValidationError"],
}

RANGES = {
    "nYears": (0.5, 100), "fundamentalRate": (-10, 50), "inflationRate": (-10, 50), "marginCurrent": (0, 100),
    "marginFuture": (0, 100), "peCurrent": (0.5, 500), "peFuture": (0.5, 500), "fcfPercent": (0, 100),
    "bondNYears": (0.5, 100), "bondAvgDuration": (0.1, 100), "bondYieldNow": (-5, 50), "bondYieldFuture": (-5, 50),
    "bondAvgYield": (-5, 50), "underlyingEtfCagr": (0, 50), "underlyingEtfVolatility": (0.1, 200),
    "tbillRate": (0, 20), "borrowSpread": (0, 10), "expensePerLev": (0, 5), "letfUnderlyingEtfCagr": (-5, 100),
    "letfUnderlyingEtfVolatility": (0.1, 200), "letfTbillRate": (-0.0, 20), "letfDailyLeverage": (-10, 30),
    "letfExpenseRatio": (0, 5), "letfBorrowSpread": (0, 10), "stockEtfCagr": (-5, 100), "bondEtfCagr": (-5, 100),
    "stockEtfVol": (0, 200), "bondEtfVol": (0, 200), "stockBondCorr": (-0.99, 0.99), "allocStock": (0, 1000),
    "allocBond": (0, 1000), "leverTbillRate": (0, 20), "leverBorrowSpread": (0, 10), "leverExpenseRatio": (0, 5),
    "callUnderlyingDividendYield": (0, 50),
}


# --- JS arithmetic: division by zero and out-of-domain powers do not raise, they give Infinity/NaN ---

def js_div(a: float, b: float) -> float:
    try:
        return a / b
    except ZeroDivisionError:
        if a == 0 or a != a:
            return math.nan
        return math.copysign(math.inf, a) * math.copysign(1.0, b)


def js_pow(a: float, b: float) -> float:
    """JS `Math.pow` / `**` operator (Python's libm `pow` agrees in the finite cases)."""
    try:
        r = a ** b
    except ZeroDivisionError:  # 0 ** negative
        return math.inf
    except OverflowError:
        return math.inf
    return math.nan if isinstance(r, complex) else r


def js_log(x: float) -> float:
    if x != x or x < 0:
        return math.nan
    return -math.inf if x == 0 else math.log(x)


def _sqrt(x: float) -> float:
    return math.nan if x != x or x < 0 else math.sqrt(x)


def _exp(x: float) -> float:
    try:
        return math.exp(x)
    except OverflowError:
        return math.inf


# --- the 6 calculators ---

def cagr(e: dict) -> None:  # i
    keys = ("nYears", "fundamentalRate", "inflationRate", "marginCurrent", "marginFuture", "peCurrent", "peFuture",
            "fcfPercent")
    if any(e[k] is None for k in keys):
        e["cagrResult"] = None
        return
    t, n, r, i, a, o, s, c = (e[k] for k in keys)
    if e["FundamentalValue"] == "Earnings":
        i = a = 10
    if e["GrowthValue"] == "Nominal Growth":
        r = 0
    l, u, d, f, p = n / 100, r / 100, i / 100, a / 100, c / 100
    if t <= 0:
        e["cagrResult"] = None
        return
    e["cagrResult"] = (
        js_div(1 + l + u, 1 - js_div(p, _sqrt(o * s))) * js_pow(js_div(f, d), 1 / t) * js_pow(s / o, 1 / t) - 1)


def bond_cagr(e: dict) -> None:  # a
    t, n, r, i = e["bondNYears"], e["bondAvgDuration"], e["bondYieldNow"], e["bondYieldFuture"]
    a = e["bondAvgYieldPlaceholder"] if e["bondAvgYield"] is None else e["bondAvgYield"]
    if t is None or n is None or r is None or i is None:
        e["bondCagrResult"] = None
        return
    o, s, c = r / 100, i / 100, a / 100
    l = e["bondAvgYieldPlaceholder"] / 100
    u = n if l == 0 else (1 - js_pow(1 + l, -n)) / l
    if t <= 0:
        e["bondCagrResult"] = None
        return
    if e["bondZeroCoupon"]:
        e["bondCagrResult"] = -1 + js_pow((1 + o) / (1 + s), n / t) * (1 + c)
    else:
        e["bondCagrResult"] = -1 + (1 + c) * (1 + (o - s) * (u / t))


def optimal_leverage(e: dict) -> None:  # o
    keys = ("underlyingEtfCagr", "underlyingEtfVolatility", "tbillRate", "borrowSpread", "expensePerLev")
    if any(e[k] is None for k in keys):
        e["optLeverage"] = None
        return
    t, n, r, i, a = (e[k] for k in keys)
    o, s, c, l, u = t / 100, n / 100, r / 100, i / 100, a / 100
    if s == 0:
        e["optLeverage"] = None
        return
    d = js_log(1 + o) - js_log(1 + c) - js_log(1 + l) - js_log(1 + u)
    f = js_log(1 + o) - js_log(1 + c)
    p = s * s
    m = 0.5 + d / p
    h = 0.5 + f / p
    e["optLeverage"] = m if (m > 1 and h > 1) else h if (m < 1 and h < 1) else 1


def letf_cagr(e: dict) -> None:  # s
    keys = ("letfUnderlyingEtfCagr", "letfUnderlyingEtfVolatility", "letfTbillRate", "letfDailyLeverage",
            "letfExpenseRatio", "letfBorrowSpread")
    if any(e[k] is None for k in keys):
        e["letfCagrResult"] = None
        return
    t, n, r, i, a, o = (e[k] for k in keys)
    s, c, l, u, d = t / 100, n / 100, r / 100, a / 100, o / 100
    f = i
    p = l + d if f > 1 else l if f >= 0 else l - d
    e["letfCagrResult"] = -1 + js_pow(1 + s, f) * _exp(
        ((f - f * f) / 2) * (c * c) + (1 - f) * js_log(1 + p) - js_log(1 + u))


def two_fund_moments(e: float, t: float, n: float, r: float, i: float, a: float, o: float) -> dict:  # c
    """Moments of the 2-fund portfolio: e, t = returns; n, r = vols; i = correlation; a, o = weights."""
    s = a * n
    c = o * r
    l = s * c
    u = max(0, (s - c) ** 2 + 2 * l * (1 + i) if l >= 0 else (s + c) ** 2 - 2 * l * (1 - i))
    d = 0.5 * (a * n ** 2 + o * r ** 2 - u)
    return {"variance": u, "excess": d, "logGrowth": a * math.log1p(e) + o * math.log1p(t) + d}


def two_fund_portfolio(e: dict) -> None:  # l
    keys = ("stockEtfCagr", "bondEtfCagr", "stockEtfVol", "bondEtfVol", "stockBondCorr")
    if any(e[k] is None for k in keys):
        e["portfolioCagr"] = e["portfolioVol"] = None
        return
    t, n, r, i, a = (e[k] for k in keys)
    o, s, l, u = t / 100, n / 100, r / 100, i / 100
    if not e["allowLeverage"]:
        t = e["allocStock"]
        if t is None or e["allocBond"] is None:
            e["portfolioCagr"] = e["portfolioVol"] = None
            return
        n = t / 100
        r = two_fund_moments(o, s, l, u, a, n, 1 - n)
        e["portfolioCagr"] = math.expm1(r["logGrowth"]) * 100
        e["portfolioVol"] = math.sqrt(r["variance"]) * 100
        return
    d, f = e["allocStock"], e["allocBond"]
    if d is None or f is None or e["leverTbillRate"] is None or e["leverBorrowSpread"] is None \
            or e["leverExpenseRatio"] is None:
        e["portfolioCagr"] = e["portfolioVol"] = None
        return
    p = d + f
    m = p / 100
    h = two_fund_moments(o, s, l, u, a, 0 if p == 0 else d / p, 0 if p == 0 else f / p)
    g = math.sqrt(h["variance"])
    _ = e["leverTbillRate"] / 100
    v = e["leverBorrowSpread"] / 100
    y = e["leverExpenseRatio"] / 100
    b = m
    x = (1 - b) * math.log(1 + _ + v) if b > 1 else (1 - b) * math.log(1 + _)
    S = -1 + _exp(h["logGrowth"] * b) * _exp(((b - b * b) / 2) * g ** 2 + x - y)
    e["portfolioCagr"] = S * 100
    e["portfolioVol"] = b * g * 100


def ms_to_expiry(date: str, now_ms: float | None = None) -> float | None:  # d
    """Milliseconds until `${date}T16:00:00-05:00` (fixed offset); None if the date is invalid."""
    if not date:
        return None
    now_ms = time.time() * 1000 if now_ms is None else now_ms
    try:
        dt = datetime.fromisoformat(f"{date}T16:00:00").replace(tzinfo=timezone(timedelta(hours=-5)))
    except ValueError:
        return None
    return round((dt - datetime(1970, 1, 1, tzinfo=timezone.utc)).total_seconds() * 1000) - now_ms


def call_option_leverage(e: dict) -> None:  # u
    t, n, r, i, a = (e[k] for k in ("callUnderlyingSpot", "callUnderlyingDividendYield", "callOptionSpot",
                                    "callOptionStrike", "callOptionExpiry"))
    o = ms_to_expiry(a, e["nowMs"]) if a else None
    out = ("callLeverageResult", "callBorrowRateResult", "callUnderlyingReturnWorthless",
           "callUnderlyingReturnBreakEven", "callReturnAtZeroUnderlying", "callUnderlyingReturnEqual")
    e["callOptionValidationError"] = None
    if t is not None and r is not None and r >= t:
        for k in out:
            e[k] = None
        e["callOptionValidationError"] = "Call option price cannot be greater than or equal to underlying price."
        return
    if t is None or t <= 0 or n is None or r is None or r <= 0 or i is None or not a or o is None or o <= 0:
        for k in out:
            e[k] = None
        return
    s = o / (1e3 * 60 * 60 * 24) / 365
    c, l, u = t, r, i
    f = (n / 100) * c * s
    p = (u + f - c) / c
    m = (u + l + f - c) / c
    h = c - f
    g = -1 if h <= u else (h - u - l) / l
    _ = v = y = None
    # both conditions always hold here (option price > 0 and below the spot were checked above); kept as in the page
    if l > 0:  # pragma: no branch
        _ = c / l
        d = c - l
        if d != 0:  # pragma: no branch
            t2 = (u + l - (c - f)) / d
            y = t2
            v = t2 / s if s > 0 else None
    e["callUnderlyingReturnWorthless"] = p
    e["callUnderlyingReturnBreakEven"] = m
    e["callReturnAtZeroUnderlying"] = g
    e["callLeverageResult"] = _
    e["callBorrowRateResult"] = v
    e["callUnderlyingReturnEqual"] = y


_FN = {
    "calculator-cagr": cagr,
    "calculator-bond-cagr": bond_cagr,
    "calculator-optimal-leverage": optimal_leverage,
    "calculator-letf-cagr": letf_cagr,
    "calculator-two-fund-portfolio": two_fund_portfolio,
    "calculator-call-option-leverage": call_option_leverage,
}


def run(calc_id: str, params: dict | None = None, now_ms: float | None = None) -> dict:  # h
    """Dispatcher: defaults + params; only `call-option-leverage` uses `now_ms` (explicit clock)."""
    now_ms = time.time() * 1000 if now_ms is None else now_ms
    m = {**DEFAULTS, **(params or {}), **RESULTS_INIT, "bondAvgYieldPlaceholder": 0, "nowMs": now_ms}
    m["bondAvgYieldPlaceholder"] = ((0 if m["bondYieldNow"] is None else m["bondYieldNow"])
                                    + (0 if m["bondYieldFuture"] is None else m["bondYieldFuture"])) / 2
    _FN[calc_id](m)
    return {k: m[k] for k in OUTPUTS[calc_id]}


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def validate(calc_id: str, params: dict, now_ms: float | None = None) -> dict:  # _
    """Validates `params` (ranges, types, allocation of 100 without leverage); raises ValueError."""
    if not isinstance(params, dict):
        raise ValueError("Calculator params must be an object")
    fields = FIELDS[calc_id]
    for k in params:
        if k not in fields:
            raise ValueError(f"Unknown calculator field: {k}")
    o = {**{k: DEFAULTS[k] for k in fields}, **params}
    for r in fields:
        t, n = o[r], DEFAULTS[r]
        if isinstance(n, bool) or isinstance(n, str):
            if type(t) is not type(n):
                raise ValueError(f"{r} must be a {'boolean' if isinstance(n, bool) else 'string'}")
        elif t is not None and (not _is_num(t) or not math.isfinite(t)):
            raise ValueError(f"{r} must be a finite number or null")
        i = RANGES.get(r)
        if i and _is_num(t) and (t < i[0] or t > i[1]):
            raise ValueError(f"{r} must be between {_num(i[0])} and {_num(i[1])}")
    if calc_id == "calculator-cagr":
        if str(o["FundamentalValue"]) not in ("Revenues & Margin", "Earnings"):
            raise ValueError("Invalid FundamentalValue")
        if str(o["GrowthValue"]) not in ("Nominal Growth", "Real Growth & Inflation"):
            raise ValueError("Invalid GrowthValue")
    if calc_id == "calculator-two-fund-portfolio" and not o["allowLeverage"]:
        e, t = o["allocStock"], o["allocBond"]
        if _is_num(e) and _is_num(t) and (e < 0 or e > 100 or abs(e + t - 100) > 1e-9):
            raise ValueError("Unleveraged stock and bond allocations must total 100")
    if calc_id == "calculator-call-option-leverage":
        e = str(o["callOptionExpiry"])
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e) or ms_to_expiry(e, now_ms) is None:
            raise ValueError("Invalid callOptionExpiry")
    return o


def _num(x: float) -> str:
    """How JS prints the number in a template: -0 becomes 0, an integer has no point."""
    return str(int(x)) if float(x).is_integer() else str(x)
