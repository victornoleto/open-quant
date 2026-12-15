"""Study portfolio/005: the final portfolio back to 1968, with a managed-futures proxy for 1968-87.

`uv run python studies/portfolio/005-final-portfolio-1968-mf-proxy/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, costs and counts come from meta.yaml,
written before the first run. Nothing here writes to the database. Run it inside `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0`.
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
BOOT = META["bootstrap"]
GATES = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
TICKERS = META["datasets"]["tickers"]
WB = ["WB_MAIZE", "WB_SOYBEANS", "WB_SOYBEAN_MEAL", "WB_SOYBEAN_OIL", "WB_WHEAT_US_HRW", "WB_CRUDE_OIL_AVG", "WB_NATURAL_GAS_US", "WB_BEEF", "WB_GOLD", "WB_COPPER", "WB_SILVER",
      "WB_COFFEE_ARABICA", "WB_COTTON_A", "WB_SUGAR_WORLD"]
DEX = ["DEXUSAL", "DEXUSUK", "DEXUSEU", "DEXCAUS", "DEXJPUS", "DEXSZUS", "DEXDNUS"]
BONDS = ["SHYSIM", "IEFSIM", "TLTSIM"]
START, SPLIT, PARITY_END = "1968-04-02", "1987-12-31", META["periods"]["parity"]["end"]
B_START = "1988-01-04"
ASSET_COLS = ("SPYSIM", "GLDSIM", "GDESIM", "UPROSIM", "IEFSIM")
LONG_CRASHES = {"1990": ("1990-07-16", "1990-10-11"), "1998": ("1998-07-17", "1998-10-08"), "2000-02": ("1999-12-31", "2002-12-31"), "2008": ("2007-10-01", "2009-03-31"),
                "Covid": ("2020-02-19", "2020-03-23"), "2022": ("2021-12-31", "2022-12-31")}
TOL = META["parity"]["tolerance"]
CASES = ("PORT_C1", "PORT_C2", "PORT_C3", "NO_MF", "SPY", "6040")

# The legacy's numbers, for the parity tables only (legacy proxies.json, long_run.json, post_numbers.json; rounded to 5 decimals).
LEGACY = {'corr_O': {'GFP_MA': 0.5282, 'GFP_XEQ': 0.5572, 'MLM_REP': 0.4352},
 'corr_8804': {'GFP_MA': 0.4367, 'GFP_XEQ': 0.4826, 'MLM_REP': 0.3855},
 'kmlm_O': [0.07423, 0.17358],
 'calib_P': {'C1': [0.23545, 0.21157], 'C2': [0.07423, 0.21157], 'C3': [-0.0, 0.21157], 'raw': [0.12088, 0.08469]},
 'stats': {'T': {'PORT_C1': {'cagr': 0.18655, 'cagr_x_cash': 0.13457, 'mdd': -0.41586, 'sharpe': 0.7343},
                 'PORT_C2': {'cagr': 0.15946, 'cagr_x_cash': 0.10867, 'mdd': -0.41586, 'sharpe': 0.6173},
                 'PORT_C3': {'cagr': 0.14723, 'cagr_x_cash': 0.09698, 'mdd': -0.41586, 'sharpe': 0.56328},
                 'NO_MF': {'cagr': 0.12944, 'cagr_x_cash': 0.07996, 'mdd': -0.45294, 'sharpe': 0.50408},
                 'SPY': {'cagr': 0.1084, 'cagr_x_cash': 0.05984, 'mdd': -0.55141, 'sharpe': 0.45572},
                 '6040': {'cagr': 0.08631, 'cagr_x_cash': 0.03872, 'mdd': -0.33784, 'sharpe': 0.42982}},
           'A': {'PORT_C1': {'cagr': 0.23243, 'cagr_x_cash': 0.14409, 'mdd': -0.39673, 'sharpe': 0.68857},
                 'PORT_C2': {'cagr': 0.15025, 'cagr_x_cash': 0.0678, 'mdd': -0.40353, 'sharpe': 0.38829},
                 'PORT_C3': {'cagr': 0.11418, 'cagr_x_cash': 0.03432, 'mdd': -0.41232, 'sharpe': 0.24969},
                 'NO_MF': {'cagr': 0.12214, 'cagr_x_cash': 0.04171, 'mdd': -0.43804, 'sharpe': 0.28647},
                 'SPY': {'cagr': 0.09496, 'cagr_x_cash': 0.01648, 'mdd': -0.4486, 'sharpe': 0.16663},
                 '6040': {'cagr': 0.08755, 'cagr_x_cash': 0.0096, 'mdd': -0.29334, 'sharpe': 0.12924}},
           'B': {'PORT_C1': {'cagr': 0.16453, 'cagr_x_cash': 0.13042, 'mdd': -0.41584, 'sharpe': 0.78368},
                 'PORT_C2': {'cagr': 0.16453, 'cagr_x_cash': 0.13042, 'mdd': -0.41584, 'sharpe': 0.78368},
                 'PORT_C3': {'cagr': 0.16453, 'cagr_x_cash': 0.13042, 'mdd': -0.41584, 'sharpe': 0.78368},
                 'NO_MF': {'cagr': 0.13334, 'cagr_x_cash': 0.10014, 'mdd': -0.45281, 'sharpe': 0.6454},
                 'SPY': {'cagr': 0.11431, 'cagr_x_cash': 0.08168, 'mdd': -0.55141, 'sharpe': 0.61711},
                 '6040': {'cagr': 0.08604, 'cagr_x_cash': 0.05423, 'mdd': -0.33754, 'sharpe': 0.62261}}},
 'fall_A': {'PORT_C1': {'1969-70': -0.28801, '1973-74': -0.26846, '1980-82': -0.31705, '1987': -0.39673},
            'PORT_C2': {'1969-70': -0.33625, '1973-74': -0.31472, '1980-82': -0.38462, '1987': -0.40353},
            'PORT_C3': {'1969-70': -0.35762, '1973-74': -0.34009, '1980-82': -0.41232, '1987': -0.40665},
            'NO_MF': {'1969-70': -0.35089, '1973-74': -0.31111, '1980-82': -0.43804, '1987': -0.4061},
            'SPY': {'1969-70': -0.3266, '1973-74': -0.4486, '1980-82': -0.19689, '1987': -0.32886},
            '6040': {'1969-70': -0.22487, '1973-74': -0.29334, '1980-82': -0.12222, '1987': -0.22302}},
 'fall_A_assets': {'SPYSIM': {'1969-70': -0.3266, '1973-74': -0.4486, '1980-82': -0.19689, '1987': -0.32886},
                   'GLDSIM': {'1969-70': -0.20716, '1973-74': -0.29134, '1980-82': -0.54486, '1987': -0.04875},
                   'GDESIM': {'1969-70': -0.44084, '1973-74': -0.4175, '1980-82': -0.64353, '1987': -0.26992},
                   'UPROSIM': {'1969-70': -0.78488, '1973-74': -0.9058, '1980-82': -0.75041, '1987': -0.80386},
                   'IEFSIM': {'1969-70': -0.07358, '1973-74': -0.05365, '1980-82': -0.08683, '1987': -0.07536},
                   'STACK_C2': {'1969-70': -0.3294, '1973-74': -0.47494, '1980-82': -0.19941, '1987': -0.32191}},
 'window_A': {'PORT_C1': {'1969-70': -0.13979, '1973-74': 0.32621, '1980-82': 0.03017, '1987': -0.28804},
              'PORT_C2': {'1969-70': -0.23381, '1973-74': 0.15886, '1980-82': -0.0878, '1987': -0.30878},
              'PORT_C3': {'1969-70': -0.27405, '1973-74': 0.0892, '1980-82': -0.13586, '1987': -0.3181},
              'NO_MF': {'1969-70': -0.27153, '1973-74': -0.11434, '1980-82': -0.19019, '1987': -0.30791},
              'SPY': {'1969-70': -0.25302, '1973-74': -0.37301, '1980-82': 0.03722, '1987': -0.21398},
              '6040': {'1969-70': -0.16727, '1973-74': -0.21726, '1980-82': 0.1088, '1987': -0.12915},
              'SPYSIM': {'1969-70': -0.25302, '1973-74': -0.37301, '1980-82': 0.03722, '1987': -0.21398},
              'GLDSIM': {'1969-70': -0.09418, '1973-74': 1.87365, '1980-82': -0.34579, '1987': 0.0467},
              'GDESIM': {'1969-70': -0.3537, '1973-74': 0.53697, '1980-82': -0.43531, '1987': -0.15951},
              'UPROSIM': {'1969-70': -0.71984, '1973-74': -0.87579, '1980-82': -0.49161, '1987': -0.69904},
              'IEFSIM': {'1969-70': -0.02687, '1973-74': 0.07602, '1980-82': 0.25126, '1987': 0.02849},
              'STACK_C2': {'1969-70': -0.19313, '1973-74': 0.14336, '1980-82': 0.35966, '1987': -0.21477}},
 'slice_on': {'1969-70': 0.3528, '1973-74': 0.16238, '1980-82': 0.48156, '1987': 0.5},
 'boot': {'C1': {'SPY': [12.551, 1.0], '6040': [13.318, 0.9998], 'NO_MF': [9.825, 1.0]},
          'C2': {'SPY': [5.048, 0.887], '6040': [5.763, 0.9102], 'NO_MF': [2.504, 0.8286]},
          'C3': {'SPY': [1.755, 0.646], '6040': [2.448, 0.709], 'NO_MF': [-0.709, 0.3672]}},
 'robust_A': {'GFP_MA_C1': [0.2364, -0.44833, 0.69316],
              'GFP_MA_C2': [0.14955, -0.46104, 0.38386],
              'GFP_MA_C3': [0.11347, -0.46653, 0.24847],
              'GFP_XEQ_C1': [0.23243, -0.39673, 0.68857],
              'GFP_XEQ_C2': [0.15025, -0.40353, 0.38829],
              'GFP_XEQ_C3': [0.11418, -0.41232, 0.24969],
              'MLM_REP_C1': [0.24917, -0.40883, 0.73001],
              'MLM_REP_C2': [0.14962, -0.41693, 0.38373],
              'MLM_REP_C3': [0.11352, -0.42101, 0.25138]},
 'growth_T': {'PORT_C1': 221506857, 'PORT_C2': 57369930, 'PORT_C3': 30851301, 'NO_MF': 12362932, 'SPY': 4115863, '6040': 1268020},
 'growth_A': {'PORT_C1': 631254, 'PORT_C2': 161427, 'PORT_C3': 86012, 'NO_MF': 99055, 'SPY': 59973, '6040': 53354},
 'rolling10_T': {'PORT_C1': [0.02796, 0.17131, '2009-02'],
                 'PORT_C2': [0.02798, 0.15209, '2009-02'],
                 'PORT_C3': [0.02799, 0.14394, '2009-02'],
                 'NO_MF': [0.01164, 0.12788, '2009-02'],
                 'SPY': [-0.03359, 0.12586, '2009-02'],
                 '6040': [0.00142, 0.08654, '2009-02']},
 'years_beating': [13, 38, 59],
 'crashes_T': {'PORT_C2': {'1969-70': -0.33625,
                           '1973-74': -0.31472,
                           '1980-82': -0.38462,
                           '1987': -0.40353,
                           '1990': -0.15332,
                           '1998': -0.21473,
                           '2000-02': -0.36291,
                           '2008': -0.41586,
                           'Covid': -0.35661,
                           '2022': -0.22657},
               'NO_MF': {'1969-70': -0.35089,
                         '1973-74': -0.31111,
                         '1980-82': -0.43804,
                         '1987': -0.4061,
                         '1990': -0.19179,
                         '1998': -0.27295,
                         '2000-02': -0.41486,
                         '2008': -0.45294,
                         'Covid': -0.33097,
                         '2022': -0.32394},
               'SPY': {'1969-70': -0.3266,
                       '1973-74': -0.4486,
                       '1980-82': -0.19689,
                       '1987': -0.32886,
                       '1990': -0.19183,
                       '1998': -0.19021,
                       '2000-02': -0.47377,
                       '2008': -0.55141,
                       'Covid': -0.33694,
                       '2022': -0.24442},
               '6040': {'1969-70': -0.22487,
                        '1973-74': -0.29334,
                        '1980-82': -0.12222,
                        '1987': -0.22302,
                        '1990': -0.11992,
                        '1998': -0.10203,
                        '2000-02': -0.25431,
                        '2008': -0.33784,
                        'Covid': -0.18875,
                        '2022': -0.21606}},
 'bridge_2000_2026': {'PORT_C2': 0.14645, 'SPY': 0.08342}}

# A one-off check made while writing this study (not part of its reproduction): the legacy code, run on its own current series cache, for the central portfolio from 1968-04-02 to
# 2026-09-30. It reproduces this study's engine (daily returns equal to 1e-8) and not the legacy's published numbers, so the cells that differ come from the series vintage of 2026-11-01.
LEGACY_RERUN = {"cagr": 0.16099, "mdd": -0.40353, "crash_2008": -0.39340, "published_mdd": -0.41586, "published_crash_2008": -0.41586}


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
    if isinstance(x, pd.Timestamp):
        return x.strftime("%Y-%m-%d")
    return x


# ---------------------------------------------------------------- the data
def load() -> dict:
    px = load_prices(TICKERS)
    dates = {t: [px[t].dropna().index.min(), px[t].dropna().index.max(), int(px[t].notna().sum())] for t in TICKERS}
    end = min(v[1] for v in dates.values())
    daily = px.loc["1968-04-01":end].copy()
    daily = daily.loc[px["SPYSIM"].loc["1968-04-01":end].dropna().index]
    for col in ("SPYSIM", "CASHX", "IEFSIM", "GDESIM", "UPROSIM", "GLDSIM"):
        if daily[col].isna().any():
            raise ValueError(f"{col} has empty sessions on the SPYSIM calendar of the portfolio: {daily.index[daily[col].isna()][:3].tolist()}")
    gfp = pd.DataFrame({c: store.read("factor", f"GFP_TREND_{c}", provider="gfp") for c in ("MA", "FI", "COM", "FX")})
    wb = pd.DataFrame({n: store.read("price", n, provider="worldbank") for n in WB})
    wb.index = C.to_month_end(wb.index)
    dex = {c: store.read("indicator", c, provider="fred") for c in DEX}
    series = {**{n: [wb[n].dropna().index.min(), wb[n].dropna().index.max(), int(wb[n].notna().sum())] for n in WB},
              **{c: [dex[c].index.min(), dex[c].index.max(), int(len(dex[c]))] for c in DEX},
              **{f"GFP_TREND_{c}": [gfp[c].dropna().index.min(), gfp[c].dropna().index.max(), int(gfp[c].notna().sum())] for c in gfp}}
    return {"px": px, "daily": daily, "end": end, "gfp": gfp, "wb": wb, "dex": dex, "dates": {**dates, **series}}


# ---------------------------------------------------------------- the proxy
def proxy_block(d: dict) -> dict:
    px = d["px"]
    k = C.kmlm_excess(px["KMLMSIM"].dropna(), px["CASHX"])
    spy_m = C.month_end(px["SPYSIM"]).pct_change(fill_method=None)
    m = C.month_end(px[BONDS + ["CASHX"]]).pct_change(fill_method=None)
    cands = {**C.gfp_candidates(d["gfp"]), "MLM_REP": C.mlm_replica(d["wb"], C.fx_panel(d["dex"]), m[BONDS].sub(m["CASHX"], axis=0))}
    v = C.validate(cands, k, spy_m)
    chosen, weak = C.select(v)
    cal = {n: {mode: C.calibrate(g, k, mode) for mode in C.MODES} for n, g in cands.items()}
    moms = {n: {mode: {"P": C.moments(x, C.P), "O": C.moments(x, C.O)} for mode, x in modes.items()} | {"raw": {"P": C.moments(cands[n], C.P), "O": C.moments(cands[n], C.O)}} for n, modes in cal.items()}
    return {"k": k, "cands": cands, "cal": cal, "summary": {"windows": {"O": C.O, "P": C.P}, "kmlm_O": C.moments(k, C.O), "validation": v, "selected": chosen, "weak": weak,
                                                            "calibrated": moms, "mlm_markets": len(WB) + 6 + len(BONDS)}}


# ---------------------------------------------------------------- the portfolios
def build(d: dict, pr: dict) -> dict:
    """Price levels of every asset and stack, the target weights of the ten counted portfolios, and every simulated curve of the study."""
    px, daily, end = d["px"], d["daily"], d["end"]
    r = daily[["SPYSIM", "KMLMSIM", "DBMFSIM", "CASHX"]].pct_change(fill_method=None)
    r.columns = ["SPY", "KMLM", "DBMF", "CASH"]
    levels = daily[["SPYSIM", "GDESIM", "UPROSIM", "IEFSIM", "CASHX"]].copy()
    stacks = {}
    for n in pr["cands"]:
        for mode in C.MODES:
            x = C.to_daily(pr["cal"][n][mode].loc[slice(*C.P)], daily.index)
            col = f"STACK_{n}_{mode}"
            levels[col] = C.stack68(r, x, base="1968-04-01", split=SPLIT, mf_splice=META["portfolio"]["mf_splice"])
            stacks[(n, mode)] = col
    state = C.slice_state(px["SPYSIM"].dropna())
    sw = C.slice_weights(state).reindex(daily.index)
    sw_d1 = C.slice_weights(state, lag=2).reindex(daily.index)
    sel = pr["summary"]["selected"]
    W = {}
    for n in pr["cands"]:
        for mode in C.MODES:
            W[f"{n}_{mode}"] = C.portfolio_weights(stacks[(n, mode)], sw)
    W["NO_MF"] = C.portfolio_weights("SPYSIM", sw)
    return {"cands": pr["cands"], "r": r, "levels": levels, "state": state, "sw": sw, "sw_d1": sw_d1, "W": W, "stacks": stacks, "selected": sel, "end": end}


def simulate_all(b: dict, d: dict) -> dict:
    """Net and gross curves: T for the ten counted portfolios and 60/40, B (fresh from 1988-01-04) for the selected proxy and the references, the stresses and the sub-period."""
    lv, end = b["levels"], b["end"]
    t_idx = lv.loc[START:end].index
    sched = C.month_schedule(t_idx)
    sel = b["selected"]
    run = {}
    for name, w in b["W"].items():
        run[("T", name)] = C.curves(w, lv, schedule=sched, start=START, end=end)
    six = pd.DataFrame({"SPYSIM": 0.6, "IEFSIM": 0.4}, index=lv.index)
    run[("T", "6040")] = C.curves(six, lv, schedule=sched, start=START, end=end)
    spy = lv["SPYSIM"].loc[START:end]
    spy_nav = buy_hold(spy)
    run[("T", "SPY")] = (spy_nav, spy_nav)
    for mult in META["costs"]["stress"]:
        run[(f"cost{mult}", "C2")] = C.curves(b["W"][f"{sel}_C2"], lv, cost=C.COST * mult, schedule=sched, start=START, end=end)
    wd1 = C.portfolio_weights(b["stacks"][(sel, "C2")], b["sw_d1"])
    run[("d1", "C2")] = C.curves(wd1, lv, schedule=C.month_schedule(t_idx, delay=1), start=START, end=end)
    b_idx = lv.loc[B_START:end].index
    b_sched = C.month_schedule(b_idx)
    for mode in C.MODES:
        run[("B", f"PORT_{mode}")] = C.curves(b["W"][f"{sel}_{mode}"], lv, schedule=b_sched, start=B_START, end=end)
    run[("B", "NO_MF")] = C.curves(b["W"]["NO_MF"], lv, schedule=b_sched, start=B_START, end=end)
    run[("B", "6040")] = C.curves(six, lv, schedule=b_sched, start=B_START, end=end)
    spy_b = buy_hold(lv["SPYSIM"].loc[B_START:end])
    run[("B", "SPY")] = (spy_b, spy_b)
    smfx = C.smfx_from(b["r"], SPLIT, META["portfolio"]["mf_splice"])
    lv2 = lv.assign(SMFX=smfx.reindex(lv.index))
    run[("B", "SMFX_check")] = C.curves(C.portfolio_weights("SMFX", b["sw"]), lv2, schedule=b_sched, start=B_START, end=end)
    s_idx = lv.loc["1978-01-02":SPLIT].index
    s_sched = C.month_schedule(s_idx)
    run[("S2", "C2")] = C.curves(b["W"][f"{sel}_C2"], lv, schedule=s_sched, start="1978-01-02", end=SPLIT)
    run[("S2", "NO_MF")] = C.curves(b["W"]["NO_MF"], lv, schedule=s_sched, start="1978-01-02", end=SPLIT)
    return run


def buy_hold(level: pd.Series) -> pd.Series:
    """A buy-and-hold of 10,000 at the first close of `level` (no sale, no tax)."""
    return (level / level.iloc[0] * C.INITIAL).rename("nav")


# ---------------------------------------------------------------- the numbers of one window end
def case_nets(b: dict, run: dict, end) -> dict:
    sel = b["selected"]
    names = {f"PORT_{m}": f"{sel}_{m}" for m in C.MODES} | {"NO_MF": "NO_MF", "SPY": "SPY", "6040": "6040"}
    return {c: run[("T", n)][0].loc[:end] for c, n in names.items()}


def numbers(b: dict, run: dict, end) -> dict:
    """Everything that is compared with the post, for the window that ends at `end` (the legacy's or the effective one)."""
    lv, cash, sel = b["levels"], b["levels"]["CASHX"], b["selected"]
    T = case_nets(b, run, end)
    Bn = {c: run[("B", c)][0].loc[:end] for c in CASES}
    stats = {"T": {c: C.metrics(T[c], cash) for c in CASES}, "A": {c: C.metrics(T[c].loc[:SPLIT], cash) for c in CASES}, "B": {c: C.metrics(Bn[c], cash) for c in CASES}}
    stack_c2 = lv[b["stacks"][(sel, "C2")]]
    assets = {a: lv[a] for a in ASSET_COLS if a in lv} | {"GLDSIM": b["gld"], "STACK_C2": stack_c2}
    crises = {c: {k: {"fall": C.crash(T[c], *w), "window": C.window_return(T[c], *w)} for k, w in C.CRISES.items()} for c in CASES}
    crises |= {a: {k: {"fall": C.crash(s.loc[START:], *w), "window": C.window_return(s.loc[START:], *w)} for k, w in C.CRISES.items()} for a, s in assets.items()}
    held = b["sw"]["UPROSIM"] / C.W["slice"]
    slice_r = held * b["r_assets"]["UPROSIM"] + (1 - held) * b["r_assets"]["IEFSIM"]
    slice_level = (1 + slice_r.fillna(0.0)).cumprod()
    legs = {"STACK": stack_c2, "GDESIM": lv["GDESIM"], "slice": slice_level}
    weights = {"STACK": C.W["STACK"], "GDESIM": C.W["GDESIM"], "slice": C.W["slice"]}
    attribution = {k: C.leg_attribution({leg: C.window_return(s.loc[START:], *w) for leg, s in legs.items()}, weights) | {"portfolio_window": crises["PORT_C2"][k]["window"]} for k, w in C.CRISES.items()}
    share = {k: float((b["sw"]["UPROSIM"].loc[w[0]:w[1]] > 0).mean()) for k, w in C.CRISES.items()}
    roll = {c: C.rolling_cagr(T[c]) for c in CASES}
    cal = {c: C.calendar_returns(T[c]) for c in ("PORT_C2", "PORT_C3", "SPY")}
    beat = lambda a, ref, lo, hi: int(sum(cal[a][y] > cal[ref][y] for y in cal[a] if lo <= int(y) <= hi))   # noqa: E731
    crashes = {c: {k: C.crash(T[c], *w) for k, w in (C.CRISES | LONG_CRASHES).items() if pd.Timestamp(w[1]) <= T[c].index[-1]} for c in ("PORT_C2", "NO_MF", "SPY", "6040")}
    bridge = {c: float((T[c].iloc[-1] / T[c].loc[:"1999-12-31"].iloc[-1]) ** (365.25 / (T[c].index[-1] - pd.Timestamp("1999-12-31")).days) - 1) for c in ("PORT_C2", "SPY")}
    robust = {f"{n}_{m}": {k: v for k, v in C.metrics(run[("T", f"{n}_{m}")][0].loc[:SPLIT], cash).items() if k in ("cagr", "cagr_x_cash", "mdd", "sharpe")} for n in b["cands"] for m in C.MODES}
    return {"end": end, "stats": stats, "crises": crises, "slice_on_share": share, "attribution": attribution,
            "rolling10": {c: {"worst": float(r.min()), "worst_end": r.idxmin(), "median": float(r.median()), "months": int(len(r))} for c, r in roll.items()},
            "years_above_spy": {"C2_1968_1987": beat("PORT_C2", "SPY", 1968, 1987), "C3_1968_1987": beat("PORT_C3", "SPY", 1968, 1987), "C2_all": beat("PORT_C2", "SPY", 1968, 3000),
                                "years": len(cal["SPY"]), "years_1968_1987": 20},
            "crashes": crashes, "bridge_2000": bridge, "robustness_A": robust, "calendar": cal, "_roll": roll}


def bootstrap_block(b: dict, run: dict) -> dict:
    T = case_nets(b, run, b["end"])
    mA = {c: C.monthly_log(T[c].loc[:SPLIT]) for c in CASES}
    n = len(mA["SPY"])
    idx = C.resamples(n, BOOT["resamples"], BOOT["block_mean"], BOOT["seed"])
    return {m: {ref: C.bootstrap_diff((mA[f"PORT_{m}"] - mA[ref]).to_numpy(), idx) for ref in BOOT["references"]} for m in C.MODES} | {"months": n}


# ---------------------------------------------------------------- the parity
def cell(table: str, row: str, metric: str, legacy: float, rebuilt: float, tol: float, note: str = "") -> dict:
    return {"table": table, "row": row, "metric": metric, "legacy": legacy, "rebuilt": rebuilt, "diff": rebuilt - legacy, "tolerance": tol, "within": bool(abs(rebuilt - legacy) <= tol + 1e-9), "note": note}


def parity(num: dict, pr: dict, boot: dict) -> dict:
    """The legacy's window (end 2026-09-30) rebuilt on the current store, cell by cell against the legacy's numbers."""
    L, cells = LEGACY, []
    v, sel = pr["validation"], pr["selected"]
    note_mlm = "the Pink Sheet vintage differs (2026-12 against 2025)"
    for n in L["corr_O"]:
        cells.append(cell("proxy", n, "corr_O", L["corr_O"][n], v[n]["corr_O"], TOL["correlation"], note_mlm if n == "MLM_REP" else ""))
        cells.append(cell("proxy", n, "corr_8804", L["corr_8804"][n], v[n]["corr_8804"], TOL["correlation"], note_mlm if n == "MLM_REP" else ""))
    cells.append(cell("proxy", "KMLM in O", "mean_yr", L["kmlm_O"][0], pr["kmlm_O"]["mean_yr"], TOL["moment_pp"] / 100))
    cells.append(cell("proxy", "KMLM in O", "vol_yr", L["kmlm_O"][1], pr["kmlm_O"]["vol_yr"], TOL["moment_pp"] / 100))
    for mode, (mean, vol) in L["calib_P"].items():
        got = pr["calibrated"]["GFP_XEQ"][mode]["P"]
        cells.append(cell("calibration_P", f"GFP_XEQ {mode}", "mean_yr", mean, got["mean_yr"], TOL["moment_pp"] / 100))
        cells.append(cell("calibration_P", f"GFP_XEQ {mode}", "vol_yr", vol, got["vol_yr"], TOL["moment_pp"] / 100))
    for per, tab in L["stats"].items():
        for c, x in tab.items():
            got = num["stats"][per][c]
            for k, tol in (("cagr", TOL["cagr_pp"] / 100), ("cagr_x_cash", TOL["excess_pp"] / 100), ("mdd", TOL["mdd_pp"] / 100), ("sharpe", TOL["sharpe"])):
                cells.append(cell(f"stats_{per}", c, k, x[k], got[k], tol))
    for per, tab in (("T", L["growth_T"]), ("A", L["growth_A"])):
        for c, x in tab.items():
            got = num["stats"][per][c]["growth_10k"]
            cells.append(cell(f"growth_{per}", c, "growth_10k_rel_diff", 0.0, got / x - 1, TOL["growth_of_10k_rel"]))
    for c, (worst, median, end) in L["rolling10_T"].items():
        r = num["rolling10"][c]
        cells.append(cell("rolling10_T", c, "worst", worst, r["worst"], TOL["cagr_pp"] / 100))
        cells.append(cell("rolling10_T", c, "median", median, r["median"], TOL["cagr_pp"] / 100))
    yb = num["years_above_spy"]
    cells.append(cell("years_above_spy", "C2 1968-87", "years", L["years_beating"][0], yb["C2_1968_1987"], TOL["years_above_spy"]))
    cells.append(cell("years_above_spy", "C2 1968-2026", "years", L["years_beating"][1], yb["C2_all"], TOL["years_above_spy"]))
    for c, falls in L["fall_A"].items():
        for k, x in falls.items():
            cells.append(cell("crisis_fall_A", c, k, x, num["crises"][c][k]["fall"], TOL["crisis_pp"] / 100))
    for a, falls in L["fall_A_assets"].items():
        for k, x in falls.items():
            cells.append(cell("crisis_fall_A", a, k, x, num["crises"][a][k]["fall"], TOL["crisis_pp"] / 100))
    for c, wins in L["window_A"].items():
        for k, x in wins.items():
            cells.append(cell("crisis_window_A", c, k, x, num["crises"][c][k]["window"], TOL["crisis_pp"] / 100))
    for k, x in L["slice_on"].items():
        cells.append(cell("slice_on_share", "PORT_C2", k, x, num["slice_on_share"][k], TOL["slice_on_share"]))
    for m, refs in L["boot"].items():
        for ref, (diff, p) in refs.items():
            cells.append(cell("bootstrap_A", f"{m} vs {ref}", "diff_pp_yr", diff, boot[m][ref]["diff_pp_yr"], TOL["diff_pp_yr"]))
            cells.append(cell("bootstrap_A", f"{m} vs {ref}", "p_better", p, boot[m][ref]["p_better"], TOL["p_better"]))
    for name, (cagr, mdd, sharpe) in L["robust_A"].items():
        got = num["robustness_A"][name.replace("GFP_XEQ", "GFP_XEQ")]
        cells.append(cell("robustness_A", name, "cagr", cagr, got["cagr"], TOL["cagr_pp"] / 100, note_mlm if name.startswith("MLM") else ""))
        cells.append(cell("robustness_A", name, "mdd", mdd, got["mdd"], TOL["mdd_pp"] / 100, note_mlm if name.startswith("MLM") else ""))
        cells.append(cell("robustness_A", name, "sharpe", sharpe, got["sharpe"], TOL["sharpe"], note_mlm if name.startswith("MLM") else ""))
    for c, crs in L["crashes_T"].items():
        for k, x in crs.items():
            if k in num["crashes"][c]:
                cells.append(cell("crash_T", c, k, x, num["crashes"][c][k], TOL["crisis_pp"] / 100))
    for c, x in L["bridge_2000_2026"].items():
        cells.append(cell("bridge_2000_2026", c, "cagr", x, num["bridge_2000"][c], TOL["cagr_pp"] / 100))
    return {"window_end": PARITY_END, "selected_legacy": "GFP_XEQ", "selected_rebuilt": sel, "cells": cells, "within": int(sum(c["within"] for c in cells)), "total": len(cells),
            "tolerance": TOL, "outside": [c for c in cells if not c["within"]]}


# ---------------------------------------------------------------- the rest of the rebuilt block
def stress_block(b: dict, run: dict, cash: pd.Series) -> dict:
    out = {}
    for name, key in (("cost_x2", ("cost2", "C2")), ("cost_x3", ("cost3", "C2")), ("d1", ("d1", "C2")), ("base", None)):
        net = run[key][0] if key else run[("T", f"{b['selected']}_C2")][0]
        out[name] = {"A": C.metrics(net.loc[:SPLIT], cash), "T": C.metrics(net, cash)}
    return out


def pretax_block(b: dict, run: dict, cash: pd.Series) -> dict:
    sel = b["selected"]
    out = {}
    for label, key in (("PORT_C2", ("T", f"{sel}_C2")), ("NO_MF", ("T", "NO_MF")), ("6040", ("T", "6040")), ("SPY", ("T", "SPY"))):
        g = run[key][1]
        out[label] = {"A": C.metrics(g.loc[:SPLIT], cash), "T": C.metrics(g, cash)}
    return out


def subperiod_block(b: dict, run: dict, cash: pd.Series) -> dict:
    sel = b["selected"]
    c2, nomf, spy = run[("T", f"{sel}_C2")][0], run[("T", "NO_MF")][0], run[("T", "SPY")][0]
    s1 = {"PORT_C2": c2.loc[:"1977-12-31"], "NO_MF": nomf.loc[:"1977-12-31"], "SPY": spy.loc[:"1977-12-31"]}
    s2spy = buy_hold(b["levels"]["SPYSIM"].loc["1978-01-02":SPLIT])
    s2 = {"PORT_C2": run[("S2", "C2")][0], "NO_MF": run[("S2", "NO_MF")][0], "SPY": s2spy}
    return {"1968_77": {k: C.metrics(v, cash) for k, v in s1.items()}, "1978_87": {k: C.metrics(v, cash) for k, v in s2.items()}}


def excess_curve(net: pd.Series, spy_r: pd.Series) -> pd.Series:
    r = net.pct_change() - spy_r.reindex(net.index)
    return (1 + r.fillna(0.0)).cumprod()


def gates_block(b: dict, run: dict) -> dict:
    lv, sel = b["levels"], b["selected"]
    spy_r = lv["SPYSIM"].pct_change()
    counted = {f"{n}_{m}": run[("T", f"{n}_{m}")][0] for n in b["cands"] for m in C.MODES} | {"NO_MF": run[("T", "NO_MF")][0]}
    pbo_matrix = pd.DataFrame({k: v.pct_change() - spy_r.reindex(v.index) for k, v in counted.items()}).iloc[1:].dropna().to_numpy()
    cfg = {k: v for k, v in META["validation"].items() if k in GATES}
    mult = {2.0: run[("cost2", "C2")][0], 3.0: run[("cost3", "C2")][0]}
    curve = excess_curve(run[("T", f"{sel}_C2")][0], spy_r)
    g = run_gates(curve, config=cfg, rerun=lambda m: excess_curve(mult[float(m)], spy_r), pbo_returns=pbo_matrix, seed=BOOT["seed"])
    req = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
    return {"PORT_C2": {"passes": g["passes"], "required": req, "required_passed": int(sum(req.values())), "overall_pass": bool(g["overall_pass"]), "detail": g["gates"],
                        "pbo_columns": list(counted)}}


def relative_block(b: dict, run: dict) -> dict:
    sel = b["selected"]
    net, spy = run[("T", f"{sel}_C2")][0], run[("T", "SPY")][0]
    ratio = relative.relative_equity(net, spy)
    win = relative.windows(net, spy, 10)
    return {"PORT_C2_vs_SPY": relative.relative_summary(ratio), "windows_10y": relative.telltale(win, 10)}


# ---------------------------------------------------------------- the figures
def shade_era(fig, label: str | None = "proxy era (1968-87)"):
    fig.add_vrect(x0="1968-04-02", x1="1987-12-31", fillcolor="grey", opacity=0.15, layer="below", line_width=0,
                  **(dict(annotation_text=label, annotation_position="top left") if label else {}))
    return fig


def figures(b: dict, run: dict, num: dict, pr: dict) -> list[str]:
    out = []
    T = case_nets(b, run, b["end"])
    monthly = lambda s: s.groupby(s.index.to_period("M")).last().set_axis(s.groupby(s.index.to_period("M")).tail(1).index)   # noqa: E731
    label = {"PORT_C2": "Portfolio, C2 (central)", "PORT_C1": "Portfolio, C1 (ceiling)", "PORT_C3": "Portfolio, C3 (floor)", "NO_MF": "Without managed futures", "SPY": "SPY", "6040": "60/40"}
    names = list(label.values())
    grow = pd.DataFrame({label[c]: monthly(T[c]) for c in ("PORT_C2", "PORT_C1", "PORT_C3", "NO_MF", "6040", "SPY")})
    f1 = charts.line(grow, title="Growth of $10,000 after tax, 1968 to the end of the store", subtitle="Log scale; the shaded years are the proxy era, where the managed-futures leg is the calibrated proxy; C1 and C3 bound the central case C2",
                     y_title="US$ (log scale)", log=True, names=names, benchmark=label["SPY"], dashes=True)
    f1.update_yaxes(tickformat="$~s")
    out.append(str(charts.save(shade_era(f1), ASSETS / "fig01-growth-1968.png")))
    dd = pd.DataFrame({label[c]: monthly(T[c] / T[c].cummax() - 1) for c in ("PORT_C2", "NO_MF", "6040", "SPY")})
    f2 = charts.drawdowns(dd, title="Drawdown from the previous peak, 1968 to the end of the store", subtitle="Month-end values of the daily drawdown; the shaded years (1968-87) are the proxy era", names=names, benchmark=label["SPY"])
    out.append(str(charts.save(shade_era(f2, None), ASSETS / "fig02-drawdowns.png")))  # the subtitle names the era: one label per panel would cover the 0% tick
    crises = {**C.CRISES, **{k: w for k, w in LONG_CRASHES.items()}}
    names_of = {"1969-70": "1968-70 bear (proxy era)", "1973-74": "1973-74 bear (proxy era)", "1980-82": "1980-82 rates (proxy era)", "1987": "Aug-Dec 1987 crash (proxy era)", "1990": "1990 summer sell-off",
                "1998": "1998 summer sell-off", "2000-02": "2000-02 dot-com bear", "2008": "2007-09 financial crisis", "Covid": "2020 Covid crash", "2022": "2022 rates"}
    cr = pd.DataFrame({"Portfolio, C2": {names_of[k]: num["crashes"]["PORT_C2"][k] for k in crises if k in num["crashes"]["PORT_C2"]},
                       "SPY": {names_of[k]: num["crashes"]["SPY"][k] for k in crises if k in num["crashes"]["SPY"]}})
    f3 = charts.bar(cr, title="Worst fall inside each crisis window, portfolio against SPY", subtitle="Peak to trough of the after-tax curve; the first four windows are in the proxy era", orientation="h", value_format="{:.0%}")
    out.append(str(charts.save(f3, ASSETS / "fig03-crisis-falls.png")))
    roll = pd.DataFrame({label[c]: num["_roll"][c] for c in ("PORT_C2", "NO_MF", "6040", "SPY")})
    f4 = charts.line(roll, title="Rolling 10-year CAGR after tax, by end month", subtitle="The CAGR of the month-end values 120 months apart; a window that ends before 1998 starts in the proxy era",
                     y_title="CAGR", percent=True, names=names, benchmark=label["SPY"], dashes=True)
    out.append(str(charts.save(f4, ASSETS / "fig04-rolling-10y.png")))
    cal = pd.DataFrame({"Portfolio, C2": pd.Series(num["calendar"]["PORT_C2"]), "SPY": pd.Series(num["calendar"]["SPY"])})
    cal.index = cal.index.astype(int)
    f5 = charts.bar(cal.loc[1968:1987].rename(index=str), title="Calendar years 1968-87, portfolio C2 against SPY", subtitle="After tax; 1968 starts in April; the managed-futures leg is the proxy", value_format="{:+.0%}")
    f5.update_yaxes(tickformat=".0%")
    out.append(str(charts.save(f5, ASSETS / "fig05-calendar-1968-87.png")))
    v = pr["validation"]
    f6 = charts.bar(pd.DataFrame({"Correlation with KMLM, 1988-2016": {n: x["corr_O"] for n, x in v.items()}}), title="The three proxies against KMLM", subtitle="Correlation of the monthly series in 1988-2016; the bar to be a proxy is 0.50, and the highest is chosen",
                    y_title="Correlation", value_format="{:.2f}")
    f6.add_hline(y=C.WEAK, line_width=1, line_dash="dash", line_color="black", annotation_text="0.50: below it the proxy is weak")
    out.append(str(charts.save(f6, ASSETS / "fig06-proxy-validation.png")))
    return out


# ---------------------------------------------------------------- the run
def run() -> dict:
    t0 = time.time()
    d = load()
    t0 = tick(f"data loaded: {d['daily'].index[0]:%Y-%m-%d} to {d['end']:%Y-%m-%d}, {len(d['daily'])} sessions", t0)
    pr = proxy_block(d)
    ps = pr["summary"]
    print({n: round(x["corr_O"], 3) for n, x in ps["validation"].items()}, ps["selected"], ps["weak"], file=sys.stderr, flush=True)
    t0 = tick("proxy validated", t0)
    b = build(d, pr)
    b["gld"] = d["daily"]["GLDSIM"]
    b["r_assets"] = d["daily"][["UPROSIM", "IEFSIM"]].pct_change(fill_method=None)
    rn = simulate_all(b, d)
    t0 = tick(f"{len(rn)} simulated curves", t0)
    cash = b["levels"]["CASHX"]
    num_p, num_e = numbers(b, rn, pd.Timestamp(PARITY_END)), numbers(b, rn, d["end"])
    boot = bootstrap_block(b, rn)
    par = parity(num_p, ps, boot)
    t0 = tick(f"numbers and parity: {par['within']} of {par['total']} cells within the tolerance", t0)
    sel = b["selected"]
    sel_c2 = rn[("T", f"{sel}_C2")][0]
    b_check = {"max_rel_diff_C2_vs_smfx": float((rn[("B", "PORT_C2")][0] / rn[("B", "SMFX_check")][0] - 1).abs().max()),
               "max_rel_diff_C1_vs_C2": float((rn[("B", "PORT_C1")][0] / rn[("B", "PORT_C2")][0] - 1).abs().max()),
               "max_rel_diff_C3_vs_C2": float((rn[("B", "PORT_C3")][0] / rn[("B", "PORT_C2")][0] - 1).abs().max())}
    gates = gates_block(b, rn)
    t0 = tick("gates", t0)
    x_day = b["levels"][b["stacks"][(sel, "C2")]].pct_change()
    day = pd.Timestamp("1987-10-19")
    crash_day = {"stack_C2": float(x_day.loc[day]), "SPYSIM": float(b["levels"]["SPYSIM"].pct_change().loc[day]), "UPROSIM": float(b["r_assets"]["UPROSIM"].loc[day]),
                 "proxy_part_of_stack": float(x_day.loc[day] - b["levels"]["SPYSIM"].pct_change().loc[day])}
    years = (d["end"] - pd.Timestamp(START)).days / 365.25
    s = {"params": {"first_session": START, "effective_end": d["end"], "parity_end": PARITY_END, "sessions": int(len(d["daily"])), "years": years, "seed": BOOT["seed"],
                    "cost_per_side": C.COST, "tax": C.TAX, "series_dates": d["dates"], "selected_proxy": sel, "wb_series": len(WB)},
         "proxy": ps, "parity": par, "b_check": b_check, "crash_day_1987_10_19": crash_day,
         "rebuilt": {k: v for k, v in num_e.items() if not k.startswith("_")} | {"bootstrap_A": boot},
         "parity_window": {k: v for k, v in num_p.items() if not k.startswith("_") and k in ("end", "stats")},
         "stress": stress_block(b, rn, cash), "pretax": pretax_block(b, rn, cash), "subperiods": subperiod_block(b, rn, cash),
         "relative": relative_block(b, rn), "gates": gates}
    pw = num_p["stats"]["T"]["PORT_C2"]
    s["parity_diagnosis"] = {"legacy_code_rerun_on_its_cache": LEGACY_RERUN, "rebuilt_C2": {"cagr": pw["cagr"], "mdd": pw["mdd"], "crash_2008": num_p["crashes"]["PORT_C2"]["2008"]},
                             "note": "the legacy code on its own current cache gives this study's numbers, not its published ones: the published drawdown of 2008 is not reproducible from the legacy repository today"}
    s["power"] = power.p_pass(years=years, sharpe=META["power"]["expected_sharpe"], trials=META["n_trials"])
    s["hypotheses"] = C.verdicts(s)
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(plain(s), indent=1, sort_keys=False) + "\n")
    roll = pd.DataFrame({c: num_e["_roll"][c] for c in CASES})
    roll.index = roll.index.strftime("%Y-%m")
    roll.round(6).rename_axis("end_month").to_csv(RESULTS / "rolling10.csv")
    figs = figures(b, rn, num_e, ps)
    tick(f"{len(figs)} figures", t0)
    return s


if __name__ == "__main__":
    S = run()
    for h, v in S["hypotheses"].items():
        print(h, v["status"].upper(), json.dumps(plain(v["value"])))
    print("parity", S["parity"]["within"], "of", S["parity"]["total"], "| check B", S["b_check"])
