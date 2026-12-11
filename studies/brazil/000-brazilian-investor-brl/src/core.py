"""Rules of study brazil/000: the portfolio in use (portfolio/002's 70/30 account) seen by an investor who contributes in reais.

The account is `oq_tools.tactical.core_sleeve.simulate_account` run in reais: every dollar price is multiplied by the session's PTAX, the Brazilian
assets (IMA-B, IMA-B 5, the CDI index) enter as they are, so the average cost and the result of each sale are in reais, which is the rule of
`core.sim`'s `fx` (Law 14,754; the run proves it on the sleeve alone). The core's funds, the sleeve's weights and the panels come from the files of
portfolio/002, composer/001 and return-stacking/000, loaded under other module names, never copied and never edited.

What lives here is new and small: the dollar prices in reais, the Brazilian series put on the American calendar, the 62 configurations (the bucket C is
a third ticker of the core), the identity gaps, the metrics that are not portfolio/002's and the verdicts of H1 to H6 from the measured numbers (so the
tests can recompute them from the written results).

Everything takes plain frames and series, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.tactical.core_sleeve import simulate_account

STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS, ACCOUNT, WIN = META["bars"], META["account"], META["windows"]
TD = 252
SLEEVE = ["TQQQ", "PSQ", "ZROZ", "BIL"]
BENCH = ["QQQ", "SPY", "IEF"]                       # dollar columns beside the sleeve's: the references and the Treasury bucket
CORE = dict(ACCOUNT["core"])
START, END, START_1995, START_REAL = (pd.Timestamp(WIN[k]) for k in ("start", "end", "start_1995", "start_real"))
STARTS = {int(k): pd.Timestamp(v) for k, v in WIN["starts"].items()}
CRASHES = {k: (pd.Timestamp(v[0]), pd.Timestamp(v[1])) for k, v in WIN["crashes"].items()}
SHARES = META["configs"]["S_sleeve_sweep"]["b"]
BONDS_F = META["configs"]["F_fixed_income_choice"]["bond"]
BONDS_C = META["configs"]["C_bucket_c_sweep"]["bond"]
BRAZILIAN = ("IMA-B", "IMA-B 5", "CDI")
_KW = ("target", "transfer", "band", "contrib", "contrib_mode", "core_band", "exec", "cost", "min_change", "tax_rate", "initial")


# ---- portfolio/002's file -----------------------------------------------------------------------------

@cache
def load_p002():
    """Study portfolio/002's core (the loaders of composer/001 and return-stacking/000, the sleeve's panel, `stats`, `worst_year`), under another module name."""
    path = STUDIES / "portfolio/002-core-plus-m4ux" / "src" / "core.py"
    spec = importlib.util.spec_from_file_location("core_p002", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- the series on the American calendar -------------------------------------------------------------

def on_sessions(s: pd.Series, index: pd.DatetimeIndex, name: str = "the series") -> pd.Series:
    """`s` on the sessions of `index`: the last value up to each session. Raises with the date when the series starts after a session (nothing is back-filled)."""
    out = s.reindex(s.index.union(index)).ffill().reindex(index)
    if out.isna().any():
        raise ValueError(f"{name} has no value up to {out.index[out.isna().to_numpy().argmax()]:%Y-%m-%d}: start the window after its first date")
    return out


def check_gaps(s: pd.Series, name: str, start, end, max_days: int = 10) -> None:
    """Raises with the dates when a daily series has a hole of more than `max_days` calendar days inside the window (a forward-fill would hide it)."""
    w = s.loc[:pd.Timestamp(end)]
    w = pd.concat([w.loc[:pd.Timestamp(start)].tail(1), w.loc[pd.Timestamp(start):]])
    gap = w.index.to_series().diff().dt.days
    if (gap > max_days).any():
        at = gap.idxmax()
        raise ValueError(f"{name} has a hole of {int(gap.max())} days ending on {at:%Y-%m-%d}: re-sync it (`oq-data sync`) before the run")


def to_brl(opens: pd.DataFrame, closes: pd.DataFrame, ptax: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Dollar (opens, closes) in reais: every price times the PTAX of its session (the last rate up to it)."""
    rate = on_sessions(ptax, closes.index, "PTAX")
    return opens.mul(rate.reindex(opens.index), axis=0), closes.mul(rate, axis=0)


def splice(old: pd.Series, new: pd.Series, on) -> pd.Series:
    """`old` up to `on`, then `new` after it, scaled so that the two agree on `on` (the ratio splice). Raises when either has no value on `on`."""
    on = pd.Timestamp(on)
    if on not in old.index or on not in new.index:
        raise ValueError(f"the two sources have no date in common on {on:%Y-%m-%d}: splice on a date both carry")
    return pd.concat([old.loc[:on], new.loc[new.index > on] * (old[on] / new[on])])


def cdi_index(pct_a_day: pd.Series) -> pd.Series:
    """The CDI index: the product of 1 + SGS 12 / 100 over the Brazilian business days."""
    return (1 + pct_a_day / 100).cumprod()


def daily_return(index: pd.Series, sessions: pd.DatetimeIndex) -> pd.Series:
    """The daily return of an index on the American sessions (zero on the first session and on days the index did not move)."""
    return on_sessions(index, sessions).pct_change().fillna(0.0)


def ipca_index(monthly_pct: pd.Series) -> pd.Series:
    """The IPCA index: the product of 1 + SGS 433 / 100, each month dated on the first day of the next month (the month's inflation exists only at its end)."""
    out = (1 + monthly_pct / 100).cumprod()
    out.index = out.index + pd.DateOffset(months=1)
    return out


def irr_real(irr: float, ipca: pd.Series, start, end) -> float:
    """The IRR above the IPCA annualised over the window (`ipca` as of each date, the last value up to it)."""
    a, b = ipca.asof(pd.Timestamp(start)), ipca.asof(pd.Timestamp(end))
    infl = (b / a) ** (365.25 / (pd.Timestamp(end) - pd.Timestamp(start)).days) - 1
    return (1 + irr) / (1 + infl) - 1


def with_fee(index: pd.Series, fee: float) -> pd.Series:
    """The index net of a yearly fee: each session's return less `fee / 252` (the ETF's expense ratio taken daily)."""
    f = 1 + index.pct_change() - fee / TD
    f.iloc[0] = 1.0
    return index.iloc[0] * f.cumprod()


# ---- the account in reais ----------------------------------------------------------------------------

def account_prices(closes: pd.DataFrame, opens: pd.DataFrame, funds: pd.DataFrame, ptax: pd.Series, brazil: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(opens, closes) of the account in reais on the panel's sessions: the sleeve's tickers, QQQ, SPY and IEF from the panel and the core's funds, all times the
    PTAX, then the Brazilian columns as they are. The core, the references and the buckets trade only at the close, so their open is the close; only the
    sleeve's tickers keep their open."""
    idx = closes.index
    cl = closes[[*SLEEVE, *BENCH]].join(funds[list(CORE)].reindex(idx))
    op = opens[SLEEVE].join(cl[[*BENCH, *CORE]])
    o, c = to_brl(op, cl, ptax)
    bz = brazil.reindex(idx)
    return o.join(bz), c.join(bz)


def abc(a: float, b: float, c: float, bond: str | None) -> tuple[dict, float]:
    """(core weights, sleeve target) of the A/B/C split: A the core's funds (GDE 55%, RSST 45% of it), B the sleeve, C the bucket `bond`, a third ticker of the core.
    A core with nothing in it (the sleeve alone) keeps the usual funds, which the account then never buys (target 1)."""
    core = {t: w * a for t, w in CORE.items() if w * a > 1e-12}
    if c > 1e-12:
        core[bond] = c
    return (core or dict(CORE)), b


@dataclass(frozen=True)
class Config:
    key: str                    # "S|<b>", "F|<bond>|<c>", "C|<bond>|<c>" or "P002"
    family: str                 # S, F, C or P002
    a: float
    b: float
    c: float
    bond: str | None
    core_band: float | None     # the account's core band; None in portfolio/002's rule

    @property
    def core(self) -> dict:
        return abc(self.a, self.b, self.c, self.bond)[0]

    @property
    def target(self) -> float:
        return self.b


def configs() -> list[Config]:
    """The registered 62: 11 shares of the sleeve, 20 fixed-income choices at 30% sleeve, 30 bucket C sweeps and portfolio/002's rule at 30%."""
    band, r = ACCOUNT["core_band"], lambda x: round(x, 10)
    out = [Config(f"S|{b:.1f}", "S", r(1 - b), b, 0.0, None, band) for b in SHARES]
    F = META["configs"]["F_fixed_income_choice"]
    out += [Config(f"F|{bond}|{c:.1f}", "F", r(0.7 - c), F["b"], c, bond, band) for bond in BONDS_F for c in F["c"]]
    Cc = META["configs"]["C_bucket_c_sweep"]
    out += [Config(f"C|{bond}|{c:.1f}", "C", r(0.7 * (1 - c)), r(0.3 * (1 - c)), c, bond, band) for bond in BONDS_C for c in Cc["c"]]
    out.append(Config("P002", "P002", 0.7, 0.3, 0.0, None, None))
    return out


def run_account(prices: tuple[pd.DataFrame, pd.DataFrame], W: pd.DataFrame, start, end=None, *, cfg: Config | None = None, **over):
    """`simulate_account` with the registered account (meta.yaml `account`), the configuration's core, target and core band, and `over` changed. Only the columns
    the account trades are passed, so a Brazilian series that starts later does not matter to a window that does not use it."""
    op, cl = prices
    args = {k: ACCOUNT[k] for k in _KW}
    if cfg is not None:
        args |= {"target": cfg.target, "core_band": cfg.core_band}
    args |= over
    core = over.pop("core", None) or (cfg.core if cfg is not None else CORE)
    args.pop("core", None)
    cols = list(dict.fromkeys([*SLEEVE, *core]))
    return simulate_account(core, W, op[cols], cl[cols], start=start, end=end, **args)


def identity_gaps(usd_fx, brl, ptax: pd.Series) -> dict:
    """Two `core.sim` runs against each other: the dollar prices with `fx=ptax` (`usd_fx`) and the same prices already in reais with the initial capital scaled
    by the rate of the day the capital is first invested (`brl`; the caller picks the day). The largest relative gap of the yearly realized result (in reais in both) and the relative gap of the final equity (dollars times
    the last rate against reais)."""
    ra, rb = usd_fx.net.taxes["realized"], brl.net.taxes["realized"]
    live = rb.abs() > 0
    last = ptax.reindex(usd_fx.net.equity.index, method="ffill").iloc[-1]
    return {"tax_realized": float((ra[live] / rb[live] - 1).abs().max()), "equity_final": float(abs(usd_fx.net.equity.iloc[-1] * last / brl.net.equity.iloc[-1] - 1))}


def direct_index_account(flows: pd.Series, index: pd.Series, initial: float) -> float:
    """What the contributions are worth at the end when each is put in the index at its own close (no cost, no tax): the identity of the account with the whole balance in a bucket."""
    ix = index.reindex(flows.index)
    return float(initial * ix.iloc[-1] / ix.iloc[0] + (flows[flows != 0] * ix.iloc[-1] / ix[flows != 0]).sum())


# ---- the metrics -------------------------------------------------------------------------------------

def excess_curve(unit: pd.Series, cdi: pd.Series) -> pd.Series:
    """The curve of the unit's daily return less the CDI's (what the gates read: they take no risk-free rate, and the CDI is about 10% a year)."""
    r = unit.pct_change() - cdi.reindex(unit.index)
    r.iloc[0] = 0.0
    return (1 + r).cumprod()


def crash_returns(unit: pd.Series) -> dict:
    """The unit curve's return over each crash window (peak to trough of the S&P 500); NaN when the window is outside the run."""
    out = {}
    for k, (a, b) in CRASHES.items():
        s = unit.loc[a:b]
        out[k] = float(s.iloc[-1] / s.iloc[0] - 1) if len(s) > 1 and s.index[0] <= a + pd.Timedelta(days=5) else float("nan")
    return out


# ---- the verdicts ------------------------------------------------------------------------------------

def _row(rows: list[dict], key: str, lens: str = "brl") -> dict:
    hit = [r for r in rows if r["key"] == key and r["lens"] == lens]
    if len(hit) != 1:
        raise KeyError(f"expected one row for {key!r} in the {lens!r} lens, found {len(hit)}")
    return hit[0]


def verdicts(rows: list[dict], gates_passed: int, bars: dict = BARS) -> dict:
    """H1 to H6 from the measured numbers: `rows` (key, lens "brl" or "usd", irr, max_dd) of the main window and the required gates the F|IMA-B 5|0.2 excess passed."""
    g, eps, out = (lambda k, lens="brl": _row(rows, k, lens)), 1e-12, {}
    b = bars["h1"]
    m = {"core_gap": g("S|0.0")["max_dd"] - g("S|0.0", "usd")["max_dd"], "base_gap": g("S|0.3")["max_dd"] - g("S|0.3", "usd")["max_dd"],
         "dd_core_brl": g("S|0.0")["max_dd"], "dd_core_usd": g("S|0.0", "usd")["max_dd"], "dd_base_brl": g("S|0.3")["max_dd"], "dd_base_usd": g("S|0.3", "usd")["max_dd"]}
    out["H1"] = {"pass": bool(m["core_gap"] >= b["core_dd_gap_min"] - eps and m["base_gap"] > b["base_dd_gap_min"]), "measured": m}
    b = bars["h2"]
    m = {"delta_irr": g("S|0.3")["irr"] - g("S|0.0")["irr"], "delta_dd": g("S|0.3")["max_dd"] - g("S|0.0")["max_dd"]}
    out["H2"] = {"pass": bool(m["delta_irr"] >= b["delta_irr_min"] - eps and abs(m["delta_dd"]) <= b["abs_delta_dd_max"] + eps), "measured": m}
    b, ok, m = bars["h3"], True, {}
    for c in b["c"]:
        ima = g(f"F|IMA-B 5|{c}")
        others = [g(f"F|{x}|{c}") for x in BONDS_F if x != "IMA-B 5"]
        m[str(c)] = {"irr_gap": ima["irr"] - max(o["irr"] for o in others), "dd_gap": ima["max_dd"] - max(o["max_dd"] for o in others)}
        ok &= m[str(c)]["irr_gap"] >= -b["irr_tol"] - eps and m[str(c)]["dd_gap"] >= -b["dd_tol"] - eps
    out["H3"] = {"pass": bool(ok), "measured": m}
    b, ok, m = bars["h4"], True, {}
    c, lo = b["c"], 0.2
    ima = g(f"F|IMA-B 5|{c}")
    for bond in b["bonds"]:
        x, x2 = g(f"F|{bond}|{c}"), g(f"F|{bond}|{lo}")
        m[bond] = {"dd_deeper": ima["max_dd"] - x["max_dd"], "irr_lower": ima["irr"] - x["irr"], "dd_c04_minus_c02": x["max_dd"] - x2["max_dd"]}
        ok &= m[bond]["dd_deeper"] >= b["dd_deeper_min"] - eps and m[bond]["irr_lower"] >= b["irr_lower_min"] - eps and m[bond]["dd_c04_minus_c02"] < 0
    out["H4"] = {"pass": bool(ok), "measured": m}
    b = bars["h5"]
    steps = [g("S|0.3")] + [g(f"C|IMA-B 5|{k / 10:.1f}") for k in range(1, round(b["c_max"] * 10) + 1)]
    irr, dd = [s["irr"] for s in steps], [s["max_dd"] for s in steps]
    n = len(steps) - 1
    m = {"irr": irr, "max_dd": dd, "cost_per_10pp": (irr[0] - irr[-1]) / n, "dd_removed_per_10pp": (dd[-1] - dd[0]) / n}
    lo, hi = b["cost_per_10pp_range"]
    out["H5"] = {"pass": bool(all(y < x for x, y in zip(irr, irr[1:])) and all(y > x for x, y in zip(dd, dd[1:])) and lo - eps <= m["cost_per_10pp"] <= hi + eps
                              and m["dd_removed_per_10pp"] >= b["dd_removed_per_10pp_min"] - eps), "measured": m}
    out["H6"] = {"pass": gates_passed <= bars["h6"]["max_passed_required"], "measured": {"passed_required": gates_passed}}
    return out
