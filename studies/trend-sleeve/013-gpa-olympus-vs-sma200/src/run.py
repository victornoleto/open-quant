"""Study trend-sleeve/013: u/hillionman's GPA, RSI/volatility and Olympus against the published SMA200 slice, and the draft post that compared them.

`uv run python studies/trend-sleeve/013-gpa-olympus-vs-sma200/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, windows, costs, the 152 configurations and the family come
from meta.yaml, committed before the first run. The ruler (return-stacking/004's simulator with trend-sleeve/003's final liquidation), the final portfolio's fund frame, the swap rule and the
integrity targets are loaded from studies return-stacking/004, portfolio/000 and trend-sleeve/001 to /007 (never copied, never edited). The `Ruler` and `Rulers` below are the few lines of study
trend-sleeve/012's classes of the same name (that study rewrote them from trend-sleeve/007), here with the book columns of the GPA and the tactical book. The path-dependent rules run as the
price-only pre-pass of `rules.py`. Nothing here writes to the database. Run it inside `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0`.
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules as R  # noqa: E402
import world as W  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core import sim  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402
from oq_tools.validation.spa import reality_check  # noqa: E402

META, STUDY = R.meta(), R.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
E = W.earlier()
C22 = E.load_022()
C21, C20, C19, C18, C17, C15 = E.load_021(), E.load_020(), E.load_019(), E.load_018(), E.load_017(), E.load_015()
R13, R15 = E.load_run_013(), E.load_run_015()
BARS, VALIDATION, SEED, WIN = META["bars"], META["validation"], META["seed"], META["windows"]
COST, TAX = META["costs"]["base_bps"] / 10_000, META["tax"]["rate"]
STRESS = META["costs"]["stress"]
RULE = META["decision_rule"]["thresholds"]
TEST = META["tests"]
TOL = META["integrity"]["FINAL_base_is_015"]["tolerance"]
FAMILY_N = trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])
BASE_F = dict(R15.BASE_F)
P40_F = {"RSST": 0.40, "GDE": 0.40}
SLICE_W = 0.20
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
MAIN_FROM, LONG_FROM, E2_FROM = str(WIN["MAIN"]["from"]), str(WIN["LONG"]["from"]), str(WIN["E2"]["from"])
DRAFT_TO = str(WIN["DRAFT"]["to"])
ERAS = {k: (v[0], v[1]) for k, v in WIN["ERAS"].items()}
CELLS = R.cells()
CANDIDATES = [r.name for r in R.family()] + ["H3_ROTV", "H4_ROTVR"]        # the 16 of the ruler P
PATH_RULES = {r.name for r in [*R.family(), *R.rsi_grid(), *R.v2_grid(), *R.variants()]}
SLICE_RULES = [*CANDIDATES, "RSI5_NOSQQQ", "RSI5_FULLDIP"]


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def head(eq: pd.Series, cash: pd.Series) -> dict:
    return R13.head(eq, cash)


def ts(x) -> pd.Timestamp | None:
    return None if x is None else pd.Timestamp(str(x))


def gap_stats(a: pd.Series, b: pd.Series) -> dict:
    """The average yearly gain of `a` over `b` (monthly log difference) and P(a ends ahead) of the paired stationary bootstrap (the sessions are aligned first)."""
    idx = a.index.intersection(b.index)
    d = C18.log_diff_monthly(a.loc[idx], b.loc[idx])
    return {"gap": C18.delta_annual(d), "p": C18.p_beats(d, paths=TEST["bootstrap"]["paths"], block=TEST["bootstrap"]["mean_block_months"], seed=SEED), "months": int(len(d))}


def legacy_head(eq: pd.Series) -> dict:
    """The legacy's metrics of a NAV: CAGR on calendar days (365.25) and the maximum drawdown."""
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    return {"cagr": float((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1), "mdd": float((eq / eq.cummax() - 1).min()), "first": str(eq.index[0].date()), "last": str(eq.index[-1].date())}


def sharpe_monthly(eq: pd.Series, cash: pd.Series) -> float:
    """The legacy's monthly Sharpe: the month-end returns in excess of CASHX's, annualised on 12."""
    m = eq.resample("ME").last()
    c = cash.reindex(eq.index).ffill().resample("ME").last()
    x = (m.pct_change() - c.pct_change()).dropna()
    return float(x.mean() / x.std() * np.sqrt(12))


# ---- the rulers ----------------------------------------------------------------------------------------------------

def curve(weights: pd.DataFrame, funds: pd.DataFrame, cost: float, *, tax: float, schedule=None):
    """Study trend-sleeve/003's `curve` (return-stacking/004's simulator, the monthly rebalance, the final liquidation) with one option: `schedule`, the sessions on which the simulator trades even
    with an unchanged target (the month ends by default; for the books of this study, the month ends and the sessions on which the rule traded)."""
    c13 = C19.load_013()
    cols = [c for c in weights.columns if (weights[c] != 0).any()]
    px = funds[cols]
    sched = c13.load_003().period_ends(px.index, "M") if schedule is None else schedule
    res = sim.simulate(weights[cols], px, px, exec="close", cost=cost, min_change=0.0, schedule=sched, tax_rate=tax, initial=c13.INITIAL)
    net = res.net if tax else res.gross
    return C19.Curves(res.gross.equity, net.equity, float(net.liquidation_after_tax), net.taxes)


class Ruler:
    """One ruler: a frame of leg levels (rebased to 1) and a cache of curves through study return-stacking/004's simulator with study trend-sleeve/003's final liquidation."""

    def __init__(self, tag: str, f: pd.DataFrame, pre: pd.DataFrame):
        f = f.drop(columns="CASH") if "TBILL" in f and "CASH" in f else f.rename(columns={"CASH": "TBILL"})
        self.tag, self.f, self.idx, self.cash = tag, f, f.index, f["TBILL"]
        self.pre = pre.rename(columns={"CASH": "TBILL"}).reindex(f.index)
        self._c: dict = {}

    def curves(self, name: str, w: pd.DataFrame, *, cost: float = COST, tax: float = TAX, schedule=None):
        key = (name, cost, tax)
        if key not in self._c:
            w = w.rename(columns={"CASH": "TBILL"}).T.groupby(level=0).sum().T
            bad = [c for c in w.columns if c in self.pre and bool(((w[c] != 0) & self.pre[c].fillna(True)).any())]
            if bad:
                raise ValueError(f"{self.tag}: the rule holds {bad} before the leg's series starts: check the legs' dates in meta.yaml datasets.history")
            self._c[key] = curve(w, self.f, cost, tax=tax, schedule=schedule)
        return self._c[key]


class Rulers:
    """The slice-alone (S) and final-portfolio (P) rulers of every window, built once; `long` is the final portfolio's long simulation of 1988."""

    def __init__(self, w: W.World, funds: pd.DataFrame, long: pd.DataFrame):
        self.w, self.funds, self.long = w, funds, long
        cal = w.cal
        self.cal, self.stale = cal, {}
        lv, pre = {}, {}
        for name, s in {**w.legs_frame(), "CASH": w.cash}.items():
            s = s.dropna()
            x = s.reindex(s.index.union(cal)).ffill().reindex(cal)
            if (cal[-1] - s.index[-1]).days > 30:
                raise ValueError(f"the leg {name} ends on {s.index[-1].date()}, more than 30 days before the study's end {cal[-1].date()}: check the series dates")
            if s.index[-1] < cal[-1]:
                self.stale[name] = str(s.index[-1].date())
            pre[name] = x.isna()
            lv[name] = x.bfill()
        self.levels, self.pre = pd.DataFrame(lv), pd.DataFrame(pre)
        self._s: dict = {}
        self._p: dict = {}

    def s(self, start: str, end: str | None = None) -> Ruler:
        key = (start, end)
        if key not in self._s:
            lv = self.levels.loc[pd.Timestamp(start):None if end is None else pd.Timestamp(end)]
            self._s[key] = Ruler(f"S|{start}|{end}", lv / lv.iloc[0], self.pre)
        return self._s[key]

    def p(self, start: str, end: str | None = None, long: bool = False) -> Ruler:
        key = (start, end, long)
        if key not in self._p:
            base = self.long if long else self.funds
            g = base[["SPY", "TBILL", "RSST", "JPFP", "GDE", "UPRO", "IEF"]].loc[pd.Timestamp(start):None if end is None else pd.Timestamp(end)]
            f = g / g.iloc[0]
            for leg in self.levels:
                if leg in f or leg == "CASH":
                    continue
                x = self.levels[leg].reindex(f.index)
                if x.isna().any():
                    raise ValueError(f"the leg {leg} has gaps on the sessions of study portfolio/000's funds ({int(x.isna().sum())} sessions from {start}): check the series dates")
                f[leg] = x / x.iloc[0]
            self._p[key] = Ruler(f"P|{start}|{end}|{long}", f, self.pre)
        return self._p[key]


class Lab:
    """The world, the rulers and the caches of every rule's target on every ruler."""

    def __init__(self):
        self.w = W.World()
        px = self.w.px
        S13, *_ = R13.build(px, store.read("factor", "MOM") / 100)
        funds, _ = R15.extended(S13.funds, px, R15.META["costs"]["er"]["JPFP"])
        long = R15.long_funds(px, "1987-12-31", None, 1.0)
        self.rl = Rulers(self.w, funds, long)
        self.sma = R.sma_state(self.w.spy)
        self._t: dict = {}
        self._sch: dict = {}

    # ---- the slice's weights on a ruler ----
    def target(self, Rr: Ruler, name: str, delay: int = 1) -> pd.DataFrame:
        """The weights a rule's slice holds on the sessions of `Rr`, at lag 0 (the pre-pass already carries the delay; the decided rules are lagged here)."""
        key = (Rr.tag, name, delay)
        if key not in self._t:
            if name in PATH_RULES:
                res = R.path_target(R.by_name(name), Rr.f, self.w.qqq, delay=delay)
                self._t[key], self._sch[key] = res["target"], res["schedule"]
            else:
                decided, off = self.decided(name, Rr.idx)
                self._t[key] = C21.held_weights(decided, Rr.idx, off, delay)
        return self._t[key]

    def decided(self, name: str, idx: pd.DatetimeIndex):
        if name == "BASE":
            return R.base_weights(self.sma, idx), "IEF"
        if name in ("H3_ROTV", "H2_P45V"):
            return R.decided_hybrid("H3_ROTV", self.sma, self.w.qqq, idx), "IEF"
        if name == "H4_ROTVR":
            return R.decided_hybrid("H4_ROTVR", self.sma, self.w.qqq, idx), "IEF"
        raise KeyError(f"no rule named {name!r}")

    def s_curves(self, Rr: Ruler, name: str, *, delay: int = 1, cost: float = COST, tax: float = TAX):
        w = self.target(Rr, name, delay)
        return Rr.curves(f"{name}|{delay}", w, cost=cost, tax=tax, schedule=self._sch.get((Rr.tag, name, delay)))

    def p_curves(self, Rr: Ruler, name: str, *, delay: int = 1, cost: float = COST, base: dict | None = None):
        b = BASE_F if base is None else base
        w = self.target(Rr, name, delay)
        return Rr.curves(f"{name}|{delay}|{sorted(b.items())}", C20.compose(w, b, SLICE_W), cost=cost, schedule=self._sch.get((Rr.tag, name, delay)))


# ---- the gates ---------------------------------------------------------------------------------------------------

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


def decision_row(row: dict, gates: dict | None) -> dict:
    clauses = {"p_cagr": row["vs_base"]["p"] >= RULE["p_cagr_min"], "drawdown": row["delta_mdd"] >= -RULE["mdd_worse_max"]}
    if gates is None:
        return {"swap": False, "clauses": {k: bool(v) for k, v in clauses.items()}, "failed": [k for k, v in clauses.items() if not v], "gates_computed": False}
    d = C21.decide({"p_cagr": row["vs_base"]["p"], "gates": {k: gates["passes"][k] for k in RULE["gates"]}, "mdd_gap": row["delta_mdd"]}, RULE)
    return {**d, "gates_computed": True}


# ---- replication: the author's own convention against the number the author published ---------------------------------

def tac_sim(lab: Lab, rule: R.Rule, start: str, end: str | None, fill: str, cost: float, *, rsr: Ruler | None = None) -> pd.Series:
    """The tactical book in the author's convention through `core.sim`: the target of the state, a 10-point band (`rebalance="threshold"`), no tax. fill: "open" (decided at the close of
    t, traded at the open of t+1), "close" (traded at the close of t+1) or "same" (at the close of t)."""
    Rr = rsr or lab.rl.s(start, end)
    closes = Rr.f[R.TAC]
    st = R.tac_state(rule, lab.w.qqq)
    tgt = lambda s: pd.DataFrame(R.TARGET[s.reindex(closes.index).fillna(0).astype(int).to_numpy()], closes.index, R.TAC)   # noqa: E731
    if fill == "close":
        st = st.shift(1).fillna(0)
    opens = lab.w.opens(closes, R.TAC) if fill == "open" else closes
    run = sim.simulate(tgt(st), opens, closes, exec="next_open" if fill == "open" else "close", cost=cost, rebalance="threshold", threshold=0.10, min_change=0.0, initial=1.0)
    return run.gross.equity


def author_nav(lab: Lab, rule_name: str, start: str, end: str | None, fill: str, cost_bps: float) -> pd.Series:
    rule, cost = R.by_name(rule_name), cost_bps / 10_000
    Rr = lab.rl.s(start, end)
    if rule.kind == "tac":
        return tac_sim(lab, rule, start, end, fill, cost, rsr=Rr)
    return lab.s_curves(Rr, rule_name, delay=1, cost=cost, tax=0.0).gross


def replication_block(lab: Lab) -> dict:
    spec = META["author_claims"]
    tol, cells = spec["tolerance"], []
    for c in spec["cells"]:
        a, b = c["window"]
        nav = author_nav(lab, c["rule"], a, b, c["fill"], c["cost_bps"])
        got = legacy_head(nav)
        pub = c["published"]
        if "cagr_minus_gpa_og" in pub:
            og = legacy_head(author_nav(lab, "GPA_OG", a, b, "close", 0))
            got = {**got, "cagr_minus_gpa_og": got["cagr"] - og["cagr"], "gpa_og_cagr": og["cagr"]}
            d_cagr, d_mdd = got["cagr_minus_gpa_og"] - pub["cagr_minus_gpa_og"], None
        else:
            d_cagr = got["cagr"] - pub["cagr"]
            d_mdd = got["mdd"] - pub["mdd"] if "mdd" in pub else None
        cells.append({**{k: c[k] for k in ("id", "rule", "window", "fill", "cost_bps", "published", "legacy_ql", "source")}, "rebuilt": got, "cagr_diff": d_cagr, "mdd_diff": d_mdd,
                      "reproduces": bool(abs(d_cagr) <= tol["cagr"] and (d_mdd is None or abs(d_mdd) <= tol["mdd"]))})
    n_ok = sum(c["reproduces"] for c in cells)
    return {"cells": cells, "n": len(cells), "n_reproduce": int(n_ok), "share": n_ok / len(cells), "panel_note": spec["panel_note"]}


# ---- the draft's cells: the draft's convention, its windows, its numbers -----------------------------------------------

def draft_after(c) -> pd.Series:
    """The draft's after-tax curve: the net curve less the tax due on the last year's realised gain (the unrealised gain is not liquidated)."""
    out = c.net.copy()
    pending = c.realized
    out.iloc[-1] -= float(pending.loc[pending["pending"].astype(bool), "tax"].sum())
    return out


def cut(eq: pd.Series, a, b=None) -> pd.Series:
    """The slice of a curve that starts at the last close before `a` (the first day's return counts)."""
    prev = eq.loc[:pd.Timestamp(str(a)) - pd.Timedelta(days=1)]
    s = eq.loc[str(a):None if b is None else str(b)]
    return pd.concat([prev.iloc[-1:], s]) if len(prev) else s


def draft_paths(lab: Lab, start: str) -> dict:
    """After-tax and pre-tax curves of the draft's holdings from `start` to the draft's end."""
    rl = lab.rl
    S = rl.s(start, DRAFT_TO)
    long = start == LONG_FROM
    P = rl.p(start, DRAFT_TO, long=long)
    cur = {"OLYMPUS": lab.s_curves(S, "OLYMPUS"), "GPA_OG": lab.s_curves(S, "GPA_OG"), "ROT100": lab.s_curves(S, "BASE"),
           "FINAL": lab.p_curves(P, "BASE"), "P40": lab.p_curves(P, "BASE", base=P40_F)}
    out = {k: {"after": draft_after(c), "pre": c.gross} for k, c in cur.items()}
    spy = S.f["SPY"]
    out["SPY"] = {"after": spy / spy.iloc[0], "pre": spy / spy.iloc[0]}
    out["_cash"] = S.cash
    return out


def draft_cell(name: str, got, want, tol: float, key: str) -> dict:
    return {"cell": name, "metric": key, "draft": want, "rebuilt": None if got is None else float(got), "tol": tol, "ok": bool(got is not None and abs(got - want) <= tol)}


def parity_block(lab: Lab) -> dict:
    claims, tol = META["post_claims"], META["post_claims"]["tolerance"]
    cells, store_ = [], {}
    paths = {y: draft_paths(lab, s) for y, s in claims["s1_full_period"]["windows"].items()}
    cash = paths["1988"]["_cash"]
    # s1: the three windows
    for k, byw in claims["s1_full_period"]["cells"].items():
        for y, want in byw.items():
            p = paths[y].get(k)
            if p is None:
                continue
            h = legacy_head(p["after"])
            got = {"after": h["cagr"], "pre": legacy_head(p["pre"])["cagr"], "mdd": h["mdd"], "sharpe": sharpe_monthly(p["after"], paths[y]["_cash"])}
            store_[f"{k}|{y}"] = got
            for m_, t in (("after", tol["cagr"]), ("pre", tol["cagr"]), ("mdd", tol["mdd"]), ("sharpe", tol["sharpe"])):
                if m_ in want and not (k == "SPY" and m_ == "pre"):
                    cells.append(draft_cell(f"s1 {k} {y}", got[m_], want[m_], t, m_))
    one = paths["1988"]
    # s2: decades, on the single path of 1988
    names = {"OLYMPUS": "OLYMPUS", "ROT100": "ROT100", "FINAL": "FINAL"}
    dec = {}
    for d, (a, b) in WIN["decades"].items():
        dec[d] = {k: legacy_head(cut(one[k]["after"], a, b)) for k in names}
        for k, want in claims["s2_decades"]["cells"].items():
            cells.append(draft_cell(f"s2 {k} {d}", dec[d][k]["cagr"], want[d]["cagr"], tol["cagr"], "cagr"))
            cells.append(draft_cell(f"s2 {k} {d}", dec[d][k]["mdd"], want[d]["mdd"], tol["mdd"], "mdd"))
        g = claims["s2_decades"]["gap_pp"][d]
        cells.append(draft_cell(f"s2 gap Olympus-FINAL {d}", 100 * (dec[d]["OLYMPUS"]["cagr"] - dec[d]["FINAL"]["cagr"]), g["olympus_minus_final"], 100 * tol["cagr"] * 2, "gap_pp"))
        cells.append(draft_cell(f"s2 gap Olympus-ROT100 {d}", 100 * (dec[d]["OLYMPUS"]["cagr"] - dec[d]["ROT100"]["cagr"]), g["olympus_minus_rot100"], 100 * tol["cagr"] * 2, "gap_pp"))
    # s3: trailing windows ending on the draft's end
    end = one["OLYMPUS"]["after"].index[-1]
    trail = {}
    for n, want in claims["s3_trailing"]["cells"].items():
        a = end - pd.DateOffset(years=int(n)) + pd.Timedelta(days=1)
        trail[n] = {k: legacy_head(cut(one[k]["after"], a)) for k in names}
        for k, w_ in want.items():
            cells.append(draft_cell(f"s3 {k} {n}y", trail[n][k]["cagr"], w_["cagr"], tol["cagr"], "cagr"))
            cells.append(draft_cell(f"s3 {k} {n}y", trail[n][k]["mdd"], w_["mdd"], tol["mdd"], "mdd"))
    # s4: rolling windows with a start at every month end
    me = pd.DataFrame({k: one[k]["after"].resample("ME").last() for k in names}).dropna().index
    roll, series = {}, {}
    for n, want in claims["s4_rolling"]["cells"].items():
        yrs = int(n)
        rows = []
        for i in range(len(me) - yrs * 12):
            a, b = me[i], me[i + yrs * 12]
            r = {"start": a}
            for k in names:
                s = one[k]["after"].loc[a:b]
                r[k + "_cagr"] = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
                r[k + "_mdd"] = float((s / s.cummax() - 1).min())
            rows.append(r)
        df = pd.DataFrame(rows).set_index("start")
        series[n] = df
        got = {"olympus_beats_final_cagr_pct": 100 * float((df.OLYMPUS_cagr > df.FINAL_cagr).mean()), "olympus_smaller_dd_vs_final_pct": 100 * float((df.OLYMPUS_mdd > df.FINAL_mdd).mean()),
               "olympus_beats_rot100_cagr_pct": 100 * float((df.OLYMPUS_cagr > df.ROT100_cagr).mean()), "olympus_smaller_dd_vs_rot100_pct": 100 * float((df.OLYMPUS_mdd > df.ROT100_mdd).mean()), "windows": int(len(df))}
        roll[n] = got
        for k, w_ in want.items():
            cells.append(draft_cell(f"s4 rolling {n}y", got[k], w_, tol["share_pp"], k))
    df5 = series["5"]
    d5 = (df5.OLYMPUS_cagr > df5.FINAL_cagr)
    by_start = {"1988-89": d5.loc["1988":"1989"], "1990s": d5.loc["1990":"1999"], "2000s": d5.loc["2000":"2009"], "2010s": d5.loc["2010":"2019"], "2020-21": d5.loc["2020":"2021"]}
    start5 = {k: 100 * float(v.mean()) if len(v) else None for k, v in by_start.items()}
    for k, w_ in claims["s4_rolling"]["start_date_5y_vs_final_pct"].items():
        if k != "line":
            cells.append(draft_cell(f"s4 5y windows by start {k}", start5[k], w_, tol["share_pp"], "pct"))
    # s5: calendar years
    ye = {k: pd.concat([one[k]["after"].iloc[:1], one[k]["after"].resample("YE").last()]).pct_change().dropna() for k in (*names, "SPY")}
    years = {str(i.year): {k: float(ye[k].loc[i]) for k in ye} for i in ye["FINAL"].index}
    beats_final, beats_rot = sum(v["OLYMPUS"] > v["FINAL"] for v in years.values()), sum(v["OLYMPUS"] > v["ROT100"] for v in years.values())
    cells.append(draft_cell("s5 Olympus beats FINAL (years)", beats_final, claims["s5_calendar"]["olympus_beats_final_years"], 3, "count"))
    cells.append(draft_cell("s5 Olympus beats ROT100 (years)", beats_rot, claims["s5_calendar"]["olympus_beats_rot100_years"], 3, "count"))
    for y, want in claims["s5_calendar"]["appendix_years"]["years"].items():
        for i, k in enumerate(("OLYMPUS", "ROT100", "FINAL", "SPY")):
            cells.append(draft_cell(f"s5 year {y} {k}", years[y][k], want[i], tol["calendar_year_pp"] / 100, "year_return"))
    # s8: my data (the draft's section 8)
    rep = {c["id"]: c for c in lab_rep(lab)["cells"]}
    for cid, want in claims["s8_my_data"]["cells"].items():
        for m_ in ("cagr", "mdd"):
            if m_ in want:
                cells.append(draft_cell(f"s8 {cid}", rep[cid]["rebuilt"][m_], want[m_], tol[m_], m_))
    return {"cells": cells, "paths_end": str(end.date()), "s1": store_, "decades": dec, "trailing": trail, "rolling": roll, "start5": start5,
            "calendar": {"years": years, "beats_final": int(beats_final), "beats_rot100": int(beats_rot), "n_years": len(years)},
            "n": len(cells), "n_ok": int(sum(c["ok"] for c in cells)), "share": float(sum(c["ok"] for c in cells) / len(cells)), "p45x": "not rebuilt: needs the RSSX model of return-stacking/001 (bitcoin series and calibrated spread)"}, one, series


_REP: dict = {}


def lab_rep(lab: Lab) -> dict:
    if "r" not in _REP:
        _REP["r"] = replication_block(lab)
    return _REP["r"]


# ---- the slice alone (ruler S) ----------------------------------------------------------------------------------

def s_row(lab: Lab, name: str, start: str, end: str | None = None, *, lag: int = 1) -> dict:
    """A rule and the base on the slice alone, after the 15% tax with the final liquidation and before it."""
    Rr = lab.rl.s(start, end)
    out = {"window": [str(Rr.idx[0].date()), str(Rr.idx[-1].date())], "sessions": int(len(Rr.idx))}
    cs = {}
    for n in dict.fromkeys([name, "BASE"]):
        c = lab.s_curves(Rr, n, delay=lag)
        cs[n] = c
        out[n] = {"after_tax": head(c.after_tax, Rr.cash), "pre_tax": head(c.gross, Rr.cash), "growth_10k": float(c.after_tax.iloc[-1])}
    out["vs_base"] = gap_stats(cs[name].after_tax, cs["BASE"].after_tax) if name != "BASE" else None
    out["cagr_gap"] = out[name]["after_tax"]["cagr"] - out["BASE"]["after_tax"]["cagr"]
    out["mdd_gap"] = out[name]["after_tax"]["max_drawdown"] - out["BASE"]["after_tax"]["max_drawdown"]
    return out


def slice_block(lab: Lab) -> dict:
    return {n: {"MAIN": s_row(lab, n, MAIN_FROM), "LONG": s_row(lab, n, LONG_FROM)} for n in SLICE_RULES}


# ---- the final portfolio (ruler P): decision (a) -------------------------------------------------------------------

def p_pair(lab: Lab, name: str, start: str, *, lag: int = 1, cost: float = COST):
    Rr = lab.rl.p(start)
    return Rr, lab.p_curves(Rr, name, delay=lag, cost=cost), lab.p_curves(Rr, "BASE", delay=lag, cost=cost)


def p_row(lab: Lab, name: str, start: str, *, lag: int = 1, cost: float = COST) -> dict:
    Rr, c, b = p_pair(lab, name, start, lag=lag, cost=cost)
    h, hb, hp = head(c.after_tax, Rr.cash), head(b.after_tax, Rr.cash), head(c.gross, Rr.cash)
    return {"window": [str(Rr.idx[0].date()), str(Rr.idx[-1].date())], "sessions": int(len(Rr.idx)), "cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "sharpe": h.get("sharpe_post", h.get("sharpe")),
            "cagr_pre": hp["cagr"], "mdd_pre": hp["max_drawdown"], "growth_10k": float(c.after_tax.iloc[-1]), "base_cagr": hb["cagr"], "base_mdd": hb["max_drawdown"], "base_growth_10k": float(b.after_tax.iloc[-1]),
            "vs_base": gap_stats(c.after_tax, b.after_tax), "vs_base_pre_tax": gap_stats(c.gross, b.gross), "delta_mdd": h["max_drawdown"] - hb["max_drawdown"],
            "eras": {k: {"rule": C21.era_cagr(c.after_tax, max(ts(a), Rr.idx[0]), z), "base": C21.era_cagr(b.after_tax, max(ts(a), Rr.idx[0]), z)} for k, (a, z) in ERAS.items()}}


def robust_row(rows: dict, name: str, row_fn) -> dict:
    """Costs 2x and 3x, D+0 and D+2, the entry dates and the eras: `row_fn(name, start, lag=, cost=)` gives a row with `vs_base`, `delta_mdd` and `eras`."""
    r = rows[name]
    rb: dict = {}
    for m in STRESS:
        rb[f"cost_{m}x"] = row_fn(name, MAIN_FROM, cost=COST * m)["vs_base"]["gap"]
    for lag, key in ((0, "d0"), (2, "d2")):
        row = row_fn(name, MAIN_FROM, lag=lag)
        rb[key] = {"gap": row["vs_base"]["gap"], "p": row["vs_base"]["p"], "delta_mdd": row["delta_mdd"], "cagr": row["cagr"]}
    rb["entries"] = {}
    for d in WIN["entry_dates"]:
        row = row_fn(name, str(d))
        rb["entries"][str(d)] = {"gap": row["vs_base"]["gap"], "p": row["vs_base"]["p"], "delta_mdd": row["delta_mdd"], "cagr": row["cagr"]}
    rb["eras"] = {k: (None if v["rule"] is None or v["base"] is None else v["rule"] - v["base"]) for k, v in r["eras"].items()}
    return rb


def portfolio_block(lab: Lab, t0: float) -> tuple[dict, float]:
    out = {"main": {n: p_row(lab, n, MAIN_FROM) for n in CANDIDATES}, "robust": {}}
    t0 = tick("portfolio, MAIN", t0)
    for n in CANDIDATES:
        out["robust"][n] = robust_row(out["main"], n, lambda nm, st, lag=1, cost=COST: p_row(lab, nm, st, lag=lag, cost=cost))
    t0 = tick("portfolio, robustness", t0)
    return out, t0


def p_matrices(lab: Lab) -> tuple[np.ndarray, list[str], np.ndarray]:
    """The daily pre-tax returns of the base and the 16 candidates in P on MAIN (the PBO's matrix) and the 16 daily differences to the base (the SPA's)."""
    cols = ["BASE", *CANDIDATES]
    Rr = lab.rl.p(MAIN_FROM)
    rets = {n: lab.p_curves(Rr, n).gross.pct_change().fillna(0.0) for n in cols}
    mat = np.column_stack([rets[n].to_numpy() for n in cols])
    D = np.column_stack([(rets[n] - rets["BASE"]).to_numpy() for n in CANDIDATES])
    return mat, cols, D


def decisions_block(lab: Lab, p: dict, mat: np.ndarray, t0: float) -> dict:
    """Clauses (i) and (iii) decide first; the seven gates are computed for the candidates that pass both and for the best gap."""
    rows = p["main"]
    best = max(CANDIDATES, key=lambda n: rows[n]["vs_base"]["gap"])
    passing = [n for n in CANDIDATES if rows[n]["vs_base"]["p"] >= RULE["p_cagr_min"] and rows[n]["delta_mdd"] >= -RULE["mdd_worse_max"]]
    cand = list(dict.fromkeys([*passing, best]))
    out = {"best_gap": best, "passing_i_and_iii": passing, "gates_for": cand, "rows": {}}
    for n in cand:
        Rr, c, b = p_pair(lab, n, MAIN_FROM)
        g = gates_of(C17.diff_equity(c.gross, b.gross), lambda m, n=n: C17.diff_equity(p_pair(lab, n, MAIN_FROM, cost=COST * m)[1].gross, p_pair(lab, n, MAIN_FROM, cost=COST * m)[2].gross), mat)
        out["rows"][n] = {"gates": g}
    for n in CANDIDATES:
        out["rows"].setdefault(n, {})["decision"] = decision_row(rows[n], out["rows"].get(n, {}).get("gates"))
    out["n_swap"] = int(sum(v["decision"]["swap"] for v in out["rows"].values()))
    tick("gates (a)", t0)
    return out


# ---- the whole portfolio (ruler W): decision (b) -----------------------------------------------------------------

class Pair:
    """Two after-tax and pre-tax curves on the sessions they share: the candidate (whole, on ruler S) and the base (the final portfolio on ruler P, or ROT100 on ruler S)."""

    def __init__(self, a_gross, a_after, b_gross, b_after, cash):
        idx = a_gross.index.intersection(b_gross.index)
        self.idx, self.cash = idx, cash.reindex(idx)
        self.a_gross, self.a_after, self.b_gross, self.b_after = (x.reindex(idx) for x in (a_gross, a_after, b_gross, b_after))


def w_pair(lab: Lab, name: str, base: str = "FINAL", start: str = MAIN_FROM, *, lag: int = 1, cost: float = COST) -> Pair:
    S, P = lab.rl.s(start), lab.rl.p(start)
    if name == "H1_MIX":
        o, f = lab.s_curves(S, "OLYMPUS", delay=lag, cost=cost), lab.p_curves(P, "BASE", delay=lag, cost=cost)
        mix = lambda x, y: 0.5 * x / x.iloc[0] + 0.5 * y.reindex(x.index) / y.reindex(x.index).iloc[0]   # noqa: E731
        ag, aa = mix(o.gross, f.gross), mix(o.after_tax, f.after_tax)
    else:
        c = lab.s_curves(S, name, delay=lag, cost=cost)
        ag, aa = c.gross, c.after_tax
    if base == "FINAL":
        b = lab.p_curves(P, "BASE", delay=lag, cost=cost)
    else:
        b = lab.s_curves(S, "BASE", delay=lag, cost=cost)
    return Pair(ag, aa, b.gross, b.after_tax, S.cash)


def w_row(lab: Lab, name: str, base: str = "FINAL", start: str = MAIN_FROM, *, lag: int = 1, cost: float = COST) -> dict:
    pr = w_pair(lab, name, base, start, lag=lag, cost=cost)
    h, hb, hp = head(pr.a_after, pr.cash), head(pr.b_after, pr.cash), head(pr.a_gross, pr.cash)
    return {"window": [str(pr.idx[0].date()), str(pr.idx[-1].date())], "cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "sharpe": h.get("sharpe_post", h.get("sharpe")), "cagr_pre": hp["cagr"],
            "base_cagr": hb["cagr"], "base_mdd": hb["max_drawdown"], "growth_10k": float(pr.a_after.iloc[-1]), "base_growth_10k": float(pr.b_after.iloc[-1]),
            "vs_base": gap_stats(pr.a_after, pr.b_after), "delta_mdd": h["max_drawdown"] - hb["max_drawdown"],
            "eras": {k: {"rule": C21.era_cagr(pr.a_after, max(ts(a), pr.idx[0]), z), "base": C21.era_cagr(pr.b_after, max(ts(a), pr.idx[0]), z)} for k, (a, z) in ERAS.items()}}


W_NAMES = ("OLYMPUS", "GPA_OG", "H1_MIX")


def whole_block(lab: Lab, best: str, t0: float) -> dict:
    out = {"vs_final": {n: w_row(lab, n, "FINAL") for n in W_NAMES}, "vs_rot100": {"OLYMPUS": w_row(lab, "OLYMPUS", "ROT100")}, "robust": {}, "rows": {}}
    cols = ["FINAL", *W_NAMES]
    rets = {"FINAL": w_pair(lab, "OLYMPUS", "FINAL").b_gross.pct_change().fillna(0.0)}
    for n in W_NAMES:
        rets[n] = w_pair(lab, n, "FINAL").a_gross.pct_change().fillna(0.0)
    idx = rets["FINAL"].index
    mat = np.column_stack([rets[c].reindex(idx).fillna(0.0).to_numpy() for c in cols])
    rot = w_pair(lab, "OLYMPUS", "ROT100").b_gross.pct_change().fillna(0.0).reindex(idx).fillna(0.0).to_numpy()
    mat_rot = np.column_stack([rot, mat[:, 1]])   # the PBO of Olympus against ROT100 is read on [ROT100, Olympus], not on the final portfolio's matrix
    for base, rows in (("FINAL", out["vs_final"]), ("ROT100", out["vs_rot100"])):
        for n, r in rows.items():
            def rerun(m, n=n, base=base):
                pr = w_pair(lab, n, base, cost=COST * m)
                return C17.diff_equity(pr.a_gross, pr.b_gross)
            pr = w_pair(lab, n, base)
            g = gates_of(C17.diff_equity(pr.a_gross, pr.b_gross), rerun, mat if base == "FINAL" else mat_rot)
            out["rows"][f"{n} vs {base}"] = {"gates": g, "decision": decision_row(r, g)}
    base_rows = {n: out["vs_final"][n] if n in out["vs_final"] else w_row(lab, n) for n in dict.fromkeys(["OLYMPUS", "GPA_OG", best])}
    for n in base_rows:
        out["robust"][n] = robust_row(base_rows, n, lambda nm, st, lag=1, cost=COST: w_row(lab, nm, "FINAL", st, lag=lag, cost=cost))
    out["n_swap"] = int(sum(v["decision"]["swap"] for v in out["rows"].values()))
    tick("whole portfolio", t0)
    return out


# ---- the V2 filter, the calendar, the RSI grid and the fills (the author's convention) ---------------------------------

def author_metrics(nav: pd.Series, cash: pd.Series) -> dict:
    h = legacy_head(nav)
    return {"cagr": h["cagr"], "mdd": h["mdd"], "sharpe": sharpe_monthly(nav, cash), "first": h["first"], "last": h["last"]}


def placebo_block(lab: Lab) -> dict:
    """GPA OG from 1988-01-04 with the real V2 durations placed at random: the NAV of the pre-pass (no cost, no tax), 1,000 draws in one batch."""
    Rr = lab.rl.s(LONG_FROM)
    rule = R.by_name("GPA_OG")
    real = R.path_target(rule, Rr.f, lab.w.qqq, delay=1)
    state = R.v2_state(lab.w.qqq, rule.vexit, rule.venter).reindex(Rr.idx).fillna(0).to_numpy()
    n = TEST["placebo"]["draws"]
    paths = R.placebo_paths(state, n, META["placebo_seed"])
    out = np.hstack([np.zeros((n, 1), np.int8), paths[:, :-1]])
    month, me = R.calendar(Rr.idx)
    cols = R.column_names(rule)
    px = np.column_stack([Rr.f[R.leg_of(c)].to_numpy(float) for c in cols])
    nav, _, _ = R.run_account(px, [(R.GPABook(np.asarray(rule.w, float), month, me, out, cap=rule.cap, phase=rule.phase), np.arange(7), 1.0)], month, me, n=n)
    yrs = (Rr.idx[-1] - Rr.idx[0]).days / 365.25
    cagr = (nav[-1] / nav[0]) ** (1 / yrs) - 1
    mdd = (nav / np.maximum.accumulate(nav, axis=0) - 1).min(axis=0)
    h = legacy_head(real["nav"])
    return {"real": {"cagr": h["cagr"], "mdd": h["mdd"]}, "n": int(n), "p_cagr": float((cagr >= h["cagr"]).mean()), "p_mdd": float((mdd >= h["mdd"]).mean()), "placebo_median": {"cagr": float(np.median(cagr)), "mdd": float(np.median(mdd))},
            "placebo_p05_p95_cagr": [float(np.quantile(cagr, 0.05)), float(np.quantile(cagr, 0.95))], "v2_days_out": int(state.sum()), "v2_runs": int(((np.diff(np.r_[0, state.astype(int)]) == 1)).sum()),
            "draws": {"cagr": cagr.tolist(), "mdd": mdd.tolist()}}


def phases_block(lab: Lab) -> dict:
    rows = {}
    for p in R.PHASES:
        nav = author_nav(lab, "GPA_OG" if p == 11 else f"GPA_OG@{p}", LONG_FROM, None, "close", 0)
        rows[str(p)] = author_metrics(nav, lab.w.cash)
    c = np.array([v["cagr"] for v in rows.values()])
    return {"phases": rows, "min": float(c.min()), "median": float(np.median(c)), "max": float(c.max()), "spread_pp": float(100 * (c.max() - c.min()))}


def v2_grid_block(lab: Lab) -> dict:
    rows = {}
    for r in R.v2_grid():
        nav = lab.s_curves(lab.rl.s(LONG_FROM), r.name, delay=1, cost=0.0, tax=0.0).gross
        rows[f"{r.vexit}/{r.venter}"] = author_metrics(nav, lab.w.cash)
    rows["no_V2 (HMEA)"] = author_metrics(author_nav(lab, "HMEA", LONG_FROM, None, "close", 0), lab.w.cash)
    return rows


def rsi_grid_block(lab: Lab) -> tuple[dict, pd.DataFrame]:
    """The 125 cells in two windows (the legacy's `replicate.rsi_grid`): 1988-01-04 to 1999-03-09 at the same close and 1999-03-10 to the end at the next open, 10 bps, no tax."""
    pre_end = str((pd.Timestamp(lab.w.open_from) - pd.Timedelta(days=1)).date())
    rows = []
    for r in R.rsi_grid():
        a = tac_sim(lab, r, lab.w.open_from, None, "open", 0.001)
        b = tac_sim(lab, r, LONG_FROM, pre_end, "same", 0.001)
        ma, mb = author_metrics(a, lab.w.cash), author_metrics(b, lab.w.cash)
        rows.append({"n": r.rsi_n, "lo": r.lo, "hi": r.hi, "post_cagr": ma["cagr"], "post_mdd": ma["mdd"], "post_sharpe": ma["sharpe"], "pre_cagr": mb["cagr"], "pre_mdd": mb["mdd"], "pre_sharpe": mb["sharpe"]})
    df = pd.DataFrame(rows)
    base = df[(df.n == 14) & (df.lo == 30.0) & (df.hi == 80.0)].iloc[0]
    rho = float(spearmanr(df.pre_sharpe, df.post_sharpe)[0])
    return {"rank_corr_sharpe_pre_post": rho, "n": int(len(df)), "windows": {"pre": [LONG_FROM, pre_end], "post": [lab.w.open_from, lab.w.end]},
            "post": {k: {"min": float(df[k].min()), "median": float(df[k].median()), "max": float(df[k].max())} for k in ("post_cagr", "post_mdd", "post_sharpe")},
            "pre": {k: {"min": float(df[k].min()), "median": float(df[k].median()), "max": float(df[k].max())} for k in ("pre_cagr", "pre_mdd", "pre_sharpe")},
            "base_14_30_80": {k: float(v) for k, v in base.items()}, "base_rank_post_sharpe": int((df.post_sharpe > base.post_sharpe).sum() + 1), "base_rank_pre_sharpe": int((df.pre_sharpe > base.pre_sharpe).sum() + 1)}, df


def fills_block(lab: Lab) -> dict:
    out = {}
    for f in ("same", "open", "close"):
        out[f] = author_metrics(tac_sim(lab, R.by_name("RSI5"), lab.w.open_from, None, f, 0.001), lab.w.cash)
    out["same_minus_next_close"] = out["same"]["cagr"] - out["close"]["cagr"]
    out["same_minus_open"] = out["same"]["cagr"] - out["open"]["cagr"]
    return out


# ---- the draft's gates (section 7) ---------------------------------------------------------------------------------------

def draft_gates(lab: Lab) -> dict:
    """The draft's six gates for Olympus against the final portfolio and the 100% rotation, on 2000-01-03 to 2026-09-30, after tax (the draft's convention), with the legacy's parameters:
    the monthly log difference, 5,000 stationary-bootstrap paths of mean block 12, CSCV in 16 blocks over the 14 family rules and the base, walk-forward in 8 blocks, the 99.9% interval,
    costs of 10 and 15 bps, the window of 2016-11-04 and the last 3 years from 2023-10-01."""
    from oq_tools.validation.pbo import pbo as cscv

    def monthly(eq):
        m = eq.resample("ME").last()
        return np.log(m).diff().dropna()

    def curve(name, start, cost, which):
        Rr = lab.rl.s(start, DRAFT_TO) if which == "S" else lab.rl.p(start, DRAFT_TO)
        c = lab.s_curves(Rr, name, cost=cost) if which == "S" else lab.p_curves(Rr, name, cost=cost)
        return draft_after(c)

    out = {}
    for base, (bname, bwhich) in {"FINAL": ("BASE", "P"), "ROT100": ("BASE", "S")}.items():
        d = (monthly(curve("OLYMPUS", "2000-01-03", COST, "S")) - monthly(curve(bname, "2000-01-03", COST, bwhich))).dropna()
        x = d.to_numpy()
        idx = _stationary(len(x), 12, 5000)
        boot = x[idx].mean(1) * 12
        blocks = np.array_split(np.arange(len(x)), 8)
        costs = {}
        for c_ in (0.001, 0.0015):
            dd = (monthly(curve("OLYMPUS", "2000-01-03", c_, "S")) - monthly(curve(bname, "2000-01-03", c_, bwhich))).dropna().to_numpy()
            costs[f"{int(c_ * 1e4)}bps"] = float(np.expm1(np.mean(dd) * 12) * 100)
        e2 = (monthly(curve("OLYMPUS", E2_FROM, COST, "S")) - monthly(curve(bname, E2_FROM, COST, bwhich))).dropna().to_numpy()
        fam = pd.DataFrame({r.name: monthly(curve(r.name, "2000-01-03", COST, "S")) for r in R.family()})
        fam[base] = monthly(curve(bname, "2000-01-03", COST, bwhich))
        fam = fam.dropna()
        g = {"avg_gap_pp": float(np.expm1(np.mean(x) * 12) * 100), "bootstrap_ahead_pct": float(100 * (x[idx].sum(1) > 0).mean()), "pbo": float(cscv(fam.to_numpy(), 16, stat="mean")["pbo"]),
             "dsr_p_n149": float(dsr(pd.Series(x), 149)["p_value"]), "walk_forward_positive_of_8": int(sum(x[b].sum() > 0 for b in blocks)), "ci999_low_pp": float(np.expm1(np.quantile(boot, 0.0005)) * 100),
             "cost_2x_pp": costs["10bps"], "cost_3x_pp": costs["15bps"], "e2_gap_pp": float(np.expm1(np.mean(e2) * 12) * 100), "last3_pct": float(np.expm1(d.loc["2023-10-01":].sum()) * 100)}
        g["pass"] = {"pbo": g["pbo"] < 0.5, "dsr": g["dsr_p_n149"] < 0.05, "walk_forward": g["walk_forward_positive_of_8"] >= 6, "ci999": g["ci999_low_pp"] > 0, "costs": g["cost_2x_pp"] > 0 and g["cost_3x_pp"] > 0,
                     "window": g["e2_gap_pp"] > 0 and g["last3_pct"] > 0}
        g["gates_passed"] = int(sum(g["pass"].values()))
        out["vs_final" if base == "FINAL" else "vs_rot100"] = g
    return out


def _stationary(n: int, mean_block: float, paths: int) -> np.ndarray:
    """`paths` stationary-bootstrap index rows over a history of `n` months (the legacy's `stats_lib.stationary_indices(n, block, reps, 0)`)."""
    from oq_tools.validation.bootstrap import stationary_indices
    rng = np.random.default_rng(0)
    return np.stack([stationary_indices(n, n, mean_block, rng) for _ in range(paths)])


# ---- the relative lens ------------------------------------------------------------------------------------------------

def relative_block(lab: Lab) -> dict:
    """`oq_tools.core.relative`: Olympus and the base on ruler P, after tax, against SPY held and against the final portfolio (the base in P): the relative equity and the telltale of 5 and 10 years."""
    from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
    Rr = lab.rl.p(MAIN_FROM)
    final = lab.p_curves(Rr, "BASE").after_tax
    out: dict = {"window": [str(Rr.idx[0].date()), str(Rr.idx[-1].date())], "horizons": [5, 10], "curves": {}}
    bench = {"SPY": Rr.f["SPY"], "FINAL": final}
    for n in ("BASE", "OLYMPUS", "GPA_OG"):
        eq = lab.p_curves(Rr, n).after_tax
        out["curves"][n] = {b: {"relative": relative_summary(relative_equity(eq, bm)), "telltale": {str(y): telltale(windows(eq, bm, y), y) for y in out["horizons"]}} for b, bm in bench.items() if not (n == "BASE" and b == "FINAL")}
    return out


# ---- integrity -------------------------------------------------------------------------------------------------------

def identities(lab: Lab) -> dict:
    spec, out = META["integrity"], {}
    S, P = lab.rl.s(MAIN_FROM), lab.rl.p(MAIN_FROM)
    h, h15 = head(lab.s_curves(S, "BASE").net, S.cash), head(lab.p_curves(P, "BASE").net, P.cash)
    for name, hh in (("S_base_is_017", h), ("FINAL_base_is_015", h15)):
        s = spec[name]
        row = {"tolerance": s["tolerance"]}
        for key, got in (("cagr_key", hh["cagr"]), ("mdd_key", hh["max_drawdown"])):
            if key in s:
                want = C15.cited(s["study"], s[key])
                row[key[:-4]] = {"this": got, "cited": want["value"], "source": want["source"], "abs_diff": abs(got - want["value"])}
        out[name] = row
    # the pre-pass is the simulator: core.sim with no cost and no tax on the sampled target reproduces the NAV of the pre-pass
    pp = {}
    for n in spec["prepass_is_sim"]["rules"]:
        res = R.path_target(R.by_name(n), S.f, lab.w.qqq)
        c = curve(res["target"], S.f, 0.0, tax=0.0, schedule=res["schedule"]).gross
        pp[n] = float((c / c.iloc[0] / res["nav"] - 1).abs().max())
    out["prepass_is_sim"] = {"tolerance": spec["prepass_is_sim"]["tolerance"], "max_rel_error": pp, "window": [str(S.idx[0].date()), str(S.idx[-1].date())]}
    sums = []
    for n in CANDIDATES:
        w_ = lab.target(S, n)
        sums.append(float((w_.sum(axis=1) - 1).abs().max()))
    out["weights_sum"] = {"max_abs_diff": max(sums), "tolerance": 1e-9, "rules": len(sums)}
    return out


def look_ahead_block(lab: Lab, n_cuts: int = 12) -> dict:
    """Cut every input at t and rebuild the targets of OLYMPUS, GPA_OG and RSI5: the rows before the last session of the cut must not move (the last session of a cut reads as a month end)."""
    rng = np.random.default_rng(SEED)
    S = lab.rl.s(MAIN_FROM)
    cal = S.idx[S.idx >= pd.Timestamp("2010-06-01")]
    cuts = [cal[i] for i in sorted(rng.choice(len(cal) - 1, n_cuts, replace=False))]
    names = ("OLYMPUS", "GPA_OG", "RSI5")
    changed = {n: 0 for n in names}
    for t in cuts:
        for n in names:
            part = R.path_target(R.by_name(n), S.f.loc[:t], lab.w.qqq.loc[:t])["target"]
            full = lab.target(S, n).loc[:t]
            changed[n] += int(float((part.iloc[:-1] - full.iloc[:-1]).abs().to_numpy().max()) > 1e-9)
    return {"cuts": n_cuts, "rules": list(names), "changed": changed, "total_changed": int(sum(changed.values())), "tolerance": 0}


# ---- hypotheses ------------------------------------------------------------------------------------------------------

def roll10_dd(s: dict) -> float:
    return s["parity"]["rolling"]["10"]["olympus_smaller_dd_vs_final_pct"]


def hypotheses(s: dict) -> dict:
    b, out = BARS, {}
    rep, par = s["replication"], s["parity"]
    out["H1"] = {"pass": bool(rep["share"] >= b["h1"]["cells_share_min"]), "share": rep["share"], "n": rep["n"], "n_reproduce": rep["n_reproduce"], "failed": [c["id"] for c in rep["cells"] if not c["reproduces"]]}
    out["H2"] = {"pass": bool(par["share"] >= b["h2"]["cells_share_min"]), "share": par["share"], "n": par["n"], "n_ok": par["n_ok"], "gates_exact": {k: v["gates_passed"] for k, v in s["draft_gates"].items()},
                 "gates_draft": {"vs_final": 2, "vs_rot100": 1}}
    out["H2"]["pass"] = bool(out["H2"]["pass"] and out["H2"]["gates_exact"] == out["H2"]["gates_draft"]) if b["h2"]["gates_exact"] else out["H2"]["pass"]
    dec = s["decision_a"]
    out["H3"] = {"pass": bool(dec["n_swap"] <= b["h3"]["swaps_max"]), "n_swap": dec["n_swap"], "swap": [n for n, v in dec["rows"].items() if v["decision"]["swap"]], "best_gap": dec["best_gap"],
                 "best_gap_value": s["portfolio"]["main"][dec["best_gap"]]["vs_base"]["gap"], "p_at_least_095": int(sum(1 for n in CANDIDATES if s["portfolio"]["main"][n]["vs_base"]["p"] >= RULE["p_cagr_min"]))}
    wb = s["whole"]
    swaps = {k: v["decision"]["swap"] for k, v in wb["rows"].items()}
    out["H4"] = {"pass": bool(not swaps["OLYMPUS vs FINAL"] and not swaps["OLYMPUS vs ROT100"]), "swap": swaps, "p_vs_final": wb["vs_final"]["OLYMPUS"]["vs_base"]["p"], "p_vs_rot100": wb["vs_rot100"]["OLYMPUS"]["vs_base"]["p"]}
    o = wb["vs_final"]["OLYMPUS"]
    out["H5"] = {"pass": bool(o["delta_mdd"] >= b["h5"]["mdd_gain_min"] and roll10_dd(s) >= 100 * b["h5"]["rolling10_share_min"]), "mdd_gain": o["delta_mdd"], "rolling10_smaller_dd_pct": roll10_dd(s)}
    era = {k: (None if v["rule"] is None or v["base"] is None else v["rule"] - v["base"]) for k, v in o["eras"].items()}      # Olympus minus the final portfolio, after tax, on the path of MAIN
    gap2000, gap2010 = era["2000-09"], era["2010-26"]
    out["H6"] = {"pass": bool(gap2000 >= b["h6"]["gap_2000s_min"] and gap2010 <= b["h6"]["gap_2010_end_max"]), "gap_2000s": gap2000, "gap_2010_end": gap2010}
    pl = s["placebo"]
    out["H7"] = {"pass": bool(pl["p_mdd"] < b["h7"]["p_mdd_max"] and pl["p_cagr"] >= b["h7"]["p_cagr_min"]), "p_mdd": pl["p_mdd"], "p_cagr": pl["p_cagr"]}
    out["H8"] = {"pass": bool(s["rsi_grid"]["rank_corr_sharpe_pre_post"] <= b["h8"]["rank_corr_max"]), "rank_corr": s["rsi_grid"]["rank_corr_sharpe_pre_post"], "n": s["rsi_grid"]["n"]}
    out["H9"] = {"pass": bool(s["fills"]["same_minus_next_close"] >= b["h9"]["same_close_minus_next_close_min"]), "same_minus_next_close": s["fills"]["same_minus_next_close"], "same": s["fills"]["same"]["cagr"], "next_close": s["fills"]["close"]["cagr"]}
    h10 = s["h10"]
    out["H10"] = {"pass": bool(h10["cagr_gap_1988_99"] <= b["h10"]["cagr_gap_max"] and h10["mdd_gap_1988_end"] < 0), "cagr_gap_1988_99": h10["cagr_gap_1988_99"], "mdd_gap_1988_end": h10["mdd_gap_1988_end"]}
    return out


# ---- the run ---------------------------------------------------------------------------------------------------

def run() -> tuple[dict, dict]:
    t0 = time.time()
    lab = Lab()
    s: dict = {"data": {"end": lab.w.end, "sessions": int(len(lab.w.cal)), "configurations": len(CELLS), "candidates": len(CANDIDATES), "stale_legs": lab.rl.stale, "open_from": lab.w.open_from}}
    s["identities"] = identities(lab)
    for k in ("S_base_is_017", "FINAL_base_is_015"):
        for key in ("cagr", "mdd"):
            v = s["identities"][k].get(key)
            if v and v["abs_diff"] > TOL:
                raise ValueError(f"integrity {k}.{key}: this {v['this']:.10f}, cited {v['cited']:.10f} ({v['source']}): stop and investigate before the run proceeds")
    if max(s["identities"]["prepass_is_sim"]["max_rel_error"].values()) > META["integrity"]["prepass_is_sim"]["tolerance"]:
        raise ValueError(f"integrity prepass_is_sim: {s['identities']['prepass_is_sim']}: the pre-pass is not the simulator, stop")
    t0 = tick("identities", t0)
    s["replication"] = lab_rep(lab)
    t0 = tick("replication", t0)
    s["parity"], one, series = parity_block(lab)
    s["draft_gates"] = draft_gates(lab)
    t0 = tick("parity and draft gates", t0)
    s["slice"] = slice_block(lab)
    t0 = tick("slice", t0)
    s["portfolio"], t0 = portfolio_block(lab, t0)
    mat, cols, D = p_matrices(lab)
    s["spa"] = reality_check(D, resamples=TEST["spa"]["paths"], block_mean=TEST["spa"]["mean_block_days"], seed=SEED)
    s["pbo_columns"] = cols
    s["decision_a"] = decisions_block(lab, s["portfolio"], mat, t0)
    t0 = tick("decision (a)", t0)
    s["whole"] = whole_block(lab, s["decision_a"]["best_gap"], t0)
    t0 = tick("decision (b)", t0)
    s["placebo"] = placebo_block(lab)
    t0 = tick("placebo", t0)
    s["phases"] = phases_block(lab)
    s["v2_grid"] = v2_grid_block(lab)
    s["rsi_grid"], grid = rsi_grid_block(lab)
    s["fills"] = fills_block(lab)
    t0 = tick("phases, V2 grid, RSI grid and fills", t0)
    h10 = {"main": s_row(lab, "H3_ROTV", LONG_FROM, "1999-12-31")}
    full = s_row(lab, "H3_ROTV", LONG_FROM)
    h10["cagr_gap_1988_99"] = h10["main"]["cagr_gap"]
    h10["mdd_gap_1988_end"] = full["mdd_gap"]
    h10["h3_rotv_mdd_1988_end"] = full["H3_ROTV"]["after_tax"]["max_drawdown"]
    h10["base_mdd_1988_end"] = full["BASE"]["after_tax"]["max_drawdown"]
    s["h10"] = h10
    s["relative"] = relative_block(lab)
    s["no_look_ahead"] = look_ahead_block(lab)
    s["identities"]["no_look_ahead"] = s["no_look_ahead"]
    t0 = tick("relative, look-ahead", t0)
    s["legacy"] = META["legacy_numbers"]
    s["family"] = {"n": int(FAMILY_N), "also_at": VALIDATION["dsr_also_at_n"], "registered": META["n_trials"], "counted": len(CELLS)}
    s = R13._plain(s)
    s["hypotheses"] = R13._plain(hypotheses(s))
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    tick("summary", t0)
    return s, {"lab": lab, "one": one, "grid": grid, "series": series}


# ---- tables -------------------------------------------------------------------------------------------------------

def tb(rows: list[dict], cols: list[str]) -> str:
    return markdown_table(rows, cols)


def pc(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:.{d}f}%"


def pp(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:+.{d}f}"


def f2(x, d: int = 2) -> str | None:
    return None if x is None else f"{x:.{d}f}"


def t_replication(s: dict) -> str:
    rows = [{"cell": c["id"], "rule": c["rule"], "window": f"{c['rebuilt']['first']} to {c['rebuilt']['last']}", "fill": c["fill"], "cost (bps)": c["cost_bps"],
             "author CAGR": pc(c["published"].get("cagr", c["published"].get("cagr_minus_gpa_og")), 2), "rebuilt CAGR": pc(c["rebuilt"].get("cagr_minus_gpa_og", c["rebuilt"]["cagr"]), 2), "diff (pts)": pp(c["cagr_diff"], 2),
             "author max DD": pc(c["published"].get("mdd"), 1), "rebuilt max DD": pc(c["rebuilt"]["mdd"], 1), "diff DD (pts)": pp(c["mdd_diff"], 1),
             "legacy CAGR / max DD": f"{pc(c['legacy_ql'].get('cagr', c['legacy_ql'].get('cagr_minus_gpa_og')), 2)} / {pc(c['legacy_ql'].get('mdd'), 1)}", "reproduces": "yes" if c["reproduces"] else "no"} for c in s["replication"]["cells"]]
    return tb(rows, ["cell", "rule", "window", "fill", "cost (bps)", "author CAGR", "rebuilt CAGR", "diff (pts)", "author max DD", "rebuilt max DD", "diff DD (pts)", "legacy CAGR / max DD", "reproduces"])


def t_full(s: dict) -> str:
    rows = []
    for k in ("OLYMPUS", "ROT100", "FINAL", "P40", "GPA_OG", "SPY"):
        row = {"holding": k}
        for y in ("1988", "2000", "2016"):
            v, d = s["parity"]["s1"].get(f"{k}|{y}"), META["post_claims"]["s1_full_period"]["cells"][k].get(y)
            row[y] = "n/a" if v is None else f"{pc(v['after'])} ({pc(v['pre'])}) / {pc(v['mdd'], 0)} / {f2(v['sharpe'])}  [draft {pc(d['after'])} / {pc(d['mdd'], 0)} / {f2(d['sharpe'])}]"
        rows.append(row)
    return tb(rows, ["holding", "1988", "2000", "2016"])


def t_decades(s: dict) -> str:
    rows = []
    for d, v in s["parity"]["decades"].items():
        rows.append({"period": d, **{k: f"{pc(v[k]['cagr'])} / {pc(v[k]['mdd'], 0)}" for k in ("OLYMPUS", "ROT100", "FINAL")}, "Olympus - final (pts)": pp(v["OLYMPUS"]["cagr"] - v["FINAL"]["cagr"]), "Olympus - ROT100 (pts)": pp(v["OLYMPUS"]["cagr"] - v["ROT100"]["cagr"])})
    return tb(rows, ["period", "OLYMPUS", "ROT100", "FINAL", "Olympus - final (pts)", "Olympus - ROT100 (pts)"])


def t_trailing(s: dict) -> str:
    return tb([{"last": f"{n} years", **{k: f"{pc(v[k]['cagr'])} / {pc(v[k]['mdd'], 0)}" for k in ("OLYMPUS", "ROT100", "FINAL")}} for n, v in s["parity"]["trailing"].items()], ["last", "OLYMPUS", "ROT100", "FINAL"])


def t_rolling(s: dict) -> str:
    return tb([{"window": f"{n} years", "windows": v["windows"], "beats final (CAGR)": f"{v['olympus_beats_final_cagr_pct']:.0f}%", "smaller DD than final": f"{v['olympus_smaller_dd_vs_final_pct']:.0f}%", "beats ROT100 (CAGR)": f"{v['olympus_beats_rot100_cagr_pct']:.0f}%",
                "smaller DD than ROT100": f"{v['olympus_smaller_dd_vs_rot100_pct']:.0f}%"} for n, v in s["parity"]["rolling"].items()], ["window", "windows", "beats final (CAGR)", "smaller DD than final", "beats ROT100 (CAGR)", "smaller DD than ROT100"])


def t_portfolio(s: dict) -> str:
    rows = []
    for n in CANDIDATES:
        r, d = s["portfolio"]["main"][n], s["decision_a"]["rows"][n]["decision"]
        rows.append({"rule": n, "CAGR after tax": pc(r["cagr"]), "base CAGR": pc(r["base_cagr"]), "gap (pts)": pp(r["vs_base"]["gap"], 2), "P(beats)": f2(r["vs_base"]["p"]), "max DD": pc(r["max_drawdown"], 1), "DD vs base (pts)": pp(r["delta_mdd"], 1),
                     "fails": ", ".join(d["failed"]) or "none", "swap": "yes" if d["swap"] else "no"})
    return tb(rows, ["rule", "CAGR after tax", "base CAGR", "gap (pts)", "P(beats)", "max DD", "DD vs base (pts)", "fails", "swap"])


def t_gates(s: dict) -> str:
    rows = []
    for tag, rows_ in (("P", s["decision_a"]["rows"]), ("W", s["whole"]["rows"])):
        for n, v in rows_.items():
            if "gates" not in v:
                continue
            g = v["gates"]
            rows.append({"ruler": tag, "candidate": n, **{k: ("pass" if g["passes"][k] else "fail") for k in ("pbo", "walk_forward", "bootstrap", "cost_stress")}, "DSR p (family n)": f2(g["detail"]["dsr_p_family"], 3),
                         "PBO": f2(g["detail"]["pbo"]), "walk-forward": f"{g['detail']['walk_forward'][0]} of {g['detail']['walk_forward'][1]}", "swap": "yes" if v["decision"]["swap"] else "no", "fails": ", ".join(v["decision"]["failed"]) or "none"})
    return tb(rows, ["ruler", "candidate", "pbo", "walk_forward", "bootstrap", "cost_stress", "DSR p (family n)", "PBO", "walk-forward", "swap", "fails"])


def t_whole(s: dict) -> str:
    rows = []
    for base, blk in (("final portfolio", s["whole"]["vs_final"]), ("ROT100", s["whole"]["vs_rot100"])):
        for n, r in blk.items():
            rows.append({"candidate": n, "against": base, "CAGR after tax": pc(r["cagr"]), "base CAGR": pc(r["base_cagr"]), "gap (pts)": pp(r["vs_base"]["gap"], 2), "P(beats)": f2(r["vs_base"]["p"]), "max DD": pc(r["max_drawdown"], 1),
                         "base max DD": pc(r["base_mdd"], 1), "DD vs base (pts)": pp(r["delta_mdd"], 1), "CAGR difference 2000-09 (pts)": pp(r["eras"]["2000-09"]["rule"] - r["eras"]["2000-09"]["base"], 1), "CAGR difference 2010-26 (pts)": pp(r["eras"]["2010-26"]["rule"] - r["eras"]["2010-26"]["base"], 1)})
    return tb(rows, ["candidate", "against", "CAGR after tax", "base CAGR", "gap (pts)", "P(beats)", "max DD", "base max DD", "DD vs base (pts)", "CAGR difference 2000-09 (pts)", "CAGR difference 2010-26 (pts)"])


def t_robust(s: dict) -> str:
    rows = []
    for tag, blk in (("P", s["portfolio"]["robust"]), ("W", s["whole"]["robust"])):
        for n, r in blk.items():
            if tag == "P" and n not in ("OLYMPUS", "GPA_OG", "H3_ROTV", "H4_ROTVR", "RSI5", s["decision_a"]["best_gap"]):
                continue
            rows.append({"ruler": tag, "rule": n, "gap 2x cost (pts)": pp(r["cost_2x"], 2), "gap 3x cost (pts)": pp(r["cost_3x"], 2), "gap D+0 (pts)": pp(r["d0"]["gap"], 2), "gap D+2 (pts)": pp(r["d2"]["gap"], 2),
                         "CAGR difference 2000-09 (pts)": pp(r["eras"].get("2000-09"), 1), "CAGR difference 2010-26 (pts)": pp(r["eras"].get("2010-26"), 1), **{f"gap from {d} (pts)": pp(v["gap"], 2) for d, v in r["entries"].items()}})
    return tb(rows, ["ruler", "rule", "gap 2x cost (pts)", "gap 3x cost (pts)", "gap D+0 (pts)", "gap D+2 (pts)", "CAGR difference 2000-09 (pts)", "CAGR difference 2010-26 (pts)", *[f"gap from {d} (pts)" for d in WIN["entry_dates"]]])


def t_slice(s: dict) -> str:
    rows = []
    for n in SLICE_RULES:
        for k in ("MAIN", "LONG"):
            r = s["slice"][n][k]
            rows.append({"rule": n, "window": f"{r['window'][0]} to {r['window'][1]}", "CAGR after tax": pc(r[n]["after_tax"]["cagr"]), "max DD": pc(r[n]["after_tax"]["max_drawdown"], 0), "base CAGR": pc(r["BASE"]["after_tax"]["cagr"]),
                         "base max DD": pc(r["BASE"]["after_tax"]["max_drawdown"], 0), "CAGR difference (pts)": pp(r["cagr_gap"], 2), "P(beats)": f2(r["vs_base"]["p"])})
    return tb(rows, ["rule", "window", "CAGR after tax", "max DD", "base CAGR", "base max DD", "CAGR difference (pts)", "P(beats)"])


def t_misc(s: dict) -> str:
    pl, ph, g, fl = s["placebo"], s["phases"], s["rsi_grid"], s["fills"]
    rows = [{"item": "V2 placebo: real CAGR / max DD", "value": f"{pc(pl['real']['cagr'], 2)} / {pc(pl['real']['mdd'], 1)}"}, {"item": "V2 placebo: median draw", "value": f"{pc(pl['placebo_median']['cagr'], 2)} / {pc(pl['placebo_median']['mdd'], 1)}"},
            {"item": "V2 placebo: p(CAGR), p(max DD)", "value": f"{pl['p_cagr']:.3f}, {pl['p_mdd']:.3f} ({pl['n']} draws, {pl['v2_runs']} runs out)"},
            {"item": "calendar phases: min / median / max CAGR", "value": f"{pc(ph['min'], 2)} / {pc(ph['median'], 2)} / {pc(ph['max'], 2)} ({ph['spread_pp']:.2f} pts)"},
            {"item": "RSI grid: Spearman of the monthly Sharpe, before and after 1999", "value": f"{g['rank_corr_sharpe_pre_post']:+.3f} (n {g['n']})"},
            {"item": "RSI grid: rank of 14/30/80 by Sharpe, after / before 1999", "value": f"{g['base_rank_post_sharpe']} / {g['base_rank_pre_sharpe']} of {g['n']}"},
            {"item": "RSI5 from 1999-03-10: same close / next open / next close CAGR", "value": f"{pc(fl['same']['cagr'])} / {pc(fl['open']['cagr'])} / {pc(fl['close']['cagr'])}"}]
    return tb(rows, ["item", "value"])


def t_v2(s: dict) -> str:
    return tb([{"V2 exit/re-entry": k, "CAGR": pc(v["cagr"], 2), "max DD": pc(v["mdd"], 1), "Sharpe": f2(v["sharpe"])} for k, v in s["v2_grid"].items()], ["V2 exit/re-entry", "CAGR", "max DD", "Sharpe"])


def t_draft_gates(s: dict) -> str:
    d = META["post_claims"]["s7_gates"]
    rows = []
    for key, name in (("avg_gap_pp", "average gap (pts/yr)"), ("bootstrap_ahead_pct", "bootstrap ahead (%)"), ("pbo", "PBO"), ("dsr_p_n149", "DSR p (n 149)"), ("walk_forward_positive_of_8", "walk-forward positive of 8"),
                      ("ci999_low_pp", "99.9% interval, lower end (pts/yr)"), ("cost_2x_pp", "gap at 2x costs (pts/yr)"), ("cost_3x_pp", "gap at 3x costs (pts/yr)"), ("e2_gap_pp", "gap from 2016-11-04 (pts/yr)"), ("last3_pct", "last 3 years (%)"), ("gates_passed", "gates passed")):
        rows.append({"test": name, "final: rebuilt": f2(s["draft_gates"]["vs_final"][key]), "final: draft": d["vs_final"][key], "ROT100: rebuilt": f2(s["draft_gates"]["vs_rot100"][key]), "ROT100: draft": d["vs_rot100"][key]})
    return tb(rows, ["test", "final: rebuilt", "final: draft", "ROT100: rebuilt", "ROT100: draft"])


def t_identities(s: dict) -> str:
    rows = []
    for k in ("S_base_is_017", "FINAL_base_is_015"):
        for key in ("cagr", "mdd"):
            v = s["identities"][k].get(key)
            if v:
                rows.append({"identity": f"{k}.{key}", "this": f"{v['this']:.8f}", "cited": f"{v['cited']:.8f}", "abs diff": f"{v['abs_diff']:.2e}"})
    for n, e in s["identities"]["prepass_is_sim"]["max_rel_error"].items():
        rows.append({"identity": f"pre-pass is the simulator, {n}", "this": f"{e:.1e}", "cited": "0", "abs diff": f"{e:.1e}"})
    rows.append({"identity": "weights sum to 1", "this": f"{s['identities']['weights_sum']['max_abs_diff']:.1e}", "cited": "0", "abs diff": f"{s['identities']['weights_sum']['max_abs_diff']:.1e}"})
    la = s["no_look_ahead"]
    rows.append({"identity": "no look-ahead", "this": str(la["total_changed"]), "cited": "0", "abs diff": str(la["total_changed"])})
    return tb(rows, ["identity", "this", "cited", "abs diff"])


def t_hyp(s: dict) -> str:
    h = s["hypotheses"]
    rows = [{"hypothesis": "H1 replication of the author", "result": f"{h['H1']['n_reproduce']} of {h['H1']['n']}; failed: {', '.join(h['H1']['failed']) or 'none'}"},
            {"hypothesis": "H2 parity with the draft", "result": f"{h['H2']['n_ok']} of {h['H2']['n']} cells ({pc(h['H2']['share'], 0)}); gates {h['H2']['gates_exact']} against {h['H2']['gates_draft']}"},
            {"hypothesis": "H3 decision (a)", "result": f"{h['H3']['n_swap']} swap of 16; {h['H3']['p_at_least_095']} reach P >= 0.95; best gap {pp(h['H3']['best_gap_value'], 2)} pts ({h['H3']['best_gap']})"},
            {"hypothesis": "H4 decision (b)", "result": f"swaps {h['H4']['swap']}; P {f2(h['H4']['p_vs_final'])} against the final, {f2(h['H4']['p_vs_rot100'])} against ROT100"},
            {"hypothesis": "H5 drawdown is robust", "result": f"{pp(h['H5']['mdd_gain'], 1)} pts shallower; {h['H5']['rolling10_smaller_dd_pct']:.0f}% of 10-year windows"},
            {"hypothesis": "H6 one decade", "result": f"2000-09 {pp(h['H6']['gap_2000s'], 1)}; 2010-26 {pp(h['H6']['gap_2010_end'], 1)}"},
            {"hypothesis": "H7 V2 cuts drawdown, not return", "result": f"p(max DD) {h['H7']['p_mdd']:.3f}, p(CAGR) {h['H7']['p_cagr']:.3f}"},
            {"hypothesis": "H8 RSI is a fit", "result": f"rank correlation {h['H8']['rank_corr']:+.3f}"},
            {"hypothesis": "H9 execution weighs", "result": f"same close {pc(h['H9']['same'])} against next close {pc(h['H9']['next_close'])} ({pp(h['H9']['same_minus_next_close'], 1)} pts)"},
            {"hypothesis": "H10 V2 does not serve the SPY", "result": f"CAGR gap {pp(h['H10']['cagr_gap_1988_99'], 1)} pts in 1988-99; max DD gap {pp(h['H10']['mdd_gap_1988_end'], 1)} pts 1988-end"}]
    for r, k in zip(rows, h):
        r["verdict"] = "holds" if h[k]["pass"] else "falls"
    return tb(rows, ["hypothesis", "result", "verdict"])


TABLES = [t_replication, t_full, t_decades, t_trailing, t_rolling, t_slice, t_portfolio, t_gates, t_whole, t_robust, t_misc, t_v2, t_draft_gates, t_identities, t_hyp]


# ---- figures ------------------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, art: dict) -> None:
    from oq_tools.report import charts
    one, series = art["one"], art["series"]
    SUB = "after tax with the draft's convention, from 1988-01-04 to 2026-09-30"
    keys = ["OLYMPUS", "ROT100", "FINAL", "SPY"]
    gr = pd.DataFrame({k: one[k]["after"] for k in keys}).dropna()
    gr = gr * 10_000 / gr.iloc[0]
    _save(charts.line(gr, title="Growth of US$ 10,000 since 1988: Olympus, the 100% rotation, the final portfolio and SPY", subtitle=SUB, benchmark="SPY", dashes=True, log=True, y_title="US$ (log)", x_title="date"), "fig01-growth-1988.png")
    ratio = pd.DataFrame({"Olympus / final portfolio": gr.OLYMPUS / gr.FINAL, "Olympus / ROT100": gr.OLYMPUS / gr.ROT100})
    _save(charts.line(ratio, title="Olympus wealth divided by the final portfolio's and by the 100% rotation's", subtitle=SUB + "; above 1 Olympus has more money", dashes=True, y_title="ratio", x_title="date"), "fig02-wealth-ratio.png")
    dd = pd.DataFrame({k: 100 * (gr[k] / gr[k].cummax() - 1) for k in keys})
    _save(charts.line(dd, title="Drawdowns from the previous peak", subtitle=SUB, benchmark="SPY", dashes=True, y_title="drawdown (%)", x_title="date"), "fig03-drawdowns.png")
    dec = pd.DataFrame({k: [100 * s["parity"]["decades"][d][k]["cagr"] for d in s["parity"]["decades"]] for k in ("OLYMPUS", "ROT100", "FINAL")}, index=list(s["parity"]["decades"]))
    _save(charts.bar(dec, title="CAGR by decade", subtitle=SUB + "; the decades are cuts of the path from 1988", y_title="CAGR (% a year)", value_format="{:.1f}"), "fig04-cagr-by-decade.png")
    roll = pd.DataFrame({"Olympus beats final (CAGR)": [v["olympus_beats_final_cagr_pct"] for v in s["parity"]["rolling"].values()], "smaller drawdown than final": [v["olympus_smaller_dd_vs_final_pct"] for v in s["parity"]["rolling"].values()],
                         "beats ROT100 (CAGR)": [v["olympus_beats_rot100_cagr_pct"] for v in s["parity"]["rolling"].values()], "smaller drawdown than ROT100": [v["olympus_smaller_dd_vs_rot100_pct"] for v in s["parity"]["rolling"].values()]},
                        index=[f"{n} years" for n in s["parity"]["rolling"]])
    _save(charts.bar(roll, title="How often Olympus wins, by window length", subtitle="Windows that start at every month end from 1988, after tax", y_title="share of windows (%)", value_format="{:.0f}"), "fig05-win-rates.png")
    r10 = series["10"]
    gap = pd.DataFrame({"Olympus - final portfolio": 100 * (r10.OLYMPUS_cagr - r10.FINAL_cagr), "Olympus - ROT100": 100 * (r10.OLYMPUS_cagr - r10.ROT100_cagr)})
    _save(charts.line(gap, title="Ten-year rolling CAGR gap of Olympus, by start date", subtitle="After tax; each point is the window that starts on that month end", dashes=True, y_title="gap (points a year)", x_title="start date"), "fig06-rolling-10y-gap.png")
    yrs = s["parity"]["calendar"]["years"]
    cal = pd.DataFrame({"Olympus - final portfolio": [100 * (v["OLYMPUS"] - v["FINAL"]) for v in yrs.values()]}, index=list(yrs))
    _save(charts.bar(cal, title="Calendar years: Olympus minus the final portfolio", subtitle=f"{s['parity']['calendar']['beats_final']} of {s['parity']['calendar']['n_years']} years ahead; after tax", y_title="points", value_format="{:.0f}"), "fig07-calendar-gap.png")
    g = art["grid"].copy()
    g["label"] = ""
    base = (g.n == 14) & (g.lo == 30.0) & (g.hi == 80.0)
    g.loc[base, "label"] = "14/30/80"
    _save(charts.scatter(g, x="pre_sharpe", y="post_sharpe", label="label", title="The 125 RSI cells: Sharpe before and after 1999", subtitle=f"Rank correlation {s['rsi_grid']['rank_corr_sharpe_pre_post']:+.2f}; the author's 14/30/80 is labelled",
                         x_title="monthly Sharpe, 1988-01-04 to 1999-03-09 (same close)", y_title="monthly Sharpe, 1999-03-10 to the end (next open)"), "fig08-rsi-grid.png")
    pl = s["placebo"]
    d = np.array(pl["draws"]["mdd"]) * 100
    edges = np.linspace(np.floor(d.min()), np.ceil(max(d.max(), 100 * pl["real"]["mdd"]) + 1), 21)
    cnt, _ = np.histogram(d, edges)
    real_bin = int(np.clip(np.digitize(100 * pl["real"]["mdd"], edges) - 1, 0, len(cnt) - 1))
    labels = [f"{edges[i]:.0f} to {edges[i + 1]:.0f}" + (" (real filter)" if i == real_bin else "") for i in range(len(cnt))]
    _save(charts.bar(pd.DataFrame({"random placements": cnt}, index=labels), title="The V2 filter against 1,000 random placements of the same durations: maximum drawdown",
                     subtitle=f"GPA OG from 1988-01-04, no cost, no tax; real {pc(pl['real']['mdd'], 1)}; p(max DD) {pl['p_mdd']:.3f}, p(CAGR) {pl['p_cagr']:.3f}", y_title="draws", value_format="{:.0f}"), "fig09-placebo.png")


def csvs(s: dict, art: dict) -> None:
    pd.DataFrame(s["parity"]["cells"]).to_csv(RESULTS / "post_parity.csv", index=False, float_format="%.8g")
    rows = [{"id": c["id"], "rule": c["rule"], "start": c["rebuilt"]["first"], "end": c["rebuilt"]["last"], "fill": c["fill"], "cost_bps": c["cost_bps"], "author_cagr": c["published"].get("cagr", c["published"].get("cagr_minus_gpa_og")),
             "rebuilt_cagr": c["rebuilt"].get("cagr_minus_gpa_og", c["rebuilt"]["cagr"]), "author_mdd": c["published"].get("mdd"), "rebuilt_mdd": c["rebuilt"]["mdd"], "reproduces": c["reproduces"]} for c in s["replication"]["cells"]]
    pd.DataFrame(rows).to_csv(RESULTS / "replication.csv", index=False, float_format="%.8g")
    art["grid"].to_csv(RESULTS / "rsi_grid.csv", index=False, float_format="%.8g")
    cal = [{"phase": p, **v} for p, v in s["phases"]["phases"].items()]
    pd.DataFrame(cal).to_csv(RESULTS / "calendar.csv", index=False, float_format="%.8g")


def main() -> None:
    if "--tables" in sys.argv:
        s = json.loads((RESULTS / "summary.json").read_text())
        (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(s)}" for t in TABLES) + "\n")
        return
    summary, art = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    summary = R13._plain(summary)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    figures(summary, art)
    csvs(summary, art)
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
