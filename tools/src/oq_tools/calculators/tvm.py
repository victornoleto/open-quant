"""TVM Surface: surface of feasible combinations of initial value, final value, CAGR, contribution and years.

Rules:
- final value = start·(1+CAGR)^years + contribution·((1+CAGR)^years − 1)/i, with i = (1+CAGR)^(1/f) − 1 (f a year);
  a contribution at the start of the period multiplies the annuity by (1+i);
- X = YEARS is sampled at the step of one contribution period (1/12 for monthly), from x_min to x_max; another X uses
  x_samples linear points;
- a point is valid when the solved Y falls inside [y_min, y_max]; points_total counts every candidate.
Y = END is closed-form; the other Y are solved by bisection.
"""

from __future__ import annotations

import numpy as np

from oq_tools.core.validate import reject_unsupported
from oq_tools.core.validate import checked

PERIODS = {"MONTHLY": 12, "QUARTERLY": 4, "SEMIANNUALLY": 2, "ANNUALLY": 1, "YEARLY": 1, "WEEKLY": 52}
VARS = {"START": "start", "END": "end", "CAGR": "cagr", "CONTRIBUTION": "contribution", "YEARS": "years"}


def future_value(start: float, cagr: float, contribution: float, years: float, f: int, begin: bool) -> float:
    growth = (1 + cagr) ** years
    i = (1 + cagr) ** (1 / f) - 1
    annuity = years * f if i == 0 else (growth - 1) / i
    return start * growth + contribution * annuity * ((1 + i) if begin else 1)


def _solve(var: str, values: dict, f: int, begin: bool, lo: float, hi: float) -> float | None:
    """Solves `var` so that the final value matches values['end']. END is direct; the rest by bisection."""
    if var == "end":
        return future_value(values["start"], values["cagr"], values["contribution"], values["years"], f, begin)
    gap = lambda x: future_value(**{**{k: values[k] for k in ("start", "cagr", "contribution", "years")}, var: x},
                                 f=f, begin=begin) - values["end"]
    a, b = gap(lo), gap(hi)
    if np.sign(a) == np.sign(b):
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        m = gap(mid)
        if np.sign(m) == np.sign(a):
            lo, a = mid, m
        else:
            hi = mid
    return (lo + hi) / 2


@checked
def run(body: dict) -> dict:
    f = PERIODS[body.get("contribution_frequency", "MONTHLY")]
    begin = body.get("contribution_timing", "END") == "BEGIN"
    xv, yv, cv = VARS[body["x_var"]], VARS[body["y_var"]], VARS.get(body.get("c_var") or "", None)
    x_lo, x_hi, y_lo, y_hi = body["x_min"], body["x_max"], body["y_min"], body["y_max"]
    if xv == "years":
        n = int(round((x_hi - x_lo) * f))
        xs = x_lo + np.arange(n + 1) / f
    else:
        xs = np.linspace(x_lo, x_hi, body.get("x_samples", 200))
    reject_unsupported("tvm", body, {"sample_min": None, "sample_max": None})
    if cv and not body.get("c_levels"):
        raise NotImplementedError("tvm: color levels derived from c_samples are not supported; pass c_levels")
    levels = body.get("c_levels") or [None]
    base = {v: body[v] for v in ("start", "end", "cagr", "contribution", "years")}
    series, valid, total = [], 0, 0
    for c in levels:
        pts = []
        for x in xs:
            vals = {**base, xv: float(x), **({cv: c} if cv else {})}
            y = _solve(yv, vals, f, begin, y_lo, y_hi)
            total += 1
            if y is not None and y_lo <= y <= y_hi:
                pts.append([float(x), float(y)])
        valid += len(pts)
        series.append({"c_value": c, "points": pts})
    return {"x_var": body["x_var"], "y_var": body["y_var"], "c_var": body.get("c_var"), "solved_var": "Y",
            "points_total": total, "points_valid": valid, "points_invalid": total - valid,
            "x_range": [x_lo, x_hi], "y_range": [y_lo, y_hi],
            "c_range": [min(levels), max(levels)] if cv else None, "series": series, "errors": []}
