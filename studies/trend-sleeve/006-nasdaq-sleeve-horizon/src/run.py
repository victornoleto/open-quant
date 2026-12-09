"""Study trend-sleeve/006: a leveraged Nasdaq-100 fund held for 10, 20 and 30 years against QQQ (the historical windows, the telltale of `oq_tools.core.relative`, a Monte Carlo of 10,000 paths per scenario and the Kelly
arithmetic), and the QLD / TQQQ rotation rules against the base slice (alone and in study portfolio/000's final portfolio, judged by the swap rule frozen in study trend-sleeve/004).

`uv run python studies/trend-sleeve/006-nasdaq-sleeve-horizon/src/run.py` writes results/ and assets/ and prints the verdicts; `--tables` rebuilds results/tables.md from results/summary.json with no run. Bars, windows, costs and
the family come from meta.yaml, written before the first run. Studies return-stacking/004 to trend-sleeve/005's code is loaded from their files, not copied. Nothing here writes to the database. The Monte Carlo runs in worker processes: run it
inside `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0` (the workers number `WORKERS`).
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

from oq_data import store  # noqa: E402,F401
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.signals.trend import ma_signal  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C21, C20, C19, C18, C17, C15, C13 = C.load_021(), C.load_020(), C.load_019(), C.load_018(), C.load_017(), C.load_015(), C.load_013()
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
CUT = str(WIN["parity_cut"]["to"])                       # the legacy's end: 2026-09-30
BASE_F = dict(R15.BASE_F)
SLICE_W = 0.20                                           # the slice of study portfolio/000's FINAL (30 RSST / 15 JPFP / 35 GDE / 20 slice)
WORKERS = 4                                              # 8 workers at 1,000 paths a chunk reach the 10 GB limit in the parametric scenarios
HORIZONS = (3, 5, 10, 15, 20, 30)
CONTRIB = META["monte_carlo"]["contrib"]["amount"]
SUB = "5 bps a side, no tax"
SUB_TAX = "5 bps a side, after the 15% tax with the final liquidation"
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
OFF = {"LRS_UPRO": "CASH", "QUAD_K2": "ZROZ", "REARM_T35D60": "ZROZ", "REARM_T20D120": "ZROZ", "OCTA_K6_QLD": "ZROZ", "OCTA_K6_TQQQ": "ZROZ", "TAT-NDX200": "IEF", "R08": "IEF", "AROON_X3": "IEF", "BASE": "IEF"}
NDX_RULES = ("QUAD_K2", "REARM_T35D60", "REARM_T20D120", "OCTA_K6_QLD", "OCTA_K6_TQQQ")
SLICE_RULES = (*C.ROTATION, *C.HORIZON_CANDIDATES)          # the 9 configurations of the slice (6 rotation + the horizon candidates)
CONTROLS = ("QQQ_BH", "SPY_BH", "TQQQ_BH")
SLICE_COLS = ("SPY", "QQQ", "UPRO", "QLD", "TQQQ", "IEF", "ZROZ", "QLD12", "TQQQ12", "CASH")
MC_STRATS = ("X1_BH", *C.COUNTED, "SPY_BH", "TAT-SMA200")
_EXTRA = yaml.safe_load((C.STUDIES / "trend-sleeve/004-sleeve-signal-upgrades" / "meta.yaml").read_text())["datasets"]["tickers"]
_EXTRA21 = yaml.safe_load((C.STUDIES / "trend-sleeve/005-aroon-vs-sma200" / "meta.yaml").read_text())["datasets"]["tickers"]
TICKERS = list(dict.fromkeys([*META["datasets"]["tickers"], *_EXTRA, *_EXTRA21]))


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
    """The legs, the total-return simulations the rules read and the target weights of every configuration of the slice on the full calendar (the sessions of SPYSIM, from 1885), computed once."""

    def __init__(self):
        px = load_prices(TICKERS)
        self.px = px
        self.cal = px["SPYSIM"].dropna().index
        self.levels = C.leg_levels(px)
        sim = {k: px[f"{k}SIM"].dropna() for k in ("SPY", "QQQ", "QLD", "ZROZ")}
        self.sim = sim
        self.end = str(self.levels[list(C.LEGS)].dropna().index[-1].date())
        self.decided = {r: C.decided_weights(r, self.cal, spy=sim["SPY"], qqq=sim["QQQ"], qld=sim["QLD"], zroz=sim["ZROZ"]) for r in C.ROTATION}
        self.states = C.candidate_states(self.cal, qqq=sim["QQQ"])
        for cand in C.HORIZON_CANDIDATES:
            self.decided[cand] = C.candidate_weights(cand, self.states)
        self.base_state = C21.on_calendar(ma_signal(sim["SPY"], 200, enter=0.02, exit=0.02), self.cal)
        self.decided["BASE"] = C21.two_asset(self.base_state, "UPRO", "IEF")


class Ruler:
    """One ruler: a frame of leg levels (rebased to 1) and a cache of curves through study return-stacking/004's simulator with study trend-sleeve/003's final liquidation. A curve is named by the caller, who builds the weights."""

    def __init__(self, tag: str, f: pd.DataFrame, kind: str = "S"):
        # the simulator's `CASH` is uninvested money that earns nothing: the T-bill asset goes by `TBILL` (study return-stacking/004's name) in the frame and in the weights
        f = f.drop(columns="CASH") if "TBILL" in f and "CASH" in f else f.rename(columns={"CASH": "TBILL"})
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


def cut(f: pd.DataFrame, start, end) -> pd.DataFrame:
    g = f.loc[ts(start):ts(end)]
    return g / g.iloc[0]


def s_ruler(w: World, tag: str, start: str, end: str | None = None) -> Ruler:
    return Ruler(tag, C21.frame(w.levels, SLICE_COLS, start, end))


def held(R: Ruler, w: World, name: str, lag: int = 1) -> pd.DataFrame:
    """The weights held on the sessions of a ruler: the ones decided `lag` sessions earlier (the first sessions in the rule's off asset). A control is the fund always."""
    if name in CONTROLS:
        return pd.DataFrame({name.removesuffix("_BH"): 1.0}, R.idx)
    return C21.held_weights(w.decided[name], R.idx, OFF[name], lag)


def switches_per_year(weights: pd.DataFrame) -> float:
    years = (weights.index[-1] - weights.index[0]).days / 365.25
    return float((weights.diff().abs().sum(axis=1).iloc[1:] > 1e-9).sum() / years)


# ---- Part C: the Kelly arithmetic ---------------------------------------------------------------------------------

def kelly_block(w: World, mc: dict) -> dict:
    out = {}
    for u, (a, b) in (("NDX", ("1986-01-03", CUT)), ("SPX", ("1928-01-03", CUT))):
        r = C.returns(w.levels, u, a, b)
        k = C.kelly(r)
        k["sample"] = [str(r.index[0].date()), str(r.index[-1].date())]
        k["years"] = float(len(r) / C.PPY)
        k["mc_c5a_median_growth"] = {kk: mc["C5a"]["lump"][20][ss]["raw_growth_median"] for kk, ss in (("1", "X1_BH"), ("2", "X2_BH"), ("3", "X3_BH"))} if u == "NDX" else None
        out[u] = k
    return out


# ---- Part A: the historical windows and the telltale ----------------------------------------------------------------

def windows_block(w: World) -> dict:
    """The windows of 3, 5, 10, 15, 20 and 30 years of the Nasdaq and of the S&P samples (lump sum and a monthly contribution): the statistics of every strategy at its mark, the number of windows and the independent ones."""
    out = {}
    for u, (a, b) in (("NDX", ("1986-01-03", CUT)), ("SPX", ("1928-01-03", CUT))):
        r = C.returns(w.levels, u, a, b)
        years = len(r) / C.PPY
        out[u] = {"sample_years": float(years), "sample": [str(r.index[0].date()), str(r.index[-1].date())], "lump": {}, "monthly": {}}
        for y in HORIZONS:
            for flow, c in (("lump", 0.0), ("monthly", CONTRIB)):
                win = C.history_windows(r, y, c)
                if win is None:
                    continue
                s = C.summarize_mark(win["res"], y, win["n"], c, dates=win["dates"])
                s.update({"windows": int(len(win["dates"])), "independent": round(years / y, 1), "first": str(win["dates"][0].date()), "last": str(win["dates"][-1].date())})
                out[u][flow][str(y)] = s
    return out


def code_weights(code: np.ndarray, index: pd.DatetimeIndex) -> pd.DataFrame:
    """One-hot weights over the six vehicles from the asset decided at each close."""
    return pd.DataFrame(np.eye(len(C.COLS))[code.astype(int)], index, list(C.COLS))


def telltale_block(w: World) -> tuple[dict, dict]:
    """The continuous curves before tax (5 bps, the legs' expense ratios in) of the strategies of one asset at a time from 1986-01-03 (the Nasdaq, against QQQSIM) and from 1928-01-03 (the S&P, against SPYSIM), and
    for each the relative equity, its statistics, the telltale of `oq_tools.core.relative` at 10, 20 and 30 years, and the relative equity from the 2000 peak (the Nasdaq)."""
    t = TEST["telltale"]
    out: dict = {}
    curves: dict = {}
    peak = ts(WIN["peak_2000"])
    for u, start in (("NDX", "1986-01-03"), ("SPX", "1928-01-03")):
        r = C.returns(w.levels, u, start, w.end)
        F = (1.0 + r).cumprod()
        F = F / F.iloc[0]
        R = Ruler(f"T|{u}", F.rename(columns={"X1": "X1", "CASH": "CASH"}))
        st = C.path_states(F["X1"].to_numpy(), F["SPY"].to_numpy())
        codes = C.codes_of(st)
        bench = F["X1"]
        out[u] = {"window": [str(F.index[0].date()), str(F.index[-1].date())], "strategies": {}}
        for name in (s for s in C.STRATS if s not in ("X1_BH", "MIX-50")):
            wt = code_weights(codes[name], F.index)
            wt = wt if name in ("X2_BH", "X3_BH", "SPY_BH") else C21.held_weights(wt, F.index, "IEF", 1)
            eq = R.pre(f"{u}|{name}", wt)
            curves[(u, name)] = eq
        mix = pd.DataFrame({"X3": 0.5, "IEF": 0.5}, F.index)
        curves[(u, "MIX-50")] = R.pre(f"{u}|MIX-50", mix)
        for name in (s for s in C.STRATS if s != "X1_BH"):
            eq = curves[(u, name)]
            item = {"relative": relative_summary(relative_equity(eq, bench), warmup=t["warmup"]),
                    "end_since_warmup": float(relative_equity(eq.iloc[t["warmup"]:], bench.iloc[t["warmup"]:]).iloc[-1]),
                    "telltale": {str(h): telltale(windows(eq, bench, h, warmup=t["warmup"]), h) for h in t["horizons"]}}
            if u == "NDX":
                item["from_2000_peak"] = relative_summary(relative_equity(eq.loc[peak:], bench.loc[peak:]), warmup=0)
            out[u]["strategies"][name] = item
        out[u]["bench"] = bench
    benches = {u: out[u].pop("bench") for u in out}
    return out, {"curves": curves, "bench": benches}


# ---- Part B: the Monte Carlo -----------------------------------------------------------------------------------------

QUANTILES = (0.05, 0.25, 0.5, 0.75, 0.95)


def mc_block(w: World) -> tuple[dict, dict]:
    """The eleven scenarios of meta.yaml, 10,000 paths each, and the monthly contribution in C1, C3 and C4a: the statistics at 10, 20 and 30 years, the quantiles of the ratio to the 1x index, and for C1 the
    points of the thesis figure (the maximum drawdown and the ratio of TQQQ held and of TAT-NDX200 at 20 years)."""
    ndx = C.returns(w.levels, "NDX", *META["monte_carlo"]["samples"]["nasdaq"])
    spx = C.returns(w.levels, "SPX", *META["monte_carlo"]["samples"]["sp"])
    t0 = time.time()
    h = C.fit_hmm(ndx)
    t0 = tick("hmm fit", t0)
    sc, info = C.scenarios(ndx, spx, h)
    out: dict = {"model": info, "paths": C.N_PATHS, "seed": C.SEED, "scenarios": {}}
    extra: dict = {}
    for name, (spec, contributes) in sc.items():
        res = C.run_scenario(spec, 0.0, workers=WORKERS)
        entry = {"lump": {y: v for y, v in C.summarize_scenario(res, 0.0).items()}, "quantiles": {}}
        for y, m in C.MARKS.items():
            b1 = res[("X1_BH", m, "liq")]
            entry["quantiles"][y] = {s: [float(np.quantile(res[(s, m, "liq")] / b1, q)) for q in QUANTILES] for s in MC_STRATS if s != "X1_BH"}
        if name == "C1":
            m = C.MARKS[20]
            b1 = res[("X1_BH", m, "liq")]
            extra["thesis"] = pd.DataFrame({"x3_mdd": res[("X3_BH", m, "mdd")], "x3_ratio": res[("X3_BH", m, "liq")] / b1, "tat_mdd": res[("TAT-NDX200", m, "mdd")], "tat_ratio": res[("TAT-NDX200", m, "liq")] / b1})
        del res
        if contributes:
            resm = C.run_scenario(spec, CONTRIB, workers=WORKERS)
            entry["monthly"] = C.summarize_scenario(resm, CONTRIB)
            del resm
        out["scenarios"][name] = entry
        t0 = tick(f"monte carlo {name}", t0)
    out["criterion"] = criterion(out["scenarios"])
    return out, extra


def criterion(sc: dict) -> dict:
    """The legacy's persistence criterion (20 years, lump sum, against the 1x index) for the counted strategies, with every check and the P(abaixo do capital)."""
    c = BARS["h3"]
    out = {}
    for s in C.COUNTED:
        p = {k: v["lump"][20][s]["p_beat_x1"] for k, v in sc.items()}
        med = {k: v["lump"][20][s]["ratio_median"] for k, v in sc.items() if k in c["median_scenarios"]}
        below = sc["C1"]["lump"][20][s]["p_below_invested"]
        chk = {"p_c1": p["C1"] >= c["p_c1_min"], "p_c3": p["C3"] >= c["p_stress_min"], "p_c4a": p["C4a"] >= c["p_stress_min"], "p_below_c1": below <= c["p_below_max"], "median_all": all(v > 1 for v in med.values())}
        out[s] = {"winner": all(chk.values()), "checks": chk, "p_beat": p, "ratio_median": med, "p_below_c1": below}
    return out


# ---- Part R: the rotation rules on the slice ------------------------------------------------------------------------

def rules_block(w: World, tag: str, start: str, end: str | None, names, controls=CONTROLS, *, lag: int = 1, cost: float = COST, eras: bool = True) -> tuple[dict, Ruler]:
    """Each configuration of the slice alone after the 15% tax with the final liquidation, and before it: the headline, the switches, the gap to the base slice with its P, and the era CAGRs."""
    R = s_ruler(w, tag, start, end)
    out: dict = {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "sessions": int(len(R.idx)), "rows": {}}
    allnames = ["BASE", *[n for n in names if n != "BASE"], *controls]
    wts = {n: held(R, w, n, lag) for n in allnames}
    cs = {n: R.curves(f"{n}|{lag}", wts[n], cost=cost) for n in allnames}
    base = cs["BASE"]
    for n in allnames:
        c = cs[n]
        row = {"after_tax": head(c.after_tax, R.cash), "deferred": head(c.net, R.cash), "pre_tax": head(c.gross, R.cash), "growth_10k": float(c.after_tax.iloc[-1]), "switches": switches_per_year(wts[n])}
        if n != "BASE":
            row["vs_base"] = gap_stats(c.after_tax, base.after_tax)
            row["vs_base_pre_tax"] = gap_stats(c.gross, base.gross)
        if eras:
            row["eras_pre_tax"] = {k: C21.era_cagr(c.gross, *v) for k, v in WIN["eras"].items()}
            row["eras_after_tax"] = {k: C21.era_cagr(c.after_tax, *v) for k, v in WIN["eras"].items()}
        out["rows"][n] = row
    return out, R


def era_windows(w: World, names) -> dict:
    """The legacy's two eras as separate runs of the slice alone, as the legacy ran them: 1986-01-03 to 1999-12-31 and 2000-01-03 to the end, each after tax with its own final liquidation."""
    a, b = WIN["ERA_90s"], WIN["ERA_00"]
    r90, _ = rules_block(w, "ERA_90s", str(a["from"]), str(a["to"]), names, eras=False)
    r00, _ = rules_block(w, "ERA_00", str(b["from"]), None, names, eras=False)
    return {"ERA_90s": r90, "ERA_00": r00}


def calibration_block(w: World) -> dict:
    """The r/LETFs post's convention on its window: no cost, no tax, the signal of t-1 earning t (delay 0), 1986-01-03 to 2026-04-17, against the numbers the legacy compared with."""
    c = WIN["CALIB"]
    R = s_ruler(w, "CALIB", str(c["from"]), str(c["to"]))
    out = {}
    for r in C.ROTATION:
        if r == "LRS_UPRO" or r in LP["rotation"]["calibration"]:
            eq = R.pre(f"{r}|0", held(R, w, r, 0), cost=0.0)
            h = head(eq, R.cash)
            out[r] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"]}
    return {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "rules": out}


def octa_lags(w: World) -> dict:
    """Octa K6 on TQQQ and on QLD with the signal executed at the same close (delay 0), the next close (1) and one session later (2): the slice alone before and after tax, from 1986-01-03."""
    R = s_ruler(w, "octa", str(WIN["STAND"]["from"]), None)
    out = {}
    for r in ("OCTA_K6_QLD", "OCTA_K6_TQQQ"):
        out[r] = {}
        for lag in (0, 1, 2):
            c = R.curves(f"{r}|{lag}", held(R, w, r, lag))
            out[r][str(lag)] = {"pre_tax": head(c.gross, R.cash)["cagr"], "after_tax": head(c.after_tax, R.cash)["cagr"], "max_drawdown": head(c.after_tax, R.cash)["max_drawdown"]}
    return out


# ---- study portfolio/000's final portfolio: the decision ---------------------------------------------------------------------

def p_ruler(w: World, funds: pd.DataFrame, start: str, end: str | None = None, tag: str = "P") -> Ruler:
    """Study portfolio/000's fund frame (SPY, T-bills, RSST, JPFP, GDE, UPRO, IEF) cut to the window and rebased, plus the legs the rules hold that it lacks (QQQ, QLD, TQQQ, QLD12, TQQQ12, ZROZ)."""
    f = cut(funds[["SPY", "TBILL", "RSST", "JPFP", "GDE", "UPRO", "IEF"]], start, end)
    for leg in ("QQQ", "QLD", "TQQQ", "QLD12", "TQQQ12", "ZROZ"):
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


def p_block(w: World, R: Ruler, cands=C.CANDIDATES, lag: int = 1, *, gates: bool = True) -> dict:
    """The base slice, the post's baseline LRS_UPRO and each candidate in the final portfolio, after tax with the final liquidation: the headline, the gap to the base with P and the drawdown gap; with `gates`, the
    seven gates of each candidate on the difference curve over the base (the PBO over the candidates and the base) and the frozen swap rule."""
    names = ["BASE", "LRS_UPRO", *cands]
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
    return out


def entry_dates_block(w: World, funds: pd.DataFrame) -> dict:
    """The portfolio from three later entry dates: the headline gap to the base of each candidate with its P and the drawdown gap (no gates)."""
    out = {}
    for d in WIN["entry_dates"]:
        b = p_block(w, p_ruler(w, funds, str(d), None, f"P|{d}"), gates=False)
        out[str(d)] = {n: {"gap": r["vs_base"]["gap"], "p": r["vs_base"]["p"], "delta_mdd": r["delta_mdd"], "cagr": r["cagr"]} for n, r in b["rows"].items() if n != "BASE"}
    return out


# ---- identities ---------------------------------------------------------------------------------------------------

def identities(w: World, p_main: Ruler, mc_probe: dict) -> dict:
    """The identities of meta.yaml: the base slice and the final portfolio against studies trend-sleeve/001 and portfolio/000, the engine against study trend-sleeve/003's curve, the weights that sum to 1, the absence of look-ahead (20 cuts of
    the historical path) and the Monte Carlo that does not depend on the number of workers (one chunk with 1 and 2 workers)."""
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
    # the engine on the historical Nasdaq path against study trend-sleeve/003's curve of the same rule: TAT-NDX200 on the slice alone after tax, the final liquidation in both
    r = C.returns(w.levels, "NDX", "1986-01-03", CUT)
    win = C.history_windows(r.iloc[: C.WARM + 252 * 3 + 5], 3)       # three years from the entry that follows the warm-up
    first = win["dates"][0]
    n = win["n"]
    liq = float(win["res"]["TAT-NDX200"][n]["liq"][0])
    R = Ruler("id|engine", C21.frame(w.levels, SLICE_COLS, str(first.date()), str(r.index[C.WARM + n - 1].date())))
    eq = R.curves("TAT", held(R, w, "TAT-NDX200"))
    years = n / C.PPY
    out["engine_is_simulator"] = {"engine_cagr": liq ** (1 / years) - 1, "curve_cagr": float(eq.after_tax.iloc[-1] / INITIAL) ** (1 / years) - 1, "tolerance": 0.002}
    out["engine_is_simulator"]["abs_diff"] = abs(out["engine_is_simulator"]["engine_cagr"] - out["engine_is_simulator"]["curve_cagr"])
    sums = [float((held(S, w, n_).sum(axis=1) - 1).abs().max()) for n_ in SLICE_RULES]
    sums += [float((p_weights(p_main, w, n_).sum(axis=1) - 1).abs().max()) for n_ in ("BASE", *C.CANDIDATES)]
    out["weights_sum"] = {"max_abs_diff": max(sums), "tolerance": 1e-12}
    rng = np.random.default_rng(SEED)
    x1 = (1 + r["X1"]).cumprod().to_numpy()
    spy = (1 + r["SPY"]).cumprod().to_numpy()
    full = C.codes_of(C.path_states(x1, spy))
    cuts = rng.choice(np.arange(400, len(x1)), 20, replace=False)
    changed = sum(int(any(int(C.codes_of(C.path_states(x1[: t + 1], spy[: t + 1]))[s][t]) != int(full[s][t]) for s in full)) for t in cuts)
    out["no_look_ahead"] = {"changed": int(changed), "cuts": 20, "tolerance": 0}
    out["mc_reproducible"] = mc_probe
    return out


def mc_probe_block(w: World) -> dict:
    """One small run of the bootstrap scenario with 1 and with 2 workers: the same seed must give the same numbers."""
    ndx = C.returns(w.levels, "NDX", *META["monte_carlo"]["samples"]["nasdaq"])
    spec = ("boot", ndx[list(C.COLS)].to_numpy(np.float32), 63)
    a = C.run_scenario(spec, 0.0, paths=4, chunk=2, T=C.WARM + 300, workers=1, marks=(300,))
    b = C.run_scenario(spec, 0.0, paths=4, chunk=2, T=C.WARM + 300, workers=2, marks=(300,))
    return {"max_abs_diff": float(max(np.abs(a[k] - b[k]).max() for k in a)), "tolerance": 0.0, "paths": 4, "chunks": 2}


def cited_block() -> dict:
    return {k: {kk: C15.cited(v["study"], key) for kk, key in v["keys"].items()} for k, v in META["cited"].items()}


# ---- the run --------------------------------------------------------------------------------------------------------

def data_block(w: World) -> dict:
    first = lambda x: str(x.dropna().index[0].date())  # noqa: E731
    return {"sessions_spysim": int(len(w.cal)), "end": w.end, "parity_cut": CUT, "legs_first": {c: first(w.levels[c]) for c in C.LEGS},
            "state_on_share": {k: float(v.loc[ts("1986-01-03"):].mean()) for k, v in {**w.states, "base": w.base_state}.items()}}


def run() -> tuple[dict, dict]:
    t0 = time.time()
    w = World()
    t0 = tick("world", t0)
    s: dict = {"data": data_block(w)}
    s["windows"] = windows_block(w)
    t0 = tick("windows", t0)
    s["telltale"], tt = telltale_block(w)
    t0 = tick("telltale", t0)
    s["mc"], mcx = mc_block(w)
    t0 = tick("mc", t0)
    s["kelly"] = kelly_block(w, s["mc"]["scenarios"])
    stand = WIN["STAND"]
    rules_end, R_end = rules_block(w, "STAND", str(stand["from"]), None, SLICE_RULES)
    rules_cut, _ = rules_block(w, "STAND_CUT", str(stand["from"]), CUT, SLICE_RULES)
    s["rules"] = {"STAND": rules_end, "STAND_CUT": rules_cut, **era_windows(w, SLICE_RULES)}
    s["rules"]["STAND_D1"] = rules_block(w, "STAND_D1", str(stand["from"]), None, SLICE_RULES, lag=2, eras=False)[0]
    for m in (2, 3):
        s["rules"][f"STAND_COST_{m}X"] = rules_block(w, f"STAND_C{m}", str(stand["from"]), None, SLICE_RULES, cost=COST * m, eras=False)[0]
    s["calibration"] = calibration_block(w)
    s["octa_lags"] = octa_lags(w)
    t0 = tick("rules", t0)
    mom = store.read("factor", "MOM") / 100
    S13, *_ = R13.build(w.px, mom)
    funds, _ = R15.extended(S13.funds, w.px, R15.META["costs"]["er"]["JPFP"])
    p_main = p_ruler(w, funds, str(WIN["MAIN"]["from"]), None, "P|MAIN")
    s["portfolio"] = {"MAIN": p_block(w, p_main), "D1": p_block(w, p_main, lag=2), "CUT": p_block(w, p_ruler(w, funds, str(WIN["MAIN"]["from"]), CUT, "P|CUT")),
                      "E1": p_block(w, p_ruler(w, funds, "2010-01-04", None, "P|E1"))}
    s["portfolio"]["entry_dates"] = entry_dates_block(w, funds)
    t0 = tick("portfolio", t0)
    s["identities"] = identities(w, p_main, mc_probe_block(w))
    s["cited"] = cited_block()
    s["trials"] = {"horizon": len(C.COUNTED) * 2, "rotation": len(C.ROTATION), "registered": META["n_trials"]}
    s["trials"]["counted"] = s["trials"]["horizon"] + s["trials"]["rotation"]
    s["family"] = {"n": int(FAMILY_N), "also_at": VALIDATION["dsr_also_at_n"]}
    s = R13._plain(s)                      # the keys are strings from here, as in summary.json, which the tables read
    s["parity"] = parity(s)
    s["hypotheses"] = R13._plain(hypotheses(s))
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    tick("summary", t0)
    return s, {"w": w, "tt": tt, "mc": mcx, "R_end": R_end}


# ---- the hypotheses and the parity ---------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    b, out = BARS, {}
    sc = s["mc"]["scenarios"]
    lump = lambda k, y, st: sc[k]["lump"][str(y)][st]  # noqa: E731
    c = b["h1"]
    x = lump(c["scenario"], c["years"], c["strategy"])
    out["H1"] = {"pass": bool(c["p_min"] <= x["p_beat_x1"] <= c["p_max"] and x["p_below_invested"] >= c["p_below_min"] and x["p_mdd_80"] >= c["p_mdd80_min"]), "p": x["p_beat_x1"], "p_below": x["p_below_invested"], "p_mdd_80": x["p_mdd_80"]}
    c = b["h2"]
    p10, p30 = lump("C1", 10, c["strategy"])["p_beat_x1"], lump("C1", 30, c["strategy"])["p_beat_x1"]
    out["H2"] = {"pass": bool(abs(p10 - p30) <= c["gap_max"]), "p10": p10, "p30": p30, "gap": abs(p10 - p30)}
    crit = s["mc"]["criterion"]
    out["H3"] = {"pass": bool(not any(v["winner"] for v in crit.values())), "winners": [k for k, v in crit.items() if v["winner"]], "checks_passed": {k: int(sum(v["checks"].values())) for k, v in crit.items()}}
    c = b["h4"]
    p4 = sc[c["scenario"]]["lump"][str(c["years"])]["p_r08_beats_tat"]
    out["H4"] = {"pass": bool(p4 < c["p_max"]), "p": p4}
    k = s["kelly"]["NDX"]
    c = b["h5"]
    out["H5"] = {"pass": bool(c["k_star_min"] <= k["k_star"] <= c["k_star_max"] and k["g_realized"]["3"] < k["g_realized"]["1"]), "k_star": k["k_star"], "g_realized": k["g_realized"], "g_formula": k["g_formula"]}
    c = b["h6"]
    p6 = {n: lump(n, c["years"], c["strategy"])["p_beat_x1"] for n in ("C2a", "C1", "C2b")}
    out["H6"] = {"pass": bool(p6["C2a"] < p6["C1"] < p6["C2b"]), "p": p6}
    c = b["h7"]
    p7 = lump(c["scenario"], c["years"], c["strategy"])["p_beat_x1"]
    out["H7"] = {"pass": bool(p7 <= c["p_max"]), "p": p7}
    c = b["h8"]
    tt = s["telltale"]["NDX"]["strategies"]
    x3, tat = tt["X3_BH"]["telltale"][str(c["years"])]["p_gt1"], tt["TAT-NDX200"]["telltale"][str(c["years"])]["p_gt1"]
    out["H8"] = {"pass": bool(x3 <= c["x3_max"] and tat >= c["tat_min"]), "x3_p_gt1": x3, "tat_p_gt1": tat, "p_gt1_by_horizon": {st: {h: v["telltale"][h]["p_gt1"] for h in v["telltale"]} for st, v in tt.items()}}
    c = b["h9"]
    r90, r00 = s["rules"]["ERA_90s"]["rows"], s["rules"]["ERA_00"]["rows"]
    g90 = {r: r90[r]["after_tax"]["cagr"] - r90["BASE"]["after_tax"]["cagr"] for r in NDX_RULES}
    g00 = {r: r00[r]["after_tax"]["cagr"] - r00["BASE"]["after_tax"]["cagr"] for r in NDX_RULES}
    out["H9"] = {"pass": bool(all(v >= c["era_90s_min"] for v in g90.values()) and all(v <= c["era_00_max"] for v in g00.values())), "gap_1986_1999": g90, "gap_2000_end": g00}
    c = b["h10"]
    o = s["octa_lags"][c["rule"]]
    d10 = o["0"]["pre_tax"] - o["1"]["pre_tax"]
    out["H10"] = {"pass": bool(d10 >= c["gap_min"]), "gap": d10, "delay0": o["0"]["pre_tax"], "delay1": o["1"]["pre_tax"]}
    cands = s["portfolio"]["MAIN"]["candidates"]
    sw = {n: bool(v["decision"]["swap"]) for n, v in cands.items()}
    out["H11"] = {"pass": bool(not any(sw.values())), "swap": sw, "p": {n: v["p_cagr"] for n, v in cands.items()}, "rule_gates_passed": {n: int(sum(v["decision"]["gates_detail"].values())) for n, v in cands.items()}}
    c = b["h12"]
    p12 = sc[c["scenario"]]["lump"][str(c["years"])]["p_aroon3_beats_tat"]
    out["H12"] = {"pass": bool(p12 < c["p_max"]), "p": p12}
    return out


def parity(s: dict) -> dict:
    """The legacy's numbers (meta.yaml legacy_parity) against this study's, cell by cell: the tolerance is in the meta; a cell outside it is a row of What changed."""
    cells: list = []
    P = LP
    mc = s["mc"]["scenarios"]
    for u, step in (("NDX", "kelly NDX"), ("SPX", "kelly SPX")):
        post, got = P["part_c"][u], s["kelly"][u]
        pcell(cells, step, "mu (excess)", post["mu_excess"], got["mu_excess"], "part_c_mu")
        pcell(cells, step, "sigma", post["sigma"], got["sigma"], "part_c_sigma")
        pcell(cells, step, "k*", post["k_star"], got["k_star"], "k_star")
        for k in ("1", "2", "3"):
            pcell(cells, step, f"g({k}x) formula", post["g_formula"][k], got["g_formula"][k], "growth")
            pcell(cells, step, f"g({k}x) realised", post["g_realized"][k], got["g_realized"][k], "growth")
    sm = ("X2_BH", "X3_BH", "TAT-NDX200", "R08", "MIX-50", "TAT-SMA200")
    for scn, ys in P["monte_carlo_lump"].items():
        for y, row in ys.items():
            got = mc[scn]["lump"][y]
            for st in sm:
                pcell(cells, f"mc {scn} {y}y", f"{st} P(above the 1x index)", row[st]["p"], got[st]["p_beat_x1"], "mc_p")
                pcell(cells, f"mc {scn} {y}y", f"{st} median ratio", 1.0, got[st]["ratio_median"] / row[st]["ratio_median"], "mc_ratio_rel", tol=TOL["mc_ratio_rel"])
                pcell(cells, f"mc {scn} {y}y", f"{st} P(below the capital)", row[st]["p_below"], got[st]["p_below_invested"], "mc_p_below")
                pcell(cells, f"mc {scn} {y}y", f"{st} median max drawdown", row[st]["mdd_median"], got[st]["mdd_median"], "mc_mdd")
            pcell(cells, f"mc {scn} {y}y", "P(R08 above TAT-NDX200)", row["p_r08_beats_tat"], got["p_r08_beats_tat"], "mc_p")
    for scn, row in P["monte_carlo_monthly_20"].items():
        got = mc[scn]["monthly"]["20"]
        for st, v in row.items():
            pcell(cells, f"mc monthly {scn} 20y", f"{st} P(above the 1x index)", v["p"], got[st]["p_beat_x1"], "mc_p")
            pcell(cells, f"mc monthly {scn} 20y", f"{st} P(below the invested)", v["p_below"], got[st]["p_below_invested"], "mc_p_below")
    hm = P["hmm"]
    info = s["mc"]["model"]["hmm"]
    pcell(cells, "hmm", "stationary share of the crash state", hm["pi"][0], info["pi"][0], "hmm", "the HMM is this study's own Baum-Welch, not hmmlearn")
    pcell(cells, "hmm", "stationary share of the crash state, doubled", hm["pi_crash2"][0], info["pi_crash2"][0], "hmm", "the HMM is this study's own Baum-Welch, not hmmlearn")
    for i in range(3):
        pcell(cells, "hmm", f"P(stay in state {i})", hm["trans_diag"][i], info["trans"][i][i], "hmm", "the HMM is this study's own Baum-Welch, not hmmlearn")
    pcell(cells, "model", "premium gap Nasdaq less S&P (points a year)", hm["premium_gap_pp"] / 100, s["mc"]["model"]["premium_gap_ndx_minus_spy"], "part_c_mu")
    for k, post in hm["letf_cost"].items():
        pcell(cells, "model", f"implied cost of the leveraged leg {k}", post, s["mc"]["model"]["letf_cost"][k], "part_c_mu")
    for u in ("NDX", "SPX"):
        for h, row in P["windows"][u].items():
            got = s["windows"][u]["lump"].get(h)
            if got is None:
                continue
            pcell(cells, f"windows {u} {h}y", "number of windows", row["windows"], got["windows"], "windows_p", tol=0.15 * row["windows"])
            for st in sm:
                pcell(cells, f"windows {u} {h}y", f"{st} share of windows above the 1x index", row[st], got[st]["p_beat_x1"], "windows_p")
        for st, v in P["windows_20_detail"][u].items():
            got = s["windows"][u]["lump"]["20"][st]
            pcell(cells, f"windows {u} 20y", f"{st} median ratio", 1.0, got["ratio_median"] / v["ratio_median"] if v["ratio_median"] else None, "mc_ratio_rel", tol=TOL["mc_ratio_rel"])
            pcell(cells, f"windows {u} 20y", f"{st} share below the capital", v["p_below"], got["p_below_invested"], "windows_p")
    tt = s["telltale"]
    for u in ("NDX", "SPX"):
        for st, post in P["telltale_final"][u].items():
            if st in ("X1_BH",):
                continue
            got = tt[u]["strategies"].get(st)
            if got is None:
                continue
            pcell(cells, f"telltale {u}", f"{st} final ratio to the 1x index (log ratio)", 0.0, float(np.log(got["end_since_warmup"] / post)), "telltale_rel", tol=float(np.log(1 + TOL["telltale_rel"])))
    ar = P["aroon_extension"]
    for h, row in ar["windows_ndx"].items():
        got = s["windows"]["NDX"]["lump"][str(h)]
        for st, v in row.items():
            key = {"SMA_X3": "TAT-NDX200", "ARO_X2": "AROON_X2", "ARO_X3": "AROON_X3"}[st]
            pcell(cells, f"aroon extension windows {h}y", f"{st} share of windows above QQQ", v, got[key]["p_beat_x1"], "windows_p")
    for scn, row in ar["mc_20_ndx"].items():
        got = mc[scn]["lump"]["20"]
        pcell(cells, f"aroon extension mc {scn} 20y", "AROON_X2 P(above QQQ)", row["ARO_X2"], got["AROON_X2"]["p_beat_x1"], "mc_p")
        pcell(cells, f"aroon extension mc {scn} 20y", "AROON_X3 P(above QQQ)", row["ARO_X3"], got["AROON_X3"]["p_beat_x1"], "mc_p")
        pcell(cells, f"aroon extension mc {scn} 20y", "P(AROON_X3 above TAT-NDX200)", row["p_aroon_beats_sma"], got["p_aroon3_beats_tat"], "mc_p")
    rot = P["rotation"]
    cal = s["calibration"]["rules"]
    for r, row in rot["calibration"].items():
        pcell(cells, "calibration (the post's convention)", f"{r} CAGR, legacy rebuild", row["legacy"][0], cal[r]["cagr"], "cagr")
        pcell(cells, "calibration (the post's convention)", f"{r} max drawdown, legacy rebuild", row["legacy"][1], cal[r]["max_drawdown"], "mdd")
        pcell(cells, "calibration (the post's convention)", f"{r} CAGR against the post's number", row["posted"][0], cal[r]["cagr"], "cagr")
        pcell(cells, "calibration (the post's convention)", f"{r} max drawdown against the post's number", row["posted"][1], cal[r]["max_drawdown"], "mdd")
    cut_rows = s["rules"]["STAND_CUT"]["rows"]
    for r, row in rot["standalone"].items():
        key = "BASE" if r == "OURS" else r
        got = cut_rows[key]
        pcell(cells, "rules alone, to the parity cut", f"{r} CAGR after tax", row["after_tax"], got["after_tax"]["cagr"], "cagr")
        pcell(cells, "rules alone, to the parity cut", f"{r} max drawdown after tax", row["after_tax_mdd"], got["after_tax"]["max_drawdown"], "mdd")
        pcell(cells, "rules alone, to the parity cut", f"{r} CAGR after tax, sale deferred", row["after_tax"], got["deferred"]["cagr"], "cagr")
        pcell(cells, "rules alone, to the parity cut", f"{r} CAGR before tax", row["gross_delay1"], got["pre_tax"]["cagr"], "cagr")
        pcell(cells, "rules alone, to the parity cut", f"{r} switches a year", row["trades_yr"], got["switches"], "cagr", tol=0.25 * row["trades_yr"])
    eras = {"era_1986_1999": s["rules"]["ERA_90s"]["rows"], "era_2000_2026": s["rules"]["ERA_00"]["rows"]}
    for r, row in rot["standalone"].items():
        key = "BASE" if r == "OURS" else r
        for era, rows in eras.items():
            pcell(cells, f"rules alone, {era}", f"{r} CAGR after tax", row[era], rows[key]["after_tax"]["cagr"], "cagr")
    d0 = s["octa_lags"]
    for r, row in rot["standalone"].items():
        if r in d0:
            pcell(cells, "rules alone, same close", f"{r} CAGR before tax at delay 0", row["gross_delay0"], d0[r]["0"]["pre_tax"], "cagr")
    cut_p = s["portfolio"]["CUT"]["rows"]
    for r, row in rot["portfolio"].items():
        key = "BASE" if r == "OURS" else r
        if key not in cut_p:
            continue
        pcell(cells, "portfolio, to the parity cut", f"{r} CAGR after tax", row["cagr"], cut_p[key]["cagr"], "cagr")
        pcell(cells, "portfolio, to the parity cut", f"{r} max drawdown", row["mdd"], cut_p[key]["max_drawdown"], "mdd")
    for r, v in rot["p_beats_ours"].items():
        if r in cut_p and "vs_base" in cut_p[r]:
            pcell(cells, "portfolio, to the parity cut", f"{r} P(beats the base)", v, cut_p[r]["vs_base"]["p"], "rot_p")
    within = [c for c in cells if c["within"] is not None]
    return {"cells": cells, "n": len(cells), "within": int(sum(c["within"] for c in within)), "outside": [c for c in within if not c["within"]]}


# ---- tables (read from the summary alone, so `--tables` rebuilds them with no run) -----------------------------------

def tb(rows: list[dict], cols: list[str]) -> str:
    return markdown_table(rows, cols)


def pc(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:.{d}f}%"


def pp(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:+.{d}f}"


def f2(x, d: int = 2) -> str | None:
    return None if x is None else f"{x:.{d}f}"


NUM = lambda x: f"{x:,.1f}"  # noqa: E731
SHOWN = ("X2_BH", "X3_BH", "SMA_X2", "TAT-NDX200", "R08", "MIX-50", "AROON_X2", "AROON_X3", "TAT-SMA200")


def t_data(s: dict) -> str:
    d = s["data"]
    rows = [{"item": "series end (simulated total returns)", "value": d["end"]}, {"item": "parity cut (the legacy's end for the rulers)", "value": d["parity_cut"]},
            {"item": "sessions of SPYSIM", "value": f"{d['sessions_spysim']:,}"},
            {"item": "first session of the legs", "value": ", ".join(f"{k} {v}" for k, v in d["legs_first"].items())},
            {"item": "share of sessions on since 1986 (SMA200 +-2% / stretched / Aroon(180) +-60 / base)", "value": " / ".join(pc(d["state_on_share"][k]) for k in ("sma", "ext", "aroon", "base"))}]
    return tb(rows, ["item", "value"])


def t_kelly(s: dict) -> str:
    rows = []
    for u, label in (("NDX", "Nasdaq-100, 1986 to 2026-09"), ("SPX", "S&P 500, 1928 to 2026-09")):
        k = s["kelly"][u]
        rows.append({"sample": label, "mu (excess)": pc(k["mu_excess"]), "sigma": pc(k["sigma"]), "k*": f2(k["k_star"]), "g(1x) / g(2x) / g(3x), formula": " / ".join(pc(k["g_formula"][i], 2) for i in "123"),
                     "g(1x) / g(2x) / g(3x), realised": " / ".join(pc(k["g_realized"][i], 2) for i in "123"), "cost of 2x / 3x": f"{pc(k['cost']['2'], 2)} / {pc(k['cost']['3'], 2)}", "sigma at which 3x meets 1x": pc(k["sigma_breakeven_3x_vs_1x"])})
    return tb(rows, ["sample", "mu (excess)", "sigma", "k*", "g(1x) / g(2x) / g(3x), formula", "g(1x) / g(2x) / g(3x), realised", "cost of 2x / 3x", "sigma at which 3x meets 1x"])


def t_kelly_mc(s: dict) -> str:
    g = s["kelly"]["NDX"]["mc_c5a_median_growth"]
    return tb([{"leg": f"{k}x", "median log growth a year in C5a (Student-t paths), 20 years": pc(v, 2)} for k, v in g.items()], ["leg", "median log growth a year in C5a (Student-t paths), 20 years"])


def t_windows(s: dict) -> str:
    out = []
    for u, label in (("NDX", "Nasdaq sample (1986 to 2026-09)"), ("SPX", "S&P sample (1928 to 2026-09)")):
        rows = []
        for h, v in s["windows"][u]["lump"].items():
            rows.append({"horizon": f"{h}y", "windows": v["windows"], "independent": v["independent"], **{n: pc(v[n]["p_beat_x1"], 0) for n in SHOWN}})
        out.append(f"**{label}**, share of windows that end above the 1x index, lump sum\n\n" + tb(rows, ["horizon", "windows", "independent", *SHOWN]))
    return "\n\n".join(out)


def t_windows_monthly(s: dict) -> str:
    rows = []
    for u in ("NDX", "SPX"):
        for h, v in s["windows"][u]["monthly"].items():
            rows.append({"sample": u, "horizon": f"{h}y", "windows": v["windows"], **{n: pc(v[n]["p_beat_x1"], 0) for n in SHOWN}})
    return tb(rows, ["sample", "horizon", "windows", *SHOWN])


def t_windows_20(s: dict) -> str:
    rows = []
    for u in ("NDX", "SPX"):
        v = s["windows"][u]["lump"]["20"]
        for n in SHOWN:
            rows.append({"sample": u, "strategy": n, "median ratio to the 1x index": f2(v[n]["ratio_median"]), "5th percentile": f2(v[n]["ratio_p05"]), "worst": f2(v[n]["ratio_min"]), "share below the capital": pc(v[n]["p_below_invested"]),
                         "median max drawdown": pc(v[n]["mdd_median"], 0), "worst entry": v[n].get("worst_entry")})
    return tb(rows, ["sample", "strategy", "median ratio to the 1x index", "5th percentile", "worst", "share below the capital", "median max drawdown", "worst entry"])


def t_telltale(s: dict) -> str:
    out = []
    for u, label in (("NDX", "Nasdaq-100 against QQQSIM"), ("SPX", "S&P 500 against SPYSIM")):
        rows = []
        for n, v in s["telltale"][u]["strategies"].items():
            t = v["telltale"]
            row = {"strategy": n, "final ratio since the warm-up": f2(v["end_since_warmup"]), "share of days ahead": pc(v["relative"]["pct_above"], 0), "worst relative drawdown": pc(v["relative"]["max_relative_drawdown"], 0),
                   **{f"P(ahead) {h}y": f2(t[h]["p_gt1"]) for h in ("10", "20", "30")}, "median excess a year, 20y": pp(t["20"]["excess_ann_p50"]), "10th pct excess a year, 20y": pp(t["20"]["excess_ann_p10"])}
            if u == "NDX":
                row["ratio since the 2000 peak"] = f2(v["from_2000_peak"]["end"])
            rows.append(row)
        cols = ["strategy", "final ratio since the warm-up", "share of days ahead", "worst relative drawdown", "P(ahead) 10y", "P(ahead) 20y", "P(ahead) 30y", "median excess a year, 20y", "10th pct excess a year, 20y"]
        out.append(f"**{label}**\n\n" + tb(rows, cols + (["ratio since the 2000 peak"] if u == "NDX" else [])))
    return "\n\n".join(out)


def t_mc_c1(s: dict) -> str:
    rows = []
    for y in ("10", "20", "30"):
        for n in SHOWN:
            v = s["mc"]["scenarios"]["C1"]["lump"][y][n]
            rows.append({"years": y, "strategy": n, "P(above the 1x index)": f2(v["p_beat_x1"]), "median ratio": f2(v["ratio_median"]), "5th percentile": f2(v["ratio_p05"]), "P(below the capital)": f2(v["p_below_invested"]), "median max drawdown": pc(v["mdd_median"], 0),
                         "P(drawdown worse than -80%)": f2(v["p_mdd_80"]), "median wealth": NUM(v["wealth_median"])})
    return tb(rows, ["years", "strategy", "P(above the 1x index)", "median ratio", "5th percentile", "P(below the capital)", "median max drawdown", "P(drawdown worse than -80%)", "median wealth"])


def t_mc_scen(s: dict) -> str:
    sc = s["mc"]["scenarios"]
    rows = [{"scenario": k, **{n: f2(v["lump"]["20"][n]["p_beat_x1"]) for n in SHOWN}} for k, v in sc.items()]
    med = [{"scenario": k, **{n: f2(v["lump"]["20"][n]["ratio_median"]) for n in SHOWN}} for k, v in sc.items()]
    return "**P(ends above the 1x index), 20 years**\n\n" + tb(rows, ["scenario", *SHOWN]) + "\n\n**Median ratio to the 1x index, 20 years**\n\n" + tb(med, ["scenario", *SHOWN])


def t_mc_below(s: dict) -> str:
    rows = [{"scenario": k, **{n: f2(v["lump"]["20"][n]["p_below_invested"]) for n in SHOWN}} for k, v in s["mc"]["scenarios"].items()]
    return tb(rows, ["scenario", *SHOWN])


def t_mc_monthly(s: dict) -> str:
    rows = []
    for k, v in s["mc"]["scenarios"].items():
        if "monthly" in v:
            for n in SHOWN:
                m = v["monthly"]["20"][n]
                rows.append({"scenario": k, "strategy": n, "P(above the 1x index)": f2(m["p_beat_x1"]), "P(below the invested)": f2(m["p_below_invested"]), "median ratio": f2(m["ratio_median"])})
    return tb(rows, ["scenario", "strategy", "P(above the 1x index)", "P(below the invested)", "median ratio"])


def t_mc_model(s: dict) -> str:
    m = s["mc"]["model"]
    rows = [{"item": "premium gap, Nasdaq less S&P (a year)", "value": pc(m["premium_gap_ndx_minus_spy"], 2)}, {"item": "implied cost of the 2x / 3x leg (a year)", "value": f"{pc(m['letf_cost']['2'], 2)} / {pc(m['letf_cost']['3'], 2)}"},
            {"item": "HMM: stay probability of each state", "value": ", ".join(f"{m['hmm']['trans'][i][i]:.3f}" for i in range(3))}, {"item": "HMM: stationary share of each state", "value": ", ".join(f"{x:.3f}" for x in m["hmm"]["pi"])},
            {"item": "HMM: stationary share with the crash entry doubled", "value": ", ".join(f"{x:.3f}" for x in m["hmm"]["pi_crash2"])}]
    return tb(rows, ["item", "value"])


def t_criterion(s: dict) -> str:
    rows = []
    for n, v in s["mc"]["criterion"].items():
        rows.append({"strategy": n, "P above 1x in C1": f2(v["p_beat"]["C1"]), "P in C3": f2(v["p_beat"]["C3"]), "P in C4a": f2(v["p_beat"]["C4a"]), "P below the capital in C1": f2(v["p_below_c1"]), "median ratio above 1 in all 10": "yes" if v["checks"]["median_all"] else "no",
                     "checks passed": f"{sum(v['checks'].values())} of 5", "persistent winner": "yes" if v["winner"] else "no"})
    return tb(rows, ["strategy", "P above 1x in C1", "P in C3", "P in C4a", "P below the capital in C1", "median ratio above 1 in all 10", "checks passed", "persistent winner"])


COLS_R = ["rule", "CAGR after tax", "max DD", "Sharpe", "CAGR before tax", "switches/yr", "$10k after tax", "gap to base (pts)", "P(beats base)"]


def _rules_rows(block: dict, names=None) -> list[dict]:
    rows = []
    for n in names or block["rows"]:
        r = block["rows"][n]
        v = r.get("vs_base")
        rows.append({"rule": n, "CAGR after tax": pc(r["after_tax"]["cagr"]), "max DD": pc(r["after_tax"]["max_drawdown"], 0), "Sharpe": f2(r["after_tax"]["sharpe_post"]), "CAGR before tax": pc(r["pre_tax"]["cagr"]), "switches/yr": f"{r['switches']:.1f}",
                     "$10k after tax": f"{r['growth_10k']:,.0f}", "gap to base (pts)": pp(v["gap"]) if v else None, "P(beats base)": f2(v["p"]) if v else None})
    return rows


def t_rules(s: dict) -> str:
    return tb(_rules_rows(s["rules"]["STAND"]), COLS_R)


def t_rules_eras(s: dict) -> str:
    rows = []
    for n in s["rules"]["STAND"]["rows"]:
        a, b = s["rules"]["ERA_90s"]["rows"][n], s["rules"]["ERA_00"]["rows"][n]
        rows.append({"rule": n, "1986 to 1999, after tax": pc(a["after_tax"]["cagr"]), "gap to base (pts)": pp(a["after_tax"]["cagr"] - s["rules"]["ERA_90s"]["rows"]["BASE"]["after_tax"]["cagr"]), "2000 to the end, after tax": pc(b["after_tax"]["cagr"]),
                     "gap to base (pts) ": pp(b["after_tax"]["cagr"] - s["rules"]["ERA_00"]["rows"]["BASE"]["after_tax"]["cagr"]), "all eras, before tax: 1986-99 / 2000-26": f"{pc(s['rules']['STAND']['rows'][n]['eras_pre_tax']['1986-99'])} / {pc(s['rules']['STAND']['rows'][n]['eras_pre_tax']['2000-26'])}"})
    return tb(rows, ["rule", "1986 to 1999, after tax", "gap to base (pts)", "2000 to the end, after tax", "gap to base (pts) ", "all eras, before tax: 1986-99 / 2000-26"])


def t_rules_robust(s: dict) -> str:
    rows = []
    for n in s["rules"]["STAND"]["rows"]:
        if n in CONTROLS:
            continue
        row = {"rule": n}
        for tag, label in (("STAND", "base"), ("STAND_D1", "one session later"), ("STAND_COST_2X", "2x cost"), ("STAND_COST_3X", "3x cost")):
            r = s["rules"][tag]["rows"][n]
            row[label] = pc(r["after_tax"]["cagr"])
        rows.append(row)
    return tb(rows, ["rule", "base", "one session later", "2x cost", "3x cost"])


def t_octa(s: dict) -> str:
    rows = [{"rule": r, "delay": d, "CAGR before tax": pc(v["pre_tax"]), "CAGR after tax": pc(v["after_tax"]), "max DD after tax": pc(v["max_drawdown"], 0)} for r, b in s["octa_lags"].items() for d, v in b.items()]
    return tb(rows, ["rule", "delay", "CAGR before tax", "CAGR after tax", "max DD after tax"])


def t_calibration(s: dict) -> str:
    rows = [{"rule": r, "CAGR": pc(v["cagr"]), "posted CAGR": pc(LP["rotation"]["calibration"][r]["posted"][0]) if r in LP["rotation"]["calibration"] else None, "max DD": pc(v["max_drawdown"]),
             "posted max DD": pc(LP["rotation"]["calibration"][r]["posted"][1]) if r in LP["rotation"]["calibration"] else None} for r, v in s["calibration"]["rules"].items()]
    return tb(rows, ["rule", "CAGR", "posted CAGR", "max DD", "posted max DD"])


def t_portfolio(s: dict) -> str:
    rows = []
    for n, r in s["portfolio"]["MAIN"]["rows"].items():
        v = r.get("vs_base")
        rows.append({"slice rule": n, "CAGR after tax": pc(r["cagr"]), "max DD": pc(r["max_drawdown"]), "Sharpe": f2(r["sharpe_post"]), "gap to base (pts)": pp(v["gap"], 2) if v else None, "P(beats base)": f2(v["p"]) if v else None,
                     "max DD vs base (pts)": pp(r.get("delta_mdd")) if v else None, "$10k after tax": f"{r['growth_10k']:,.0f}"})
    return tb(rows, ["slice rule", "CAGR after tax", "max DD", "Sharpe", "gap to base (pts)", "P(beats base)", "max DD vs base (pts)", "$10k after tax"])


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
                     **{f"DSR p at n={n}": f"{p:.3f}" for n, p in g["dsr_p_at_n"].items()}, "DSR p at the family n": f"{g['detail']['dsr_p_family']:.3f}"})
    return tb(rows, ["candidate", *GATE_KEYS, "PBO", "walk-forward", *[f"DSR p at n={n}" for n in VALIDATION["dsr_also_at_n"]], "DSR p at the family n"])


def t_entries(s: dict) -> str:
    rows = []
    for d, b in s["portfolio"]["entry_dates"].items():
        for n, r in b.items():
            rows.append({"entry": d, "slice rule": n, "CAGR after tax": pc(r["cagr"]), "gap to base (pts)": pp(r["gap"], 2), "P(beats base)": f2(r["p"]), "max DD vs base (pts)": pp(r["delta_mdd"])})
    return tb(rows, ["entry", "slice rule", "CAGR after tax", "gap to base (pts)", "P(beats base)", "max DD vs base (pts)"])


def t_trials(s: dict) -> str:
    t = s["trials"]
    rows = [{"block": "8 horizon strategies, lump sum and monthly flow", "configs": t["horizon"]}, {"block": "6 rotation rules (the base slice is the control)", "configs": t["rotation"]}, {"block": "counted here", "configs": t["counted"]},
            {"block": "registered in meta.yaml and TRIALS.csv", "configs": t["registered"]}, {"block": "family n used by the deflated Sharpe", "configs": f"{s['family']['n']:,}"}]
    return tb(rows, ["block", "configs"])


def t_parity(s: dict) -> str:
    allc: dict = {}
    for c in s["parity"]["cells"]:
        allc.setdefault(c["step"], []).append(c)
    rows = [{"step": k, "cells": len(v), "within tolerance": sum(bool(x["within"]) for x in v if x["within"] is not None), "outside": sum(x["within"] is False for x in v)} for k, v in allc.items()]
    return tb(rows, ["step", "cells", "within tolerance", "outside"])


def t_parity_outside(s: dict) -> str:
    """A cell on a ratio basis is stored against the legacy's value (the median ratio as 1 and the rebuilt ratio to it, the final ratio of the telltale as 0 and the log of that ratio): it prints as "x the legacy"."""
    rows = []
    for c in s["parity"]["outside"]:
        if "ratio" in c["cell"] and c["post"] in (0.0, 1.0):
            factor = float(np.exp(c["rebuilt"])) if c["post"] == 0.0 else c["rebuilt"]        # the telltale cells hold the log of the ratio to the legacy's value
            rows.append({"step": c["step"], "cell": c["cell"].replace(" (log ratio)", ""), "legacy": "-", "rebuilt": f"x{factor:.2f} the legacy", "diff": "-"})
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


def t_hyp(s: dict) -> str:
    bar = {"H1": "C1, TQQQ held, 20y: P in [0.40, 0.60], P(below capital) >= 0.15, P(drawdown worse than -80%) >= 0.90", "H2": "TQQQ held in C1: |P(10y) - P(30y)| <= 0.05", "H3": "none of the 8 strategies passes the persistence criterion",
           "H4": "C1, 20y: P(R08 above TAT-NDX200) < 0.90", "H5": "k* in [1.5, 3.0] and g(3x) < g(1x) on the Nasdaq sample", "H6": "TAT-NDX200, 20y: P(C2a) < P(C1) < P(C2b)", "H7": "C4a, TQQQ held, 20y: P <= 0.35",
           "H8": "20y telltale: P(TQQQ held) <= 0.40 and P(TAT-NDX200) >= 0.90", "H9": "1986-99: each of 5 Nasdaq rules >= +10 pts over the base; 2000 on: none above +2.5 pts", "H10": "OCTA_K6_TQQQ before tax: delay 0 less delay 1 >= 5 pts",
           "H11": "no candidate passes the frozen swap rule in P", "H12": "C1, 20y: P(AROON_X3 above TAT-NDX200) < 0.90"}
    key = {"H1": lambda h: f"P {h['p']:.2f}, below capital {h['p_below']:.2f}, drawdown < -80% {h['p_mdd_80']:.2f}", "H2": lambda h: f"10y {h['p10']:.2f}, 30y {h['p30']:.2f} (gap {h['gap']:.2f})",
           "H3": lambda h: f"winners: {', '.join(h['winners']) or 'none'}; checks passed " + ", ".join(f"{k} {v}/5" for k, v in h["checks_passed"].items()), "H4": lambda h: f"P {h['p']:.2f}",
           "H5": lambda h: f"k* {h['k_star']:.2f}; g(1x) {pc(h['g_realized']['1'], 2)}, g(3x) {pc(h['g_realized']['3'], 2)}", "H6": lambda h: f"C2a {h['p']['C2a']:.2f}, C1 {h['p']['C1']:.2f}, C2b {h['p']['C2b']:.2f}",
           "H7": lambda h: f"P {h['p']:.2f}", "H8": lambda h: f"TQQQ held {h['x3_p_gt1']:.2f}, TAT-NDX200 {h['tat_p_gt1']:.2f}",
           "H9": lambda h: "1986-99: " + ", ".join(f"{k} {pp(v)}" for k, v in h["gap_1986_1999"].items()) + "; 2000 on: " + ", ".join(f"{k} {pp(v)}" for k, v in h["gap_2000_end"].items()),
           "H10": lambda h: f"delay 0 {pc(h['delay0'])}, delay 1 {pc(h['delay1'])}: {pp(h['gap'])} pts", "H11": lambda h: ", ".join(f"{k} P {h['p'][k]:.2f}" for k in h["p"]), "H12": lambda h: f"P {h['p']:.2f}"}
    rows = [{"hypothesis": k, "bar": bar[k], "result": key[k](v), "verdict": "holds" if v["pass"] else "does not hold"} for k, v in s["hypotheses"].items()]
    return tb(rows, ["hypothesis", "bar", "result", "verdict"])


TABLES = (t_data, t_kelly, t_kelly_mc, t_windows, t_windows_monthly, t_windows_20, t_telltale, t_mc_c1, t_mc_scen, t_mc_below, t_mc_monthly, t_mc_model, t_criterion, t_rules, t_rules_eras, t_rules_robust, t_octa, t_calibration, t_portfolio,
          t_decision, t_gates, t_entries, t_trials, t_parity, t_parity_outside, t_cited, t_identities, t_hyp)


def write_tables(summary: dict) -> None:
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")


# ---- figures ---------------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def fig06(s: dict) -> None:
    """The rotation rules against the base by era, read from summary.json."""
    from oq_tools.report import charts

    r90, r00, rs = s["rules"]["ERA_90s"]["rows"], s["rules"]["ERA_00"]["rows"], s["rules"]["STAND"]["rows"]
    er = pd.DataFrame({lab: {n: rr[n]["after_tax"]["cagr"] for n in (*C.ROTATION, "BASE")} for lab, rr in (("1986 to 1999", r90), ("2000 to the end", r00), ("whole period", rs))}) * 100
    _save(charts.bar(er, title="The slice alone, after tax: CAGR by era", subtitle="BASE is the SMA200 +-2% on SPYSIM into UPRO or IEF; the five Nasdaq rules are far ahead in the 1990s and from 2000 between 6.5 points behind and 1.1 ahead", y_title="CAGR (% a year)", value_format="{:.1f}"), "fig06-rules-by-era.png")


def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    sc = s["mc"]["scenarios"]
    names = ("X2_BH", "X3_BH", "TAT-NDX200", "R08", "AROON_X3", "MIX-50")
    # fig01: P(above QQQ) of each strategy by scenario and horizon, the printed number being the second channel
    cols = {"C1 10y": ("C1", "10"), "C1 20y": ("C1", "20"), "C1 30y": ("C1", "30"), "C2a 20y": ("C2a", "20"), "C2b 20y": ("C2b", "20"), "C4a 20y": ("C4a", "20")}
    z = pd.DataFrame({k: {n: sc[a]["lump"][y][n]["p_beat_x1"] for n in names} for k, (a, y) in cols.items()})
    _save(charts.heatmap(z, title="Monte Carlo: probability of ending above QQQ", subtitle="Each cell prints P; 10,000 paths of the Nasdaq sample, lump sum, after the 15% tax with the final liquidation", text=z.map(lambda v: f"{v:.2f}")), "fig01-p-above-qqq.png")
    # fig02: quantiles of the ratio to QQQ at 20 years (C1)
    q = sc["C1"]["quantiles"]["20"]
    qs = pd.DataFrame({n: dict(zip(("5th", "25th", "median", "75th", "95th"), v)) for n, v in q.items() if n in names}).T
    _save(charts.bar(qs[["5th", "median", "95th"]], title="Final wealth relative to QQQ after 20 years (C1): 5th, median and 95th percentile", subtitle="Ratio of the liquidated wealth to QQQ held; 1 is level with QQQ", y_title="ratio to QQQ", value_format="{:.2f}"), "fig02-ratio-quantiles.png")
    # fig03: the thesis, drawdown against the final ratio (a sample of 300 paths)
    th = extra["mc"]["thesis"].sample(min(300, len(extra["mc"]["thesis"])), random_state=0)
    pts = pd.concat([pd.DataFrame({"mdd": th["x3_mdd"], "ratio": th["x3_ratio"], "who": "TQQQ held", "lab": ""}), pd.DataFrame({"mdd": th["tat_mdd"], "ratio": th["tat_ratio"], "who": "TAT-NDX200", "lab": ""})])
    fig = charts.scatter(pts, x="mdd", y="ratio", label="lab", color="who", title="C1, 20 years: maximum drawdown against the ratio to QQQ (300 paths)", subtitle="Above the line 1 the path ends ahead of QQQ; right of -80% the drawdown is milder", x_title="maximum drawdown", y_title="ratio to QQQ (log)")
    fig.update_yaxes(type="log")
    fig.add_hline(y=1, line_dash="dot")
    fig.add_vline(x=-0.8, line_dash="dash")
    _save(fig, "fig03-drawdown-vs-ratio.png")
    # fig04: share of historical windows above the 1x index by horizon
    hz = ("3", "5", "10", "15", "20", "30")
    wd = pd.DataFrame({n: {f"{h}y": s["windows"]["NDX"]["lump"][h][n]["p_beat_x1"] for h in hz} for n in ("X2_BH", "X3_BH", "TAT-NDX200", "R08", "AROON_X3")})
    _save(charts.bar(wd, title="Nasdaq history: share of windows that end above QQQ", subtitle="Entry every 21 sessions after a 252-session warm-up, 1986 to 2026-09; windows overlap, 30y is 117 of them", y_title="share of windows", value_format="{:.0%}"), "fig04-history-windows.png")
    # fig05: relative wealth against QQQ since 1987
    cu, bench = extra["tt"]["curves"], extra["tt"]["bench"]["NDX"]
    rel = pd.DataFrame({lab: relative_equity(cu[("NDX", n)], bench) for lab, n in (("TQQQ held", "X3_BH"), ("TAT-NDX200", "TAT-NDX200"), ("R08", "R08"), ("AROON_X3", "AROON_X3"))}).loc["1987":]
    rel["QQQ held"] = 1.0
    _save(charts.line(rel, title="Leveraged Nasdaq strategies relative to QQQ held, 1987 to 2026", benchmark="QQQ held", dashes=True, log=True, y_title="ratio to QQQ (log, 1 = QQQ)", x_title="date", subtitle="Before tax, " + SUB.split(",")[0] + "; above 1 is ahead of the Nasdaq"), "fig05-relative-qqq.png")
    # fig06: the rotation rules against the base by era
    fig06(s)
    # fig07: the decision in P
    cand = s["portfolio"]["MAIN"]["candidates"]
    dd = pd.DataFrame({"candidate": list(cand), "gap": [v["gap"] * 100 for v in cand.values()], "mdd": [v["mdd_gap"] * 100 for v in cand.values()], "P": [f"{c} P={v['p_cagr']:.2f}" for c, v in cand.items()],
                       "who": ["swap" if v["decision"]["swap"] else "stays on the base" for v in cand.values()]})
    fig = charts.scatter(dd, x="mdd", y="gap", label="P", color="who", title="Eight candidates in the portfolio: gain over the base against the drawdown gap", subtitle="Swap needs P >= 0.95, four gates and a drawdown no more than 2 points deeper (the line at -2)",
                         x_title="max drawdown less the base's (points; negative = deeper)", y_title="CAGR gap to the base (points a year)")
    fig.add_vline(x=-2, line_dash="dash")
    fig.add_hline(y=0, line_dash="dot")
    lo, hi = dd["mdd"].min(), dd["mdd"].max()
    fig.update_xaxes(range=[lo - 2.5, hi + 2.5])                  # room for the labels at both edges
    _save(fig, "fig07-decision.png")


def csvs(s: dict) -> None:
    rows = [{"scenario": k, "years": y, "strategy": n, **{c: v for c, v in st.items() if not isinstance(v, (dict, list))}} for k, e in s["mc"]["scenarios"].items() for y, d in e["lump"].items() for n, st in d.items() if isinstance(st, dict)]
    pd.DataFrame(rows).to_csv(RESULTS / "mc.csv", index=False, float_format="%.8g")
    rows = [{"sample": u, "flow": f, "years": y, "strategy": n, **{c: v for c, v in st.items() if not isinstance(v, (dict, list))}} for u, b in s["windows"].items() for f in ("lump", "monthly") for y, d in b[f].items() for n, st in d.items() if isinstance(st, dict)]
    pd.DataFrame(rows).to_csv(RESULTS / "windows.csv", index=False, float_format="%.8g")
    rows = [{"universe": u, "strategy": n, **{f"p_gt1_{h}": t["p_gt1"] for h, t in v["telltale"].items()}, **{f"median_{h}": t["median"] for h, t in v["telltale"].items()}, "end_since_warmup": v["end_since_warmup"]} for u, b in s["telltale"].items() for n, v in b["strategies"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "telltale.csv", index=False, float_format="%.8g")
    rows = [{"window": tag, "rule": n, "cagr_after_tax": r["after_tax"]["cagr"], "max_drawdown": r["after_tax"]["max_drawdown"], "cagr_pre_tax": r["pre_tax"]["cagr"], "switches": r["switches"], "gap_to_base": (r.get("vs_base") or {}).get("gap"), "p": (r.get("vs_base") or {}).get("p")}
            for tag, b in s["rules"].items() for n, r in b["rows"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "rules.csv", index=False, float_format="%.8g")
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
