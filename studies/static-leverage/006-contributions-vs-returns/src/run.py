"""Study static-leverage/006: contributions against returns, post #181 rebuilt on real history.

`uv run python studies/static-leverage/006-contributions-vs-returns/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, savers, expense ratios and the family come
from meta.yaml, written before the first run. The savings paths are `oq_tools.retirement.lifecycle` runs of one vehicle at a time (core.unit_paths); the post's calculator is rebuilt from
`oq_tools.calculators.tvm`.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_tools.core import backtest
from oq_tools.core.backtest import load_prices, xirr
from oq_tools.core.market import load_ptax
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.gates import REQUIRED, run_gates

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
BARS, SEED = META["bars"], META["seed"]
LAST = str(META["datasets"]["last_session"])
INITIAL = 10_000.0
SAVERS = META["savers"]
A_, B_, C_, D_ = (SAVERS[k] for k in "ABCD")
WINDOWS = {k: [str(d) for d in v] for k, v in META["windows"].items() if k in ("LONG", "MODERN")}
HORIZONS = {k: list(v) for k, v in META["horizons"].items()}
ERAS = {k: [str(d) for d in v] for k, v in META["windows"]["eras"].items()}
CHAINS = {n: v["chain"] for n, v in META["vehicles"].items()}
VEHICLES = {k: [n for n, v in META["vehicles"].items() if v["window"] == "LONG" or k == "MODERN"] for k in WINDOWS}
OWN = {n: v["window"] for n, v in META["vehicles"].items()}                       # the window of each vehicle
VARIANTS = {"base": {"offset": 0, "mult": 1}, "d_plus_1": {"offset": 1, "mult": 1}, "cost_2x": {"offset": 0, "mult": 2}, "cost_3x": {"offset": 0, "mult": 3}}
CLAIMS = META["post_parity"]["post_claims"]
MARKET = META["post_parity"]["market_claims"]
PWIN = {k: [str(d) for d in v] for k, v in META["post_parity"]["windows"].items()}
LEG = META["legacy"]
# legacy ITER035_VARIANTS_VALIDATION.json (quantlab strategy_hunt_loop/deploy_studies/iter035_variants), 1986-01-03 to 2026-04-17, 10150 bars: the time-weighted CAGR of the legacy's
# SPYSIM buy-and-hold and V1 curves; context only, added at the third reading (2026-12-14), no bar
LEGACY_TWR_CAGR = {"BENCH_SPYSIM_buyhold": 0.11488421330283116, "V1_NTSX_GDE_67_33": 0.15421785318311731}
SINCE_REAL = "1994-07-01"                               # the Real: `load_ptax` holds the rate flat before it, so the PTAX variant is also run from here (an addition after the first run, no bar)
PLAIN = ["SPYSIM", "VTISIM", "VOO", "SCHG", "QQQ", "INFLATION", "CASHX", "IEFSIM", "GLDSIM", "GDESIM", "ZROZSIM", "SSOSIM", "KMLMSIM", "NTSX", "GDE", "KMLM", "SSO", "ZROZ", "GLD"]


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


# ---- the series ----------------------------------------------------------------------------------

def prices() -> pd.DataFrame:
    chains = [c for n, c in CHAINS.items() if n not in ("SPY", "NTSX_GDE")]
    return load_prices([*PLAIN, *chains], ("1800-01-01", "2100-01-01")).loc[:LAST]


class Frame:
    """The vehicles of one window on its sessions: daily returns, the price level and the windows' starts."""

    def __init__(self, levels: pd.DataFrame, infl: pd.Series, name: str):
        a, z = WINDOWS[name]
        lv = levels.loc[a:z, VEHICLES[name]]
        if lv.isna().any().any():
            raise ValueError(f"window {name}: missing prices {lv.isna().sum()[lv.isna().sum() > 0].to_dict()}")
        self.name, self.level, self.index = name, lv, lv.index
        self.infl = infl.reindex(lv.index).to_numpy()
        if np.isnan(self.infl).any():
            raise ValueError(f"window {name}: INFLATION has gaps on the sessions of the vehicles")
        self.ret = {v: lv[v].pct_change().fillna(0.0).to_numpy() for v in lv}
        self.cache: dict = {}

    def units(self, h: int, offset: int = 0, mult: int = 1) -> dict:
        """The unit paths and the real TWR CAGR of every vehicle for horizon `h`, D+1 offset and cost multiplier (extra drag (mult - 1) x ER)."""
        key = (h, offset, mult)
        if key not in self.cache:
            n = C.TRADING_DAYS * h
            starts = C.window_starts(self.index, n, offset)
            infl = C.inflation_index(self.infl, starts, n)
            out = {"starts": starts, "units": {}, "cagr": {}}
            for v in self.level:
                drag = (mult - 1) * C.ER[v]
                if mult > 1 and drag == 0:
                    base = self.units(h, offset, 1)
                    out["units"][v], out["cagr"][v] = base["units"][v], base["cagr"][v]
                    continue
                R = C.stack_windows(self.ret[v], starts, n)
                out["units"][v], out["cagr"][v] = C.unit_paths(R, infl, h, drag), C.twr_cagr(R, infl, h, drag)
            self.cache[key] = out
        return self.cache[key]


def era_masks(starts_dates: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    return {k: np.asarray((starts_dates >= pd.Timestamp(a)) & (starts_dates <= pd.Timestamp(b))) for k, (a, b) in ERAS.items()}


# ---- the post's calculator -------------------------------------------------------------------------

def calculator_block() -> dict:
    cells, tables = [], {}
    for tname, tb in CLAIMS["tables"].items():
        for cname in ("config1", "config2"):
            c = tb[cname]
            sheet = C.sheet_table(c["initial"], c["monthly"], c["rate"], c["years"])
            closed = C.calculator_table(c["initial"], c["monthly"], c["rate"], c["years"])
            tables[f"{tname}/{cname}"] = {"closed": closed, "sheet": sheet}
            for y, (post, s, f) in enumerate(zip(c["values"], sheet, closed), 1):
                cells.append({"table": tname, "config": cname, "year": y, "post": post, "sheet": s, "closed_form": f,
                              "sheet_pass": abs(post - s) <= BARS["h1"]["tolerance_usd"] + 1e-9, "closed_pass": abs(post - f) <= BARS["h1"]["closed_form_tolerance_usd"] + 1e-9})
    t = tables
    a_85, b_85 = t["post-06/config1"]["sheet"], t["post-06/config2"]["sheet"]
    a_12, b_12 = t["post-01/config1"]["sheet"], t["post-01/config2"]["sheet"]
    c_, d_ = t["post-04/config1"]["sheet"], t["post-04/config2"]["sheet"]
    claims = {"at_8_45_a_first_ahead_year": C.first_ahead_year(a_85, b_85), "at_12_a_first_ahead_year": C.first_ahead_year(a_12, b_12), "zero_plus_1000_first_ahead_year": C.first_ahead_year(c_, d_)}
    claims["at_8_45_a_never_ahead"] = claims["at_8_45_a_first_ahead_year"] is None
    return {"cells": len(cells), "sheet_pass": sum(c["sheet_pass"] for c in cells), "closed_pass": sum(c["closed_pass"] for c in cells),
            "max_abs_diff_sheet": max(abs(c["post"] - c["sheet"]) for c in cells), "max_abs_diff_closed_form": max(abs(c["post"] - c["closed_form"]) for c in cells),
            "claims": claims, "tables": tables, "cells_detail": cells}


def breakeven_block() -> dict:
    base = BARS["h2"]["base_rate"]
    out = {}
    for y in BARS["h2"]["report_years"]:
        r = C.breakeven_rate(y, base, (A_["initial"], A_["monthly"]), (B_["initial"], B_["monthly"]))
        out[str(y)] = {"r_star": r, "ratio": r / base}
    return out


def month_end_stats(level: pd.Series, a: str, b: str, deflator: pd.Series | None = None) -> dict:
    """CAGR and maximum drawdown on month-end levels of the window [a, b], the first level being the close of the window's first session; the unit is the month."""
    lv = level.loc[a:b]
    if deflator is not None:
        lv = lv / deflator.reindex(lv.index)
    me = lv.groupby(lv.index.to_period("M")).last()
    s = np.r_[lv.iloc[0], me.to_numpy()]
    years = (len(s) - 1) / 12
    return {"cagr": float((s[-1] / s[0]) ** (1 / years) - 1), "max_drawdown": float((s / np.maximum.accumulate(s) - 1).min()), "months": len(s) - 1, "window": [str(lv.index[0].date()), str(lv.index[-1].date())]}


def market_parity(px: pd.DataFrame) -> dict:
    infl = px["INFLATION"].dropna()
    cells = []

    def cell(post: str, series: str, metric: str, claim: float, got: float, kind: str):
        tol = MARKET[post]["tolerance"][kind]
        cells.append({"post": post, "series": series, "metric": metric, "post_value": claim, "rebuilt": got, "diff": got - claim, "tolerance": tol, "pass": abs(got - claim) <= tol})

    a, z = PWIN["post_03"]
    nom, real = month_end_stats(px["VTISIM"].dropna(), a, z), month_end_stats(px["VTISIM"].dropna(), a, z, infl)
    m = MARKET["post_03"]["VTISIM"]
    cell("post_03", "VTISIM", "cagr_nominal", m["cagr_nominal"], nom["cagr"], "cagr")
    cell("post_03", "VTISIM", "max_drawdown", m["max_drawdown"], nom["max_drawdown"], "max_drawdown")
    cell("post_03", "VTISIM", "cagr_real", m["cagr_real"], real["cagr"], "cagr")
    for post in ("post_02", "post_05"):
        a, z = PWIN[post]
        for name, claim in MARKET[post].items():
            if name == "tolerance":
                continue
            st = month_end_stats(px[name].dropna(), a, z)
            cell(post, name, "cagr", claim["cagr"], st["cagr"], "cagr")
            cell(post, name, "max_drawdown", claim["max_drawdown"], st["max_drawdown"], "max_drawdown")
    return {"cells": cells, "pass": sum(c["pass"] for c in cells), "n": len(cells), "windows": PWIN, "not_reproducible": META["post_parity"]["not_reproducible"],
            "vti_nominal": nom, "vti_real": real}


# ---- the savings -------------------------------------------------------------------------------

def row(frame: Frame, h: int, vname: str, x: str, variant: str, with_irr: bool) -> tuple[dict, dict]:
    spec = VARIANTS[variant]
    u = frame.units(h, spec["offset"], spec["mult"])
    cost = C.COST * spec["mult"]
    a = C.saver(u["units"][x], A_["initial"], A_["monthly"], cost)
    b = C.saver(u["units"]["SPY"], B_["initial"], B_["monthly"], cost)
    out = C.compare(a, b)
    out["share_b_ahead"] = 1 - out["share_a_ahead"]
    m = C.multiplier(u["units"][x], u["units"]["SPY"])
    out.update({"m_" + k: v for k, v in C.quantiles(m).items()})
    out["m_inv_median"] = float(np.median(1 / m))          # the odd window count makes this the reciprocal of the median of M
    out["cagr_gap_median"] = float(np.median(u["cagr"][x] - u["cagr"]["SPY"]))
    if with_irr:
        ia, ib = C.irr(a[:, -1], A_["initial"], A_["monthly"], h), C.irr(b[:, -1], B_["initial"], B_["monthly"], h)
        out.update({"irr_a_median": float(np.median(ia)), "irr_b_median": float(np.median(ib)), "irr_gap_median": float(np.median(ia - ib))})
    return out, {"m": m, "a": a, "b": b, "starts": u["starts"]}


def savings_block(frames: dict[str, Frame], t0: float) -> tuple[dict, dict, dict]:
    savings, eras, keep = {}, {}, {}
    for wname, fr in frames.items():
        savings[wname], eras[wname] = {}, {}
        for h in HORIZONS[wname]:
            savings[wname][str(h)], eras[wname][str(h)] = {}, {}
            for x in VEHICLES[wname]:
                savings[wname][str(h)][x] = {}
                for variant in VARIANTS:
                    r, raw = row(fr, h, wname, x, variant, with_irr=variant == "base")
                    savings[wname][str(h)][x][variant] = r
                    if variant == "base":
                        masks = era_masks(fr.index[raw["starts"]])
                        eras[wname][str(h)][x] = {e: ({"n_windows": int(m.sum()), "share_b_ahead": float((raw["b"][m, -1] > raw["a"][m, -1]).mean()), "m_median": float(np.median(raw["m"][m]))} if m.any() else None) for e, m in masks.items()}
                        keep[(wname, h, x)] = raw
            tick(f"{wname} {h} years", t0)
    return savings, eras, keep


def head_start_block(frames: dict[str, Frame]) -> dict:
    out = {}
    for wname, fr in frames.items():
        out[wname] = {}
        for h in HORIZONS[wname]:
            u = fr.units(h)["units"]["SPY"]
            c, d = C.saver(u, C_["initial"], C_["monthly"]), C.saver(u, D_["initial"], D_["monthly"])
            r = C.compare(c, d)
            ahead = (c[:, 1:] > d[:, 1:])
            first = np.where(ahead.any(axis=1), ahead.argmax(axis=1) + 1, 0)
            r["share_c_ahead"] = r.pop("share_a_ahead")
            r["first_ahead_year_median"] = float(np.median(first[first > 0]) / 12) if (first > 0).any() else None
            out[wname][str(h)] = r
    return out


def integrity_block(frames: dict[str, Frame]) -> dict:
    """The linearity of the final wealth in (initial, monthly) on real data: SPY2X over 20 years, one direct `simulate` of the saver A against the combination of the unit paths."""
    fr = frames["LONG"]
    h, x = 20, "SPY2X"
    n = C.TRADING_DAYS * h
    starts = C.window_starts(fr.index, n)
    R = C.stack_windows(fr.ret[x], starts, n)
    infl = C.inflation_index(fr.infl, starts, n)
    direct = C._real_wealth(R, infl, h, 0.0, A_["initial"], A_["monthly"])[:, ::C.FLOW_DAYS]
    combo = C.saver(fr.units(h)["units"][x], A_["initial"], A_["monthly"], cost=0.0)
    return {"vehicle": x, "horizon": h, "windows": int(len(starts)), "max_relative_error": float(np.max(np.abs(direct - combo) / np.abs(direct)))}


# ---- relative lens and gates -------------------------------------------------------------------------

def relative_block(levels: pd.DataFrame) -> dict:
    out = {}
    for x in ("SPY2X", "SPY3X", "SCV", "QQQ", "NTSX_GDE"):
        out[x] = {}
        for wname in ("LONG", "MODERN"):
            if wname == "LONG" and OWN[x] != "LONG":
                continue
            a, z = WINDOWS[wname]
            lv = levels.loc[a:z, [x, "SPY"]]
            rel = relative_equity(lv[x], lv["SPY"])
            out[x][wname] = {"relative_summary": relative_summary(rel, warmup=BARS["warmup"]),
                             "telltale": {str(h): telltale(windows(lv[x], lv["SPY"], h, warmup=BARS["warmup"]), h) for h in BARS["rolling_windows_years"]}}
    return out


def gates_block(levels: pd.DataFrame) -> dict:
    a, z = WINDOWS["MODERN"]
    names = list(META["vehicles"])
    mat = np.column_stack([levels.loc[a:z, n].pct_change().fillna(0.0).to_numpy() for n in names])
    out = {"pbo_configurations": names, "pbo_window": [a, z]}
    for n in names:
        wa, wz = WINDOWS[OWN[n]]
        lv = levels.loc[wa:wz, n]
        er = C.ER[n] / 100 / C.TRADING_DAYS

        def rerun(mult: float, lv=lv, er=er) -> pd.Series:
            r = lv.pct_change().fillna(0.0) - (mult - 1) * er
            return INITIAL * (1 + r).cumprod()

        g = run_gates(INITIAL * lv / lv.iloc[0], config=META["validation"], seed=SEED, rerun=rerun, pbo_returns=mat)
        out[n] = {"window": [wa, wz], "passes": g["passes"], "overall_pass": all(g["passes"].get(x, False) for x in REQUIRED), "detail": g["gates"]}
    return out


# ---- the legacy simulation ---------------------------------------------------------------------------

def deposits(level: pd.Series, a: str, z: str) -> tuple[pd.DatetimeIndex, np.ndarray, pd.Series]:
    """Dates and positions of the legacy's deposits: the initial one on the first session and one every 21 sessions after it."""
    lv = level.loc[a:z]
    pos = np.arange(0, len(lv), C.FLOW_DAYS)
    return lv.index[pos], pos, lv


def legacy_run(level: pd.Series, ptax: pd.Series | None, start: str | None = None) -> dict:
    p = LEG["rebuild"]
    fx_net = (1 - p["fx_cost"][0]) * (1 - p["fx_cost"][1])
    dates, pos, lv = deposits(level, start or str(p["start"]), str(p["end"]))
    brl = np.where(pos == 0, p["initial_brl"], p["monthly_brl"]).astype(float)
    rate = np.full(len(pos), p["usd_brl"]) if ptax is None else ptax.reindex(lv.index).ffill().to_numpy()[pos]
    usd = brl / rate * fx_net
    final_usd = float((usd * lv.iloc[-1] / lv.to_numpy()[pos]).sum())
    end_rate = p["usd_brl"] if ptax is None else float(ptax.reindex(lv.index).ffill().iloc[-1])
    final_brl = final_usd * end_rate
    flows = [-float(b) for b in brl] + [final_brl]
    return {"final_usd": final_usd, "final_brl": final_brl, "total_invested_brl": float(brl.sum()), "multiplier_brl": final_brl / float(brl.sum()),
            "irr": xirr([*dates, lv.index[-1]], flows) / 100, "deposits": int(len(pos)), "years": (lv.index[-1] - lv.index[0]).days / 365.25}


def twr_cagr(level: pd.Series, a: str, z: str) -> float:
    """Time-weighted CAGR of the level on the legacy's base: sessions / 252 years."""
    lv = level.loc[a:z].to_numpy()
    return float((lv[-1] / lv[0]) ** (C.TRADING_DAYS / (len(lv) - 1)) - 1)


def irr_check(spy: pd.Series) -> dict:
    """The exact IRR of the flows implied by each legacy line's own JSON (deposits on the SPY sessions, the JSON's final in BRL on the last one) against its `irr_approx`."""
    p = LEG["rebuild"]
    dates, pos, lv = deposits(spy, str(p["start"]), str(p["end"]))
    brl = np.where(pos == 0, p["initial_brl"], p["monthly_brl"]).astype(float)
    rows = {**{n: [v["final_usd"], v["multiplier_brl"], v["irr_approx"]] for n, v in LEG["json"].items()}, **LEG["quoted_not_rebuilt"]}
    out = {}
    for n, (final_usd, mult, approx) in rows.items():
        final_brl = final_usd * p["usd_brl"]
        implied = xirr([*dates, lv.index[-1]], [*(-brl), final_brl]) / 100
        out[n] = {"final_usd": final_usd, "final_brl": final_brl, "multiplier_brl": mult, "irr_approx": approx, "implied_irr": implied, "ratio": approx / implied}
    return out


def legacy_block(px: pd.DataFrame, levels: pd.DataFrame) -> dict:
    ptax = load_ptax()
    v1 = C.ntsx_gde_level(px, cost=0.0, weights=LEG["rebuild"]["v1_weights"])
    series = {"BENCH_SPYSIM_buyhold": levels["SPY"], "V1_NTSX_GDE_67_33": v1}
    tol = LEG["tolerance"]
    since = SINCE_REAL
    p = LEG["rebuild"]
    out = {"quoted_not_rebuilt": LEG["quoted_not_rebuilt"], "tolerance": tol}
    for name, lv in series.items():
        ref = LEG["json"][name]
        fixed, ptx = legacy_run(lv, None), legacy_run(lv, ptax)
        out[name] = {"json": ref, "fixed_fx": fixed, "ptax": ptx, "fixed_fx_since_real": legacy_run(lv, None, since), "ptax_since_real": legacy_run(lv, ptax, since),
                     "final_rel_diff": fixed["final_usd"] / ref["final_usd"] - 1, "irr_diff": fixed["irr"] - ref["irr_approx"],
                     "twr_cagr": twr_cagr(lv, str(p["start"]), str(p["end"])), "legacy_twr_cagr": LEGACY_TWR_CAGR[name],
                     "pass": bool(abs(fixed["final_usd"] / ref["final_usd"] - 1) <= tol["final_usd_rel"] and abs(fixed["irr"] - ref["irr_approx"]) <= tol["irr"])}
    # Third-reading diagnostic, no bar and not a trial: V1 with both legs free of financing cost, the assumption of the legacy's own V0 (cause of the V1 gap, see the report).
    free = C.ntsx_gde_free_level(px, LEG["rebuild"]["v1_weights"]).reindex(levels.index).ffill()
    fr = legacy_run(free, None)
    out["V1_free_financing_probe"] = {"fixed_fx": fr, "final_rel_diff": fr["final_usd"] / LEG["json"]["V1_NTSX_GDE_67_33"]["final_usd"] - 1, "twr_cagr": twr_cagr(free, str(p["start"]), str(p["end"]))}
    out["irr_check"] = irr_check(levels["SPY"])
    return out


# ---- hypotheses ----------------------------------------------------------------------------------------

def hypotheses(summary: dict) -> dict:
    b, par, sav = BARS, summary["post_parity"]["calculator"], summary["savings"]
    h1 = {"sheet_cells": par["sheet_pass"], "closed_form_cells": par["closed_pass"], "cells": par["cells"], "claims": par["claims"]}
    h1["pass"] = bool(par["sheet_pass"] == par["cells"] and par["closed_pass"] == par["cells"] and par["claims"]["at_8_45_a_never_ahead"]
                      and par["claims"]["at_12_a_first_ahead_year"] == b["h1"]["claims"]["at_12_a_first_ahead_year"]
                      and par["claims"]["zero_plus_1000_first_ahead_year"] == b["h1"]["claims"]["zero_plus_1000_first_ahead_year"])
    r20 = summary["breakeven"]["20"]
    h2 = {"r_star_20": r20["r_star"], "ratio": r20["ratio"], "bar_ratio": b["h2"]["ratio_min"], "pass": bool(r20["ratio"] >= b["h2"]["ratio_min"])}
    sb = {x: sav[OWN[x]]["20"][x]["base"]["share_b_ahead"] for x in b["h3"]["vehicles"]}
    h3 = {"share_b_ahead_20y": sb, "modern": {x: sav["MODERN"]["20"][x]["base"]["share_b_ahead"] for x in b["h3"]["also_modern"]}, "bar": b["h3"]["share_b_ahead_min"], "pass": bool(all(v >= b["h3"]["share_b_ahead_min"] for v in sb.values()))}
    med = {x: [sav["LONG"][str(h)][x]["base"]["m_median"] for h in b["h4"]["horizons"]] for x in b["h4"]["vehicles"]}
    # `pass` reads M by the description registered in meta (B_X / B_SPY, what a SPY saver must contribute to tie); the `savers.multiplier` line of meta writes the formula the other
    # way round (B_SPY / B_X), so H4 is also reported under that reading (the reciprocal), added at the third reading.
    med_inv = {x: [sav["LONG"][str(h)][x]["base"]["m_inv_median"] for h in b["h4"]["horizons"]] for x in b["h4"]["vehicles"]}
    h4 = {"median_m": med, "pass": bool(all(all(np.diff(v) > 0) for v in med.values())),
          "median_m_formula_reading": med_inv, "pass_formula_reading": bool(all(all(np.diff(v) > 0) for v in med_inv.values()))}
    hs = summary["head_start"]["LONG"]["20"]["share_c_ahead"]
    h5 = {"share_c_ahead_20y": hs, "bar": b["h5"]["share_c_ahead_min"], "pass": bool(hs >= b["h5"]["share_c_ahead_min"])}
    return {"H1": h1, "H2": h2, "H3": h3, "H4": h4, "H5": h5}


# ---- the run -------------------------------------------------------------------------------------------

def run() -> dict:
    t0 = time.time()
    px = prices()
    levels, carried = C.carry_forward(C.vehicle_levels(px, CHAINS))
    infl = px["INFLATION"].dropna()
    t0 = tick("prices and vehicles", t0)
    frames = {k: Frame(levels, infl, k) for k in WINDOWS}
    out = {"windows": {k: [str(f.index[0].date()), str(f.index[-1].date())] for k, f in frames.items()},
           "first_dates": {n: str(levels[n].dropna().index[0].date()) for n in levels}, "carried_sessions": carried}
    out["post_parity"] = {"calculator": calculator_block(), "market": market_parity(px)}
    out["breakeven"] = breakeven_block()
    t0 = tick("calculator and parity", t0)
    out["integrity"] = integrity_block(frames)
    out["savings"], out["eras"], keep = savings_block(frames, t0)
    out["head_start"] = head_start_block(frames)
    t0 = tick("savings", t0)
    out["relative"] = relative_block(levels)
    out["gates"] = gates_block(levels)
    t0 = tick("relative and gates", t0)
    out["legacy"] = legacy_block(px, levels)
    out["hypotheses"] = hypotheses(out)
    out["n_trials"], out["n_trials_family"], out["seed"] = META["n_trials"], trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"]), SEED
    tick("legacy and hypotheses", t0)
    return out, levels, keep, frames


# ---- figures ---------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, levels: pd.DataFrame, keep: dict) -> None:
    from oq_tools.report import charts
    cal = s["post_parity"]["calculator"]["tables"]
    yrs = list(range(1, 21))
    g = pd.DataFrame({"10k + 1k a month at 8.45%": cal["post-06/config1"]["sheet"], "10k + 1k a month at 12%": cal["post-01/config1"]["sheet"], "10k + 2k a month at 6.45%": cal["post-06/config2"]["sheet"],
                      "0 + 1k a month at 6.45%": cal["post-04/config1"]["sheet"], "50k + 500 a month at 6.45%": cal["post-04/config2"]["sheet"]}, index=yrs)
    _save(charts.line(g, title="The post's calculator rebuilt: value by year, five plans", y_title="US$", x_title="year", dashes=True), "fig01-calculator.png")
    be = pd.DataFrame({"r* that ties 10k + 1k with 10k + 2k at 6.45%": {f"{y} years": v["r_star"] for y, v in s["breakeven"].items()}, "6.45% baseline": {f"{y} years": 0.0645 for y in s["breakeven"]}})
    _save(charts.bar(be, title="Return needed for 1,000 a month to tie with 2,000 a month at 6.45%", y_title="constant yearly return", value_format="{:.1%}"), "fig02-breakeven.png")
    rows = {}
    for wname, hh in (("LONG", 20), ("MODERN", 20)):
        for x in VEHICLES[wname]:
            if x == "SPY":
                continue
            d = s["savings"][wname][str(hh)][x]["base"]
            rows[f"{x} ({wname})"] = {"p5": d["ratio_p5"], "median": d["ratio_median"], "p95": d["ratio_p95"]}
    _save(charts.dot(pd.DataFrame(rows).T, title="Final wealth of A (10k + 1k a month in X) over B (10k + 2k a month in SPY), 20 years", subtitle="1 = tie; real terms; monthly rolling windows", x_title="A / B"), "fig03-ratio-20y.png")
    line = pd.DataFrame({x: [s["savings"]["LONG"][str(h)][x]["base"]["share_a_ahead"] for h in HORIZONS["LONG"]] for x in VEHICLES["LONG"] if x != "SPY"}, index=HORIZONS["LONG"])
    _save(charts.line(line, title="Share of windows in which A (1,000 in X) ends ahead of B (2,000 in SPY), by horizon", subtitle="LONG window, 1928 to 2026", y_title="share of windows", x_title="years", percent=True, dashes=True), "fig04-share-ahead.png")
    mline = pd.DataFrame({x: [s["savings"]["LONG"][str(h)][x]["base"]["m_median"] for h in HORIZONS["LONG"]] for x in VEHICLES["LONG"] if x != "SPY"}, index=HORIZONS["LONG"])
    _save(charts.line(mline, title="Median multiplier of the contribution that a SPY saver needs to tie with X, by horizon", subtitle="LONG window; 1 = the same contribution, 2 = double", y_title="M", x_title="years", dashes=True), "fig05-multiplier.png")
    hs = pd.DataFrame({w: pd.Series({h: s["head_start"][w][str(h)]["share_c_ahead"] for h in HORIZONS[w]}) for w in ("LONG", "MODERN")})
    _save(charts.line(hs, title="Share of windows in which 0 + 1,000 a month ends ahead of 50,000 + 500 a month, SPY", y_title="share of windows", x_title="years", percent=True, dashes=True), "fig06-head-start.png")
    a, z = WINDOWS["MODERN"]
    rel = pd.DataFrame({x: relative_equity(levels.loc[a:z, x], levels.loc[a:z, "SPY"]) for x in ("SPY2X", "SPY3X", "SCV", "QQQ", "NTSX_GDE")})
    _save(charts.line(rel, title="Each vehicle over SPY: relative equity since 1986", subtitle="above 1 the vehicle is ahead of buy-and-hold SPY", log=True, y_title="vehicle / SPY (log)", x_title="date", dashes=True), "fig07-relative.png")
    leg = {n: {"legacy JSON": s["legacy"][n]["json"]["multiplier_brl"], "rebuilt, fixed rate 5.0": s["legacy"][n]["fixed_fx"]["multiplier_brl"], "rebuilt, PTAX": s["legacy"][n]["ptax"]["multiplier_brl"]} for n in ("BENCH_SPYSIM_buyhold", "V1_NTSX_GDE_67_33")}
    _save(charts.bar(pd.DataFrame(leg).T, title="The legacy simulation: final wealth over the BRL paid in", subtitle="50,000 BRL + 7,500 BRL every 21 sessions, 1986 to 2026", y_title="multiple of the BRL invested", value_format="{:.1f}"), "fig08-legacy.png")


# ---- tables ------------------------------------------------------------------------------------------------

def pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def tables(s: dict) -> str:
    out = []
    par = s["post_parity"]
    c = par["calculator"]
    out.append("## Calculator (post-06, post-01, post-04)\n\n" + markdown_table([
        {"check": "cells within $0.01 of the sheet's recurrence", "value": f"{c['sheet_pass']} of {c['cells']}", "largest gap": f"${c['max_abs_diff_sheet']:.2f}"},
        {"check": "cells within $0.10 of the closed form", "value": f"{c['closed_pass']} of {c['cells']}", "largest gap": f"${c['max_abs_diff_closed_form']:.2f}"},
        {"check": "8.45%: first year A is ahead", "value": str(c["claims"]["at_8_45_a_first_ahead_year"]), "largest gap": ""},
        {"check": "12%: first year A is ahead", "value": str(c["claims"]["at_12_a_first_ahead_year"]), "largest gap": ""},
        {"check": "0 + 1,000 passes 50,000 + 500 in year", "value": str(c["claims"]["zero_plus_1000_first_ahead_year"]), "largest gap": ""}], ["check", "value", "largest gap"]))
    out.append("## Market parity\n\n" + markdown_table([{"image": m["post"], "series": m["series"], "metric": m["metric"], "post value (%)": m["post_value"] * 100, "rebuilt (%)": m["rebuilt"] * 100, "diff (pp)": m["diff"] * 100, "pass": "yes" if m["pass"] else "no"} for m in par["market"]["cells"]],
                                                           ["image", "series", "metric", "post value (%)", "rebuilt (%)", "diff (pp)", "pass"], {"post value (%)": "{:.2f}", "rebuilt (%)": "{:.2f}", "diff (pp)": "{:+.2f}"}))
    out.append("## Break-even return r*\n\n" + markdown_table([{"years": y, "r*": v["r_star"] * 100, "r* over 6.45%": v["ratio"]} for y, v in s["breakeven"].items()], ["years", "r*", "r* over 6.45%"], {"r*": "{:.2f}%", "r* over 6.45%": "{:.2f}x"}))
    for wname in ("LONG", "MODERN"):
        for h in HORIZONS[wname]:
            rows = []
            for x, v in s["savings"][wname][str(h)].items():
                d = v["base"]
                rows.append({"vehicle": x, "windows": d["n_windows"], "B ahead": pct(d["share_b_ahead"]), "A never ahead": pct(d["share_never_ahead"]), "A/B p5": d["ratio_p5"], "A/B median": d["ratio_median"], "A/B p95": d["ratio_p95"],
                             "M p5": d["m_p5"], "M median": d["m_median"], "M p95": d["m_p95"], "TWR gap (pp)": 100 * d["cagr_gap_median"], "IRR gap (pp)": d["irr_gap_median"]})
            out.append(f"## {wname}, {h} years (base)\n\n" + markdown_table(rows, list(rows[0]), {k: "{:.2f}" for k in ("A/B p5", "A/B median", "A/B p95", "M p5", "M median", "M p95", "TWR gap (pp)", "IRR gap (pp)")}))
    rows = []
    for wname in ("LONG", "MODERN"):
        for x in VEHICLES[wname]:
            if x == "SPY":
                continue
            row = {"window": wname, "vehicle": x}
            for variant in VARIANTS:
                row[variant] = pct(s["savings"][wname]["20"][x][variant]["share_b_ahead"])
            rows.append(row)
    out.append("## Robustness: share of 20-year windows in which B is ahead\n\n" + markdown_table(rows, list(rows[0])))
    rows = []
    for wname in ("LONG", "MODERN"):
        for h in HORIZONS[wname]:
            for x in VEHICLES[wname]:
                if x == "SPY":
                    continue
                e = s["eras"][wname][str(h)][x]
                rows.append({"window": wname, "years": h, "vehicle": x, **{k: ("n/a" if v is None else f"{pct(v['share_b_ahead'])} (n {v['n_windows']})") for k, v in e.items()}})
    out.append("## Eras (by start): share of windows in which B is ahead\n\n" + markdown_table(rows, list(rows[0])))
    rows = [{"window": w, "years": h, "C ahead": pct(d["share_c_ahead"]), "C never ahead": pct(d["share_never_ahead"]), "C/D median": d["ratio_median"], "C/D p5": d["ratio_p5"], "C/D p95": d["ratio_p95"], "first year ahead (median)": d["first_ahead_year_median"]}
            for w, hh in s["head_start"].items() for h, d in hh.items()]
    out.append("## Head start: C (0 + 1,000) against D (50,000 + 500), SPY\n\n" + markdown_table(rows, list(rows[0]), {"C/D median": "{:.2f}", "C/D p5": "{:.2f}", "C/D p95": "{:.2f}", "first year ahead (median)": "{:.1f}"}))
    rows = []
    for x, w in s["relative"].items():
        for wname, d in w.items():
            rs, t10, t20 = d["relative_summary"], d["telltale"]["10"], d["telltale"]["20"]
            rows.append({"vehicle": x, "window": wname, "end vs SPY": rs["end"], "excess CAGR": pct(rs["excess_cagr"]), "days above": pct(rs["pct_above"]), "10y P(ahead)": pct(t10["p_gt1"]), "10y median ratio": t10["median"], "20y P(ahead)": pct(t20["p_gt1"]), "20y median ratio": t20["median"]})
    out.append("## Relative to SPY\n\n" + markdown_table(rows, list(rows[0]), {"end vs SPY": "{:.2f}", "10y median ratio": "{:.2f}", "20y median ratio": "{:.2f}"}))
    rows = []
    for n, g in s["gates"].items():
        if not isinstance(g, dict) or "passes" not in g:
            continue
        rows.append({"vehicle": n, "window": f"{g['window'][0]} to {g['window'][1]}", **{k: ("yes" if g["passes"].get(k) else "no") for k in REQUIRED}, "all five": "yes" if g["overall_pass"] else "no"})
    out.append("## Gates (each vehicle's own curve)\n\n" + markdown_table(rows, list(rows[0])))
    rows = []
    for n in ("BENCH_SPYSIM_buyhold", "V1_NTSX_GDE_67_33"):
        d = s["legacy"][n]
        for label, r in (("legacy JSON", d["json"]), ("rebuilt, fixed 5.0", d["fixed_fx"]), ("rebuilt, PTAX", d["ptax"]), ("since 1994-07, fixed 5.0", d["fixed_fx_since_real"]), ("since 1994-07, PTAX", d["ptax_since_real"])):
            rows.append({"line": n, "version": label, "final USD": r["final_usd"], "multiplier BRL": r.get("multiplier_brl"), "IRR": 100 * r.get("irr", r.get("irr_approx"))})
    out.append("## Legacy simulation\n\n" + markdown_table(rows, list(rows[0]), {"final USD": "{:,.0f}", "multiplier BRL": "{:.2f}", "IRR": "{:.2f}%"}))
    return "\n\n".join(out) + "\n"


def main() -> None:
    s, levels, keep, frames = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    cells = s["post_parity"]["calculator"].pop("cells_detail")
    pd.DataFrame(cells).to_csv(RESULTS / "calculator_cells.csv", index=False, float_format="%.2f")
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True, default=float) + "\n")
    (RESULTS / "tables.md").write_text(tables(s))
    figures(s, levels, keep)
    for k, v in s["hypotheses"].items():
        print(k, "PASS" if v["pass"] else "FAIL", {a: b for a, b in v.items() if a != "pass"})


if __name__ == "__main__":
    main()
