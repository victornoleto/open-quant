"""Leveraged ETF calculator and optimal leverage calculator (closed-form, no market data).

Arithmetic follows JavaScript number semantics, in a fixed order of operations: flags compare exact
equality (`s === 0`, `leverage === i`) and ties use `16·2⁻⁵²·scale`.
Not to be confused with `calculators.letf_cagr`/`optimal_leverage` (another model).

Three parts: the fund model, the leverage optimizer and the contour lines.
"""

from __future__ import annotations

import math
import types

INF = math.inf

# --- constants of the fund model ---

DEFAULTS = {"leverage": 3, "swap": 1.05, "spread": 0.5, "expense": 1, "ffr": 3}  # B
OPTIMAL_DEFAULTS = {**DEFAULTS, "expense": 0.5}  # (`leverage` plays no part in the optimum)
FIELDS = [  # V
    {"key": "ffr", "label": "Average FFR", "unit": "%", "min": 0, "max": 10, "step": 0.1},
    {"key": "spread", "label": "Borrowing spread", "unit": "%", "min": 0, "max": 10, "step": 0.1},
    {"key": "swap", "label": "Swap exposure factor", "unit": "×", "min": 1, "max": 1.4, "step": 0.05},
    {"key": "expense", "label": "Annual expense ratio", "unit": "%", "min": 0, "max": 4, "step": 0.1},
]
LEVERAGE_OPTIONS = [-3 + t * 0.5 for t in range(17)]  # z
TABLE_CAGR = [-4 + t * 2 for t in range(15)]  # O
TABLE_VOL = [t * 2 for t in range(18)]  # k


def _axis(lo: int, hi: int) -> list[float]:
    return [(lo * 10 + n) / 10 for n in range((hi - lo) * 10 + 1)]  # A


HEATMAP_CAGR = _axis(-4, 32)  # j
HEATMAP_VOL = _axis(0, 45)  # M
FLAT_FUND = {"swap": 1, "spread": 0, "expense": 0}  # no financing for 0 ≤ L ≤ 1


# --- arithmetic with JS semantics (Infinity/NaN instead of an exception) ---


def _log1p(x: float) -> float:
    if x < -1 or x != x:
        return math.nan
    return -INF if x == -1 else math.log1p(x)


def _expm1(x: float) -> float:
    try:
        return math.expm1(x)
    except OverflowError:
        return INF


def _div(a: float, b: float) -> float:
    try:
        return a / b
    except ZeroDivisionError:
        return math.nan if a == 0 or a != a else math.copysign(INF, a) * math.copysign(1.0, b)


def in_field(field: dict, v) -> bool:
    """A number inside [min, max]."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and field["min"] <= v <= field["max"]


def is_leveraged(L: float) -> bool:
    return L < 0 or L > 1  # G


def effective_fund(fund: dict) -> dict:
    """From 0× to 1× there is no swap, spread or expense."""
    return fund if is_leveraged(fund["leverage"]) else {**fund, **FLAT_FUND}


# --- LETF Calculator ---


def rates(fund: dict) -> dict:
    """Yearly (log) rates per leverage regime."""
    t, n, r = float(fund["ffr"]) / 100, float(fund["spread"]) / 100, float(fund["swap"])
    return {"inverse": r * (t - n), "cash": _log1p(t), "long": r * (t + n), "expense": float(fund["expense"]) / 100}


def financing(L: float, r: dict) -> float:
    """Financing rate of L's regime."""
    return r["inverse"] if L < 0 else r["long"] if L > 1 else r["cash"]


def log_growth(L: float, t: float, var: float, r: dict) -> float:
    """Yearly log growth of the LETF; t = ln(1+CAGR) of the index, var = annualized σ²."""
    if L == 0:
        return r["cash"]
    if L == 1:
        return t
    i = financing(L, r)
    return i + L * (t - i + 0.5 * (1 - L) * var) - (r["expense"] if is_leveraged(L) else 0)


def baseline(fund: dict) -> float:
    """Contribution of financing (F) to the log growth."""
    return (1 - fund["leverage"]) * financing(fund["leverage"], rates(fund))


def grid(fund: dict, cagrs=TABLE_CAGR, vols=TABLE_VOL) -> list[list[float | None]]:
    """Estimated CAGR of the LETF (%) by index CAGR (rows) × volatility (columns). `None` = `null`
    (leverage outside the options, a field out of range or a non-finite result)."""
    f = effective_fund(fund)
    L = f["leverage"]
    if L not in LEVERAGE_OPTIONS or not all(in_field(fd, f[fd["key"]]) for fd in FIELDS):
        return [[None] * len(vols) for _ in cagrs]
    r = rates(f)
    out = []
    for c in cagrs:
        t = _log1p(c / 100)
        row = []
        for v in vols:
            x = 100 * _expm1(log_growth(L, t, (v / 100) ** 2, r))
            row.append(x if math.isfinite(x) else None)
        out.append(row)
    return out


def guide_tables() -> dict:
    """Guide tables: 3× with 10% CAGR and the yearly cost by FFR."""
    example = grid(DEFAULTS, [10], [10, 20, 30])[0]
    costs = []
    for ffr in (0, 1, 3, 5):
        borrowing = -100 * baseline({**DEFAULTS, "ffr": ffr})
        total = borrowing + DEFAULTS["expense"]
        costs.append({"ffr": ffr, "annualBorrowing": borrowing, "annualTotal": total, "dailyTotal": total / 252})
    return {"example": example, "costs": costs}


# --- contour lines ---


def nice_step(span: float, target: float) -> float:
    """"Nice" step (1, 2, 2.5, 5 or 10 × a power of 10) nearest to span/target."""
    n = span / target
    r = 10.0 ** math.floor(math.log10(n))
    best = None
    for c in (1, 2, 2.5, 5, 10):
        c = c * r
        if best is None or abs(c - n) < abs(best - n):
            best = c
    return best


def _crosses(a: float, b: float, level: float) -> bool:
    return b >= level if a < level else b < level  # n


def _num(v) -> float:
    return 0.0 if v is None else float(v)  # Number(null) === 0


def _crossings(g: list, offsets: list, level: float) -> list[list[dict]]:
    """Polylines of the level on the grid (fractional indices), with bisection on each row."""
    last = len(g[0]) - 1
    out: list[list[dict]] = []

    def val(row: int, col: float) -> float:
        return _num(g[row][int(col)]) - offsets[row]

    def edge(row: int):
        if not _crosses(val(row, 0), val(row, last), level):
            return None
        below = val(row, 0) < level
        lo, hi = 0, last
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if (val(row, mid) < level) == below:
                lo = mid
            else:
                hi = mid
        c = val(row, lo)
        return {"x": lo + _div(level - c, val(row, hi) - c), "y": row}

    cur: list[dict] = []
    first = edge(0)
    if first:
        cur.append(first)
    for t in range(1, len(g)):
        found = []
        for a in (0, last):
            p, q = val(t - 1, a), val(t, a)
            if _crosses(p, q, level):
                found.append({"x": a, "y": t - 1 + _div(level - p, q - p)})
        mid = edge(t)
        if mid:
            found.append(mid)
        for pt in found:
            prev = cur[-1] if cur else None
            if prev:
                step = 5 if pt["x"] > prev["x"] else -5
                s = (math.floor(prev["x"] / step) + 1) * step
                while s < pt["x"] if step > 0 else s > pt["x"]:
                    p, q = val(t - 1, s), val(t, s)
                    if _crosses(p, q, level):
                        cur.append({"x": s, "y": t - 1 + _div(level - p, q - p)})
                    s += step
            cur.append(pt)
        if not mid and cur:
            if len(cur) > 1:
                out.append(cur)
            cur = []
    if len(cur) > 1:
        out.append(cur)
    return out


CONTOUR_MODES = ["LETF CAGR", "LETF excess CAGR"]


def contours(g: list, width: float, height: float, mode: str = "LETF CAGR") -> dict:
    """CAGR levels (or excess over the index) of the heat map, in pixels.
    Returns `{"curves": [{"level", "points": [{x, y}], "label": {x, y}}], "constant"}`.
    `constant`: the whole grid has the same value on the borders (no curves)."""
    curves: list[dict] = []
    if width <= 0 or height <= 0 or g[0][0] is None:
        return {"curves": curves, "constant": None}
    offs = [HEATMAP_CAGR[n] if mode == "LETF excess CAGR" else 0 for n in range(len(g))]
    last = len(g[0]) - 1
    edges = [v for t, row in enumerate(g) for v in (_num(row[0]) - offs[t], _num(row[last]) - offs[t])]
    lo, hi = min(edges), max(edges)
    if hi - lo < 1e-10:
        return {"curves": curves, "constant": 0 if abs(lo) < 1e-10 else lo}
    step = nice_step(hi - lo, 5 if width < 500 else 9)
    k = math.ceil(lo / step)
    while k <= math.floor(hi / step):
        level = k * step
        for line in _crossings(g, offs, level):
            pts = [{"x": width * p["x"] / last, "y": height * (1 - p["y"] / (len(g) - 1))} for p in line]
            xs = [p["x"] for p in pts]
            xmin = min(xs)
            target = xmin + (max(xs) - xmin) * (0.42 if k % 2 == 0 else 0.62)
            label = None
            for p in pts:
                if (p["x"] < 24 or width - p["x"] < 24 or p["y"] < 10 or height - p["y"] < 10
                        or any(abs(p["x"] - c["label"]["x"]) < 50 and abs(p["y"] - c["label"]["y"]) < 17
                               for c in curves)):
                    continue
                if label is None or abs(p["x"] - target) < abs(label["x"] - target):
                    label = p
            if label is None:
                continue
            curves.append({"level": level, "points": pts, "label": label})
        k += 1
    return {"curves": curves, "constant": None}


# --- optimal leverage ---

FLAGS = {"Cap": 1, "Tie": 2, "Flat": 4, "OpenLimit": 8, "Unbounded": 16}
REGIMES = {"Inverse": 0, "Cash": 1, "Blend": 2, "Underlying": 3, "Long": 4}
_CAP, _TIE, _FLAT, _OPEN, _UNB = (FLAGS[k] for k in ("Cap", "Tie", "Flat", "OpenLimit", "Unbounded"))
_INV, _CASH, _BLEND, _UND, _LONG = (REGIMES[k] for k in ("Inverse", "Cash", "Blend", "Underlying", "Long"))
RANGES = [  # Ve
    {"min": -INF, "max": INF, "label": "Uncapped"},
    {"min": -3, "max": 5, "label": "−3× to 5×"},
    {"min": -3, "max": 3, "label": "−3× to 3×"},
    {"min": -2, "max": 2, "label": "−2× to 2×"},
    {"min": -1, "max": 3, "label": "−1× to 3×"},
    {"min": 0, "max": 5, "label": "0× to 5×"},
    {"min": 0, "max": 3, "label": "0× to 3×"},
    {"min": 0, "max": 2, "label": "0× to 2×"},
    {"min": 1, "max": 3, "label": "1× to 3×"},
    {"min": 1, "max": 2, "label": "1× to 2×"},
]
DEFAULT_RANGE = RANGES[1]  # Be: −3× to 5×


def range_by_label(label: str) -> dict:
    return next(r for r in RANGES if r["label"] == label)


def _cand() -> dict:
    return {"leverage": 0, "logGrowth": 0, "flags": 0, "regime": _CASH}


def _set(e: dict, lev, growth, flags, regime) -> None:
    e["leverage"], e["logGrowth"], e["flags"], e["regime"] = lev, growth, flags, regime


def _rate_exp(L: float, r: dict) -> float:
    """Financing rate minus/plus the applied expense."""
    return r["inverse"] - r["expense"] if L < 0 else r["long"] + r["expense"] if L > 1 else r["cash"]


def _growth(L: float, t: float, var: float, r: dict) -> float:
    """Log growth of the optimal model (expense `E·max(0, L−1, −L)`)."""
    if L > 1:
        return t + (L - 1) * (t - _rate_exp(L, r) - 0.5 * L * var)
    if L < 0:
        return r["inverse"] + L * (t - _rate_exp(L, r) + 0.5 * (1 - L) * var)
    return log_growth(L, t, var, r)


def _scale(e: dict, t: float, var: float, r: dict) -> float:
    """Scale of the growth, basis of the tie tolerance."""
    L = e["leverage"]
    if e["regime"] == _CASH:
        return abs(r["cash"])
    if e["regime"] == _UND:
        return abs(t)
    a = r["inverse"] if e["regime"] == _INV else r["long"] if e["regime"] == _LONG else r["cash"]
    return abs(L * t) + abs((1 - L) * a) + abs(0.5 * var * L * (L - 1)) + max(-L, 0, L - 1) * r["expense"]


def _interval(e: dict, rng: dict) -> dict:
    """Interval of optimal leverages of one candidate."""
    if e["flags"] & _FLAT:
        if e["regime"] == _INV:
            return {"low": rng["min"], "high": 0, "includeLow": math.isfinite(rng["min"]), "includeHigh": False}
        if e["regime"] == _LONG:
            return {"low": 1, "high": rng["max"], "includeLow": False, "includeHigh": math.isfinite(rng["max"])}
        return {"low": 0, "high": 1, "includeLow": True, "includeHigh": True}
    return {"low": e["leverage"], "high": e["leverage"], "includeLow": True, "includeHigh": True}


def _intervals(cands: list, mask: int, rng: dict) -> list[dict]:
    """Intervals of the tied candidates, merging those that touch."""
    out: list[dict] = []
    for i, e in enumerate(cands):
        if not mask & (1 << i) or e["flags"] & (_UNB | _OPEN):
            continue
        o = _interval(e, rng)
        s = out[-1] if out else None
        if s and s["high"] == o["low"] and (s["includeHigh"] or o["includeLow"]):
            s["high"], s["includeHigh"] = o["high"], o["includeHigh"]
        else:
            out.append(o)
    return out


def _sigma0(c: list, t: float, r: dict, rng: dict) -> None:
    """Candidates with σ = 0."""
    inv, cash, lng = c
    s = t - _rate_exp(-1, r)
    if rng["min"] >= 0:
        _set(inv, 0, -INF, 0, _INV)
    elif s < 0 and rng["min"] == -INF:
        _set(inv, math.nan, INF, _UNB, _INV)
    elif s < 0:
        _set(inv, rng["min"], _growth(rng["min"], t, 0, r), _CAP, _INV)
    else:
        _set(inv, -1 if s == 0 else 0, r["inverse"], _FLAT if s == 0 else _OPEN, _INV)
    d = t - r["cash"]
    if rng["min"] == 1:
        _set(cash, 1, t, _CAP, _UND)
    elif d < 0:
        _set(cash, 0, r["cash"], _CAP if rng["min"] == 0 else 0, _CASH)
    else:
        _set(cash, 1, t, _FLAT if d == 0 else 0, _BLEND if d == 0 else _UND)
    m = t - _rate_exp(2, r)
    if m > 0 and rng["max"] == INF:
        _set(lng, math.nan, INF, _UNB, _LONG)
    elif m > 0:
        _set(lng, rng["max"], _growth(rng["max"], t, 0, r), _CAP, _LONG)
    elif m == 0:
        _set(lng, 2, t, _FLAT, _LONG)
    else:
        _set(lng, 1, -INF, 0, _LONG)


def _sigma_pos(c: list, t: float, var: float, r: dict, rng: dict) -> None:
    """Candidates with σ > 0 (peak of each regime: L* = ½ + (t − k)/σ², clipped to the range)."""
    inv, cash, lng = c
    p = 0.5 + (t - _rate_exp(-1, r)) / var
    if rng["min"] >= 0:
        _set(inv, 0, -INF, 0, _INV)
    elif p < 0:
        e = max(rng["min"], p)
        _set(inv, e, _growth(e, t, var, r), _CAP if e == rng["min"] else 0, _INV)
    else:
        _set(inv, 0, r["inverse"], _OPEN, _INV)
    lo = max(0, rng["min"])
    u = min(1, max(lo, 0.5 + (t - r["cash"]) / var))
    _set(cash, u, _growth(u, t, var, r), _CAP if u == rng["min"] else 0,
         _CASH if u == 0 else _UND if u == 1 else _BLEND)
    d = 0.5 + (t - _rate_exp(2, r)) / var
    if d > 1:
        e = min(rng["max"], d)
        _set(lng, e, _growth(e, t, var, r), _CAP if e == rng["max"] else 0, _LONG)
    else:
        _set(lng, 1, -INF, 0, _LONG)


def optimizer(fund: dict, rng: dict = DEFAULT_RANGE):
    """Leverage optimizer. `None` if some field is out of range. `solve(cagr, vol)` returns the leverage that
    maximizes log growth (with flags, regime and tie intervals); `grid`,
    `stationary_cagr` and `range_boundary_cagr` are the other functions of the object."""
    if not all(in_field(fd, fund[fd["key"]]) for fd in FIELDS):
        return None
    r = rates(fund)
    ffr = float(fund["ffr"])
    cands = [_cand(), _cand(), _cand()]
    best = _cand()
    state = {"mask": 0}

    def step(t: float, var: float) -> None:
        if var == 0:
            _sigma0(cands, t, r, rng)
        else:
            _sigma_pos(cands, t, var, r, rng)
        s = cands[0]
        if cands[1]["logGrowth"] > s["logGrowth"]:
            s = cands[1]
        if cands[2]["logGrowth"] > s["logGrowth"]:
            s = cands[2]
        finite = math.isfinite(s["logGrowth"])
        base = _scale(s, t, var, r) if finite else 0
        mask = flags = 0
        pick = None
        for i, a in enumerate(cands):
            if a["logGrowth"] == -INF:
                continue
            if a is not s and a["logGrowth"] != s["logGrowth"]:
                if not finite:
                    continue
                tol = max(base, _scale(a, t, var, r))
                if s["logGrowth"] - a["logGrowth"] > 16 * 2.0 ** -52 * tol:
                    continue
            if a["flags"] & _OPEN:
                continue
            mask |= 1 << i
            flags |= a["flags"]
            if pick is None or abs(a["leverage"] - 1) < abs(pick["leverage"] - 1):
                pick = a
        if pick is None:
            pick = cands[0]
        flags |= pick["flags"]
        if mask & (mask - 1) and (not flags & _FLAT or len(_intervals(cands, mask, rng)) > 1):
            flags |= _TIE
        state["mask"] = mask
        _set(best, pick["leverage"], pick["logGrowth"], flags, pick["regime"])

    def solve(cagr: float, vol: float) -> dict:
        step(_log1p(cagr / 100), (vol / 100) ** 2)
        c = 100 * _expm1(best["logGrowth"])
        return {**best, "modeledCagr": c, "cashCagr": ffr, "excessCagr": c - cagr,
                "intervals": _intervals(cands, state["mask"], rng)}

    def grid_(cagrs, vols) -> dict:
        variances = [(v / 100) ** 2 for v in vols]
        values, flags, regimes = [], [], []
        for c in cagrs:
            t = _log1p(c / 100)
            for var in variances:
                step(t, var)
                values.append(best["leverage"])
                flags.append(best["flags"])
                regimes.append(best["regime"])
        return {"values": values, "flags": flags, "regimes": regimes, "columns": len(variances)}

    def stationary_cagr(L: float, vol: float) -> float:
        return 100 * _expm1(_rate_exp(L, r) + (L - 0.5) * (vol / 100) ** 2)

    def range_boundary_cagr(which: str, vol: float) -> float:
        lim = rng[which]
        if not math.isfinite(lim):
            raise ValueError("A contour requires a finite leverage limit.")
        var = (vol / 100) ** 2
        c = _rate_exp(lim, r) + (lim - 0.5) * var

        def probe(t: float) -> bool:
            step(t, var)
            return best["leverage"] > lim if which == "min" else best["leverage"] == lim

        u = probe(c)
        if var > 0 and ((lim < 0 and best["regime"] == _INV) or (lim > 1 and best["regime"] == _LONG)):
            return 100 * _expm1(c)
        d = -0.01 if u else 0.01
        while probe(c + d) == u:
            d *= 2
        f, p = c + min(0, d), c + max(0, d)
        for _ in range(36):
            m = (f + p) / 2
            if probe(m):
                p = m
            else:
                f = m
        return 100 * _expm1((f + p) / 2)

    return types.SimpleNamespace(range=rng, solve=solve, grid=grid_, stationary_cagr=stationary_cagr,
                                 range_boundary_cagr=range_boundary_cagr)


def format_leverage(L: float, flags: int) -> str:
    """Leverage as text (2 decimals, exponential notation from 1e6)."""
    if flags & _UNB:
        return "No finite optimum"
    if L == 0:
        return "0×"
    if abs(L) < 1e6:
        return f"{L:.2f}".replace("-0.00", "0.00") + "×"
    return f"{L:.2e}".replace("e+0", "e+").replace("e-0", "e-") + "×"


# --- entry points ---


def run_letf(setup: dict) -> dict:
    """Table of the LETF calculator (15 CAGRs × 18 volatilities) for the state `setup`."""
    return {"table": grid(setup)}


def run_optimal(setup: dict) -> dict:
    """Table and selection of the optimal-leverage calculator; `setup` has the fund fields, `leverageRange` (label),
    `selectedCagr` and `selectedVolatility`."""
    opt = optimizer(setup, range_by_label(setup.get("leverageRange", DEFAULT_RANGE["label"])))
    if opt is None:
        return {"table": None, "selection": None}
    return {"table": [[opt.solve(c, v) for v in TABLE_VOL] for c in TABLE_CAGR],
            "selection": opt.solve(setup["selectedCagr"], setup["selectedVolatility"])}
