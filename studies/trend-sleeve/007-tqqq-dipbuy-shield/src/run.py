"""Study trend-sleeve/007: the TQQQ "SMA200 + dip-buy + volatility shield" rule of post #1: the replication of the page, the rule on this repository's ruler, the neighbourhood of 3^5 cells, the selection of one setting
with the honest n (rolling windows and a Monte Carlo on the Nasdaq and the S&P), the telltale of the adopted rule against QQQ, and the swap rule frozen in study trend-sleeve/004 in study portfolio/000's final portfolio.

`uv run python studies/trend-sleeve/007-tqqq-dipbuy-shield/src/run.py` writes results/ and assets/ and prints the verdicts; `--tables` rebuilds results/tables.md from results/summary.json with no run. Bars, windows, costs
and the family come from meta.yaml, written before the first run. Studies return-stacking/004 to trend-sleeve/006's code is loaded from their files, not copied. Nothing here writes to the database. The Monte Carlo runs in worker
processes: run it inside `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0` (the workers number `WORKERS`).
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.signals.trend import ma_signal  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C22, C21, C20, C19, C18, C17, C15, C13 = C.load_022(), C.load_021(), C.load_020(), C.load_019(), C.load_018(), C.load_017(), C.load_015(), C.load_013()
R13, R15 = C.load_run_013(), C.load_run_015()
BARS, VALIDATION, SEED = META["bars"], META["validation"], META["seed"]
COST, TAX = C.COST, META["tax"]["rate"]
TEST, LP, WIN = META["tests"], META["legacy_parity"], META["windows"]
TOL = LP["tolerance"]
RULE = META["decision_rule"]["thresholds"]
INITIAL = C13.INITIAL
FAMILY_N = trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])
NA_FROM, NA_TO = str(WIN["NA"]["from"]), str(WIN["NA"]["to"])
BASE_F = dict(R15.BASE_F)
SLICE_W = 0.20
WORKERS = 4
HORIZONS = (1, 3, 5, 10, 15, 20, 30)
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
SLICE_COLS = ("SPY", "QQQ", "UPRO", "SSO", "QLD", "TQQQ", "IEF", "ZROZ", "CASH")
SP_COLS = ("SPY", "UPRO", "SSO", "IEF", "CASH")
SUB_TAX = "5 bps a side, after the 15% tax with the final liquidation"
_EXTRA = yaml.safe_load((C.STUDIES / "trend-sleeve/004-sleeve-signal-upgrades" / "meta.yaml").read_text())["datasets"]["tickers"]
_EXTRA21 = yaml.safe_load((C.STUDIES / "trend-sleeve/005-aroon-vs-sma200" / "meta.yaml").read_text())["datasets"]["tickers"]
TICKERS = list(dict.fromkeys([*META["datasets"]["tickers"], *_EXTRA, *_EXTRA21]))

# ruler B: the rules of the legacy `ndx-sma-dipbuy-shield`: the signal on the index price (^NDX, ^GSPC), the fund held, the protection leg, the ablation
RULES = {
    "D_FULL": {"sig": "NDX", "mode": "FULL", "on": "TQQQ", "prot": "CASH"}, "D_SMA": {"sig": "NDX", "mode": "SMA", "on": "TQQQ", "prot": "CASH"},
    "D_SHIELD": {"sig": "NDX", "mode": "SHIELD", "on": "TQQQ", "prot": "CASH"}, "D_DIP": {"sig": "NDX", "mode": "DIP", "on": "TQQQ", "prot": "CASH"},
    "D_NOROC": {"sig": "NDX", "mode": "FULL", "on": "TQQQ", "prot": "CASH", "no_roc": True}, "D_FULL_IEF": {"sig": "NDX", "mode": "FULL", "on": "TQQQ", "prot": "IEF"},
    "D_FULL_QLD": {"sig": "NDX", "mode": "FULL", "on": "QLD", "prot": "CASH"}, "S_FULL": {"sig": "SPX", "mode": "FULL", "on": "UPRO", "prot": "CASH"},
    "S_SMA": {"sig": "SPX", "mode": "SMA", "on": "UPRO", "prot": "CASH"}, "S_FULL_SSO": {"sig": "SPX", "mode": "FULL", "on": "SSO", "prot": "CASH"},
}
CONTROLS = ("BASE", "TAT-NDX200", "MACRO", "TQQQ_BH", "QQQ_BH", "SPY_BH", "SMA_TQQQ_CASH", "SMA_QLD_CASH", "SMA_UPRO_CASH", "SMA_SSO_CASH")
OFF = {**{k: v["prot"] for k, v in RULES.items()}, "BASE": "IEF", "TAT-NDX200": "IEF", "MACRO": "IEF", "TQQQ_BH": "CASH", "QQQ_BH": "CASH", "SPY_BH": "CASH",
       "SMA_TQQQ_CASH": "CASH", "SMA_QLD_CASH": "CASH", "SMA_UPRO_CASH": "CASH", "SMA_SSO_CASH": "CASH", "TAT-NDXDIP-MACRO": "IEF", "DIP-ADOPTED_CASH": "CASH", "OCTA_K6_TQQQ": "ZROZ"}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def head(eq: pd.Series, cash: pd.Series) -> dict:
    return R13.head(eq, cash)


def ts(x) -> pd.Timestamp | None:
    return None if x is None else pd.Timestamp(str(x))


def pcell(cells: list, step: str, name: str, post, got, key: str, note: str | None = None, tol: float | None = None) -> None:
    R13.cell(cells, step, name, post, got, TOL[key] if tol is None else tol)
    if note:
        cells[-1]["note"] = note


def gap_stats(a: pd.Series, b: pd.Series) -> dict:
    """The average yearly gain of `a` over `b` (monthly log difference) and P(a ends ahead) of the paired stationary bootstrap."""
    d = C18.log_diff_monthly(a, b)
    return {"gap": C18.delta_annual(d), "p": C18.p_beats(d, paths=TEST["bootstrap"]["paths"], block=TEST["bootstrap"]["mean_block_months"], seed=SEED), "months": int(len(d))}


# ---- the market inputs ------------------------------------------------------------------------------------------

class World:
    """The legs, the price indices, the total-return simulations the rules read, the recession alarm and the target weights of every rule of the slice on the full calendar (the sessions of SPYSIM, from 1885)."""

    def __init__(self):
        px = load_prices(TICKERS)
        self.px = px
        self.cal = px["SPYSIM"].dropna().index
        self.levels = C22.leg_levels(px)
        self.sim = {k: px[f"{k}SIM"].dropna() for k in ("SPY", "QQQ", "QLD", "ZROZ")}
        self.end = str(self.levels[list(C22.LEGS)].dropna().index[-1].date())
        self.close = {s: store.bars(s, provider="yfinance")["c"] for s in ("^NDX", "^GSPC", "^TYX", "^IRX")}
        self.tqqq = store.bars("TQQQ", provider="yfinance")[["o", "c", "adj_c"]].dropna()
        self.idx_px = {"NDX": C21.index_price(self.close["^NDX"], self.cal), "SPX": C21.index_price(self.close["^GSPC"], self.cal)}
        self.alarm = C20.macro_alarm(store.read("rate", "DGS10"), store.read("rate", "DTB3"), store.read("indicator", "UNRATE"), self.cal)
        self.decided: dict = {}
        for name, r in RULES.items():
            st = C.states_of(self.idx_px[r["sig"]], C.DEFAULT, no_roc=r.get("no_roc", False))
            st = st.reindex(self.cal).fillna(0).astype(int)
            self.decided[name] = C.dip_weights(st, on=r["on"], protect=r["prot"], mode=r["mode"])
        spy_state = C21.on_calendar(ma_signal(self.sim["SPY"], 200, enter=0.02, exit=0.02), self.cal)
        qqq_state = C21.on_calendar(ma_signal(self.sim["QQQ"], 200, enter=0.02, exit=0.02), self.cal)
        self.decided["BASE"] = C21.two_asset(spy_state, "UPRO", "IEF")
        self.decided["TAT-NDX200"] = C21.two_asset(qqq_state, "TQQQ", "IEF")
        self.decided["MACRO"] = C20.macro_weights(spy_state, self.alarm, on="UPRO", off_calm="SPY", off_alarm="IEF")
        for name, (sig, fund) in {"SMA_TQQQ_CASH": ("NDX", "TQQQ"), "SMA_QLD_CASH": ("NDX", "QLD"), "SMA_UPRO_CASH": ("SPX", "UPRO"), "SMA_SSO_CASH": ("SPX", "SSO")}.items():
            self.decided[name] = C21.two_asset(C21.on_calendar(ma_signal(self.idx_px[sig], 200, enter=0.02, exit=0.02), self.cal), fund, "CASH")
        self.spy_state, self.qqq_state = spy_state, qqq_state
        self.add_dip("TAT-NDXDIP-MACRO", C.ADOPTED, "TQQQ", "IEF", macro=True)
        self.add_dip("DIP-ADOPTED_CASH", C.ADOPTED, "TQQQ", "CASH", macro=False)
        self.decided["OCTA_K6_TQQQ"] = C21.two_asset(C21.on_calendar(C20.octa_state(self.sim["QQQ"]), self.cal), "TQQQ", "ZROZ")

    def add_dip(self, name: str, cell: str, on: str, protect: str, *, macro: bool) -> None:
        """A selection-style rule on the total return of the 1x fund (QQQSIM; the legacy selection and the rule's sheet): the states of a cell and what each holds, with the exit of MACRO when `macro`."""
        sim = self.sim["QQQ"]
        st = C.states_of(sim, cell).reindex(self.cal).fillna(0).astype(int)
        self.decided[name] = C.dip_weights(st, on=on, protect=protect, alarm=self.alarm if macro else None, x1="QQQ" if macro else None)
        OFF[name] = protect


class Ruler:
    """One ruler: a frame of leg levels (rebased to 1) and a cache of curves through study return-stacking/004's simulator with study trend-sleeve/003's final liquidation. A curve is named by the caller, who builds the weights."""

    def __init__(self, tag: str, f: pd.DataFrame, kind: str = "S"):
        f = f.drop(columns="CASH") if "TBILL" in f and "CASH" in f else f.rename(columns={"CASH": "TBILL"})     # the simulator's `CASH` earns nothing; the T-bill asset is `TBILL`
        self.tag, self.f, self.kind = tag, f, kind
        self.idx, self.cash = f.index, f["TBILL"]
        self._c: dict = {}

    def curves(self, name: str, w: pd.DataFrame, *, cost: float = COST):
        key = (name, cost)
        if key not in self._c:
            w = w.rename(columns={"CASH": "TBILL"}).T.groupby(level=0).sum().T
            self._c[key] = C19.curve(w, self.f, cost, tax=TAX)
        return self._c[key]

    def pre(self, name: str, w: pd.DataFrame, **kw) -> pd.Series:
        return self.curves(name, w, **kw).gross

    def after(self, name: str, w: pd.DataFrame, **kw) -> pd.Series:
        return self.curves(name, w, **kw).after_tax


def s_ruler(w: World, tag: str, start: str, end: str | None = None, cols=SLICE_COLS) -> Ruler:
    return Ruler(tag, C21.frame(w.levels, cols, start, end))


def held(R: Ruler, w: World, name: str, lag: int = 1) -> pd.DataFrame:
    """The weights held on the sessions of a ruler: the ones decided `lag` sessions earlier (the first sessions in the rule's off leg). A control held is the fund always."""
    if name.endswith("_BH"):
        return pd.DataFrame({name.removesuffix("_BH"): 1.0}, R.idx)
    return C21.held_weights(w.decided[name], R.idx, OFF[name], lag)


def switches_per_year(weights: pd.DataFrame) -> float:
    years = (weights.index[-1] - weights.index[0]).days / 365.25
    return float((weights.diff().abs().sum(axis=1).iloc[1:] > 1e-9).sum() / years)


# ---- block A: the replication of the page and its ablation ------------------------------------------------------------

PAGE_ERAS = {"1985-99": ("1985-10-01", "1999-12-31"), "2000-09": ("2000-01-01", "2009-12-31"), "2010-26": ("2010-01-01", None), "2000-02": ("2000-01-01", "2002-12-31")}
PAGE_MODES = {"FULL": ("FULL", False), "SMA": ("SMA", False), "SHIELD": ("SHIELD", False), "DIP": ("DIP", False), "NOROC": ("FULL", True)}


def page_states(nd: pd.Series) -> dict:
    """The page's states on the ^NDX price for each ablation (the weight in the fund decided at each close)."""
    return {k: C.page_weight(C.states_of(nd, C.DEFAULT, no_roc=nr), mode) for k, (mode, nr) in PAGE_MODES.items()}


def page_stats(r: pd.Series) -> dict:
    cagr, mdd = C.nav_cagr_mdd(r)
    nav = (1.0 + r).cumprod()
    return {"cagr": cagr, "max_drawdown": mdd, "start": str(r.index[0].date()), "end": str(r.index[-1].date()), "eras": {k: C21.era_cagr(nav, a, b) for k, (a, b) in PAGE_ERAS.items()}}


def replication_block(w: World, cut: str | None) -> dict:
    """The page's two backtests: the synthetic 3x fund on the ^NDX from 1985-10-01 (next-close fill) and the real TQQQ from 2010-02-11 (next-open fill), 10 bps a side, no tax, to `cut` (None: the last session);
    the ablation (the SMA alone, + shield, + dip-buy, no rising-SMA filter, everything) and the three fills."""
    nd = w.close["^NDX"].dropna()
    nd = nd[nd > 0]
    irx = w.close["^IRX"]
    if cut:
        nd = nd.loc[:cut]
    wts = page_states(nd)
    syn = C.page_synthetic(nd, irx)
    out: dict = {"synthetic": {}, "real": {}, "cut": cut or str(nd.index[-1].date())}
    for fill in ("NEXT", "CLOSE"):
        for k, wt in wts.items():
            out["synthetic"][f"{k}_{fill}"] = page_stats(pd.Series(C.fill_returns(wt, syn["fund"].to_numpy(), syn["cash"].to_numpy(), fill, C.PAGE_COST), nd.index))
    out["synthetic"]["BH"] = page_stats(syn["fund"].iloc[1:])
    out["synthetic"]["time_in_market_FULL"] = float(wts["FULL"].mean())
    tq = w.tqqq.loc[:cut] if cut else w.tqqq
    idx = tq.index.intersection(nd.index)
    real = C.page_real(tq.loc[idx], irx)
    for fill in ("OPEN", "NEXT", "CLOSE"):
        for k, wt in wts.items():
            wr = pd.Series(wt, nd.index).reindex(idx).to_numpy()
            r = C.fill_returns(wr, real["fund"].to_numpy(), real["cash"].to_numpy(), fill, C.PAGE_COST, real["gap"].to_numpy(), real["intra"].to_numpy())
            out["real"][f"{k}_{fill}"] = page_stats(pd.Series(r, idx))
    out["real"]["BH"] = page_stats(real["fund"].iloc[1:])
    return out


# ---- block B: the rules on this repository's ruler ----------------------------------------------------------------------

def rules_block(w: World, tag: str, start: str, end: str | None, names, *, cols=SLICE_COLS, lag: int = 1, cost: float = COST, eras: bool = True, refs=("BASE", "TAT-NDX200")) -> tuple[dict, Ruler]:
    """Each rule alone after the 15% tax with the final liquidation, and before it: the headline, the switches, the gap to each reference with its P, and the era CAGRs."""
    R = s_ruler(w, tag, start, end, cols)
    out: dict = {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sessions": int(len(R.idx)), "rows": {}}
    wts = {n: held(R, w, n, lag) for n in dict.fromkeys([*refs, *names])}
    cs = {n: R.curves(f"{n}|{lag}", wts[n], cost=cost) for n in wts}
    for n, c in cs.items():
        row = {"after_tax": head(c.after_tax, R.cash), "deferred": head(c.net, R.cash), "pre_tax": head(c.gross, R.cash), "growth_10k": float(c.after_tax.iloc[-1]), "switches": switches_per_year(wts[n])}
        for ref in refs:
            if n != ref:
                row[f"vs_{ref}"] = gap_stats(c.after_tax, cs[ref].after_tax)
        if eras:         # an era that starts before the window starts at the window's first session (1986-99 is 1986-11-03 to 1999-12-31)
            ers = {k: (max(ts(a), R.idx[0]), b) for k, (a, b) in WIN["ERAS"].items()}
            row["eras_pre_tax"] = {k: C21.era_cagr(c.gross, *v) for k, v in ers.items()}
            row["eras_after_tax"] = {k: C21.era_cagr(c.after_tax, *v) for k, v in ers.items()}
        out["rows"][n] = row
    return out, R


NDX_NAMES = (*[n for n in RULES if n.startswith("D_")], "TAT-NDXDIP-MACRO", "DIP-ADOPTED_CASH", "OCTA_K6_TQQQ", "TAT-NDX200", "BASE", "MACRO", "TQQQ_BH", "QQQ_BH", "SMA_TQQQ_CASH", "SMA_QLD_CASH")
SP_NAMES = ("S_FULL", "S_SMA", "S_FULL_SSO", "BASE", "MACRO", "SPY_BH", "UPRO_BH", "SSO_BH", "SMA_UPRO_CASH", "SMA_SSO_CASH")


def rules_all(w: World) -> dict:
    """The windows of ruler S: NA (to the legacy's end) and to the last session, the S&P eras P1 and M3 (the S&P rules and controls), E1 (the real TQQQ's own history), one session later, delay 0 (the ceiling) and
    2x and 3x costs on NA."""
    out = {}
    out["NA"], _ = rules_block(w, "NA", NA_FROM, NA_TO, NDX_NAMES)
    out["END"], _ = rules_block(w, "END", NA_FROM, None, NDX_NAMES, eras=False)
    out["E1"], _ = rules_block(w, "E1", str(WIN["E1"]["from"]), None, NDX_NAMES, eras=False)
    out["D1"], _ = rules_block(w, "D1", NA_FROM, NA_TO, NDX_NAMES, lag=2, eras=False)
    out["DELAY0"], _ = rules_block(w, "D0", NA_FROM, NA_TO, NDX_NAMES, lag=0, eras=False)
    for m in (2, 3):
        out[f"COST_{m}X"], _ = rules_block(w, f"C{m}", NA_FROM, NA_TO, NDX_NAMES, cost=COST * m, eras=False)
    out["P1"], _ = rules_block(w, "P1", str(WIN["SP_P1"]["from"]), str(WIN["SP_P1"]["to"]), SP_NAMES, cols=SP_COLS, refs=("BASE",))
    out["M3"], _ = rules_block(w, "M3", str(WIN["SP_M3"]["from"]), str(WIN["SP_M3"]["to"]), SP_NAMES, cols=SP_COLS, refs=("BASE",))
    out["SP_NA"], _ = rules_block(w, "SP_NA", NA_FROM, NA_TO, SP_NAMES, refs=("BASE",))
    return out


# ---- block C: the neighbourhood of 3^5 cells -------------------------------------------------------------------------------

def grid_block(w: World) -> dict:
    """The 243 cells on the Nasdaq (TQQQ with cash) and on the S&P (UPRO with cash): the pre-tax CAGR and drawdown of each on ruler S from 1986-11-03 to 2026-09-30, the ranking, the controls and the post's counts."""
    R = s_ruler(w, "GRID", NA_FROM, NA_TO)
    ctl = {n: head(R.pre(f"{n}|1", held(R, w, n)), R.cash) for n in ("TAT-NDX200", "SMA_TQQQ_CASH", "BASE", "SMA_UPRO_CASH")}
    out: dict = {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "controls": {k: {"cagr": v["cagr"], "max_drawdown": v["max_drawdown"]} for k, v in ctl.items()}}
    for u, fund, sig in (("NDX", "TQQQ", "NDX"), ("SPX", "UPRO", "SPX")):
        cells = {}
        for cell in C.GRID:
            st = C.states_of(w.idx_px[sig], cell).reindex(w.cal).fillna(0).astype(int)
            wt = C21.held_weights(C.dip_weights(st, on=fund, protect="CASH"), R.idx, "CASH", 1)
            h = head(R.pre(f"{u}|{cell}", wt), R.cash)
            cells[cell] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"]}
        cagr = {c: v["cagr"] for c, v in cells.items()}
        order = sorted(C.GRID, key=lambda c: (-cagr[c], C.GRID.index(c)))
        vals = np.array(list(cagr.values()))
        ref = ctl["TAT-NDX200" if u == "NDX" else "BASE"]["cagr"]
        cash_ref = ctl["SMA_TQQQ_CASH" if u == "NDX" else "SMA_UPRO_CASH"]["cagr"]
        out[u] = {"cells": cells, "order": order, "top25": order[:25], "rank": {c: i + 1 for i, c in enumerate(order)}, "median": float(np.median(vals)), "p10": float(np.quantile(vals, 0.1)), "p90": float(np.quantile(vals, 0.9)),
                  "n_beat_ref": int((vals > ref).sum()), "share_beat_ref": float((vals > ref).mean()), "ref": ref, "n_beat_cash_sma": int((vals > cash_ref).sum()), "cash_sma": cash_ref,
                  "default_rank": order.index(C.DEFAULT) + 1, "adopted_rank": order.index(C.ADOPTED) + 1, "best": order[0], "best_cagr": cagr[order[0]], "top7_band_4": int(sum(C.band_of(c) == 4 for c in order[:7])),
                  "centre": C.centre_cell(cagr)}
    return out


# ---- block D: the selection ---------------------------------------------------------------------------------------------

MC_SAMPLE = {"NDX": "nasdaq", "SPX": "sp"}
SCEN6 = ("b63", "b21", "b252", "b756", "cut", "fin")


def dname(cell: str, kind: str) -> str:
    """The name of a DIP strategy of the second stage: `CASH` (cash exit) or `MACRO` (the QQQ / SPY exit)."""
    tag = "ADOPTED" if cell == C.ADOPTED else "DEFAULT" if cell == C.DEFAULT else cell
    return f"DIP-{tag}_CASH" if kind == "CASH" else f"DIP-MACRO-{tag}"


def control_specs() -> dict:
    return {"X1_BH": ("bh", C.X1), "X2_BH": ("bh", C.X2), "X3_BH": ("bh", C.X3), "SMA_X2": ("sma", C.X2, C.IEF, "x1"), "SMA_X3": ("sma", C.X3, C.IEF, "x1"), "SMA_X3_CASH": ("sma", C.X3, C.CASH, "x1"),
            "TAT-SMA200": ("sma", C.UPRO, C.IEF, "spy"), "MACRO": ("macro_sma",)}


def stage1_specs(top20) -> dict:
    s = control_specs()
    for c in top20:
        s[f"DIP-{c}_X3"] = ("dip", c, C.X3, "CASH", False)
        s[f"DIP-{c}_X2"] = ("dip", c, C.X2, "CASH", False)
    return s


def stage2_specs(cells, universe: str) -> dict:
    s = control_specs()
    for c in cells:
        s[dname(c, "CASH")] = ("dip", c, C.X3, "CASH", False)
        s[dname(c, "MACRO")] = ("dip", c, C.X3, "CASH", True)
    s["TAT-NDXDIP-MACRO"] = ("dip", C.ADOPTED, C.X3, "IEF", True)
    if universe == "NDX":
        s["OCTA_K6_TQQQ"] = ("octa", C.X3)
    return s


def sample_of(w: World, u: str) -> pd.DataFrame:
    a, b = META["monte_carlo"]["samples"][MC_SAMPLE[u]]
    return C.sample_frame(w.levels, u, w.alarm, a, b)


def mc_stats(liq: dict, mdd: dict, years: int) -> dict:
    """Per strategy: the CAGR quantiles of the liquidated wealth, P(ends below the capital), the maximum drawdown and P(ends above) the 1x fund, MACRO and SMA_X3 where they are in the run."""
    refs = {"x1": "X1_BH", "macro": "MACRO", "sma_x3": "SMA_X3"}
    out = {}
    for n, x in liq.items():
        cagr = np.power(x, 1.0 / years) - 1.0
        q = np.quantile(cagr, [0.01, 0.10, 0.50, 0.90, 0.99])
        row = {"cagr": {"p1": float(q[0]), "p10": float(q[1]), "p50": float(q[2]), "mean": float(cagr.mean()), "p90": float(q[3]), "p99": float(q[4])}, "p_below": float((x < 1.0).mean()),
               "mdd_median": float(np.median(mdd[n])), "mdd_worst": float(mdd[n].min()), "ratio_x1_median": float(np.median(x / liq["X1_BH"])), "ratio_x1_p05": float(np.quantile(x / liq["X1_BH"], 0.05))}
        for k, ref in refs.items():
            if ref in liq:
                row[f"p_beat_{k}"] = float((x > liq[ref]).mean())
        out[n] = row
    return out


def mc_summary(res: dict, names) -> dict:
    out = {}
    for y, m in C.MARKS.items():
        out[str(y)] = mc_stats({n: res[(n, m, "liq")] for n in names}, {n: res[(n, m, "mdd")] for n in names}, y)
    return out


def mc_run(w: World, u: str, specs: dict, scenarios, *, ief_flat: bool = False, label: str = "") -> dict:
    r = sample_of(w, u)
    sc = C.scenario_frames(r, u)
    if ief_flat:
        sc["ief-flat"] = (C.ief_flat(r), 63)
    out, t0 = {}, time.time()
    for name in scenarios:
        frame, block = sc[name]
        res = C.run_scenario(frame[list(C.SAMPLE)].to_numpy(np.float32), block, specs, workers=WORKERS)
        out[name] = mc_summary(res, list(specs))
        t0 = tick(f"mc {label} {u} {name}", t0)
    return out


def window_summary(win: dict, names, years: int) -> dict:
    n = win["n"]
    liq = {s: win["res"][(s, n, "liq")] for s in names}
    out = {"windows": int(len(win["dates"])), "first": str(win["dates"][0].date()), "last": str(win["dates"][-1].date()), "strategies": {}}
    for s, x in liq.items():
        row = {"cagr_median": float(np.median(x) ** (1.0 / years) - 1.0), "ratio_x1_median": float(np.median(x / liq["X1_BH"])), "p_below": float((x < 1).mean())}
        for k, ref in {"x1": "X1_BH", "macro": "MACRO", "sma_x3": "SMA_X3"}.items():
            if ref in liq:
                row[f"p_beat_{k}"] = float((x > liq[ref]).mean())
        out["strategies"][s] = row
    return out


def window_set(w: World, u: str, specs: dict, years_list) -> tuple[dict, dict]:
    """The historical windows of each length for a set of strategies: the statistics, and the raw windows for the criteria."""
    r = sample_of(w, u)
    out, raw = {}, {}
    for y in years_list:
        win = C.history_windows(r, specs, y)
        if win is None:
            continue
        out[str(y)] = window_summary(win, list(specs), y)
        raw[y] = win
    return out, raw


def criteria(w: World, grid: dict, top20, win1: dict, raw1: dict, mc1: dict) -> dict:
    """The three criteria of meta.yaml `selection`, from the first stage's windows and Monte Carlo."""
    sel = META["bars"]["h6"]
    filt = {c: mc1["NDX"]["b63"]["20"][f"DIP-{c}_X3"]["p_beat_sma_x3"] for c in top20}
    win = raw1["SPX"][20]
    n = win["n"]
    old = np.asarray(win["ends"] <= pd.Timestamp("1967-12-31"))
    ratio = {c: float(np.median((win["res"][(f"DIP-{c}_X3", n, "liq")] / win["res"][("SMA_X3", n, "liq")])[old])) for c in top20}
    hold, fallback = C.holdout_pick(filt, ratio, sel["filter_p_min"])
    meas = {}
    for u in ("NDX", "SPX"):
        for y in (10, 20):
            meas[f"{u}_w{y}"] = {c: win1[u][str(y)]["strategies"][f"DIP-{c}_X3"]["cagr_median"] for c in top20}
        meas[f"{u}_mc20"] = {c: mc1[u]["b63"]["20"][f"DIP-{c}_X3"]["cagr"]["p50"] for c in top20}
    tie = {c: mc1["NDX"]["b63"]["20"][f"DIP-{c}_X3"]["mdd_median"] for c in top20}
    rob, ranks = C.rank_pick(meas, tie)
    centre = grid["NDX"]["centre"]
    picks = {"holdout": hold, "robust": rob, "centre": centre}
    return {"filter_p": filt, "filter_max": max(filt.values()), "n_passed_filter": int(sum(v >= sel["filter_p_min"] for v in filt.values())), "ratio_median_1885_1967": ratio, "n_windows_1885_1967": int(old.sum()),
            "holdout_fallback": bool(fallback), "avg_rank": ranks, "picks": picks, "band4_picks": int(sum(C.band_of(c) == 4 for c in picks.values())), "measures": meas}


def selection_block(w: World, grid: dict) -> dict:
    top20 = grid["NDX"]["order"][:20]
    t0 = time.time()
    s1 = stage1_specs(top20)
    win1, raw1, mc1 = {}, {}, {}
    for u in ("NDX", "SPX"):
        win1[u], raw1[u] = window_set(w, u, s1, (10, 20))
        t0 = tick(f"stage 1 windows {u}", t0)
        mc1[u] = mc_run(w, u, s1, ("b63", "cut"), label="stage1")
    crit = criteria(w, grid, top20, win1, raw1, mc1)
    cells = list(dict.fromkeys([*crit["picks"].values(), C.DEFAULT, C.ADOPTED]))
    out: dict = {"top20": top20, "criteria": crit, "cells": cells, "names": {c: {"cash": dname(c, "CASH"), "macro": dname(c, "MACRO")} for c in cells}, "stage1": {"mc": mc1, "windows": win1},
                 "stage1_x2": {}}
    out["stage2"] = {}
    for u in ("NDX", "SPX"):
        specs = stage2_specs(cells, u)
        wins, _ = window_set(w, u, specs, HORIZONS)
        t0 = tick(f"stage 2 windows {u}", t0)
        scen = (*SCEN6, "ief-flat") if u == "NDX" else SCEN6
        out["stage2"][u] = {"windows": wins, "mc": mc_run(w, u, specs, scen, ief_flat=u == "NDX", label="stage2"), "strategies": list(specs)}
    return out


# ---- block E: the telltale on the continuous curves --------------------------------------------------------------------------

def t_weights(name: str, F: pd.DataFrame, alarm: pd.Series) -> pd.DataFrame:
    """The decided weights of a strategy on the continuous levels F (X1, X2, X3, SPY, UPRO, IEF, CASH, ZROZ)."""
    x1 = F["X1"]
    on = lambda s: pd.Series(s.to_numpy(), F.index)  # noqa: E731
    sma = on(ma_signal(x1, 200, enter=0.02, exit=0.02))
    spy = on(ma_signal(F["SPY"], 200, enter=0.02, exit=0.02))
    if name.endswith("_BH"):
        return pd.DataFrame({name.removesuffix("_BH"): 1.0}, F.index)
    if name == "SMA_X3":
        return C21.two_asset(sma, "X3", "IEF")
    if name == "SMA_X3_CASH":
        return C21.two_asset(sma, "X3", "CASH")
    if name == "TAT-SMA200":
        return C21.two_asset(spy, "UPRO", "IEF")
    if name == "MACRO":
        return C20.macro_weights(spy, alarm, on="UPRO", off_calm="SPY", off_alarm="IEF")
    if name == "OCTA_K6_TQQQ":
        return C21.two_asset(on(C20.octa_state(x1)), "X3", "ZROZ")
    cell = C.ADOPTED
    st = C.states_of(x1, cell)
    if name == "DIP-ADOPTED_CASH":
        return C.dip_weights(st, on="X3", protect="CASH")
    if name == "DIP-MACRO-ADOPTED":
        return C.dip_weights(st, on="X3", protect="CASH", alarm=alarm, x1="X1")
    if name == "TAT-NDXDIP-MACRO":
        return C.dip_weights(st, on="X3", protect="IEF", alarm=alarm, x1="X1")
    raise ValueError(f"unknown telltale strategy {name!r}")


T_NAMES = ("X3_BH", "SPY_BH", "SMA_X3", "SMA_X3_CASH", "MACRO", "DIP-ADOPTED_CASH", "DIP-MACRO-ADOPTED", "TAT-NDXDIP-MACRO", "OCTA_K6_TQQQ")
T_OFF = {"SMA_X3": "IEF", "SMA_X3_CASH": "CASH", "TAT-SMA200": "IEF", "MACRO": "IEF", "OCTA_K6_TQQQ": "ZROZ", "DIP-ADOPTED_CASH": "CASH", "DIP-MACRO-ADOPTED": "CASH", "TAT-NDXDIP-MACRO": "IEF"}


def telltale_block(w: World) -> tuple[dict, dict]:
    """The continuous curves before tax (5 bps) from 1986-01-03 on the Nasdaq (against QQQSIM, and SPYSIM for the Nasdaq) and from 1885-03-20 on the S&P (against SPYSIM): the relative equity, the telltale of
    `oq_tools.core.relative` at 1, 3, 5, 10, 15, 20 and 30 years, the era CAGRs of the S&P and the final ratio."""
    t = TEST["telltale"]
    out: dict = {}
    curves: dict = {}
    for u, start in (("NDX", "1986-01-03"), ("SPX", str(WIN["SP_HIST"]["from"]))):
        r = C.sample_frame(w.levels, u, w.alarm, start, w.end)
        F = (1.0 + r[list(C.SAMPLE[:-1])]).cumprod()
        F = F / F.iloc[0]
        R = Ruler(f"T|{u}", F[["X1", "X2", "X3", "SPY", "UPRO", "IEF", "CASH", "ZROZ"]])
        out[u] = {"window": [str(F.index[0].date()), str(F.index[-1].date())], "strategies": {}}
        names = [n for n in T_NAMES if not (u == "SPX" and n in ("OCTA_K6_TQQQ", "SPY_BH"))]
        for n in names:
            wt = t_weights(n, F, r["ALARM"])
            wt = wt if n.endswith("_BH") else C21.held_weights(wt, F.index, T_OFF[n], 1)
            curves[(u, n)] = R.pre(f"{u}|{n}", wt)
        bench = F["X1"]
        benches = {"X1": bench, **({"SPY": F["SPY"]} if u == "NDX" else {})}
        for n in names:
            eq = curves[(u, n)]
            item = {"relative": relative_summary(relative_equity(eq, bench), warmup=t["warmup"]), "end_since_warmup": float(relative_equity(eq.iloc[t["warmup"]:], bench.iloc[t["warmup"]:]).iloc[-1]),
                    "telltale": {str(h): telltale(windows(eq, bench, h, warmup=t["warmup"]), h) for h in t["horizons"] if len(eq) > h * 252 + t["warmup"] + 1}}
            if u == "NDX":
                item["telltale_spy"] = {str(h): telltale(windows(eq, benches["SPY"], h, warmup=t["warmup"]), h) for h in t["horizons"] if len(eq) > h * 252 + t["warmup"] + 1}
            if u == "SPX":
                item["eras"] = {k: C21.era_cagr(eq, *v) for k, v in WIN["SP_ERAS"].items()}
            out[u]["strategies"][n] = item
        if u == "SPX":
            out[u]["eras_bench"] = {k: C21.era_cagr(bench, *v) for k, v in WIN["SP_ERAS"].items()}
        curves[(u, "bench")] = bench
    return out, curves


# ---- block F: the decision in study portfolio/000's final portfolio ------------------------------------------------------------------

def cut(f: pd.DataFrame, start, end=None) -> pd.DataFrame:
    g = f.loc[start:end] if end else f.loc[start:]
    return g / g.iloc[0]


def p_ruler(w: World, funds: pd.DataFrame, start: str, end: str | None = None, tag: str = "P") -> Ruler:
    """Study portfolio/000's fund frame (SPY, T-bills, RSST, JPFP, GDE, UPRO, IEF) cut to the window and rebased, plus the legs the rules hold that it lacks (QQQ, TQQQ, ZROZ)."""
    f = cut(funds[["SPY", "TBILL", "RSST", "JPFP", "GDE", "UPRO", "IEF"]], start, end)
    for leg in ("QQQ", "TQQQ", "ZROZ"):
        x = w.levels[leg].reindex(f.index)
        if x.isna().any():
            raise ValueError(f"the leg {leg} has gaps on the sessions of study portfolio/000's funds ({int(x.isna().sum())} sessions): check the series dates in meta.yaml")
        f[leg] = x / x.iloc[0]
    return Ruler(tag, f, "P")


def p_weights(R: Ruler, w: World, name: str, lag: int = 1) -> pd.DataFrame:
    return C20.compose(held(R, w, name, lag), BASE_F, SLICE_W)


def gates_of(eq: pd.Series, rerun, mat: np.ndarray) -> dict:
    """The seven gates on `eq` (DSR with the family's n, and the deflated Sharpe at the other registered n's for reference)."""
    cfg = {k: v for k, v in VALIDATION.items() if k in GATE_KEYS}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = run_gates(eq, config=cfg, seed=SEED, rerun=rerun, pbo_returns=mat)
    required = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
    rets = eq.dropna().pct_change().dropna()
    return {"passes": {k: bool(v) for k, v in g["passes"].items()}, "required": required, "required_passed": int(sum(required.values())), "overall_pass": all(required.values()),
            "all_passed": int(sum(bool(v) for v in g["passes"].values())), "dsr_p_at_n": {str(n): float(dsr(rets, n)["p_value"]) for n in VALIDATION["dsr_also_at_n"]},
            "detail": {"pbo": float(g["gates"]["pbo"]["pbo"]), "dsr_p_family": float(g["gates"]["dsr"]["p_value_family"]), "bootstrap_sharpe": float(g["gates"]["bootstrap"]["sharpe"]),
                       "bootstrap_ci": [float(g["gates"]["bootstrap"]["ci_low"]), float(g["gates"]["bootstrap"]["ci_high"])],
                       "walk_forward": [int(g["gates"]["walk_forward"]["positive_windows"]), int(g["gates"]["walk_forward"]["n_windows"])],
                       "cost_stress": {k: float(v) for k, v in g["gates"]["cost_stress"]["sharpe_by_multiplier"].items()}}}


def last_months(a: pd.Series, b: pd.Series, k: int) -> float:
    return float(np.expm1(C18.log_diff_monthly(a, b)[-k:].sum()))


def p_block(w: World, R: Ruler, cands, lag: int = 1, *, gates: bool = True) -> dict:
    """The base slice, MACRO (the post's comparison) and each candidate in the final portfolio, after tax with the final liquidation: the headline, the gap to the base with P and the drawdown gap; with `gates`,
    the seven gates of each candidate on the difference curve over the base (the PBO over the candidates and the base), the frozen swap rule, and TAT-NDXDIP-MACRO against MACRO (the post's test, no decision)."""
    names = ["BASE", "MACRO", *cands]
    wts = {n: p_weights(R, w, n, lag) for n in names}
    cs = {n: R.curves(f"{n}|{lag}", wts[n]) for n in names}
    base = cs["BASE"]
    hb = head(base.after_tax, R.cash)
    out: dict = {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sessions": int(len(R.idx)), "rows": {}}
    for n in names:
        h = head(cs[n].after_tax, R.cash)
        hp = head(cs[n].gross, R.cash)
        row = {**h, "cagr_pre": hp["cagr"], "mdd_pre": hp["max_drawdown"], "growth_10k": float(cs[n].after_tax.iloc[-1])}
        if n != "BASE":
            row["vs_base"] = gap_stats(cs[n].after_tax, base.after_tax)
            row["vs_base_pre_tax"] = gap_stats(cs[n].gross, base.gross)
            row["delta_mdd"] = h["max_drawdown"] - hb["max_drawdown"]
        out["rows"][n] = row
    if not gates:
        return out
    pbo_names = ["BASE", *cands]
    mat = np.column_stack([cs[n].gross.pct_change().fillna(0.0).to_numpy() for n in pbo_names])
    out["pbo_columns"] = pbo_names
    out["candidates"] = {}
    for c in cands:
        g = gates_of(C17.diff_equity(cs[c].gross, base.gross), lambda m, c=c: C17.diff_equity(R.pre(f"{c}|{lag}", wts[c], cost=COST * m), R.pre(f"BASE|{lag}", wts["BASE"], cost=COST * m)), mat)
        row = out["rows"][c]
        d = C21.decide({"p_cagr": row["vs_base"]["p"], "gates": {k: g["passes"][k] for k in RULE["gates"]}, "mdd_gap": row["delta_mdd"]}, RULE)
        stress = {f"{m}x": head(R.curves(f"{c}|{lag}", wts[c], cost=COST * m).after_tax, R.cash)["cagr"] - head(R.curves(f"BASE|{lag}", wts["BASE"], cost=COST * m).after_tax, R.cash)["cagr"] for m in (2, 3)}
        out["candidates"][c] = {"gates": g, "decision": d, "p_cagr": row["vs_base"]["p"], "gap": row["vs_base"]["gap"], "mdd_gap": row["delta_mdd"], "cost_gap": stress,
                                "last12": last_months(cs[c].after_tax, base.after_tax, 12), "last3": last_months(cs[c].after_tax, base.after_tax, 3)}
    c, ref = "TAT-NDXDIP-MACRO", "MACRO"
    mat_m = np.column_stack([cs[n].gross.pct_change().fillna(0.0).to_numpy() for n in (ref, c, "BASE")])
    g = gates_of(C17.diff_equity(cs[c].gross, cs[ref].gross), lambda m: C17.diff_equity(R.pre(f"{c}|{lag}", wts[c], cost=COST * m), R.pre(f"{ref}|{lag}", wts[ref], cost=COST * m)), mat_m)
    gp = gap_stats(cs[c].after_tax, cs[ref].after_tax)
    out["against_macro"] = {"gates": g, "gap": gp["gap"], "p": gp["p"], "mdd_gap": out["rows"][c]["max_drawdown"] - out["rows"][ref]["max_drawdown"], "last12": last_months(cs[c].after_tax, cs[ref].after_tax, 12),
                            "last3": last_months(cs[c].after_tax, cs[ref].after_tax, 3)}
    return out


def entry_dates_block(w: World, funds: pd.DataFrame, cands) -> dict:
    """The portfolio from three later entry dates: the headline gap to the base of each candidate with its P and the drawdown gap (no gates)."""
    out = {}
    for d in WIN["entry_dates"]:
        b = p_block(w, p_ruler(w, funds, str(d), None, f"P|{d}"), cands, gates=False)
        out[str(d)] = {n: {"gap": r["vs_base"]["gap"], "p": r["vs_base"]["p"], "delta_mdd": r["delta_mdd"], "cagr": r["cagr"]} for n, r in b["rows"].items() if n != "BASE"}
    return out


# ---- block G: the diagnosis of 2026 --------------------------------------------------------------------------------------------

def diag_block(w: World, cut_end: str) -> dict:
    """The page's real TQQQ (next-open fill, 10 bps) between the two dates of meta.yaml `DIAG_2026`: the full rule, the SMA alone, the fund held, MACRO (ruler S, before tax), the return in the sessions the trend held
    and in the sessions a dip held, and the sessions in the shield."""
    d = WIN["DIAG_2026"]
    a, b = str(d["from"]), str(d["to"])
    nd = w.close["^NDX"].dropna().loc[:cut_end]
    nd = nd[nd > 0]
    st = C.states_of(nd, C.DEFAULT)
    wts = page_states(nd)
    tq = w.tqqq.loc[:cut_end]
    idx = tq.index.intersection(nd.index)
    real = C.page_real(tq.loc[idx], w.close["^IRX"])
    arrs = (real["fund"].to_numpy(), real["cash"].to_numpy(), "OPEN", C.PAGE_COST, real["gap"].to_numpy(), real["intra"].to_numpy())
    rets = {k: pd.Series(C.fill_returns(pd.Series(wts[k], nd.index).reindex(idx).to_numpy(), *arrs[:2], arrs[2], arrs[3], arrs[4], arrs[5]), idx).loc[a:b] for k in ("FULL", "SMA")}
    out: dict = {"window": [a, b]}
    for k, r in rets.items():
        nav = (1 + r).cumprod()
        out[f"{k}_OPEN"] = {"ret": float(nav.iloc[-1] - 1), "max_drawdown": float((nav / nav.cummax() - 1).min())}
    bh = real["fund"].iloc[1:].loc[a:b]
    out["BH"] = float((1 + bh).prod() - 1)
    tr = pd.Series(st["trend"].to_numpy(bool), nd.index).reindex(idx).shift(1).fillna(False).loc[a:b].to_numpy(bool)
    dp = (pd.Series((st["dip"].to_numpy(bool) & ~st["trend"].to_numpy(bool)), nd.index).reindex(idx).shift(1).fillna(False)).loc[a:b].to_numpy(bool)
    r = rets["FULL"]
    out["legs"] = {"trend": float((1 + r[tr]).prod() - 1), "dip": float((1 + r[dp]).prod() - 1)}
    out["shield_days"] = int(st["shield"].reindex(r.index).sum())
    R = s_ruler(w, "DIAG", a, b)
    h = head(R.pre("MACRO|1", held(R, w, "MACRO")), R.cash)
    out["macro"] = float(R.pre("MACRO|1", held(R, w, "MACRO")).iloc[-1] / R.pre("MACRO|1", held(R, w, "MACRO")).iloc[0] - 1)
    out["macro_max_drawdown"] = h["max_drawdown"]
    return out


# ---- identities ---------------------------------------------------------------------------------------------------

def identities(w: World, p_main: Ruler, sample: pd.DataFrame) -> dict:
    """The identities of meta.yaml: the base slice and the final portfolio against studies trend-sleeve/001 and portfolio/000, the panel against `dip_shield`, the engine against study trend-sleeve/003's curve, the weights that sum to 1, the absence of
    look-ahead (20 cuts of the historical path) and the Monte Carlo that does not depend on the number of workers (one chunk with 1 and 2 workers)."""
    spec, out = META["integrity"], {}
    S = s_ruler(w, "id|S", str(WIN["MAIN"]["from"]))
    h = head(S.curves("BASE", held(S, w, "BASE")).net, S.cash)
    h15 = head(p_main.curves("BASE|1", p_weights(p_main, w, "BASE")).net, p_main.cash)
    for name, hh in (("S_base_is_017", h), ("FINAL_base_is_015", h15)):
        s = spec[name]
        row = {"tolerance": s["tolerance"]}
        for key, got in (("cagr_key", hh["cagr"]), ("mdd_key", hh["max_drawdown"])):
            if key in s:
                want = C15.cited(s["study"], s[key])
                row[key[:-4]] = {"this": got, "cited": want["value"], "source": want["source"], "abs_diff": abs(got - want["value"])}
        out[name] = row
    from oq_tools.signals.composite import dip_shield, dip_shield_panel
    rng = np.random.default_rng(SEED)
    q = w.levels["QQQ"].dropna()
    starts = rng.choice(np.arange(0, len(q) - 2600), 20, replace=False)
    cols = pd.DataFrame({i: q.iloc[s0: s0 + 2500].to_numpy() / q.iloc[s0] for i, s0 in enumerate(starts)})
    worst = 0
    for cell in (C.DEFAULT, C.ADOPTED):
        kw = C.cell_params(cell)
        pan = dip_shield_panel(cols, **kw)
        for i in cols:
            ref = dip_shield(cols[i], **kw)
            worst = max(worst, max(int(np.abs(pan[k][i].to_numpy().astype(int) - ref[k].to_numpy().astype(int)).max()) for k in ("trend", "dip", "shield", "half")))
    out["panel_is_dip_shield"] = {"max_abs_diff": float(worst), "tolerance": 0.0, "paths": 20}
    r = sample
    first_ok = r.iloc[: C.WARM + 252 * 3 + 5]
    spec1 = {"SMA_X3": ("sma", C.X3, C.IEF, "x1")}
    win = C.history_windows(first_ok, spec1, 3)
    n = win["n"]
    liq = float(win["res"][("SMA_X3", n, "liq")][0])
    R = Ruler("id|engine", C21.frame(w.levels, SLICE_COLS, str(win["dates"][0].date()), str(r.index[C.WARM + n - 1].date())))
    eq = R.curves("TAT", held(R, w, "TAT-NDX200"))
    years = n / C.PPY
    out["engine_is_simulator"] = {"engine_cagr": liq ** (1 / years) - 1, "curve_cagr": float(eq.after_tax.iloc[-1] / INITIAL) ** (1 / years) - 1, "tolerance": 0.002}
    out["engine_is_simulator"]["abs_diff"] = abs(out["engine_is_simulator"]["engine_cagr"] - out["engine_is_simulator"]["curve_cagr"])
    sums = [float((held(S, w, n_).sum(axis=1) - 1).abs().max()) for n_ in (*RULES, "BASE", "MACRO", "TAT-NDX200", "TAT-NDXDIP-MACRO", "DIP-ADOPTED_CASH", "OCTA_K6_TQQQ")]
    sums += [float((p_weights(p_main, w, n_).sum(axis=1) - 1).abs().max()) for n_ in ("BASE", "MACRO", "TAT-NDXDIP-MACRO", "DIP-ADOPTED_CASH", "D_FULL")]
    out["weights_sum"] = {"max_abs_diff": max(sums), "tolerance": 1e-12}
    specs = stage2_specs([C.ADOPTED], "NDX")
    arr = r[list(C.SAMPLE)].to_numpy(np.float32)
    full = C.make_codes(C.expand(arr[None]), specs)
    changed = 0
    for t in rng.choice(np.arange(400, len(arr)), 20, replace=False):
        part = C.make_codes(C.expand(arr[None, : t + 1]), specs)
        changed += int(any(int(part[k][0][t]) != int(full[k][0][t]) for k in full))
    out["no_look_ahead"] = {"changed": int(changed), "cuts": 20, "tolerance": 0}
    rows = arr
    res = [C.run_scenario(rows, 63, specs, paths=4, chunk=2, T=C.WARM + 300, workers=k, marks=(300,)) for k in (1, 2)]
    out["mc_reproducible"] = {"max_abs_diff": float(max(np.abs(res[0][k] - res[1][k]).max() for k in res[0])), "tolerance": 0.0, "paths": 4, "chunks": 2}
    return out


def cited_block() -> dict:
    return {k: {kk: C15.cited(v["study"], key) for kk, key in v["keys"].items()} for k, v in META["cited"].items()}


# ---- the run --------------------------------------------------------------------------------------------------------

def run() -> tuple[dict, dict]:
    t0 = time.time()
    w = World()
    t0 = tick("world", t0)
    s: dict = {"data": {"end": w.end, "sessions_spysim": int(len(w.cal))}}
    s["replication"] = {"PAGE_END": replication_block(w, str(WIN["PAGE_END"]["to"])), "END": replication_block(w, None)}
    s["diag_2026"] = diag_block(w, str(WIN["PAGE_END"]["to"]))
    t0 = tick("replication", t0)
    s["rules"] = rules_all(w)
    t0 = tick("rules", t0)
    s["grid"] = grid_block(w)
    t0 = tick("grid", t0)
    s["selection"] = selection_block(w, s["grid"])
    t0 = tick("selection", t0)
    s["telltale"], tt = telltale_block(w)
    t0 = tick("telltale", t0)
    picks = [c for c in s["selection"]["criteria"]["picks"].values() if c != C.ADOPTED]
    pick_names = list(dict.fromkeys(dname(c, "CASH") for c in picks))
    for c in dict.fromkeys(picks):
        w.add_dip(dname(c, "CASH"), c, "TQQQ", "CASH", macro=False)
    cands = list(dict.fromkeys([*META["decision_rule"]["candidates"], *pick_names]))
    mom = store.read("factor", "MOM") / 100
    S13, *_ = R13.build(w.px, mom)
    funds, _ = R15.extended(S13.funds, w.px, R15.META["costs"]["er"]["JPFP"])
    p_main = p_ruler(w, funds, str(WIN["MAIN"]["from"]), None, "P|MAIN")
    s["portfolio"] = {"MAIN": p_block(w, p_main, cands), "D1": p_block(w, p_main, cands, lag=2), "CUT": p_block(w, p_ruler(w, funds, str(WIN["MAIN"]["from"]), NA_TO, "P|CUT"), cands),
                      "E1": p_block(w, p_ruler(w, funds, "2010-01-04", None, "P|E1"), cands)}
    s["portfolio"]["entry_dates"] = entry_dates_block(w, funds, cands)
    t0 = tick("portfolio", t0)
    s["identities"] = identities(w, p_main, sample_of(w, "NDX"))
    s["cited"] = cited_block()
    n_sel = 2 * len(s["selection"]["top20"]) - 2 * int(C.DEFAULT in s["selection"]["top20"])
    s["trials"] = {"ruler_b": 8, "grid": 2 * len(C.GRID), "selection_x2": n_sel, "macro_versions": 2 * len(s["selection"]["cells"]), "adopted_ief": 1, "octa": 1}
    s["trials"]["counted"] = int(sum(s["trials"].values()))
    s["trials"]["registered"] = META["n_trials"]
    s["family"] = {"n": int(FAMILY_N), "also_at": VALIDATION["dsr_also_at_n"]}
    s["candidates"] = cands
    s = R13._plain(s)
    s["parity"] = parity(s)
    s["hypotheses"] = R13._plain(hypotheses(s))
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    tick("summary", t0)
    return s, {"w": w, "tt": tt}


# ---- the hypotheses and the parity ---------------------------------------------------------------------------------

def mc2(s: dict, u: str, scn: str, name: str, years: int = 20) -> dict:
    return s["selection"]["stage2"][u]["mc"][scn][str(years)][name]


def persistence(s: dict, name: str) -> dict:
    """Study trend-sleeve/006's persistence criterion on the Nasdaq, at 20 years: P(above QQQ) at least 0.90 in b63 and 0.75 in `cut`, P(below the capital) at most 0.05 in b63 and a median ratio to QQQ above 1 in each scenario."""
    c = BARS["h12"]
    checks = {"p_b63": mc2(s, "NDX", "b63", name)["p_beat_x1"] >= c["p_b63_min"], "p_cut": mc2(s, "NDX", "cut", name)["p_beat_x1"] >= c["p_cut_min"], "p_below": mc2(s, "NDX", "b63", name)["p_below"] <= c["p_below_max"],
              "ratio": all(mc2(s, "NDX", k, name)["ratio_x1_median"] > 1 for k in c["scenarios"])}
    return {"checks": {k: bool(v) for k, v in checks.items()}, "winner": bool(all(checks.values()))}


def hypotheses(s: dict) -> dict:
    b, out = BARS, {}
    rep = s["replication"]["PAGE_END"]
    c = b["h1"]
    sy, re_ = rep["synthetic"]["FULL_NEXT"], rep["real"]["FULL_OPEN"]
    out["H1"] = {"pass": bool(abs(sy["cagr"] - c["syn_cagr"]) <= c["cagr_tol"] and abs(re_["cagr"] - c["real_cagr"]) <= c["cagr_tol"] and abs(sy["max_drawdown"] - c["syn_mdd"]) <= c["mdd_tol"]
                              and abs(re_["max_drawdown"] - c["real_mdd"]) <= c["mdd_tol"]), "synthetic": [sy["cagr"], sy["max_drawdown"]], "real": [re_["cagr"], re_["max_drawdown"]]}
    sn = rep["synthetic"]
    out["H2"] = {"pass": bool(sn["DIP_NEXT"]["max_drawdown"] < sn["SMA_NEXT"]["max_drawdown"] and all(sn["FULL_NEXT"]["cagr"] > sn[f"{k}_NEXT"]["cagr"] for k in ("SMA", "SHIELD", "DIP"))),
                 "mdd": {k: sn[f"{k}_NEXT"]["max_drawdown"] for k in ("SMA", "SHIELD", "DIP", "FULL")}, "cagr": {k: sn[f"{k}_NEXT"]["cagr"] for k in ("SMA", "SHIELD", "DIP", "FULL")}}
    c = b["h3"]
    r = s["rules"]["NA"]["rows"]["D_FULL"]
    v = r[f"vs_{c['against']}"]
    out["H3"] = {"pass": bool(v["gap"] >= c["gap_min"] and v["p"] >= c["p_min"]), "gap": v["gap"], "p": v["p"], "cagr": r["after_tax"]["cagr"], "ref_cagr": s["rules"]["NA"]["rows"][c["against"]]["after_tax"]["cagr"]}
    c = b["h4"]
    g = s["grid"]["NDX"]
    out["H4"] = {"pass": bool(g["share_beat_ref"] >= c["share_min"] and g["default_rank"] <= c["default_rank_max"]), "share": g["share_beat_ref"], "n_beat": g["n_beat_ref"], "default_rank": g["default_rank"]}
    p1 = s["rules"]["P1"]["rows"]
    out["H5"] = {"pass": bool(p1["S_FULL"]["after_tax"]["cagr"] < p1["BASE"]["after_tax"]["cagr"]), "s_full": p1["S_FULL"]["after_tax"]["cagr"], "tat_sma200": p1["BASE"]["after_tax"]["cagr"]}
    c = b["h6"]
    cr = s["selection"]["criteria"]
    out["H6"] = {"pass": bool(cr["filter_max"] < c["filter_p_min"] and cr["band4_picks"] >= c["criteria_on_band_4_min"]), "filter_max": cr["filter_max"], "band4_picks": cr["band4_picks"], "picks": cr["picks"]}
    c = b["h7"]
    p63, pcut = mc2(s, "NDX", "b63", "DIP-MACRO-ADOPTED")["p_beat_macro"], mc2(s, "NDX", "cut", "DIP-MACRO-ADOPTED")["p_beat_macro"]
    out["H7"] = {"pass": bool(p63 >= c["nasdaq_b63_min"] and pcut <= c["nasdaq_cut_max"]), "b63": p63, "cut": pcut}
    c = b["h8"]
    ps = mc2(s, "SPX", "b63", "DIP-MACRO-ADOPTED")["p_beat_macro"]
    pw = s["selection"]["stage2"]["SPX"]["windows"]["20"]["strategies"]["DIP-MACRO-ADOPTED"]["p_beat_macro"]
    out["H8"] = {"pass": bool(ps < c["sp_b63_max"] and pw < c["sp_windows_max"]), "b63": ps, "windows": pw}
    c = b["h9"]
    gap = {k: mc2(s, "NDX", k, "DIP-MACRO-ADOPTED")["cagr"]["p50"] - mc2(s, "NDX", k, "DIP-ADOPTED_CASH")["cagr"]["p50"] for k in c["scenarios"]}
    out["H9"] = {"pass": bool(all(v >= 0 for v in gap.values())), "gap": gap}
    c = b["h10"]
    p10 = mc2(s, "NDX", "b63", "TAT-NDXDIP-MACRO")["p_beat_x1"]
    w10 = s["telltale"]["NDX"]["strategies"]["TAT-NDXDIP-MACRO"]["telltale"]["20"]["p_gt1"]
    out["H10"] = {"pass": bool(c["p_b63_min"] <= p10 < c["p_b63_max"] and w10 >= c["windows_min"]), "p_b63": p10, "windows": w10}
    c = b["h11"]
    d11 = {k: mc2(s, "NDX", k, "TAT-NDXDIP-MACRO")["p_beat_x1"] - mc2(s, "NDX", k, "DIP-MACRO-ADOPTED")["p_beat_x1"] for k in c["scenarios"]}
    out["H11"] = {"pass": bool(all(v >= 0 for v in d11.values())), "gap": d11}
    versions = [n for n in s["selection"]["stage2"]["NDX"]["strategies"] if n.startswith("DIP-") or n == "TAT-NDXDIP-MACRO"]
    pers = {n: persistence(s, n) for n in versions}
    out["H12"] = {"pass": bool(not any(v["winner"] for v in pers.values())), "winners": [n for n, v in pers.items() if v["winner"]], "checks_passed": {n: int(sum(v["checks"].values())) for n, v in pers.items()}}
    cands = s["portfolio"]["MAIN"]["candidates"]
    sw = {n: bool(v["decision"]["swap"]) for n, v in cands.items()}
    out["H13"] = {"pass": bool(not any(sw.values())), "swap": sw, "p": {n: v["p_cagr"] for n, v in cands.items()}, "rule_gates_passed": {n: int(sum(v["decision"]["gates_detail"].values())) for n, v in cands.items()}}
    return out


def parity(s: dict) -> dict:
    """The post's numbers (meta.yaml legacy_parity) against this study's, cell by cell: the tolerance is in the meta; a cell outside it is a row of What changed."""
    cells: list = []
    P = LP
    rep = s["replication"]["PAGE_END"]
    for kind, key, fill in (("synthetic", "synthetic", "NEXT"), ("real", "real", "OPEN")):
        for k, (cagr, mdd) in {m: P["page"][key][m] for m in ("FULL", "SMA", "SHIELD", "DIP")}.items():
            got = rep[key][f"{k}_{fill}"]
            pcell(cells, f"page {kind}", f"{k} CAGR", cagr, got["cagr"], "cagr")
            pcell(cells, f"page {kind}", f"{k} max drawdown", mdd, got["max_drawdown"], "mdd")
        pcell(cells, f"page {kind}", "buy and hold CAGR", P["page"][key]["bh_cagr"], rep[key]["BH"]["cagr"], "cagr")
    for k, v in P["page"]["post_sma_only"].items():
        pcell(cells, f"page {k}", "SMA alone CAGR (the post's rounded number)", v, rep[k if k == "synthetic" else "real"][f"SMA_{'NEXT' if k == 'synthetic' else 'OPEN'}"]["cagr"], "cagr")
    for era, v in P["page"]["eras_synthetic"].items():
        pcell(cells, "page synthetic eras", f"FULL CAGR {era}", v, rep["synthetic"]["FULL_NEXT"]["eras"][era], "era_cagr")
    na = {**s["rules"]["SP_NA"]["rows"], **s["rules"]["NA"]["rows"]}
    for name, key in (("D_FULL", "D_FULL"), ("D_FULL_QLD", "D_FULL_QLD"), ("NDX_SMA_TQQQ", "TAT-NDX200"), ("SPX_SMA_UPRO", "SMA_UPRO_CASH"), ("TQQQ_BH", "TQQQ_BH")):
        post = P["rules_ruler_b"][name]
        pcell(cells, "rules, ruler B", f"{name} CAGR after tax", post["cagr"], na[key]["after_tax"]["cagr"], "cagr")
        pcell(cells, "rules, ruler B", f"{name} max drawdown after tax", post["mdd"], na[key]["after_tax"]["max_drawdown"], "mdd")
        if "switches" in post:
            pcell(cells, "rules, ruler B", f"{name} switches a year", post["switches"], na[key]["switches"], "cagr", tol=0.25 * post["switches"])
    for name, key in {"TQQQ": "D_FULL", "QLD": "D_FULL_QLD", "UPRO": "S_FULL", "SSO": "S_FULL_SSO"}.items():
        pcell(cells, "rules, vehicles", f"{name} CAGR after tax", P["rules_ruler_b"]["vehicles"][name], na[key]["after_tax"]["cagr"], "cagr")
    g, pg = s["grid"]["NDX"], P["grid_ndx"]
    pcell(cells, "grid", "cells beating the SMA", pg["cells_beating_sma"], g["n_beat_ref"], "rank", tol=0.1 * pg["cells_beating_sma"])
    for k in ("median", "p10", "p90"):
        pcell(cells, "grid", f"{k} CAGR of the cells", pg[k], g[k], "cagr")
    pcell(cells, "grid", "SMA control CAGR", pg["sma"], g["ref"], "cagr")
    pcell(cells, "grid", "default rank", pg["default_rank"], g["default_rank"], "rank")
    pcell(cells, "grid", "best cell CAGR", pg["best_cagr"], g["best_cagr"], "cagr")
    pcell(cells, "grid", "band-4 cells among the best 7", pg["top7_band_4"], g["top7_band_4"], "rank", tol=2)
    sel, ps = s["selection"], P["selection"]
    pcell(cells, "selection", "best filter probability", ps["filter_max_p"], sel["criteria"]["filter_max"], "filter_p")
    pcell(cells, "selection", "gain of the QQQ exit at 20 years (median CAGR, b63)", ps["exit_qqq_gain_pp"],
          mc2(s, "NDX", "b63", "DIP-MACRO-ADOPTED")["cagr"]["p50"] - mc2(s, "NDX", "b63", "DIP-ADOPTED_CASH")["cagr"]["p50"], "cagr")
    for k, v in ps["picks"].items():
        pcell(cells, "selection", f"the {k} criterion picks the legacy's cell", 1.0, float(sel["criteria"]["picks"][k] == v), "rank", tol=0.0)
    for u, key in (("NDX", "mc_nasdaq_b63_20y"), ("SPX", "mc_sp_b63_20y")):
        for st, v in P[key].items():
            name = st.replace("DIP-DEFAULT_CASH", dname(C.DEFAULT, "CASH"))
            got = mc2(s, u, "b63", name)
            for q, post in zip(("p1", "p10", "p50", "mean", "p90", "p99"), v["q"]):
                pcell(cells, f"mc {u} b63 20y", f"{st} CAGR {q}", post, got["cagr"][q], "mc_cagr")
            pcell(cells, f"mc {u} b63 20y", f"{st} median max drawdown", v["mdd"], got["mdd_median"], "mc_mdd")
            if "p_macro" in v:
                pcell(cells, f"mc {u} b63 20y", f"{st} P(above MACRO)", v["p_macro"], got["p_beat_macro"], "mc_p")
    for u, key in (("NDX", "nasdaq"), ("SPX", "sp")):
        for scn, (med, p) in P["stress_20y"][key].items():
            got = mc2(s, u, scn, "DIP-MACRO-ADOPTED")
            pcell(cells, f"stress {u} 20y", f"{scn} median CAGR", med, got["cagr"]["p50"], "mc_cagr")
            pcell(cells, f"stress {u} 20y", f"{scn} P(above MACRO)", p, got["p_beat_macro"], "mc_p")
    for u, key in (("NDX", "nasdaq"), ("SPX", "sp")):
        for h, post in P["windows_p_above_macro"][key].items():
            got = s["selection"]["stage2"][u]["windows"].get(str(h))
            if got:
                pcell(cells, f"windows {u}", f"{h}y share of windows above MACRO", post, got["strategies"]["DIP-MACRO-ADOPTED"]["p_beat_macro"], "windows_p")
    eras = s["telltale"]["SPX"]
    for st, post in P["sp_eras_cagr"].items():
        got = list(eras["eras_bench"].values()) if st == "X1_BH" else list(eras["strategies"][st]["eras"].values())
        for (era, g_), v in zip(zip(WIN["SP_ERAS"], got), post):
            pcell(cells, "S&P eras", f"{st} CAGR {era}", v, g_, "era_cagr")
    tl, t20 = P["telltale_legacy"], mc2(s, "NDX", "b63", "TAT-NDXDIP-MACRO")
    pcell(cells, "telltale", "P(above QQQ) at 20 years, b63", tl["p_gt1_mc20_b63"], t20["p_beat_x1"], "mc_p", "the legacy filled at the open with a one-session delay and counted the real account")
    pcell(cells, "telltale", "median ratio to QQQ at 20 years, b63 (log ratio to the legacy)", 0.0, float(np.log(t20["ratio_x1_median"] / tl["ratio_median"])), "mc_cagr", tol=float(np.log(1.25)))
    pcell(cells, "telltale", "median excess a year over QQQ", tl["excess_ann_p50"], t20["ratio_x1_median"] ** (1 / 20) - 1, "mc_cagr")
    d, pd_ = s["diag_2026"], P["diag_2026"]
    pcell(cells, "diagnosis 2026", "FULL_OPEN return", pd_["FULL_OPEN"][0], d["FULL_OPEN"]["ret"], "ret")
    pcell(cells, "diagnosis 2026", "FULL_OPEN max drawdown", pd_["FULL_OPEN"][1], d["FULL_OPEN"]["max_drawdown"], "mdd")
    pcell(cells, "diagnosis 2026", "SMA_OPEN return", pd_["SMA_OPEN"][0], d["SMA_OPEN"]["ret"], "ret")
    pcell(cells, "diagnosis 2026", "SMA_OPEN max drawdown", pd_["SMA_OPEN"][1], d["SMA_OPEN"]["max_drawdown"], "mdd")
    pcell(cells, "diagnosis 2026", "TQQQ held return", pd_["BH"], d["BH"], "ret")
    pcell(cells, "diagnosis 2026", "MACRO return", pd_["macro"], d["macro"], "ret")
    for k, v in pd_["legs"].items():
        pcell(cells, "diagnosis 2026", f"{k} leg return", v, d["legs"][k], "ret")
    pcell(cells, "diagnosis 2026", "sessions in the shield", pd_["shield_days"], d["shield_days"], "rank", tol=2)
    pg_, mn = P["post_gates"], s["portfolio"]["MAIN"]["against_macro"]
    pcell(cells, "post gates (against MACRO, portfolio)", "PBO", pg_["pbo"], mn["gates"]["detail"]["pbo"], "mc_p")
    pcell(cells, "post gates (against MACRO, portfolio)", "gates passed of 7", pg_["passed"], mn["gates"]["all_passed"], "rank", tol=1)
    pcell(cells, "post gates (against MACRO, portfolio)", "CAGR gap", pg_["gap_portfolio"], mn["gap"], "cagr")
    pcell(cells, "post gates (against MACRO, portfolio)", "P(beats MACRO)", pg_["p"], mn["p"], "mc_p")
    within = [c for c in cells if c["within"] is not None]
    return {"cells": cells, "n": len(cells), "within": int(sum(c["within"] for c in within)), "outside": [c for c in within if not c["within"]]}


# ---- tables (read from the summary alone, so `--tables` rebuilds them with no run) -----------------------------------

def tb(rows: list[dict], cols: list[str]) -> str:
    """A markdown table; the cells of the grid are named `band|rsi|vol|stop|roc`, so a pipe inside a value is escaped."""
    return markdown_table([{k: v.replace("|", "\\|") if isinstance(v, str) else v for k, v in r.items()} for r in rows], cols)


def pc(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:.{d}f}%"


def pp(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:+.{d}f}"


def f2(x, d: int = 2) -> str | None:
    return None if x is None else f"{x:.{d}f}"


def t_data(s: dict) -> str:
    rows = [{"item": "series end (simulated total returns)", "value": s["data"]["end"]}, {"item": "sessions of SPYSIM", "value": f"{s['data']['sessions_spysim']:,}"},
            {"item": "page cut (the legacy's end)", "value": s["replication"]["PAGE_END"]["cut"]}, {"item": "last session read", "value": s["replication"]["END"]["cut"]}]
    return tb(rows, ["item", "value"])


def t_page(s: dict) -> str:
    rows = []
    for kind, fills in (("synthetic", ("NEXT", "CLOSE")), ("real", ("OPEN", "NEXT", "CLOSE"))):
        for fill in fills:
            for k in ("FULL", "SMA", "SHIELD", "DIP", "NOROC"):
                r = s["replication"]["PAGE_END"][kind][f"{k}_{fill}"]
                rows.append({"fund": kind, "fill": fill, "rule": k, "CAGR": pc(r["cagr"]), "max DD": pc(r["max_drawdown"]), **{e: pc(v) for e, v in r["eras"].items() if e != "2000-02"}})
        rows.append({"fund": kind, "fill": "-", "rule": "held", "CAGR": pc(s["replication"]["PAGE_END"][kind]["BH"]["cagr"]), "max DD": pc(s["replication"]["PAGE_END"][kind]["BH"]["max_drawdown"])})
    return tb(rows, ["fund", "fill", "rule", "CAGR", "max DD", "1985-99", "2000-09", "2010-26"])


def t_page_end(s: dict) -> str:
    rows = []
    for tag in ("PAGE_END", "END"):
        for kind, fill in (("synthetic", "NEXT"), ("real", "OPEN")):
            r = s["replication"][tag][kind][f"FULL_{fill}"]
            rows.append({"cut": s["replication"][tag]["cut"], "fund": kind, "CAGR": pc(r["cagr"]), "max DD": pc(r["max_drawdown"]), "first": r["start"], "last": r["end"]})
    return tb(rows, ["cut", "fund", "CAGR", "max DD", "first", "last"])


def _rules_rows(block: dict, names=None, ref: str = "TAT-NDX200") -> list[dict]:
    rows = []
    for n in names or block["rows"]:
        r = block["rows"][n]
        v = r.get(f"vs_{ref}")
        rows.append({"rule": n, "CAGR after tax": pc(r["after_tax"]["cagr"]), "max DD": pc(r["after_tax"]["max_drawdown"], 0), "Sharpe": f2(r["after_tax"]["sharpe_post"]), "CAGR before tax": pc(r["pre_tax"]["cagr"]),
                     "switches/yr": f"{r['switches']:.1f}", "$10k after tax": f"{r['growth_10k']:,.0f}", f"gap to {ref} (pts)": pp(v["gap"]) if v else None, "P(beats)": f2(v["p"]) if v else None})
    return rows


COLS_R = ["rule", "CAGR after tax", "max DD", "Sharpe", "CAGR before tax", "switches/yr", "$10k after tax", "gap to TAT-NDX200 (pts)", "P(beats)"]


def t_rules(s: dict) -> str:
    return tb(_rules_rows(s["rules"]["NA"]), COLS_R)


def t_rules_sp(s: dict) -> str:
    rows = []
    for tag in ("P1", "M3", "SP_NA"):
        for r in _rules_rows(s["rules"][tag], ref="BASE"):
            rows.append({"window": tag, **r})
    return tb(rows, ["window", *COLS_R[:7], "gap to BASE (pts)", "P(beats)"])


def t_rules_eras(s: dict) -> str:
    rows = []
    for n, r in s["rules"]["NA"]["rows"].items():
        rows.append({"rule": n, **{f"{k} after tax": pc(v) for k, v in r["eras_after_tax"].items()}})
    return tb(rows, ["rule", *[f"{k} after tax" for k in WIN["ERAS"]]])


def t_rules_robust(s: dict) -> str:
    rows = []
    for tag, label in (("NA", "base, to 2026-09"), ("END", "to the last session"), ("E1", "from 2010-02-11"), ("D1", "one session later"), ("DELAY0", "same close (ceiling)"), ("COST_2X", "2x cost"), ("COST_3X", "3x cost")):
        for n in ("D_FULL", "TAT-NDXDIP-MACRO", "DIP-ADOPTED_CASH", "TAT-NDX200", "MACRO", "TQQQ_BH"):
            r = s["rules"][tag]["rows"][n]
            rows.append({"window": label, "rule": n, "CAGR after tax": pc(r["after_tax"]["cagr"]), "max DD": pc(r["after_tax"]["max_drawdown"], 0), "gap to TAT-NDX200 (pts)": pp((r.get("vs_TAT-NDX200") or {}).get("gap")), "P(beats)": f2((r.get("vs_TAT-NDX200") or {}).get("p"))})
    return tb(rows, ["window", "rule", "CAGR after tax", "max DD", "gap to TAT-NDX200 (pts)", "P(beats)"])


def t_grid(s: dict) -> str:
    rows = []
    for u in ("NDX", "SPX"):
        g = s["grid"][u]
        rows.append({"universe": u, "median": pc(g["median"]), "p10": pc(g["p10"]), "p90": pc(g["p90"]), "control": pc(g["ref"]), "cells above control": f"{g['n_beat_ref']} of 243", "cells above the SMA into cash": g["n_beat_cash_sma"],
                     "default rank": g["default_rank"], "adopted rank": g["adopted_rank"], "best": f"{g['best']} ({pc(g['best_cagr'])})", "band 4 in the best 7": g["top7_band_4"], "centre": g["centre"]})
    return tb(rows, ["universe", "median", "p10", "p90", "control", "cells above control", "cells above the SMA into cash", "default rank", "adopted rank", "best", "band 4 in the best 7", "centre"])


def t_grid_top(s: dict) -> str:
    g, rows = s["grid"]["NDX"], []
    for i, c in enumerate(g["top25"], 1):
        rows.append({"rank": i, "cell": c, "CAGR": pc(g["cells"][c]["cagr"]), "max DD": pc(g["cells"][c]["max_drawdown"], 0), "S&P rank": s["grid"]["SPX"]["rank"][c]})
    return tb(rows, ["rank", "cell", "CAGR", "max DD", "S&P rank"])


def t_selection(s: dict) -> str:
    cr, rows = s["selection"]["criteria"], []
    for i, c in enumerate(s["selection"]["top20"], 1):
        rows.append({"rank": i, "cell": c, "P(DIP above SMA_X3), b63 20y": f2(cr["filter_p"][c]), "median ratio 1885-1967": f2(cr["ratio_median_1885_1967"][c], 3), "mean rank": f2(cr["avg_rank"][c], 1)})
    return tb(rows, ["rank", "cell", "P(DIP above SMA_X3), b63 20y", "median ratio 1885-1967", "mean rank"])


def t_picks(s: dict) -> str:
    cr = s["selection"]["criteria"]
    rows = [{"criterion": k, "pick": v, "grid rank": s["grid"]["NDX"]["rank"][v], "band 4": "yes" if v.startswith("4|") else "no"} for k, v in cr["picks"].items()]
    rows.append({"criterion": "(fixed) adopted", "pick": C.ADOPTED, "grid rank": s["grid"]["NDX"]["rank"][C.ADOPTED], "band 4": "yes"})
    rows.append({"criterion": "(fixed) default", "pick": C.DEFAULT, "grid rank": s["grid"]["NDX"]["rank"][C.DEFAULT], "band 4": "no"})
    return tb(rows, ["criterion", "pick", "grid rank", "band 4"]) + f"\n\nBest filter probability {cr['filter_max']:.3f}; cells past the 0.90 filter: {cr['n_passed_filter']}; fallback used: {'yes' if cr['holdout_fallback'] else 'no'}."


MCOLS = ["strategy", "CAGR p10", "CAGR median", "CAGR p90", "P(below capital)", "median max DD", "P(above QQQ/SPY)", "P(above MACRO)", "P(above SMA_X3)"]


def _mc_rows(blk: dict, names=None) -> list[dict]:
    rows = []
    for n, v in blk.items():
        if names and n not in names:
            continue
        rows.append({"strategy": n, "CAGR p10": pc(v["cagr"]["p10"]), "CAGR median": pc(v["cagr"]["p50"]), "CAGR p90": pc(v["cagr"]["p90"]), "P(below capital)": f2(v["p_below"]), "median max DD": pc(v["mdd_median"], 0),
                     "P(above QQQ/SPY)": f2(v.get("p_beat_x1")), "P(above MACRO)": f2(v.get("p_beat_macro")), "P(above SMA_X3)": f2(v.get("p_beat_sma_x3"))})
    return rows


def t_mc_ndx(s: dict) -> str:
    return tb(_mc_rows(s["selection"]["stage2"]["NDX"]["mc"]["b63"]["20"]), MCOLS)


def t_mc_spx(s: dict) -> str:
    return tb(_mc_rows(s["selection"]["stage2"]["SPX"]["mc"]["b63"]["20"]), MCOLS)


def t_mc_scen(s: dict) -> str:
    rows = []
    for u in ("NDX", "SPX"):
        for scn, d in s["selection"]["stage2"][u]["mc"].items():
            for n in ("DIP-MACRO-ADOPTED", "DIP-ADOPTED_CASH", "TAT-NDXDIP-MACRO", "MACRO", "SMA_X3"):
                if n in d["20"]:
                    v = d["20"][n]
                    rows.append({"sample": u, "scenario": scn, "strategy": n, "CAGR median": pc(v["cagr"]["p50"]), "P(above QQQ/SPY)": f2(v.get("p_beat_x1")), "P(above MACRO)": f2(v.get("p_beat_macro")), "P(below capital)": f2(v["p_below"]),
                                 "median ratio to 1x": f2(v["ratio_x1_median"])})
    return tb(rows, ["sample", "scenario", "strategy", "CAGR median", "P(above QQQ/SPY)", "P(above MACRO)", "P(below capital)", "median ratio to 1x"])


def t_mc_horizons(s: dict) -> str:
    rows = []
    for y in ("10", "20", "30"):
        for n in ("DIP-MACRO-ADOPTED", "TAT-NDXDIP-MACRO", "MACRO", "X1_BH"):
            v = s["selection"]["stage2"]["NDX"]["mc"]["b63"][y][n]
            rows.append({"years": y, "strategy": n, "CAGR median": pc(v["cagr"]["p50"]), "P(above QQQ)": f2(v.get("p_beat_x1")), "P(below capital)": f2(v["p_below"]), "median max DD": pc(v["mdd_median"], 0)})
    return tb(rows, ["years", "strategy", "CAGR median", "P(above QQQ)", "P(below capital)", "median max DD"])


def t_windows(s: dict) -> str:
    rows = []
    for u in ("NDX", "SPX"):
        for y, d in s["selection"]["stage2"][u]["windows"].items():
            for n in ("DIP-MACRO-ADOPTED", "TAT-NDXDIP-MACRO", "MACRO", "SMA_X3"):
                v = d["strategies"].get(n)
                if v:
                    rows.append({"sample": u, "years": y, "windows": d["windows"], "strategy": n, "median CAGR": pc(v["cagr_median"]), "share above 1x": f2(v.get("p_beat_x1")), "share above MACRO": f2(v.get("p_beat_macro")), "share below capital": f2(v["p_below"])})
    return tb(rows, ["sample", "years", "windows", "strategy", "median CAGR", "share above 1x", "share above MACRO", "share below capital"])


def t_persistence(s: dict) -> str:
    h = s["hypotheses"]["H12"]
    rows = [{"version": n, "checks passed": f"{k} of 4", "P(above QQQ) b63": f2(mc2(s, "NDX", "b63", n)["p_beat_x1"]), "P(above QQQ) cut": f2(mc2(s, "NDX", "cut", n)["p_beat_x1"]), "P(below capital) b63": f2(mc2(s, "NDX", "b63", n)["p_below"]),
             "min median ratio": f2(min(mc2(s, "NDX", k, n)["ratio_x1_median"] for k in BARS["h12"]["scenarios"]))} for n, k in h["checks_passed"].items()]
    return tb(rows, ["version", "checks passed", "P(above QQQ) b63", "P(above QQQ) cut", "P(below capital) b63", "min median ratio"])


def t_telltale(s: dict) -> str:
    rows = []
    for u in ("NDX", "SPX"):
        for n, v in s["telltale"][u]["strategies"].items():
            rows.append({"sample": u, "strategy": n, "final ratio to 1x": f"{v['end_since_warmup']:,.2f}", **{f"{h}y": f2(t["p_gt1"]) for h, t in v["telltale"].items()}})
    return tb(rows, ["sample", "strategy", "final ratio to 1x", "1y", "3y", "5y", "10y", "15y", "20y", "30y"])


def t_eras(s: dict) -> str:
    e = s["telltale"]["SPX"]
    rows = [{"strategy": n, **{k: pc(x) for k, x in v["eras"].items()}} for n, v in e["strategies"].items()]
    rows.append({"strategy": "SPYSIM held", **{k: pc(x) for k, x in e["eras_bench"].items()}})
    return tb(rows, ["strategy", *WIN["SP_ERAS"]])


def t_diag(s: dict) -> str:
    d = s["diag_2026"]
    rows = [{"item": "FULL, real TQQQ, next open", "value": f"{pc(d['FULL_OPEN']['ret'])}; max DD {pc(d['FULL_OPEN']['max_drawdown'])}"}, {"item": "SMA alone", "value": f"{pc(d['SMA_OPEN']['ret'])}; max DD {pc(d['SMA_OPEN']['max_drawdown'])}"},
            {"item": "TQQQ held", "value": pc(d["BH"])}, {"item": "MACRO (ruler S, before tax)", "value": pc(d["macro"])}, {"item": "sessions the trend held (return)", "value": pc(d["legs"]["trend"])},
            {"item": "sessions a dip-buy held (return)", "value": pc(d["legs"]["dip"])}, {"item": "sessions in the shield", "value": d["shield_days"]}]
    return f"Window {d['window'][0]} to {d['window'][1]}.\n\n" + tb(rows, ["item", "value"])


def t_portfolio(s: dict) -> str:
    rows = []
    for tag, label in (("MAIN", "MAIN 2000 to the end"), ("CUT", "to the parity cut"), ("D1", "one session later"), ("E1", "from 2010")):
        for n, r in s["portfolio"][tag]["rows"].items():
            v = r.get("vs_base")
            rows.append({"window": label, "slice rule": n, "CAGR after tax": pc(r["cagr"]), "max DD": pc(r["max_drawdown"], 0), "Sharpe": f2(r["sharpe_post"]), "$10k": f"{r['growth_10k']:,.0f}", "gap to base (pts)": pp(v["gap"], 2) if v else None,
                         "P(beats base)": f2(v["p"]) if v else None, "max DD vs base (pts)": pp(r.get("delta_mdd")) if v else None})
    return tb(rows, ["window", "slice rule", "CAGR after tax", "max DD", "Sharpe", "$10k", "gap to base (pts)", "P(beats base)", "max DD vs base (pts)"])


def t_decision(s: dict) -> str:
    rows = []
    for tag, label in (("MAIN", "MAIN 2000 to the end"), ("CUT", "to the parity cut"), ("D1", "one session later"), ("E1", "from 2010")):
        for c, v in s["portfolio"][tag]["candidates"].items():
            g = v["gates"]
            rows.append({"window": label, "candidate": c, "P(CAGR above base)": f"{v['p_cagr']:.3f}", "gap (pts)": pp(v["gap"], 2), "max DD vs base (pts)": pp(v["mdd_gap"]), "rule gates": f"{sum(v['decision']['gates_detail'].values())} of 4",
                         "required gates": f"{g['required_passed']} of 5", "all gates": f"{g['all_passed']} of 7", "failed clauses": ", ".join(v["decision"]["failed"]) or "none", "swap": "yes" if v["decision"]["swap"] else "no"})
    return tb(rows, ["window", "candidate", "P(CAGR above base)", "gap (pts)", "max DD vs base (pts)", "rule gates", "required gates", "all gates", "failed clauses", "swap"])


def t_gates(s: dict) -> str:
    rows = []
    for c, v in s["portfolio"]["MAIN"]["candidates"].items():
        g = v["gates"]
        rows.append({"candidate": c, **{k: ("pass" if g["passes"][k] else "fail") for k in GATE_KEYS}, "PBO": f2(g["detail"]["pbo"]), "walk-forward": f"{g['detail']['walk_forward'][0]} of {g['detail']['walk_forward'][1]}",
                     **{f"DSR p at n={n}": f"{p:.3f}" for n, p in g["dsr_p_at_n"].items()}, "DSR p at the family n": f"{g['detail']['dsr_p_family']:.3f}", "last 12 months (pts)": pp(v["last12"]), "last 3 months (pts)": pp(v["last3"])})
    return tb(rows, ["candidate", *GATE_KEYS, "PBO", "walk-forward", *[f"DSR p at n={n}" for n in VALIDATION["dsr_also_at_n"]], "DSR p at the family n", "last 12 months (pts)", "last 3 months (pts)"])


def t_macro(s: dict) -> str:
    m = s["portfolio"]["MAIN"]["against_macro"]
    g = m["gates"]
    rows = [{"item": "gap to MACRO (pts a year)", "value": pp(m["gap"], 2)}, {"item": "P(beats MACRO)", "value": f2(m["p"])}, {"item": "max DD vs MACRO (pts)", "value": pp(m["mdd_gap"])},
            {"item": "gates passed", "value": f"{g['all_passed']} of 7 ({', '.join(k for k, v in g['passes'].items() if not v) or 'none'} fail)"}, {"item": "PBO", "value": f2(g["detail"]["pbo"])},
            {"item": "last 12 / last 3 months (pts)", "value": f"{pp(m['last12'])} / {pp(m['last3'])}"}]
    return tb(rows, ["item", "value"])


def t_entries(s: dict) -> str:
    rows = []
    for d, b in s["portfolio"]["entry_dates"].items():
        for n, r in b.items():
            rows.append({"entry": d, "slice rule": n, "CAGR after tax": pc(r["cagr"]), "gap to base (pts)": pp(r["gap"], 2), "P(beats base)": f2(r["p"]), "max DD vs base (pts)": pp(r["delta_mdd"])})
    return tb(rows, ["entry", "slice rule", "CAGR after tax", "gap to base (pts)", "P(beats base)", "max DD vs base (pts)"])


def t_trials(s: dict) -> str:
    t = s["trials"]
    rows = [{"block": "ruler B rules (the grid holds D_FULL and S_FULL)", "configs": t["ruler_b"]}, {"block": "grid, Nasdaq and S&P", "configs": t["grid"]}, {"block": "selection on the 2x fund, less the default's duplicates", "configs": t["selection_x2"]},
            {"block": "DIP-MACRO versions of the distinct cells, two universes", "configs": t["macro_versions"]}, {"block": "TAT-NDXDIP-MACRO", "configs": t["adopted_ief"]}, {"block": "OCTA_K6_TQQQ", "configs": t["octa"]},
            {"block": "counted here", "configs": t["counted"]}, {"block": "registered in meta.yaml and TRIALS.csv", "configs": t["registered"]}, {"block": "family n used by the deflated Sharpe", "configs": f"{s['family']['n']:,}"}]
    return tb(rows, ["block", "configs"])


def t_parity(s: dict) -> str:
    allc: dict = {}
    for c in s["parity"]["cells"]:
        allc.setdefault(c["step"], []).append(c)
    rows = [{"step": k, "cells": len(v), "within tolerance": sum(bool(x["within"]) for x in v if x["within"] is not None), "outside": sum(x["within"] is False for x in v)} for k, v in allc.items()]
    return tb(rows, ["step", "cells", "within tolerance", "outside"])


def t_parity_outside(s: dict) -> str:
    rows = []
    for c in s["parity"]["outside"]:
        if "log ratio" in c["cell"]:
            rows.append({"step": c["step"], "cell": c["cell"].replace(" (log ratio to the legacy)", ""), "legacy": "-", "rebuilt": f"x{float(np.exp(c['rebuilt'])):.2f} the legacy", "diff": "-"})
        else:
            rows.append({"step": c["step"], "cell": c["cell"], "legacy": f"{c['post']:.4f}", "rebuilt": f"{c['rebuilt']:.4f}", "diff": f"{c['rebuilt'] - c['post']:+.4f}"})
    return tb(rows, ["step", "cell", "legacy", "rebuilt", "diff"])


def t_cited(s: dict) -> str:
    rows = [{"study": k, "key": kk, "value": f"{v['value']:.4f}", "source": v["source"]} for k, d in s["cited"].items() for kk, v in d.items()]
    return tb(rows, ["study", "key", "value", "source"])


def t_identities(s: dict) -> str:
    rows = []
    for k, v in s["identities"].items():
        if "cagr" in v:
            for m in ("cagr", "mdd"):
                if m in v:
                    rows.append({"identity": f"{k}: {m}", "this study": f"{v[m]['this']:.6f}", "cited": f"{v[m]['cited']:.6f}", "abs diff": f"{v[m]['abs_diff']:.2e}"})
        elif "engine_cagr" in v:
            rows.append({"identity": k, "this study": f"{v['engine_cagr']:.6f}", "cited": f"{v['curve_cagr']:.6f}", "abs diff": f"{v['abs_diff']:.2e}"})
        else:
            d = v.get("max_abs_diff", v.get("changed"))
            rows.append({"identity": k, "this study": f"{d}", "cited": "0", "abs diff": f"{d:.2e}" if isinstance(d, float) else str(d)})
    return tb(rows, ["identity", "this study", "cited", "abs diff"])


BAR_TEXT = {"H1": "page replicated: synthetic FULL 37.0% / -83.9%, real 44.9% / -57.6% (CAGR within 0.5 pts, drawdown within 2 pts)", "H2": "DIP alone has a deeper max DD than SMA alone; FULL has the top CAGR of the four",
            "H3": "D_FULL beats TAT-NDX200 by >= 5 pts after tax with P >= 0.95", "H4": ">= 90% of the 243 cells beat TAT-NDX200 and the default ranks <= 25", "H5": "S_FULL < TAT-SMA200 on the S&P 1963-87 after tax",
            "H6": "no cell of the best 20 passes the 0.90 filter and >= 2 criteria pick a 4% band", "H7": "20y b63 P(above MACRO) >= 0.70 and `cut` <= 0.40, Nasdaq", "H8": "20y b63 on the S&P < 0.50 and the share of historical windows < 0.50",
            "H9": "DIP-MACRO-ADOPTED median CAGR >= DIP-ADOPTED_CASH in each of the six scenarios", "H10": "TAT-NDXDIP-MACRO P(above QQQ) in [0.60, 0.90) in b63 and >= 0.95 of the windows", "H11": "IEF no worse than cash for P(above QQQ) in b63, b21, b252, cut",
            "H12": "no version passes the persistence criterion", "H13": "TAT-NDXDIP-MACRO does not pass the swap rule in P"}
BAR_RESULT = {"H1": lambda h: f"synthetic {pc(h['synthetic'][0])} / {pc(h['synthetic'][1])}; real {pc(h['real'][0])} / {pc(h['real'][1])}",
              "H2": lambda h: "max DD " + ", ".join(f"{k} {pc(v, 0)}" for k, v in h["mdd"].items()) + "; CAGR " + ", ".join(f"{k} {pc(v)}" for k, v in h["cagr"].items()),
              "H3": lambda h: f"{pc(h['cagr'])} against {pc(h['ref_cagr'])}: {pp(h['gap'])} pts, P {h['p']:.2f}", "H4": lambda h: f"{h['n_beat']} of 243 ({pc(h['share'], 0)}), default rank {h['default_rank']}",
              "H5": lambda h: f"S_FULL {pc(h['s_full'])} against TAT-SMA200 {pc(h['tat_sma200'])}", "H6": lambda h: f"best filter P {h['filter_max']:.2f}; picks " + ", ".join(f"{k} {v}" for k, v in h["picks"].items()),
              "H7": lambda h: f"b63 {h['b63']:.2f}, cut {h['cut']:.2f}", "H8": lambda h: f"b63 {h['b63']:.2f}, windows {h['windows']:.2f}", "H9": lambda h: ", ".join(f"{k} {pp(v)}" for k, v in h["gap"].items()) + " pts",
              "H10": lambda h: f"b63 {h['p_b63']:.2f}, windows {h['windows']:.2f}", "H11": lambda h: ", ".join(f"{k} {v:+.2f}" for k, v in h["gap"].items()),
              "H12": lambda h: f"winners: {', '.join(h['winners']) or 'none'}", "H13": lambda h: ", ".join(f"{k} P {h['p'][k]:.2f} ({'swap' if h['swap'][k] else 'stays'})" for k in h["p"])}


def t_hyp(s: dict) -> str:
    rows = [{"hypothesis": k, "bar": BAR_TEXT[k], "result": BAR_RESULT[k](v), "verdict": "holds" if v["pass"] else "does not hold"} for k, v in s["hypotheses"].items()]
    return tb(rows, ["hypothesis", "bar", "result", "verdict"])


TABLES = (t_data, t_page, t_page_end, t_rules, t_rules_sp, t_rules_eras, t_rules_robust, t_grid, t_grid_top, t_selection, t_picks, t_mc_ndx, t_mc_spx, t_mc_scen, t_mc_horizons, t_windows, t_persistence, t_telltale, t_eras, t_diag,
          t_portfolio, t_decision, t_gates, t_macro, t_entries, t_trials, t_parity, t_parity_outside, t_cited, t_identities, t_hyp)


def write_tables(summary: dict) -> None:
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")


# ---- figures ---------------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    cu, bench = extra["tt"], extra["tt"][("NDX", "bench")]
    # fig01: the telltale curves relative to QQQ since 1987
    rel = pd.DataFrame({n: relative_equity(cu[("NDX", n)], bench) for n in ("X3_BH", "SMA_X3", "MACRO", "DIP-ADOPTED_CASH", "TAT-NDXDIP-MACRO")}).loc["1987":]
    rel["QQQ held"] = 1.0
    _save(charts.line(rel, title="The rules relative to QQQ held, 1987 to 2026", benchmark="QQQ held", dashes=True, log=True, y_title="ratio to QQQ (log, 1 = QQQ)", x_title="date", subtitle="Before tax, 5 bps a side; above 1 is ahead of the Nasdaq"), "fig01-relative-qqq.png")
    # fig02: the 243 cells sorted by CAGR, against the controls
    g = s["grid"]["NDX"]
    cs = pd.DataFrame({"CAGR": [100 * g["cells"][c]["cagr"] for c in g["order"]]}, index=[f"{i + 1}" for i in range(len(g["order"]))])
    _save(charts.bar(cs.iloc[::9], title="The 243 cells on the Nasdaq, one in nine from best to worst", subtitle=f"Before tax; the SMA200 into TQQQ makes {pc(g['ref'])}, the median cell {pc(g['median'])}", y_title="CAGR (% a year)", value_format="{:.1f}"), "fig02-grid-cells.png")
    # fig03: CAGR quantiles in the central scenario
    names = ("X1_BH", "MACRO", "SMA_X3", "DIP-ADOPTED_CASH", "DIP-MACRO-ADOPTED", "TAT-NDXDIP-MACRO")
    q = pd.DataFrame({n: {k: 100 * s["selection"]["stage2"]["NDX"]["mc"]["b63"]["20"][n]["cagr"][k] for k in ("p10", "p50", "p90")} for n in names}).T
    _save(charts.bar(q, title="Nasdaq Monte Carlo, 20 years, central scenario: CAGR after tax", subtitle="10th, 50th and 90th percentile of 10,000 paths", y_title="CAGR (% a year)", value_format="{:.1f}"), "fig03-mc-cagr.png")
    # fig04: P(above MACRO) by scenario, Nasdaq and S&P
    scn = list(s["selection"]["stage2"]["NDX"]["mc"])[:6]
    z = pd.DataFrame({u: {k: s["selection"]["stage2"][u]["mc"][k]["20"]["DIP-MACRO-ADOPTED"]["p_beat_macro"] for k in scn} for u in ("NDX", "SPX")})
    _save(charts.heatmap(z, title="P(DIP-MACRO-ADOPTED ends above MACRO) at 20 years, by scenario", subtitle="Nasdaq sample from 1986, S&P sample from 1885; each cell prints P", text=z.map(lambda v: f"{v:.2f}")), "fig04-p-above-macro.png")
    # fig05: share of historical windows above MACRO and above QQQ
    wd = {u: s["selection"]["stage2"][u]["windows"] for u in ("NDX", "SPX")}
    zz = pd.DataFrame({f"{u} {k}": {f"{h}y": wd[u][h]["strategies"]["DIP-MACRO-ADOPTED"][f"p_beat_{k}"] for h in wd[u]} for u in ("NDX", "SPX") for k in ("macro", "x1")})
    _save(charts.bar(zz, title="Historical windows: share in which DIP-MACRO-ADOPTED ends above MACRO and above the 1x fund", subtitle="Entry every 21 sessions after a warm-up; windows overlap", y_title="share of windows", value_format="{:.0%}"), "fig05-history-windows.png")
    # fig06: the rules by era after tax
    er = pd.DataFrame({n: {k: 100 * v for k, v in s["rules"]["NA"]["rows"][n]["eras_after_tax"].items()} for n in ("D_FULL", "TAT-NDXDIP-MACRO", "TAT-NDX200", "MACRO", "TQQQ_BH")}).T
    _save(charts.bar(er, title="The slice alone, after tax: CAGR by era", subtitle="Ruler S, 15% tax with the final liquidation", y_title="CAGR (% a year)", value_format="{:.1f}"), "fig06-rules-by-era.png")
    # fig07: the decision in P
    cand = s["portfolio"]["MAIN"]["candidates"]
    dd = pd.DataFrame({"candidate": list(cand), "gap": [v["gap"] * 100 for v in cand.values()], "mdd": [v["mdd_gap"] * 100 for v in cand.values()], "P": [f"{c} P={v['p_cagr']:.2f}" for c, v in cand.items()],
                       "who": ["swap" if v["decision"]["swap"] else "stays on the base" for v in cand.values()]})
    fig = charts.scatter(dd, x="mdd", y="gap", label="P", color="who", title="The candidates in the portfolio: gain over the base against the drawdown gap", subtitle="Swap needs P >= 0.95, four gates and a drawdown no more than 2 points deeper (the line at -2)",
                         x_title="max drawdown less the base's (points; negative = deeper)", y_title="CAGR gap to the base (points a year)")
    fig.add_vline(x=-2, line_dash="dash")
    fig.add_hline(y=0, line_dash="dot")
    lo, hi = dd["mdd"].min(), dd["mdd"].max()
    fig.update_xaxes(range=[lo - 2.5, hi + 2.5])
    _save(fig, "fig07-decision.png")
    # fig08: the page's ablation
    rp = s["replication"]["PAGE_END"]
    ab = pd.DataFrame({"synthetic 3x fund": {k: 100 * rp["synthetic"][f"{k}_NEXT"]["cagr"] for k in ("SMA", "SHIELD", "DIP", "FULL")}, "real TQQQ": {k: 100 * rp["real"][f"{k}_OPEN"]["cagr"] for k in ("SMA", "SHIELD", "DIP", "FULL")}})
    _save(charts.bar(ab, title="The page's ablation: CAGR of each piece (10 bps, no tax)", subtitle="The trend alone, + shield, + dip-buy, and the full rule", y_title="CAGR (% a year)", value_format="{:.1f}"), "fig08-page-ablation.png")


def csvs(s: dict) -> None:
    rows = [{"universe": u, "scenario": k, "years": y, "strategy": n, **{c: v for c, v in st.items() if not isinstance(v, (dict, list))}, **{f"cagr_{q}": x for q, x in st["cagr"].items()}}
            for u, b in s["selection"]["stage2"].items() for k, e in b["mc"].items() for y, d in e.items() for n, st in d.items()]
    pd.DataFrame(rows).to_csv(RESULTS / "mc.csv", index=False, float_format="%.8g")
    rows = [{"universe": u, "years": y, "strategy": n, "windows": d["windows"], **v} for u, b in s["selection"]["stage2"].items() for y, d in b["windows"].items() for n, v in d["strategies"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "windows.csv", index=False, float_format="%.8g")
    rows = [{"universe": u, "strategy": n, **{f"p_gt1_{h}": t["p_gt1"] for h, t in v["telltale"].items()}, "end_since_warmup": v["end_since_warmup"]} for u, b in s["telltale"].items() for n, v in b["strategies"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "telltale.csv", index=False, float_format="%.8g")
    rows = [{"window": tag, "rule": n, "cagr_after_tax": r["after_tax"]["cagr"], "max_drawdown": r["after_tax"]["max_drawdown"], "cagr_pre_tax": r["pre_tax"]["cagr"], "switches": r["switches"]} for tag, b in s["rules"].items() for n, r in b["rows"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "rules.csv", index=False, float_format="%.8g")
    rows = [{"universe": u, "cell": c, "rank": s["grid"][u]["rank"][c], **v} for u in ("NDX", "SPX") for c, v in s["grid"][u]["cells"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "grid.csv", index=False, float_format="%.8g")
    rows = [{"window": tag, "rule": n, "cagr": r["cagr"], "max_drawdown": r["max_drawdown"], "gap_to_base": (r.get("vs_base") or {}).get("gap"), "p": (r.get("vs_base") or {}).get("p")} for tag, b in s["portfolio"].items() if tag != "entry_dates" for n, r in b["rows"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "portfolio.csv", index=False, float_format="%.8g")
    pd.DataFrame(s["parity"]["cells"]).to_csv(RESULTS / "parity.csv", index=False)


def main() -> None:
    if "--tables" in sys.argv:        # the tables again from results/summary.json, with no run
        write_tables(json.loads((RESULTS / "summary.json").read_text()))
        return
    summary, extra = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    summary = R13._plain(summary)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    figures(summary, extra)
    write_tables(summary)
    csvs(summary)
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
