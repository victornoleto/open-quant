"""Study brazil/001: the S&P 500 bought from Brazil through four access paths (IVVB11 at the B3, VOO through the Inter global account, VOO and CSPX through
Interactive Brokers), in reais, after exchange spread, IOF by date, commissions, the dividend withholding and the 15% tax on the gain in reais.

`uv run python studies/brazil/001-ivvb11-vs-voo/src/run.py` writes results/ and assets/ and prints the verdicts; `--tables` rebuilds results/tables.md from the
written summary with no run. Bars, windows, costs and the family come from meta.yaml, written before the first run. Nothing here writes to the database. Run it
inside `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0`.
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

import oq_data.store as store  # noqa: E402
from oq_tools.core import relative  # noqa: E402
from oq_tools.core.backtest import xirr  # noqa: E402
from oq_tools.core.market import load_ptax  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.validation import power, trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates, walk_forward_positive  # noqa: E402

warnings.filterwarnings("ignore")
META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
G: dict = {}
START, END = C.MAIN_START, C.MAIN_END
# The legacy report's numbers (quantlab studies/br/investir_exterior/outputs/relatorio.md): one lump sum of R$ 100 thousand from 2004 to 2026-06 on synthetic
# curves, and R$ 1,000 a month; IRR (a year) and final value. For the parity table only: a different window, a different history of the exchange spread.
LEGACY = {"lump": {"B3_IVVB11": {"irr": .1117, "final": 1_077_213}, "INTER_VOO": {"irr": .1115, "final": 1_074_021}, "IBKR_VOO": {"irr": .1127, "final": 1_099_982}, "IBKR_CSPX": {"irr": .1151, "final": 1_153_538}},
          "dca": {"B3_IVVB11": {"irr": .1752}, "INTER_VOO": {"irr": .1741}, "IBKR_VOO": {"irr": .1759}, "IBKR_CSPX": {"irr": .1784}},
          "decomposition_ibkr_voo": {"retention": 155_761, "spread_and_iof": 26_929}}


def plain(x):
    """JSON-safe copy: numpy scalars to python, NaN to null, dates to text."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set, frozenset)):
        return [plain(v) for v in x]
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else float(x)
    if isinstance(x, pd.Timestamp):
        return x.date().isoformat()
    if isinstance(x, datetime.date):
        return x.isoformat()
    return x


# ---------------------------------------------------------------- the data
def load() -> None:
    G["bars"] = {p: store.bars(c["asset"]["ticker"], provider=c["asset"]["provider"]) for p, c in C.PATHS.items()}
    G["ivv"] = store.bars("IVV", provider="tiingo")
    G["voo"] = G["bars"]["IBKR_VOO"]
    G["ptax"] = load_ptax()
    C.check_gaps(G["ptax"], "PTAX", START, END)
    for p, b in G["bars"].items():
        w = b.loc[START:END]
        if w[["o", "c"]].isna().any().any() or not (w["o"] > 0).all():
            raise ValueError(f"{p} has a missing or non-positive open or close inside the main window: fix the store before the run")
        C.check_gaps(w["c"], p, START, END)
    G["months"] = C.month_firsts(G["ptax"], META["contributions"]["start_month"], END.strftime("%Y-%m"))
    G["months"] = G["months"][G["months"] <= END]
    ds = {p: [str(b.index[0].date()), str(b.index[-1].date()), len(b)] for p, b in G["bars"].items()}
    G["data"] = {"series": ds, "ptax": [str(G["ptax"].index[0].date()), str(G["ptax"].index[-1].date()), len(G["ptax"])],
                 "main_sessions": {p: len(b.loc[START:END]) for p, b in G["bars"].items()}, "contributions": len(G["months"]), "last_contribution": str(G["months"][-1].date()),
                 "voo_dividends_main": int((G["voo"].loc[START:END, "div"].fillna(0) > 0).sum())}


def run(path: str, start=START, end=END, **kw) -> C.Run:
    return C.run_path(path, G["bars"][path], G["ptax"], start, end, **kw)


def stats(r: C.Run, *, lump: bool) -> dict:
    final, paid = C.final_brl(r), float(sum(b for _, b in r.paid))
    g = r.res.gross
    out = {"final": final, "final_no_tax": C.final_brl(r, net=False), "paid_in": paid, "irr": C.irr(r), "cum_return": final / paid - 1.0, "tax": C.tax_brl(r),
           "dividends_usd": g.dividends, "withheld_usd": g.dividends_withheld, "commissions_usd": g.commissions, "trade_days": r.res.net.trade_days}
    if r.foreign:
        out["friction_in_brl"] = sum(b * (1 - (1 - r.spread) * (1 - i)) for (_, b), i in zip(r.paid, r.iof_in))
        out["friction_out_brl"] = g.liquidation_after_tax * float(r.ptax.iloc[-1]) * (1 - (1 - r.spread) * (1 - r.iof_out))
    if lump:
        c = C.curve(r)
        out |= {"cagr": C.cagr(final, paid, r.paid[0][0], r.ptax.index[-1]), "max_dd": C.max_drawdown(c), "years": (r.ptax.index[-1] - r.paid[0][0]).days / 365.25}
    return out


# ---------------------------------------------------------------- the post
def post_block() -> dict:
    P = META["post_parity"]
    d0, d1 = C.POST_START, C.POST_END
    bars, p = G["bars"], G["ptax"]
    voo, ivb = bars["IBKR_VOO"], bars["B3_IVVB11"]
    x0, x1 = float(p.asof(d0)), float(p.asof(d1))
    inv = C.INITIAL
    price_only = {"VOO": inv * float(voo.c[d1] / voo.c[d0]) * x1 / x0, "IVVB11": inv * float(ivb.c[d1] / ivb.c[d0])}
    tr = {"VOO": inv * float(voo.adj_c[d1] / voo.adj_c[d0]) * x1 / x0}
    ivv = G["ivv"]
    ref = {f"IVV_{int(k * 100)}": C.synthetic_tr(ivv, p, k, d0, d1) for k in (1.0, 0.85, 0.70)}
    paths = {}
    for name in C.ORDER:
        r = run(name, d0, d1)
        paths[name] = {"final": C.final_brl(r), "final_no_tax": C.final_brl(r, net=False), "irr": C.irr(r), "cum_return": C.final_brl(r) / inv - 1.0}
    return {"post": P, "arithmetic": C.post_arithmetic(P), "ptax": {"start": x0, "end": x1, "change": x1 / x0 - 1.0, "post_start": P["dollar"]["start"], "post_end": P["dollar"]["end"]},
            "prices": {"VOO": [float(voo.c[d0]), float(voo.c[d1])], "IVVB11": [float(ivb.c[d0]), float(ivb.c[d1])]},
            "price_only": price_only, "total_return": tr, "reference_ivv": ref,
            "voo_cum_price": price_only["VOO"] / inv - 1.0, "ivvb11_cum_price": price_only["IVVB11"] / inv - 1.0, "voo_cum_tr": tr["VOO"] / inv - 1.0, "paths": paths}


# ---------------------------------------------------------------- the four paths, lump sum and monthly
def main_window() -> tuple[dict, dict]:
    res, runs = {"lump": {}, "dca": {}}, {"lump": {}, "dca": {}}
    for kind, kw in (("lump", {}), ("dca", {"monthly": G["months"]})):
        for name in C.ORDER:
            r = run(name, **kw)
            runs[kind][name] = r
            res[kind][name] = stats(r, lump=kind == "lump")
    return res, runs


def entry_dates() -> dict:
    firsts = C.month_firsts(G["ptax"], META["windows"]["entry_dates"]["first"], META["windows"]["entry_dates"]["last"])
    rows = []
    for d in firsts:
        base = run(C.BASE, d)
        row = {"date": d, "B3_IVVB11": {"final": C.final_brl(base), "irr": C.irr(base)}}
        for name in C.FOREIGN:
            r = run(name, d)
            row[name] = {"final": C.final_brl(r), "irr": C.irr(r)}
        rows.append(row)
    share = {n: float(np.mean([r[n]["final"] > r["B3_IVVB11"]["final"] for r in rows])) for n in C.FOREIGN}
    gaps = {n: [r[n]["irr"] - r["B3_IVVB11"]["irr"] for r in rows] for n in C.FOREIGN}
    return {"count": len(rows), "share_above": share, "median_gap": {n: float(np.median(g)) for n, g in gaps.items()}, "min_gap": {n: float(min(g)) for n, g in gaps.items()},
            "max_gap": {n: float(max(g)) for n, g in gaps.items()}, "rows": rows}


# ---------------------------------------------------------------- where the money goes
def decomposition(main: dict) -> dict:
    inv = C.INITIAL
    out = {}
    for name in ("IBKR_VOO", "INTER_VOO", "IBKR_CSPX"):
        base = main["lump"][name]["final"]
        cases = {"spread": dict(spread=0.0), "iof": dict(iof=None, iof_return=0.0), "commission": dict(commission=None, cost=0.0)}
        if C.PATHS[name]["dividend_tax"]:
            cases["retention"] = dict(dividend_tax=0.0)
        row = {k: C.component_drop(base, C.final_brl(run(name, **kw))) for k, kw in cases.items()}
        row["tax"] = C.component_drop(base, main["lump"][name]["final_no_tax"])
        row.setdefault("retention", 0.0)
        row["base_final"] = base
        out[name] = row
    p = G["ptax"]
    i100, i85, i70 = (C.synthetic_tr(G["ivv"], p, k, START, END) for k in (1.0, 0.85, 0.70))
    ivb, cs = G["bars"]["B3_IVVB11"], G["bars"]["IBKR_CSPX"]
    ivb_price = inv * float(ivb.c[END] / ivb.c[START])
    cspx_price = inv * float(cs.c[END] / cs.c[START]) * float(p.asof(END)) / float(p.asof(START))
    out["inside_the_funds"] = {"IVV_100": i100, "IVV_85": i85, "IVV_70": i70, "IVVB11_price": ivb_price, "CSPX_price_in_reais": cspx_price,
                               "retention_of_ivv_30": i100 - i70, "ivvb11_fee_and_tracking_vs_ivv_70": i70 - ivb_price, "cspx_fee_and_tracking_vs_ivv_85": i85 - cspx_price,
                               "retention_of_ivv_15": i100 - i85}
    return out


# ---------------------------------------------------------------- robustness
def irr_with_final(r: C.Run, final: float) -> float:
    return xirr([d for d, _ in r.paid] + [r.ptax.index[-1]], [-b for _, b in r.paid] + [final]) / 100.0


def robustness(main: dict) -> list[dict]:
    rows = []
    base = {k: v["irr"] for k, v in main["lump"].items()}
    dca_base = {k: v["irr"] for k, v in main["dca"].items()}

    def case(label: str, foreign_kw: dict, b3_kw: dict | None = None, *, monthly=None, paths=C.FOREIGN, b3_irr: float | None = None, per_path: dict | None = None) -> None:
        kw = {} if monthly is None else {"monthly": monthly}
        b = b3_irr if b3_irr is not None else C.irr(run(C.BASE, **kw, **(foreign_kw if b3_kw is None else b3_kw)))
        for name in paths:
            r = run(name, **kw, **{**foreign_kw, **(per_path or {}).get(name, {})})
            rows.append({"case": label, "path": name, "irr": C.irr(r), "gap": C.irr(r) - b, "b3_irr": b, "final": C.final_brl(r)})

    for m in (2.0, 3.0):
        case(f"cost x{m:g}", {"mult": m})
    case("one more session of delay (t+2)", {"delay": 1})
    case("today's IOF (1.10% in, 0.38% out) over the whole window", {"iof": 0.011}, {})
    case("whole shares", {"whole": True})
    case("whole shares, R$ 1,000 a month", {"whole": True}, monthly=G["months"])
    r_b3 = run(C.BASE)
    custody = 0.0010
    yrs = (r_b3.ptax.index[-1] - r_b3.paid[0][0]).days / 365.25
    case("B3 custody fee 0.10% a year (approximated at the end)", {}, {}, b3_irr=irr_with_final(r_b3, C.final_brl(r_b3) * (1 - custody) ** yrs))
    case("dearer cheap channel (spread 0.8%)", {"spread": 0.008}, {}, paths=("IBKR_VOO", "IBKR_CSPX"))
    case("London order with USD 3 on top of the 0.05%", {"commission": {"per_share": 0.0, "min": 3.0}}, {}, paths=("IBKR_CSPX",))
    case("London order with USD 3 on top of the 0.05%, R$ 1,000 a month", {"commission": {"per_share": 0.0, "min": 3.0}}, {}, monthly=G["months"], paths=("IBKR_CSPX",), b3_irr=dca_base[C.BASE])
    for r in rows:
        r["base_gap"] = (dca_base if "1,000 a month" in r["case"] else base)[r["path"]] - (dca_base if "1,000 a month" in r["case"] else base)[C.BASE]
    return rows


def end_dates(n: int = 13) -> dict:
    """Descriptive: the window ends on each of the last `n` PTAX dates instead of 2026-11-06 (the closes of the B3, of the United States and of London and the PTAX of
    one day are not simultaneous, so each end date gives a slightly different gap). One lump sum from the main window's start."""
    days = G["ptax"].index[G["ptax"].index <= END][-n:]
    gaps = {p: [] for p in C.FOREIGN}
    for d in days:
        b = C.irr(run(C.BASE, end=d))
        for p in C.FOREIGN:
            gaps[p].append(C.irr(run(p, end=d)) - b)
    return {"first": days[0], "last": days[-1], "n": len(days), "gap_min": {p: min(g) for p, g in gaps.items()}, "gap_max": {p: max(g) for p, g in gaps.items()}}


def d_plus_note() -> None:  # kept for the README of the run: the delay is `delay=1` in `core.run_path` (order at t+2)
    return None


# ---------------------------------------------------------------- curves, relative metric, gates
def curves(runs: dict) -> dict:
    return {n: C.curve(r) for n, r in runs["lump"].items()}


def pbo_matrix(runs: dict) -> np.ndarray:
    cols = {}
    for kind in ("lump", "dca"):
        for n, r in runs[kind].items():
            cols[f"{n}|{kind}"] = C.curve(r).pct_change().iloc[1:] if kind == "lump" else C.twr_returns(r)
    return pd.DataFrame(cols).dropna().to_numpy()


def ratio_reading(name: str, g: dict) -> dict:
    """Descriptive, not a verdict: the registered excess curve is cumprod(1 + r_path - r_B3), whose compounding of a noisy daily difference drifts down by about
    half the difference's variance a day, so the walk-forward gate reads it with a bias. The same 8 windows on the ratio of the two curves in reais, and the size of
    the daily difference, are written beside it."""
    cp, cb = C.curve(run(name)), C.curve(run(C.BASE))
    d = (cp.pct_change() - cb.pct_change()).dropna()
    w = walk_forward_positive(cp / cb, n_windows=8)
    return {"ratio_walk_forward": {"positive_windows": w["positive_windows"], "n_windows": w["n_windows"], "window_returns": w["window_returns"]},
            "daily_difference": {"mean": float(d.mean()), "std": float(d.std()), "drift_of_the_cumprod_per_day": float(-d.var() / 2), "days": len(d)}}


def gates(runs: dict) -> dict:
    cfg = {k: v for k, v in META["validation"].items() if isinstance(v, dict)}
    mat = pbo_matrix(runs)
    out = {}

    def excess(name: str, mult: float = 1.0) -> pd.Series:
        return C.excess_curve(C.curve(run(name, mult=mult)), C.curve(run(C.BASE, mult=mult)))

    for name in C.FOREIGN:
        g = run_gates(excess(name), config=cfg, rerun=lambda m, n=name: excess(n, m), pbo_returns=mat, seed=SEED)
        out[name] = {"passed_required": int(sum(g["passes"].get(x, False) for x in REQUIRED)), **g, **ratio_reading(name, g)}
    return out


def relative_block(cv: dict) -> dict:
    out = {}
    for name in C.FOREIGN:
        out[name] = {"summary": relative.relative_summary(relative.relative_equity(cv[name], cv[C.BASE])),
                     "telltale_5y": relative.telltale(relative.windows(cv[name], cv[C.BASE], 5), 5), "tracking_error_monthly": C.tracking_error(cv[name], cv[C.BASE])}
    return out


# ---------------------------------------------------------------- identities
def identities() -> dict:
    inv = C.INITIAL
    b, v = G["bars"]["B3_IVVB11"], G["bars"]["IBKR_VOO"]
    z = dict(spread=0.0, cost=0.0, commission=None, dividend_tax=0.0, tax_rate=0.0)
    i1 = C.run_path("B3_IVVB11", b, G["ptax"], START, END, exec_mode="close", **z)
    expect1 = inv * float(b.c[END] / b.c[b.loc[START:].index[0]])
    r2 = C.run_path("IBKR_VOO", v, G["ptax"], START, END, exec_mode="close", iof=None, iof_return=0.0, **z)
    d0 = v.loc[START:].index[0]
    expect2 = inv * float(v.adj_c[END] / v.adj_c[d0]) * float(G["ptax"].asof(END)) / float(G["ptax"].asof(d0))
    lump, one = run("IBKR_CSPX"), run("IBKR_CSPX", monthly=pd.DatetimeIndex([START]))
    return {"i_b3_no_cost_no_tax": {"run": C.final_brl(i1), "expected": expect1, "gap": abs(C.final_brl(i1) / expect1 - 1.0)},
            "ii_voo_no_cost_no_tax_vs_adjusted_close": {"run": C.final_brl(r2), "expected": expect2, "gap": abs(C.final_brl(r2) / expect2 - 1.0)},
            "iii_one_contribution_on_the_first_session": {"lump": C.final_brl(lump), "monthly": C.final_brl(one), "gap": abs(C.final_brl(one) - C.final_brl(lump))},
            "tolerance": META["identities"]["tolerance"]}


# ---------------------------------------------------------------- summary
def build_summary(post, main, ent, dec, rob, gate, rel, ident, ends) -> dict:
    fam = trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"])
    s = {"slug": META["slug"], "n_trials": META["n_trials"], "family": META["family"], "seed": SEED, "bars": META["bars"], "invested": C.INITIAL,
         "family_n": {"family_snapshot": fam, "program_snapshot": trials.totals(rows=META["validation"]["dsr"]["ledger_rows"])["program"], "this_study": META["n_trials"]},
         "power": power.p_pass(years=12.5, sharpe=META["power"]["expected_sharpe"], trials=fam),
         "windows": {"start": str(START.date()), "end": str(END.date()), "post_start": str(C.POST_START.date()), "post_end": str(C.POST_END.date())}, "data": G["data"],
         "post": post, "main": main, "entry_dates": ent, "end_dates": ends, "decomposition": dec, "robustness": rob, "gates": gate, "relative": rel, "identities": ident, "legacy": LEGACY}
    V = C.verdicts(s)
    s["verdicts"] = {h: v["pass"] for h, v in V.items()}
    s["hypotheses"] = V
    g = gate["IBKR_CSPX"]["gates"]["dsr"]
    s["dsr"] = {"family": g["family"], "n_family": g["n_trials_family"], "n_program": g["n_trials_program"], "p_family": g["p_value_family"], "p_program": g["p_value_program"],
                "sharpe_periodic": g["sr_periodic"]}
    return plain(s)


# ---------------------------------------------------------------- results files
def _pct(x, d=2) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def _pp(x, d=2) -> str:
    return "—" if x is None else f"{x * 100:+.{d}f}"


def _rs(x) -> str:
    return "—" if x is None else f"{x:,.0f}"


def tables(s: dict) -> str:
    out = []
    P = s["post"]
    out.append("## The post and the redone arithmetic (R$ 10,000 on 2016-05-13, closes)\n")
    pp = P["post"]
    t = [{"item": "Printed in the post", "VOO final (R$)": _rs(pp["voo"]["final_brl"]), "IVVB11 final (R$)": _rs(pp["ivvb11"]["final_brl"]), "VOO return": _pct(pp["voo"]["return"]), "IVVB11 return": _pct(pp["ivvb11"]["return"])},
         {"item": "Its shares x price x dollar, redone", "VOO final (R$)": _rs(P["arithmetic"]["voo"]["final"]), "IVVB11 final (R$)": _rs(P["arithmetic"]["ivvb11"]["final"]), "VOO return": _pct(P["arithmetic"]["voo"]["return"]), "IVVB11 return": _pct(P["arithmetic"]["ivvb11"]["return"])},
         {"item": "Store closes and PTAX, price only", "VOO final (R$)": _rs(P["price_only"]["VOO"]), "IVVB11 final (R$)": _rs(P["price_only"]["IVVB11"]), "VOO return": _pct(P["voo_cum_price"]), "IVVB11 return": _pct(P["ivvb11_cum_price"])},
         {"item": "Store, VOO with its gross dividends reinvested", "VOO final (R$)": _rs(P["total_return"]["VOO"]), "IVVB11 final (R$)": _rs(P["price_only"]["IVVB11"]), "VOO return": _pct(P["voo_cum_tr"]), "IVVB11 return": _pct(P["ivvb11_cum_price"])}]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Prices and dollar of the post's two days\n")
    t = [{"item": "VOO close (start, end)", "post": f"{pp['voo']['price_start']}, {pp['voo']['price_end']}", "store": f"{P['prices']['VOO'][0]:.2f}, {P['prices']['VOO'][1]:.2f}"},
         {"item": "IVVB11 close (start, end)", "post": f"{pp['ivvb11']['price_start']}, {pp['ivvb11']['price_end']}", "store": f"{P['prices']['IVVB11'][0]:.2f}, {P['prices']['IVVB11'][1]:.2f}"},
         {"item": "Dollar in reais (start, end)", "post": f"{P['ptax']['post_start']}, {P['ptax']['post_end']}", "store": f"PTAX {P['ptax']['start']:.4f}, {P['ptax']['end']:.4f}"},
         {"item": "Dollar change", "post": _pct(pp["dollar"]["change"]), "store": _pct(P["ptax"]["change"])}]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## The four paths over the post's window, net of every cost and tax (R$ 10,000)\n")
    t = [{"path": n, "Final (R$)": _rs(v["final"]), "Cumulative return": _pct(v["cum_return"]), "IRR": _pct(v["irr"]), "Final with no tax (R$)": _rs(v["final_no_tax"])} for n, v in P["paths"].items()]
    out.append(markdown_table(t, list(t[0])))
    for kind, title in (("lump", "One lump sum of R$ 10,000"), ("dca", "R$ 10,000 and R$ 1,000 a month")):
        out.append(f"\n## The four paths, main window, {title}\n")
        t = []
        for n, v in s["main"][kind].items():
            row = {"path": n, "Paid in (R$)": _rs(v["paid_in"]), "Final (R$)": _rs(v["final"]), "IRR": _pct(v["irr"]), "Gap to B3 (points)": _pp(v["irr"] - s["main"][kind]["B3_IVVB11"]["irr"]),
                   "Tax (R$)": _rs(v["tax"]), "Exchange in (R$)": _rs(v.get("friction_in_brl")), "Exchange out (R$)": _rs(v.get("friction_out_brl")), "Commissions (US$)": _rs(v["commissions_usd"]),
                   "Dividends withheld (US$)": _rs(v["withheld_usd"])}
            if kind == "lump":
                row |= {"CAGR": _pct(v["cagr"]), "Max DD": _pct(v["max_dd"])}
            t.append(row)
        out.append(markdown_table(t, list(t[0])))
    out.append("\n## Where the money goes (IBKR_VOO, INTER_VOO, IBKR_CSPX; one lump sum; cost in reais of the final value)\n")
    d = s["decomposition"]
    t = [{"component": c, **{n: _rs(d[n][c]) for n in ("IBKR_VOO", "INTER_VOO", "IBKR_CSPX")}} for c in ("spread", "iof", "commission", "retention", "tax")]
    out.append(markdown_table(t, list(t[0])))
    ins = d["inside_the_funds"]
    out.append("\n## Inside the funds (R$ 10,000 on 2014-04-29, no cost, in reais at the PTAX)\n")
    t = [{"item": k, "value (R$)": _rs(v)} for k, v in ins.items()]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Entry dates (91 months, one lump sum held to the end)\n")
    e = s["entry_dates"]
    t = [{"path": n, "share of dates above B3_IVVB11": _pct(e["share_above"][n], 0), "median gap (points)": _pp(e["median_gap"][n]), "min gap": _pp(e["min_gap"][n]), "max gap": _pp(e["max_gap"][n])} for n in C.FOREIGN]
    out.append(markdown_table(t, list(t[0])))
    en = s["end_dates"]
    out.append(f"\n## The window ends on each of the last {en['n']} PTAX dates ({en['first']} to {en['last']}), one lump sum: range of the gap to B3_IVVB11 (points a year)\n")
    t = [{"path": n, "min gap": _pp(en["gap_min"][n]), "max gap": _pp(en["gap_max"][n])} for n in C.FOREIGN]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Robustness (gap to B3_IVVB11 under the same condition, points a year)\n")
    t = [{"case": r["case"], "path": r["path"], "IRR": _pct(r["irr"]), "gap": _pp(r["gap"]), "base gap": _pp(r["base_gap"])} for r in s["robustness"]]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Relative to B3_IVVB11 (curves in reais)\n")
    t = [{"path": n, "end ratio": f"{v['summary']['end']:.4f}", "excess CAGR (points)": _pp(v["summary"]["excess_cagr"]), "share of days above 1": _pct(v["summary"]["pct_above"], 0), "min ratio": f"{v['summary']['min']:.4f}",
          "5-year windows above 1": _pct(v["telltale_5y"]["p_gt1"], 0), "monthly tracking error": _pct(v["tracking_error_monthly"])} for n, v in s["relative"].items()]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Gates on the daily excess over B3_IVVB11 (one lump sum)\n")
    t = [{"gate": g, **{n: ("yes" if s["gates"][n]["passes"].get(g) else "no") for n in C.FOREIGN}} for g in s["gates"]["IBKR_CSPX"]["passes"]]
    t.append({"gate": "required passed (of 5)", **{n: str(s["gates"][n]["passed_required"]) for n in C.FOREIGN}})
    t.append({"gate": "walk-forward windows positive, registered curve (of 8)", **{n: str(s["gates"][n]["gates"]["walk_forward"]["positive_windows"]) for n in C.FOREIGN}})
    t.append({"gate": "walk-forward windows positive, ratio curve (of 8, descriptive)", **{n: str(s["gates"][n]["ratio_walk_forward"]["positive_windows"]) for n in C.FOREIGN}})
    t.append({"gate": "daily difference to B3_IVVB11: std (drift of the registered curve per day)", **{n: f"{s['gates'][n]['daily_difference']['std'] * 100:.2f}% ({s['gates'][n]['daily_difference']['drift_of_the_cumprod_per_day'] * 100:.4f}%)" for n in C.FOREIGN}})
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Identities\n")
    i, tol = s["identities"], s["identities"]["tolerance"]
    t = [{"identity": "i: B3_IVVB11, no cost, no tax = price ratio (rel. gap)", "value": f"{i['i_b3_no_cost_no_tax']['gap']:.2e}", "tolerance": f"{tol['i']:.0e}"},
         {"identity": "ii: IBKR_VOO, no cost, no tax = adjusted close x PTAX (rel. gap)", "value": f"{i['ii_voo_no_cost_no_tax_vs_adjusted_close']['gap']:.2e}", "tolerance": f"{tol['ii']:.0e}"},
         {"identity": "iii: one contribution on the first session = lump sum (abs. gap, R$)", "value": f"{i['iii_one_contribution_on_the_first_session']['gap']:.2e}", "tolerance": f"{tol['iii']:.0e}"}]
    out.append(markdown_table(t, list(t[0])))
    out.append("\n## Verdicts\n")
    t = [{"hypothesis": h, "pass": "yes" if ok else "no"} for h, ok in s["verdicts"].items()]
    out.append(markdown_table(t, list(t[0])))
    return "\n\n".join(out) + "\n"


def write_results(s: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    rows = [{"window": "main", "kind": k, "path": n, **v} for k in ("lump", "dca") for n, v in s["main"][k].items()]
    rows += [{"window": "post", "kind": "lump", "path": n, **v} for n, v in s["post"]["paths"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "paths.csv", index=False, float_format="%.6f")
    pd.DataFrame([{"item": k, "value": v} for k, v in {**{f"price_only_{a}": b for a, b in s["post"]["price_only"].items()}, **{f"tr_{a}": b for a, b in s["post"]["total_return"].items()},
                                                    **{f"ref_{a}": b for a, b in s["post"]["reference_ivv"].items()}}.items()]).to_csv(RESULTS / "post_parity.csv", index=False, float_format="%.6f")
    pd.DataFrame([{"path": n, **{k: v for k, v in row.items()}} for n, row in s["decomposition"].items() if n != "inside_the_funds"]).to_csv(RESULTS / "decomposition.csv", index=False, float_format="%.6f")
    pd.DataFrame([{"date": r["date"], **{f"{n}_{k}": r[n][k] for n in ["B3_IVVB11", *C.FOREIGN] for k in ("final", "irr")}} for r in s["entry_dates"]["rows"]]).to_csv(RESULTS / "entry_dates.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["robustness"]).to_csv(RESULTS / "robustness.csv", index=False, float_format="%.6f")
    (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))


# ---------------------------------------------------------------- figures
def figures(s: dict, cv: dict) -> None:
    ASSETS.mkdir(exist_ok=True)
    sv = lambda fig, name: charts.save(fig, ASSETS / name)  # noqa: E731
    P = s["post"]
    pp = P["post"]
    f1 = pd.DataFrame({"VOO": [pp["voo"]["final_brl"], P["price_only"]["VOO"], P["total_return"]["VOO"]], "IVVB11": [pp["ivvb11"]["final_brl"], P["price_only"]["IVVB11"], P["price_only"]["IVVB11"]]},
                      index=["Post, printed", "Store, price only", "Store, VOO with dividends"])
    sv(charts.bar(f1, title="The post's R$ 10,000, redone", subtitle="2016-05-13 to 2023-04-04, closes, in reais at the PTAX; no cost and no tax", y_title="final value (R$)", orientation="h", value_format="{:,.0f}"), "fig01-post-parity.png")
    f2 = pd.DataFrame(cv)
    sv(charts.line(f2 / f2.iloc[0], title="R$ 1 in the S&P 500 through four paths", subtitle="After every cost and tax at the end, reais, 2014-04-29 to 2026-11-06, log scale", log=True, benchmark="B3_IVVB11", dashes=True), "fig02-paths-brl.png")
    d = s["decomposition"]
    f3 = pd.DataFrame({n: {c: d[n][c] for c in ("spread", "iof", "commission", "retention", "tax")} for n in ("IBKR_VOO", "INTER_VOO", "IBKR_CSPX")})
    sv(charts.bar(f3, title="Where the money goes", subtitle="Cost in reais of the final value, one lump sum of R$ 10,000 from 2014-04-29 (component removed, run again)", y_title=None, orientation="h", value_format="{:,.0f}"), "fig03-cost-decomposition.png")
    rows = s["entry_dates"]["rows"]
    f4 = pd.DataFrame({n: [r[n]["irr"] - r["B3_IVVB11"]["irr"] for r in rows] for n in C.FOREIGN}, index=pd.to_datetime([r["date"] for r in rows]))
    sv(charts.line(f4, title="The gap to the B3 fund by entry date", subtitle="IRR of each path less IVVB11's, points a year, one lump sum held to 2026-11-06", percent=True, dashes=True), "fig04-entry-dates.png")
    f5 = pd.DataFrame({"One lump sum": {n: (s["main"]["lump"][n]["irr"] - s["main"]["lump"]["B3_IVVB11"]["irr"]) * 100 for n in C.FOREIGN},
                       "R$ 1,000 a month": {n: (s["main"]["dca"][n]["irr"] - s["main"]["dca"]["B3_IVVB11"]["irr"]) * 100 for n in C.FOREIGN}})
    sv(charts.bar(f5, title="The toll repeats", subtitle="Gap of each path to the B3 fund, points of IRR a year, 2014-04-29 to 2026-11-06", y_title="points a year", value_format="{:+.2f}"), "fig05-dca.png")


# ---------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", action="store_true")
    a = ap.parse_args()
    if a.tables:
        (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))
        return
    t0 = time.time()

    def tick(msg: str) -> None:
        print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)

    load()
    tick("data loaded")
    post = post_block()
    main, runs = main_window()
    tick("the post and the 8 trials")
    ent = entry_dates()
    tick("entry dates")
    dec = decomposition(main)
    rob = robustness(main)
    tick("decomposition and robustness")
    cv = curves(runs)
    gate = gates(runs)
    rel = relative_block(cv)
    ident = identities()
    tick("gates, relative metric, identities")
    s = build_summary(post, main, ent, dec, rob, gate, rel, ident, end_dates())
    write_results(s)
    figures(s, cv)
    tick("written")
    print("\n".join(f"{h}: {'PASS' if ok else 'FAIL'}  {json.dumps(s['hypotheses'][h]['measured'], default=str)[:200]}" for h, ok in s["verdicts"].items()))


if __name__ == "__main__":
    main()
