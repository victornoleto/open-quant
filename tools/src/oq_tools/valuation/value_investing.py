"""Value Investing DCF.

Two kinds of content. **Company data** (the input, supplied by the caller): financial statements (`statements`),
daily prices (`daily`), `summary`, `share_counts`, `definitions` and the list of `research.metrics`. **Computed**:
derived here from that data: `valuation` (DCF, sensitivity, timing), `research.reverse_dcf`,
`research.periods` (TTM rows and the 28 `derived` metrics), `projection` of the operating model and `fcf_source`.

`company_from_response(resp)` strips everything computed from a full response and returns the "company" (the input of `run`).
`run(body, company)` returns the whole response (company + computed parts).
"""

from __future__ import annotations

import copy
import json
from datetime import date, timedelta

from oq_tools.core import market
from oq_tools.core.validate import checked

NOTES_TIMING = [
    "Valuation happens at the close of the chosen date: cash flows up to that day are left out, and the next one "
    "counts only for the days still ahead of it.",
    "Discounting counts calendar days within each fiscal period. Each year's WACC applies to the partial period first "
    "and then to every full year after it; the terminal value shares that running divisor.",
    "The chosen date moves the cash-flow schedule only; the data are not re-read as of that date. Cash, debt and "
    "share count stay at their reported dates, with no roll-forward of the balance sheet.",
]
GROWTH_RANGE = (-50, 50)  # search range of the reverse DCF, in % (returned as growth_low/growth_high)
# Per-year fields of a statement that become a sum in the TTM (flows) or have no value (per share / averages).
TTM_NULL = {"eps", "epsDil", "shareswa", "shareswaDil"}

_COMPUTED_TOP = ("valuation", "valuation_unavailable_reason", "fcf_source", "projection",
                 "projection_unavailable_reason")


def company_from_response(resp: dict) -> dict:
    """A full response without the computed parts: the input of `run`."""
    co = copy.deepcopy(resp)
    for k in _COMPUTED_TOP:
        co.pop(k, None)
    co["research"].pop("periods", None)
    co["research"].pop("reverse_dcf", None)
    return co


# ---------------------------------------------------------------------------------------------------------------
# datas

def _d(s: str) -> date:
    return date.fromisoformat(s)


def add_years(s: str, n: int) -> str:
    """Adds years and clamps the day to the end of the month (Feb 29 → Feb 28)."""
    d = _d(s)
    y = d.year + n
    nxt = date(y + (d.month == 12), d.month % 12 + 1, 1)
    return date(y, d.month, min(d.day, (nxt - timedelta(days=1)).day)).isoformat()


def _days(a: str, b: str) -> int:
    return (_d(b) - _d(a)).days


# ---------------------------------------------------------------------------------------------------------------
# statements: TTM rows and FCFF base

def _quarters(statements: list[dict]) -> list[dict]:
    return sorted((s for s in statements if s["quarter"] != 0), key=lambda s: s["date"])


def _annuals(statements: list[dict]) -> list[dict]:
    return sorted((s for s in statements if s["quarter"] == 0), key=lambda s: s["date"])


def _consecutive(qs: list[dict]) -> bool:
    """Four consecutive fiscal quarters: (year, quarter) advances one at a time."""
    idx = [q["year"] * 4 + q["quarter"] for q in qs]
    return idx == list(range(idx[0], idx[0] + len(idx)))


def _kinds(definitions: list[dict], codes: list[str]) -> dict[str, str]:
    """`flow` (sum in the TTM), `balance` (last quarter) or `none` (no TTM) per raw code."""
    stype = {d["code"]: d["statement_type"] for d in definitions}
    out = {}
    for c in codes:
        t = stype.get(c)
        out[c] = ("none" if c in TTM_NULL else "flow" if t in ("incomeStatement", "cashFlow")
                  else "balance" if t == "balanceSheet" else "none")
    return out


def _ttm_values(qs: list[dict], codes: list[str], kinds: dict[str, str]) -> dict:
    out = {}
    for c in codes:
        vs = [q["values"].get(c) for q in qs]
        k = kinds[c]
        if k == "balance":
            out[c] = vs[-1]
        elif k == "flow" and all(v is not None for v in vs):
            out[c] = sum(vs)
        else:
            out[c] = None
    return out


def _nwc(v: dict) -> float | None:
    """Operating working capital: (current assets − cash − current investments) − (current liabilities −
    current debt)."""
    keys = ("assetsCurrent", "cashAndEq", "investmentsCurrent", "liabilitiesCurrent", "debtCurrent")
    if any(v.get(k) is None for k in keys):
        return None
    return (v["assetsCurrent"] - v["cashAndEq"] - v["investmentsCurrent"]) - (v["liabilitiesCurrent"] - v["debtCurrent"])


def base_fcf(co: dict, tax_rate: float) -> float | None:
    """Historical FCFF: EBIT·(1−t) + D&A + capex (signed) − Δ operating working capital.

    Flows = sum of the last 4 quarters; Δ working capital = balance of the last quarter minus that of the same
    quarter a year earlier. Only data present in all 4 quarters counts (otherwise None)."""
    qs = _quarters(co["statements"])
    if len(qs) < 5 or not _consecutive(qs[-4:]):
        return None
    last4 = qs[-4:]
    ann = _ttm_values(last4, ["ebit", "depamor", "capex"], {"ebit": "flow", "depamor": "flow", "capex": "flow"})
    if any(v is None for v in ann.values()):
        return None
    prior = [q for q in qs if q["year"] * 4 + q["quarter"] == last4[-1]["year"] * 4 + last4[-1]["quarter"] - 4]
    if not prior:
        return None
    n0, n1 = _nwc(last4[-1]["values"]), _nwc(prior[0]["values"])
    if n0 is None or n1 is None:
        return None
    return ann["ebit"] * (1 - tax_rate / 100) + ann["depamor"] + ann["capex"] - (n0 - n1)


# ---------------------------------------------------------------------------------------------------------------
# research.periods: quarterly / annual rows (copy of the statements), TTM (sum of 4 quarters) and the `derived`
# metrics. Frequency decides which metrics exist (annual/TTM use a 12-month flow and the balance a year earlier).

def _pos(x):
    return x is not None and x > 0


def _div(a, b):
    return a / b if a is not None and _pos(b) else None


def _avg(a, b):
    return (a + b) / 2 if a is not None and b is not None else None


def _resolve_fcf(v: dict) -> tuple[float | None, str]:
    if v.get("freeCashFlow") is not None:
        return v["freeCashFlow"], "reported"
    if v.get("ncfo") is not None and v.get("capex") is not None:
        return v["ncfo"] + v["capex"], "calculated"
    return None, "unavailable"


def _debt(v: dict):
    if v.get("debt") is not None:
        return v["debt"]
    if v.get("debtCurrent") is not None and v.get("debtNonCurrent") is not None:
        return v["debtCurrent"] + v["debtNonCurrent"]
    return None


def _net_debt(v: dict):
    d = _debt(v)
    return d - v["cashAndEq"] if d is not None and v.get("cashAndEq") is not None else None


def _capital(v: dict):
    d = _debt(v)
    if d is None or v.get("equity") is None or v.get("cashAndEq") is None:
        return None
    return d + v["equity"] - v["cashAndEq"]


def _derived(v: dict, freq: str, prior: dict | None, fcf: float | None, tax: float, wacc: float) -> dict:
    """The 28 `derived` metrics of a row. `v` = raw values of the row; `prior` = balance a year earlier
    (annual: previous fiscal year; TTM: same quarter of the previous year; quarterly: not used)."""
    flow12 = freq != "quarterly"
    rev, ncfo, capex = v.get("revenue"), v.get("ncfo"), v.get("capex")
    sbc, ni = v.get("sbcomp"), v.get("netinc")
    nd = _net_debt(v)
    spend = None if capex is None else -capex
    divs = None if v.get("payDiv") is None else -v["payDiv"]
    buy = None if v.get("issrepayEquity") is None else -v["issrepayEquity"]
    uses = spend + divs + buy if None not in (spend, divs, buy) else None
    out = {
        "preferred_fcf": fcf,
        "computed_fcf": ncfo + capex if ncfo is not None and capex is not None else None,
        "fcf_less_sbc": fcf - sbc if fcf is not None and sbc is not None else None,
        "gross_margin_calc": _div(v.get("grossProfit"), rev),
        "operating_margin_calc": _div(v.get("opinc"), rev),
        "net_margin_calc": _div(ni, rev),
        "fcf_margin": _div(fcf, rev),
        "sbc_revenue": _div(sbc, rev),
        "cash_conversion": _div(ncfo, ni),
        "capex_spend": spend, "dividend_spend": divs, "net_buybacks": buy, "cash_uses": uses,
        "cash_surplus": ncfo - uses if ncfo is not None and uses is not None else None,
        "net_debt": nd,
        "net_debt_ebitda": _div(nd, v.get("ebitda")) if flow12 else None,
        "interest_coverage": _div(v.get("ebit"), v.get("intexp")) if flow12 else None,
        "roic_proxy": None, "wacc_assumption": wacc, "roic_spread": None, "roa_calc": None, "roe_calc": None,
        "receivable_days": None, "inventory_days": None, "payable_days": None, "cash_cycle_days": None,
        "fcf_per_share": _div(fcf, v.get("sharesBasic")), "rps_calc": _div(rev, v.get("sharesBasic")),
    }
    if flow12 and prior is not None:
        cap = _avg(_capital(v), _capital(prior))
        if _pos(cap) and v.get("ebit") is not None:
            out["roic_proxy"] = v["ebit"] * (1 - tax) / cap
            out["roic_spread"] = out["roic_proxy"] - wacc
        a_ = _avg(v.get("totalAssets"), prior.get("totalAssets"))
        e_ = _avg(v.get("equity"), prior.get("equity"))
        out["roa_calc"] = ni / a_ if ni is not None and _pos(a_) else None
        out["roe_calc"] = ni / e_ if ni is not None and _pos(e_) else None
        cost = v.get("costRev")
        for key, bal, base in (("receivable_days", "acctRec", rev), ("inventory_days", "inventory", cost),
                               ("payable_days", "acctPay", cost)):
            m = _avg(v.get(bal), prior.get(bal))
            out[key] = 365 * m / base if m is not None and _pos(base) else None
        if None not in (out["receivable_days"], out["inventory_days"], out["payable_days"]):
            out["cash_cycle_days"] = out["receivable_days"] + out["inventory_days"] - out["payable_days"]
    return out


def research_periods(co: dict, body: dict) -> list[dict]:
    codes = [m["code"] for m in co["research"]["metrics"]]
    derived = [m["code"] for m in co["research"]["metrics"] if m.get("derived")]
    raw = [c for c in codes if c not in derived]
    kinds = _kinds(co["definitions"], raw)
    tax, wacc = body["tax_rate"] / 100, body["discount_rate"] / 100
    st = co["statements"]
    qs = _quarters(st)
    rows = []

    def row(freq, rank, src, values, prior, fcf, source):
        d = _derived(values, freq, prior, fcf, tax, wacc)
        vals = {c: values.get(c) for c in raw}
        vals.update({c: d[c] for c in derived})
        rows.append((src["date"], rank, {"frequency": freq, "date": src["date"], "year": src["year"],
                                         "quarter": src["quarter"], "values": vals, "fcf_source": source}))

    ann = _annuals(st)
    for i, a in enumerate(ann):
        f, src = _resolve_fcf(a["values"])
        # previous fiscal year = the annual row dated a year earlier (±10 days: fiscal year ends drift)
        prior = next((p["values"] for p in ann if p["year"] == a["year"] - 1), None)
        row("annual", 0, a, a["values"], prior, f, src)
    for i, q in enumerate(qs):
        f, src = _resolve_fcf(q["values"])
        row("quarterly", 1, q, q["values"], None, f, src)
        w = qs[max(0, i - 3): i + 1]
        if len(w) == 4 and _consecutive(w):
            tv = _ttm_values(w, raw, kinds)
            res = [_resolve_fcf(x["values"]) for x in w]
            ok = all(r[0] is not None for r in res)
            srcs = {r[1] for r in res}
            source = "unavailable" if not ok else srcs.pop() if len(srcs) == 1 else "mixed"
            prior = next((p["values"] for p in qs if p["year"] * 4 + p["quarter"] == q["year"] * 4 + q["quarter"] - 4),
                         None)
            row("ttm", 2, q, tv, prior, sum(r[0] for r in res) if ok else None, source)
        else:
            tv = {c: (q["values"].get(c) if kinds[c] == "balance" else None) for c in raw}
            row("ttm", 2, q, tv, None, None, "unavailable")
    rows.sort(key=lambda r: (r[0], r[1]))
    return [r[2] for r in rows]

# ---------------------------------------------------------------------------------------------------------------
# Operating model (`forecast_model: "operating"`): FCFF = NOPAT − reinvestment, year by year. `period_metrics` and
# `extend_periods` build the per-period metrics and the years beyond the horizon.

def _num(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float("inf") else None


def _ratio(a, b):
    """a/b when b > 0."""
    return _num(a / b) if a is not None and b is not None and b > 0 else None


def _per_share(row: dict, shares) -> None:
    """Rounds a ratio for display."""
    row["shares"] = shares
    for out, src in (("revenue_per_share", "revenue"), ("nopat_per_share", "nopat"),
                     ("operating_profit_per_share", "operating_income"), ("fcff_per_share", "free_cash_flow"),
                     ("reinvestment_per_share", "net_reinvestment")):
        row[out] = _ratio(row.get(src), shares)


def period_metrics(row: dict, prev: dict, beginning_capital, shares, cost_of_capital) -> None:
    """ROIC, spread, economic profit, turnover, conversion, margins, incrementals and growth rates of one period,
    from the opening capital, the previous period (`prev`, only its `values`) and the share count."""
    nopat, reinv = _num(row.get("nopat")), _num(row.get("net_reinvestment"))
    end_capital = None if beginning_capital is None or reinv is None else _num(beginning_capital + reinv)
    roic = _ratio(nopat, beginning_capital)
    avg_capital = (beginning_capital + end_capital) / 2 if beginning_capital is not None and end_capital is not None \
        else None
    row.update({
        "beginning_invested_capital": beginning_capital, "invested_capital": end_capital, "roic": roic,
        "cost_of_capital": cost_of_capital,
        "roic_spread": _num(roic - cost_of_capital) if roic is not None and cost_of_capital is not None else None,
        "economic_profit": _num(nopat - cost_of_capital * beginning_capital)
        if beginning_capital is not None and beginning_capital > 0 and nopat is not None
        and cost_of_capital is not None else None,
        "capital_turnover": _ratio(row.get("revenue"), avg_capital),
        "cash_conversion": _ratio(row.get("free_cash_flow"), nopat), "nopat_margin": _ratio(nopat, row.get("revenue"))})
    for out, key in (("incremental_sales_to_capital", "revenue"), ("incremental_return_on_capital", "nopat")):
        a, b = row.get(key), prev.get(key)
        row[out] = _ratio(a - b if a is not None and b is not None else None, reinv)
    _per_share(row, shares)
    for out, key in (("nopat_growth", "nopat"), ("nopat_per_share_growth", "nopat_per_share"),
                     ("fcf_growth", "free_cash_flow")):
        a, b = row.get(key), prev.get(key)
        row[out] = _num(a / b - 1) if a is not None and b is not None and b > 0 else None


_EXT_KEYS = ("revenue", "operating_income", "cash_taxes", "nopat", "net_reinvestment", "free_cash_flow")


def extend_periods(projection: dict) -> list[dict]:
    """Appends 3 years beyond the horizon: the 1st is the terminal year and the other two are "steady state" (each
    grows `growth_rate` over the previous one), with ROIC etc. recomputed."""
    periods = projection.get("periods") or []
    tv = projection.get("terminal_values")
    last = periods[-1] if periods else None
    g = _num(tv.get("growth_rate")) if tv else None
    if not last or (not last["projected"] and last["year"] != 0) or not tv or g is None or g <= -1:
        return periods
    if any(_num(tv.get(k)) is None for k in _EXT_KEYS):
        return periods
    extra, prev = [], last["values"]
    for d in range(1, 4):
        v = dict(tv)
        for k in _EXT_KEYS:
            v[k] = _num(tv[k] * (1 + g) ** (d - 1))
        period_metrics(v, prev, _num(prev.get("invested_capital")), _num(projection.get("shares")),
                       _num(tv.get("discount_rate")))
        v["present_value"] = None
        year = last["year"] + d
        extra.append({"year": year, "date": add_years(projection["baseline_date"], year), "projected": True,
                      **({} if projection.get("baseline_fiscal_year") is None
                         else {"fiscal_year": projection["baseline_fiscal_year"] + year}),
                      "phase": "terminal" if d == 1 else "steady_state", "values": v})
        prev = v
    return [*periods, *extra]


def _texts() -> dict:
    """Metric definitions and notes attached to the operating-model projection: an optional file beside the market
    database (`value_investing_texts.json`, `{"metrics": [...], "notes": [...]}`)."""
    path = market.LOCAL / "value_investing_texts.json"
    return json.loads(path.read_text()) if path.exists() else {"metrics": [], "notes": []}


def _hist_row(a: dict, prior: dict | None, tax: float, shares) -> dict:
    v = a["values"]
    opinc = v["opinc"]
    taxes = max(opinc, 0) * tax
    nopat = opinc - taxes
    n0, n1 = _nwc(v), _nwc(prior) if prior else None
    reinv = None if prior is None or n0 is None or n1 is None or v.get("capex") is None or v.get("depamor") is None \
        else -v["capex"] - v["depamor"] + (n0 - n1)
    fcf = None if reinv is None else nopat - reinv
    rev = v["revenue"]
    row = {"revenue": rev, "operating_income": opinc, "cash_taxes": taxes, "nopat": nopat, "net_reinvestment": reinv,
           "free_cash_flow": fcf,
           "revenue_growth": _num(rev / prior["revenue"] - 1) if prior and _pos(prior.get("revenue")) else None,
           "operating_margin": _ratio(opinc, rev), "tax_rate": tax, "reinvestment_rate": _ratio(reinv, nopat),
           "fcf_margin": _ratio(fcf, rev), "present_value": None, "invested_capital": None,
           "beginning_invested_capital": None, "roic": None, "cost_of_capital": None, "roic_spread": None,
           "economic_profit": None, "capital_turnover": None, "incremental_sales_to_capital": None,
           "incremental_return_on_capital": None, "shares": shares, "revenue_per_share": _ratio(rev, shares),
           "nopat_per_share": _ratio(nopat, v.get("shareswaDil")),
           "fcff_per_share": _ratio(fcf, shares), "cash_conversion": _ratio(fcf, nopat),
           "reinvestment_per_share": _ratio(reinv, shares), "nopat_margin": _ratio(nopat, rev),
           "nopat_growth": None, "nopat_per_share_growth": None, "fcf_growth": None,
           "net_income": v.get("netinc"), "net_margin": _ratio(v.get("netinc"), rev)}
    return row


def _check_operating(body: dict) -> dict:
    om = body.get("operating_model")
    if not om:
        raise ValueError("operating_model is missing")
    for k in ("base_year_estimate", "base_revenue", "base_invested_capital", "base_shares", "base_discount_rate",
              "terminal_discount_rate", "stages", "phase_points"):
        if om.get(k) is not None:
            raise NotImplementedError(f"operating_model.{k} is not supported")
    if om["baseline_basis"] != "fiscal_year":
        raise NotImplementedError("operating_model.baseline_basis other than fiscal_year is not supported")
    if om["reinvestment_method"] != "rate" or om["reinvestment_basis"] != "nopat":
        raise NotImplementedError("operating_model: only reinvestment_method=rate on a nopat basis is supported")
    if any(y.get("revenue") is not None for y in om["years"]):
        raise NotImplementedError("operating_model.years[].revenue is not supported")
    if len(om["years"]) != body["projection_years"]:
        raise ValueError("operating_model.years must have projection_years rows")
    return om


def _operating_path(co: dict, body: dict, shift: float = 0.0, tg: float | None = None) -> dict:
    """Year-by-year projection. `shift` (percentage points) moves every WACC in parallel and `tg` (%) replaces the
    perpetuity growth."""
    om = _check_operating(body)
    tax_hist = body["tax_rate"] / 100
    anns = _annuals(co["statements"])
    last = anns[-1]
    qs = _quarters(co["statements"])
    if qs and qs[-1]["date"] > last["date"]:
        raise NotImplementedError("incomplete base fiscal year (needs base_year_estimate): not supported")
    shares = co["share_counts"]["value"]
    debt, equity, cash = _debt(last["values"]), last["values"].get("equity"), last["values"].get("cashAndEq")
    capital0 = None if None in (debt, equity, cash) else debt + equity - cash
    hist = []
    for i, a in enumerate(anns):
        prior = anns[i - 1]["values"] if i else None
        hist.append((a, _hist_row(a, prior, tax_hist, shares if a is last else None)))
    # base year: capital and fixed share count
    base = hist[-1][1]
    base["invested_capital"] = capital0
    rows = [{"year": i - (len(hist) - 1), "date": a["date"], "projected": False, "fiscal_year": a["year"],
             "estimated": False, "values": v} for i, (a, v) in enumerate(hist)]
    rate = shift / 100
    rev, capital, prev = base["revenue"], capital0, dict(base)
    projected = []
    n = len(om["years"])
    for y in om["years"]:
        rev = rev * (1 + y["revenue_growth"] / 100)
        opinc = rev * y["operating_margin"] / 100
        taxes = max(opinc, 0) * y["tax_rate"] / 100
        nopat = opinc - taxes
        reinv = max(nopat, 0) * y["reinvestment_rate"] / 100
        v = {"revenue": rev, "operating_income": opinc, "cash_taxes": taxes, "nopat": nopat, "net_reinvestment": reinv,
             "free_cash_flow": nopat - reinv, "revenue_growth": y["revenue_growth"] / 100,
             "operating_margin": y["operating_margin"] / 100, "tax_rate": y["tax_rate"] / 100,
             "reinvestment_rate": y["reinvestment_rate"] / 100,
             "fcf_margin": (nopat - reinv) / rev if rev > 0 else None}
        period_metrics(v, prev, capital, shares, y["discount_rate"] / 100 + rate)
        capital, prev = v["invested_capital"], v
        projected.append((y, v))
    return {"om": om, "hist": rows, "projected": projected, "last": prev, "shares": shares, "capital0": capital0,
            "baseline_rev": base["revenue"], "n": n}


def _terminal(path: dict, tg_pct: float | None, shift: float) -> dict:
    st = path["om"]["phase_schedule"]["stable"]
    last = path["last"]
    g = (st["revenue_growth"] if tg_pct is None else tg_pct) / 100
    # `rate` method: changing the perpetuity growth does not change the reinvestment rate; only
    # `sales_to_capital` would recompute the reinvestment (not supported)
    rate = st["reinvestment_rate"] / 100
    rev = last["revenue"] * (1 + g)
    opinc = rev * st["operating_margin"] / 100
    taxes = max(opinc, 0) * st["tax_rate"] / 100
    nopat = opinc - taxes
    reinv = max(nopat, 0) * rate
    fcf = nopat - reinv
    r = st["discount_rate"] / 100 + shift / 100
    return {"revenue": rev, "operating_income": opinc, "cash_taxes": taxes, "nopat": nopat, "net_reinvestment": reinv,
            "free_cash_flow": fcf, "revenue_growth": g, "operating_margin": st["operating_margin"] / 100,
            "nopat_margin": nopat / rev, "tax_rate": st["tax_rate"] / 100, "reinvestment_rate": rate,
            "fcf_margin": fcf / rev, "return_on_capital": g / rate if rate > 0 else None, "growth_rate": g,
            "discount_rate": r, "cash_conversion": fcf / nopat if nopat > 0 else None,
            "enterprise_value": fcf / (r - g), "ev_nopat": fcf / (r - g) / nopat}


def operating_projection(co: dict, body: dict) -> tuple[dict, dict]:
    """(`projection`, `valuation`) of the operating model."""
    path = _operating_path(co, body)
    vd, bl = body["valuation_date"], co["statement_date"]
    shares = path["shares"]
    years = [{"year": i + 1, "annual_cash_flow": v["free_cash_flow"], "discount_rate": y["discount_rate"] / 100,
              "fiscal_year": (path["hist"][-1]["fiscal_year"] + i + 1)} for i, (y, v) in enumerate(path["projected"])]
    tm = timing(vd, bl, years)
    pv_by_year = {p["year"]: p["present_value"] for p in tm["periods"]}
    tv = _terminal(path, None, 0.0)
    tv_pv = tv["enterprise_value"] / tm["terminal_discount_factor"]
    ev = sum(pv_by_year.values()) + tv_pv
    s = co["summary"]
    proj_rows = []
    for i, (y, v) in enumerate(path["projected"]):
        v["present_value"] = pv_by_year.get(i + 1)
        v.pop("operating_profit_per_share", None)
        proj_rows.append({"year": i + 1, "date": add_years(bl, i + 1), "projected": True,
                          "fiscal_year": path["hist"][-1]["fiscal_year"] + i + 1, "estimated": False, "values": v})
    for r in path["hist"]:
        r["values"].pop("operating_profit_per_share", None)
    tvals = dict(tv)
    _per_share_tv(tvals, shares)
    projection = {"baseline_date": bl, "baseline_revenue": path["baseline_rev"], "baseline_source": "reported",
                  "baseline_basis": "fiscal_year", "baseline_fiscal_year": path["hist"][-1]["fiscal_year"],
                  "baseline_invested_capital": path["capital0"], "capital_source": "reported", "shares": shares,
                  "shares_source": co["share_counts"]["source"], "shares_date": co["share_counts"]["date"],
                  "checks": [], "reinvestment_basis": path["om"]["reinvestment_basis"],
                  "metrics": _texts()["metrics"], "periods": path["hist"] + proj_rows, "terminal_values": tvals,
                  "notes": _texts()["notes"], "valuation_timing": tm}
    equity = ev + s["cash"] - s["debt"]
    fair = equity / shares

    def fair_at(shift: float, tg: float) -> float:
        p2 = _operating_path(co, body, shift)
        yrs = [{"year": i + 1, "annual_cash_flow": v["free_cash_flow"], "discount_rate": y["discount_rate"] / 100 + shift / 100,
                "fiscal_year": None} for i, (y, v) in enumerate(p2["projected"])]
        t2 = timing(vd, bl, yrs)
        tv2 = _terminal(p2, tg, shift)
        e = sum(p["present_value"] for p in t2["periods"]) + tv2["enterprise_value"] / t2["terminal_discount_factor"]
        return (e + s["cash"] - s["debt"]) / shares

    tg0 = path["om"]["phase_schedule"]["stable"]["revenue_growth"]
    sens = [{"discount_rate": float(dr), "terminal_growth_rate": tg0 + k * 0.5,
             "fair_value_per_share": fair_at(dr, tg0 + k * 0.5)} for dr in range(-2, 3) for k in range(-2, 3)]
    valuation = {"method": "operating", "base_fcf": None, "base_fcf_source": "operating", "enterprise_value": ev,
                 "equity_value": equity, "fair_value_per_share": fair, "market_price": s["price"],
                 "upside": fair / s["price"] - 1, "buy_below": fair * (1 - body["margin_of_safety"] / 100),
                 "terminal_value_share": tv_pv / ev, "shares": shares, "shares_source": co["share_counts"]["source"],
                 "shares_date": co["share_counts"]["date"], "cash": s["cash"], "debt": s["debt"],
                 "forecasts": [{"year": p["year"], "cash_flow": p["cash_flow"], "present_value": p["present_value"]}
                               for p in tm["periods"]],
                 "sensitivity": sens, "valuation_timing": tm}
    return projection, valuation


def _per_share_tv(tv: dict, shares) -> None:
    tv["shares"] = shares
    for out, src in (("revenue_per_share", "revenue"), ("nopat_per_share", "nopat"), ("fcff_per_share", "free_cash_flow"),
                     ("reinvestment_per_share", "net_reinvestment")):
        tv[out] = _ratio(tv.get(src), shares)

# ---------------------------------------------------------------------------------------------------------------
# DCF (cash_flow)

def timing(valuation_date: str, baseline: str, years: list[dict]) -> dict:
    """Discount periods without a base stub and without a stable stage: each year ends at baseline + k years. Only
    years ending after the valuation date count; the 1st is prorated by the days left."""
    periods, factor, acc, start = [], 1.0, 0.0, baseline
    for y in years:
        end = add_years(baseline, y["year"])
        if end > valuation_date:
            span = _days(start, end)
            frac = _days(max(valuation_date, start), end) / span
            acc += frac
            factor *= (1 + y["discount_rate"]) ** frac
            cf = y["annual_cash_flow"] * frac
            periods.append({"year": y["year"], "fiscal_year": y.get("fiscal_year"), "start_date": start,
                            "end_date": end, "annual_cash_flow": y["annual_cash_flow"], "cash_flow": cf,
                            "cash_flow_fraction": frac, "discount_years": acc, "discount_rate": y["discount_rate"],
                            "discount_factor": factor, "present_value": cf / factor})
        start = end
    if not periods:
        raise ValueError("Extend the forecast horizon to include future cash flows.")
    return {"valuation_date": valuation_date, "periods": periods, "terminal_discount_factor": factor,
            "terminal_value_date": periods[-1]["end_date"], "terminal_cash_flow_year": periods[-1]["year"] + 1,
            "unavailable_reason": None, "notes": list(NOTES_TIMING)}


def _ev(annual: list[float], rate: float, tg: float, valuation_date: str, baseline: str,
        fiscal_years: list | None = None) -> tuple[float, dict]:
    """Firm value: Σ PV + TV; TV = CF_N·(1+g)/(r−g) ÷ factor of the last year. `rate` and `tg` as fractions."""
    years = [{"year": i + 1, "annual_cash_flow": cf, "discount_rate": rate,
              "fiscal_year": fiscal_years[i] if fiscal_years else None} for i, cf in enumerate(annual)]
    tm = timing(valuation_date, baseline, years)
    pv = sum(p["present_value"] for p in tm["periods"])
    tv = annual[-1] * (1 + tg) / (rate - tg) / tm["terminal_discount_factor"]
    return pv + tv, {"timing": tm, "pv": pv, "tv": tv}


def _annual_cash_flows(base: float, growth: float, n: int) -> list[float]:
    return [base * (1 + growth) ** k for k in range(1, n + 1)]


def _validate(body: dict) -> None:
    if body["discount_rate"] <= body["terminal_growth_rate"]:
        raise ValueError("Discount rate must exceed terminal growth.")
    if body["forecast_model"] not in ("cash_flow", "operating"):
        raise ValueError(f"invalid forecast_model: {body['forecast_model']!r}")
    if body.get("target_currency", "USD") != "USD":
        raise NotImplementedError("currency ≠ USD")


def _bisect(f, lo: float, hi: float, iters: int = 200) -> float | None:
    """Root of f (increasing) in [lo, hi] by bisection; None if there is no sign change."""
    flo, fhi = f(lo), f(hi)
    if flo > 0 or fhi < 0:
        return None
    for _ in range(iters):
        mid = (lo + hi) / 2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def reverse_dcf(co: dict, body: dict, base: float, mkt_ev: float) -> dict:
    g_lo, g_hi = GROWTH_RANGE
    r, tg = body["discount_rate"] / 100, body["terminal_growth_rate"] / 100
    vd, bl, n = body["valuation_date"], co["statement_date"], body["projection_years"]

    def ev_at_growth(g: float) -> float:
        return _ev(_annual_cash_flows(base, g / 100, n), r, tg, vd, bl)[0]

    out = {"implied_growth_rate": None, "growth_unavailable_reason": None, "required_base_fcf": None,
           "market_enterprise_value": mkt_ev, "growth_low": g_lo, "growth_high": g_hi}
    g = _bisect(lambda x: ev_at_growth(x) - mkt_ev, g_lo, g_hi)
    out["implied_growth_rate"] = g
    if g is None:
        raise NotImplementedError("reverse DCF without a root in the range is not supported")
    # EV is linear in the base: the required base (with the request's growth) is mkt_ev ÷ EV per unit of base
    per_unit = _ev(_annual_cash_flows(1.0, body["growth_rate"] / 100, n), r, tg, vd, bl)[0]
    out["required_base_fcf"] = mkt_ev / per_unit
    return out


def valuation_cash_flow(co: dict, body: dict, base: float, source: str) -> dict:
    r, tg, g = body["discount_rate"] / 100, body["terminal_growth_rate"] / 100, body["growth_rate"] / 100
    vd, bl, n = body["valuation_date"], co["statement_date"], body["projection_years"]
    annual = _annual_cash_flows(base, g, n)
    ev, parts = _ev(annual, r, tg, vd, bl)
    tm = parts["timing"]
    s = co["summary"]
    shares = co["share_counts"]
    equity = ev + s["cash"] - s["debt"]
    fair = equity / shares["value"]
    price = s["price"]

    def fair_at(rate_pct: float, tg_pct: float) -> float:
        e = _ev(annual, rate_pct / 100, tg_pct / 100, vd, bl)[0]
        return (e + s["cash"] - s["debt"]) / shares["value"]

    sens = []
    for dr in range(-2, 3):
        for k in range(-2, 3):
            rate, gt = body["discount_rate"] + dr, body["terminal_growth_rate"] + k * 0.5
            if rate > gt:
                sens.append({"discount_rate": float(rate), "terminal_growth_rate": float(gt),
                             "fair_value_per_share": fair_at(rate, gt)})
    return {"method": "cash_flow", "base_fcf": base, "base_fcf_source": source, "enterprise_value": ev,
            "equity_value": equity, "fair_value_per_share": fair, "market_price": price, "upside": fair / price - 1,
            "buy_below": fair * (1 - body["margin_of_safety"] / 100), "terminal_value_share": parts["tv"] / ev,
            "shares": shares["value"], "shares_source": shares["source"], "shares_date": shares["date"],
            "cash": s["cash"], "debt": s["debt"],
            "forecasts": [{"year": p["year"], "cash_flow": p["cash_flow"], "present_value": p["present_value"]}
                          for p in tm["periods"]],
            "sensitivity": sens, "valuation_timing": tm}


@checked
def run(body: dict, company: dict) -> dict:
    """Whole response: `company` (input data) + `valuation`, `research.periods`, `research.reverse_dcf`."""
    _validate(body)
    if body["valuation_date"] < company["statement_date"]:
        raise ValueError("The valuation date precedes reported information.")
    out = copy.deepcopy(company)
    manual = body.get("base_fcf")
    base = manual if manual is not None else base_fcf(company, body["tax_rate"])
    if body["forecast_model"] == "cash_flow":
        if base is None:
            raise NotImplementedError("FCFF base unavailable: not supported")
        out["valuation"] = valuation_cash_flow(company, body, base, "manual" if manual is not None else "calculated")
        out["valuation_unavailable_reason"] = None
        out["projection"] = None
        out["projection_unavailable_reason"] = None
        s, shares = company["summary"], company["share_counts"]
        mkt_ev = shares["value"] * s["price"] + s["debt"] - s["cash"]
        out["research"]["reverse_dcf"] = reverse_dcf(company, body, base, mkt_ev)
    else:
        proj, val = operating_projection(company, body)
        out["projection"], out["valuation"] = proj, val
        out["valuation_unavailable_reason"] = out["projection_unavailable_reason"] = None
        out["research"]["reverse_dcf"] = None  # the reverse DCF only exists in the cash_flow model
    out["research"]["periods"] = research_periods(company, body)
    out["fcf_source"] = next(p["fcf_source"] for p in reversed(out["research"]["periods"]) if p["frequency"] == "ttm")
    return out
