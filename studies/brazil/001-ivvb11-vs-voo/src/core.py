"""Rules of study brazil/001: the S&P 500 bought from Brazil through four access paths, measured in reais.

Every path is one `oq_tools.core.sim.simulate` of a fund held in full: IVVB11 on the B3 (reais, no exchange), VOO and CSPX bought abroad (dollars; the reais
go in through `to_usd` and come back through `brl_value`, and the 15% tax is the simulator's `fx=ptax, carry_loss=True` of Law 14,754). No tax engine lives
here: what is new is the exchange arithmetic around the simulator (spread and IOF by date), the curves in reais on the PTAX calendar, the entry dates and
the verdicts of H1 to H7 from the measured numbers (so the tests can recompute them from the written results).

Everything takes plain frames and series, so the tests run on synthetic prices.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.core.backtest import xirr
from oq_tools.core.sim import IBKR_FIXED, IBKR_TIERED, simulate

STUDY = Path(__file__).resolve().parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS, PATHS = META["bars"], META["paths"]
ORDER = list(PATHS)                       # B3_IVVB11 first: it is the benchmark
BASE, FOREIGN = ORDER[0], ORDER[1:]
COMMISSIONS = {"IBKR_TIERED": IBKR_TIERED, "IBKR_FIXED": IBKR_FIXED}
INITIAL, MONTHLY = float(META["contributions"]["initial"]), float(META["contributions"]["monthly"])
WIN = META["windows"]
MAIN_START, MAIN_END = pd.Timestamp(WIN["main"]["start"]), pd.Timestamp(WIN["main"]["end"])
POST_START, POST_END = pd.Timestamp(WIN["post"]["start"]), pd.Timestamp(WIN["post"]["end"])
IOF_RETURN = float(META["iof_return"])


# ---- exchange arithmetic -------------------------------------------------------------------------------

def iof_at(day, schedule: list[dict] | None = None) -> float:
    """The IOF on a remittance abroad ordered on `day`: the rate of the last row of the schedule that started by then. Raises before the first row."""
    rows = META["iof_schedule"] if schedule is None else schedule
    day, rate = pd.Timestamp(day), None
    for r in rows:
        if pd.Timestamp(r["from"]) <= day:
            rate = float(r["rate"])
    if rate is None:
        raise ValueError(f"no IOF rate in force on {day:%Y-%m-%d}: the schedule starts on {pd.Timestamp(rows[0]['from']):%Y-%m-%d}; add the earlier row with its source to meta.yaml")
    return rate


def to_usd(brl: float, ptax: float, spread: float, iof: float) -> float:
    """Reais sent abroad as dollars: at the PTAX, less the spread of the channel, less the IOF."""
    return brl / ptax * (1.0 - spread) * (1.0 - iof)


def to_brl(usd: float, ptax: float, spread: float, iof: float) -> float:
    """Dollars brought back as reais: at the PTAX, less the spread, less the IOF of the way back."""
    return usd * ptax * (1.0 - spread) * (1.0 - iof)


def brl_value(liq_gross: float, liq_net: float, ptax_end: float, spread: float, iof_return: float) -> float:
    """What the investor gets in reais when everything is sold on the last day: the dollars before the tax come back at the PTAX less spread and IOF, and the tax
    (liquidation before less after, dollars at the last PTAX = the reais the simulator computed) is paid in reais, outside the exchange."""
    return to_brl(liq_gross, ptax_end, spread, iof_return) - (liq_gross - liq_net) * ptax_end


def check_gaps(s: pd.Series, name: str, start, end, max_days: int = 10) -> None:
    """Raises with the dates when a daily series has a hole of more than `max_days` calendar days inside the window (a forward-fill would hide it)."""
    w = s.loc[:pd.Timestamp(end)]
    w = pd.concat([w.loc[:pd.Timestamp(start)].tail(1), w.loc[pd.Timestamp(start):]])
    gap = w.index.to_series().diff().dt.days
    if (gap > max_days).any():
        raise ValueError(f"{name} has a hole of {int(gap.max())} days ending on {gap.idxmax():%Y-%m-%d}: re-sync it (`oq-data sync`) before the run")


def month_firsts(ptax: pd.Series, first: str, last: str) -> pd.DatetimeIndex:
    """The first Brazilian business day (a PTAX date) of each month from `first` to `last` (YYYY-MM)."""
    d = ptax.index[(ptax.index >= pd.Timestamp(first + "-01")) & (ptax.index < pd.Timestamp(last + "-01") + pd.offsets.MonthBegin(1))]
    return pd.DatetimeIndex(d.to_series().groupby(d.to_period("M")).first().to_numpy())


# ---- one path ------------------------------------------------------------------------------------------

@dataclass
class Run:
    path: str
    res: object                        # SimResult
    sessions: pd.DatetimeIndex         # the fund's sessions of the run
    ptax: pd.Series                    # the PTAX on the business days of the window, `end` included
    paid: list = field(default_factory=list)      # [(date, reais paid in)], the first is the entry
    spread: float = 0.0
    iof_in: list = field(default_factory=list)    # the IOF of each payment
    iof_out: float = 0.0
    foreign: bool = False


def _commission(spec, mult: float) -> dict | None:
    c = COMMISSIONS[spec] if isinstance(spec, str) else spec
    return None if not c else {**c, **{k: v * mult for k, v in c.items() if k in ("per_share", "min")}}


def run_path(name: str, bars: pd.DataFrame, ptax: pd.Series, start, end, *, monthly: pd.DatetimeIndex | None = None, initial: float = INITIAL,
             monthly_brl: float = MONTHLY, mult: float = 1.0, delay: int = 0, whole: bool = False, exec_mode: str = "next_open", **over) -> Run:
    """One lump sum (and, with `monthly`, a contribution on each of those dates) held in the fund `name` from `start` to `end`.

    `mult` multiplies the exchange spread, the IOF (in and out), the commission and the cost; `delay` is more sessions before the order; `whole` buys whole shares;
    `exec_mode` is the simulator's `exec` (`close` is only for the identities that compare with a close-to-close ratio).
    `over` replaces a parameter of the path (spread, cost, commission, dividend_tax, tax_rate, iof ('schedule', a rate or None), iof_return)."""
    cfg = {**PATHS[name], **{k: v for k, v in over.items() if k not in ("tax_rate", "iof", "iof_return")}}
    foreign = bool(cfg["fx"])
    bars = bars.loc[pd.Timestamp(start):pd.Timestamp(end)]
    idx = bars.index
    cal = ptax.loc[idx[0]:pd.Timestamp(end)]
    cal = cal.reindex(cal.index.union([pd.Timestamp(end)])).ffill()
    spread = cfg["spread"] * mult
    iof_mode = over.get("iof", "schedule" if cfg["iof"] else None)
    iof_of = (lambda d: 0.0) if iof_mode is None else (lambda d: iof_at(d) * mult) if iof_mode == "schedule" else (lambda d: float(iof_mode) * mult)
    dates = [idx[0]] + ([] if monthly is None else [d for d in monthly if idx[0] < d <= pd.Timestamp(end)])
    brl = [initial] + [monthly_brl] * (len(dates) - 1)
    rate = lambda d: float(ptax.asof(d))  # noqa: E731
    usd = [to_usd(b, rate(d), spread, iof_of(d)) if foreign else b for b, d in zip(brl, dates)]
    iofs = [iof_of(d) if foreign else 0.0 for d in dates]
    w = pd.DataFrame({name: 1.0}, index=idx)
    if delay:
        w = w.shift(delay).fillna(0.0)
    div = None
    if cfg["dividends"]:
        div = pd.DataFrame({name: bars["div"].fillna(0.0)})
    kw = dict(exec=exec_mode, cost=cfg["cost"] * mult, tax_rate=over.get("tax_rate", cfg["tax"]["rate"]), carry_loss=cfg["tax"]["carry_loss"], initial=usd[0],
              fx=ptax if cfg["tax"]["fx"] else None, commission=_commission(cfg["commission"], mult), whole_shares=whole, dividends=div,
              dividend_tax=cfg["dividend_tax"], schedule=None if div is None else bars.index[bars["div"].fillna(0.0) > 0])
    contrib = None if len(dates) == 1 else pd.Series(usd[1:], index=dates[1:])
    res = simulate(w, bars[["o"]].rename(columns={"o": name}), bars[["c"]].rename(columns={"c": name}), contributions=contrib, **kw)
    return Run(name, res, idx, cal, list(zip(dates, brl)), spread, iofs, over.get("iof_return", IOF_RETURN) * (mult if "iof_return" not in over else 1.0), foreign)


def final_brl(run: Run, *, net: bool = True) -> float:
    """The value in reais on the last day after the exit costs (and the tax when `net`)."""
    g, n = run.res.gross.liquidation_after_tax, run.res.net.liquidation_after_tax
    if not run.foreign:
        return n if net else g
    return brl_value(g, n if net else g, float(run.ptax.iloc[-1]), run.spread, run.iof_out)


def tax_brl(run: Run) -> float:
    """The tax in reais (the simulator's, at the last PTAX for a foreign path)."""
    gap = run.res.gross.liquidation_after_tax - run.res.net.liquidation_after_tax
    return gap * (float(run.ptax.iloc[-1]) if run.foreign else 1.0)


def irr(run: Run, *, net: bool = True) -> float:
    """The yearly internal rate of the flows in reais (a fraction), the value after every cost the last flow."""
    dates = [d for d, _ in run.paid] + [run.ptax.index[-1]]
    flows = [-b for _, b in run.paid] + [final_brl(run, net=net)]
    return xirr(dates, flows) / 100.0


def curve(run: Run, *, net: bool = True) -> pd.Series:
    """The path's curve in reais on the PTAX calendar for a lump sum: it starts at the reais paid in (so the exchange and the IOF of the way in are the first
    day's return), follows the equity in reais and ends on the value after the exit costs and the tax (the last day's return)."""
    eq = (run.res.net if net else run.res.gross).equity
    cal = run.ptax.index
    v = eq.reindex(eq.index.union(cal)).ffill().reindex(cal)
    v = v * (run.ptax if run.foreign else 1.0)
    v.iloc[0] = run.paid[0][1]
    v.iloc[-1] = final_brl(run, net=net)
    return v


def twr_returns(run: Run, *, net: bool = True) -> pd.Series:
    """The daily return in reais net of what was paid in (for a run with contributions): the equity less the flows of the day, over yesterday's equity."""
    eq = (run.res.net if net else run.res.gross).equity
    cal = run.ptax.index
    v = eq.reindex(eq.index.union(cal)).ffill().reindex(cal) * (run.ptax if run.foreign else 1.0)
    flow = run.res.net.contributions
    pos = cal.searchsorted(flow.index[flow > 0], side="left")
    f = pd.Series(0.0, index=cal)
    for p, a in zip(pos, flow[flow > 0]):
        f.iloc[min(p, len(cal) - 1)] += a * (float(run.ptax.iloc[min(p, len(cal) - 1)]) if run.foreign else 1.0)
    return ((v - f) / v.shift(1) - 1.0).iloc[1:]


def cagr(final: float, paid: float, start, end) -> float:
    return (final / paid) ** (365.25 / (pd.Timestamp(end) - pd.Timestamp(start)).days) - 1.0


def max_drawdown(c: pd.Series) -> float:
    return float((c / c.cummax() - 1.0).min())


def excess_curve(path: pd.Series, base: pd.Series) -> pd.Series:
    """cumprod(1 + r_path - r_base) on the common dates, starting at 1."""
    r = (path.pct_change() - base.pct_change()).dropna()
    return (1.0 + r).cumprod()


def tracking_error(path: pd.Series, base: pd.Series) -> float:
    """The standard deviation of the monthly return difference, times the square root of 12 (a fraction)."""
    m = pd.concat({"p": path, "b": base}, axis=1).resample("ME").last().pct_change().dropna()
    return float((m["p"] - m["b"]).std() * np.sqrt(12))


def synthetic_tr(bars: pd.DataFrame, ptax: pd.Series, keep: float, start, end, amount: float = INITIAL) -> float:
    """A dollar index with `keep` of its dividends reinvested at the ex-date close, no cost, in reais at the PTAX, bought at the close of `start`: the value on `end`."""
    b = bars.loc[pd.Timestamp(start):pd.Timestamp(end)]
    r = (b["c"] + keep * b["div"].fillna(0.0)) / b["c"].shift(1) - 1.0
    growth = float((1.0 + r.iloc[1:]).prod())
    return amount * growth * float(ptax.asof(b.index[-1])) / float(ptax.asof(b.index[0]))


def post_arithmetic(post: dict) -> dict:
    """The post's own numbers redone: shares x end price x end dollar, against the final value it printed."""
    out = {}
    for k in ("voo", "ivvb11"):
        p = post[k]
        fx = post["dollar"]["end"] if k == "voo" else 1.0
        final = p["shares"] * p["price_end"] * fx
        out[k] = {"final": final, "printed": p["final_brl"], "gap": final - p["final_brl"], "return": final / post["invested_brl"] - 1.0}
    out["dollar_change"] = post["dollar"]["end"] / post["dollar"]["start"] - 1.0
    return out


def component_drop(base: float, without: float) -> float:
    """What a component cost: the final value without it less the final value with it."""
    return without - base


# ---- verdicts ------------------------------------------------------------------------------------------

def gap(s: dict, kind: str, path: str) -> float:
    """The IRR of `path` less B3_IVVB11's (fractions a year), `kind` = 'lump' or 'dca'."""
    return s["main"][kind][path]["irr"] - s["main"][kind][BASE]["irr"]


def verdicts(s: dict) -> dict:
    """H1 to H7 from the measured numbers of the summary, with the registered bars."""
    b = BARS
    p = s["post"]
    h1a = p["price_only"]["VOO"] < p["price_only"]["IVVB11"]
    pts = 100.0 * (p["total_return"]["VOO"] - p["price_only"]["IVVB11"]) / s["invested"]
    g2, share = gap(s, "lump", "IBKR_CSPX"), s["entry_dates"]["share_above"]["IBKR_CSPX"]
    g3, g4v, g4i = gap(s, "lump", "IBKR_VOO"), gap(s, "lump", "INTER_VOO"), gap(s, "lump", "IBKR_VOO")
    d = s["decomposition"]["IBKR_VOO"]
    dca = {k: gap(s, "dca", k) for k in FOREIGN}
    lump = {k: gap(s, "lump", k) for k in FOREIGN}
    out = {
        "H1": {"pass": bool(h1a and pts >= b["h1"]["tr_gap_min_points"]), "measured": {"voo_price_below_ivvb11": bool(h1a), "voo_tr_over_ivvb11_points": pts}},
        "H2": {"pass": bool(g2 >= b["h2"]["gap_min"] and share >= b["h2"]["share_of_entry_dates_min"]), "measured": {"gap": g2, "share_of_entry_dates_above": share}},
        "H3": {"pass": bool(abs(g3) <= b["h3"]["abs_gap_max"]), "measured": {"gap": g3}},
        "H4": {"pass": bool(g4v < b["h4"]["gap_max"] and g4v < g4i), "measured": {"gap_inter": g4v, "gap_ibkr_voo": g4i}},
        "H5": {"pass": bool(d["retention"] > d["spread"] + d["iof"]), "measured": {"retention": d["retention"], "spread_plus_iof": d["spread"] + d["iof"]}},
        "H6": {"pass": bool(dca["IBKR_CSPX"] >= b["h6"]["cspx_gap_min"] and dca["INTER_VOO"] < lump["INTER_VOO"] and dca["IBKR_VOO"] < lump["IBKR_VOO"]),
               "measured": {"dca_gaps": dca, "lump_gaps": lump}},
        "H7": {"pass": bool(s["gates"]["IBKR_CSPX"]["passed_required"] <= b["h7"]["max_passed_required"]), "measured": {"passed_required": s["gates"]["IBKR_CSPX"]["passed_required"]}},
    }
    return out
