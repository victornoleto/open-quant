"""Study portfolio/000: the final portfolio of the series (30 RSST + 15 JPFP / 35 GDE / a 20% SMA200 +-2% slice, UPRO / IEF) and the twelve decisions of the post under one bar.

`uv run python studies/portfolio/000-return-stacking-final-portfolio/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, gates, dates and the family come from
meta.yaml, written before the first run. The 1999-12-31 to 2026-09-30 *parity* version reproduces the post's window (with the corrected signal, as the post); the *base* runs
to the end of the database. Study return-stacking/004's code (`Setup`, the bootstraps, the headline) is loaded from its file, not copied.
"""

from __future__ import annotations

import datetime
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store
from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.gates import REQUIRED, run_gates
from oq_tools.validation.sharpe import dsr

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
R13 = C.load_run_013()
C13 = C.load_013()
C7 = C13.load_007()
P3 = C13.load_003()
BARS = META["bars"]
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["costs"]["tax_rate"]
INITIAL = C13.INITIAL
HS = R13.HS
WS = R13.WS
PARITY_END = str(META["parity"]["window"][1])
TOL = META["parity"]["tolerance"]
VALIDATION = META["validation"]
BOOT = META["bootstrap"]["cagr"]
SUB = "5 bps a side, after the 15% tax"
PCT = "{:.1f}%"

# ---- the portfolios --------------------------------------------------------------------------------

BASE_F = {"RSST": 0.30, "JPFP": 0.15, "GDE": 0.35}
SPECS: dict[str, dict] = {
    "FINAL": {"base": BASE_F},
    "RSIT10": {"base": {"RSST": 0.20, "JPFP": 0.15, "RSIT": 0.10, "GDE": 0.35}},
    "SWAP": {"base": {"RSST_SW": 0.30, "JPFP_SW": 0.15, "GDE_SW": 0.35}},
    "UPRO_FIXED": {"base": BASE_F, "mode": "fixed"},
    "FACTOR": {"base": {**BASE_F, "AVUV": 0.10, "SPMO": 0.10}, "mode": "noslice"},
    "FINAL_SMA_PLAIN": {"base": BASE_F, "sig": "sma"},
    "FINAL_TBILL": {"base": BASE_F, "off": "TBILL"},
    "G40": {"base": {"RSST": 0.25, "JPFP": 0.15, "GDE": 0.40}},
    "G30": {"base": {"RSST": 0.35, "JPFP": 0.15, "GDE": 0.30}},
    "FINAL_PX": {"base": {"RSST": 0.30, "JPFP_PX": 0.15, "GDE": 0.35}},
    "RSST45": {"base": {"RSST": 0.45, "GDE": 0.35}},
    "NOB": {"base": {"RSST": 0.50, "GDE": 0.30, "AVUV": 0.20}, "mode": "noslice"},
    "R40_IEF": {"base": {"RSST": 0.40, "GDE": 0.40}},
    "R40_TBILL": {"base": {"RSST": 0.40, "GDE": 0.40}, "off": "TBILL"},
    # the hunt cells (decision 8), each on FINAL
    "HUNT_H1": {"base": BASE_F, "hook": "vol_target"},
    "HUNT_H2_ZROZ": {"base": BASE_F, "off": "ZROZ"},
    "HUNT_H2_TLT": {"base": BASE_F, "off": "TLT"},
    "HUNT_H3": {"base": BASE_F, "hook": "gde_to_gld"},
    "HUNT_H4": {"base": BASE_F, "hook": "gold_trend"},
    "HUNT_H5": {"base": BASE_F, "freq": "Y"},
    "HUNT_H6": {"base": BASE_F, "sig": "closes3"},
    "HUNT_H7": {"base": C.scaled(BASE_F, 65 / 80), "weight": 0.35},
    "HUNT_H8": {"base": {"RSST": 0.20, "JPFP": 0.15, "DBMF": 0.10, "GDE": 0.35}},
    "HUNT_H11": {"base": C.scaled(BASE_F, 70 / 80), "on": "SSO", "weight": 0.30},
    "HUNT_H13": {"base": BASE_F, "hook": "asym"},
    "HUNT_H14": {"base": BASE_F, "hook": "vol_filter"},
    "HUNT_H15": {"base": BASE_F, "off": "KMLM"},
}
PORTFOLIO_TRIALS = ("FINAL", "RSIT10", "SWAP", "UPRO_FIXED", "FACTOR", "FINAL_SMA_PLAIN", "FINAL_TBILL", "G40", "G30", "FINAL_PX", "NOB", "SPY_LEV")
HUNT = tuple(k for k in SPECS if k.startswith("HUNT_"))
LABEL = {"FINAL": "30 RSST + 15 JPFP / 35 GDE / 20 slice", "R40_IEF": "40 RSST / 40 GDE / 20 slice, exit IEF", "NOB": "50 RSST / 30 GDE / 20 AVUV", "SPY": "SPY",
         "RSIT10": "RSIT 10 (20 RSST + 15 JPFP + 10 RSIT)", "SWAP": "swap (halves of SPY and the legs)", "UPRO_FIXED": "UPRO fixed 20%", "FACTOR": "AVUV 10 / SPMO 10 instead of the slice",
         "FINAL_SMA_PLAIN": "plain SMA200, no band", "FINAL_TBILL": "exit into T-bills", "G40": "GDE 40 (25 RSST + 15 JPFP)", "G30": "GDE 30 (35 RSST + 15 JPFP)",
         "FINAL_PX": "JPFP as a proxy (SPY + DBMF - cash)", "RSST45": "45 RSST / 35 GDE", "SPY_LEV": "SPY levered to FINAL's volatility", "R40_TBILL": "40 / 40 / 20, exit T-bills"}
HUNT_LABEL = {"HUNT_H1": "H1 vol target 60% / 21 d", "HUNT_H2_ZROZ": "H2 exit ZROZ", "HUNT_H2_TLT": "H2 exit TLT", "HUNT_H3": "H3 GDE to GLD when off",
              "HUNT_H4": "H4 gold trend SMA150", "HUNT_H5": "H5 yearly rebalance", "HUNT_H6": "H6 3 closes in a row", "HUNT_H7": "H7 slice 35", "HUNT_H8": "H8 DBMF 10",
              "HUNT_H11": "H11 SSO 30 for UPRO 20", "HUNT_H13": "H13 back after 5 closes", "HUNT_H14": "H14 vol filter 25%", "HUNT_H15": "H15 exit KMLM"}
LABEL.update(HUNT_LABEL)
DECISIONS = [("1", "baseline SPY", "FINAL", "SPY", "growth"), ("2", "ex-US no", "FINAL", "RSIT10", "growth"), ("3", "stack, do not swap", "FINAL", "SWAP", "growth"),
             ("5a", "leverage only behind a signal", "FINAL", "UPRO_FIXED", "brake"), ("5b", "the slice instead of the factors", "FINAL", "FACTOR", "growth"),
             ("6", "the +-2% band", "FINAL", "FINAL_SMA_PLAIN", "brake"), ("9", "exit into IEF", "FINAL", "FINAL_TBILL", "brake"),
             ("11a", "less gold: GDE 40", "FINAL", "G40", "growth"), ("11b", "less gold: GDE 30", "FINAL", "G30", "growth"),
             ("12", "two trend managers", "FINAL_PX", "RSST45", "growth")]
REGISTERED = {str(k): v for k, v in META["one_bar"]["registered_verdicts"].items()}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


# ---- the setup: study return-stacking/004's `Setup` with this study's weights --------------------------------------

def build_weights(S: "FS", name: str, lag: int = 1) -> pd.DataFrame:
    """Daily target weights of a portfolio of SPECS: the base, plus the slice (the signal, its hook, the on and off assets) or a fixed or absent slice."""
    sp = SPECS[name]
    base, mode = sp["base"], sp.get("mode", "slice")
    if mode == "noslice":
        return C13.fixed_weights(S.idx, base)
    on, off, wt = sp.get("on", "UPRO"), sp.get("off", "IEF"), sp.get("weight", 0.20)
    if mode == "fixed":
        return C13.fixed_weights(S.idx, {**base, on: wt})
    hook = sp.get("hook")
    state = S.state("SPY", sp.get("sig", "sma_2"))
    if hook == "vol_target":
        state = state * C.vol_scale(S.funds["UPRO"], 21, 0.60)
    elif hook == "asym":
        state = C.asym_state(S.base_px["SPY"], 200, 0.02, 5).reindex(S.idx, method="ffill").fillna(0).astype(int)
    elif hook == "vol_filter":
        state = C.vol_filter(state, S.spy, 21, 0.25)
    w = C13.sleeve_weights(state, base, wt, on, off, "asset", lag)
    if hook == "gde_to_gld":
        w = C.move_when_off(w, state, "GDE", {"GLD": 1.0}, lag)
    elif hook == "gold_trend":
        gs = C.gold_state(S.px["GLDSIM"].dropna(), 150, 0.02).reindex(S.idx, method="ffill").fillna(0).astype(int)
        w = C.move_when_off(w, gs, "GDE", {"SPY": 0.9, "TBILL": 0.1}, lag)
    return w


class FS(R13.Setup):
    """Study return-stacking/004's `Setup` (the funds, the signal cache, the curve cache, the windows) with this study's portfolios. `lev` is the leverage of SPY_LEV."""

    def __init__(self, tag: str, funds: pd.DataFrame, px: pd.DataFrame, bug: bool = False, lev: float | None = None):
        super().__init__(tag, funds, funds, px, bug)
        self.lev = lev

    def sliced(self, start: str) -> "FS":
        f = self.funds.loc[pd.Timestamp(str(start)):]
        return FS(f"{self.tag}@{start}", f / f.iloc[0], self.px, self.bug, self.lev)

    def weights(self, name: str, lag: int = 1) -> pd.DataFrame:
        return build_weights(self, name, lag)

    def curve(self, name: str, *, tax: float = 0.0, **kw) -> pd.Series:
        if name == "SPY_LEV":                    # before tax only: a daily-rebalanced leveraged SPY has no sales to tax in this model (a shortcut that flatters it)
            return INITIAL * C.levels(C.levered_spy(self.spy.pct_change(), self.cash.pct_change(), self.lev))
        kw.setdefault("freq", SPECS.get(name, {}).get("freq", "M"))
        return super().curve(name, tax=tax, **kw)


def extended(funds: pd.DataFrame, px: pd.DataFrame, jpfp_er: float) -> tuple[pd.DataFrame, dict]:
    """Study return-stacking/004's fund frame plus this study's columns (JPFP, JPFP_PX, RSIT, GLD, TLT, DBMF, KMLM, and the SWAP legs), all on its sessions and starting at 1."""
    idx = funds.index
    r = funds.pct_change()
    spy, cash, rsst = r["SPY"], r["TBILL"], r["RSST"]

    def daily(col: str) -> pd.Series:
        return px[col].dropna().pct_change().reindex(idx)

    dbmf, kmlm, vxus, gld, tlt = daily("DBMFSIM"), daily("KMLMSIM"), daily("VXUSSIM"), daily("GLDSIM"), daily("TLTSIM")
    proxy = C.jpfp_proxy(spy, dbmf, cash, rsst, jpfp_er)
    out = funds.copy()
    out["JPFP"] = out["RSST"]
    out["JPFP_PX"] = C.splice_real(px["JPFP"].dropna(), proxy).reindex(idx).ffill()
    out["RSIT"] = C.levels(C.rsit_returns(vxus.fillna(0.0), rsst, spy).fillna(0.0))
    out["GLD"], out["TLT"] = C.levels(gld.fillna(0.0)), C.levels(tlt.fillna(0.0))
    out["DBMF"], out["KMLM"] = C.levels(dbmf.fillna(0.0)), C.levels(kmlm.fillna(0.0))
    leg = C.trend_leg(rsst, spy, cash)
    out["RSST_SW"] = C.levels(C.swap_returns(spy, leg).fillna(0.0))
    out["JPFP_SW"] = out["RSST_SW"]
    out["GDE_SW"] = C.levels(C.swap_returns(spy, gld.fillna(0.0)).fillna(0.0))
    out = out / out.iloc[0]
    if out.isna().any().any():
        raise ValueError(f"the extended funds have gaps: {out.isna().sum()[out.isna().sum() > 0].to_dict()}")
    return out, {"dbmf_first_return": str(dbmf.dropna().index[0].date()), "jpfp_real_from": str(px["JPFP"].dropna().index[0].date())}


# ---- statistics ------------------------------------------------------------------------------------

def head(eq: pd.Series, cash: pd.Series) -> dict:
    return R13.head(eq, cash)


def mdd_of(level: pd.Series) -> float:
    return R13.mdd_of(level)


def cagr_of(level: pd.Series) -> float:
    return R13.cagr_of(level)


def calendar_returns(eq: pd.Series) -> pd.Series:
    """Calendar-year returns of a level series, the first year measured from the base day (the last year may be partial)."""
    last = eq.groupby(eq.index.year).last()
    prev = pd.concat([pd.Series([float(eq.iloc[0])], [last.index[0] - 1]), last]).shift(1).iloc[1:]
    return last / prev - 1


def window_extremes(eq: pd.Series, years: int = 10) -> dict:
    """Worst, median and best CAGR of the windows of `years` entering at each month end, with the month each worst window ends."""
    w = C13.window_stats(eq, C13.month_end_positions(eq.index), years)
    worst = w["cagr"].idxmin()
    return {"worst": float(w["cagr"].min()), "worst_end": str(w.loc[worst, "end"].date()), "median": float(w["cagr"].median()), "best": float(w["cagr"].max()), "windows": int(len(w))}


def window_mdd(eq: pd.Series, a: str, b: str) -> float:
    """The maximum drawdown inside the window [a, b]: the deepest fall from the running peak of the window (the post's measure; study return-stacking/004's `peak_to_trough` is the fall from
    the first day, which is shallower or equal when the curve rises first)."""
    x = eq.loc[str(a):str(b)]
    return float((x / x.cummax()).min() - 1)


def window_dd(eq: pd.Series, name: str) -> float:
    return window_mdd(eq, *BARS["stress"][name])


def column_block(S: FS, name: str) -> dict:
    """One column of the post's Results table, all rows, on the setup's window: before and after tax, the maximum drawdown, the Sharpe, the wealth over SPY, the growth of
    $10,000, the worst and median 10-year windows, the drawdowns of the dot-com, 2008, Covid and 2022, the switches a year."""
    pre, net = S.curve(name), S.curve(name, tax=TAX)
    st = S.state("SPY", SPECS[name].get("sig", "sma_2")) if name in SPECS and SPECS[name].get("mode", "slice") == "slice" else None
    w = window_extremes(net)
    return {"cagr_pre": head(pre, S.cash)["cagr"], "headline_net": head(net, S.cash), "lens": R13.lens(net, S.spy), "growth_10k": float(net.iloc[-1]), "window10": w,
            "dd_dotcom": window_dd(net, "dot-com"), "dd_gfc": window_dd(net, "GFC"), "dd_covid": window_dd(net, "COVID"),
            "dd_2022": window_mdd(net, "2022-01-01", "2022-12-31"),
            "switches_per_year": C13.switches_per_year(st) if st is not None else 0.0}


def spy_block(S: FS) -> dict:
    eq = S.curve("SPY")
    return {"cagr_pre": head(eq, S.cash)["cagr"], "headline_net": head(eq, S.cash), "lens": R13.lens(eq, S.spy), "growth_10k": float(eq.iloc[-1]), "window10": window_extremes(eq),
            "dd_dotcom": window_dd(eq, "dot-com"), "dd_gfc": window_dd(eq, "GFC"), "dd_covid": window_dd(eq, "COVID"), "dd_2022": window_mdd(eq, "2022-01-01", "2022-12-31"),
            "switches_per_year": 0.0}


# ---- the post's own numbers -------------------------------------------------------------------------
# The Results table of the post (1999-12-31 to 2026-09-30, 5 bps, after the 15% tax unless said): CAGR before tax, after tax, max drawdown, Sharpe, x SPY, $10k, worst and median
# 10-year CAGR, 2000-02, 2008, Covid and 2022 drawdowns, switches a year.
POST_ROWS = ("cagr_pre", "cagr_net", "max_drawdown", "sharpe", "wealth", "growth_10k", "worst10", "median10", "dd_dotcom", "dd_gfc", "dd_covid", "dd_2022", "switches")
POST = {"FINAL": (0.154, 0.142, -0.405, 0.70, 2.12, 350_000, 0.075, 0.152, -0.328, -0.401, -0.339, -0.220, 1.5),
        "R40_IEF": (0.156, 0.144, -0.406, 0.71, 2.17, 364_000, 0.078, 0.153, -0.334, -0.406, -0.339, -0.234, 1.5),
        "NOB": (0.135, 0.127, -0.477, 0.67, 1.55, 242_000, 0.068, 0.128, -0.270, -0.477, -0.371, -0.189, 0.0),
        "SPY": (0.083, 0.083, -0.551, 0.48, 1.00, 85_000, -0.018, 0.098, -0.474, -0.551, -0.337, -0.244, 0.0)}
POST_TOL = {"cagr_pre": "cagr", "cagr_net": "cagr", "max_drawdown": "max_drawdown", "sharpe": "sharpe", "wealth": "wealth", "worst10": "window_cagr", "median10": "window_cagr",
            "dd_dotcom": "max_drawdown", "dd_gfc": "max_drawdown", "dd_covid": "max_drawdown", "dd_2022": "max_drawdown", "switches": "switches_per_year"}


def block_value(b: dict, row: str) -> float:
    return {"cagr_pre": b["cagr_pre"], "cagr_net": b["headline_net"]["cagr"], "max_drawdown": b["headline_net"]["max_drawdown"], "sharpe": b["headline_net"]["sharpe_post"],
            "wealth": b["lens"]["wealth"], "growth_10k": b["growth_10k"], "worst10": b["window10"]["worst"], "median10": b["window10"]["median"], "dd_dotcom": b["dd_dotcom"],
            "dd_gfc": b["dd_gfc"], "dd_covid": b["dd_covid"], "dd_2022": b["dd_2022"], "switches": b["switches_per_year"]}[row]


def range_cell(cells: list, step: str, name: str, lo: float, hi: float, got: float | None, tol: float) -> None:
    """A parity cell for a number the post gives as a range: within when `got` lies in [lo - tol, hi + tol]."""
    ok = None if got is None else bool(lo - tol - 1e-9 <= got <= hi + tol + 1e-9)
    cells.append({"step": step, "cell": name, "post": (lo + hi) / 2, "rebuilt": None if got is None else float(got), "within": ok, "tolerance": (hi - lo) / 2 + tol})


def strict_extra(cells: list) -> list:
    """The re-check and gate cells that are inside their own tolerance (set in the code before the first run) but outside the registered one: 0.3 points for a CAGR or an edge (a range
    keeps its half width), 0.03 for a Sharpe. The registered tolerances are in `meta.yaml` (`parity.tolerance`)."""
    out = []
    for c in cells:
        if c["step"] not in ("recheck", "gates") or c["within"] is not True or c["rebuilt"] is None:
            continue
        name = c["cell"]
        if name.startswith("edge ") and "VT" not in name:
            tol = (0.071 - 0.062) / 2 + META["parity"]["tolerance"]["cagr"]
        elif "CAGR" in name or "edge" in name:
            tol = META["parity"]["tolerance"]["cagr"]
        elif "Sharpe" in name:
            tol = META["parity"]["tolerance"]["sharpe"]
        else:
            continue
        if abs(c["rebuilt"] - c["post"]) > tol + 1e-9:
            out.append({**c, "strict_tolerance": tol})
    return out


def parity_table(Pf: FS, cells: list) -> dict:
    """The post's Results table (four columns, thirteen rows) on the parity window, with a cell per number."""
    out = {}
    for col in POST:
        b = spy_block(Pf) if col == "SPY" else column_block(Pf, col)
        out[col] = b
        for row, post in zip(POST_ROWS, POST[col]):
            tol = 0.1 * post if row == "growth_10k" else TOL[POST_TOL[row]]
            R13.cell(cells, "table", f"{col}: {row}", post, block_value(b, row), tol)
    return out


# ---- exposure, switches, calendar years --------------------------------------------------------------
EXPOSURE = {"RSST": (1.0, 1.0, 0.0, 0.0), "JPFP": (1.0, 1.0, 0.0, 0.0), "GDE": (0.9, 0.0, 0.9, 0.0), "UPRO": (3.0, 0.0, 0.0, 0.0), "IEF": (0.0, 0.0, 0.0, 1.0)}


def look_through(weights: dict) -> dict:
    """What each $1 buys: S&P 500, trend, gold and Treasuries exposure and the gross total, from the funds' own look-through (RSST and JPFP 100% / 100%, GDE 90% / 90%, UPRO 3x)."""
    tot = np.sum([[w * e for e in EXPOSURE[f]] for f, w in weights.items()], axis=0)
    return {"spy": float(tot[0]), "trend": float(tot[1]), "gold": float(tot[2]), "treasuries": float(tot[3]), "gross": float(tot.sum())}


def slice_facts(Pf: FS, cells: list) -> dict:
    st = Pf.state("SPY", "sma_2")
    sw = st != st.shift(1)
    sw.iloc[0] = False
    years = (st.index[-1] - st.index[0]).days / 365.25
    on = {**BASE_F, "UPRO": 0.20}
    off = {**BASE_F, "IEF": 0.20}
    f = {"switches": int(sw.sum()), "years": years, "off_periods": int((sw & (st == 0)).sum()), "share_days_on": float(C13.position(st, 2).mean()),
         "exposure_on": look_through(on), "exposure_off": look_through(off)}
    R13.cell(cells, "slice", "switches", 40, f["switches"], 0)
    R13.cell(cells, "slice", "periods in IEF", 20, f["off_periods"], 0)
    R13.cell(cells, "slice", "share of days on UPRO", 0.75, f["share_days_on"], TOL["money_share"] / 2)
    for k, post in (("spy", 1.365), ("trend", 0.45), ("gold", 0.315), ("gross", 2.13)):
        R13.cell(cells, "slice", f"exposure on: {k}", post, f["exposure_on"][k], 0.005)
    for k, post in (("spy", 0.765), ("trend", 0.45), ("gold", 0.315), ("treasuries", 0.20), ("gross", 1.73)):
        R13.cell(cells, "slice", f"exposure off: {k}", post, f["exposure_off"][k], 0.005)
    return f


def years_ahead(Pf: FS, cells: list) -> dict:
    fin, spy = calendar_returns(Pf.curve("FINAL", tax=TAX)), calendar_returns(Pf.curve("SPY"))
    ahead = int((fin > spy).sum())
    out = {"years": int(len(fin)), "ahead": ahead, "by_year": {str(y): {"final": float(fin[y]), "spy": float(spy[y])} for y in fin.index}}
    R13.cell(cells, "years", "calendar years ahead of SPY (of 27)", 19, ahead, 0)
    for y, (pf, ps) in {2002: (-0.01, -0.22), 2008: (-0.21, -0.37), 2020: (0.34, 0.18), 2022: (-0.18, -0.18)}.items():
        R13.cell(cells, "years", f"{y} FINAL", pf, float(fin[y]), 0.02)
        R13.cell(cells, "years", f"{y} SPY", ps, float(spy[y]), 0.02)
    return out


# ---- the one bar -----------------------------------------------------------------------------------

def one_bar(S: FS, c: str, a: str, kind: str, ratio: float | None = None) -> dict:
    """C against A: the paired bootstrap of the CAGR, both maximum drawdowns, the CAGR gap and the verdict of the one bar."""
    ec, ea = S.curve(c, tax=TAX), S.curve(a, tax=TAX)
    boot = R13.cagr_bootstrap(ec, ea, BOOT["paths"], BOOT["mean_block_months"], SEED)
    hc, ha = head(ec, S.cash), head(ea, S.cash)
    return {"c": c, "a": a, "kind": kind, "p": boot["p_above"], "gap_median": boot["gap_median"], "cagr_c": hc["cagr"], "cagr_a": ha["cagr"], "cagr_gap": hc["cagr"] - ha["cagr"],
            "mdd_c": hc["max_drawdown"], "mdd_a": ha["max_drawdown"], "mdd_gap": hc["max_drawdown"] - ha["max_drawdown"], "switch_ratio": ratio,
            "verdict": C.verdict(boot["p_above"], hc["max_drawdown"], ha["max_drawdown"], kind, ratio)}


def decisions_block(S: FS, t0: float) -> dict:
    out = {}
    sw = lambda sig: C13.switches_per_year(S.state("SPY", sig))  # noqa: E731
    for k, name, c, a, kind in DECISIONS:
        ratio = sw("sma_2") / sw("sma") if k == "6" else None
        r = one_bar(S, c, a, kind, ratio)
        out[k] = {"name": name, **r, "registered": REGISTERED[k]}
    out["identity_rsst45_final"] = float((S.curve("RSST45") / S.curve("FINAL") - 1).abs().max())
    tick("decisions", t0)
    return out


def hunt_block(S: FS, t0: float) -> dict:
    out = {}
    for n in HUNT:
        r = one_bar(S, "FINAL", n, "growth")
        out[n] = {**r, "headline_net": head(S.curve(n, tax=TAX), S.cash), "covid": window_mdd(S.curve(n, tax=TAX), *BARS["stress"]["COVID"])}
    out["_counts"] = {v: sum(1 for n in HUNT if out[n]["verdict"] == v) for v in C.VERDICTS}
    tick("hunt", t0)
    return out


def bug_block(funds: pd.DataFrame, px: pd.DataFrame, lev: float, parity: bool) -> dict:
    """Decision 7: the signal computed on the panel only (it starts counting on the first session) against the full history, on FINAL and on the 40/40/20 -> T-bills."""
    f = funds.loc[:PARITY_END] if parity else funds
    f = f / f.iloc[0]
    fixed, bugged = FS("fixed", f, px, False, lev), FS("bugged", f, px, True, lev)
    out = {}
    for n in ("FINAL", "R40_TBILL"):
        a, b = head(fixed.curve(n, tax=TAX), fixed.cash), head(bugged.curve(n, tax=TAX), bugged.cash)
        out[n] = {"fixed": a, "bugged": b, "cagr_gain": b["cagr"] - a["cagr"], "state_bugged_first_on": str(bugged.state("SPY", "sma_2").pipe(lambda s: s[s == 1].index[0]).date()),
                  "state_fixed_first_on": str(fixed.state("SPY", "sma_2").pipe(lambda s: s[s == 1].index[0]).date())}
    return out


# ---- the cited decisions ----------------------------------------------------------------------------

def cited_block() -> dict:
    return {k: {kk: C.cited(v["study"], key) for kk, key in v["keys"].items()} for k, v in META["cited"].items()}


# ---- the portfolio, robustness, the re-check --------------------------------------------------------

def robustness(S: FS) -> dict:
    out = {"base": {"pre": head(S.curve("FINAL"), S.cash), "net": head(S.curve("FINAL", tax=TAX), S.cash)}}
    for m in META["costs"]["stress"]:
        out[f"cost_{m}x"] = {"pre": head(S.curve("FINAL", cost=COST * m), S.cash), "net": head(S.curve("FINAL", cost=COST * m, tax=TAX), S.cash)}
    out["one_session_later"] = {"pre": head(S.curve("FINAL", lag=2), S.cash), "net": head(S.curve("FINAL", lag=2, tax=TAX), S.cash)}
    out["yearly_rebalance"] = {"pre": head(S.curve("HUNT_H5"), S.cash), "net": head(S.curve("HUNT_H5", tax=TAX), S.cash)}
    spy = S.curve("SPY")
    fin = S.curve("FINAL", tax=TAX)
    out["sub_periods"] = {}
    for name, (a, b) in {"2000s": ("2000-01-01", "2009-12-31"), "2010s": ("2010-01-01", "2019-12-31"), "2020s": ("2020-01-01", None)}.items():
        e, bm = fin.loc[a:b], spy.loc[a:b]
        he, hb = head(e, S.cash), head(bm, S.cash)
        out["sub_periods"][name] = {**he, "cagr_gap": he["cagr"] - hb["cagr"], "drawdown_gap": he["max_drawdown"] - hb["max_drawdown"], "spy": hb}
    return out


def edge(eq: pd.Series, spy: pd.Series) -> dict:
    """CAGR of a curve and of SPY on the same dates and the gap, the maximum drawdowns and their gap."""
    a, b = cagr_of(eq), cagr_of(spy)
    return {"cagr": a, "spy_cagr": b, "edge": a - b, "max_drawdown": mdd_of(eq), "spy_max_drawdown": mdd_of(spy), "drawdown_gap": mdd_of(eq) - mdd_of(spy)}


def ex_year(eq: pd.Series, spy: pd.Series, year: int) -> dict:
    """The CAGR gap over SPY with the monthly returns of calendar `year` dropped from both curves (months chained)."""
    pos = C13.month_end_positions(eq.index)
    months = eq.index[pos][1:]
    keep = months.year != year

    def chained(x: pd.Series) -> float:
        lv = x.to_numpy(float)[pos]
        r = lv[1:] / lv[:-1] - 1
        return float(np.prod(1 + r[keep]) ** (12 / keep.sum()) - 1)

    a, b = chained(eq), chained(spy)
    return {"cagr": a, "spy_cagr": b, "edge": a - b}


def scenario_funds(base: pd.DataFrame, px: pd.DataFrame, cpi_cagr: float, kind: str) -> pd.DataFrame:
    """The 013 fund frame under a stress: `gold_real` (the gold leg of GDE at -9.1% a year over the CPI) or `co_fall` (gold and the trend leg fall 0.3 x SPY on every day SPY is
    10% down over 21 sessions) or `co_fall_zero` (that, then every premium at zero: study static-leverage/003's `haircut` at level 0)."""
    idx = base.index
    r = base.pct_change().fillna(0.0)
    gld = px["GLDSIM"].dropna().pct_change().reindex(idx).fillna(0.0)
    spy, cash, rsst, gde = r["SPY"], r["TBILL"], r["RSST"], r["GDE"]
    f = r.copy()
    g_new = gld
    if kind == "gold_real":
        g_new = C.retarget_drift(gld.iloc[1:], C.real_drift_log(BARS["gold_real_drift"], cpi_cagr)).reindex(idx).fillna(0.0)
        f["GDE"] = C.rebuilt_gde(gde, gld, g_new)
    else:
        days = C.co_fall_days(spy, BARS["co_fall"]["over_sessions"], BARS["co_fall"]["spy_drop"])
        g_new = C.co_fall(gld, spy, days, BARS["co_fall"]["beta"])
        leg = C.trend_leg(rsst, spy, cash)
        f["GDE"] = C.rebuilt_gde(gde, gld, g_new)
        f["RSST"] = rsst + (C.co_fall(leg, spy, days, BARS["co_fall"]["beta"]) - leg)
    lv = (1 + f).cumprod()
    lv.iloc[0] = 1.0
    lv = lv.reindex(columns=base.columns)
    if kind == "co_fall_zero":
        aux = pd.DataFrame({"GLDSIM": C.levels(g_new), "TLTSIM": px["TLTSIM"].reindex(idx).ffill(), "CASHX": px["CASHX"].reindex(idx).ffill()})
        lv = C7.haircut(lv, aux / aux.iloc[0], 0.0, cpi_cagr)[0]
    return lv


def long_funds(px: pd.DataFrame, start: str, end: str | None, k: float) -> pd.DataFrame:
    """The long history: SPY, T-bills, UPRO and IEF of study return-stacking/004's `long_frame`, GDE (the real fund on GDESIM), and RSST = JPFP = SPY + k x (MF - CASHX), MF = KMLMSIM until
    2000-01-03 and DBMFSIM after (`k` 0: no trend leg), from the first session on or after `start`, rebased to 1."""
    lf = C13.long_frame(px, upro_er=True)
    spy_r, cash_r = lf["SPY"].pct_change(), lf["CASH"].pct_change()
    kml, dbmf = px["KMLMSIM"].dropna().pct_change().reindex(lf.index), px["DBMFSIM"].dropna().pct_change().reindex(lf.index)
    mf = kml.where(lf.index <= pd.Timestamp("2000-01-03"), dbmf)
    rsst = C.levels(spy_r.fillna(0.0) + k * (mf - cash_r).fillna(0.0))
    gde = P3.splice(px["GDE"].dropna(), px["GDESIM"].dropna().pct_change()).reindex(lf.index).ffill()
    f = pd.DataFrame({"SPY": lf["SPY"], "TBILL": lf["CASH"], "RSST": rsst, "JPFP": rsst, "GDE": gde, "UPRO": lf["UPRO"], "IEF": lf["IEF"]})
    f = f.loc[start:end].dropna()
    return f / f.iloc[0]


def window_edges(S: FS) -> dict:
    """The edge of FINAL (after tax) over SPY in the full window of `S`, from 2003, to 2019, to 2021 and without 2008."""
    fin, spy = S.curve("FINAL", tax=TAX), S.curve("SPY")
    out = {"full": edge(fin, spy)}
    s03 = S.sliced(BARS["windows_recheck"]["start_2003"])
    out["start_2003"] = edge(s03.curve("FINAL", tax=TAX), s03.curve("SPY"))
    for tag in ("end_2019", "end_2021"):
        cut = pd.Timestamp(BARS["windows_recheck"][tag])
        a, b = fin.loc[:cut], spy.loc[:cut]
        out[tag] = edge(a / a.iloc[0], b / b.iloc[0])
    out["without_2008"] = ex_year(fin, spy, 2008)
    edges = [out[k]["edge"] for k in ("start_2003", "end_2019", "end_2021", "without_2008")]
    out["edge_range"] = [min(edges), max(edges)]
    return out


def parity_frame(frame: pd.DataFrame, px: pd.DataFrame, lev: float, tag: str) -> FS:
    """`frame` cut at the end of the post's window and rebased, as a setup: the re-check cells that the post prints are compared on its window, not on the base one."""
    f = frame.loc[:PARITY_END]
    return FS(tag, f / f.iloc[0], px, False, lev)


def recheck(S: FS, Pf: FS, funds: pd.DataFrame, px: pd.DataFrame, cpi_cagr: float, lev: float, cells: list, t0: float) -> dict:
    """The re-check scenarios on FINAL: the windows, the long simulations, the global index, the gold at -9.1% real, the co-fall of gold and trend, SPY levered to the volatility.
    The base window is what the report shows; the cells compared with the post are computed on its window (`Pf`) and listed under `*_parity`."""
    fin, spy = S.curve("FINAL", tax=TAX), S.curve("SPY")
    out = {"windows": window_edges(S), "windows_parity": window_edges(Pf)}
    for k in ("start_2003", "end_2019", "end_2021", "without_2008"):
        range_cell(cells, "recheck", f"edge {k}", 0.062, 0.071, out["windows_parity"][k]["edge"], 0.01)
    tick("recheck windows", t0)

    out["long"] = {}
    for tag, start, end, k in (("sim_1988_2026", "1987-12-31", None, 1.0), ("sim_1988_2026_parity", "1987-12-31", PARITY_END, 1.0), ("no_trend_1970_1999", "1970-01-02", "1999-12-31", 0.0),
                               ("half_trend_1988_1999", "1987-12-31", "1999-12-31", 0.5), ("full_trend_1988_1999", "1987-12-31", "1999-12-31", 1.0)):
        L = FS(tag, long_funds(px, start, end, k), px, False, lev)
        e = edge(L.curve("FINAL", tax=TAX), L.curve("SPY"))
        e["window"] = [str(L.idx[0].date()), str(L.idx[-1].date())]
        out["long"][tag] = {**e, "headline_net": head(L.curve("FINAL", tax=TAX), L.cash), "headline_pre": head(L.curve("FINAL"), L.cash)}
    R13.cell(cells, "recheck", "long simulation 1988-2026: CAGR", 0.1649, out["long"]["sim_1988_2026_parity"]["cagr"], 0.01)
    R13.cell(cells, "recheck", "long simulation 1988-2026: max drawdown", -0.416, out["long"]["sim_1988_2026_parity"]["max_drawdown"], TOL["max_drawdown"])
    R13.cell(cells, "recheck", "1970-99 without trend: edge", 0.018, out["long"]["no_trend_1970_1999"]["edge"], 0.01)
    R13.cell(cells, "recheck", "1988-99 half trend leg: edge", 0.020, out["long"]["half_trend_1988_1999"]["edge"], 0.01)
    R13.cell(cells, "recheck", "1988-99 full trend leg: edge", 0.051, out["long"]["full_trend_1988_1999"]["edge"], 0.01)
    tick("recheck long", t0)

    vt = C.load_008().load_004().build_vt(px, float(yaml.safe_load((STUDY.parents[1] / "static-leverage/004-ex-us-rolling-windows" / "meta.yaml").read_text())["datasets"]["vt_proxy"]["us_weight"]))
    vt_all = vt
    vt = vt.reindex(S.idx).ffill()
    vt = vt / vt.iloc[0]
    out["vt"] = {"vt_cagr": cagr_of(vt), "edge_vs_vt": cagr_of(fin) - cagr_of(vt), "vt_max_drawdown": mdd_of(vt), "spy_edge_vs_vt": cagr_of(spy) - cagr_of(vt)}
    vp = vt_all.reindex(Pf.idx).ffill()
    vp = vp / vp.iloc[0]
    out["vt"]["edge_vs_vt_parity"] = cagr_of(Pf.curve("FINAL", tax=TAX)) - cagr_of(vp)
    R13.cell(cells, "recheck", "edge over VT", 0.082, out["vt"]["edge_vs_vt_parity"], 0.01)

    out["scenarios"], out["scenarios_parity"] = {}, {}
    for kind in ("gold_real", "co_fall", "co_fall_zero"):
        frame = extended(scenario_funds(funds_base(funds), px, cpi_cagr, kind), px, META["costs"]["er"]["JPFP"])[0]
        for key, F in (("scenarios", FS(kind, frame, px, False, lev)), ("scenarios_parity", parity_frame(frame, px, lev, kind + "_parity"))):
            out[key][kind] = {**edge(F.curve("FINAL", tax=TAX), F.curve("SPY")), "headline_net": head(F.curve("FINAL", tax=TAX), F.cash)}
    sp = out["scenarios_parity"]
    R13.cell(cells, "recheck", "gold at -9.1% real: CAGR", 0.085, sp["gold_real"]["cagr"], 0.01)
    R13.cell(cells, "recheck", "gold at -9.1% real: max drawdown", -0.46, sp["gold_real"]["max_drawdown"], TOL["max_drawdown"])
    range_cell(cells, "recheck", "co-fall: max drawdown", -0.51, -0.49, min(sp[k]["max_drawdown"] for k in ("co_fall", "co_fall_zero")), TOL["max_drawdown"])
    tick("recheck scenarios", t0)

    pre, lv = S.curve("FINAL"), S.curve("SPY_LEV")
    boot = R13.cagr_bootstrap(pre, lv, BOOT["paths"], BOOT["mean_block_months"], SEED)
    out["levered_spy"] = {"leverage": lev, "levered": head(lv, S.cash), "final_pre": head(pre, S.cash), "p_final_above": boot["p_above"],
                          "levered_parity": head(Pf.curve("SPY_LEV"), Pf.cash), "final_pre_parity": head(Pf.curve("FINAL"), Pf.cash)}
    R13.cell(cells, "recheck", "SPY levered: CAGR", 0.091, out["levered_spy"]["levered_parity"]["cagr"], 0.01)
    R13.cell(cells, "recheck", "SPY levered: max drawdown", -0.61, out["levered_spy"]["levered_parity"]["max_drawdown"], TOL["max_drawdown"])
    return out


def funds_base(funds: pd.DataFrame) -> pd.DataFrame:
    """Study return-stacking/004's own columns of an extended frame (the stresses rebuild the extra columns afterwards)."""
    return funds[[c for c in funds.columns if c not in ("JPFP", "JPFP_PX", "RSIT", "GLD", "TLT", "DBMF", "KMLM", "RSST_SW", "JPFP_SW", "GDE_SW")]]


# ---- the whole series --------------------------------------------------------------------------------

def ir_block(active: pd.Series, n_series: int, post_n: int, family_n: int) -> dict:
    """The information ratio of a daily active return, its t, the largest n of independent trials at which it is still significant and the deflated p at three n."""
    ir = C.ir_stats(active)
    m = (1 + active).groupby(active.index.to_period("M")).prod() - 1
    return {"ir": ir["ir"], "t": ir["t"], "years": ir["years"], "ir_monthly": float(m.mean() / m.std(ddof=1) * np.sqrt(12)), "t_monthly": float(m.mean() / m.std(ddof=1) * np.sqrt(len(m))), "max_trials_significant": C.max_trials_significant(active),
            "dsr_p_series": dsr(active, n_series)["p_value"], "dsr_p_post_n": dsr(active, post_n)["p_value"], "dsr_p_family": dsr(active, family_n)["p_value"]}


def series_block(S: FS, Pf: FS) -> dict:
    """The edge over SPY with every trial of the series counted. The headline reading is before tax (the post's convention: its gates and its IR of 0.63 read the pre-tax curve);
    the after-tax reading is beside it. Each gives the information ratio, its t, the largest n at which it is still significant and the deflated p at the series' n."""
    spy = S.curve("SPY").pct_change().dropna()
    rows = VALIDATION["dsr"]["ledger_rows"]
    fam = {f: trials.family_n(f, rows=rows) for f in VALIDATION["series_families"]}
    n_series = int(sum(fam.values()))
    args = (n_series, BARS["h14"]["post_n"], fam["stack-final-portfolio"])
    out = ir_block(S.curve("FINAL").pct_change().dropna() - spy, *args)
    out["after_tax"] = ir_block(S.curve("FINAL", tax=TAX).pct_change().dropna() - spy, *args)
    out["parity_window"] = ir_block(Pf.curve("FINAL").pct_change().dropna() - Pf.curve("SPY").pct_change().dropna(), *args)
    return {**out, "convention": "before tax (the post's: its gates and its IR read the pre-tax curve)", "families": fam, "n_series": n_series}


def gates_block(S: FS, names: tuple, t0: float) -> dict:
    cfg = {k: v for k, v in VALIDATION.items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
    mat = np.column_stack([S.curve(n).pct_change().fillna(0.0).to_numpy() for n in names])
    g = run_gates(S.curve("FINAL"), config=cfg, seed=SEED, rerun=lambda m: S.curve("FINAL", cost=COST * m), pbo_returns=mat)
    tick("gates", t0)
    return {"passes": g["passes"], "overall_pass": all(g["passes"].get(x, False) for x in REQUIRED), "detail": g["gates"], "pbo_configs": list(names)}


def relative_block(S: FS) -> dict:
    out = {}
    spy = S.curve("SPY")
    for n in ("FINAL", "R40_IEF", "NOB"):
        eq = S.curve(n, tax=TAX)
        out[n] = {"relative": relative_summary(relative_equity(eq, spy), warmup=BARS["warmup"]), "telltale": {str(h): telltale(windows(eq, spy, h, warmup=BARS["warmup"]), h) for h in (5, 10)}}
    return out


# ---- the trend legs and the live drawdowns ----------------------------------------------------------

def trend_block(px: pd.DataFrame, cells: list) -> dict:
    """The trend legs of JPFP and MATE against RSST's, daily and weekly, with Fisher intervals (the post's window 2026-05-28 to 2026-10-23, and every common session)."""
    cfg = BARS["trend_legs"]
    r = {c: px[c].dropna().pct_change() for c in ("SPYSIM", "CASHX", "RSST", "JPFP", "MATE")}
    legs = {c: C.trend_leg(r[c], r["SPYSIM"], r["CASHX"]) for c in ("RSST", "JPFP", "MATE")}
    out = {}
    for tag, (a, b) in (("parity", (str(cfg["window_parity"][0]), str(cfg["window_parity"][1]))), ("all", (None, None))):
        out[tag] = {}
        for fund in cfg["funds"]:
            x, y = legs[fund].loc[a:b], legs["RSST"].loc[a:b]
            out[tag][fund] = {"weekly": C.corr_ci(x, y, True), "daily": C.corr_ci(x, y, False)}
    p = out["parity"]
    for fund, (w, d) in {"JPFP": (0.44, 0.57), "MATE": (0.67, 0.62)}.items():
        R13.cell(cells, "trend legs", f"{fund} weekly correlation with RSST", w, p[fund]["weekly"]["corr"], 0.10)
        R13.cell(cells, "trend legs", f"{fund} daily correlation with RSST", d, p[fund]["daily"]["corr"], 0.10)
    R13.cell(cells, "trend legs", "JPFP weekly interval, low", 0.01, p["JPFP"]["weekly"]["low"], 0.10)
    R13.cell(cells, "trend legs", "JPFP weekly interval, high", 0.73, p["JPFP"]["weekly"]["high"], 0.10)
    return out


def live_drawdowns(px: pd.DataFrame) -> dict:
    """The real-fund drawdowns the comment of laurenthu asks for: GDE since 2022-03-17 and in 2026, RSST in the first four months of 2025, on daily and on monthly closes."""
    out = {}
    for name, (a, b) in BARS["live_drawdowns"].items():
        fund = name.split("_")[0]
        x = px[fund].dropna().loc[str(a):str(b)]
        m = x.resample("ME").last()
        out[name] = {"window": [str(x.index[0].date()), str(x.index[-1].date())], "daily": mdd_of(x), "monthly": mdd_of(m),
                     "end_vs_peak": float(x.iloc[-1] / x.cummax().iloc[-1] - 1), "peak_to_end": float(x.iloc[-1] / x.iloc[0] - 1)}
    gde = px["GDE"].dropna()
    out["GDE_since_launch"] = {"max_drawdown": mdd_of(gde), "first": str(gde.index[0].date())}
    return out


# ---- the hypotheses ----------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    """The fourteen registered bars, each with what was measured and whether it passed (read from the summary only)."""
    b, d, out = BARS, s["decisions"], {}

    def by(k: str) -> dict:
        return {"verdict": d[k]["verdict"], "p": d[k]["p"], "cagr_gap": d[k]["cagr_gap"], "mdd_gap": d[k]["mdd_gap"]}

    for h, k, want in (("H1", "1", b["h1"]["verdict"]), ("H2", "2", b["h2"]["verdict"]), ("H3", "3", b["h3"]["verdict"]), ("H5a", "5a", b["h5a"]["verdict"]), ("H5b", "5b", b["h5b"]["verdict"]),
                       ("H6", "6", b["h6"]["verdict"]), ("H12", "12", b["h12"]["verdict"])):
        out[h] = {**by(k), "registered": want, "pass": bool(d[k]["verdict"] == want)}
    c4 = s["cited"]["d4"]
    gap = c4["nob_after_tax_cagr"]["value"] - c4["c1_after_tax_cagr"]["value"]
    out["H4"] = {"nob_minus_c1": gap, "pbo": c4["pbo_10_blocks"]["value"], "pass": bool(gap >= b["h4"]["c1_below_nob_min"] and c4["pbo_10_blocks"]["value"] >= b["h4"]["pbo_min"])}
    bug = s["bug"]["base"]["FINAL"]["cagr_gain"]
    out["H7"] = {"cagr_gain": bug, "pass": bool(b["h7"]["cagr_gain_min"] <= bug <= b["h7"]["cagr_gain_max"])}
    cnt = s["hunt"]["_counts"]
    out["H8"] = {"counts": cnt, "cells": sum(cnt.values()), "pass": bool(cnt["undoes"] <= b["h8"]["undoes_max"] and sum(cnt.values()) == b["h8"]["cells"])}
    out["H9"] = {**by("9"), "registered": f"not {b['h9']['verdict_not']}", "pass": bool(d["9"]["verdict"] != b["h9"]["verdict_not"])}
    c10 = s["cited"]["d10"]
    rc = [v for u in c10["rc_and_spa"]["value"].values() for key, v in u.items() if key.startswith("rc_")]
    spa = [v for u in c10["rc_and_spa"]["value"].values() for key, v in u.items() if key.startswith("spa_")]
    out["H10"] = {"rc_p_min": min(rc), "spa_p_min": min(spa), "spa_below_005": int(sum(v < 0.05 for v in spa)), "anchor_gap": c10["anchor_gap_sma200_2"]["value"],
                  "pass": bool(min(rc) >= b["h10"]["rc_p_min"] and c10["anchor_gap_sma200_2"]["value"] <= b["h10"]["anchor_gap_max"])}
    out["H11"] = {"G40": by("11a"), "G30": by("11b"), "pass": bool(d["11a"]["verdict"] == b["h11"]["verdict"] and d["11b"]["verdict"] == b["h11"]["verdict"])}
    f, sp = s["portfolio"]["FINAL"], s["portfolio"]["SPY"]
    out["H13"] = {"cagr": f["headline_net"]["cagr"], "spy_cagr": sp["headline_net"]["cagr"], "max_drawdown": f["headline_net"]["max_drawdown"], "spy_max_drawdown": sp["headline_net"]["max_drawdown"],
                  "wealth": f["lens"]["wealth"], "pass": bool(f["headline_net"]["cagr"] > sp["headline_net"]["cagr"] and f["headline_net"]["max_drawdown"] > sp["headline_net"]["max_drawdown"]
                                                           and f["lens"]["wealth"] >= b["h13"]["wealth_min"])}
    out["H14"] = {"ir": s["series"]["ir"], "t": s["series"]["t"], "n_series": s["series"]["n_series"], "p": s["series"]["dsr_p_series"],
                  "max_trials_significant": s["series"]["max_trials_significant"], "pass": bool(s["series"]["dsr_p_series"] > b["h14"]["p_max_established"])}
    return dict(sorted(out.items(), key=lambda kv: (int("".join(c for c in kv[0] if c.isdigit())), kv[0])))


def verdicts(s: dict) -> dict:
    return {k: v["pass"] for k, v in hypotheses(s).items()}


# ---- run -------------------------------------------------------------------------------------------

def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = load_prices(META["datasets"]["tickers"])
    mom = store.read("factor", "MOM") / 100
    S13, _, _, info = R13.build(px, mom)
    funds, extra_info = extended(S13.funds, px, META["costs"]["er"]["JPFP"])
    cpi_cagr = info["cpi_cagr"]
    t0 = tick("funds ready", t0)
    S = FS("base", funds, px)
    fin_net = S.curve("FINAL", tax=TAX)
    lev = float(fin_net.pct_change().std() / S.spy.pct_change().std())
    S.lev = lev
    fp = funds.loc[:PARITY_END]
    Pf = FS("parity", fp / fp.iloc[0], px, False, lev)
    cells: list = []
    parity = parity_table(Pf, cells)
    facts = slice_facts(Pf, cells)
    yrs = years_ahead(Pf, cells)
    t0 = tick("parity", t0)
    spy_b = spy_block(S)
    portfolio = {n: column_block(S, n) for n in ("FINAL", "R40_IEF", "NOB", "FINAL_TBILL", "FINAL_PX")}
    portfolio["SPY"] = spy_b
    dec = decisions_block(S, t0)
    hunt = hunt_block(S, t0)
    bug = {"base": bug_block(funds, px, lev, False), "parity": bug_block(funds, px, lev, True)}
    R13.cell(cells, "bug", "40/40/20 -> T-bills, bugged signal, after tax (parity window)", 0.144, bug["parity"]["R40_TBILL"]["bugged"]["cagr"], TOL["cagr"])
    R13.cell(cells, "bug", "40/40/20 -> T-bills, corrected, after tax (parity window)", 0.1407, bug["parity"]["R40_TBILL"]["fixed"]["cagr"], TOL["cagr"])
    t0 = tick("bug", t0)
    cited = cited_block()
    rob = robustness(S)
    rec = recheck(S, Pf, funds, px, cpi_cagr, lev, cells, t0)
    names = tuple(n for n in (*PORTFOLIO_TRIALS, *HUNT))
    gates = gates_block(S, names, t0)
    g = gates["detail"]
    R13.cell(cells, "gates", "PBO", 0.25, g["pbo"]["pbo"], 0.15)
    R13.cell(cells, "gates", "walk-forward positive blocks", 7, g["walk_forward"]["positive_windows"], 1)
    R13.cell(cells, "gates", "bootstrap Sharpe interval, low", 0.26, g["bootstrap"]["ci_low"], 0.10)
    rob_parity = robustness(Pf)
    R13.cell(cells, "gates", "3x costs, CAGR after tax", 0.141, rob_parity["cost_3x"]["net"]["cagr"], TOL["cagr"])
    ser = series_block(S, Pf)
    R13.cell(cells, "series", "information ratio against SPY (monthly, before tax, parity window)", 0.63, ser["parity_window"]["ir_monthly"], 0.10)
    R13.cell(cells, "series", "t of the information ratio (monthly, before tax, parity window)", 3.3, ser["parity_window"]["t_monthly"], 0.5)
    R13.cell(cells, "series", "largest n still significant (before tax, parity window)", 59, ser["parity_window"]["max_trials_significant"], 30)
    rel = relative_block(S)
    trend = trend_block(px, cells)
    live = live_drawdowns(px)
    outside = [c for c in cells if c["within"] is False]
    strict = strict_extra(cells)
    summary = {"window": info["window"], "data": {**{k: v for k, v in info.items() if k != "window"}, **extra_info, "jpfp_er_rule_dbmf": C7.load_005().er_rule(px["DBMF"].dropna(), px["DBMFSIM"].dropna(), META["costs"]["er"]["DBMF"])},
               "trials": {"registered": META["n_trials"], "counted": len(PORTFOLIO_TRIALS) + len(HUNT), "family": META["n_trials_family"],
                          "ledger_family": trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])},
               "parity": {"n": len(cells), "within": sum(c["within"] is True for c in cells), "outside": len(outside), "strict_extra_outside": strict, "cells": cells, "window": [str(Pf.idx[0].date()), str(Pf.idx[-1].date())]},
               "parity_table": parity, "slice": facts, "years": yrs, "portfolio": portfolio, "decisions": dec, "hunt": hunt, "bug": bug, "cited": cited, "robustness": rob, "robustness_parity": {"cost_3x": rob_parity["cost_3x"]}, "recheck": rec,
               "series": ser, "gates": gates, "relative": rel, "trend_legs": trend, "live": live}
    summary["hypotheses"] = hypotheses(summary)
    summary["verdicts"] = {k: v["pass"] for k, v in summary["hypotheses"].items()}
    tick("done", t0)
    return summary, {"S": S, "Pf": Pf, "dec": dec}


# ---- tables ----------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def tb(rows: list, cols: list) -> str:
    return markdown_table(rows, cols)


def t_parity_table(s: dict) -> str:
    rows = []
    for row, label in zip(POST_ROWS, ("CAGR before tax", "CAGR after tax", "Max drawdown after tax", "Sharpe after tax", "x SPY's wealth (rolling 3-20y)", "$10k became", "Worst 10-year CAGR",
                                      "Median 10-year CAGR", "2000-02 drawdown", "2008 drawdown", "Covid drawdown", "2022 drawdown", "Switches per year")):
        r = {"row": label}
        for col in POST:
            v = block_value(s["parity_table"][col], row)
            post = POST[col][POST_ROWS.index(row)]
            fmt = (lambda x: f"{x:,.0f}") if row == "growth_10k" else (lambda x: f"{x:.2f}") if row in ("sharpe", "wealth") else (lambda x: f"{x:.1f}") if row == "switches" else pc
            r[col] = f"{fmt(post)} -> {fmt(v)}"
        rows.append(r)
    return tb(rows, ["row", *POST])


def t_parity(s: dict) -> str:
    by = {}
    for c in s["parity"]["cells"]:
        b = by.setdefault(c["step"], [0, 0])
        b[0] += c["within"] is True
        b[1] += 1
    rows = [{"group": k, "cells": v[1], "within the tolerance": v[0], "outside": v[1] - v[0]} for k, v in by.items()]
    rows.append({"group": "all", "cells": s["parity"]["n"], "within the tolerance": s["parity"]["within"], "outside": s["parity"]["outside"]})
    return tb(rows, ["group", "cells", "within the tolerance", "outside"])


def t_parity_outside(s: dict) -> str:
    rows = [{"group": c["step"], "cell": c["cell"], "post": f"{c['post']:.4g}", "rebuilt": f"{c['rebuilt']:.4g}", "tolerance": f"{c['tolerance']:.3g}"} for c in s["parity"]["cells"] if c["within"] is False]
    return tb(rows, ["group", "cell", "post", "rebuilt", "tolerance"])


def t_parity_strict(s: dict) -> str:
    rows = [{"group": c["step"], "cell": c["cell"], "post": f"{c['post']:.4g}", "rebuilt": f"{c['rebuilt']:.4g}", "registered tolerance": f"{c['strict_tolerance']:.3g}"} for c in s["parity"]["strict_extra_outside"]]
    return tb(rows, ["group", "cell", "post", "rebuilt", "registered tolerance"])


def t_final(s: dict) -> str:
    rows = []
    for n in ("FINAL", "R40_IEF", "NOB", "FINAL_TBILL", "FINAL_PX", "SPY"):
        b = s["portfolio"][n]
        rows.append({"portfolio": LABEL.get(n, n) if n != "FINAL_TBILL" else "FINAL, exit T-bills", "CAGR before tax": pc(b["cagr_pre"]), "CAGR after tax": pc(b["headline_net"]["cagr"]),
                     "Max DD": pc(b["headline_net"]["max_drawdown"]), "Sharpe": f"{b['headline_net']['sharpe_post']:.2f}", "x SPY": f"{b['lens']['wealth']:.2f}", "$10k": f"{b['growth_10k']:,.0f}",
                     "worst / median 10y": f"{pc(b['window10']['worst'])} / {pc(b['window10']['median'])}", "Covid": pc(b["dd_covid"]), "2022": pc(b["dd_2022"]), "switches/yr": f"{b['switches_per_year']:.1f}"})
    return tb(rows, list(rows[0]))


def t_decisions(s: dict) -> str:
    rows = []
    for k, v in s["decisions"].items():
        if k == "identity_rsst45_final":
            continue
        rows.append({"#": k, "decision": v["name"], "C": LABEL[v["c"]], "against A": LABEL[v["a"]], "P(CAGR C > A)": f"{v['p']:.3f}", "dCAGR (pp)": f"{v['cagr_gap'] * 100:+.2f}",
                     "dMaxDD (pp)": f"{v['mdd_gap'] * 100:+.1f}", "verdict": v["verdict"], "registered": v["registered"]})
    return tb(rows, list(rows[0]))


def t_hunt(s: dict) -> str:
    rows = [{"cell": LABEL[n], "P(CAGR FINAL > cell)": f"{v['p']:.3f}", "cell CAGR": pc(v["cagr_a"]), "cell Max DD": pc(v["mdd_a"]), "dCAGR FINAL - cell (pp)": f"{v['cagr_gap'] * 100:+.2f}",
             "dMaxDD (pp)": f"{v['mdd_gap'] * 100:+.1f}", "Covid": pc(v["covid"]), "verdict": v["verdict"]} for n, v in s["hunt"].items() if n != "_counts"]
    return tb(rows, list(rows[0]))


def t_bug(s: dict) -> str:
    rows = []
    for win in ("base", "parity"):
        for n, v in s["bug"][win].items():
            rows.append({"window": win, "portfolio": LABEL[n], "corrected": pc(v["fixed"]["cagr"], 2), "bugged": pc(v["bugged"]["cagr"], 2), "gain from the bug (pp)": f"{v['cagr_gain'] * 100:+.2f}",
                         "first day on (corrected / bugged)": f"{v['state_fixed_first_on']} / {v['state_bugged_first_on']}"})
    return tb(rows, list(rows[0]))


def t_cited(s: dict) -> str:
    rows = [{"decision": k, "number": kk, "value": f"{v['value']:.4g}" if isinstance(v["value"], (int, float)) else "(table, see summary)", "source": v["source"].replace("studies/", "").replace("/results/summary.json", "")}
            for k, d in s["cited"].items() for kk, v in d.items() if kk != "rc_and_spa"]
    return tb(rows, list(rows[0]))


def t_recheck(s: dict) -> str:
    r = s["recheck"]
    rows = [{"scenario": f"{k.replace('_', ' ')}", "FINAL CAGR": pc(v["cagr"]), "SPY CAGR": pc(v["spy_cagr"]), "edge (pp)": f"{v['edge'] * 100:+.1f}",
             "FINAL max DD": pc(v.get("max_drawdown")), "SPY max DD": pc(v.get("spy_max_drawdown"))} for k, v in r["windows"].items() if k != "edge_range"]
    rows += [{"scenario": k.replace("_", " "), "FINAL CAGR": pc(v["cagr"]), "SPY CAGR": pc(v["spy_cagr"]), "edge (pp)": f"{v['edge'] * 100:+.1f}", "FINAL max DD": pc(v["max_drawdown"]),
              "SPY max DD": pc(v["spy_max_drawdown"])} for k, v in r["long"].items()]
    rows += [{"scenario": k.replace("_", " "), "FINAL CAGR": pc(v["cagr"]), "SPY CAGR": pc(v["spy_cagr"]), "edge (pp)": f"{v['edge'] * 100:+.1f}", "FINAL max DD": pc(v["max_drawdown"]),
              "SPY max DD": pc(v["spy_max_drawdown"])} for k, v in r["scenarios"].items()]
    return tb(rows, list(rows[0]))


def t_series(s: dict) -> str:
    x = s["series"]
    rows = []
    for tag, v in (("before tax, base window to 2026-11-27", x), ("before tax, parity window to 2026-09-30", x["parity_window"]), ("after tax", x["after_tax"])):
        rows += [{"quantity": f"information ratio vs SPY, daily active return, {tag}", "value": f"{v['ir']:.2f}"}, {"quantity": f"information ratio vs SPY, monthly active return, {tag}", "value": f"{v['ir_monthly']:.2f}"}, {"quantity": f"t-statistic, daily active return, {tag}", "value": f"{v['t']:.1f}"}, {"quantity": f"t-statistic, monthly active return, {tag}", "value": f"{v['t_monthly']:.1f}"},
                 {"quantity": f"largest n of independent trials still significant (p < 0.05), {tag}", "value": f"{v['max_trials_significant']:,}"},
                 {"quantity": f"deflated p at the series' n, {tag}", "value": f"{v['dsr_p_series']:.3f}"}, {"quantity": f"deflated p at this study's family n, {tag}", "value": f"{v['dsr_p_family']:.3f}"},
                 {"quantity": f"deflated p at the post's n (59), {tag}", "value": f"{v['dsr_p_post_n']:.3f}"}]
    rows.append({"quantity": "trials of the whole series (sum of the families' cumulative n)", "value": f"{x['n_series']:,}"})
    rows += [{"quantity": f"family {f}", "value": f"{n:,}"} for f, n in x["families"].items()]
    return tb(rows, ["quantity", "value"])


def t_gates(s: dict) -> str:
    g = s["gates"]
    rows = [{"gate": k, "pass": "yes" if v else "no"} for k, v in g["passes"].items()]
    return tb(rows, ["gate", "pass"])


def t_robust(s: dict) -> str:
    r = s["robustness"]
    rows = [{"version": k.replace("_", " "), "CAGR before tax": pc(v["pre"]["cagr"]), "CAGR after tax": pc(v["net"]["cagr"]), "Max DD after tax": pc(v["net"]["max_drawdown"])} for k, v in r.items() if k != "sub_periods"]
    return tb(rows, list(rows[0]))


def t_subperiods(s: dict) -> str:
    rows = [{"period": k, "FINAL CAGR": pc(v["cagr"]), "SPY CAGR": pc(v["spy"]["cagr"]), "gap (pp)": f"{v['cagr_gap'] * 100:+.1f}", "FINAL Max DD": pc(v["max_drawdown"]),
             "SPY Max DD": pc(v["spy"]["max_drawdown"])} for k, v in s["robustness"]["sub_periods"].items()]
    return tb(rows, list(rows[0]))


def t_trend(s: dict) -> str:
    rows = [{"window": tag, "fund": f, "weekly corr (95% interval)": f"{v['weekly']['corr']:.2f} ({v['weekly']['low']:.2f} to {v['weekly']['high']:.2f}), n = {v['weekly']['n']}",
             "daily corr": f"{v['daily']['corr']:.2f} (n = {v['daily']['n']})"} for tag, d in s["trend_legs"].items() for f, v in d.items()]
    return tb(rows, list(rows[0]))


def t_live(s: dict) -> str:
    rows = [{"window": k, "dates": " to ".join(v["window"]), "max DD, daily": pc(v["daily"]), "max DD, monthly closes": pc(v["monthly"]), "last close vs peak": pc(v["end_vs_peak"])}
            for k, v in s["live"].items() if k != "GDE_since_launch"]
    return tb(rows, list(rows[0]))


def t_hyp(s: dict) -> str:
    def meas(v: dict) -> str:
        parts = [f"{k} = {x:.3g}" if isinstance(x, float) else f"{k} = {x}" for k, x in v.items() if k not in ("pass", "registered", "G40", "G30", "counts") and not isinstance(x, dict)]
        if "G40" in v:
            parts += [f"G40 {v['G40']['verdict']} (P = {v['G40']['p']:.2f})", f"G30 {v['G30']['verdict']} (P = {v['G30']['p']:.2f})"]
        if "counts" in v:
            parts += [f"{k} = {n}" for k, n in v["counts"].items()]
        return "; ".join(parts)

    rows = [{"hypothesis": k, "measured": meas(v), "registered": v.get("registered", "bar in meta.yaml"), "pass": "yes" if v["pass"] else "NO"} for k, v in s["hypotheses"].items()]
    return tb(rows, list(rows[0]))


def t_data(s: dict) -> str:
    d = s["data"]
    rows = [{"item": "base window", "value": " to ".join(s["window"])}, {"item": "parity window", "value": " to ".join(s["parity"]["window"])},
            {"item": "sessions", "value": f"{d['sessions']:,}"}, {"item": "first DBMFSIM return", "value": d["dbmf_first_return"]}, {"item": "real JPFP from", "value": d["jpfp_real_from"]},
            {"item": "CPI CAGR since 1999-12", "value": pc(d["cpi_cagr"], 2)},
            {"item": "DBMF overlap rule", "value": f"corr {d['jpfp_er_rule_dbmf']['corr']:.3f}, CAGR gap {d['jpfp_er_rule_dbmf']['cagr_gap'] * 100:+.2f} pp, deducted {d['jpfp_er_rule_dbmf']['deducted']}"}]
    return tb(rows, ["item", "value"])


TABLES = (t_data, t_parity, t_parity_outside, t_parity_strict, t_parity_table, t_final, t_decisions, t_hunt, t_bug, t_cited, t_recheck, t_series, t_gates, t_robust, t_subperiods, t_trend, t_live, t_hyp)


# ---- figures ---------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    import plotly.graph_objects as go
    from oq_tools.report import charts

    S = extra["S"]
    show = ["FINAL", "R40_IEF", "NOB", "SPY"]
    eq = pd.DataFrame({LABEL[n]: S.curve(n, tax=TAX) / INITIAL for n in show})
    _save(charts.line(eq, title="Growth of 1 after the 15% tax, 2000-2026", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date", subtitle=SUB), "fig01-growth-after-tax.png")

    dd = pd.DataFrame({LABEL[n]: S.curve(n, tax=TAX) for n in show})
    dd = dd / dd.cummax() - 1
    _save(charts.line(dd, title="Drawdown from the previous peak, after tax", percent=True, benchmark="SPY", dashes=True, y_title="drawdown", x_title="date", subtitle=SUB), "fig02-drawdowns.png")

    st = S.state("SPY", "sma_2")
    pos = C13.position(st, 2)
    spy_px = S.base_px["SPY"]
    sma = spy_px.rolling(200).mean().loc[S.idx[0]:]
    spy_px = spy_px.loc[S.idx[0]:]
    sma, spy_px = sma / spy_px.iloc[0], spy_px / spy_px.iloc[0]
    fig = charts.line(pd.DataFrame({"SPY": spy_px, "SMA200": sma, "SMA200 +2%": sma * 1.02, "SMA200 -2%": sma * 0.98}), title="SPY, its 200-day SMA and the +-2% band; periods in IEF hatched", log=True, dashes=True,
                      y_title="SPY total return, 1999-12-31 = 1 (log)", x_title="date", subtitle="Hatched bands: the slice held IEF (the position, signal at t, trade at t+1)")
    off = (pos == 0).astype(int)
    edges = off.diff().fillna(off.iloc[0])
    starts, ends = list(off.index[edges == 1]), list(off.index[edges == -1])
    if len(starts) > len(ends):
        ends.append(off.index[-1])
    lo, hi = float(spy_px.min()) * 0.9, float(spy_px.max()) * 1.1
    xs, ys = [], []
    for a, b in zip(starts, ends):                              # one trace, polygons separated by gaps
        xs += [a, a, b, b, a, None]
        ys += [lo, hi, hi, lo, lo, None]
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillpattern=dict(shape="/", size=6, fgcolor="rgba(90,90,90,0.8)", bgcolor="rgba(0,0,0,0)"),
                             line=dict(width=0), name="in IEF (hatched)", hoverinfo="skip"))
    _save(fig, "fig03-slice-timeline.png")

    ex = s["slice"]
    rows = {"signal on": ex["exposure_on"], "signal off": ex["exposure_off"]}
    de = pd.DataFrame({"S&P 500": [v["spy"] for v in rows.values()], "trend": [v["trend"] for v in rows.values()], "gold": [v["gold"] for v in rows.values()],
                       "Treasuries": [v["treasuries"] for v in rows.values()], "gross total": [v["gross"] for v in rows.values()]}, index=list(rows))
    _save(charts.bar(de, title="What each $1 of the portfolio buys", value_format="{:.0%}", y_title="exposure per $1", subtitle="Look-through of RSST, JPFP (100% / 100%), GDE (90% / 90%), UPRO (3x) and IEF"), "fig04-exposure.png")

    d = {k: v for k, v in s["decisions"].items() if k != "identity_rsst45_final"}
    label = [f"{k}. {v['name']} -> {v['verdict']} (dMaxDD {v['mdd_gap'] * 100:+.1f} pp)" for k, v in d.items()]
    dp = pd.DataFrame({"P(CAGR of the choice > the alternative's)": [v["p"] for v in d.values()]}, index=label)
    _save(charts.bar(dp, title="The decisions under one bar: how often the choice beats the alternative on CAGR", value_format="{:.3f}", orientation="h", y_title=None,
                     subtitle="Monthly-return bootstrap, after tax; holds: 0.80 or more (or a brake); undoes: 0.20 or less"), "fig05-decisions.png")

    w = {LABEL[n]: C13.window_stats(S.curve(n, tax=TAX), C13.month_end_positions(S.idx), 10).set_index("end")["cagr"] for n in ("FINAL", "NOB")}
    w["SPY"] = C13.window_stats(S.curve("SPY"), C13.month_end_positions(S.idx), 10).set_index("end")["cagr"]
    _save(charts.line(pd.DataFrame(w), title="10-year CAGR by window end month, after tax", percent=True, benchmark="SPY", dashes=True, y_title="10-year CAGR", x_title="end of the window", subtitle=SUB), "fig06-ten-year.png")

    yr = s["years"]["by_year"]
    dy = pd.DataFrame({"FINAL": [v["final"] for v in yr.values()], "SPY": [v["spy"] for v in yr.values()]}, index=[str(y) for y in yr])
    _save(charts.bar(dy, title="Calendar-year returns, FINAL after tax against SPY (parity window, 2026 to September)", value_format="{:.0%}", orientation="h", y_title=None, subtitle=SUB), "fig07-calendar-years.png")

    L = FS("long", long_funds(S.px, "1987-12-31", None, 1.0), S.px, False, S.lev)
    dl = pd.DataFrame({"FINAL, long simulation": L.curve("FINAL", tax=TAX) / INITIAL, "SPY": L.curve("SPY") / INITIAL})
    _save(charts.line(dl, title="The long simulation, 1988-2026: trend leg = SPY + KMLM / DBMF - cash", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                      subtitle="A ceiling, not an expectation: no expense ratio on the trend leg; after the 15% tax"), "fig08-long-simulation.png")


def _plain(o):
    return R13._plain(o)


def main() -> None:
    summary, extra = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    summary = _plain(summary)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    figures(summary, extra)
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")
    pd.DataFrame(summary["parity"]["cells"]).to_csv(RESULTS / "parity.csv", index=False)
    pd.DataFrame([{"decision": k, **{kk: vv for kk, vv in v.items() if not isinstance(vv, dict)}} for k, v in summary["decisions"].items() if k != "identity_rsst45_final"]).to_csv(RESULTS / "decisions.csv", index=False)
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
