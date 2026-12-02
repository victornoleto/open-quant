"""Bond ETF Calculator.

Simulates a bond fund that rolls every month (monthly reinvestment, yearly expense, bond-equivalent semiannual
yields): month return = previous yield/12 + price change from duration, in
log. The yield goes from `start` to `end` along a path (linear, delayed, early, or a temporary sine-shaped rise/
fall); `scenario` returns the CAGR of each path and the range [lower, upper]. The grid crosses starting yield
(or years) × ending yield, 17×17 (or 50×17 in `fixed-start`). `run(draft)` takes the form draft.
"""

from __future__ import annotations

import math

# Fund presets: id → (average maturity in years, mode, expense % a year).
PRESETS = {"TLT": (25.72, "coupon", 0.15), "IEF": (8.29, "coupon", 0.15), "IEI": (4.67, "coupon", 0.15),
           "SHY": (1.89, "coupon", 0.15), "ZROZ": (27.42, "zero", 0.15)}

LIMITS = {"years": (1, 50), "maturity": (1, 50), "expense": (0, 1), "fixedStartingYield": (0, 8), "yield": (0, 20)}

PATH_LABELS = {"linear": "Linear", "delayed": "Delayed", "early": "Early", "rise": "Temporary rise",
               "fall": "Temporary fall"}


def _check(label: str, x: float, rng: tuple) -> None:  # H
    if not math.isfinite(x) or x < rng[0] or x > rng[1]:
        raise ValueError(f"{label} must be between {rng[0]} and {rng[1]}.")


def _annuity(e: float, t: float, n: float, r: float) -> float:  # U
    """Present value of `e` whole coupons plus the fraction `t` of the next, at the monthly log rate `r`."""
    if n == 0:
        return e + t
    i = -math.expm1(-e * r) / n
    return i if t == 0 else i + t * math.exp(-(e + 1) * r)


def cagr_path(assump: dict, start: float, yield_at) -> float:  # G
    """CAGR (%) of the monthly fund; `yield_at(m)` is the yield (fraction) of month m = 1..12·years."""
    years, mat, exp, mode = assump["years"], assump["maturity"], assump["expense"], assump["mode"]
    o = 12 * years
    s = math.floor(2 * mat)
    c = 2 * mat - s
    prev = start / 200
    u = math.log1p(prev)
    d = o * math.log1p(-exp / 1200)
    for m in range(1, o + 1):
        n = yield_at(m)
        i = math.log1p(n)
        d += i / 6
        if mode == "zero":
            d += 2 * mat * (u - i)
        else:
            d += math.log1p((prev - n) * _annuity(s, c, n, i))
        prev, u = n, i
    return 100 * math.expm1(d / years)


def linear_cagr(assump: dict, start: float, end: float) -> float:  # W
    y = assump["years"]
    _check("Holding period", y, LIMITS["years"])
    if int(y) != y:
        raise ValueError("Holding period must be a whole year.")
    _check("Target maturity", assump["maturity"], LIMITS["maturity"])
    _check("Annual expense", assump["expense"], LIMITS["expense"])
    _check("Starting yield", start, LIMITS["yield"])
    _check("Ending yield", end, LIMITS["yield"])
    if assump["mode"] not in ("coupon", "zero"):
        raise ValueError("Choose coupon or zero-coupon.")
    s = 12 * y
    return cagr_path(assump, start, lambda m: (start * (s - m) + end * m) / (200 * s))


def _feasible(e: float, t: float, n: float) -> bool:  # ve
    """Does the sine of amplitude n between the yields e → t stay inside [0, 20]?"""
    r = abs(n)
    i = abs(t - e)
    a = i / math.pi
    if r <= a:
        return True
    o = LIMITS["yield"][1] - max(e, t) if n > 0 else min(e, t) - LIMITS["yield"][0]
    if o == 0:
        return False
    s = math.acos(a / r)
    return r * math.sin(s) <= o + (s / math.pi) * i


def scenario(assump: dict, start: float, end: float, excursion: float | None = None) -> dict:  # K
    base = linear_cagr(assump, start, end)
    if excursion is not None and (not math.isfinite(excursion) or excursion < 0):
        raise ValueError("Excursion must be a finite, nonnegative number of percentage points.")
    a = assump["years"] * 12
    o = end - start
    s = (start + end) / 2

    def along(f) -> float:  # c
        return cagr_path(assump, start, lambda m: (end if m == a else f(m / a)) / 200)

    paths = [
        {"path": "linear", "average": s, "cagr": base},
        {"path": "delayed", "average": start + o / 4, "cagr": base if o == 0 else along(lambda e: start + o * e ** 3)},
        {"path": "early", "average": end - o / 4,
         "cagr": base if o == 0 else along(lambda e: start + o * (1 - (1 - e) ** 3))},
    ]
    if excursion is not None:
        for name in ("rise", "fall"):
            amp = excursion if name == "rise" else -excursion
            u = base
            if amp != 0:
                u = along(lambda e, amp=amp: start + o * e + amp * math.sin(math.pi * e)) \
                    if _feasible(start, end, amp) else None
            paths.append({"path": name, "average": s + (2 / math.pi) * amp, "cagr": u})
    lo = hi = base
    for p in paths:
        if p["cagr"] is not None:
            lo, hi = min(lo, p["cagr"]), max(hi, p["cagr"])
    return {"base": base, "lower": lo, "upper": hi, "width": hi - lo,
            "lowerPaths": [p["path"] for p in paths if p["cagr"] == lo],
            "upperPaths": [p["path"] for p in paths if p["cagr"] == hi], "paths": paths}


def preset(pid: str) -> dict:  # q
    if pid in PRESETS:
        m, mode, exp = PRESETS[pid]
        return {"preset": pid, "mode": mode, "maturity": m, "expense": exp}
    mode = "zero" if pid == "custom-zero" else "coupon"
    return {"preset": pid, "mode": mode, "maturity": 25 if mode == "zero" else 10, "expense": 0}


def default_draft() -> dict:  # J
    return {**preset("TLT"), "analysisMode": "fixed-horizon", "startingYield": 4, "includeTemporary": False,
            "excursionSize": 1, "years": 5, "startMin": 0, "startMax": 8, "endMin": 0, "endMax": 8}


def _num(x) -> float:  # Y
    if isinstance(x, bool):
        return math.nan  # typeof true != number|string
    if isinstance(x, (int, float)):
        return x
    if isinstance(x, str) and x.strip():
        try:
            return float(x)
        except ValueError:
            return math.nan
    return math.nan


def resolve(e: dict) -> dict:  # be
    """Draft → calculation inputs (with the validation errors and the fallback defaults)."""
    mode = e["mode"]
    n, r, i = _num(e["years"]), _num(e["startingYield"]), _num(e["excursionSize"])
    a = math.isfinite(i) and i >= 0
    o, s = _num(e["maturity"]), _num(e["expense"])
    c, l, u, d = (_num(e[k]) for k in ("startMin", "startMax", "endMin", "endMax"))
    errs = []
    if e["includeTemporary"] and not a:
        errs.append("Enter a nonnegative excursion size in percentage points.")

    def within(x, rng):
        return math.isfinite(x) and rng[0] <= x <= rng[1]

    m = math.isfinite(n) and n == int(n) and within(n, LIMITS["years"])
    h = within(r, LIMITS["fixedStartingYield"])
    if e["analysisMode"] == "fixed-start" and not h:
        errs.append("Enter a starting yield from 0% to 8%.")
    if e["analysisMode"] == "fixed-horizon" and not m:
        errs.append("Enter a whole investment horizon from 1 to 50 years.")
    if not within(o, LIMITS["maturity"]):
        errs.append("Enter an average maturity from 1 to 50 years.")
    if not within(s, LIMITS["expense"]):
        errs.append("Enter an annual expense ratio from 0% to 1%.")
    for label, lo, hi in (("Starting", c, l), ("Ending", u, d)):
        if not within(lo, LIMITS["yield"]) or not within(hi, LIMITS["yield"]) or hi - lo < 0.999999999999:
            errs.append(f"{label} yields must be between 0% and 20%, with a span of at least 1 percentage point.")
    fixed_start = e["analysisMode"] == "fixed-start"
    return {"assumptions": {"years": 5 if (not m and fixed_start) else n, "maturity": o, "expense": s, "mode": mode},
            "startingYield": 4 if (not h and e["analysisMode"] == "fixed-horizon") else r,
            "fixedStart": r if fixed_start else None, "excursion": i if e["includeTemporary"] else None,
            "excursionSize": i if a else 1, "startMin": c, "startMax": l, "endMin": u, "endMax": d, "errors": errs}


def axis(lo: float, hi: float) -> list[float]:  # X
    return [hi if k == 16 else lo + ((hi - lo) * k) / 16 for k in range(17)]


YEAR_AXIS = list(range(LIMITS["years"][0], LIMITS["years"][1] + 1))


def grid(r: dict) -> dict | None:  # Z
    if r["errors"]:
        return None
    xs = axis(r["startMin"], r["startMax"]) if r["fixedStart"] is None else YEAR_AXIS
    cols = [({"start": x, "years": r["assumptions"]["years"]} if r["fixedStart"] is None
             else {"start": r["fixedStart"], "years": x}) for x in xs]
    ends = axis(r["endMin"], r["endMax"])
    scen = [[scenario({**r["assumptions"], "years": c["years"]}, c["start"], end, r["excursion"]) for c in cols]
            for end in ends]
    return {"xAxis": xs, "columns": cols, "ends": ends, "scenarios": scen,
            "values": [[s["base"] for s in row] for row in scen]}


def run(draft: dict) -> dict | None:
    return grid(resolve(draft))
