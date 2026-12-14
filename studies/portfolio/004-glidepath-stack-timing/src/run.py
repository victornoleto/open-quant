"""Study portfolio/004: when should a return-stacked sleeve enter a 30-year accumulation plan?

`uv run python studies/portfolio/004-glidepath-stack-timing/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, costs and counts come
from meta.yaml, written before the first run. Nothing here writes to the database. Run it inside
`systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0`.
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core import relative  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.validation import power  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402

warnings.filterwarnings("ignore")
META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
GATES = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
TICKERS = {"SPY": "SPYSIM", "IEF": "IEFSIM", "ZROZ": "ZROZSIM", "GLD": "GLDSIM", "CASHX": "CASHX", "VT": "VTSIM", "VXUS": "VXUSSIM", "UPRO": "UPROSIM",
           "KMLM": "KMLMSIM", "DBMF": "DBMFSIM"}
PARITY_END = "2026-05-31"                                    # the legacy's last month (its windows: 318)
EPISODES = {"dotcom_2000-03_2002-09": ("2000-03-01", "2002-09-30"), "gfc_2007-10_2009-03": ("2007-10-01", "2009-03-31"),
            "covid_2019-12_2020-03": ("2019-12-01", "2020-03-31"), "inflation_2021-12_2022-09": ("2021-12-01", "2022-09-30")}
STRESS_SPECS = ("never_stack", "late_yr13", "early_yr1", "partial_yr1", "flat_terminal")
PBO_BOOKS = ("flat_terminal", "flat_terminal_rawMF", "rssb_flat", "accum_rsst15", "flat_terminal_global", "flat_terminal_mfblend", "accum_rsbt15",
             "accum_rsbt15_upro_complete", "rec_terminal")
GATE_BOOKS = {"flat_terminal": "flat_terminal", "partial_mix": "accum_rsst15"}
TOL = {k: v for k, v in META["parity"]["tolerance"].items()}

# The legacy's numbers, for the parity tables only (legacy REPORT.md, results/summary.json and relative_lens_summary.csv).
# multiple p5, median, p95, worst; drawdown median, worst, last-10y median, worst (fractions); share of windows above never_stack
LEGACY_VARIANTS = {
    "never_stack": (1.88, 2.47, 3.22, 1.3, -0.492, -0.516, -0.466, -0.516, 0.000),
    "late_yr13": (1.91, 2.57, 3.89, 1.76, -0.373, -0.463, -0.277, -0.367, 0.635),
    "mid_yr7": (1.93, 2.68, 3.98, 1.77, -0.346, -0.386, -0.259, -0.342, 0.651),
    "early_yr1": (2.0, 3.02, 4.15, 1.81, -0.269, -0.278, -0.174, -0.278, 0.714),
    "flat_terminal": (2.09, 3.11, 4.18, 1.9, -0.258, -0.278, -0.175, -0.278, 0.758),
    "rssb_flat": (1.93, 2.39, 2.92, 1.8, -0.266, -0.277, -0.266, -0.277, 0.462),
    "flat_terminal_rawMF": (2.09, 3.19, 4.93, 1.9, -0.258, -0.279, -0.175, -0.279, 0.758),
    "early_yr1_decayMF": (1.72, 2.55, 3.51, 1.55, -0.279, -0.291, -0.182, -0.291, 0.616),
    "late_yr13_decayMF": (1.75, 2.35, 3.56, 1.62, -0.378, -0.463, -0.290, -0.373, 0.535),
}
VARIANT_METRICS = ("p5", "median", "p95", "worst", "median_mdd", "worst_mdd", "median_mdd10", "worst_mdd10", "p_beats_never_stack")
# windows, share early wins, median gap, p5 gap, median last-10y drawdown gap (points; None where the legacy has none)
LEGACY_H2H = {"base": (318, 0.981, 0.39, 0.07, 2.5), "from_1988": (102, 0.941, 0.30, -0.00, -0.0)}
LEGACY_H2H_DECAY = {"base": (318, 0.811, 0.13, -0.06, None), "from_1988": (102, 0.745, 0.12, -0.11, None)}
LEGACY_A = {"gold": {"1971+": 4.18, "1975+": 1.90, "1980+": 0.62, "2000+": 8.88},
            "corr": {"mean_1970_1999": 0.334, "mean_2000_2020": -0.311, "mean_2022_now": 0.426, "last": 0.408, "share_positive_since_2022": 0.868},
            "crisis": {"dotcom_2000-03_2002-09": (-38.3, 40.4, 28.7), "gfc_2007-10_2009-03": (-45.9, 22.3, 27.4), "covid_2019-12_2020-03": (-17.1, 9.5, 3.7),
                       "inflation_2021-12_2022-09": (-20.3, -16.1, 35.8)},
            "carry": (2.96, 7.69)}
LEGACY_LENS = {   # (window, years, book): hit rate, geometric terminal, longest run below SPY in months
    ("1970+", 10, "accum_rsbt15"): (0.7043, 1.0196, 120), ("1970+", 30, "accum_rsbt15"): (0.9245, 1.1339, 191),
    ("1970+", 10, "accum_rsbt15_upro_complete"): (0.7527, 1.0557, 120), ("1970+", 30, "accum_rsbt15_upro_complete"): (1.0, 1.2499, 146),
    ("1970+", 10, "accum_rsst15"): (0.8907, 1.061, 80), ("1970+", 30, "accum_rsst15"): (1.0, 1.2466, 60),
    ("1970+", 10, "rec_terminal"): (0.6971, 1.0388, 120), ("1970+", 30, "rec_terminal"): (0.8616, 1.335, 191),
    ("2000+", 10, "accum_rsbt15"): (0.4747, 0.9685, 120), ("2000+", 20, "accum_rsbt15"): (0.1795, 0.9424, 93),
    ("2000+", 10, "accum_rsbt15_upro_complete"): (0.6667, 1.0261, 120), ("2000+", 20, "accum_rsbt15_upro_complete"): (0.7949, 1.0461, 54),
    ("2000+", 10, "accum_rsst15"): (0.6919, 1.0263, 80), ("2000+", 20, "accum_rsst15"): (1.0, 1.0557, 50),
    ("2000+", 10, "rec_terminal"): (0.4293, 0.8859, 120), ("2000+", 20, "rec_terminal"): (0.141, 0.7975, 111),
}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def plain(x):
    """JSON-safe copy: numpy scalars to python, NaN to null, dates to text."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return plain(x.tolist())
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, (pd.Timestamp,)):
        return x.strftime("%Y-%m-%d")
    return x


# ---------------------------------------------------------------- the data
def load() -> dict:
    px = load_prices(list(TICKERS.values())).rename(columns={v: k for k, v in TICKERS.items()})
    last = {k: px[k].dropna().index.max() for k in TICKERS}
    end = C.last_complete_month(pd.DatetimeIndex([min(last.values())]))
    cal = px["SPY"].dropna().index
    cal = cal[cal >= "1969-12-31"]
    ret = px.reindex(cal).pct_change()
    mom, rf = store.read("factor", "MOM"), store.read("factor", "RF")
    daily = ret.loc["1970-01-02":].copy()
    daily["MF_RAW"] = C.kmlm_spliced(mom, rf, ret["KMLM"], daily.index)
    cpi = store.read("indicator", "CPIAUCSL")
    cpi.index = pd.to_datetime(cpi.index) + pd.offsets.MonthEnd(0)
    full = cpi.reindex(pd.date_range(cpi.index[0], cpi.index[-1], freq="ME"))
    gaps = full.index[full.isna()]              # a month the statistics office did not publish (the 2025 shutdown): one missing month is interpolated, more is an error
    cpi = full.interpolate(limit=1, limit_area="inside")
    carry = store.read("factor", "AQR_All_Macro_Carry")
    comp, comp_d1 = C.components(daily).loc[:end], C.components(daily, d1=True).loc[:end]
    return {"comp": comp, "comp_d1": comp_d1, "cpi": cpi, "carry": carry, "end": end, "last": last, "cpi_interpolated": list(gaps)}


# ---------------------------------------------------------------- the pieces
def blocks(df: pd.DataFrame, a: str, b: str) -> dict:
    return {cut: C.head_to_head(sub, a, b) for cut, sub in C.cuts(df).items()}


def h2h_all(df: pd.DataFrame) -> dict:
    return {"early_late": blocks(df, "early_yr1", "late_yr13"), "early_late_decay": blocks(df, "early_yr1_decayMF", "late_yr13_decayMF"),
            "partial_late": blocks(df, "partial_yr1", "late_yr13"), "partial_late_decay": blocks(df, "partial_yr1_decayMF", "late_yr13_decayMF"),
            "early_late_global": blocks(df, "early_yr1_global", "late_yr13_global"), "partial_late_global": blocks(df, "partial_yr1_global", "late_yr13_global"),
            "early_late_mfblend": blocks(df, "early_yr1_mfblend", "late_yr13_mfblend"),
            "partial_late_mfblend": blocks(df, "partial_yr1_mfblend", "late_yr13_mfblend"),
            "early_partial": blocks(df, "early_yr1", "partial_yr1"), "flat_never": blocks(df, "flat_terminal", "never_stack")}


def lens_block(mat: pd.DataFrame) -> dict:
    books = META["relative_lens"]["books"]
    out = {}
    for label, years in META["relative_lens"]["windows"].items():
        m = mat if label == "1970+" else mat.loc[label.rstrip("+") + "-01-31":]
        arrs = {n: C.book_returns(m, mix).to_numpy() for n, mix in books.items()}
        out[label] = {str(h): C.lens_table(arrs, m["SPY"].to_numpy(), h) for h in years}
    return out


def part_a(comp: pd.DataFrame, carry: pd.Series) -> dict:
    gold = {lab: C.excess_a_year(comp["GLD"], comp["CASHX"], start) for lab, start in
            {"1971+": "1971-08-31", "1975+": "1975-01-31", "1980+": "1980-01-31", "2000+": "2000-01-31"}.items()}
    return {"gold_excess_pct_a_year": gold, "corr36": C.corr36(comp["SPY"], comp["IEF"]),
            "crisis": C.crisis(comp["SPY"], comp["IEF"], comp["MF_BLEND_RAW"], EPISODES),
            "carry": C.carry_stats(carry, comp.index[comp.index >= "2000-01-31"])}


def excess_returns(mat: pd.DataFrame, mix: dict, cost: float) -> pd.Series:
    return C.book_returns(mat, mix, cost=cost) - mat["SPY"]


def to_curve(r: pd.Series) -> pd.Series:
    eq = (1 + r).cumprod()
    return pd.concat([pd.Series([1.0], index=[eq.index[0] - pd.offsets.MonthEnd(1)]), eq])


def gates_block(d: dict, mat: pd.DataFrame) -> dict:
    comp, books = d["comp"], C.fixed_mixes()
    cfg = {k: v for k, v in META["validation"].items() if k in GATES}
    pbo_matrix = np.column_stack([excess_returns(mat, books[n], C.COST).to_numpy() for n in PBO_BOOKS])
    out = {"pbo_columns": list(PBO_BOOKS)}
    for name, book in GATE_BOOKS.items():
        curve = to_curve(excess_returns(mat, books[book], C.COST))

        def rerun(m: float, b=book) -> pd.Series:
            return to_curve(excess_returns(C.matrix(comp, spread=C.SPREAD * m), books[b], C.COST * m))

        g = run_gates(curve, config=cfg, rerun=rerun, pbo_returns=pbo_matrix, seed=SEED)
        req = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
        out[name] = {"book": book, "passes": g["passes"], "required": req, "required_passed": int(sum(req.values())), "overall_pass": bool(g["overall_pass"]),
                     "detail": g["gates"]}
    return out


def relative_block(mat: pd.DataFrame) -> dict:
    books = C.fixed_mixes()
    spy = (1 + mat["SPY"]).cumprod()
    out = {}
    for name in ("flat_terminal", "accum_rsst15", "accum_rsbt15", "accum_rsbt15_upro_complete"):
        level = (1 + C.book_returns(mat, books[name])).cumprod()
        out[name] = relative.relative_summary(relative.relative_equity(level, spy), warmup=12)
    return out


def terminal_ratio_by_start(port: np.ndarray, bench: np.ndarray, years: int) -> np.ndarray:
    n = years * 12
    lp, lb = np.r_[0, np.cumsum(np.log1p(port))], np.r_[0, np.cumsum(np.log1p(bench))]
    return np.exp((lp[n:] - lp[:-n]) - (lb[n:] - lb[:-n]))


# ---------------------------------------------------------------- the parity
def cell(table: str, row: str, metric: str, legacy: float, rebuilt: float, tol: float) -> dict:
    return {"table": table, "row": row, "metric": metric, "legacy": legacy, "rebuilt": rebuilt, "diff": rebuilt - legacy, "tolerance": tol,
            "within": bool(abs(rebuilt - legacy) <= tol + 1e-9)}


def parity(d: dict) -> dict:
    """The legacy's arithmetic (nominal unit, no turnover cost) on the legacy's last month, cell by cell against its numbers."""
    comp = d["comp"].loc[:PARITY_END]
    mat = C.matrix(comp)
    specs = C.variants()
    df = C.rolling(mat, d["cpi"], {n: specs[n] for n in LEGACY_VARIANTS}, real=False, cost=0.0)
    cells = []
    summ = C.summarize_variants(df, list(LEGACY_VARIANTS))
    for name, vals in LEGACY_VARIANTS.items():
        for metric, old in zip(VARIANT_METRICS, vals):
            tol = TOL["multiple"] if metric in ("p5", "median", "p95", "worst") else (TOL["drawdown_pp"] / 100 if "mdd" in metric else TOL["share_of_windows_pp"] / 100)
            cells.append(cell("variants", name, metric, old, summ[name][metric], tol))
    for table, legacy, a, b in (("h2h_early_late", LEGACY_H2H, "early_yr1", "late_yr13"), ("h2h_early_late_decay", LEGACY_H2H_DECAY, "early_yr1_decayMF", "late_yr13_decayMF")):
        cut = C.cuts(df)
        for key, (n, p, med, p5, mdd) in legacy.items():
            h = C.head_to_head(cut[key], a, b)
            cells.append(cell(table, key, "windows", n, h["windows"], 0))
            cells.append(cell(table, key, "p_a_wins", p, h["p_a_wins"], TOL["share_of_windows_pp"] / 100))
            cells.append(cell(table, key, "median_gap", med, h["median_gap"], TOL["multiple"]))
            cells.append(cell(table, key, "p5_gap", p5, h["p5_gap"], TOL["multiple"]))
            if mdd is not None:
                cells.append(cell(table, key, "median_mdd10_gap_pp", mdd, h["median_mdd10_gap_pp"], TOL["drawdown_pp"]))
    a = part_a(comp, d["carry"])
    for lab, old in LEGACY_A["gold"].items():
        cells.append(cell("part_a_gold", lab, "excess_pct_a_year", old, a["gold_excess_pct_a_year"][lab], TOL["gold_excess_pp_a_year"]))
    for k, old in LEGACY_A["corr"].items():
        cells.append(cell("part_a_corr", k, k, old, a["corr36"][k], TOL["share_of_windows_pp"] / 100 if k.startswith("share") else TOL["correlation"]))
    for ep, old in LEGACY_A["crisis"].items():
        for k, v in zip(("spy", "ief", "mf"), old):
            cells.append(cell("part_a_crisis", ep, k, v, a["crisis"][ep][k], TOL["crisis_pp"]))
    cells.append(cell("part_a_carry", "2000-01 to series end", "ann_return_pct", LEGACY_A["carry"][0], a["carry"]["ann_return"] * 100, TOL["gold_excess_pp_a_year"]))
    cells.append(cell("part_a_carry", "2000-01 to series end", "ann_vol_pct", LEGACY_A["carry"][1], a["carry"]["ann_vol"] * 100, TOL["gold_excess_pp_a_year"]))
    lens = lens_block(mat)
    for (win, yrs, book), (hit, geo, months) in LEGACY_LENS.items():
        got = lens[win][str(yrs)][book]
        cells.append(cell("lens", f"{win} {yrs}y {book}", "hit_rate", hit, got["hit_rate"], TOL["lens_hit_pp"] / 100))
        cells.append(cell("lens", f"{win} {yrs}y {book}", "geo_terminal", geo, got["geo_terminal"], TOL["lens_terminal"]))
        cells.append(cell("lens", f"{win} {yrs}y {book}", "worst_under_months", months, got["worst_under_months"], TOL["lens_months"]))
    return {"window_end": PARITY_END, "windows": int(len(df)), "cells": cells, "within": int(sum(c["within"] for c in cells)), "total": len(cells), "tolerance": TOL,
            "outside": [c for c in cells if not c["within"]]}


# ---------------------------------------------------------------- the figures
def mark_low_fidelity(fig, x1: str = "1988-01-01", x0: str | None = None):
    fig.add_vrect(x0=x0, x1=x1, fillcolor="grey", opacity=0.15, layer="below", line_width=0, annotation_text="low fidelity: pre-1988 momentum splice",
                  annotation_position="top left")
    return fig


def figures(d: dict, mat: pd.DataFrame, df: pd.DataFrame, summ_all: dict, summ_88: dict, specs: dict, h2h_cuts: dict) -> list[str]:
    out = []
    timing = ["never_stack", "late_yr13", "mid_yr7", "early_yr1", "partial_yr1", "flat_terminal", "rssb_flat"]
    rows = {}
    for tag, summ in (("all starts, low fidelity before 1988", summ_all), ("starts from 1988", summ_88)):
        for v in timing:
            rows[f"{v} | {tag}"] = {"p5": summ[v]["p5"], "median": summ[v]["median"], "p95": summ[v]["p95"]}
    f1 = charts.dot(pd.DataFrame(rows).T, title="Terminal multiple of 30 years of real contributions, by entry rule",
                    subtitle="5th, median and 95th percentile over the windows; the first seven rows include starts before 1988 (low fidelity)",
                    x_title="Terminal multiple (real wealth / real contributions)")
    out.append(str(charts.save(f1, ASSETS / "fig01-terminal-multiples.png")))
    gap = pd.DataFrame({"early_yr1 minus late_yr13": df["early_yr1__mult"] - df["late_yr13__mult"], "partial_yr1 minus late_yr13": df["partial_yr1__mult"] - df["late_yr13__mult"]})
    gap.index = df["start"]
    f2 = charts.line(gap, title="Gain from entering early, by the month the 30 years start", subtitle="Terminal multiple, entry at month 1 (or the partial entry) minus entry at year 13; the shaded region is low fidelity",
                     y_title="Gap of the terminal multiple", x_title="Start of the 30-year window", dashes=True)
    mark_low_fidelity(f2, x0=str(df["start"].iloc[0].date()))
    f2.add_hline(y=0, line_width=1, line_color="black")
    out.append(str(charts.save(f2, ASSETS / "fig02-gap-by-start.png")))
    share = {}
    for v in ("late_yr13", "partial_yr1", "early_yr1"):
        w, keys = specs[v]
        share[v] = pd.Series(w[:, [i for i, k in enumerate(keys) if k.startswith(("RSST", "RSBT"))]].sum(axis=1), index=np.arange(1, 361) / 12)
    f3 = charts.line(pd.DataFrame(share), title="Share of the book in the stack funds, by year of the plan", subtitle="Weight on RSST plus RSBT in each month of the 30 years; the terminal mix holds 43%",
                     y_title="Weight", x_title="Year of the plan", percent=True, dashes=True)
    out.append(str(charts.save(f3, ASSETS / "fig03-stack-weight.png")))
    books = C.fixed_mixes()
    spy = mat["SPY"].to_numpy()
    ratio = {n: pd.Series(terminal_ratio_by_start(C.book_returns(mat, books[n]).to_numpy(), spy, 30), index=mat.index[:len(mat) - 359])
             for n in ("accum_rsst15", "accum_rsbt15")}
    f4 = charts.line(pd.DataFrame(ratio).rename(columns={"accum_rsst15": "RSST 15 / SPY 85", "accum_rsbt15": "RSBT 15 / SPY 85"}), title="A 15% dose against SPY over 30 years, by start",
                     subtitle="Wealth of the fixed book over wealth of SPY at the end of the window, no contributions; above 1 the book is ahead; the shaded region is low fidelity",
                     y_title="Terminal ratio to SPY", x_title="Start of the 30-year window", dashes=True)
    mark_low_fidelity(f4, x0=str(mat.index[0].date()))
    f4.add_hline(y=1, line_width=1, line_color="black")
    out.append(str(charts.save(f4, ASSETS / "fig04-lens-30y.png")))
    corr = d["comp"]["SPY"].rolling(36).corr(d["comp"]["IEF"]).dropna().to_frame("36-month correlation, SPY and IEF")
    f5 = charts.line(corr, title="Stock-bond correlation, 36 months", subtitle="Monthly returns of SPYSIM and IEFSIM; the line at zero separates the regime of bonds that hedge from the one that does not",
                     y_title="Correlation", x_title="Month")
    f5.add_hline(y=0, line_width=1, line_color="black")
    out.append(str(charts.save(f5, ASSETS / "fig05-stock-bond-correlation.png")))
    a = part_a(d["comp"], d["carry"])["crisis"]
    cr = pd.DataFrame({"equity (SPY)": {k: v["spy"] / 100 for k, v in a.items()}, "bonds (IEF)": {k: v["ief"] / 100 for k, v in a.items()},
                       "managed futures (0.7 DBMF + 0.3 KMLM)": {k: v["mf"] / 100 for k, v in a.items()}})
    f6 = charts.bar(cr, title="Four drawdown episodes, return of each sleeve", subtitle="Total return over the episode's months; the managed-futures sleeve is the fund's blend, not an index",
                    orientation="h", value_format="{:+.0%}")
    out.append(str(charts.save(f6, ASSETS / "fig06-episodes.png")))
    return out


# ---------------------------------------------------------------- the run
def run() -> dict:
    t0 = time.time()
    d = load()
    comp, comp_d1, cpi = d["comp"], d["comp_d1"], d["cpi"]
    mat, mat_d1 = C.matrix(comp), C.matrix(comp_d1)
    if mat.isna().any().any():
        raise ValueError(f"the matrix has empty cells: {mat.columns[mat.isna().any().to_numpy()].tolist()}")
    specs = C.variants()
    t0 = tick(f"data loaded: {mat.index[0]:%Y-%m} to {mat.index[-1]:%Y-%m}, {len(mat)} months", t0)
    df = C.rolling(mat, cpi, specs, real=True, cost=C.COST)
    names = list(C.SPECS)
    t0 = tick(f"rebuilt windows: {len(df)}", t0)
    cuts = C.cuts(df)
    summ_all, summ_88 = C.summarize_variants(df, names), C.summarize_variants(cuts["from_1988"], names)
    h2h = h2h_all(df)
    stress = {}
    sub = {n: specs[n] for n in STRESS_SPECS}
    for m in META["costs"]["stress"]:
        stress[f"x{m}"] = h2h_stress(C.rolling(C.matrix(comp, spread=C.SPREAD * m), cpi, sub, real=True, cost=C.COST * m))
    stress["d1"] = h2h_stress(C.rolling(mat_d1, cpi, sub, real=True, cost=C.COST))
    t0 = tick("stress and D+1", t0)
    gap = df["early_yr1__mult"] - df["late_yr13__mult"]
    sign = {"n_early_loses": int((gap <= 0).sum()), "first_start_early_loses": df.loc[gap <= 0, "start"].min(), "last_start_early_wins": df.loc[gap > 0, "start"].max(),
            "median_gap_by_start_year": {str(y): float(g.median()) for y, g in gap.groupby(df["start"].dt.year // 5 * 5)}}
    pair = {n: specs[n] for n in ("early_yr1", "late_yr13")}
    mat_p = mat.loc[:PARITY_END]
    bridge = {label: {k: v for k, v in blocks(C.rolling(m, cpi, pair, real=real, cost=cost), "early_yr1", "late_yr13").items() if k in ("base", "from_1988")}
              for label, (m, real, cost) in {"legacy arithmetic to 2026-05": (mat_p, False, 0.0), "real contribution": (mat_p, True, 0.0),
                                             "turnover cost 5 bps": (mat_p, True, C.COST), "windows to 2026-10": (mat, True, C.COST)}.items()}
    s = {"params": {"window_months": C.HORIZON, "spread_a_year": C.SPREAD * 12, "turnover_cost_per_side": C.COST, "decay_a_year": C.DECAY * 12,
                    "matrix_first_month": mat.index[0], "matrix_last_month": mat.index[-1], "matrix_months": len(mat),
                    "series_last_dates": d["last"], "cpi_interpolated_months": d["cpi_interpolated"], "seed": SEED},
         "windows": {"n": len(df), "first_start": df["start"].iloc[0], "last_start": df["start"].iloc[-1], "last_end": df["end"].iloc[-1],
                     "n_low_fidelity": int(df["low_fidelity"].sum()), "n_from_1988": int(len(cuts["from_1988"])),
                     "by_cut": {k: int(len(v)) for k, v in cuts.items()}},
         "parity": parity(d), "bridge": bridge, "early_late_sign": sign, "variants": summ_all, "variants_from_1988": summ_88, "h2h": h2h, "stress": stress,
         "lens": lens_block(mat), "relative": relative_block(mat), "part_a": part_a(comp, d["carry"])}
    t0 = tick("parity, lens, part A", t0)
    s["gates"] = gates_block(d, mat)
    t0 = tick("gates", t0)
    s["power"] = power.p_pass(years=len(mat) / 12, sharpe=META["power"]["expected_sharpe"], trials=META["n_trials"])
    verdicts = C.verdicts(s)
    s["hypotheses"] = verdicts
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(plain(s), indent=1, sort_keys=False) + "\n")
    out = df.copy()
    out["start"], out["end"] = out["start"].dt.strftime("%Y-%m"), out["end"].dt.strftime("%Y-%m")
    out.round(6).to_csv(RESULTS / "windows.csv", index=False)
    figs = figures(d, mat, df, summ_all, summ_88, specs, h2h)
    tick(f"{len(figs)} figures", t0)
    return s


def h2h_stress(df: pd.DataFrame) -> dict:
    return {"early_late": blocks(df, "early_yr1", "late_yr13"), "partial_late": blocks(df, "partial_yr1", "late_yr13"), "flat_never": blocks(df, "flat_terminal", "never_stack")}


if __name__ == "__main__":
    S = run()
    for h, v in S["hypotheses"].items():
        print(h, "PASS" if v["pass"] else "FAIL", json.dumps(plain(v["value"])))
    print("parity", S["parity"]["within"], "of", S["parity"]["total"])
