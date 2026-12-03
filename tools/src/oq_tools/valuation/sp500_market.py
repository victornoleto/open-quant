"""S&P 500 Price Target: market snapshot and the assembly of the price-target view.

The inputs are data only (observations of the index and of the 10-year yield, yearly EPS estimates);
everything else is computed here. Arithmetic follows JavaScript number semantics so that results match a
browser implementation digit for digit.
Dates are days since the epoch (`Date.parse(iso)/864e5`). The historical CSVs (EPS by publication date,
index closes, 10-year yield) come from the caller: they are not in the market database.

"""

from __future__ import annotations

import datetime
import decimal
import math
import re
from zoneinfo import ZoneInfo

EPOCH = datetime.date(1970, 1, 1)
_ORD0 = EPOCH.toordinal()
INF = math.inf
NY = ZoneInfo("America/New_York")
SINCE_YEARS = [2015, 2005, 1995, 1985]  # W
PERCENTILES = [5, 10, 25, 50, 75, 90, 95]  # G
BANDS = [{"value": "5-95", "label": "5th–95th", "low": 5, "high": 95},  # q
         {"value": "10-90", "label": "10th–90th", "low": 10, "high": 90},
         {"value": "25-75", "label": "25th–75th", "low": 25, "high": 75}]
SPREAD_RANGE = {"min": -2, "max": 7}  # x
SERIES = ["close", "treasury", "forward", "trailing", "secondYear"]


# --- arithmetic and dates with JS semantics ---


def finite(x) -> bool:  # Number.isFinite
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def safe_int(x) -> bool:  # Number.isSafeInteger
    return finite(x) and float(x).is_integer() and abs(x) <= 2**53 - 1


def js_num(s) -> float:
    """`Number(string)`: empty is 0; invalid text is NaN."""
    s = s.strip()
    if s == "":
        return 0.0
    try:
        return float(s)
    except ValueError:
        return math.nan


def js_round(x: float) -> float:  # Math.round: half up
    return math.floor(x + 0.5)


def parse_day(iso: str) -> float:
    """`Date.parse(iso)/864e5`; NaN if it is not a date."""
    try:
        return (datetime.date.fromisoformat(iso.strip()) - EPOCH).days
    except (ValueError, AttributeError):
        return math.nan


def date_of(day: float) -> datetime.date:
    return datetime.date.fromordinal(_ORD0 + int(day))


def iso(day: float) -> str:  # n
    return date_of(day).isoformat()


def fmt_date(day: float) -> str:  # r: "Dec 1, 2026"
    d = date_of(day)
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def utc_day(year: int, month: int, day: int) -> int:
    """`Date.UTC(year, month, day)/864e5` with 0-based month and overflow (month 12 and day 0 are valid)."""
    year += month // 12
    month %= 12
    return (datetime.date(year, month + 1, 1) - EPOCH).days + day - 1


def ny_day(ms: float) -> int:  # calendar day in America/New_York
    d = datetime.datetime.fromtimestamp(ms / 1000, NY).date()
    return (d - EPOCH).days


def is_iso_date(s) -> bool:  # $
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return False
    d = parse_day(s)
    return math.isfinite(d) and iso(d) == s


# --- CSVs and series ---


def _rows(csv: str) -> list[list[str]]:  # a
    return [line.split(",") for line in re.split(r"\r?\n", csv.strip())[1:]]


def _point(date: str, value, frequency: str) -> dict:  # o
    return {"day": parse_day(date), "value": js_num(value), "frequency": frequency}


def _annual_points(csv: str) -> list[dict]:  # year, reported EPS, period end
    return [_point(r[2], r[1], "annual") for r in _rows(csv) if r[1].strip() != "" and finite(js_num(r[1]))]


def _targets_by_year(rows: list[list[str]], frequency: str) -> dict[int, dict]:  # c
    out: dict[int, dict] = {}
    for r in rows:
        if r[3] != frequency:
            continue
        year = int(js_num(r[1]))
        out.setdefault(year, {"id": r[1], "points": []})["points"].append(_point(r[0], r[2], frequency))
    return dict(sorted(out.items()))  # integer keys: iterated in numeric order


def _concat(early: list[dict], late: list[dict]) -> list[dict]:  # the 2nd stretch holds from its 1st day on
    first = late[0]["day"] if late else INF
    return [p for p in early if p["day"] < first] + late


def _blend(by_year: dict[int, dict], frequency: str, offset: int = 0) -> list[dict]:  # y
    """12-month forward EPS derived from two yearly estimates, weighted by the fraction of the year."""
    slots: dict[float, dict] = {}
    for year, series in by_year.items():
        for p in series["points"]:
            d = date_of(p["day"])
            slot = p["day"] + 3 - d.weekday() if frequency == "weekly" else utc_day(d.year, d.month - 1, 1)
            diff = year - (date_of(slot).year + offset)
            if diff not in (0, 1):
                continue
            slots.setdefault(slot, {})["first" if diff == 0 else "second"] = p
    out = []
    for slot, pair in slots.items():
        d = date_of(slot)
        week = 1 + math.floor((slot - utc_day(d.year, 0, 1)) / 7)
        frac = (d.month - 1) / 12 if frequency == "monthly" else min(week, 52) / 52
        first, second = pair.get("first"), pair.get("second")
        if frac == 0 and first:
            out.append(first)
        elif frac == 1 and second:
            out.append(second)
        elif first and second:
            out.append({"day": max(first["day"], second["day"]),
                        "value": (1 - frac) * first["value"] + frac * second["value"], "frequency": frequency})
    return sorted(out, key=lambda p: p["day"])


def histories(datasets: dict) -> dict:  # l
    """`{annual, estimates, extended, forward, growth, trailing}` (CSVs) → series and estimates per year."""
    fwd = _rows(datasets["forward"])
    monthly = [_point(r[0], r[1], "monthly") for r in fwd if r[2] == "monthly"]
    weekly = [_point(r[0], r[1], "weekly") for r in fwd if r[2] == "weekly"]
    est = _rows(datasets["estimates"])
    targets = {"monthly": _targets_by_year(est, "monthly"), "weekly": _targets_by_year(est, "weekly"),
               "extended": _targets_by_year(_rows(datasets["extended"]), "weekly"),
               "growth": _targets_by_year(_rows(datasets["growth"]), "weekly")}
    derived = {"monthly": _blend(targets["monthly"], "monthly"), "weekly": _blend(targets["weekly"], "weekly")}
    second = {"monthly": _blend(targets["monthly"], "monthly", 1), "weekly": _blend(targets["weekly"], "weekly", 1)}
    by_day = {p["day"]: p for p in [*second["monthly"], *second["weekly"]]}
    history = {
        "forward": {"points": _concat(monthly, weekly)},
        "trailing": {"points": [_point(r[0], r[1], "quarterly") for r in _rows(datasets["trailing"])]},
        "annual": {"points": _annual_points(datasets["annual"])},
        "monthlyForward": {"points": monthly},
        "derivedForward": {"points": _concat(derived["monthly"], derived["weekly"]), "byFrequency": derived},
        "secondYearForward": {"points": sorted(by_day.values(), key=lambda p: p["day"]), "byFrequency": second},
    }
    return {"history": history, "targets": targets, "derived": derived}


def _lookup(points: list[dict]):  # EPS in force (valid until the end of the window of its frequency)
    state = {"n": 0, "cur": None, "until": -INF}

    def at(day):
        while state["n"] < len(points) and points[state["n"]]["day"] <= day:
            p = state["cur"] = points[state["n"]]
            state["n"] += 1
            d = date_of(p["day"])
            state["until"] = (p["day"] + 7 if p["frequency"] == "weekly"
                              else utc_day(d.year, d.month - 1 + (4 if p["frequency"] == "quarterly" else 2), 0))
        return state["cur"] if day < state["until"] else None

    return at


def _lookups(history: dict) -> dict:  # f
    monthly = _lookup(history["monthlyForward"]["points"])
    weekly = _lookup([p for p in history["forward"]["points"] if p["frequency"] == "weekly"])

    def forward(day):
        w = weekly(day)
        return monthly(day) if w is None else w

    return {"forward": forward, "trailing": _lookup(history["trailing"]["points"])}


def estimate_targets(targets: dict) -> list[dict]:  # yearly estimates (monthly and weekly) as flat rows
    return [{"year": year, "day": p["day"], "value": p["value"]}
            for group in (targets["monthly"], targets["weekly"]) for year, s in group.items() for p in s["points"]]


def latest_points(history: dict) -> dict:  # m
    t = history["forward"]["points"][-1] if history["forward"]["points"] else None
    n = history["monthlyForward"]["points"][-1] if history["monthlyForward"]["points"] else None
    sy = history["secondYearForward"]["points"]
    tr = history["trailing"]["points"]
    return {"forward": n if n and (not t or n["day"] > t["day"]) else t,
            "trailing": tr[-1] if tr else None, "secondYear": sy[-1] if sy else None}


def latest_quote(closes: str, history: dict) -> dict | None:  # last close and the EPS in force on it
    last = closes.rstrip().rsplit("\n", 1)[-1].split(",")
    idx = _point(last[0], last[1] if len(last) > 1 else "", "daily")
    if not math.isfinite(idx["day"]) or not math.isfinite(idx["value"]) or idx["value"] <= 0:
        return None
    look = _lookups(history)
    by = history["secondYearForward"]["byFrequency"]
    second = _lookup(by["weekly"])(idx["day"])
    if second is None:
        second = _lookup(by["monthly"])(idx["day"])
    return {"index": idx, "forward": look["forward"](idx["day"]), "trailing": look["trailing"](idx["day"]),
            "secondYear": second}


def daily_series(closes: str, history: dict, step: str = "daily") -> list[dict]:  # g
    look = _lookups(history)
    rows = _rows(closes)
    if step == "monthly":
        rows = [r for i, r in enumerate(rows) if i + 1 < len(rows) and r[0][:7] != rows[i + 1][0][:7]]
    out = []
    for date, close in (r[:2] for r in rows):
        day = parse_day(date)
        out.append({"day": day, "close": js_num(close), "forward": look["forward"](day),
                    "trailing": look["trailing"](day)})
    return out


def _ratio(price, eps):  # _
    return price / eps if finite(price) and price > 0 and eps is not None and finite(eps) and eps > 0 else None


def spreads(series: list[dict], dgs10: str) -> dict:  # earnings yield − 10Y, per day
    rate: dict[float, float] = {}
    for r in _rows(dgs10):
        if len(r) > 1 and r[1].strip() and finite(js_num(r[1])):
            rate[parse_day(r[0])] = js_num(r[1])

    def one(key: str) -> dict:
        pts, gap = [], False
        for a in series:
            day, close, s = a["day"], a["close"], a.get(key)
            c = rate.get(day)
            if c is None or not s or not finite(s["value"]) or not finite(close) or close <= 0:
                gap = True
                continue
            ey = s["value"] / close * 100
            pts.append({"day": day, "frequency": "daily", "breakBefore": gap, "value": ey - c,
                        "valuation": {"close": close, "eps": s["value"], "epsDay": s["day"],
                                      "spread": {"earningsYield": ey, "treasuryYield": c}}})
            gap = False
        return {"points": pts}

    return {"forward": one("forward"), "trailing": one("trailing")}


# --- historical distribution ---


def count_by_bin(values: list[float], edges: list[float]) -> list[int]:  # rollingDistribution.r
    out = [0] * max(0, len(edges) - 1)
    if not out:
        return out
    for v in values:
        if not finite(v):
            continue
        lo, hi = 0, len(edges) - 1
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if v < edges[mid]:
                hi = mid
            else:
                lo = mid
        out[lo] += 1
    return out


def distribution(title: str, unit: str, series: list[dict]) -> dict:  # K
    a = [p for p in series if p["day"] >= utc_day(1985, 0, 1) and finite(p["value"])]
    step = {"×": 1, "%": 5, "pp": 0.5}[unit]
    lo = math.floor(min(p["value"] for p in a) / step) * step if a else 0
    hi = max(p["value"] for p in a) if a else lo
    n = max(1, math.ceil((hi - lo) / step))
    edges = [lo + t * step for t in range(n + 1)]
    periods = []
    for year in SINCE_YEARS:
        sel = [p for p in a if p["day"] >= utc_day(year, 0, 1)]
        vals = sorted(p["value"] for p in sel)
        pct = []
        for q in PERCENTILES:
            if not vals:
                pct.append(None)
                continue
            t = (len(vals) - 1) * q / 100
            i = math.floor(t)
            pct.append(vals[i] + (vals[math.ceil(t)] - vals[i]) * (t - i))
        counts = count_by_bin(vals, edges)
        period = {"year": year, "count": len(vals), "percentiles": pct, "counts": counts,
                  "shares": [100 * c / len(vals) if vals else 0 for c in counts]}
        if sel:
            period["first"], period["last"] = sel[0]["day"], sel[-1]["day"]
        periods.append(period)
    top = max(s for p in periods for s in p["shares"])
    return {"title": title, "unit": unit, "edges": edges, "periods": periods,
            "ceiling": max(5, math.ceil(top / 5) * 5)}


def default_selection() -> dict:  # J
    return {"since": "none", "band": "10-90"}


def parse_selection(sel) -> dict:  # Y
    if sel is None:
        return default_selection()
    if isinstance(sel, dict) and "since" in sel and "band" in sel:
        since = "none" if sel["since"] == "none" else next((y for y in SINCE_YEARS if y == sel["since"]), None)
        band = next((b for b in BANDS if b["value"] == sel["band"]), None)
        if since is not None and band:
            return {"since": since, "band": band["value"]}
    raise ValueError("No such historical range.")


def selection_range(metric: dict | None, sel: dict) -> dict | None:  # percentiles of the chosen band
    period = next((p for p in metric["periods"] if p["year"] == sel["since"]), None) if metric else None
    if not period or not period["count"]:
        return None
    band = next(b for b in BANDS if b["value"] == sel["band"])
    low = period["percentiles"][PERCENTILES.index(band["low"])]
    high = period["percentiles"][PERCENTILES.index(band["high"])]
    med = period["percentiles"][PERCENTILES.index(50)]
    if low is None or high is None or med is None:
        return None
    return {"low": low, "high": high, "median": med}


def clamp_to_axes(rng: dict | None, axes: dict, view: str) -> dict | None:  # Z
    """Clips the historical band (growth and valuation) to the grids; continuous on the heat map, nearest on the table."""
    if not rng or (not rng.get("growth") and not rng.get("valuation")):
        return None

    def one(r, grid):
        lo, hi = grid[0], grid[-1]
        if r and (r["high"] < lo or r["low"] > hi):
            return None

        def snap(x):
            if view == "heatmap":
                return x
            best = grid[0]
            for g in grid[1:]:
                best = g if abs(g - x) <= abs(best - x) else best
            return best

        med = r and r["median"] >= lo and r["median"] <= hi
        return {"low": snap(max(r["low"] if r else lo, lo)), "high": snap(min(r["high"] if r else hi, hi)),
                "median": snap(r["median"]) if med else None, "openLow": not r or r["low"] < lo,
                "openHigh": not r or r["high"] > hi}

    g = one(rng.get("growth"), axes["growth"])
    v = one(rng.get("valuation"), axes["values"])
    if not g or not v:
        return None
    miss = (rng.get("growth") and g["median"] is None) or (rng.get("valuation") and v["median"] is None)
    return {"growth": g, "valuation": v, "median": None if miss else {"growth": g["median"], "valuation": v["median"]}}


def metrics_history(series: list[dict], last_day: float, dgs10: str) -> dict:  # Q
    """The 6 distributions: P/E (forward, trailing), 1-year EPS growth and premium over the 10Y."""
    pts = [e for e in series if e["day"] <= last_day]
    spread = spreads(pts, dgs10)
    pe = {"forward": [], "trailing": []}
    growth = {"forward": [], "trailing": []}
    c = -1
    for e in pts:
        day = e["day"]
        d = date_of(day)
        back = utc_day(d.year - 1, d.month - 1, min(d.day, 28) if d.month == 2 else d.day)
        while c + 1 < len(pts) and pts[c + 1]["day"] <= back:
            c += 1
        for key in ("forward", "trailing"):
            cur = (e.get(key) or {}).get("value")
            r = _ratio(e["close"], cur)
            if r is not None:
                pe[key].append({"day": day, "value": r})
            old = ((pts[c].get(key) or {}).get("value")) if c >= 0 else None
            if cur is not None and finite(cur) and old is not None and finite(old) and old > 0:
                growth[key].append({"day": day, "value": 100 * (cur / old - 1)})
    return {"metrics": [
        distribution("Forward P/E", "×", pe["forward"]), distribution("Trailing P/E", "×", pe["trailing"]),
        distribution("Forward EPS one-year growth", "%", growth["forward"]),
        distribution("Trailing EPS one-year growth", "%", growth["trailing"]),
        distribution("Forward earnings yield minus 10-year Treasury yield", "pp", spread["forward"]["points"]),
        distribution("Trailing earnings yield minus 10-year Treasury yield", "pp", spread["trailing"]["points"])],
        "latestSpread": {"forward": (spread["forward"]["points"] or [None])[-1],
                         "trailing": (spread["trailing"]["points"] or [None])[-1]}}


# --- snapshot ---


def parse_snapshot(snap) -> list[dict]:  # validates and returns the observations
    if not isinstance(snap, dict) or snap.get("version") != 1 or not isinstance(snap.get("observations"), list):
        raise ValueError("Market data is malformed")
    for o in snap["observations"]:
        if (not isinstance(o, dict) or o.get("series") not in SERIES or not is_iso_date(o.get("date"))
                or not finite(o.get("value")) or (o["series"] == "close" and o["value"] <= 0)):
            raise ValueError("A market data point is malformed")
    return snap["observations"]


def parse_annual_estimates(snap) -> list[dict]:  # ie
    est = snap.get("annualEstimates")
    if est is None:
        return []
    if not isinstance(est, list):
        raise ValueError("The yearly EPS estimates are malformed")
    out = []
    for e in est:
        if (not isinstance(e, dict) or not safe_int(e.get("year")) or e["year"] < 1000 or e["year"] > 9999
                or not is_iso_date(e.get("date")) or not finite(e.get("value"))):
            raise ValueError("A yearly EPS estimate is malformed")
        out.append({"year": e["year"], "day": parse_day(e["date"]), "value": e["value"]})
    return out


def live_quote(quotes, symbol: str, ref: dict | None, now_ms: float) -> dict | None:  # te
    """Quote from `quotes` (index `^GSPC`, 10Y `^TNX`) when it is still valid and later than the observation."""
    if not isinstance(quotes, list):
        return None
    q = next((x for x in quotes if isinstance(x, dict) and x.get("symbol") == symbol), None)
    if (not q or not finite(q.get("value")) or (symbol == "^GSPC" and q["value"] <= 0)
            or not safe_int(q.get("timestamp")) or q["timestamp"] <= 0 or q["timestamp"] * 1e3 > now_ms
            or not safe_int(q.get("validUntil")) or q["validUntil"] * 1e3 <= now_ms or not is_iso_date(q.get("date"))):
        return None
    day = parse_day(q["date"])
    if ny_day(q["timestamp"] * 1e3) != day or (ref and (day < ref["day"] or (day == ref["day"] and symbol == "^GSPC"))):
        return None
    got = q.get("retrievedAt")
    out = {"day": day, "value": q["value"]}
    if safe_int(got) and got >= q["timestamp"]:
        out["retrievedAt"] = got
    return out


def receipt_time(receipts, series: str, obs: dict | None) -> int | None:  # when the observation was received
    if not obs or not isinstance(receipts, list):
        return None
    d = iso(obs["day"])
    r = next((x for x in receipts if isinstance(x, dict) and x.get("series") == series and x.get("date") == d
              and x.get("value") == obs["value"]), None)
    if r and safe_int(r.get("retrievedAt")) and r["retrievedAt"] > 0:
        return r["retrievedAt"]
    return None


def price_target_snapshot(datasets: dict, observations: list[dict]) -> dict | None:  # Hn + ae
    """Builds `{market, rate, metrics}`: the CSVs + the snapshot's observations."""
    h = histories(datasets)
    hist = h["history"]
    latest = latest_quote(datasets["closes"], hist)
    if not latest:
        return None
    return assemble({**latest, **latest_points(hist)}, daily_series(datasets["closes"], hist), datasets["dgs10"],
                    observations)


def assemble(market: dict, daily: list[dict], dgs10: str, observations: list[dict]) -> dict:  # ae
    by_day = {p["day"]: p for p in daily}
    keys = ["forward", "trailing", "secondYear"]
    series = {k: [] for k in keys}
    for k in keys:
        if market.get(k):
            series[k].append(market[k])
    lines = dgs10.rstrip().split("\n")
    rate = None
    for line in lines:
        cols = line.split(",")
        if len(cols) > 1 and cols[1].strip() and finite(js_num(cols[1])):
            rate = {"day": parse_day(cols[0]), "value": js_num(cols[1])}
    for o in observations:
        day = parse_day(o["date"])
        if o["series"] == "close":
            by_day[day] = {"forward": None, "trailing": None, **by_day.get(day, {}), "day": day, "close": o["value"]}
        elif o["series"] == "treasury":
            lines.append(f"{o['date']},{o['value']!r}")
            if not rate or day >= rate["day"]:
                rate = {"day": day, "value": o["value"]}
        else:
            series[o["series"]].append({"day": day, "value": o["value"]})
    for k in keys:
        series[k].sort(key=lambda p: p["day"])
    rows = sorted(by_day.values(), key=lambda p: p["day"])
    ptr = {"forward": -1, "trailing": -1}
    for i, n in enumerate(rows):
        if n["day"] < market["index"]["day"]:
            continue
        r = dict(n)
        for k in ("forward", "trailing"):
            s = series[k]
            while ptr[k] + 1 < len(s) and s[ptr[k] + 1]["day"] <= n["day"]:
                ptr[k] += 1
            r[k] = s[ptr[k]] if ptr[k] >= 0 else None
        rows[i] = r
    last = rows[-1]
    out_market = {"index": {"day": last["day"], "value": last["close"]},
                  "forward": series["forward"][-1] if series["forward"] else None,
                  "trailing": series["trailing"][-1] if series["trailing"] else None,
                  "secondYear": series["secondYear"][-1] if series["secondYear"] else None}
    metrics = metrics_history(rows, last["day"], "\n".join(lines))["metrics"]
    return {"market": out_market, "rate": rate, "metrics": metrics}


def annual_forecast(estimates: list[dict], today: float) -> dict:  # U
    """12-month forward EPS (forward) and of months 13–24 (secondYear), weighting the yearly estimates by the end
    of the current year; `estimates` = `{year, day, value}` published up to `today`."""
    by_year: dict[int, dict[float, dict]] = {}
    for e in estimates:
        if e["day"] > today:
            continue
        by_year.setdefault(e["year"], {})[e["day"]] = e
    years = sorted(by_year, reverse=True)

    def at(year, day):
        best = None
        for p in by_year.get(year, {}).values():
            if p["day"] <= day and (not best or best["day"] < p["day"]):
                best = p
        return best

    def horizon(offset):
        year = date_of(today).year
        want = [year + offset]
        if today > utc_day(year, 0, 1):
            want.append(year + offset + 1)
        missing = [y for y in want if y not in by_year]
        for y in years:
            start = utc_day(y - offset, 0, 1)
            if start > today:
                continue
            nxt = utc_day(y - offset + 1, 0, 1)
            end = min(today, nxt - 1)
            a, b = at(y, end), at(y + 1, end)
            if end > start and a and b:
                w = (end - start) / (nxt - start)
                return {"day": end, "value": (1 - w) * a["value"] + w * b["value"], "inputs": [a, b],
                        "missingYears": missing}
            u = at(y, start)
            if u:
                return {"day": start, "value": u["value"], "inputs": [u], "missingYears": missing}
        return None

    return {"forward": horizon(0), "secondYear": horizon(1)}


# --- price target ---


def basis(market: dict, mode: str) -> dict | None:  # reference EPS of the forward/trailing mode
    n = market.get(mode)
    if not n or not n["value"] > 0:
        return None
    other = market.get("secondYear") if mode == "forward" else market.get("forward")
    out = {"mode": mode, "price": market["index"]["value"], "eps": n["value"],
           "pe": market["index"]["value"] / n["value"], "epsDay": n["day"]}
    if other and other["value"] > 0:
        out["estimate"] = other
    return out


def growth_pct(base: float, eps: float) -> float:  # C
    return 100 * (eps / base - 1)


def price_levels(base: float, lo: int, hi: int) -> list[float]:  # w
    return [base * (1 + (lo + k / 4) / 100) for k in range((hi - lo) * 4 + 1)]


def pe_axis(lo: int, hi: int, mark: float | None = None) -> list[float]:  # T
    out = [lo + k / 4 for k in range((hi - lo) * 4 + 1)]
    if mark is not None and lo < mark < hi and mark not in out:
        out.insert(next(i for i, v in enumerate(out) if v > mark), mark)
    return out


def fractional_index(axis: list[float], x: float) -> float:  # E
    n = next((i for i, v in enumerate(axis) if v >= x), -1)
    if n < 0:
        return len(axis) - 1
    return n if n == 0 or axis[n] == x else n - 1 + (x - axis[n - 1]) / (axis[n] - axis[n - 1])


def target(b: dict, t: dict) -> dict:  # `{eps, pe}` → price, growth and return
    price = t["eps"] * t["pe"]
    return {**t, "price": price, "growth": growth_pct(b["eps"], t["eps"]), "priceReturn": 100 * (price / b["price"] - 1)}


def _positive(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x > 0


def valid_pair(eps, pe) -> bool:  # O
    return _positive(eps) and _positive(pe) and math.isfinite(float(eps) * float(pe))


def pe_from_spread(spread: float, treasury: float | None) -> float:  # P/E = 100/(spread + 10Y); NaN if ≤ 0
    if treasury is None:
        return spread
    n = treasury + spread
    return 100 / n if n > 0 else math.nan


def spread_from_pe(pe: float, treasury: float | None) -> float:  # j
    return pe if treasury is None else 100 / pe - treasury


def price_target(b: dict, eps: float, valuation: float, treasury: float | None = None) -> dict | None:  # A
    """One-year target: `valuation` is the P/E (treasury None) or the spread (earnings yield − 10Y, with that 10Y)."""
    pe = pe_from_spread(valuation, treasury)
    return target(b, {"eps": eps, "pe": pe}) if valid_pair(eps, pe) else None


def heatmap_grid(b: dict, treasury: float | None = None, reference: float | None = None) -> dict:  # ee
    """Heat map/table grid: 17 EPS (−30% to +50%) × P/E (or spreads, with 10Y) with the current reference inserted.

    The reference may be `None` when the 10Y is missing (the calculation then differs)."""
    growth = [-30 + 5 * k for k in range(17)]
    earnings = [b["eps"] * (1 + g / 100) for g in growth]
    top = 28 if b["mode"] == "forward" else 34
    lo = 8 if treasury is None else SPREAD_RANGE["min"]
    hi = top if treasury is None else SPREAD_RANGE["max"]
    step = 1 if treasury is None else 0.5
    values = [lo + k * step for k in range(int((hi - lo) / step + 1))]
    ref = b["pe"] if treasury is None else reference
    if ref is not None and lo < ref < hi and ref not in values:
        near = js_round(ref / step) * step
        if lo < near < hi and abs(near - ref) < 0.005:
            values.remove(near)
        values.append(ref)
    values.sort()
    return {"growth": growth, "earnings": earnings, "values": values, "reference": ref, "treasury": treasury}


def earnings_yield_spread(price: float, eps: float | None, treasury: float) -> float | None:  # oe
    return None if eps is None else 100 * eps / price - treasury


def page_market(snapshot_result: dict, forecast: dict, quotes, now_ms: float) -> tuple[dict, dict]:
    """What the price-target view uses: a valid quote (`^GSPC`/`^TNX`) beats the observation, and the yearly
    estimates (`annual_forecast`) override the CSV's EPS. Returns `(market, rate)`; `rate` is `{day, value}` of the 10Y."""
    k = snapshot_result["market"]
    index = live_quote(quotes, "^GSPC", k["index"], now_ms)
    rate = live_quote(quotes, "^TNX", snapshot_result["rate"], now_ms) or snapshot_result["rate"]
    market = {**k, "index": index or k["index"], "forward": forecast["forward"] or k.get("forward"),
              "secondYear": forecast["secondYear"] or k.get("secondYear")}
    return market, rate


# --- en-US formatting ---


def _half_up(x: float, digits: int) -> decimal.Decimal:
    return decimal.Decimal(x).quantize(decimal.Decimal(1).scaleb(-digits), rounding=decimal.ROUND_HALF_UP)


def fmt_number(x: float) -> str:  # 2 decimals, thousands with a comma (Intl.NumberFormat)
    return f"{_half_up(x, 2):,.2f}"


def fmt_usd(x: float) -> str:  # F
    return "$" + fmt_number(x)


def fmt_multiple(x: float) -> str:  # I
    return fmt_number(x) + "×"


def fmt_pp(x: float) -> str:  # signed, 2 decimals
    n = float(_half_up(x, 2)) + 0.0
    return ("+" if n > 0 else "") + fmt_number(n) + " pp"


def fmt_pct(x: float, digits: int = 1) -> str:  # R
    n = float(_half_up(x, digits)) + 0.0
    return ("+" if n > 0 else "") + f"{n:.{digits}f}%"
