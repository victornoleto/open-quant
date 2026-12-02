"""S&P 500 Fair Value Calculator: DCF of the index over operating EPS.

The valuation core, the sensitivity grid and the live inputs (with `sp500_market`). The order of operations
follows JavaScript number semantics so that results match a browser implementation digit for digit:
`(100+t)/100`, `t/100*e`, `**-b`, `toFixed(12)`/`toFixed(8)`. `None` stands for `null`.

"""

from __future__ import annotations

import math

from oq_tools.valuation import sp500_market as mk

INF = math.inf
EPS_52 = 2.0**-52
DEFAULTS = {"years": 5, "growth": 6, "estimateConversion": 70, "growthConversion": 75,  # wS
            "terminalConversion": 85, "premium": 5}
DEFAULT_PATHS = {"growth": "linear", "conversions": "linear", "premiums": "linear"}  # TS


# --- arithmetic with JS semantics ---


def _div(a: float, b: float) -> float:
    if b == 0:
        return math.nan if a == 0 or a != a else math.copysign(INF, a) * math.copysign(1, b)
    return a / b


def _pow(a: float, b: float) -> float:
    try:
        return math.pow(a, b)
    except OverflowError:
        return INF
    except ValueError:
        return math.nan


def _fixed(x: float, digits: int) -> float:  # Number(x.toFixed(digits))
    return float(f"{x:.{digits}f}")


def _g(x):  # non-finite becomes null
    return x if mk.finite(x) else None


def _positive(x):  # Ae
    return _g(x) if x is not None and x > 0 else None


def _rate_ok(x) -> bool:  # rate above −100%
    return mk.finite(x) and x > -100


def _add_rate(base: float, premium) -> float | None:  # 10Y + premium (≥ 0), with sum > −100
    if premium is None or not mk.finite(base) or not premium >= 0:
        return None
    s = base + premium
    return s if _rate_ok(s) else None


def _conversion(eps, pct):  # cash = conversion/100 × EPS
    return None if eps is None or pct is None or not mk.finite(pct) or pct < 0 or pct > 100 else _g(pct / 100 * eps)


def _grow(eps, g):  # q
    return None if eps is None or g is None or not _rate_ok(g) else _g(eps * ((100 + g) / 100))


def _lerp(a, b, n: int, count: int):  # from `a` (n = 0) to `b` (n = count − 1) in equal steps
    if a is None or not mk.finite(a):
        return None
    if n == count - 1:
        return b
    if n == 0:
        return a
    return None if b is None else a + (b - a) * (n / (count - 1))


def _path(values: list, mode, n: int, years: int):  # linear path between the 1st growth year and the terminal one
    return values[n] if n < 3 or mode != "linear" else _lerp(values[3], values[3 + years], n - 3, years)


def _terminal(base, r, g):  # perpetuity value; null if r − g ≤ 2⁻⁵²·max
    if base is None or r is None or not _rate_ok(g):
        return None
    d = r - g
    return None if d <= EPS_52 * max(abs(r), abs(g)) else _g(base * ((100 + g) / d))


def _at(values: list, i: int):
    return values[i] if 0 <= i < len(values) else None


def valuation(plan: dict, day: int, treasury: float, price: float) -> dict:  # Be
    """Worksheet rows, fair value, upside and implied return/growth/premium.

    `plan = {paths, years, growth, terminalGrowth, eps[3], conversions[years+4], premiums[years+4]}`; `day` in days
    since the epoch; `treasury` and `price` are the 10Y (%) and the index level."""
    res = {"rows": [], "error": "", "fair": None, "upside": None, "explicitPV": None, "terminalPV": None,
           "impliedGrowth": None, "impliedReturn": None, "impliedPremium": None, "discountedTerminalBase": None}
    if not mk.finite(day) or not float(day).is_integer():
        res["error"] = "A valid valuation date is required."
        return res
    day = int(day)
    year = mk.date_of(day).year
    end = mk.utc_day(year, 11, 31)
    prev_end = mk.utc_day(year - 1, 11, 31)
    frac = (end - day) / (end - prev_end)
    years = plan["years"]
    years_ok = mk.finite(years) and float(years).is_integer() and 0 <= years <= 20
    if not years_ok:
        res["error"] = "Choose a whole number of growth years from 0 to 20."
    years = int(years) if years_ok else 0
    paths = plan.get("paths") or {}
    n_rows = 3 + years
    disc: float | None = 1
    pv_sum: float | None = 0 if years_ok else None
    prev_eps = None
    for t in range(n_rows):
        y = year + t
        g = (_lerp(plan["growth"], plan["terminalGrowth"], t - 3, plan["years"])
             if t >= 3 and paths.get("growth") == "linear" else plan["growth"])
        eps = _positive(_at(plan["eps"], t)) if t < 3 else _grow(prev_eps, g)
        conv = _path(plan["conversions"], paths.get("conversions"), t, plan["years"])
        prem = _path(plan["premiums"], paths.get("premiums"), t, plan["years"])
        if eps is None and not res["error"]:
            res["error"] = (f"Enter a positive annual EPS estimate for {y}." if t < 3
                            else "Enter an annual growth rate above −100% that produces finite EPS.")
        growth = _g((eps / prev_eps - 1) * 100) if eps is not None and prev_eps is not None else None
        cash = _conversion(eps, conv)
        if cash is None and not res["error"]:
            res["error"] = f"Enter a conversion from 0% to 100% for {y}."
        rate = _add_rate(treasury, prem)
        if rate is None and not res["error"]:
            res["error"] = (f"Check the Treasury yield and nonnegative premium for {y}. "
                            "Their sum must exceed −100%.")
        k = 1 if t else frac
        remaining = None if cash is None else _g(cash * k)
        disc = _g(disc * _pow((100 + rate) / 100, -k)) if disc is not None and rate is not None else None
        pv = _g(remaining * disc) if remaining is not None and disc is not None else None
        pv_sum = _g(pv_sum + pv) if pv_sum is not None and pv is not None else None
        res["rows"].append({"year": y, "terminal": False, "eps": eps, "growth": growth, "conversion": conv,
                            "premium": prem, "cash": cash, "remainingCash": remaining, "rate": rate, "pv": pv,
                            "openingFairValue": None})
        prev_eps = eps
    res["explicitPV"] = pv_sum
    t_prem = _at(plan["premiums"], n_rows)
    t_rate = _add_rate(treasury, t_prem)
    t_g = plan["terminalGrowth"]
    t_conv = _at(plan["conversions"], n_rows)
    t_cash0 = _conversion(prev_eps, t_conv)
    if t_cash0 is None and not res["error"]:
        res["error"] = "Enter a terminal conversion from 0% to 100%."
    if t_rate is None and not res["error"]:
        res["error"] = ("Check the Treasury yield and nonnegative terminal premium. "
                        "Their sum must exceed −100%.")
    base = _g(t_cash0 * disc) if t_cash0 is not None and disc is not None else None
    res["discountedTerminalBase"] = base
    t_eps = _grow(prev_eps, t_g)
    t_cash = _conversion(t_eps, t_conv)
    t_pv = _terminal(base, t_rate, t_g)
    res["rows"].append({"year": year + n_rows, "terminal": True, "eps": t_eps, "growth": t_g if _rate_ok(t_g) else None,
                        "conversion": t_conv, "premium": t_prem, "rate": t_rate, "cash": t_cash,
                        "remainingCash": t_cash, "pv": t_pv, "openingFairValue": None})
    res["terminalPV"] = t_pv
    if t_pv is None and not res["error"]:
        res["error"] = "Terminal growth must exceed −100% and be below the terminal cost of equity."
    if pv_sum is not None and t_pv is not None and t_eps is not None:
        res["fair"] = _g(pv_sum + t_pv)
    if res["fair"] is None:
        if not res["error"]:
            res["error"] = "The assumptions exceed the numerical range."
    else:
        opening = _terminal(t_cash0, t_rate, t_g)
        res["rows"][n_rows]["openingFairValue"] = opening
        for t in range(n_rows - 1, 0, -1):
            r = res["rows"][t]
            opening = (_g((r["cash"] + opening) / ((100 + r["rate"]) / 100))
                       if opening is not None and r["cash"] is not None and r["rate"] is not None else None)
            r["openingFairValue"] = opening
        res["rows"][0]["openingFairValue"] = res["fair"]
    if res["fair"] is not None and mk.finite(price) and price > 0:
        res["upside"] = _g((res["fair"] / price - 1) * 100)
    if years_ok:
        res["impliedReturn"] = implied_return(res["rows"], frac, price)
    if res["impliedReturn"] is not None:
        res["impliedPremium"] = _g(res["impliedReturn"] - treasury)
    if t_prem is not None:
        res["impliedGrowth"] = implied_growth(res, treasury, t_prem, price)
    return res


def implied_return(rows: list[dict], frac: float, price: float) -> float | None:  # ze
    """Yearly return (CAGR) that equates present value and price: bisection normalized by the largest flow."""
    last = rows[-1]
    cash = [r["remainingCash"] for r in rows[:-1]]
    if not mk.finite(price) or price <= 0 or last["cash"] is None or last["growth"] is None \
            or any(c is None for c in cash):
        return None
    top = max(price, last["cash"], *cash)
    flows = [c / top for c in cash]
    term = last["cash"] / top
    target = price / top
    if not target or (not term and not any(f > 0 for f in flows)):
        return None
    g = last["growth"]
    floor_ = g if term > 0 else -100

    def pv(e: float) -> float:
        n = 1 + e / 100
        acc = _div(term, (e - g) / 100) if term > 0 else 0
        for i in range(len(flows) - 1, 0, -1):
            acc = (flows[i] + acc) / n
        return _div(flows[0] + acc, _pow(n, frac))

    if floor_ < 0 and pv(0) == target:
        return 0
    lo = floor_
    hi = float(max(10, lo + max(1, abs(lo) * 0.1)))  # float: the doubling below must reach Infinity, as in JS
    while math.isfinite(hi) and pv(hi) > target:
        lo = hi
        hi *= 2
    if not math.isfinite(hi):
        return None
    while True:
        mid = lo + (hi - lo) / 2
        if mid == lo or mid == hi:
            break
        v = pv(mid)
        if v == target:
            return mid
        if v > target:
            lo = mid
        else:
            hi = mid
    hi_err = abs(_div(pv(hi), target) - 1)
    lo_err = abs(_div(pv(lo), target) - 1) if lo > floor_ else INF
    if min(lo_err, hi_err) > 1e-8:
        return None
    return lo if lo_err < hi_err else hi


def implied_growth(res: dict, treasury: float, premium, price: float) -> float | None:  # Re
    """Terminal growth that justifies the price (closed form, with the explicit value fixed)."""
    base = res["discountedTerminalBase"]
    rate = _add_rate(treasury, premium)
    if (res["explicitPV"] is None or base is None or base <= 0 or rate is None or not mk.finite(price)
            or price <= res["explicitPV"]):
        return None
    rest = price - res["explicitPV"]
    scale = max(rest, base)
    c, l = base / scale, rest / scale
    u = (l * rate - 100 * c) / (l + c)
    return u if _rate_ok(u) and u < rate else None


# --- sensitivity ---


def spread_columns(growth: float, treasury: float) -> dict:  # 11 points within ±limit, plus the base spread
    base = _fixed(growth - treasury, 12)
    limit = max(1, math.ceil(abs(base)))
    pts = [_fixed((t - 5) / 5 * limit, 12) for t in range(11)]
    return {"baseSpread": base, "limit": limit, "columns": sorted({*pts, base})}


def value_at(res: dict, treasury: float, growth: float, premium: float) -> float | None:  # Le
    rate = _add_rate(treasury, premium)
    term = _terminal(res["discountedTerminalBase"], rate, growth)
    return None if res["explicitPV"] is None or term is None else _g(res["explicitPV"] + term)


def premium_step(p: float) -> float:  # S
    return max(0.5, 10.0 ** (math.floor(math.log10(abs(p))) - 1)) if p else 0.5


def premium_axis(p: float, half: int = 6, lo: float = 0) -> list[float]:  # 2·half+1 premiums, cut at `lo`
    step = premium_step(p)
    return sorted({p if o == 0 else min(1.7976931348623157e308, max(lo, _fixed(p + o * step, 8)))
                   for o in range(-half, half + 1)})


def sensitivity(res: dict, treasury: float, growth: float, premium: float) -> dict:
    """Table grid: rows = premiums (highest to lowest), columns = terminal growth (10Y + spread)."""
    cols = spread_columns(growth, treasury)
    growths = [growth if c == cols["baseSpread"] else treasury + c for c in cols["columns"]]
    premiums = premium_axis(premium)
    return {"ie": cols, "growths": growths, "premiums": premiums, "step": premium_step(premium),
            "grid": [[value_at(res, treasury, g, p) for g in growths] for p in reversed(premiums)]}


def forecast_rows(history: list[dict], rows: list[dict], first_growth) -> list[dict]:  # series of the charts
    out = [{**h, "openingFairValue": None} for h in history]
    out += [{"year": r["year"], "eps": r["eps"], "growth": first_growth if i == 0 else r["growth"],
             "openingFairValue": r["openingFairValue"]} for i, r in enumerate(rows)]
    last = rows[-1] if rows else None
    if last is not None and last["terminal"]:
        g = last["growth"]
        for t in range(1, 4):
            prev = out[-1]
            out.append({"year": last["year"] + t, "eps": _grow(prev["eps"], g), "growth": g,
                        "openingFairValue": _grow(prev["openingFairValue"], g)})
    return out


def annual_growth(eps, prior):  # growth over the previous year's reported EPS
    return 100 * (eps / prior - 1) if eps is not None and prior is not None and prior > 0 else None


def history_rows(annual: dict[int, float], year: int) -> list[dict]:
    """The 2 yearly reported EPS before the valuation year ("historical" rows of the worksheet)."""
    return [{"year": y, "eps": annual.get(y), "growth": annual_growth(annual.get(y), annual.get(y - 1))}
            for y in (year - 2, year - 1)]


# --- plan and live inputs ---


def default_plan(forecasts: dict[int, dict], today: int, treasury: float) -> dict:
    """The default plan: EPS of the first 3 forecasts, 70%/75%/85% conversion, 5% premium,
    terminal growth = 10Y."""
    d = DEFAULTS
    year = mk.date_of(today).year
    eps = [forecasts[year + e]["value"] if year + e in forecasts else None for e in range(3)]
    return {"paths": dict(DEFAULT_PATHS), "years": d["years"], "growth": d["growth"], "terminalGrowth": treasury,
            "eps": eps,
            "conversions": [d["estimateConversion"]] * 3 + [d["growthConversion"]] * d["years"]
            + [d["terminalConversion"]],
            "premiums": [d["premium"]] * (d["years"] + 4)}


def _market_state(snap: dict, fallback: dict) -> dict:  # Gt
    if not isinstance(snap, dict):
        raise ValueError("Missing market snapshot")
    daily = {k: {"day": mk.parse_day(fallback[k]["date"]), "value": fallback[k]["value"]} for k in ("close", "treasury")}
    for o in mk.parse_snapshot(snap):
        if o["series"] in daily and o["date"] >= mk.iso(daily[o["series"]]["day"]):
            daily[o["series"]] = {"day": mk.parse_day(o["date"]), "value": o["value"]}
    return {"daily": daily, "annual": mk.parse_annual_estimates(snap), "quotes": snap.get("quotes"),
            "receipts": snap.get("dailyRetrievals"), "readAt": snap.get("readAt") or 0,
            "fallback": bool(snap.get("fallback"))}


def live_inputs(fallback: dict, publication: dict | None, snapshot: dict | None, now_ms: float) -> dict:
    """Live inputs: the built-in fallback, the published data and the fetched snapshot, in that order of
    precedence. Returns today's day (NY), forecasts per year and price/10Y (a valid quote from
    `quotes` or the last observation, with the time it was received)."""
    state = _market_state(publication or {"version": 1, "observations": []}, fallback)
    if snapshot is not None:
        new = _market_state(snapshot, fallback)
        if new["readAt"] >= state["readAt"]:
            if new["fallback"] and state["readAt"] > 0:
                for k in ("close", "treasury"):
                    if new["daily"][k]["day"] <= state["daily"][k]["day"]:
                        new["daily"][k] = state["daily"][k]
                merged: dict[str, dict] = {}
                for e in [*new["annual"], *state["annual"]]:
                    merged[f"{e['year']}/{e['day']}"] = e
                new["annual"] = list(merged.values())
            state = new
    today = mk.ny_day(now_ms)
    base = mk.parse_annual_estimates({"annualEstimates": fallback["annualEstimates"]})
    forecasts: dict[int, dict] = {}
    for e in [*base, *state["annual"]]:
        cur = forecasts.get(e["year"])
        if e["day"] <= today and (not cur or e["day"] >= cur["day"]):
            forecasts[e["year"]] = e

    def pick(key: str, symbol: str) -> dict:
        ref = state["daily"][key]
        q = mk.live_quote(state["quotes"], symbol, ref, now_ms)
        if q is not None:
            return q
        out = dict(ref)
        got = mk.receipt_time(state["receipts"], key, ref)
        if got is not None:
            out["retrievedAt"] = got
        return out

    return {"today": today, "forecasts": list(forecasts.values()), "price": pick("close", "^GSPC"),
            "treasury": pick("treasury", "^TNX")}
