"""Two-fund and three-fund portfolio calculators.

Each portfolio blends 2 (or 3) funds and cash in log growth: g = Σ xᵢ·ln(1+cᵢ) + ½(Σ xᵢσᵢ² − V) +
cash·ln(1+r [+ spread if levered]) − expense, with V the portfolio variance; CAGR = e^g − 1. The module
provides the deterministic result (`run_two`, `run_three`) and the uncertainty distribution
(`uncertainty_two`, `uncertainty_three`): draws with the mulberry32 RNG and one seed per field, range filters,
and statistics (bins, linear percentiles, Welford mean/deviation).

"""

from __future__ import annotations

import math

from oq_tools.calculators.calculators import js_log, js_pow, two_fund_moments

EPS = 2 ** -52

# --- results ---


def basis_cagr(fund: dict, cash: float | None) -> float | None:  # K
    """CAGR of a fund: the given `cagr` or cash + risk premium (with the exact ends -99 and 100)."""
    if "cagr" in fund:
        return fund["cagr"]
    rp = fund["riskPremium"]
    if rp is None or cash is None:
        return None
    if rp == -99 - cash:
        return -99
    if rp == 100 - cash:
        return 100
    return cash + rp


def portfolio_result(log_growth: float, variance: float, cash: float) -> dict:  # ze
    vol = math.sqrt(variance)
    return {"logGrowth": log_growth, "variance": variance, "cagr": math.expm1(log_growth), "volatility": vol,
            "sharpe": (log_growth + variance / 2 - math.log1p(cash)) / vol if vol > 1e-12 else None}


def two_exposures(p: dict) -> dict:  # Be
    alloc = p["mode"] == "allocations"
    t = p["leverage"] if alloc else (p["exposureA"] + p["exposureB"]) / 100
    n = (p["allocation"] / 100) * p["leverage"] if alloc else p["exposureA"] / 100
    return {"a": n, "b": t - n if alloc else p["exposureB"] / 100, "cash": 1 - t}


def two_portfolio(e: dict, weight: float, leverage: float) -> dict:  # Re
    m = two_fund_moments(e["aCagr"], e["bCagr"], e["aVol"], e["bVol"], e["correlation"], weight, 1 - weight)
    variance, log_growth = m["variance"], m["logGrowth"]
    return portfolio_result(
        leverage * log_growth + 0.5 * (leverage - leverage ** 2) * variance
        + (1 - leverage) * math.log1p(e["cashRate"] + (e["spread"] if leverage > 1 else 0)) - e["expense"],
        leverage ** 2 * variance, e["cashRate"])


def difference(a: dict, b: dict) -> dict:  # He
    return {"cagrDifference": a["cagr"] - b["cagr"],
            "volatilityRatio": a["volatility"] / b["volatility"] if b["volatility"] > 1e-12 else None}


def _base_two(plan: dict) -> dict:
    cash = plan["cashRate"]
    return {"aCagr": basis_cagr(plan["fundA"], cash) / 100, "bCagr": basis_cagr(plan["fundB"], cash) / 100,
            "aVol": plan["fundA"]["volatility"] / 100, "bVol": plan["fundB"]["volatility"] / 100,
            "correlation": plan["correlation"], "cashRate": cash / 100, "spread": plan["spread"] / 100}


def run_two(plan: dict) -> dict:  # Ue
    base = _base_two(plan)
    out = []
    for p in plan["portfolios"]:
        ex = two_exposures(p)
        lev = ex["a"] + ex["b"]
        r = two_portfolio({**base, "expense": p["expense"] / 100}, ex["a"] / lev if lev > 0 else p["allocation"] / 100,
                          lev)
        out.append({**r, "exposures": ex,
                    "realCagr": math.expm1(r["logGrowth"] - math.log1p(plan["inflation"] / 100))})
    return {"portfolios": out, **difference(out[0], out[1])}


# --- three funds: feasible correlation, variance with 3 assets ---

def three_allocations(a: float, b: float, lev: float) -> dict:  # z
    r = lev * 100
    i = a * lev
    t = min(r - i, b * lev)
    return {"mode": "allocations", "allocationA": a, "allocationB": b, "leverage": lev, "exposureA": i,
            "exposureB": t, "exposureC": max(0, r - (i + t))}


def _sum_exposure(a: float, b: float, c: float) -> float:  # V
    r = a + b + c
    return 1e3 if r > 1e3 and r - 1e3 <= 1e3 * EPS else r


def three_mode(p: dict, mode: str) -> dict:  # H
    if p["mode"] == "allocations":
        return {**p, **three_allocations(p["allocationA"], p["allocationB"], p["leverage"]), "mode": mode}
    n = _sum_exposure(p["exposureA"], p["exposureB"], p["exposureC"])
    r = 100 * (p["exposureA"] / n) if n else p["allocationA"]
    i = min(100 - r, 100 * (p["exposureB"] / n)) if n else p["allocationB"]
    return {**p, "mode": mode, "allocationA": r, "allocationB": i, "leverage": n / 100}


def three_exposures(p: dict) -> dict:  # U
    q = three_mode(p, p["mode"])
    return {"a": q["exposureA"] / 100, "b": q["exposureB"] / 100, "c": q["exposureC"] / 100,
            "cash": 1 - q["leverage"]}


def corr_bounds(e: float, t: float) -> tuple[float, float]:  # G
    """Range of the 3rd correlation that keeps the matrix positive semidefinite, given the other two."""
    n = e * t
    r = math.sqrt((1 - e) * (1 + e) * (1 - t) * (1 + t))
    i = e * e + t * t - 1
    a = i / (n + r) if n > 0 and abs(n - r) < n / 2 else n - r
    o = i / (n - r) if n < 0 and abs(n + r) < -n / 2 else n + r
    return max(-1, a), min(1, o)


def corr_valid(e: float, t: float, n: float) -> bool:
    if not (abs(e) <= 1 and abs(t) <= 1 and abs(n) <= 1):
        return False
    r, i = corr_bounds(e, t)
    a = 8 * EPS
    return r - a <= n <= i + a


def _fixed6(x: float) -> float:
    return float(f"{x:.6f}")


def corr_range(e: float, t: float) -> tuple[float, float]:  # ve
    n, r = corr_bounds(e, t)
    i, a = _fixed6(n), _fixed6(r)
    o = i if corr_valid(e, t, i) else math.ceil(n * 1e6) / 1e6
    s = a if corr_valid(e, t, a) else math.floor(r * 1e6) / 1e6
    return (o, s) if o <= s else (n, r)


def _js(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else repr(float(x))


def corr_message(e: float, t: float, name: str) -> str:  # ye
    r, i = corr_range(e, t)
    if r == i:
        return f"Given the other correlations, set the {name} correlation to {_js(r)}."
    return f"Given the other correlations, set the {name} correlation between {_js(r)} and {_js(i)}."


def three_variance(e: float, t: float, n: float, r: float, i: float, a: float) -> float:  # be
    if e == 0:
        return (t - n) ** 2 + 2 * t * n * (1 + a)
    o = math.sqrt((1 - r) * (1 + r))
    s = math.sqrt((1 - i) * (1 + i))
    c = corr_bounds(r, i)[0]
    l = max(0, a - c)
    return (e + r * t + i * n) ** 2 + (o * t - s * n) ** 2 + 2 * t * n * l


def three_portfolio(e: dict, x: dict) -> dict:  # xe
    n, r, i, a = x["a"], x["b"], x["c"], x["cash"]
    d = three_variance(n * e["aVol"], r * e["bVol"], i * e["cVol"], e["correlation"], e["correlationAC"],
                       e["correlationBC"])
    return portfolio_result(
        n * math.log1p(e["aCagr"]) + r * math.log1p(e["bCagr"]) + i * math.log1p(e["cCagr"])
        + 0.5 * (n * e["aVol"] ** 2 + r * e["bVol"] ** 2 + i * e["cVol"] ** 2 - d)
        + a * math.log1p(e["cashRate"] + (e["spread"] if a < 0 else 0)) - e["expense"], d, e["cashRate"])


def run_three(plan: dict) -> dict:  # q
    cash = plan["cashRate"]
    base = {"aCagr": basis_cagr(plan["fundA"], cash) / 100, "bCagr": basis_cagr(plan["fundB"], cash) / 100,
            "cCagr": basis_cagr(plan["fundC"], cash) / 100, "aVol": plan["fundA"]["volatility"] / 100,
            "bVol": plan["fundB"]["volatility"] / 100, "cVol": plan["fundC"]["volatility"] / 100,
            "correlation": plan["correlation"], "correlationAC": plan["correlationAC"],
            "correlationBC": plan["correlationBC"], "cashRate": cash / 100, "spread": plan["spread"] / 100}
    out = []
    for p in plan["portfolios"]:
        ex = three_exposures(p)
        r = three_portfolio({**base, "expense": p["expense"] / 100}, ex)
        out.append({**r, "exposures": ex,
                    "realCagr": math.expm1(r["logGrowth"] - math.log1p(plan["inflation"] / 100))})
    return {"portfolios": out, **difference(out[0], out[1])}


# --- plan validation ---

def _to_num(x):  # J
    if x is None or (isinstance(x, str) and not x.strip()):
        return None
    try:
        n = float(x)
    except (TypeError, ValueError):
        return None
    return n if math.isfinite(n) else None


def _bounded(x, lo, hi, label):  # X
    n = _to_num(x) if isinstance(x, (str, int, float)) and not isinstance(x, bool) else None
    if n is None:
        raise ValueError(f"Enter {label.lower()}.")
    if n < lo or n > hi:
        raise ValueError(f"{label} must be between {_js(lo)} and {_js(hi)}.")
    return n


def _fund(e, cash):  # Ge
    if not isinstance(e, dict) or not isinstance(e.get("name"), str) or not e["name"].strip() or len(e["name"]) > 50:
        raise ValueError("Give each asset a name of 1–50 characters.")
    if ("riskPremium" in e) == ("cagr" in e):
        raise ValueError(f"Choose either CAGR or risk premium for {e['name']}.")
    if "riskPremium" in e:
        ret = {"riskPremium": _bounded(e["riskPremium"], -99 - cash, 100 - cash, f"{e['name']} risk premium")}
    else:
        ret = {"cagr": _bounded(e["cagr"], -99, 100, f"{e['name']} CAGR")}
    return {"name": e["name"].strip(), **ret, "volatility": _bounded(e.get("volatility"), 0, 150,
                                                                    f"{e['name']} volatility")}


def two_mode(p: dict, mode: str) -> dict:  # Ve
    alloc = p["mode"] == "allocations"
    n = p["leverage"] * 100 if alloc else p["exposureA"] + p["exposureB"]
    r = p["allocation"] * p["leverage"] if alloc else p["exposureA"]
    i = n - r if alloc else p["exposureB"]
    return {**p, "mode": mode, "allocation": p["allocation"] if alloc or n == 0 else (r / n) * 100,
            "leverage": p["leverage"] if alloc else n / 100, "exposureA": r, "exposureB": i}


def _two_portfolio_input(e):  # We
    if e.get("mode") not in ("allocations", "exposures"):
        raise ValueError("Choose allocations or exposures for each portfolio.")
    t = {"mode": e["mode"], "allocation": 50, "leverage": 1, "exposureA": 50, "exposureB": 50}
    if t["mode"] == "allocations":
        t["allocation"] = _bounded(e.get("allocation"), 0, 100, "A allocation")
        t["leverage"] = _bounded(e.get("leverage"), 0, 10, "Leverage")
    else:
        t["exposureA"] = _bounded(e.get("exposureA"), 0, 1e3, "A exposure")
        t["exposureB"] = _bounded(e.get("exposureB"), 0, 1e3, "B exposure")
        if t["exposureA"] + t["exposureB"] > 1e3:
            raise ValueError("Combined fund exposure cannot exceed 1,000%.")
        a = e.get("allocation")
        if isinstance(a, (int, float)) and not isinstance(a, bool) and 0 <= a <= 100:
            t["allocation"] = a
    return two_mode(t, t["mode"])


def two_default_plan() -> dict:  # Le
    def alloc(a, lev, exp=0):
        return {"mode": "allocations", "allocation": a, "leverage": lev, "exposureA": a * lev,
                "exposureB": (100 - a) * lev, "expense": exp}
    return {"fundA": {"name": "Stocks", "riskPremium": 6, "volatility": 18},
            "fundB": {"name": "Bonds", "riskPremium": 1, "volatility": 13}, "correlation": -0.1, "cashRate": 3,
            "inflation": 2.5, "spread": 0.5, "portfolios": [alloc(60, 3, 1), alloc(100, 1)]}


def three_default_plan() -> dict:  # W
    return {"fundA": {"name": "Stocks", "riskPremium": 6, "volatility": 18},
            "fundB": {"name": "Bonds", "riskPremium": 1, "volatility": 13},
            "fundC": {"name": "Gold", "riskPremium": 2, "volatility": 19}, "correlation": -0.1, "correlationAC": 0,
            "correlationBC": 0, "cashRate": 3, "inflation": 2.5, "spread": 0.5,
            "portfolios": [{**three_allocations(45, 40, 3), "expense": 1}, {**three_allocations(100, 0, 1),
                                                                         "expense": 0}]}


def _plan_common(e, plan, funds):
    plan["cashRate"] = _bounded(e.get("cashRate"), -20, 50, "T-bill rate")
    for k in funds:
        plan[k] = _fund(e.get(k), plan["cashRate"])


def validate_two(e) -> dict:  # Z
    """{plan, error}: the normalized plan or the error message."""
    try:
        if not isinstance(e, dict):
            raise ValueError("Enter the portfolio assumptions.")
        t = two_default_plan()
        _plan_common(e, t, ("fundA", "fundB"))
        t["correlation"] = _bounded(e.get("correlation"), -1, 1, "Correlation")
        t["inflation"] = _bounded(e.get("inflation"), -20, 30, "Inflation")
        t["spread"] = _bounded(e.get("spread"), 0, 50, "Borrowing spread")
        ps = e.get("portfolios")
        if not isinstance(ps, list) or len(ps) != 2 or not all(isinstance(p, dict) for p in ps):
            raise ValueError("Define both comparison portfolios.")
        for n in (0, 1):
            t["portfolios"][n] = {**_two_portfolio_input(ps[n]),
                                  "expense": _bounded(ps[n].get("expense"), 0, 25, f"Portfolio {n + 1} expense ratio")}
        return {"plan": t, "error": ""}
    except ValueError as err:
        return {"plan": None, "error": str(err)}


def _three_portfolio_input(e):
    if e.get("mode") not in ("allocations", "exposures"):
        raise ValueError("Choose allocations or exposures for each portfolio.")
    if e["mode"] == "allocations":
        t = _bounded(e.get("allocationA"), 0, 100, "A allocation")
        n = _bounded(e.get("allocationB"), 0, 100, "B allocation")
        if t + n > 100:
            raise ValueError("Combined A and B allocation cannot exceed 100%.")
        return three_allocations(t, n, _bounded(e.get("leverage"), 0, 10, "Leverage"))
    r = _bounded(e.get("exposureA"), 0, 1e3, "A exposure")
    i = _bounded(e.get("exposureB"), 0, 1e3, "B exposure")
    a = _bounded(e.get("exposureC"), 0, 1e3, "C exposure")
    o = _sum_exposure(r, i, a)
    if o > 1e3:
        raise ValueError("Combined fund exposure cannot exceed 1,000%.")
    s = 0 if o else _bounded(45 if e.get("allocationA") is None else e["allocationA"], 0, 100, "A allocation")
    c = 0 if o else _bounded(40 if e.get("allocationB") is None else e["allocationB"], 0, 100, "B allocation")
    if s + c > 100:
        raise ValueError("Combined A and B allocation cannot exceed 100%.")
    return three_mode({"mode": "exposures", "allocationA": s, "allocationB": c, "leverage": 0, "exposureA": r,
                       "exposureB": i, "exposureC": a}, "exposures")


def validate_three(e) -> dict:  # J
    try:
        if not isinstance(e, dict):
            raise ValueError("Enter the portfolio assumptions.")
        t = three_default_plan()
        _plan_common(e, t, ("fundA", "fundB", "fundC"))
        for k in ("correlation", "correlationAC", "correlationBC"):
            t[k] = _bounded(e.get(k), -1, 1, "Correlation")
        if not corr_valid(t["correlation"], t["correlationAC"], t["correlationBC"]):
            raise ValueError(corr_message(t["correlation"], t["correlationAC"],
                                          f"{t['fundB']['name']} & {t['fundC']['name']}"))
        t["inflation"] = _bounded(e.get("inflation"), -20, 30, "Inflation")
        t["spread"] = _bounded(e.get("spread"), 0, 50, "Borrowing spread")
        ps = e.get("portfolios")
        if not isinstance(ps, list) or len(ps) != 2 or not all(isinstance(p, dict) for p in ps):
            raise ValueError("Define both comparison portfolios.")
        for n in (0, 1):
            t["portfolios"][n] = {**_three_portfolio_input(ps[n]),
                                  "expense": _bounded(ps[n].get("expense"), 0, 25, f"Portfolio {n + 1} expense ratio")}
        return {"plan": t, "error": ""}
    except ValueError as err:
        return {"plan": None, "error": str(err)}


# --- default uncertainty distributions ---

FIELDS_TWO = ["aReturn", "aVol", "bReturn", "bVol", "correlation", "cashRate", "inflation", "spread"]
FIELDS_THREE = FIELDS_TWO + ["cReturn", "cVol", "correlationAC", "correlationBC"]
SHAPE_KEYS = {"fixed": ["value"], "normal": ["mean", "sd"], "triangular": ["low", "mode", "high"],
              "uniform": ["low", "high"]}
LABELS = {"aReturn": "Asset A return", "bReturn": "Asset B return", "cReturn": "Asset C return",
          "cVol": "Asset C volatility", "correlationAC": "Asset A & C return correlation",
          "correlationBC": "Asset B & C return correlation", "aVol": "Asset A volatility",
          "bVol": "Asset B volatility", "cashRate": "T-bill rate", "spread": "Borrowing spread",
          "correlation": "Asset A & B return correlation", "inflation": "Inflation",
          "inflationSpread": "Inflation minus T-bill rate"}
HALF_WIDTH = {"aReturn": 3, "bReturn": 2, "aVol": 4, "bVol": 3, "cReturn": 3, "cVol": 4, "correlationAC": 0.1,
              "correlationBC": 0.1, "correlation": 0.25, "cashRate": 1, "inflation": 1, "inflationSpread": 1,
              "spread": 0.5}


def field_bounds(field: str, basis: str | None = None) -> tuple[float, float]:  # Xe
    if field in ("aReturn", "bReturn", "cReturn"):
        return (-149, 120) if basis == "riskPremium" else (-99, 100)
    if field in ("aVol", "bVol", "cVol"):
        return 0, 150
    return {"cashRate": (-20, 50), "spread": (0, 50), "inflation": (-20, 30), "inflationSpread": (-70, 50),
            "correlationAC": (-1, 1), "correlationBC": (-1, 1), "correlation": (-1, 1)}[field]


def _name(settings: dict, field: str) -> str:  # Ye
    return "inflationSpread" if field == "inflation" and settings["inflationBasis"] == "spread" else field


def _basis_of(settings: dict, field: str):  # et
    return {"aReturn": "aBasis", "bReturn": "bBasis", "cReturn": "cBasis"}.get(field) and settings.get(
        {"aReturn": "aBasis", "bReturn": "bBasis", "cReturn": "cBasis"}[field])


def default_field(field: str, shape: str, center: float, basis: str | None = None) -> dict:  # $
    lo, hi = field_bounds(field, basis)
    half = HALF_WIDTH[field]
    s, c = max(lo, center - half), min(hi, center + half)
    if shape == "fixed":
        return {"shape": shape, "value": center}
    if shape == "normal":
        return {"shape": shape, "mean": center, "sd": half / 2}
    if shape == "triangular":
        return {"shape": shape, "low": s, "mode": center, "high": c}
    return {"shape": shape, "low": s, "high": c}


def _return_field(field: str, fund: dict, cash: float, basis: str, shape: str) -> dict:  # Qe
    return default_field(field, shape, basis_cagr(fund, cash) if basis == "cagr" else
                         fund["riskPremium"] if "riskPremium" in fund else fund["cagr"] - cash, basis)


def _fixed12(x: float) -> float:
    return float(f"{x:.12f}")


def default_uncertainty_two(plan: dict, settings: dict | None = None) -> dict:  # $e
    st = settings or {}
    o = st.get("aBasis") or ("cagr" if "cagr" in plan["fundA"] else "riskPremium")
    s = st.get("bBasis") or ("cagr" if "cagr" in plan["fundB"] else "riskPremium")
    c = st.get("inflationBasis") or "spread"

    def shape(field, default):
        return st["fields"][field]["shape"] if st and "fields" in st else default

    u = shape("spread", "uniform")
    return {
        "seed": st.get("seed", 9141) if st else 9141, "aBasis": o, "bBasis": s, "inflationBasis": c,
        "fields": {
            "aReturn": _return_field("aReturn", plan["fundA"], plan["cashRate"], o, shape("aReturn", "triangular")),
            "bReturn": _return_field("bReturn", plan["fundB"], plan["cashRate"], s, shape("bReturn", "triangular")),
            "aVol": default_field("aVol", shape("aVol", "triangular"), plan["fundA"]["volatility"]),
            "bVol": default_field("bVol", shape("bVol", "triangular"), plan["fundB"]["volatility"]),
            "correlation": default_field("correlation", shape("correlation", "uniform"), plan["correlation"]),
            "cashRate": default_field("cashRate", shape("cashRate", "triangular"), plan["cashRate"]),
            "inflation": default_field("inflationSpread" if c == "spread" else "inflation",
                                       shape("inflation", "triangular"),
                                       plan["inflation"] - plan["cashRate"] if c == "spread" else plan["inflation"]),
            "spread": ({"shape": "uniform", "low": max(0, _fixed12(plan["spread"] - 0.1)),
                        "high": min(50, _fixed12(plan["spread"] + 0.2))} if u == "uniform"
                       else default_field("spread", u, plan["spread"])),
        }}


def default_uncertainty_three(plan: dict, settings: dict | None = None) -> dict:
    st = settings or {}
    s = default_uncertainty_two(plan, settings)
    c = st.get("cBasis") or ("cagr" if "cagr" in plan["fundC"] else "riskPremium")

    def shape(field, default):
        return st["fields"][field]["shape"] if st and "fields" in st else default

    return {**s, "cBasis": c, "fields": {
        **s["fields"],
        "cReturn": _return_field("cReturn", plan["fundC"], plan["cashRate"], c, shape("cReturn", "triangular")),
        "cVol": default_field("cVol", shape("cVol", "triangular"), plan["fundC"]["volatility"]),
        "correlationAC": default_field("correlationAC", shape("correlationAC", "uniform"), plan["correlationAC"]),
        "correlationBC": default_field("correlationBC", shape("correlationBC", "uniform"), plan["correlationBC"]),
    }}


# --- validation of the uncertainty settings ---

def check_field(e, name: str, basis: str | None) -> str:  # p
    label = LABELS[name]
    if not isinstance(e, dict) or not isinstance(e.get("shape"), str) or e["shape"] not in SHAPE_KEYS:
        return f"Choose a distribution for {label}."
    lo, hi = field_bounds(name, basis)
    for k in SHAPE_KEYS[e["shape"]]:
        n = e.get(k)
        if isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n):
            return f"Enter {k} for {label}."
        if k == "sd":
            if n <= 0 or n > hi - lo:
                return f"{label} standard deviation must be positive and at most {_js(hi - lo)}."
        elif n < lo or n > hi:
            return f"{label} must be between {_js(lo)} and {_js(hi)}."
    if e["shape"] in ("triangular", "uniform"):
        if e["low"] >= e["high"]:
            return f"{label} needs a low value below its high value."
        if e["shape"] == "triangular" and (e["mode"] < e["low"] or e["mode"] > e["high"]):
            return f"{label} mode must lie between low and high."
    return ""


def check_settings(t) -> str:  # f
    if (not isinstance(t, dict) or isinstance(t.get("seed"), bool) or not isinstance(t.get("seed"), int)
            or not 0 <= t["seed"] <= 4294967295 or not t.get("fields")
            or t.get("inflationBasis") not in ("independent", "spread")
            or not all(t.get(b) in ("riskPremium", "cagr") for b in ("aBasis", "bBasis"))):
        return "Check the uncertainty settings."
    for f in FIELDS_TWO:
        m = check_field(t["fields"].get(f), _name(t, f), _basis_of(t, f))
        if m:
            return m
    return ""


def check_settings_three(n) -> str:  # I
    m = check_settings(n)
    if m:
        return m
    if n.get("cBasis") not in ("cagr", "riskPremium"):
        return "Choose a return basis for asset C."
    for f in ("cReturn", "cVol", "correlationAC", "correlationBC"):
        m = check_field(n["fields"].get(f), f, n["cBasis"] if f == "cReturn" else None)
        if m:
            return m
    r, i, a = (n["fields"][k] for k in ("correlation", "correlationAC", "correlationBC"))
    if (r["shape"] == i["shape"] == a["shape"] == "fixed"
            and not corr_valid(r["value"], i["value"], a["value"])):
        return corr_message(r["value"], i["value"], "B–C")
    return ""


# --- mulberry32 RNG and samplers ---

_M32 = 0xFFFFFFFF


def mulberry32(seed: int):
    """Generator in (0, 1): uint32 state, step 0x6D2B79F5, output (u32 + 0.5) / 2³²."""
    n = seed & _M32

    def r() -> float:
        nonlocal n
        n = (n + 1831565813) & _M32
        e = ((n ^ (n >> 15)) * (1 | n)) & _M32
        e ^= (e + (((e ^ (e >> 7)) * (61 | e)) & _M32)) & _M32
        return (((e ^ (e >> 14)) & _M32) + 0.5) / 4294967296
    return r


def sampler(dist: dict, seed: int):
    r = mulberry32(seed)
    shape = dist["shape"]
    if shape == "fixed":
        return lambda: dist["value"]
    if shape == "normal":
        return lambda: dist["mean"] + dist["sd"] * math.sqrt(-2 * math.log(r())) * math.cos(2 * math.pi * r())
    if shape == "uniform":
        return lambda: dist["low"] + (dist["high"] - dist["low"]) * r()
    low, high, mode = dist["low"], dist["high"], dist["mode"]
    a = high - low
    o = (mode - low) / a

    def tri() -> float:
        e = r()
        return low + math.sqrt(e * a * (mode - low)) if e < o else high - math.sqrt((1 - e) * a * (high - mode))
    return tri


def field_seed(seed: int, idx: int) -> int:
    """`seed ^ Math.imul(idx + 1, 2654435761)` seen as uint32."""
    return (seed & _M32) ^ (((idx + 1) * 2654435761) & _M32)


# --- statistics ---

PCTS = [1, 5, 10, 25, 50, 75, 90, 95, 99]
_H = {"low": 0, "high": 20, "increment": 10, "bin": 0.5}
KINDS = {"nominal": _H, "real": _H, "volatility": {"low": 0, "high": 50, "increment": 10, "bin": 1},
         "sharpe": {"low": -1, "high": 2, "increment": 1, "bin": 0.05},
         "gap": {"low": -10, "high": 10, "increment": 10, "bin": 0.5},
         "ratio": {"low": 0, "high": 2, "increment": 1, "bin": 0.05}}


def _tol(x: float) -> float:  # it / b
    return 16 * EPS * max(1, abs(x))


def _nice_step(e: float, t: float) -> float:  # _
    n = max(1, t / e)
    r = 10 ** math.floor(math.log10(n))
    return next(k for k in (1, 2, 5, 10) if k * r >= n) * r * e


def _grid(e: float, t: float, n: float) -> list[float]:  # v
    r = [e]
    i = math.floor(e / n) + 1
    while i < math.ceil(t / n):
        a = float(f"{i * n:.10f}")
        if e < a < t:
            r.append(a)
        i += 1
    r.append(t)
    return r


def _edges(series: list[list[float]], kind: str) -> dict:  # y
    n, r = KINDS[kind]["increment"], KINDS[kind]["bin"]
    i, a = KINDS[kind]["low"], KINDS[kind]["high"]
    for t in series:
        if not t:
            continue
        e = len(t) // 100
        lo = t[e] / n
        hi = t[len(t) - 1 - e] / n
        i = min(i, n * math.floor(lo + _tol(lo)))
        a = max(a, n * math.ceil(hi - _tol(hi)))
    if kind == "gap":
        a = max(a, -i)
        i = -a
    o = _nice_step(r, (a - i) / 100)
    s = _nice_step(n, (a - i) / 6)
    ticks = [e for e in _grid(i, a, s) if e == i or e == a or min(e - i, a - e) >= s / 2]
    return {"edges": _grid(i, a, o), "ticks": ticks}


def stats(series: list[list[float]], kind: str) -> dict:  # C
    ed = _edges(series, kind)
    edges = ed["edges"]
    thr = 1 if kind == "ratio" else 0 if kind in ("nominal", "real", "gap") else None
    a = len(edges) - 1
    lo, hi = edges[0], edges[a]
    out = []
    for e in series:
        bins = [0] * a
        r = above = below = above_thr = 0
        u = d = 0.0
        for p, m in enumerate(e):
            h = m - u
            u += h / (p + 1)
            d += h * (m - u)
            if thr is not None and m > thr:
                above_thr += 1
            g = _tol(m)
            if m + g < lo:
                below += 1
            elif m - g > hi:
                above += 1
            else:
                while r < a - 1 and m + g >= edges[r + 1]:
                    r += 1
                bins[r] += 1
        n = len(e)
        pct = []
        if n:
            for t in PCTS:
                k = (n - 1) * (t / 100)
                f = math.floor(k)
                pct.append(e[f] + (k - f) * (e[math.ceil(k)] - e[f]))
        out.append({"count": n, "below": below, "above": above, "bins": bins, "percentiles": pct,
                    "average": u if n else None, "standardDeviation": math.sqrt(d / n) if n else None,
                    "shareAboveThreshold": above_thr / n if n and thr is not None else None})
    return {"edges": edges, "ticks": ed["ticks"], "series": out, "threshold": thr}


# --- uncertainty engine ---

def _simulate(fields: list[str], plan: dict, settings: dict, count: int, evaluate) -> dict:
    if isinstance(count, bool) or not isinstance(count, int) or count < 1 or count > 50000:
        raise ValueError("Choose 1–50,000 scenarios.")
    draws = []
    for idx, name in enumerate(fields):
        nxt = sampler(settings["fields"][name], field_seed(settings["seed"], idx))
        draws.append([nxt() for _ in range(count)])
    bounds = [field_bounds(_name(settings, f), _basis_of(settings, f)) for f in fields]
    inf_lo, inf_hi = field_bounds("inflation")
    npf = len(evaluate.portfolios)
    cols = {"nominal": [[] for _ in range(npf)], "real": [[] for _ in range(npf)],
            "volatility": [[] for _ in range(npf)], "sharpe": [[] for _ in range(npf)], "gap": [[]], "ratio": [[]]}
    invalid = higher = valid = 0
    for e in range(count):
        b = [draws[t][e] for t in range(len(fields))]
        if any(b[t] < bounds[t][0] or b[t] > bounds[t][1] for t in range(len(fields))):
            continue
        i, o, s, l, u, d, f, p = b[:8]
        m = f
        if settings["inflationBasis"] == "spread":
            m = d + f
            tol = EPS * (abs(d) + abs(f))
            if m < inf_lo - tol or m > inf_hi + tol:
                continue
        h = basis_cagr({"riskPremium": i}, d) if settings["aBasis"] == "riskPremium" else i
        x = basis_cagr({"riskPremium": s}, d) if settings["bBasis"] == "riskPremium" else s
        if h < -99 or h > 100 or x < -99 or x > 100:
            continue
        res = evaluate({"aCagr": h / 100, "bCagr": x / 100, "aVol": o / 100, "bVol": l / 100, "correlation": u,
                        "cashRate": d / 100, "spread": p / 100, "expense": 0}, b, d)
        if res is None:
            continue
        if res == "invalidCorrelation":
            invalid += 1
            continue
        for k, t in enumerate(res):
            cols["nominal"][k].append(t["cagr"] * 100)
            cols["real"][k].append(math.expm1(t["logGrowth"] - math.log1p(m / 100)) * 100)
            cols["volatility"][k].append(t["volatility"] * 100)
            cols["sharpe"][k].append(math.nan if t["sharpe"] is None else t["sharpe"])
        df = difference(res[0], res[1])
        cols["gap"][0].append(100 * df["cagrDifference"])
        cols["ratio"][0].append(math.nan if df["volatilityRatio"] is None else df["volatilityRatio"])
        if df["cagrDifference"] > 0:
            higher += 1
        valid += 1
    dist = {k: stats([sorted(v for v in arr if math.isfinite(v)) for arr in cols[k]], k) for k in cols}
    out = {"attempted": count, "valid": valid, "higher": higher, "distributions": dist}
    if "cBasis" in settings:
        out["invalidCorrelations"] = invalid
    return out


class _Eval:
    def __init__(self, portfolios, fn):
        self.portfolios, self.fn = portfolios, fn

    def __call__(self, base, draw, cash):
        return self.fn(base, draw, cash)


def uncertainty_two(plan: dict, settings: dict, count: int) -> dict:  # D
    msg = check_settings(settings)
    if msg:
        raise ValueError(msg)
    ps = []
    for p in plan["portfolios"]:
        ex = two_exposures(p)
        lev = ex["a"] + ex["b"]
        ps.append({"weight": ex["a"] / lev if lev > 0 else p["allocation"] / 100, "leverage": lev,
                   "expense": p["expense"] / 100})

    def fn(base, draw, cash):
        out = []
        for p in ps:
            base["expense"] = p["expense"]
            out.append(two_portfolio(base, p["weight"], p["leverage"]))
        return out
    return _simulate(FIELDS_TWO, plan, settings, count, _Eval(ps, fn))


def uncertainty_three(plan: dict, settings: dict, count: int) -> dict:  # L
    msg = check_settings_three(settings)
    if msg:
        raise ValueError(msg)
    ps = [{"exposures": three_exposures(p), "expense": p["expense"] / 100} for p in plan["portfolios"]]

    def fn(base, draw, cash):
        a, o, s, u = draw[8], draw[9] / 100, draw[10], draw[11]
        d = basis_cagr({"riskPremium": a}, cash) if settings["cBasis"] == "riskPremium" else a
        if d < -99 or d > 100:
            return None
        if not corr_valid(base["correlation"], s, u):
            return "invalidCorrelation"
        p = {**base, "cCagr": d / 100, "cVol": o, "correlationAC": s, "correlationBC": u}
        out = []
        for e in ps:
            p["expense"] = e["expense"]
            out.append(three_portfolio(p, e["exposures"]))
        return out
    return _simulate(FIELDS_THREE, plan, settings, count, _Eval(ps, fn))
