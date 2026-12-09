"""Study trend-sleeve/005: Aroon(180) +-60 against the SMA200 +-2% in the rotation of the leveraged ETFs of the Nasdaq and of the S&P: the page's replication (Part 1 of the post), the head to head on the six funds
with the same execution and costs (Part 2), the eras and buy-and-hold, the S&P before 1987, the grid of lengths and bands, the telltale against the Nasdaq buy-and-hold, the fifteen rules of the legacy and
the swap decision in study portfolio/000's final portfolio, the robustness and the legacy's own numbers.

`uv run python studies/trend-sleeve/005-aroon-vs-sma200/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, costs and the family come from meta.yaml, written before the first run. Study
return-stacking/004's, portfolio/000's, trend-sleeve/001's, trend-sleeve/002's, trend-sleeve/003's and trend-sleeve/004's code is loaded from their files, not copied. Nothing here writes to the database.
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

from oq_data import store
from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.gates import REQUIRED, run_gates
from oq_tools.validation.sharpe import dsr

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C20, C19, C18, C17, C15, C13 = C.load_020(), C.load_019(), C.load_018(), C.load_017(), C.load_015(), C.load_013()
R13, R15 = C.load_run_013(), C.load_run_015()
BARS, VALIDATION, SEED = META["bars"], META["validation"], META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["tax"]["rate"]
TEST = META["tests"]
LP = META["legacy_parity"]
TOL = LP["tolerance"]
WIN = META["windows"]
RULE = META["decision_rule"]["thresholds"]
INITIAL = C13.INITIAL
FAMILY_N = trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])
CUT = str(WIN["parity_cut"]["to"])                       # the post's and the legacy's end: 2026-09-30
REPL_CUT = str(WIN["replication_cut"]["to"])             # the legacy's end of the page's data: 2026-11-18
BASE_F = dict(R15.BASE_F)
SLICE_W = 0.20                                           # the slice of study portfolio/000's FINAL (30 RSST / 15 JPFP / 35 GDE / 20 slice), meta.yaml strategies.portfolio
SUB = "5 bps a side, no tax"
SUB_TAX = "5 bps a side, after the 15% tax with the final liquidation"
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
CARRY = ("QQQ", "QLD", "TQQQ", "SPY", "SSO", "UPRO", "CASH")
SP_COLS = ("SPY", "SSO", "UPRO", "CASH", "IEF", "SPXU")
ALL_COLS = ("SPY", "QQQ", "UPRO", "SSO", "QLD", "TQQQ", "IEF", "CASH", "SQQQ", "SPXU", "TMF")
RULES_ALL = tuple(C.RULES)
# the funds of study portfolio/000 need more series than this study registers; the list is the registered one plus study trend-sleeve/004's (which study portfolio/000's funds read) plus the three modifiers
_EXTRA = yaml.safe_load((C.STUDIES / "trend-sleeve/004-sleeve-signal-upgrades" / "meta.yaml").read_text())["datasets"]["tickers"]
TICKERS = list(dict.fromkeys([*META["datasets"]["tickers"], *_EXTRA]))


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


# ---- the market inputs and the states ---------------------------------------------------------------------------

class World:
    """The legs, the index closes and every state of the study on the full calendar (the sessions of SPYSIM, from 1885): the Aroon of each index, the SMA200 of each total-return series and the target
    weights of the fifteen rules, computed once."""

    def __init__(self):
        px = load_prices(TICKERS)
        self.px = px
        self.cal = px["SPYSIM"].dropna().index
        self.levels, self.raw = C.leg_levels(px), C.leg_levels(px, raw=True)
        close = {s: store.bars(s, provider="yfinance")["c"] for s in ("^NDX", "^GSPC", "^TYX", "^IRX")}
        self.close = close
        self.idx_px = {"NDX": C.index_price(close["^NDX"], self.cal), "SPX": C.index_price(close["^GSPC"], self.cal)}
        self.aroon = {k: C.on_calendar(C.aroon_state(v), self.cal) for k, v in self.idx_px.items()}
        self.sma = {k: C.on_calendar(C.sma_state(px[k].dropna()), self.cal) for k in ("SPYSIM", "QQQSIM")}
        self.decided = {r: C.rule_weights(self.idx_px[spec["sig"]], self.cal, spec) for r, spec in C.RULES.items()}
        self.page = C.page_frame(close["^NDX"], close["^TYX"], close["^IRX"])
        self.end = str(self.levels[list(ALL_COLS)].dropna().index[-1].date())

    def state(self, fund: str, rule: str) -> pd.Series:
        sig, under = C.FUNDS[fund]
        return self.aroon[sig] if rule == "Aroon" else self.sma[under]


class Ruler:
    """One ruler: a frame of fund levels (rebased to 1) and a cache of curves through study return-stacking/004's simulator with study trend-sleeve/003's final liquidation. A curve is named by the caller, who builds the weights."""

    def __init__(self, tag: str, f: pd.DataFrame, kind: str = "S"):
        # the simulator's `CASH` is uninvested money that earns nothing: the T-bill asset goes by `TBILL` (study return-stacking/004's name) in the frame and in the weights
        f = f.drop(columns="CASH") if "TBILL" in f and "CASH" in f else f.rename(columns={"CASH": "TBILL"})
        self.tag, self.f, self.kind = tag, f, kind
        self.idx, self.cash = f.index, f["TBILL"]
        self._c: dict = {}

    def curves(self, name: str, w: pd.DataFrame, *, cost: float = COST):
        """The curves of the weights `w` (always run with the 15% tax: the gross curve does not depend on it): gross, net (the final sale deferred), the liquidation value and `after_tax`."""
        key = (name, cost)
        if key not in self._c:
            w = w.rename(columns={"CASH": "TBILL"}).T.groupby(level=0).sum().T
            self._c[key] = C19.curve(w, self.f, cost, tax=TAX)
        return self._c[key]

    def pre(self, name: str, w: pd.DataFrame, **kw) -> pd.Series:
        return self.curves(name, w, **kw).gross

    def after(self, name: str, w: pd.DataFrame, **kw) -> pd.Series:
        return self.curves(name, w, **kw).after_tax

    def sliced(self, start: str, end: str | None = None, tag: str | None = None) -> "Ruler":
        return Ruler(tag or f"{self.tag}@{start}", cut(self.f, start, end), self.kind)


def cut(f: pd.DataFrame, start, end) -> pd.DataFrame:
    g = f.loc[ts(start):ts(end)]
    return g / g.iloc[0]


def s_ruler(w: World, tag: str, cols, start: str, end: str | None = None, raw: bool = False) -> Ruler:
    return Ruler(tag, C.frame(w.raw if raw else w.levels, cols, start, end))


def fund_weights(R: Ruler, w: World, fund: str, rule: str, lag: int = 1) -> pd.DataFrame:
    """The head-to-head weights of a fund: in the fund while the rule's state held `lag` sessions earlier is on, in CASH while off; `BH` is the fund always."""
    if rule == "BH":
        return pd.DataFrame({fund: 1.0}, R.idx)
    return C.held_weights(C.two_asset(w.state(fund, rule), fund, "CASH"), R.idx, "CASH", lag)


def rule_held(R: Ruler, w: World, rule: str, lag: int = 1) -> pd.DataFrame:
    spec = C.RULES[rule]
    return C.held_weights(w.decided[rule], R.idx, spec["off"], lag)


def switches_per_year(state: pd.Series, idx: pd.DatetimeIndex) -> float:
    """The changes of a 0/1 state inside the window, a year (the entry of a state that is already on at the window's start is not a trade)."""
    years = (idx[-1] - idx[0]).days / 365.25
    return float((state.reindex(idx).diff().abs().iloc[1:] > 0).sum() / years)


def gap_stats(a: pd.Series, b: pd.Series) -> dict:
    """The average yearly gain of `a` over `b` (monthly log difference) and P(a ends ahead) of the paired stationary bootstrap."""
    d = C.monthly_gap(a, b)
    return {"gap": C18.delta_annual(d), "p": C18.p_beats(d, paths=TEST["bootstrap"]["paths"], block=TEST["bootstrap"]["mean_block_months"], seed=SEED), "months": int(len(d))}


# ---- Part 1: the page's replication -------------------------------------------------------------------------------

def replication(w: World, cut: str) -> dict:
    """The page's strategy in the seven configurations on the data up to `cut` (the legacy's cut is 2026-11-18): CAGR, drawdown, the end value of 10,000, the 3x held, the switches a year, the drawdown
    of each crisis, the CAGR of the sub-periods and the weight set on the Friday before Black Monday."""
    df = w.page.loc[:cut]
    sub = {"1985-99": ("1985", "1999"), "2000-09": ("2000", "2009"), "2010-26": ("2010", "2026"), "2003-26": ("2003", "2026")}
    out: dict = {"data": [str(df.index[0].date()), str(df.index[-1].date())], "sessions": int(len(df))}
    for name, (cfg, delay) in C.REPLICATION.items():
        r = C.letftest(df, cfg, delay)
        s = C.nav_stats(r["strat"])
        item = {**s, "bh": C.nav_stats(r["bh"]), "switches": float((r["regime"] != r["regime"].shift()).sum() / s["years"]),
                "eras_mdd": {str(k): C.nav_stats(r["strat"].loc[str(a):str(b)])["max_drawdown"] for k, (a, b) in WIN["crises"].items()},
                "subperiods_cagr": {k: C.nav_stats(r["strat"].loc[a:b])["cagr"] for k, (a, b) in sub.items()},
                "bh_subperiods_cagr": {k: C.nav_stats(r["bh"].loc[a:b])["cagr"] for k, (a, b) in sub.items() if k in ("2010-26", "2003-26")}}
        if name == "R_POST":
            bm = r.loc["1987-10-14":"1987-10-21", ["regime", "weight", "strat"]]
            item["black_monday"] = {str(d.date()): [str(g), round(float(x), 4), round(float(y), 4)] for d, (g, x, y) in bm.iterrows()}
            item["black_monday_weight"] = float(r.loc["1987-10-19", "weight"])
        out[name] = item
    return out


# ---- Part 2: the head to head --------------------------------------------------------------------------------------

def era_table(curves: dict, funds) -> dict:
    """By era and fund: the CAGR of each rule and the gaps Aroon - SMA200, Aroon - buy-and-hold and SMA200 - buy-and-hold (fractions a year), from the curves before tax."""
    out = {}
    for fund in funds:
        a, s, b = (curves[(fund, r)] for r in ("Aroon", "SMA200", "BH"))
        out[fund] = {str(k): {"aroon": C.era_cagr(a, *v), "sma": C.era_cagr(s, *v), "bh": C.era_cagr(b, *v), "aroon_sma": C.era_gap(a, s, *v), "aroon_sma_log": C.era_log_gap(a, s, *v), "aroon_bh": C.era_gap(a, b, *v), "sma_bh": C.era_gap(s, b, *v)}
                     for k, v in WIN["eras"].items()}
    return out


def h2h_block(w: World, tag: str, funds, start: str, end: str | None, *, cols=CARRY, lag: int = 1, cost: float = COST, raw: bool = False, taxes: bool = True, eras: bool = False):
    """Aroon(180) +-60 against the SMA200 +-2% and the fund held, on each fund of `funds`: the headline before tax, the CAGR after tax, the time in the market and the switches a year, and the gap
    Aroon - SMA200 with P(Aroon ends ahead) before and after tax. Returns the numbers and the curves before tax."""
    R = s_ruler(w, tag, cols, start, end, raw=raw)
    out: dict = {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sessions": int(len(R.idx)), "funds": {}}
    curves: dict = {}
    for fund in funds:
        row, after = {}, {}
        for rule in ("Aroon", "SMA200", "BH"):
            wt = fund_weights(R, w, fund, rule, lag)
            c = R.curves(f"{fund}|{rule}|{lag}", wt, cost=cost)
            pre = c.gross
            curves[(fund, rule)], after[rule] = pre, c.after_tax
            row[rule] = {**head(pre, R.cash), "growth_10k": float(pre.iloc[-1]), "switches": 0.0 if rule == "BH" else switches_per_year(w.state(fund, rule), R.idx),
                         "time_in": None if rule == "BH" else float(w.state(fund, rule).reindex(R.idx).mean())}
            if taxes:
                h = head(after[rule], R.cash)
                row[rule]["cagr_after_tax"], row[rule]["max_drawdown_after_tax"] = h["cagr"], h["max_drawdown"]
        row["aroon_sma"] = gap_stats(curves[(fund, "Aroon")], curves[(fund, "SMA200")])
        row["aroon_bh"] = gap_stats(curves[(fund, "Aroon")], curves[(fund, "BH")])
        row["sma_bh"] = gap_stats(curves[(fund, "SMA200")], curves[(fund, "BH")])
        if taxes:
            row["aroon_sma_after_tax"] = gap_stats(after["Aroon"], after["SMA200"])
        out["funds"][fund] = row
    if eras:
        out["eras"] = era_table(curves, funds)
    return out, curves, R


# ---- the grid --------------------------------------------------------------------------------------------------

def grid_block(w: World, fund: str, start: str, end: str | None) -> dict:
    """Aroon(N) +-band to cash on `fund` over the 6 x 5 grid of lengths and bands, against the SMA200 +-2% to cash on the same fund: the CAGR and the drawdown of every cell before tax and the CAGR after
    tax, the share that beats the SMA200, the median gap, the best cell and the rank of (180, 60)."""
    sig, _ = C.FUNDS[fund]
    cols = CARRY if fund in C.NASDAQ_FUNDS else ("SPY", "SSO", "UPRO", "CASH")
    R = s_ruler(w, f"grid|{fund}", cols, start, end)
    cb = R.curves(f"{fund}|SMA200", fund_weights(R, w, fund, "SMA200"))
    base, base_at = head(cb.gross, R.cash), head(cb.after_tax, R.cash)
    cagr, mdd, cagr_at = {}, {}, {}
    for n in C.GRID_N:
        for b in C.GRID_BAND:
            st = C.on_calendar(C.aroon_state(w.idx_px[sig], n, b), w.cal)
            c = R.curves(f"{fund}|{n}|{b}", C.held_weights(C.two_asset(st, fund, "CASH"), R.idx, "CASH", 1))
            h = head(c.gross, R.cash)
            cagr[f"{n}_{b}"], mdd[f"{n}_{b}"], cagr_at[f"{n}_{b}"] = h["cagr"], h["max_drawdown"], head(c.after_tax, R.cash)["cagr"]
    best = max(cagr, key=cagr.get)
    return {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sma_cagr": base["cagr"], "sma_mdd": base["max_drawdown"], "cagr": cagr, "mdd": mdd, "share_beat": C.share_beating(cagr, base["cagr"]),
            "cells_beating": int(sum(v > base["cagr"] for v in cagr.values())), "best_cell": best, "rank_180_60": C.rank_of(cagr, "180_60"), "cagr_180_60": cagr["180_60"],
            "median_gap": float(np.median(list(cagr.values())) - base["cagr"]), "after_tax": {"sma_cagr": base_at["cagr"], "cagr": cagr_at, "share_beat": C.share_beating(cagr_at, base_at["cagr"]),
                                                                                         "rank_180_60": C.rank_of(cagr_at, "180_60"), "cagr_180_60": cagr_at["180_60"],
                                                                                         "median_gap": float(np.median(list(cagr_at.values())) - base_at["cagr"])}}


# ---- the fifteen rules and the controls ------------------------------------------------------------------------------

def control_weights(R: Ruler, w: World, name: str, lag: int = 1) -> pd.DataFrame:
    """The controls: the base slice (SMA200 +-2% on SPYSIM, UPRO while on, IEF while off), the funds held, and the SMA200 on the Nasdaq or the S&P into TQQQ or UPRO with IEF or cash while off."""
    spec = {"BASE": ("SPYSIM", "UPRO", "IEF"), "NDX_SMA": ("QQQSIM", "TQQQ", "IEF"), "NDX_SMA_CASH": ("QQQSIM", "TQQQ", "CASH"), "SPX_SMA_CASH": ("SPYSIM", "UPRO", "CASH")}
    if name in spec:
        under, on, off = spec[name]
        return C.held_weights(C.two_asset(w.sma[under], on, off), R.idx, off, lag)
    return pd.DataFrame({name.removesuffix("_BH"): 1.0}, R.idx)


def rules_block(w: World, tag: str, cols, start: str, end: str | None, rules, controls, *, eras: bool = False, lag: int = 1, raw: bool = False) -> tuple[dict, Ruler]:
    """Each rule and control on the slice alone after the 15% tax with the final liquidation, and before it: the headline, the switches, and, for a rule, the gap to the base slice with its P and the eras
    before tax."""
    R = s_ruler(w, tag, cols, start, end, raw=raw)
    out: dict = {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sessions": int(len(R.idx)), "rows": {}}
    names = [*rules, *controls]
    wts = {n: (rule_held(R, w, n, lag) if n in C.RULES else control_weights(R, w, n, lag)) for n in names}
    cs = {n: R.curves(f"{n}|{lag}", wts[n]) for n in names}
    base = cs["BASE"].after_tax
    for n in names:
        c = cs[n]
        row = {"after_tax": head(c.after_tax, R.cash), "deferred": head(c.net, R.cash), "pre_tax": head(c.gross, R.cash), "growth_10k": float(c.after_tax.iloc[-1])}
        if n != "BASE":
            row["vs_base"] = gap_stats(c.after_tax, base)
            row["vs_base_pre_tax"] = gap_stats(c.gross, cs["BASE"].gross)
        if eras:
            row["eras_pre_tax"] = {k: C.era_cagr(c.gross, *v) for k, v in WIN["eras_rules"].items()}
        out["rows"][n] = row
    return out, R


# ---- the relative metric and the telltale ----------------------------------------------------------------------------

def relative_block(curves: dict, R: Ruler) -> dict:
    """Each fund and rule against the buy-and-hold of its index (QQQSIM for the Nasdaq trio, SPYSIM for the S&P trio): the relative equity and its statistics, the same from the 2000 peak, and the telltale
    (P(final ratio above 1) and the excess of every holding period) at 10 and 20 years."""
    t = TEST["telltale"]
    peak = pd.Timestamp("2000-03-10")
    out = {}
    for fund in (*C.NASDAQ_FUNDS, *C.SP_FUNDS):
        bench = R.f["QQQ" if fund in C.NASDAQ_FUNDS else "SPY"]
        bench = bench / bench.iloc[0]
        for rule in ("Aroon", "SMA200", "BH"):
            eq = curves[(fund, rule)]
            item = {"relative": relative_summary(relative_equity(eq, bench), warmup=t["warmup"]),
                    "telltale": {str(h): telltale(windows(eq, bench, h, warmup=t["warmup"]), h) for h in t["horizons"]}}
            if fund in C.NASDAQ_FUNDS:
                item["from_2000_peak"] = relative_summary(relative_equity(eq.loc[peak:], bench.loc[peak:]), warmup=0)
            out[f"{fund}|{rule}"] = item
    return out


# ---- study portfolio/000's final portfolio: the decision --------------------------------------------------------------------

def p_ruler(w: World, funds: pd.DataFrame, start: str, end: str | None = None, tag: str = "P") -> Ruler:
    """Study portfolio/000's fund frame (SPY, T-bills, RSST, JPFP, GDE, UPRO, IEF) cut to the window and rebased, plus the legs the rules hold that it lacks (QQQ, SSO, QLD, TQQQ, SQQQ, SPXU, TMF); the weights' `CASH` is its T-bills."""
    f = cut(funds[["SPY", "TBILL", "RSST", "JPFP", "GDE", "UPRO", "IEF"]], start, end)
    for leg in ("QQQ", "SSO", "QLD", "TQQQ", "SQQQ", "SPXU", "TMF"):
        x = w.levels[leg].reindex(f.index)
        if x.isna().any():
            raise ValueError(f"the leg {leg} has gaps on the sessions of study portfolio/000's funds ({int(x.isna().sum())} sessions): check the series dates in meta.yaml")
        f[leg] = x / x.iloc[0]
    return Ruler(tag, f, "P")


def p_weights(R: Ruler, w: World, name: str, lag: int = 1) -> pd.DataFrame:
    """The portfolio's target weights with the slice holding `name` (a rule, or BASE: the base slice): study portfolio/000's FINAL (30 RSST / 15 JPFP / 35 GDE) and 20% in the slice."""
    sl = control_weights(R, w, "BASE", lag) if name == "BASE" else rule_held(R, w, name, lag)
    return C20.compose(sl, BASE_F, SLICE_W)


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
    """The compounded gap of `a` over `b` in the last `k` months (monthly log difference summed), as a fraction."""
    return float(np.expm1(C.monthly_gap(a, b)[-k:].sum()))


def p_block(w: World, R: Ruler, cands, lag: int = 1) -> dict:
    """Every rule in the final portfolio (the base slice, then each rule in the 20% slice), after tax with the final liquidation: the headline, the gap to the base with P and the drawdown gap; the seven
    gates of each candidate on the difference curve over the base (PBO over the 15 rules and the base) and the frozen swap rule."""
    names = ["BASE", *RULES_ALL]
    wts = {n: p_weights(R, w, n, lag) for n in names}
    cs = {n: R.curves(f"{n}|{lag}", wts[n]) for n in names}
    base = cs["BASE"]
    hb = head(base.after_tax, R.cash)
    out: dict = {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sessions": int(len(R.idx)), "rows": {}}
    for n in names:
        h = head(cs[n].after_tax, R.cash)
        row = {**h, "cagr_pre": head(cs[n].gross, R.cash)["cagr"], "mdd_pre": head(cs[n].gross, R.cash)["max_drawdown"], "growth_10k": float(cs[n].after_tax.iloc[-1])}
        if n != "BASE":
            row["vs_base"] = gap_stats(cs[n].after_tax, base.after_tax)
            row["vs_base_pre_tax"] = gap_stats(cs[n].gross, base.gross)
            row["delta_mdd"] = h["max_drawdown"] - hb["max_drawdown"]
        out["rows"][n] = row
    mat = np.column_stack([cs[n].gross.pct_change().fillna(0.0).to_numpy() for n in names])
    out["pbo_columns"] = names
    out["candidates"] = {}
    for c in cands:
        g = gates_of(C17.diff_equity(cs[c].gross, base.gross), lambda m, c=c: C17.diff_equity(R.pre(f"{c}|{lag}", wts[c], cost=COST * m), R.pre(f"BASE|{lag}", wts["BASE"], cost=COST * m)), mat)
        row = out["rows"][c]
        d = C.decide({"p_cagr": row["vs_base"]["p"], "gates": {k: g["passes"][k] for k in RULE["gates"]}, "mdd_gap": row["delta_mdd"]}, RULE)
        stress = {f"{m}x": head(R.curves(f"{c}|{lag}", wts[c], cost=COST * m).after_tax, R.cash)["cagr"] - head(R.curves(f"BASE|{lag}", wts["BASE"], cost=COST * m).after_tax, R.cash)["cagr"] for m in (2, 3)}
        out["candidates"][c] = {"gates": g, "decision": d, "p_cagr": row["vs_base"]["p"], "gap": row["vs_base"]["gap"], "mdd_gap": row["delta_mdd"], "cost_gap": stress,
                                "last12": last_months(cs[c].after_tax, base.after_tax, 12), "last3": last_months(cs[c].after_tax, base.after_tax, 3)}
    return out


# ---- robustness ---------------------------------------------------------------------------------------------------

def robustness(w: World) -> dict:
    """The head to head on NC (to the parity cut) repeated with one thing changed: 2x and 3x cost, one session later (D+1), three entry dates, three sub-windows, the raw simulation series; each with the
    Aroon - SMA200 gap on the six funds and P(Aroon ends ahead). The base cell is the head to head itself."""
    out: dict = {}
    nc = WIN["NC"]["from"]
    variants = {"cost_2x": {"cost": COST * 2}, "cost_3x": {"cost": COST * 3}, "d_plus_1": {"lag": 2}, "raw_simulation": {"raw": True}}
    for name, kw in variants.items():
        out[name] = h2h_block(w, f"rob|{name}", C.FUNDS, str(nc), CUT, **kw)[0]
    for d in WIN["entry_dates"]:
        out[f"entry_{d}"] = h2h_block(w, f"rob|entry|{d}", C.FUNDS, str(d), CUT)[0]
    for k, (a, b) in WIN["sub_windows"].items():
        out[f"window_{k}"] = h2h_block(w, f"rob|win|{k}", C.FUNDS, str(a), None if b is None else str(b))[0]
    return out


# ---- identities --------------------------------------------------------------------------------------------------

def identities(w: World, p_main: Ruler, rules_by: dict) -> dict:
    """The identities of meta.yaml: the base slice and the final portfolio against studies trend-sleeve/001 and portfolio/000, the rules that are a head-to-head column, the weights that sum to 1, the Aroon state against the
    regime machine with no bounce, and the absence of look-ahead (20 random cuts for the state and for the page's fund)."""
    spec, out = META["integrity"], {}
    S = s_ruler(w, "id|S", ALL_COLS, str(WIN["MAIN"]["from"]))
    h = head(S.curves("BASE", control_weights(S, w, "BASE")).net, S.cash)
    h15 = head(p_main.curves("BASE|1", p_weights(p_main, w, "BASE")).net, p_main.cash)
    for name, hh in (("S_base_is_017", h), ("FINAL_base_is_015", h15)):
        s = spec[name]
        row = {"tolerance": s["tolerance"]}
        for key, got in (("cagr_key", hh["cagr"]), ("mdd_key", hh["max_drawdown"])):
            if key in s:
                want = C15.cited(s["study"], s[key])
                row[key[:-4]] = {"this": got, "cited": want["value"], "source": want["source"], "abs_diff": abs(got - want["value"])}
        out[name] = row
    # the rules that are a head-to-head column: the weights are the same (the Nasdaq ones on NC, the S&P ones on M3)
    diffs = {}
    for rule, fund in C.SAME_AS_HEAD_TO_HEAD.items():
        start, cols = ("1986-11-03", ALL_COLS) if fund in C.NASDAQ_FUNDS else ("1968-04-02", SP_COLS)
        R = s_ruler(w, f"id|{rule}", cols, start, CUT)
        a, b = rule_held(R, w, rule), fund_weights(R, w, fund, "Aroon")
        cc = sorted(set(a.columns) | set(b.columns))
        diffs[rule] = float((a.reindex(columns=cc, fill_value=0.0) - b.reindex(columns=cc, fill_value=0.0)).abs().to_numpy().max())
    out["rules_identities"] = {"max_abs_diff": max(diffs.values()), "by_rule": diffs, "tolerance": 1e-12}
    sums = [float((rule_held(rules_by["NA"], w, r).sum(axis=1) - 1).abs().max()) for r in RULES_ALL if r in C.NDX_RULES]
    sums += [float((rule_held(rules_by["M3"], w, r).sum(axis=1) - 1).abs().max()) for r in C.SPX_RULES]
    sums += [float((p_weights(p_main, w, r).sum(axis=1) - 1).abs().max()) for r in ("BASE", "A_FULL_SITE", "S_IEF_UPRO", "A_IEF")]
    out["weights_sum"] = {"max_abs_diff": max(sums), "tolerance": 1e-12}
    # the Aroon state is the regime machine with no bounce; and no look-ahead
    rng = np.random.default_rng(SEED)
    px = w.idx_px["NDX"]
    reg = C.regimes(px, C.N_AROON, C.BAND_AROON, None, 10, 0.0, pre="OFF")
    out["aroon_state"] = {"mismatch_sessions": int(((reg == "ON").astype(int) != C.aroon_state(px)).sum()), "tolerance": 0}
    cuts = rng.choice(np.arange(400, len(px)), 20, replace=False)
    full = C.aroon_state(px)
    out["lookahead_state"] = {"changed": int(sum(int(C.aroon_state(px.iloc[: t + 1]).iloc[-1] != full.iloc[t]) for t in cuts)), "cuts": 20, "tolerance": 0}
    df = w.page.loc[:REPL_CUT]
    cfg = C.POST
    base = C.letftest(df, cfg, 0)["strat"]
    cuts = rng.choice(np.arange(400, len(df)), 20, replace=False)
    out["lookahead_page"] = {"max_abs_diff": float(max((C.letftest(df.iloc[: t + 1], cfg, 0)["strat"] - base.iloc[: t + 1]).abs().max() for t in cuts)), "cuts": 20, "tolerance": 1e-12}
    return out


def cited_block() -> dict:
    return {k: {kk: C15.cited(v["study"], key) for kk, key in v["keys"].items()} for k, v in META["cited"].items()}


# ---- the run ---------------------------------------------------------------------------------------------------

NDX_CONTROLS = ("BASE", "TQQQ_BH", "QQQ_BH", "NDX_SMA", "NDX_SMA_CASH")
ALL_CONTROLS = ("BASE", "TQQQ_BH", "UPRO_BH", "QQQ_BH", "SPY_BH", "NDX_SMA", "NDX_SMA_CASH", "SPX_SMA_CASH")
SPX_CONTROLS = ("BASE", "UPRO_BH", "SPY_BH", "SPX_SMA_CASH")
CANDS = tuple(META["decision_rule"]["candidates"])


def data_block(w: World) -> dict:
    first = lambda x: str(x.dropna().index[0].date())  # noqa: E731
    return {"sessions_spysim": int(len(w.cal)), "end": w.end, "parity_cut": CUT, "replication_cut": REPL_CUT, "page_data": [str(w.page.index[0].date()), str(w.page.index[-1].date())],
            "legs_first": {c: first(w.levels[c]) for c in C.LEGS}, "index_first": {"NDX": first(w.idx_px["NDX"]), "SPX": first(w.idx_px["SPX"])},
            "index_last": {"NDX": str(w.close["^NDX"].dropna().index[-1].date()), "GSPC": str(w.close["^GSPC"].dropna().index[-1].date())},
            "aroon_on_share": {k: float(v.loc[ts("1986-11-03"):].mean()) for k, v in w.aroon.items()}}


def run() -> tuple[dict, dict]:
    t0 = time.time()
    w = World()
    t0 = tick("world", t0)
    s: dict = {"data": data_block(w)}
    s["replication"] = {"cut": replication(w, REPL_CUT), "end": replication(w, str(w.page.index[-1].date()))}
    t0 = tick("replication", t0)
    nc = str(WIN["NC"]["from"])
    h: dict = {}
    h["NC"], _, _ = h2h_block(w, "NC", C.FUNDS, nc, CUT, eras=True)
    h["NC_end"], c_end, R_end = h2h_block(w, "NC_end", C.FUNDS, nc, None, eras=True)
    h["E1"] = h2h_block(w, "E1", C.FUNDS, str(WIN["E1"]["from"]), CUT)[0]
    h["M3"] = h2h_block(w, "M3", C.SP_FUNDS, str(WIN["M3"]["from"]), CUT, cols=("SPY", "SSO", "UPRO", "CASH"))[0]
    h["P1"] = h2h_block(w, "P1", C.SP_FUNDS, str(WIN["P1"]["from"]), str(WIN["P1"]["to"]), cols=("SPY", "SSO", "UPRO", "CASH"))[0]
    s["head_to_head"] = h
    t0 = tick("head to head", t0)
    s["relative"] = relative_block(c_end, R_end)
    s["robustness"] = robustness(w)
    raw = {"head_to_head": {k: h2h_block(w, f"raw|{k}", f, str(WIN[k]["from"]), CUT if k != "P1" else str(WIN[k]["to"]), cols=c, raw=True)[0] for k, f, c in (("E1", C.FUNDS, CARRY), ("M3", C.SP_FUNDS, ("SPY", "SSO", "UPRO", "CASH")),
                                                                                                                                                         ("P1", C.SP_FUNDS, ("SPY", "SSO", "UPRO", "CASH")))},
           "rules": {k: rules_block(w, f"raw|{k}", ALL_COLS, start, CUT, names, ctl, raw=True)[0] for k, start, names, ctl in (("NA", "1986-07-01", C.NDX_RULES, NDX_CONTROLS), ("S1", "1999-12-31", RULES_ALL, ALL_CONTROLS),
                                                                                                                              ("E1", str(WIN["E1"]["from"]), RULES_ALL, ALL_CONTROLS))}}
    raw["head_to_head"]["NC"] = s["robustness"]["raw_simulation"]
    s["raw"] = raw
    t0 = tick("robustness", t0)
    s["grid"] = {"TQQQ": grid_block(w, "TQQQ", nc, CUT), "UPRO": grid_block(w, "UPRO", str(WIN["M3"]["from"]), CUT)}
    t0 = tick("grid", t0)
    rules, rulers = {}, {}
    for tag, cols, start, end, names, ctl, eras in (("NA", ALL_COLS, "1986-07-01", CUT, C.NDX_RULES, NDX_CONTROLS, True), ("NA_end", ALL_COLS, "1986-07-01", None, C.NDX_RULES, NDX_CONTROLS, True),
                                                    ("S1", ALL_COLS, "1999-12-31", CUT, RULES_ALL, ALL_CONTROLS, True), ("S1_end", ALL_COLS, "1999-12-31", None, RULES_ALL, ALL_CONTROLS, True),
                                                    ("E1", ALL_COLS, str(WIN["E1"]["from"]), CUT, RULES_ALL, ALL_CONTROLS, True), ("E1_end", ALL_COLS, str(WIN["E1"]["from"]), None, RULES_ALL, ALL_CONTROLS, True),
                                                    ("M3", SP_COLS, str(WIN["M3"]["from"]), CUT, C.SPX_RULES, SPX_CONTROLS, False),
                                                    ("P1", SP_COLS, str(WIN["P1"]["from"]), str(WIN["P1"]["to"]), C.SPX_RULES, SPX_CONTROLS, False)):
        rules[tag], rulers[tag] = rules_block(w, tag, cols, start, end, names, ctl, eras=eras)
    s["rules"] = rules
    t0 = tick("rules", t0)
    mom = store.read("factor", "MOM") / 100
    S13, *_ = R13.build(w.px, mom)
    funds, _ = R15.extended(S13.funds, w.px, R15.META["costs"]["er"]["JPFP"])
    p_main = p_ruler(w, funds, str(WIN["MAIN"]["from"]), None, "P|MAIN")
    s["portfolio"] = {"MAIN": p_block(w, p_main, CANDS), "D1": p_block(w, p_main, CANDS, lag=2),
                      "CUT": p_block(w, p_ruler(w, funds, str(WIN["MAIN"]["from"]), CUT, "P|CUT"), CANDS), "E1": p_block(w, p_ruler(w, funds, str(WIN["E1"]["from"]), None, "P|E1"), CANDS)}
    t0 = tick("portfolio", t0)
    s["identities"] = identities(w, p_main, rulers)
    s["cited"] = cited_block()
    s["trials"] = {"rules": len(C.RULES), "sma_to_cash": len(C.FUNDS), "grid_cells": 2 * len(C.GRID_N) * len(C.GRID_BAND) - 2, "registered": META["n_trials"]}
    s["trials"]["counted"] = s["trials"]["rules"] + s["trials"]["sma_to_cash"] + s["trials"]["grid_cells"]
    s["family"] = {"n": int(FAMILY_N), "also_at": VALIDATION["dsr_also_at_n"]}
    s["parity"] = parity(s)
    s["hypotheses"] = hypotheses(s)
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    tick("summary", t0)
    return s, {"w": w, "rulers": rulers, "p_main": p_main, "R_end": R_end, "c_end": c_end}


def cg(row: dict) -> float:
    """The CAGR gap Aroon - SMA200 of a head-to-head row, before tax."""
    return row["Aroon"]["cagr"] - row["SMA200"]["cagr"]


def hypotheses(s: dict) -> dict:
    b, h, out = BARS, s["head_to_head"], {}
    r, rf = s["replication"]["cut"], s["replication"]["cut"]
    rp = r["R_POST"]
    out["H1"] = {"pass": bool(abs(rp["cagr"] - b["h1"]["cagr"]) <= b["h1"]["cagr_tol"] and abs(rp["max_drawdown"] - b["h1"]["max_drawdown"]) <= b["h1"]["mdd_tol"]), "cagr": rp["cagr"], "max_drawdown": rp["max_drawdown"],
                 "end_10k": rp["end_10k"]}
    drop = rp["cagr"] - rf["R_POST_fin"]["cagr"]
    out["H2"] = {"pass": bool(drop >= b["h2"]["drop_min"]), "drop": drop, "cagr_with_financing": rf["R_POST_fin"]["cagr"]}
    nc = h["NC"]["funds"]
    gaps = {f: cg(nc[f]) for f in C.FUNDS}
    out["H3"] = {"pass": bool(all(v > 0 for v in gaps.values())), "gaps": gaps, "funds_above": int(sum(v > 0 for v in gaps.values()))}
    ps = {f: nc[f]["aroon_sma"]["p"] for f in b["h4"]["funds"]}
    out["H4"] = {"pass": bool(all(v >= b["h4"]["p_min"] for v in ps.values())), "p": ps}
    p1 = h["P1"]["funds"]
    g5, p5 = {f: cg(p1[f]) for f in C.SP_FUNDS}, {f: p1[f]["aroon_sma"]["p"] for f in C.SP_FUNDS}
    out["H5"] = {"pass": bool(all(g5[f] < b["h5"]["gap_max"] and p5[f] <= b["h5"]["p_max"] for f in C.SP_FUNDS)), "gaps": g5, "p": p5}
    g6 = cg(h["M3"]["funds"]["UPRO"])
    out["H6"] = {"pass": bool(g6 < b["h6"]["gap_max"]), "gap": g6}
    g7 = {f: nc_era for f, nc_era in ((f, h["NC"]["eras"][f]["2003-09"]["aroon_sma"]) for f in C.FUNDS)}
    out["H7"] = {"pass": bool(all(v is not None and v < b["h7"]["gap_max"] for v in g7.values())), "gaps": g7}
    gt, gu = s["grid"]["TQQQ"], s["grid"]["UPRO"]
    out["H8"] = {"pass": bool(gt["share_beat"] <= b["h8"]["tqqq_share_max"] and gu["share_beat"] <= b["h8"]["upro_share_max"] and gt["rank_180_60"] == b["h8"]["tqqq_rank"]), "tqqq_share": gt["share_beat"],
                 "upro_share": gu["share_beat"], "tqqq_rank": gt["rank_180_60"], "upro_rank": gu["rank_180_60"], "tqqq_best": gt["best_cell"]}
    na = s["rules"]["NA"]["rows"]
    d9 = na["A_CASH"]["after_tax"]["cagr"] - na["A_SQQQ"]["after_tax"]["cagr"]
    out["H9"] = {"pass": bool(d9 >= b["h9"]["gap_min"]), "gap": d9, "a_cash": na["A_CASH"]["after_tax"]["cagr"], "a_sqqq": na["A_SQQQ"]["after_tax"]["cagr"]}
    t = s["relative"]
    p10 = {hz: {rule: t[f"TQQQ|{rule}"]["telltale"][hz]["p_gt1"] for rule in ("Aroon", "SMA200", "BH")} for hz in ("10", "20")}
    out["H10"] = {"pass": bool(all(p10[hz]["Aroon"] >= p10[hz]["SMA200"] for hz in p10)), "p_gt1": p10}
    sw = {c: bool(s["portfolio"]["MAIN"]["candidates"][c]["decision"]["swap"]) for c in CANDS}
    out["H11"] = {"pass": bool(not any(sw.values())), "swap": sw, "rule_gates_passed": {c: int(sum(s["portfolio"]["MAIN"]["candidates"][c]["decision"]["gates_detail"].values())) for c in CANDS}}
    e = {f: h["NC"]["eras"][f]["2003-26"] for f in C.FUNDS}
    beats_a = sum(v["aroon_bh"] < 0 for v in e.values())
    beats_s = sum(v["sma_bh"] < 0 for v in e.values())
    out["H12"] = {"pass": bool(beats_a == b["h12"]["bh_beats_aroon"] and beats_s == b["h12"]["bh_beats_sma"] and e[b["h12"]["exception"]]["sma_bh"] > 0), "bh_beats_aroon": int(beats_a),
                  "bh_beats_sma": int(beats_s), "aroon_bh": {f: v["aroon_bh"] for f, v in e.items()}, "sma_bh": {f: v["sma_bh"] for f, v in e.items()}}
    return out


def parity(s: dict) -> dict:
    """(YAML reads 11.931e9, an exponent with no sign, as text: `float` below.) The legacy's numbers (meta.yaml legacy_parity) against this study's, cell by cell: the tolerance is in the meta; a cell outside it is a row of What changed."""
    cells: list = []
    P = LP
    r = s["replication"]["cut"]
    for name, post in P["replication"].items():
        got = r[name]
        pcell(cells, "replication", f"{name} CAGR", post["cagr"], got["cagr"], "replication_cagr")
        pcell(cells, "replication", f"{name} max drawdown", post["max_drawdown"], got["max_drawdown"], "replication_mdd")
        pcell(cells, "replication", f"{name} switches a year", post["switches"], got["switches"], "switches", tol=TOL["switches"] * post["switches"])
        pcell(cells, "replication", f"{name} end value ratio", 1.0, got["end_10k"] / float(post["end_10k"]), "end_10k_ratio", tol=TOL["end_10k_ratio"])
        if "eras_mdd" in post:
            for k, v in post["eras_mdd"].items():
                pcell(cells, "replication", f"{name} drawdown {k}", v, got["eras_mdd"][k], "replication_mdd")
            for k, v in post["subperiods_cagr"].items():
                pcell(cells, "replication", f"{name} CAGR {k}", v, got["subperiods_cagr"][k], "replication_cagr")
    pcell(cells, "replication", "R_POST Black Monday weight", P["replication"]["R_POST"]["black_monday_weight"], r["R_POST"]["black_monday_weight"], "cagr")
    pcell(cells, "replication", "R_POST buy and hold CAGR", P["replication"]["R_POST"]["bh_cagr"], r["R_POST"]["bh"]["cagr"], "replication_cagr")
    for win in ("NC", "E1", "M3", "P1"):
        for fund, post in P["head_to_head"][win].items():
            got = s["head_to_head"][win]["funds"][fund]
            for col, key in (("aroon", "Aroon"), ("sma", "SMA200"), ("bh", "BH")):
                pcell(cells, f"head_to_head {win}", f"{fund} {col} CAGR", post[col]["cagr"], got[key]["cagr"], "cagr")
                pcell(cells, f"head_to_head {win}", f"{fund} {col} max drawdown", post[col]["max_drawdown"], got[key]["max_drawdown"], "max_drawdown")
                if col != "bh":
                    pcell(cells, f"head_to_head {win}", f"{fund} {col} time in", post[col]["time_in"], got[key]["time_in"], "time_in")
                    pcell(cells, f"head_to_head {win}", f"{fund} {col} switches a year", post[col]["trades"], got[key]["switches"], "trades", tol=TOL["trades"] * post[col]["trades"])
            pcell(cells, f"head_to_head {win}", f"{fund} Aroon - SMA200", post["diff"], got["aroon_sma"]["gap"], "diff")
            pcell(cells, f"head_to_head {win}", f"{fund} P(Aroon ahead)", post["p"], got["aroon_sma"]["p"], "p")
    eras = s["head_to_head"]["NC"]["eras"]
    for fund, row in P["eras_gap"].items():
        for era, v in row.items():
            pcell(cells, "eras_gap", f"{fund} {era}", v, eras[fund][era]["aroon_sma_log"], "diff")
    for key, row in P["eras_vs_bh"].items():
        fund, rule = key.split("_")
        for era, v in row.items():
            era_key = "all" if era.startswith("Nov") else era
            pcell(cells, "eras_vs_bh", f"{key} {era}", v, eras[fund][era_key]["aroon_bh" if rule == "Aroon" else "sma_bh"], "diff")
    for tag, fund, key in (("TQQQ", "TQQQ", "grid_TQQQ"), ("UPRO", "UPRO", "grid_UPRO")):
        post, got = P[key], s["grid"][tag]
        pcell(cells, "grid", f"{fund} SMA200 to cash CAGR", post["sma_cagr"], got["sma_cagr"], "cagr")
        pcell(cells, "grid", f"{fund} (180, 60) CAGR", post["cagr_180_60"], got["cagr_180_60"], "cagr")
        pcell(cells, "grid", f"{fund} share beating the SMA200", post["share_beat"], got["share_beat"], "share")
        pcell(cells, "grid", f"{fund} rank of (180, 60)", post["rank_180_60"], got["rank_180_60"], "rank")
        pcell(cells, "grid", f"{fund} median gap", post["median_gap"], got["median_gap"], "diff")
    for win, rows in P["rules"].items():
        for name, post in rows.items():
            tag = {"NA": "NA", "S1": "S1", "E1": "E1"}[win]
            key = {"OURS": "BASE", "NDX_SMA": "NDX_SMA"}.get(name, name)
            got = s["rules"][tag]["rows"][key]["after_tax"]
            pcell(cells, f"rules {win}", f"{name} CAGR after tax", post["cagr"], got["cagr"], "cagr")
            if "max_drawdown" in post:
                pcell(cells, f"rules {win}", f"{name} max drawdown", post["max_drawdown"], got["max_drawdown"], "max_drawdown")
    for win, row in P["vs_ours"].items():
        got = s["rules"][win]["rows"]["S_IEF_UPRO"]["vs_base"]
        pcell(cells, f"vs_ours {win}", "S_IEF_UPRO - base CAGR gap", row["S_IEF_UPRO"], got["gap"], "diff")
        if "p" in row:
            pcell(cells, f"vs_ours {win}", "S_IEF_UPRO P(better)", row["p"], got["p"], "p")
    m1, got = P["portfolio_M1"], s["portfolio"]["CUT"]
    for c in ("A_FULL_SITE", "S_IEF_UPRO"):
        post, g = m1[c], got["candidates"][c]
        pcell(cells, "portfolio_M1", f"{c} cost 2x gap", post["cost2x"], g["cost_gap"]["2x"], "diff")
        pcell(cells, "portfolio_M1", f"{c} cost 3x gap", post["cost3x"], g["cost_gap"]["3x"], "diff")
        pcell(cells, "portfolio_M1", f"{c} last 12 months", post["last12"], g["last12"], "diff")
        pcell(cells, "portfolio_M1", f"{c} last 3 months", post["last3"], g["last3"], "diff")
        pcell(cells, "portfolio_M1", f"{c} PBO", post["pbo"], g["gates"]["detail"]["pbo"], "p")
        pcell(cells, "portfolio_M1", f"{c} gates passed", post["gates_passed"], g["gates"]["all_passed"], "gates_passed")
        if "diff" in post:
            pcell(cells, "portfolio_M1", f"{c} CAGR gap", post["diff"], g["gap"], "diff")
            pcell(cells, "portfolio_M1", f"{c} P(better)", post["p"], g["p_cagr"], "p")
    for c, k in (("A_FULL_SITE", "A_FULL_SITE"), ("OURS", "BASE")):
        post = m1[c]
        pcell(cells, "portfolio_M1", f"{c} CAGR after tax", post["cagr"], got["rows"][k]["cagr"], "cagr")
        pcell(cells, "portfolio_M1", f"{c} max drawdown", post["max_drawdown"], got["rows"][k]["max_drawdown"], "max_drawdown")
    # the after-tax cells with the final sale deferred (the convention of studies return-stacking/004 to trend-sleeve/002): isolates the final liquidation from the rest of the difference to the legacy's tax mode
    for win, rows in P["rules"].items():
        for name, post in rows.items():
            got = s["rules"][win]["rows"][{"OURS": "BASE"}.get(name, name)]["deferred"]
            pcell(cells, f"rules {win} deferred sale", f"{name} CAGR, sale deferred", post["cagr"], got["cagr"], "cagr")
    # the same cells on the raw simulation series (no expense ratio before launch, as the legacy took them)
    raw = s["raw"]
    for win, rows in P["head_to_head"].items():
        for fund, post in rows.items():
            got = raw["head_to_head"][win]["funds"][fund]
            for col, key in (("aroon", "Aroon"), ("sma", "SMA200"), ("bh", "BH")):
                pcell(cells, f"raw head_to_head {win}", f"{fund} {col} CAGR", post[col]["cagr"], got[key]["cagr"], "cagr")
    for win, rows in P["rules"].items():
        for name, post in rows.items():
            got = raw["rules"][win]["rows"][{"OURS": "BASE"}.get(name, name)]["after_tax"]
            pcell(cells, f"raw rules {win}", f"{name} CAGR after tax", post["cagr"], got["cagr"], "cagr")
    claims = P["post_claims"]
    pcell(cells, "post", "page claim CAGR", claims["page_claim"]["cagr"], r["R_POST"]["cagr"], "replication_cagr")
    pcell(cells, "post", "page claim max drawdown", claims["page_claim"]["max_drawdown"], r["R_POST"]["max_drawdown"], "replication_mdd")
    pcell(cells, "post", "page buy-and-hold CAGR", claims["page_claim"]["bh_cagr"], r["R_POST"]["bh"]["cagr"], "replication_cagr")
    for k, name in (("none", "R_POST"), ("next_close", "R_POST_delay1"), ("financing_on", "R_POST_fin"), ("site_defaults", "R_SITE"), ("site_next_close", "R_SITE_delay1")):
        pcell(cells, "post", f"sensitivity {k}", claims["sensitivities"][k], r[name]["cagr"], "replication_cagr")
    na = s["rules"]["NA"]["rows"]["A_FULL_SITE"]["pre_tax"]
    pcell(cells, "post", "full strategy before tax CAGR (from 1986-07)", claims["full_strategy_pre_tax_from_1986_07"]["cagr"], na["cagr"], "cagr")
    pcell(cells, "post", "full strategy before tax max drawdown", claims["full_strategy_pre_tax_from_1986_07"]["max_drawdown"], na["max_drawdown"], "max_drawdown")
    pcell(cells, "post", "short leg cost (points a year)", claims["short_leg_cost_pp"], s["rules"]["NA"]["rows"]["A_CASH"]["after_tax"]["cagr"] - s["rules"]["NA"]["rows"]["A_SQQQ"]["after_tax"]["cagr"], "diff", tol=0.02)
    within = [c for c in cells if c["within"] is not None]
    return {"cells": cells, "n": len(cells), "within": int(sum(c["within"] for c in within)), "outside": [c for c in within if not c["within"]]}


# ---- tables (read from the summary alone, so `--tables` rebuilds them with no run) -----------------------------------

def tb(rows: list[dict], cols: list[str]) -> str:
    return markdown_table(rows, cols)


def pc(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:.{d}f}%"


def pp(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:+.{d}f}"


def t_data(s: dict) -> str:
    d = s["data"]
    rows = [{"item": "series end (simulated total returns)", "value": d["end"]}, {"item": "parity cut (the legacy's and the post's end)", "value": d["parity_cut"]},
            {"item": "page data end (replication cut)", "value": d["replication_cut"]}, {"item": "index closes", "value": f"^NDX {d['index_first']['NDX']} to {d['index_last']['NDX']}; ^GSPC {d['index_first']['SPX']} to {d['index_last']['GSPC']}"},
            {"item": "share of sessions on, Aroon(180) +-60 since 1986-11-03", "value": f"Nasdaq {pc(d['aroon_on_share']['NDX'])}, S&P {pc(d['aroon_on_share']['SPX'])}"}]
    return tb(rows, ["item", "value"])


def t_replication(s: dict) -> str:
    rows = []
    for name, post in LP["replication"].items():
        g = s["replication"]["cut"][name]
        rows.append({"config": name, "CAGR": pc(g["cagr"]), "post/legacy": pc(post["cagr"]), "max DD": pc(g["max_drawdown"]), "legacy DD": pc(post["max_drawdown"]), "10,000 becomes ($bn)": f"{g['end_10k'] / 1e9:.1f}",
                     "switches/yr": f"{g['switches']:.2f}"})
    return tb(rows, ["config", "CAGR", "post/legacy", "max DD", "legacy DD", "10,000 becomes ($bn)", "switches/yr"])


def t_replication_eras(s: dict) -> str:
    g = s["replication"]["cut"]["R_POST"]
    rows = [{"sub-period": k, "CAGR": pc(v), "legacy": pc(LP["replication"]["R_POST"]["subperiods_cagr"][k]), "TQQQ held": pc(g["bh_subperiods_cagr"].get(k))} for k, v in g["subperiods_cagr"].items()]
    rows += [{"sub-period": f"drawdown {k}", "CAGR": pc(v), "legacy": pc(LP["replication"]["R_POST"]["eras_mdd"][k]), "TQQQ held": None} for k, v in g["eras_mdd"].items()]
    return tb(rows, ["sub-period", "CAGR", "legacy", "TQQQ held"])


def t_h2h(s: dict) -> str:
    rows = []
    for f, r in s["head_to_head"]["NC"]["funds"].items():
        rows.append({"fund": f, "Aroon CAGR": pc(r["Aroon"]["cagr"]), "SMA200 CAGR": pc(r["SMA200"]["cagr"]), "held CAGR": pc(r["BH"]["cagr"]), "Aroon DD": pc(r["Aroon"]["max_drawdown"], 0), "SMA200 DD": pc(r["SMA200"]["max_drawdown"], 0),
                     "held DD": pc(r["BH"]["max_drawdown"], 0), "in market (A / S)": f"{pc(r['Aroon']['time_in'], 0)} / {pc(r['SMA200']['time_in'], 0)}", "switches/yr (A / S)": f"{r['Aroon']['switches']:.2f} / {r['SMA200']['switches']:.2f}"})
    return tb(rows, ["fund", "Aroon CAGR", "SMA200 CAGR", "held CAGR", "Aroon DD", "SMA200 DD", "held DD", "in market (A / S)", "switches/yr (A / S)"])


def t_h2h_gap(s: dict) -> str:
    rows = []
    for f, r in s["head_to_head"]["NC"]["funds"].items():
        e = s["head_to_head"]["NC_end"]["funds"][f]
        rows.append({"fund": f, "gap CAGR (pts)": pp(r["Aroon"]["cagr"] - r["SMA200"]["cagr"]), "gap, monthly (pts)": pp(r["aroon_sma"]["gap"]), "P(Aroon ahead)": f"{r['aroon_sma']['p']:.2f}",
                     "gap after tax, CAGR (pts)": pp(r["Aroon"]["cagr_after_tax"] - r["SMA200"]["cagr_after_tax"]), "gap after tax, monthly (pts)": pp(r["aroon_sma_after_tax"]["gap"]), "P after tax": f"{r['aroon_sma_after_tax']['p']:.2f}", "to the end of data (pts)": pp(e["Aroon"]["cagr"] - e["SMA200"]["cagr"]),
                     "P to the end": f"{e['aroon_sma']['p']:.2f}"})
    return tb(rows, ["fund", "gap CAGR (pts)", "gap, monthly (pts)", "P(Aroon ahead)", "gap after tax, CAGR (pts)", "gap after tax, monthly (pts)", "P after tax", "to the end of data (pts)", "P to the end"])


def t_eras(s: dict) -> str:
    eras = [e for e in WIN["eras"] if s["head_to_head"]["NC"]["eras"]["TQQQ"][e]["aroon_sma"] is not None]      # 1986-89 starts before the window
    rows = [{"fund": f, **{k: pp(v[k]["aroon_sma"]) for k in eras}} for f, v in s["head_to_head"]["NC"]["eras"].items()]
    return tb(rows, ["fund", *eras])


def t_eras_log(s: dict) -> str:
    eras = [e for e in WIN["eras"] if s["head_to_head"]["NC"]["eras"]["TQQQ"][e]["aroon_sma_log"] is not None]
    rows = [{"fund": f, **{k: pp(v[k]["aroon_sma_log"]) for k in eras}} for f, v in s["head_to_head"]["NC"]["eras"].items()]
    return tb(rows, ["fund", *eras])


def t_eras_bh(s: dict) -> str:
    rows = []
    for f, v in s["head_to_head"]["NC"]["eras"].items():
        for rule, key in (("Aroon", "aroon_bh"), ("SMA200", "sma_bh")):
            rows.append({"fund": f, "rule": rule, **{k: pp(v[k][key]) for k in ("2000-02", "2003-09", "2010s", "2020-26", "2003-26", "all")}})
    return tb(rows, ["fund", "rule", "2000-02", "2003-09", "2010s", "2020-26", "2003-26", "all"])


def t_sp(s: dict) -> str:
    rows = []
    for win, label in (("P1", "1963-1987"), ("M3", "1968-2026-09"), ("NC", "1986-11-2026-09")):
        for f in C.SP_FUNDS:
            r = s["head_to_head"][win]["funds"][f]
            rows.append({"window": label, "fund": f, "Aroon CAGR": pc(r["Aroon"]["cagr"]), "SMA200 CAGR": pc(r["SMA200"]["cagr"]), "held CAGR": pc(r["BH"]["cagr"]), "gap (pts)": pp(r["Aroon"]["cagr"] - r["SMA200"]["cagr"]),
                         "P(Aroon ahead)": f"{r['aroon_sma']['p']:.2f}", "in market (A / S)": f"{pc(r['Aroon']['time_in'], 0)} / {pc(r['SMA200']['time_in'], 0)}"})
    return tb(rows, ["window", "fund", "Aroon CAGR", "SMA200 CAGR", "held CAGR", "gap (pts)", "P(Aroon ahead)", "in market (A / S)"])


def t_etf_era(s: dict) -> str:
    rows = []
    for f, r in s["head_to_head"]["E1"]["funds"].items():
        rows.append({"fund": f, "Aroon CAGR": pc(r["Aroon"]["cagr"]), "SMA200 CAGR": pc(r["SMA200"]["cagr"]), "held CAGR": pc(r["BH"]["cagr"]), "Aroon DD": pc(r["Aroon"]["max_drawdown"], 0), "SMA200 DD": pc(r["SMA200"]["max_drawdown"], 0),
                     "held DD": pc(r["BH"]["max_drawdown"], 0), "gap (pts)": pp(r["Aroon"]["cagr"] - r["SMA200"]["cagr"]), "P(Aroon ahead)": f"{r['aroon_sma']['p']:.2f}"})
    return tb(rows, ["fund", "Aroon CAGR", "SMA200 CAGR", "held CAGR", "Aroon DD", "SMA200 DD", "held DD", "gap (pts)", "P(Aroon ahead)"])


def t_grid(s: dict) -> str:
    rows = []
    for fund, g in s["grid"].items():
        rows.append({"fund": fund, "window": f"{g['window'][0]} to {g['window'][1]}", "SMA200 to cash": pc(g["sma_cagr"]), "(180, 60)": pc(g["cagr_180_60"]), "cells above the SMA200": f"{g['cells_beating']} of 30",
                     "best cell": g["best_cell"].replace("_", " / "), "rank of (180, 60)": g["rank_180_60"], "median gap (pts)": pp(g["median_gap"]), "after tax: share above": pc(g["after_tax"]["share_beat"], 0),
                     "after tax: rank": g["after_tax"]["rank_180_60"]})
    return tb(rows, ["fund", "window", "SMA200 to cash", "(180, 60)", "cells above the SMA200", "best cell", "rank of (180, 60)", "median gap (pts)", "after tax: share above", "after tax: rank"])


def t_grid_cells(s: dict) -> str:
    out = []
    for fund, g in s["grid"].items():
        rows = [{"length": n, **{f"band {b}": pc(g["cagr"][f"{n}_{b}"]) for b in C.GRID_BAND}} for n in C.GRID_N]
        out.append(f"**{fund}**, CAGR before tax by length and band; the SMA200 to cash is {pc(g['sma_cagr'])}\n\n" + tb(rows, ["length", *[f"band {b}" for b in C.GRID_BAND]]))
    return "\n\n".join(out)


def t_relative(s: dict) -> str:
    rows = []
    for f in C.NASDAQ_FUNDS:
        for rule in ("Aroon", "SMA200", "BH"):
            if f == "QQQ" and rule == "BH":
                continue                      # the benchmark against itself
            r = s["relative"][f"{f}|{rule}"]
            rows.append({"fund": f, "rule": rule, "excess CAGR vs QQQ": pp(r["relative"]["excess_cagr"]), "share of days ahead": pc(r["relative"]["pct_above"], 0), "worst relative drawdown": pc(r["relative"]["max_drawdown"] if "max_drawdown" in r["relative"] else r["relative"]["max_relative_drawdown"], 0),
                         "P(ahead after 10y)": f"{r['telltale']['10']['p_gt1']:.2f}", "P(ahead after 20y)": f"{r['telltale']['20']['p_gt1']:.2f}", "median excess a year, 10y": pp(r["telltale"]["10"]["excess_ann_p50"]),
                         "10th pct excess a year, 10y": pp(r["telltale"]["10"]["excess_ann_p10"])})
    return tb(rows, ["fund", "rule", "excess CAGR vs QQQ", "share of days ahead", "worst relative drawdown", "P(ahead after 10y)", "P(ahead after 20y)", "median excess a year, 10y", "10th pct excess a year, 10y"])


def _rules_rows(block: dict, names, with_gap=True) -> list[dict]:
    rows = []
    for n in names:
        r = block["rows"][n]
        row = {"rule": n, "CAGR after tax": pc(r["after_tax"]["cagr"]), "max DD": pc(r["after_tax"]["max_drawdown"], 0), "Sharpe": f"{r['after_tax']['sharpe_post']:.2f}", "CAGR before tax": pc(r["pre_tax"]["cagr"]), "$10k after tax": f"{r['growth_10k']:,.0f}"}
        if with_gap:
            v = r.get("vs_base")
            row["gap to base (pts)"], row["P(beats base)"] = (pp(v["gap"]), f"{v['p']:.2f}") if v else (None, None)
        rows.append(row)
    return rows


COLS_R = ["rule", "CAGR after tax", "max DD", "Sharpe", "CAGR before tax", "$10k after tax", "gap to base (pts)", "P(beats base)"]


def t_rules_na(s: dict) -> str:
    b = s["rules"]["NA"]
    return tb(_rules_rows(b, [*C.NDX_RULES, *NDX_CONTROLS]), COLS_R)


def t_rules_s1(s: dict) -> str:
    return tb(_rules_rows(s["rules"]["S1"], [*RULES_ALL, *ALL_CONTROLS]), COLS_R)


def t_rules_e1(s: dict) -> str:
    return tb(_rules_rows(s["rules"]["E1"], [*RULES_ALL, *ALL_CONTROLS]), COLS_R)


def t_rules_sp(s: dict) -> str:
    out = []
    for tag, label in (("M3", "1968-04-02 to 2026-09-30"), ("P1", "1963-01-02 to 1987-12-31")):
        out.append(f"**{label}**\n\n" + tb(_rules_rows(s["rules"][tag], [*C.SPX_RULES, *SPX_CONTROLS]), COLS_R))
    return "\n\n".join(out)


def t_rules_eras(s: dict) -> str:
    rows = [{"rule": n, **{k: pc(v) for k, v in r["eras_pre_tax"].items()}} for n, r in s["rules"]["NA"]["rows"].items() if n in C.NDX_RULES or n in ("TQQQ_BH", "QQQ_BH")]
    eras = [e for e in WIN["eras_rules"] if any(r[e] is not None for r in rows)]            # 1986-99 opens before the window
    return tb(rows, ["rule", *eras])


def t_portfolio(s: dict) -> str:
    b = s["portfolio"]["MAIN"]
    rows = []
    for n, r in b["rows"].items():
        v = r.get("vs_base")
        rows.append({"slice rule": n, "CAGR after tax": pc(r["cagr"]), "max DD": pc(r["max_drawdown"], 1), "Sharpe": f"{r['sharpe_post']:.2f}", "gap to base (pts)": pp(v["gap"]) if v else None, "P(beats base)": f"{v['p']:.2f}" if v else None,
                     "max DD vs base (pts)": pp(r.get("delta_mdd")) if v else None, "$10k after tax": f"{r['growth_10k']:,.0f}"})
    return tb(rows, ["slice rule", "CAGR after tax", "max DD", "Sharpe", "gap to base (pts)", "P(beats base)", "max DD vs base (pts)", "$10k after tax"])


def t_decision(s: dict) -> str:
    rows = []
    for tag, label in (("MAIN", "MAIN 2000 to the end"), ("CUT", "to the parity cut"), ("D1", "one session later"), ("E1", "from 2010")):
        for c, v in s["portfolio"][tag]["candidates"].items():
            g = v["gates"]
            rows.append({"window": label, "candidate": c, "P(CAGR above base)": f"{v['p_cagr']:.3f}", "gap (pts)": pp(v["gap"], 2), "max DD vs base (pts)": pp(v["mdd_gap"]), "rule gates": f"{sum(v['decision']['gates_detail'].values())} of 4", "required gates": f"{g['required_passed']} of 5", "all gates": f"{g['all_passed']} of 7",
                         "failed clauses": ", ".join(v["decision"]["failed"]) or "none", "swap": "yes" if v["decision"]["swap"] else "no"})
    return tb(rows, ["window", "candidate", "P(CAGR above base)", "gap (pts)", "max DD vs base (pts)", "rule gates", "required gates", "all gates", "failed clauses", "swap"])


def t_gates(s: dict) -> str:
    rows = []
    for c, v in s["portfolio"]["MAIN"]["candidates"].items():
        g = v["gates"]
        rows.append({"candidate": c, **{k: ("pass" if g["passes"][k] else "fail") for k in GATE_KEYS}, "PBO": f"{g['detail']['pbo']:.2f}", "walk-forward": f"{g['detail']['walk_forward'][0]} of {g['detail']['walk_forward'][1]}",
                     **{f"DSR p at n={n}": f"{p:.3f}" for n, p in g["dsr_p_at_n"].items()}, "DSR p at the family n": f"{g['detail']['dsr_p_family']:.3f}"})
    return tb(rows, ["candidate", *GATE_KEYS, "PBO", "walk-forward", *[f"DSR p at n={n}" for n in VALIDATION["dsr_also_at_n"]], "DSR p at the family n"])


def t_robust(s: dict) -> str:
    rows = []
    for name, b in s["robustness"].items():
        row = {"variant": name.replace("_", " "), "window": f"{b['window'][0]} to {b['window'][1]}"}
        for f in C.FUNDS:
            r = b["funds"][f]
            row[f] = f"{pp(r['aroon_sma']['gap'])} ({r['aroon_sma']['p']:.2f})"
        rows.append(row)
    base = s["head_to_head"]["NC"]
    rows.insert(0, {"variant": "base (NC)", "window": f"{base['window'][0]} to {base['window'][1]}", **{f: f"{pp(base['funds'][f]['aroon_sma']['gap'])} ({base['funds'][f]['aroon_sma']['p']:.2f})" for f in C.FUNDS}})
    return tb(rows, ["variant", "window", *C.FUNDS])


def t_trials(s: dict) -> str:
    t = s["trials"]
    rows = [{"block": "the fifteen rules of the legacy SPEC", "configs": t["rules"]}, {"block": "SMA200 to cash on the six funds", "configs": t["sma_to_cash"]}, {"block": "grid cells (2 grids of 30, less the two that are rules)", "configs": t["grid_cells"]},
            {"block": "counted here", "configs": t["counted"]}, {"block": "registered in meta.yaml and TRIALS.csv", "configs": t["registered"]}, {"block": "family n used by the deflated Sharpe", "configs": s["family"]["n"]}]
    return tb(rows, ["block", "configs"])


def t_parity(s: dict) -> str:
    p = s["parity"]
    by: dict = {}
    for c in [*p["outside"]]:
        by.setdefault(c["step"], []).append(c)
    allc: dict = {}
    for c in p["cells"]:
        allc.setdefault(c["step"], []).append(c)
    rows = [{"step": k, "cells": len(v), "within tolerance": sum(bool(x["within"]) for x in v if x["within"] is not None), "outside": sum(x["within"] is False for x in v)} for k, v in allc.items()]
    return tb(rows, ["step", "cells", "within tolerance", "outside"])


def t_parity_outside(s: dict) -> str:
    rows = [{"step": c["step"], "cell": c["cell"], "legacy": f"{c['post']:.4f}", "rebuilt": f"{c['rebuilt']:.4f}", "diff": f"{c['rebuilt'] - c['post']:+.4f}"} for c in s["parity"]["outside"]]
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
        else:
            d = v.get("max_abs_diff", v.get("mismatch_sessions", v.get("changed")))
            rows.append({"identity": k, "this study": f"{d}", "cited": "0", "abs diff": f"{d:.2e}" if isinstance(d, float) else str(d)})
    return tb(rows, ["identity", "this study", "cited", "abs diff"])


def t_hyp(s: dict) -> str:
    bar = {"H1": "R_POST CAGR within 1 pt of 40.5% and max DD within 3 pts of -85.5%", "H2": "financing takes at least 5 pts off", "H3": "Aroon above SMA200 on all 6 funds, from 1986-11",
           "H4": "P(Aroon ahead) at least 0.95 on QQQ, QLD, TQQQ", "H5": "S&P 1963-87: gap below 0 and P at most 0.05 on SPY, SSO, UPRO", "H6": "UPRO gap below 0 over 1968-2026", "H7": "gap below 0 in 2003-09 on all 6",
           "H8": "at most 50% (TQQQ) and 25% (UPRO) of cells beat the SMA200; (180, 60) is the best on TQQQ", "H9": "A_CASH beats A_SQQQ by at least 5 pts, after tax", "H10": "telltale P of Aroon at least the SMA200's at 10 and 20 years on TQQQ",
           "H11": "no candidate passes the swap rule in P on MAIN", "H12": "buy-and-hold beats Aroon on 6 of 6 and the SMA200 on 5 of 6 (UPRO the exception), 2003-26"}
    key = {"H1": lambda h: f"{pc(h['cagr'])}, {pc(h['max_drawdown'])}", "H2": lambda h: f"-{100 * h['drop']:.1f} pts", "H3": lambda h: f"{h['funds_above']} of 6 above ({pp(min(h['gaps'].values()))} to {pp(max(h['gaps'].values()))} pts)",
           "H4": lambda h: ", ".join(f"{k} {v:.2f}" for k, v in h["p"].items()), "H5": lambda h: ", ".join(f"{k} {pp(h['gaps'][k])} (P {h['p'][k]:.2f})" for k in h["gaps"]), "H6": lambda h: f"{pp(h['gap'])} pts",
           "H7": lambda h: f"{pp(max(h['gaps'].values()))} to {pp(min(h['gaps'].values()))} pts", "H8": lambda h: f"TQQQ {pc(h['tqqq_share'], 0)} (rank {h['tqqq_rank']}), UPRO {pc(h['upro_share'], 0)} (rank {h['upro_rank']})",
           "H9": lambda h: f"{pc(h['a_cash'])} against {pc(h['a_sqqq'])}: {pp(h['gap'])} pts", "H10": lambda h: f"10y {h['p_gt1']['10']['Aroon']:.2f} / {h['p_gt1']['10']['SMA200']:.2f}; 20y {h['p_gt1']['20']['Aroon']:.2f} / {h['p_gt1']['20']['SMA200']:.2f}",
           "H11": lambda h: ", ".join(f"{k}: {v} of the rule's 4 gates" for k, v in h["rule_gates_passed"].items()), "H12": lambda h: f"BH beats Aroon {h['bh_beats_aroon']} of 6, the SMA200 {h['bh_beats_sma']} of 6"}
    rows = [{"hypothesis": k, "bar": bar[k], "result": key[k](v), "verdict": "holds" if v["pass"] else "does not hold"} for k, v in s["hypotheses"].items()]
    return tb(rows, ["hypothesis", "bar", "result", "verdict"])


TABLES = (t_data, t_replication, t_replication_eras, t_h2h, t_h2h_gap, t_eras, t_eras_log, t_eras_bh, t_sp, t_etf_era, t_grid, t_grid_cells, t_relative, t_rules_na, t_rules_s1, t_rules_e1, t_rules_sp, t_rules_eras, t_portfolio, t_decision, t_gates,
          t_robust, t_trials, t_parity, t_parity_outside, t_cited, t_identities, t_hyp)


def write_tables(summary: dict) -> None:
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")


# ---- figures ---------------------------------------------------------------------------------------------------

def era_label(e: str) -> str:
    """Plotly reads a label such as 2000-02 as a date: the figures spell the era out."""
    return e.replace("-", " to 20") if e in ("2000-02", "2003-09", "2020-26", "2003-26") else e


def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    h, w, c_end, R_end = s["head_to_head"], extra["w"], extra["c_end"], extra["R_end"]
    nc = h["NC"]["funds"]
    # fig01: the CAGR of each rule on the six funds (the numbers on the bars are the second channel)
    cagr = pd.DataFrame({lab: {f: nc[f][k]["cagr"] for f in C.FUNDS} for lab, k in (("Aroon(180) +-60", "Aroon"), ("SMA200 +-2%", "SMA200"), ("held", "BH"))})
    _save(charts.bar(cagr, title="Aroon against the SMA200 on six funds: CAGR, November 1986 to September 2026", subtitle=SUB + "; Aroon on the index price, the SMA200 on the total return", y_title="CAGR", value_format="{:.1%}"), "fig01-cagr.png")
    # fig02: the gap by era
    eras = [e for e in WIN["eras"] if h["NC"]["eras"]["TQQQ"][e]["aroon_sma"] is not None]      # 1986-89 starts before the window
    gap = pd.DataFrame({era_label(e): {f: h["NC"]["eras"][f][e]["aroon_sma"] for f in C.FUNDS} for e in eras}).astype(float)
    _save(charts.heatmap(gap * 100, title="Aroon less SMA200, CAGR gap in points a year, by era", subtitle="Each cell prints its gap: negative is the SMA200 ahead; the gap is positive in the early eras and negative in 2003-09",
                         diverging=True, text=gap.map(lambda v: "" if pd.isna(v) else f"{100 * v:+.1f}")), "fig02-era-gap.png")
    # fig03: share of the sessions out of the market, by era
    sess = pd.DataFrame({"Aroon (Nasdaq)": w.state("TQQQ", "Aroon"), "SMA200 (Nasdaq)": w.state("TQQQ", "SMA200")}).loc["1986-11-03":]
    out = pd.DataFrame({era_label(e): (1 - sess.loc[str(a) if a else None: str(b) if b else None].mean()) for e, (a, b) in WIN["eras"].items() if e not in ("all", "1986-89")}).T
    _save(charts.bar(out, title="Share of the sessions out of the market, by era (Nasdaq)", subtitle="Sessions from 1986-11-03 to 2026-11-27 in which each rule holds T-bills; the Nasdaq states are shared by QQQ, QLD and TQQQ", y_title="share of sessions out", value_format="{:.0%}"), "fig03-out-of-market.png")
    # fig04: drawdowns of TQQQ with each rule
    dd = pd.DataFrame({lab: c_end[("TQQQ", k)] / c_end[("TQQQ", k)].cummax() - 1 for lab, k in (("Aroon(180) +-60", "Aroon"), ("SMA200 +-2%", "SMA200"), ("TQQQ held", "BH"))})
    _save(charts.line(dd, title="TQQQ: drawdown with each rule, 1986 to 2026", benchmark="TQQQ held", dashes=True, y_title="drawdown", x_title="date", percent=True, subtitle=SUB), "fig04-drawdown.png")
    # fig05: against buy-and-hold by era, on TQQQ and UPRO
    e5 = ("2000-02", "2003-09", "2010s", "2020-26", "2003-26", "all")
    bh = pd.DataFrame({f"{f} {r}": {era_label(e): h["NC"]["eras"][f][e][k] for e in e5} for f in ("TQQQ", "UPRO") for r, k in (("Aroon", "aroon_bh"), ("SMA200", "sma_bh"))}).astype(float) * 100
    _save(charts.bar(bh, title="Aroon and the SMA200 less the fund held, points a year, by era", subtitle="TQQQ and UPRO; the edge is the 2000-02 fall, and from 2003 holding the fund was ahead on TQQQ", y_title="points a year", value_format="{:+.1f}"), "fig05-vs-held.png")
    # fig06: the S&P gap by window
    sp = pd.DataFrame({lab: {f: cg(h[win]["funds"][f]) * 100 for f in C.SP_FUNDS} for lab, win in (("1963-1987", "P1"), ("1968-2026", "M3"), ("1986-2026", "NC"))})
    _save(charts.bar(sp, title="Aroon less SMA200 on the S&P funds, points a year, by window", subtitle="Before 1987 the sign is the opposite of the post's window; one bar group per window, one bar per fund", y_title="points a year", value_format="{:+.1f}"), "fig06-sp-before-1987.png")
    # fig07 and fig08: the grids
    for fig, fund in (("fig07-grid-tqqq.png", "TQQQ"), ("fig08-grid-upro.png", "UPRO")):
        g = s["grid"][fund]
        z = pd.DataFrame({f"band {b}": {n: g["cagr"][f"{n}_{b}"] for n in C.GRID_N} for b in C.GRID_BAND}) * 100
        _save(charts.heatmap(z, title=f"Aroon(N) +-band to cash on {fund}: CAGR before tax, % a year", subtitle=f"The SMA200 to cash earns {100 * g['sma_cagr']:.1f}%; {g['cells_beating']} of 30 cells are above it, (180, 60) ranks {g['rank_180_60']}",
                             text=z.map(lambda v: f"{v:.1f}")), fig)
    # fig09 and fig10: relative to QQQ
    bench = R_end.f["QQQ"]
    rel = pd.DataFrame({lab: relative_equity(c_end[("TQQQ", k)], bench) for lab, k in (("Aroon(180) +-60", "Aroon"), ("SMA200 +-2%", "SMA200"), ("TQQQ held", "BH"))})
    _save(charts.line(rel.loc["1987":], title="TQQQ with each rule, relative to QQQ held", benchmark="TQQQ held", dashes=True, log=True, y_title="ratio to QQQ (log, 1 = QQQ)", x_title="date", subtitle=SUB + "; above 1 is ahead of the Nasdaq"), "fig09-relative-qqq.png")
    tt = pd.DataFrame({f"{rule}": {f"{f}, {hz}y": s["relative"][f"{f}|{rule}"]["telltale"][hz]["p_gt1"] for f in C.NASDAQ_FUNDS for hz in ("10", "20")} for rule in ("Aroon", "SMA200", "BH")})
    _save(charts.bar(tt, title="Telltale against QQQ: share of holding periods that end ahead", subtitle="Every entry date after the warm-up; 10 and 20 years; 'BH' is the fund held", y_title="share of holding periods ahead of QQQ", value_format="{:.0%}"), "fig10-telltale.png")
    # fig11: the gates of the three candidates
    cols = list(GATE_KEYS)
    cand = s["portfolio"]["MAIN"]["candidates"]
    z = pd.DataFrame({c: [1.0 if v["gates"]["passes"][k] else 0.0 for k in cols] for c, v in cand.items()}, index=cols).T
    txt = pd.DataFrame({c: ["✓ pass" if v["gates"]["passes"][k] else "✗ fail" for k in cols] for c, v in cand.items()}, index=cols).T
    _save(charts.heatmap(z, title="The seven gates of each candidate against the base slice, in the portfolio", subtitle="Dark with ✓: pass; light with ✗: fail. The PBO reads the 16 columns of the 15 rules and the base, the others the difference curve; the last two monitor only", text=txt), "fig11-gates.png")


def csvs(s: dict) -> None:
    keep = ("cagr", "max_drawdown", "sharpe_post", "growth_10k", "switches", "time_in", "cagr_after_tax")
    rows = [{"window": win, "fund": f, "rule": k, **{c: v.get(c) for c in keep}} for win, b in s["head_to_head"].items() for f, r in b["funds"].items() for k, v in r.items() if k in ("Aroon", "SMA200", "BH")]
    pd.DataFrame(rows).to_csv(RESULTS / "headtohead.csv", index=False, float_format="%.8g")
    pd.DataFrame([{"config": k, **{c: v[c] for c in ("cagr", "max_drawdown", "end_10k", "switches")}} for k, v in s["replication"]["cut"].items() if k.startswith("R_")]).to_csv(RESULTS / "replication.csv", index=False, float_format="%.8g")
    pd.DataFrame([{"fund": f, "era": e, **v} for f, b in s["head_to_head"]["NC"]["eras"].items() for e, v in b.items()]).to_csv(RESULTS / "eras.csv", index=False, float_format="%.8g")
    pd.DataFrame([{"fund": f, "length": int(k.split("_")[0]), "band": int(k.split("_")[1]), "cagr": v, "mdd": g["mdd"][k], "cagr_after_tax": g["after_tax"]["cagr"][k]} for f, g in s["grid"].items() for k, v in g["cagr"].items()]).to_csv(RESULTS / "grid.csv", index=False,
                                                                                                                                                                                                                      float_format="%.8g")
    pd.DataFrame([{"window": tag, "rule": n, "cagr_after_tax": r["after_tax"]["cagr"], "max_drawdown": r["after_tax"]["max_drawdown"], "cagr_pre_tax": r["pre_tax"]["cagr"], "gap_to_base": (r.get("vs_base") or {}).get("gap"),
                  "p": (r.get("vs_base") or {}).get("p")} for tag, b in s["rules"].items() for n, r in b["rows"].items()]).to_csv(RESULTS / "rules.csv", index=False, float_format="%.8g")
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
