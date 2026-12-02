"""Retirement Savings Calculator.

Continuous-time model per contribution period: contribution k = contribution · e^(⌊(k-1)/t⌋·r) (r = inflation,
raise or 0), growth e^(rate/t) per period; the real version discounts e^(-inflation·k/t). `sample(ages, rate)`
returns the balance at each age (a fractional period grows at continuous interest), `target_age()` the first age at
which the balance reaches the target. The sensitivity grid (`grid`) crosses retirement ages × returns.
`run(state)` takes `{plan, ageRange, returnRange, ...}` and returns
`{annual, trajectory, targetAge, atRetirement, grid}`.
"""

from __future__ import annotations

import math

CADENCES = {"weekly": 52, "biweekly": 26, "semimonthly": 24, "monthly": 12, "everyTwoMonths": 6, "quarterly": 4,
            "everyFourMonths": 3, "semiannually": 2, "annually": 1}

# Floating-point slack of the floor: 2·2⁻⁵²·100.
SLACK = 2 * 2 ** -52 * 100

RANGES = {"narrow": {"ages": 5, "rates": 2}, "standard": {"ages": 10, "rates": 5}, "wide": {"ages": 20, "rates": 10}}

ENUMS = {"cadence": list(CADENCES), "adjustment": ["inflation", "constant", "increase"], "stop": ["coast", "retirement"],
         "returnBasis": ["nominal", "real"], "targetBasis": ["nominal", "real"], "displayBasis": ["nominal", "real"]}
NUMBERS = {"currentAge": "a current age", "initial": "starting savings", "contribution": "a contribution amount",
           "increase": "an annual contribution increase", "coastAge": "a coasting age",
           "annualReturn": "an annual investment return", "inflation": "an inflation rate",
           "retirementAge": "a retirement age", "goal": "a savings target"}


def default_plan() -> dict:  # y
    return {"currentAge": 35, "initial": 250000, "cadence": "monthly", "contribution": 1000, "adjustment": "inflation",
            "increase": 2, "stop": "coast", "coastAge": 55, "annualReturn": 9, "returnBasis": "nominal",
            "inflation": 3, "retirementAge": 65, "goal": 2000000, "targetBasis": "real", "displayBasis": "real"}


def convert_rate(rate: float, inflation: float, basis: str) -> float:  # b
    r = math.log1p(inflation / 100)
    return 100 * math.expm1(math.log1p(rate / 100) + (r if basis == "nominal" else -r))


def convert_amount(amount: float, inflation: float, years: float, basis: str) -> float:  # x
    return amount * math.exp((years if basis == "nominal" else -years) * math.log1p(inflation / 100))


def floor_slack(x: float, t: float) -> int:  # C
    return math.floor((x + SLACK) * t)


def model(e: dict):  # w
    """Returns (sample, target_age) of plan `e`."""
    t = CADENCES[e["cadence"]]
    n = math.log1p(e["inflation"] / 100)
    r = n if e["adjustment"] == "inflation" else math.log1p(e["increase"] / 100) if e["adjustment"] == "increase" else 0
    i = (e["coastAge"] if e["stop"] == "coast" else 100) - e["currentAge"]
    a = 0 if e["contribution"] == 0 else floor_slack(i, t)
    o = [{"nominal": 0, "real": 0, "nominalTotal": 0, "realTotal": 0}]
    for k in range(1, a + 1):
        nom = e["contribution"] * math.exp(math.floor((k - 1) / t) * r)
        real = nom * math.exp((-n * k) / t)
        c = o[k - 1]
        o.append({"nominal": nom, "real": real, "nominalTotal": c["nominalTotal"] + nom,
                  "realTotal": c["realTotal"] + real})

    def path(rate: float) -> dict:  # s
        i = math.log1p(rate / 100)
        s = i if e["returnBasis"] == "nominal" else i + n
        c = i if e["returnBasis"] == "real" else i - n
        l = math.exp(s / t)
        u = math.exp(c / t)
        d = [e["initial"]]
        f = [e["initial"]]
        for k in range(1, a + 1):
            m = o[k]
            d.append(e["initial"] + m["nominalTotal"] if s == 0 else d[k - 1] * l + m["nominal"])
            f.append(e["initial"] + m["realTotal"] if c == 0 else f[k - 1] * u + m["real"])
        return {"nominal": d, "real": f, "nominalLog": s, "realLog": c}

    base = path(e["annualReturn"])

    def sample(ages, rate=None) -> list[dict]:  # l
        rate = e["annualReturn"] if rate is None else rate
        p = base if rate == e["annualReturn"] else path(rate)
        out = []
        for age in ages:
            rr = age - e["currentAge"]
            s = min(a, floor_slack(rr, t))
            c = max(0, rr - s / t)
            nom = p["nominal"][s] * math.exp(p["nominalLog"] * c)
            real = p["real"][s] * math.exp(p["realLog"] * c)
            d = e["displayBasis"] == "real"
            bal = real if d else nom
            contrib = o[s]["realTotal"] if d else o[s]["nominalTotal"]
            capital = e["initial"] + contrib
            target = e["goal"] if e["targetBasis"] == e["displayBasis"] else convert_amount(
                e["goal"], e["inflation"], rr, e["displayBasis"])
            g = real if e["targetBasis"] == "real" else nom
            out.append({"age": age, "nominal": nom, "real": real, "balance": bal, "contributions": contrib,
                        "capital": capital, "target": target, "growth": bal - capital, "gap": bal - target,
                        "attainment": g / e["goal"]})
        return out

    def target_age():  # u
        series = base[e["targetBasis"]]
        rl = base["realLog"] if e["targetBasis"] == "real" else base["nominalLog"]
        for k in range(a + 1):
            off = k / t
            s = series[k]
            if s >= e["goal"]:
                return e["currentAge"] + off
            nxt = 100 - e["currentAge"] if k == a else (k + 1) / t
            if rl > 0 and s > 0:
                g = (e["goal"] - s) / s
                m = (math.log1p(g) if math.isfinite(g) else math.log(e["goal"]) - math.log(s)) / rl
                if m <= nxt - off + SLACK:
                    return e["currentAge"] + min(nxt, off + max(0, m))
        return None

    return sample, target_age


def age_grid(e: dict, t: int) -> list[float]:  # D
    """Ages of the table: start, every 1/t up to retirement and retirement (+ the coast age when t = 12)."""
    n = e["retirementAge"] - e["currentAge"]
    r = [e["currentAge"]]
    k = 1
    while k / t < n - SLACK:
        r.append(e["currentAge"] + k / t)
        k += 1
    if n > 0:
        r.append(e["retirementAge"])
    if (t == 12 and e["stop"] == "coast" and e["currentAge"] < e["coastAge"] < e["retirementAge"]
            and not any(abs(x - e["coastAge"]) <= SLACK for x in r)):
        r.append(e["coastAge"])
        r.sort()
    return r


def format_age(e: float) -> str:  # O
    """Age as displayed: "63 yr 10 mo" (months rounded half up, like Math.round)."""
    t = math.floor(e * 12 + 0.5)
    return str(t // 12) + (f" yr {t % 12} mo" if t % 12 else "")


def _fixed10(x: float) -> float:
    """JS `Number(x.toFixed(10))`."""
    return float(f"{x:.10f}")


def axis(center: float, step: float, lo: float, hi: float, subdivisions: int) -> dict:  # Et
    pts = {center}
    for i in range(-5, 6):
        if i == 0:
            continue
        pts.add(max(lo, min(hi, _fixed10(center + (i * step) / 5))))
    values, ticks = [], []
    srt = sorted(pts)
    for idx, v in enumerate(srt):
        ticks.append(len(values))
        values.append(v)
        if idx + 1 < len(srt):
            nxt = srt[idx + 1]
            for k in range(1, subdivisions):
                r = _fixed10(v + ((nxt - v) * k) / subdivisions)
                if values[-1] < r < nxt:
                    values.append(r)
    return {"values": values, "ticks": ticks, "selected": values.index(center)}


def sensitivity_grid(e: dict, sample, age_range: str, return_range: str) -> dict:  # Dt
    ages = axis(e["retirementAge"], RANGES[age_range]["ages"], e["currentAge"], 100, 8)
    rates = axis(e["annualReturn"], RANGES[return_range]["rates"], min(-99.99, e["annualReturn"]), math.inf, 4)
    rows = [sample(ages["values"], rate) for rate in rates["values"]]
    return {"ages": ages, "rates": rates, "rows": rows, "selected": {"row": rates["selected"], "col": ages["selected"]}}


def validate(e) -> dict:  # B
    """{plan, error}: the validated plan (numbers converted) or the error message."""
    def err(m):
        return {"plan": None, "error": m}

    if not isinstance(e, dict):
        return err("Enter your retirement assumptions.")
    for k, allowed in ENUMS.items():
        if not isinstance(e.get(k), str) or e[k] not in allowed:
            return err(f"Choose a valid {k}.")
    n = {}
    for k, label in NUMBERS.items():
        a = _to_number(e.get(k))
        if a is None and ((k == "coastAge" and e["stop"] == "retirement")
                          or (k == "increase" and e["adjustment"] != "increase")):
            a = default_plan()[k]
        if a is None:
            return err(f"Enter {label}.")
        n[k] = a
    i = {**n, **{k: e[k] for k in ENUMS}}
    if i["currentAge"] < 0 or i["currentAge"] > 100:
        return err("Current age must be between 0 and 100.")
    if i["retirementAge"] < i["currentAge"] or i["retirementAge"] > 100:
        return err("Retirement age must be between your current age and 100.")
    if i["stop"] == "coast" and (i["coastAge"] < i["currentAge"] or i["coastAge"] > 100):
        return err("Coasting age must be between your current age and 100.")
    if i["initial"] < 0 or i["contribution"] < 0:
        return err("Starting savings and contributions must be zero or more.")
    if i["goal"] <= 0:
        return err("Enter a savings target greater than zero.")
    if i["annualReturn"] <= -100 or i["inflation"] <= -100 or (i["adjustment"] == "increase" and i["increase"] <= -100):
        return err("Annual rates must be greater than −100%.")
    a = 100 - i["currentAge"]
    o = math.log1p(i["annualReturn"] / 100)
    s = math.log1p(i["inflation"] / 100)
    c = o if i["returnBasis"] == "nominal" else o + s
    l = s if i["adjustment"] == "inflation" else math.log1p(i["increase"] / 100) if i["adjustment"] == "increase" else 0
    u = max(0, c, c - s, l, l - s, abs(s))
    d = math.log(max(1, i["initial"], i["goal"], i["contribution"])) + math.log1p(52 * a)
    if (d + a * u > 700 or d + a * u - math.log(i["goal"]) > 700 or abs(s) * a > 700
            or math.log(i["goal"]) - abs(s) * a < -700):
        return err("These assumptions exceed the numerical range through age 100. Reduce the rates or dollar amounts.")
    return {"plan": i, "error": ""}


def _to_number(x):  # z
    if isinstance(x, bool) or not isinstance(x, (int, float, str)):
        return None
    if isinstance(x, str):
        if not x.strip():
            return None
        try:
            x = float(x)
        except ValueError:
            return None
    return x if math.isfinite(x) else None


def run(state: dict) -> dict:
    plan = state["plan"]
    sample, target_age = model(plan)
    return {
        "annual": sample(age_grid(plan, 1)),
        "trajectory": sample(age_grid(plan, 12)),
        "targetAge": target_age(),
        "atRetirement": sample([plan["retirementAge"]])[0],
        "grid": sensitivity_grid(plan, sample, state.get("ageRange", "standard"), state.get("returnRange", "standard")),
    }
