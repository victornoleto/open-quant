"""Study brazil/005: static mixes of Brazilian fixed income and foreign equity in reais, against 100% of the same equity.

`uv run python studies/brazil/005-brazil-fixed-income-static/src/run.py [--workers N]` writes results/ and assets/ and
prints the verdicts; `--tables` rebuilds results/tables.md from the written summary with no run. Windows, bars, costs and
the family come from meta.yaml, written before the first run. Nothing here writes to the database; the run takes a few
minutes (about 140,000 rolling accounts).
"""

from __future__ import annotations

import argparse
import datetime
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_tools.core import relative  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.validation import power, trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402

META, STUDY, BARS = C.META, C.STUDY, C.BARS
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
WIN = META["windows"]
MAIN = (str(WIN["main"]["start"]), str(WIN["main"]["end"]))
END = MAIN[1]
STARTS = [str(x) for x in WIN["start_years"]["values"]]
ALL_REAL = str(WIN["all_real"]["start"])
HORIZONS = WIN["rolling"]["horizons_years"]
SITE = (str(WIN["site"]["start"]), str(WIN["site"]["end"]))
SITE_PAGE = {"IMAB5": {"acc": 11.4971, "cagr": 0.1241, "vol": 0.0304, "max_dd": -0.0182},
             "SP500": {"acc": 15.5944, "cagr": 0.1390, "vol": 0.1683, "max_dd": -0.4770},
             "MIX": {"acc": 15.6171, "cagr": 0.1391, "vol": 0.0842, "max_dd": -0.1262}}
LEGACY = {  # data/results.pkl of the original study, window 1996-05..2026-10, lump sum, band, no trading cost
    "IMAB5|-|0": (0.08017, 0.03571, -0.01848), "-|SP500|100": (0.08824, 0.21059, -0.47387),
    "IMAB5|SP500|50": (0.08615, 0.10380, -0.13354), "SELIC|SP500|50": (0.08015, 0.10377, -0.14579),
    "IMAB5|VT|50": (0.07438, 0.09771, -0.15300), "SELIC|-|0": (0.06694, 0.01834, -0.00430)}
LEGACY_NO_TAX = {  # the same pickle without the tax: it separates the engines from the month the tax is paid
    "IMAB5|-|0": (0.08586, 0.03571, -0.01848), "-|SP500|100": (0.09399, 0.21059, -0.47387),
    "IMAB5|SP500|50": (0.09633, 0.10611, -0.11582), "SELIC|SP500|50": (0.08979, 0.10606, -0.12377),
    "IMAB5|VT|50": (0.08314, 0.09915, -0.13362), "SELIC|-|0": (0.07251, 0.01834, -0.00430)}
LEGACY_DEPOSITS = {"IMAB5|-|0": 1_040_260, "-|SP500|100": 1_717_281, "IMAB5|SP500|50": 1_343_818}  # final real wealth
LEGACY_SHARE = {"IMAB5|SP500|50": {3: 0.423, 5: 0.427, 10: 0.563, 15: 0.588, 20: 0.780},
                "IMAB5|VT|50": {3: 0.390, 5: 0.407, 10: 0.494, 15: 0.567, 20: 0.654}}
LABEL = {"IMAB5|SP500|50": "50% IMA-B 5 + 50% S&P 500", "-|SP500|100": "100% S&P 500", "IMAB5|-|0": "100% IMA-B 5"}
G: dict = {}


def plain(x):
    """JSON-safe copy: numpy scalars to python, NaN to null, dates and periods to text."""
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
    if isinstance(x, pd.Period):
        return str(x)
    if isinstance(x, pd.Timestamp):
        return x.date().isoformat()
    if isinstance(x, datetime.date):
        return x.isoformat()
    return x


def acc(weights: dict, start: str = MAIN[0], end: str = END, **kw) -> dict:
    return C.account(G["mkt"], weights, start, end, **kw)


def nums(a: dict) -> dict:
    """The scalar numbers of an account."""
    return {k: v for k, v in a.items() if k not in ("equity", "returns", "defl")}


def pmap(fn, jobs: list, workers: int) -> list:
    if workers <= 1:
        return [fn(j) for j in jobs]
    with mp.get_context("fork").Pool(workers) as pool:      # fork: the workers see G
        return pool.map(fn, jobs, chunksize=1)


# ---------------------------------------------------------------- workers
def grid_job(key: str) -> tuple[str, dict, pd.Series]:
    w = G["grid"][key]
    a, c = acc(w), acc(w, contributions=True)
    row = {**nums(a), "proxy_share": C.proxy_share(G["mkt"], w, *MAIN),
           "contributions": {k: c[k] for k in ("final_real", "invested_real", "irr_real")}}
    return key, row, a["returns"]


def starts_job(key: str) -> tuple[str, dict]:
    w = G["grid"][key]
    out = {}
    for s in STARTS + [ALL_REAL]:
        a = acc(w, s)
        out[s] = {k: a[k] for k in ("real_cagr", "vol", "max_dd", "real_max_dd", "sharpe")} | {"proxy_share": C.proxy_share(G["mkt"], w, s, END)}
    return key, out


def window_list(years: int) -> list[tuple[str, str]]:
    months = C.months_of(*MAIN)
    n = 12 * years
    return [(str(months[i]), str(months[i + n - 1])) for i in range(len(months) - n + 1)]


def rolling_job(key: str) -> tuple[str, dict]:
    w = G["grid"][key]
    out = {}
    for h in HORIZONS:
        rows = [acc(w, s, e) for s, e in window_list(h)]
        out[h] = {"real_cagr": np.array([a["real_cagr"] for a in rows]), "liq": np.array([a["liq"] for a in rows])}
    return key, out


# ---------------------------------------------------------------- blocks
def data_block() -> dict:
    mkt = G["mkt"]
    months = C.months_of(*MAIN)
    prox = mkt.proxy.reindex(months)
    out = {"months": len(months), "proxy": {}}
    for n in prox.columns:
        m = prox.index[prox[n].astype(bool)]
        out["proxy"][n] = {"months": int(len(m)), "first": str(m[0]) if len(m) else None, "last": str(m[-1]) if len(m) else None}
    cdi = [p for p in months if mkt.proxy.at[p, "IMAB5"] and p <= pd.Period("2001-12", "M")]
    imac = [p for p in months if mkt.proxy.at[p, "IMAB5"] and p > pd.Period("2001-12", "M")]
    out["imab_proxy"] = {"cdi_months": len(cdi), "cdi_first": str(cdi[0]), "cdi_last": str(cdi[-1]),
                         "imac_months": len(imac), "imac_first": str(imac[0]), "imac_last": str(imac[-1])}
    cdi_r = mkt.returns["IMAB5"].reindex(pd.PeriodIndex(cdi)).to_numpy()
    ipca = mkt.ipca.reindex(pd.PeriodIndex(cdi)).to_numpy()
    out["imab_proxy"]["cdi_real_cagr"] = float((np.prod(1 + cdi_r) / np.prod(1 + ipca)) ** (12 / len(cdi)) - 1)
    return out


def assets_block() -> dict:
    """Real CAGR (no tax, no cost, after fee and withholding) and volatility of each series in reais over the main window."""
    mkt = G["mkt"]
    out = {}
    ipca = float((1 + mkt.ipca.reindex(C.months_of(*MAIN))).prod())
    for n in mkt.returns.columns:
        px = C.levels(mkt, [n], *MAIN)[n]
        r = px.pct_change().dropna()
        out[n] = {"real_cagr": float((px.iloc[-1] / ipca) ** (12 / len(r)) - 1), "vol": float(r.std(ddof=1) * np.sqrt(12)),
                  "max_dd": float((px / px.cummax() - 1).min())}
    ptax = mkt.ptax
    months = C.months_of(*MAIN)
    start, end = months[0] - 1, months[-1]
    out["ptax"] = {"start": float(ptax[start]), "end": float(ptax[end]),
                   "nominal_cagr": float((ptax[end] / ptax[start]) ** (12 / len(months)) - 1),
                   "real_cagr": float((ptax[end] / C.locked_fx(mkt, start)[end]) ** (12 / len(months)) - 1)}
    return out


def legacy_block() -> dict:
    """The original study's numbers against the rebuilt ones: cost 0 (its setting) and the base cost."""
    out = {}
    for key, (cagr, vol, dd) in LEGACY.items():
        w = G["grid"][key]
        free, base = acc(w, cost=0.0), acc(w)
        real = acc(w, ALL_REAL, cost=0.0)
        untaxed = acc(w, cost=0.0, tax=0.0)     # added after the first run (no bar): what explains the volatility gap of H1
        t_cagr, t_vol, t_dd = LEGACY_NO_TAX[key]
        out[key] = {"legacy": {"real_cagr": cagr, "vol": vol, "max_dd": dd},
                    "no_cost": {k: free[k] for k in ("real_cagr", "vol", "max_dd")},
                    "base": {k: base[k] for k in ("real_cagr", "vol", "max_dd")},
                    "legacy_no_tax": {"real_cagr": t_cagr, "vol": t_vol, "max_dd": t_dd},
                    "no_tax_no_cost": {k: untaxed[k] for k in ("real_cagr", "vol", "max_dd")},
                    "all_real_no_cost": real["real_cagr"]}
        if key in LEGACY_DEPOSITS:
            out[key]["legacy_deposits_final_real"] = LEGACY_DEPOSITS[key]
    return out


def site_block() -> dict:
    mkt = G["mkt"]
    modes = ["never", "monthly", "quarterly", "semiannual", "anniversary", "dec", "band"]
    alone = {"IMAB5": C.site_run(mkt, 0.0, "never", *SITE), "SP500": C.site_run(mkt, 1.0, "never", *SITE)}
    mix = {m: C.site_run(mkt, 0.5, m, *SITE) for m in modes}
    calendar = {f"m{m}": C.site_run(mkt, 0.5, f"m{m}", *SITE) for m in range(1, 13)}
    shifted = {}
    for name, (s, e) in {"one month earlier": ("2004-01", "2025-12"), "one month later": ("2004-03", "2026-02")}.items():
        shifted[name] = {"SP500": C.site_run(mkt, 1.0, "never", s, e)["acc"], "IMAB5": C.site_run(mkt, 0.0, "never", s, e)["acc"],
                         **{m: C.site_run(mkt, 0.5, m, s, e)["acc"] for m in modes}}
    target = SITE_PAGE["MIX"]["acc"]
    tried = {f"window as stated, {k}": v["acc"] for k, v in {**mix, **calendar}.items()}
    tried |= {f"{w}, {m}": v[m] for w, v in shifted.items() for m in modes}
    best = min(tried, key=lambda k: abs(tried[k] - target))
    return {"page": SITE_PAGE, "alone": alone, "mix": mix, "calendar_month": calendar, "shifted": shifted,
            "closest": {"rule": best, "acc": tried[best], "gap": tried[best] - target}, "rules_tried": len(tried),
            "mix_vs_average_of_alone": {"average": 0.5 * (alone["IMAB5"]["acc"] + alone["SP500"]["acc"]),
                                        "page_average": 0.5 * (SITE_PAGE["IMAB5"]["acc"] + SITE_PAGE["SP500"]["acc"])}}


def rolling_block(roll: dict) -> tuple[dict, pd.DataFrame]:
    """Share of windows in which each cell (fixed income x equity x weight) ends above 100% of its equity."""
    mkt, grid = G["mkt"], G["grid"]
    shares, ten = {}, []
    for rf in C.FIXED_INCOME:
        for rv in C.EQUITY:
            bench = roll[C.key_of(rf, rv, 100)]
            for pct in C.PCTS:
                mine = roll[C.key_of(rf, rv, pct)]
                cell = {}
                for h in HORIZONS:
                    gap = mine[h]["real_cagr"] - bench[h]["real_cagr"]
                    cell[str(h)] = {"n": int(gap.size), "share_above": float((mine[h]["liq"] > bench[h]["liq"]).mean()) if pct < 100 else None,
                                    "median_gap": float(np.median(gap)), "p10_gap": float(np.quantile(gap, 0.1))}
                shares[f"{rf}|{rv}|{pct}"] = cell
    wins = window_list(10)
    trail = [C.real_selic(mkt, s) for s, _ in wins]
    fwd = [C.real_selic(mkt, s, forward=True) for s, _ in wins]
    for rf in C.FIXED_INCOME:
        key, bench = C.key_of(rf, "SP500", 50), C.key_of(rf, "SP500", 100)
        for i, (s, e) in enumerate(wins):
            ten.append({"rf": rf, "start": s, "end": e, "mix": float(roll[key][10]["real_cagr"][i]),
                        "sp": float(roll[bench][10]["real_cagr"][i]), "gap": float(roll[key][10]["real_cagr"][i] - roll[bench][10]["real_cagr"][i]),
                        "above": bool(roll[key][10]["liq"][i] > roll[bench][10]["liq"][i]), "real_selic_before": trail[i],
                        "real_selic_first_year": fwd[i], "proxy_share": C.proxy_share(mkt, grid[key], s, e)})
    return shares, pd.DataFrame(ten)


def split_shares(ten: pd.DataFrame) -> dict:
    split = str(BARS["h5"]["split"])[:7]
    t = ten[ten.rf == "IMAB5"]
    early, late = t[t.start < split], t[t.start >= split]
    real = t[t.proxy_share == 0]          # added after the first run (no bar): the windows with no proxy month
    return {"early": {"n": len(early), "share": float(early.above.mean()), "first": early.start.iloc[0], "last": early.start.iloc[-1]},
            "late": {"n": len(late), "share": float(late.above.mean()), "first": late.start.iloc[0], "last": late.start.iloc[-1]},
            "no_proxy": {"n": len(real), "share": float(real.above.mean()), "first": real.start.iloc[0], "last": real.start.iloc[-1],
                         "median_gap": float(real.gap.median())},
            "independent_windows": round(len(C.months_of(*MAIN)) / 120, 2)}


def rate_block(ten: pd.DataFrame) -> dict:
    mkt = G["mkt"]
    out = {"fit": {}, "starts": {}, "buckets": []}
    for rf in C.FIXED_INCOME:
        t = ten[ten.rf == rf]
        out["fit"][rf] = {"before": C.ols(t.real_selic_before.to_numpy(), t.gap.to_numpy()),
                          "first_year": C.ols(t.real_selic_first_year.to_numpy(), t.gap.to_numpy())}
    t = ten[ten.rf == "IMAB5"]
    for lo, hi in ((-1.0, 0.04), (0.04, 0.07), (0.07, 0.10), (0.10, 1.0)):
        b = t[(t.real_selic_before >= lo) & (t.real_selic_before < hi)]
        if len(b):
            out["buckets"].append({"from": lo, "to": hi, "n": len(b), "share_above": float(b.above.mean()), "median_gap": float(b.gap.median())})
    for s in ["1996-07", "2000-01", "2003-10", "2010-01", "2016-01"] + STARTS + [ALL_REAL]:
        base = pd.Period(s, "M") - 1
        mix, sp, rf = (acc(G["grid"][k], s) for k in (C.HEAD, C.SP_ONLY, C.RF_ONLY))
        y10 = mkt.brreal10.get(base, np.nan)
        out["starts"][s] = {"real_selic_before": C.real_selic(mkt, s), "real_selic_first_year": C.real_selic(mkt, s, forward=True),
                            "brreal10_at_start": None if pd.isna(y10) else float(y10) / 100,
                            "mix": mix["real_cagr"], "sp": sp["real_cagr"], "rf": rf["real_cagr"],
                            "mix_vol": mix["vol"], "sp_vol": sp["vol"], "mix_dd": mix["max_dd"], "sp_dd": sp["max_dd"],
                            "proxy_share": C.proxy_share(mkt, G["grid"][C.HEAD], s, END)}
    return out


def currency_block(ten: pd.DataFrame) -> dict:
    mkt, grid = G["mkt"], G["grid"]
    keys = list(dict.fromkeys(C.key_of("IMAB5", rv, pct) for rv in C.EQUITY for pct in C.PCTS))
    out = {"cells": {}}
    for s in STARTS:
        fx = C.locked_fx(mkt, pd.Period(s, "M") - 1)
        rows = {}
        for k in keys:
            brl, locked = acc(grid[k], s), acc(grid[k], s, fx=fx)
            usd = C.dollar_lens(mkt, brl, s, END)
            rows[k] = {"brl": {x: brl[x] for x in ("real_cagr", "vol", "max_dd")}, "locked": {x: locked[x] for x in ("real_cagr", "vol", "max_dd")},
                       "usd": usd}
        out["cells"][s] = rows
    above, gaps = [], []
    t = ten[ten.rf == "IMAB5"]
    for s, e in zip(t.start, t.end):
        fx = C.locked_fx(mkt, pd.Period(s, "M") - 1)
        mix, sp = acc(grid[C.HEAD], s, e, fx=fx), acc(grid[C.SP_ONLY], s, e, fx=fx)
        above.append(mix["liq"] > sp["liq"])
        gaps.append(mix["real_cagr"] - sp["real_cagr"])
    out["locked_10y"] = {"share_above": float(np.mean(above)), "median_gap": float(np.median(gaps))}
    out["actual_10y"] = {"share_above": float(t.above.mean()), "median_gap": float(t.gap.median())}
    return out


def relative_block(curves: dict) -> dict:
    ratio = relative.relative_equity(curves[C.HEAD], curves[C.SP_ONLY])
    return relative.relative_summary(ratio, warmup=12)


VARIANTS = {"base": {}, "cost_2x": {"cost": 2 * C.COST}, "cost_3x": {"cost": 3 * C.COST}, "d_plus_1": {"lag": 1}}


def variant_job(name: str) -> dict:
    kw = VARIANTS[name]
    row = {"variant": name}
    for label, key in (("mix", C.HEAD), ("sp", C.SP_ONLY)):
        w = G["grid"][key]
        a, c = acc(w, **kw), acc(w, contributions=True, **kw)
        row.update({f"{label}_cagr": a["real_cagr"], f"{label}_vol": a["vol"], f"{label}_dd": a["max_dd"],
                    f"{label}_trade_days": a["trade_days"], f"{label}_final_real": c["final_real"], f"{label}_irr": c["irr_real"]})
    above = [acc(G["grid"][C.HEAD], s, e, **kw)["liq"] > acc(G["grid"][C.SP_ONLY], s, e, **kw)["liq"] for s, e in window_list(10)]
    row.update(gap=row["mix_cagr"] - row["sp_cagr"], share10=float(np.mean(above)))
    row["H2"] = bool(row["gap"] >= BARS["h2"]["cagr_gap_min"])
    row["H4"] = bool(row["share10"] >= BARS["h4"]["share_min"])
    return row


def gates(returns: pd.DataFrame) -> dict:
    cfg = {k: v for k, v in META["validation"].items() if isinstance(v, dict)}

    def excess(mult: float = 1.0, **kw) -> pd.Series:
        a, b = (acc(G["grid"][k], cost=C.COST * mult, **kw) for k in (C.HEAD, C.SP_ONLY))
        return C.excess_curve(a["equity"], b["equity"])

    out = {}
    for name, kw in (("base", {}), ("d_plus_1", {"lag": 1})):
        curve = excess(**kw)
        g = run_gates(curve, config=cfg, rerun=lambda m, kw=kw: excess(m, **kw), pbo_returns=returns.to_numpy(), seed=SEED)
        r = curve.pct_change().dropna()
        out[name] = {"passed_required": int(sum(g["passes"].get(x, False) for x in REQUIRED)), "passes": g["passes"],
                     "detail": g["gates"], "overall_pass": g["overall_pass"], "final": float(curve.iloc[-1]),
                     "excess_cagr": float(curve.iloc[-1] ** (12 / len(r)) - 1),
                     "sharpe_monthly_x_sqrt12": float(r.mean() / r.std(ddof=1) * np.sqrt(12))}
    return out


def identities(curves: dict) -> dict:
    mkt = G["mkt"]
    one = acc(G["grid"][C.SP_ONLY], cost=0.0, tax=0.0)
    lv = C.levels(mkt, ["SP500"], *MAIN)["SP500"]
    full = C.months_of(*MAIN).insert(0, pd.Period(MAIN[0], "M") - 1)
    factor = (mkt.ptax.reindex(full).to_numpy() * mkt.uscpi.reindex(full).to_numpy())
    mix, sp = curves[C.HEAD], curves[C.SP_ONLY]
    brl = relative.relative_equity(mix, sp)
    usd = relative.relative_equity(mix / factor, sp / factor)
    w = G["grid"][C.HEAD]
    px = C.levels(mkt, list(w), *MAIN)
    target = pd.DataFrame(w, index=px.index)
    kw = dict(exec="close", cost=C.COST, min_change=0.05, tax_rate=C.TAX, carry_loss=True, initial=C.INITIAL)
    engine, it = C._trade(target, px, None, **kw), C._trade(target, px, 0, **kw)
    return {"i_one_asset_equals_index": float((one["equity"] / C.INITIAL / lv - 1).abs().max()),
            "ii_brl_ratio_equals_usd_ratio": float((usd / brl - 1).abs().max()),
            "iii_zero_lag_equals_engine": float((it.equity / engine.equity - 1).abs().max()),
            "tolerance": META["identities"]["tolerance"]}


# ---------------------------------------------------------------- summary
def build_summary(workers: int) -> tuple[dict, dict]:
    t0 = time.time()
    tick = lambda m: print(f"[{time.time() - t0:6.0f}s] {m}", flush=True)  # noqa: E731
    G["mkt"] = C.build(C.load_raw())
    G["grid"] = C.grid()
    keys = list(G["grid"])
    data, assets = data_block(), assets_block()
    tick("data")
    legacy, site = legacy_block(), site_block()
    tick("legacy and site parity")
    res = pmap(grid_job, keys, workers)
    grid = {k: row for k, row, _ in res}
    returns = pd.DataFrame({k: r for k, _, r in res})
    curves = {k: acc(G["grid"][k]) for k in (C.HEAD, C.SP_ONLY, C.RF_ONLY)}
    tick("the 115 configurations, lump sum and contributions")
    starts = dict(pmap(starts_job, keys, workers))
    tick("start years")
    roll = dict(pmap(rolling_job, keys, workers))
    shares, ten = rolling_block(roll)
    tick("rolling windows")
    rate, cur, split = rate_block(ten), currency_block(ten), split_shares(ten)
    eq = {k: v["equity"] for k, v in curves.items()}
    rel = relative_block(eq)
    ident = identities(eq)
    tick("real rate, currency, relative, identities")
    rob = pmap(variant_job, list(VARIANTS), workers)
    gate = gates(returns)
    tick("robustness and gates")

    rows = META["validation"]["dsr"]["ledger_rows"]
    fam = trials.family_n(META["family"], rows=rows)
    s0 = STARTS[0]
    main = cur["cells"][s0]
    parts = {
        "legacy": {name: {"cagr": legacy[k]["no_cost"]["real_cagr"], "max_dd": legacy[k]["no_cost"]["max_dd"]}
                   for name, k in (("IMAB5", C.RF_ONLY), ("SP500", C.SP_ONLY), ("MIX", C.HEAD))},
        "main": {"mix": grid[C.HEAD]["real_cagr"], "sp": grid[C.SP_ONLY]["real_cagr"]},
        "risk": {s: {"mix_vol": starts[C.HEAD][s]["vol"], "sp_vol": starts[C.SP_ONLY][s]["vol"],
                     "mix_dd": starts[C.HEAD][s]["max_dd"], "sp_dd": starts[C.SP_ONLY][s]["max_dd"]} for s in STARTS},
        "share10": shares[C.HEAD]["10"]["share_above"],
        "early_share": split["early"]["share"], "late_share": split["late"]["share"],
        "since_gap": starts[C.SP_ONLY][str(BARS["h5"]["since"])[:7]]["real_cagr"] - starts[C.HEAD][str(BARS["h5"]["since"])[:7]]["real_cagr"],
        "h6": rate["fit"]["IMAB5"]["before"],
        "h7": {"sp_actual": main[C.SP_ONLY]["brl"]["real_cagr"], "sp_locked": main[C.SP_ONLY]["locked"]["real_cagr"],
               "mix_locked": main[C.HEAD]["locked"]["real_cagr"]},
        "passed_required": gate["base"]["passed_required"]}
    V = C.verdicts(parts)
    s = {"slug": META["slug"], "n_trials": META["n_trials"], "family": META["family"], "seed": SEED, "bars": BARS,
         "family_n": {"family_snapshot": fam, "program_snapshot": trials.totals(rows=rows)["program"], "this_study": META["n_trials"]},
         "power": power.p_pass(years=len(C.months_of(*MAIN)) / 12, sharpe=META["power"]["expected_sharpe"], trials=fam),
         "window": list(MAIN), "data": data, "assets": assets, "legacy": legacy, "legacy_share": LEGACY_SHARE, "site": site,
         "grid": grid, "starts": starts, "shares": shares, "ten_year": ten.to_dict("records"), "split": split, "rate": rate,
         "currency": cur, "relative": rel, "identities": ident, "robustness": rob, "gates": gate, "parts": parts,
         "verdicts": {h: v["pass"] for h, v in V.items()}, "hypotheses": V}
    G["series"] = {k: {"equity": v["equity"], "defl": v["defl"]} for k, v in curves.items()}
    return plain(s), G["series"]


# ---------------------------------------------------------------- results files
def pct(x, d=1) -> str:
    return "—" if x is None else f"{100 * x:.{d}f}%"


def tables(s: dict) -> str:
    out = []
    p4 = lambda cols: {c: "{:.4f}" for c in cols}  # noqa: E731
    rows = [{"portfolio": k, "legacy cagr": v["legacy"]["real_cagr"], "rebuilt, no cost": v["no_cost"]["real_cagr"], "rebuilt, base": v["base"]["real_cagr"],
             "legacy vol": v["legacy"]["vol"], "vol": v["base"]["vol"], "legacy dd": v["legacy"]["max_dd"], "dd": v["base"]["max_dd"]} for k, v in s["legacy"].items()]
    out += ["## Parity with the original study (main window)", markdown_table(rows, list(rows[0]), p4(list(rows[0])[1:])), ""]
    rows = [{"cell": k, **{f"rv{p}": s["grid"][_cell(k, p)]["real_cagr"] for p in C.PCTS}} for k in _cells()]
    out += ["## Real CAGR by equity weight (main window)", markdown_table(rows, list(rows[0]), p4(list(rows[0])[1:])), ""]
    rows = [{"cell": k, **{f"rv{p}": s["shares"][f"{k}|{p}"]["10"]["share_above"] for p in C.PCTS[:-1]}} for k in _cells()]
    out += ["## Share of ten-year windows above 100% equity", markdown_table(rows, list(rows[0]), p4(list(rows[0])[1:])), ""]
    rows = [{"start": k, **v} for k, v in s["rate"]["starts"].items()]
    out += ["## By start month (to 2026-10)", markdown_table(rows, list(rows[0]), p4(list(rows[0])[1:])), ""]
    rows = s["robustness"]
    out += ["## Robustness (50/50 and 100% S&P 500)", markdown_table(rows, list(rows[0]), p4([c for c in rows[0] if c not in ("variant", "H2", "H4", "mix_trade_days", "sp_trade_days")])), ""]
    rows = [{"hypothesis": h, "pass": v} for h, v in s["verdicts"].items()]
    out += ["## Verdicts", markdown_table(rows, ["hypothesis", "pass"]), ""]
    return "\n".join(out) + "\n"


def _cells() -> list[str]:
    return [f"{rf}|{rv}" for rf in C.FIXED_INCOME for rv in C.EQUITY]


def _cell(cell: str, pct_: int) -> str:
    return C.key_of(*cell.split("|"), pct_)


def write_results(s: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    csv = lambda rows, name: pd.DataFrame(rows).to_csv(RESULTS / name, index=False, float_format="%.6f")  # noqa: E731
    csv([{"config": k, **{x: y for x, y in v.items() if x != "contributions"}, **v["contributions"]} for k, v in s["grid"].items()], "grid.csv")
    csv([{"config": k, "start": st, **v} for k, d in s["starts"].items() for st, v in d.items()], "starts.csv")
    csv([{"cell": k, "years": int(h), **v} for k, d in s["shares"].items() for h, v in d.items()], "rolling.csv")
    csv(s["ten_year"], "windows_10y.csv")
    csv([{"config": k, "start": st, "lens": lens, **v} for st, d in s["currency"]["cells"].items() for k, c in d.items() for lens, v in c.items()], "currency.csv")
    csv(s["robustness"], "robustness.csv")
    (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))


# ---------------------------------------------------------------- figures
def figures(s: dict, ser: dict) -> None:
    ASSETS.mkdir(exist_ok=True)
    sv = lambda fig, name: charts.save(fig, ASSETS / name)  # noqa: E731
    bench = LABEL[C.SP_ONLY]
    wealth = pd.DataFrame({LABEL[k]: ser[k]["equity"] / ser[k]["defl"] for k in (C.HEAD, C.RF_ONLY, C.SP_ONLY)})
    sv(charts.line(wealth, title="R$ 10,000 of 1996 in today's account, after inflation", subtitle="1996-04 to 2026-10, reais over the IPCA, tax paid on realization, log scale", y_title="R$ of April 1996", log=True, benchmark=bench, dashes=True), "fig01-real-wealth.png")
    rows = {f"{c.split('|')[0]} + {c.split('|')[1]}": {f"RV {p}%": s["grid"][_cell(c, p)]["real_cagr"] for p in C.PCTS} for c in _cells()}
    heat = pd.DataFrame(rows).T
    sv(charts.heatmap(heat, title="Real CAGR by equity weight", subtitle="1996-05 to 2026-10, after tax. Proxy months: SELIC to 2001-12, IMAB* to 2003-09, VT to 2008-06, NDX to 1999-03", text=heat.map(lambda x: f"{100 * x:.1f}")), "fig02-grid.png")
    t = pd.DataFrame(s["ten_year"])
    t = t[t.rf == "IMAB5"]
    idx = pd.PeriodIndex(t.start, freq="M").to_timestamp()
    f3 = pd.DataFrame({"50/50 less S&P 500, a year": t.gap.to_numpy(), "real Selic of the 12 months before": t.real_selic_before.to_numpy()}, idx)
    sv(charts.line(f3, title="Ten-year advantage of the 50/50 and the real rate at the start", subtitle="By start month of each ten-year window; above 0% the 50/50 grew faster", y_title="a year", percent=True, dashes=True), "fig03-advantage-by-start.png")
    split = str(BARS["h5"]["split"])[:7]
    f4 = pd.DataFrame({"x": 100 * t.real_selic_before.to_numpy(), "y": 100 * t.gap.to_numpy(), "label": "",
                       "group": np.where(t.start.to_numpy() < split, "starts up to 2005", "starts from 2006")})
    sv(charts.scatter(f4, x="x", y="y", label="label", color="group", title="Advantage of the 50/50 against the real rate at the start", subtitle="Ten-year windows, overlapping", x_title="real Selic of the 12 months before (% a year)", y_title="50/50 less S&P 500 (points a year)"), "fig04-advantage-vs-real-rate.png")
    f5 = pd.DataFrame({f"{h} years": {p: s["shares"][f"IMAB5|SP500|{p}"][str(h)]["share_above"] for p in C.PCTS[:-1]} for h in HORIZONS})
    sv(charts.line(f5, title="Share of windows that end above 100% S&P 500", subtitle="IMA-B 5 + S&P 500, by weight of equity and length of the window", y_title="share of windows", x_title="weight of the S&P 500 (%)", percent=True, dashes=True), "fig05-share-by-weight.png")
    main = s["currency"]["cells"][STARTS[0]]
    lenses = {"reais, actual PTAX": "brl", "reais, real rate locked": "locked", "dollars": "usd"}
    f6 = pd.DataFrame({LABEL[k]: {n: main[k][v]["real_cagr"] for n, v in lenses.items()} for k in (C.SP_ONLY, C.HEAD)})
    currency = charts.bar(f6, title="Real CAGR under three views of the currency", subtitle="1996-05 to 2026-10, after tax", y_title="a year", value_format="{:.1%}")
    sv(currency.update_yaxes(tickformat=".0%"), "fig06-currency.png")
    dd = pd.DataFrame({k: wealth[k] / wealth[k].cummax() - 1 for k in wealth.columns})
    sv(charts.line(dd, title="Drawdown after inflation", subtitle="From the running peak of real wealth, month ends", y_title="drawdown", percent=True, benchmark=bench, dashes=True), "fig07-drawdowns.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    if a.tables:
        (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))
        return
    s, ser = build_summary(a.workers)
    write_results(s)
    figures(s, ser)
    print(json.dumps(s["verdicts"]))


if __name__ == "__main__":
    main()
