"""Study trend-sleeve/012: the public rules of leveraged rotation and tactical asset allocation against the published SMA200 slice.

`uv run python studies/trend-sleeve/012-public-rules-vs-sleeve/src/run.py` writes results/ and assets/ and prints the verdicts; `--tables` rebuilds results/tables.md from
results/summary.json with no run. Bars, windows, costs, the 65 rules and the family come from meta.yaml, committed before the first run. The ruler, the final portfolio's
fund frame, the swap rule and the integrity targets are loaded from studies return-stacking/004, portfolio/000 and trend-sleeve/001 to /007 (never copied, never edited).
Nothing here writes to the database. Run it inside `systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0`.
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
import rules as R  # noqa: E402
import world as W  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.signals.trend import ma_signal  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402
from oq_tools.validation.spa import reality_check  # noqa: E402

META, STUDY = R.meta(), R.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
E = W.earlier()
C22 = E.load_022()
C21, C20, C19, C18, C17, C15, C13 = E.load_021(), E.load_020(), E.load_019(), E.load_018(), E.load_017(), E.load_015(), E.load_013()
R13, R15 = E.load_run_013(), E.load_run_015()
BARS, VALIDATION, SEED, WIN = META["bars"], META["validation"], META["seed"], META["windows"]
COST, TAX = META["costs"]["base_bps"] / 10_000, META["tax"]["rate"]
RULE = META["decision_rule"]["thresholds"]
TEST = META["tests"]
TOL = META["integrity"]["FINAL_base_is_015"]["tolerance"]
FAMILY_N = trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])
BASE_F = dict(R15.BASE_F)
SLICE_W = 0.20
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
MAIN_FROM = str(WIN["MAIN"]["from"])
COMMON_FROM = str(WIN["COMMON"]["from"])
ERAS = {k: (v[0], v[1]) for k, v in WIN["ERAS"].items()}
CELLS = R.cells()
NAMES = list(CELLS)
FAM_TAG = {"carlson": "CARLSON", "four_signal": "FS4", "caa": "CAA", "github": "GITHUB", "tradingview": "TV", "taa": "TAA"}
LONG = {"SPX": "1968-04-02", "NDX": "1986-01-02", "github": "1990-01-02", "GEM_LETF": "1971-01-29"}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def head(eq: pd.Series, cash: pd.Series) -> dict:
    return R13.head(eq, cash)


def ts(x) -> pd.Timestamp | None:
    return None if x is None else pd.Timestamp(str(x))


def gap_stats(a: pd.Series, b: pd.Series) -> dict:
    """The average yearly gain of `a` over `b` (monthly log difference) and P(a ends ahead) of the paired stationary bootstrap."""
    d = C18.log_diff_monthly(a, b)
    return {"gap": C18.delta_annual(d), "p": C18.p_beats(d, paths=TEST["bootstrap"]["paths"], block=TEST["bootstrap"]["mean_block_months"], seed=SEED), "months": int(len(d))}


def switches_per_year(weights: pd.DataFrame) -> float:
    years = (weights.index[-1] - weights.index[0]).days / 365.25
    return float((weights.diff().abs().sum(axis=1).iloc[1:] > 1e-9).sum() / years)


def family_of(name: str) -> str:
    return CELLS[name]


def long_start(name: str) -> str | None:
    if name.startswith("SPX_"):
        return LONG["SPX"]
    if name.startswith("NDX_"):
        return LONG["NDX"]
    if CELLS[name] == "github":
        return LONG["github"]
    if CELLS[name] == "taa":
        return LONG.get(name, LONG["SPX"])
    return None


# ---- the rulers --------------------------------------------------------------------------------------------------

class Ruler:
    """One ruler: a frame of leg levels (rebased to 1) and a cache of curves through study return-stacking/004's simulator with study trend-sleeve/003's final liquidation."""

    def __init__(self, tag: str, f: pd.DataFrame, pre: pd.DataFrame):
        f = f.drop(columns="CASH") if "TBILL" in f and "CASH" in f else f.rename(columns={"CASH": "TBILL"})
        self.tag, self.f, self.idx, self.cash = tag, f, f.index, f["TBILL"]
        self.pre = pre.rename(columns={"CASH": "TBILL"}).reindex(f.index)      # True where the leg did not exist yet (its level is flat)
        self._c: dict = {}

    def curves(self, name: str, w: pd.DataFrame, *, cost: float = COST):
        key = (name, cost)
        if key not in self._c:
            w = w.rename(columns={"CASH": "TBILL"}).T.groupby(level=0).sum().T
            bad = [c for c in w.columns if c in self.pre and bool(((w[c] != 0) & self.pre[c].fillna(True)).any())]
            if bad:
                raise ValueError(f"{self.tag}: the rule holds {bad} before the leg's series starts: check the legs' dates in meta.yaml datasets.series_dates")
            self._c[key] = C19.curve(w, self.f, cost, tax=TAX)
        return self._c[key]

    def pre_tax(self, name: str, w: pd.DataFrame, **kw) -> pd.Series:
        return self.curves(name, w, **kw).gross

    def after(self, name: str, w: pd.DataFrame, **kw) -> pd.Series:
        return self.curves(name, w, **kw).after_tax


class Rulers:
    """The slice-alone (S) and final-portfolio (P) rulers of every window, built once."""

    def __init__(self, w: W.World, funds: pd.DataFrame):
        self.w, self.funds = w, funds
        cal = w.cal[w.cal <= pd.Timestamp(w.end)]
        self.cal = cal
        self.stale: dict[str, str] = {}
        lv, pre = {}, {}
        for name, s in {**w.legs, "CASH": w.cash}.items():
            s = s.dropna()
            x = s.reindex(s.index.union(cal)).ffill().reindex(cal)
            if (cal[-1] - s.index[-1]).days > 30:
                raise ValueError(f"the leg {name} ends on {s.index[-1].date()}, more than 30 days before the study's end {cal[-1].date()}: check the series dates")
            if s.index[-1] < cal[-1]:
                self.stale[name] = str(s.index[-1].date())          # carried forward flat (a zero return) to the study's end: declared in the REPORT's caveats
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

    def p(self, start: str) -> Ruler:
        if start not in self._p:
            g = self.funds[["SPY", "TBILL", "RSST", "JPFP", "GDE", "UPRO", "IEF"]].loc[pd.Timestamp(start):]
            f = g / g.iloc[0]
            for leg in self.levels:
                if leg in f or leg == "CASH":
                    continue
                x = self.levels[leg].reindex(f.index)
                if x.isna().any():
                    raise ValueError(f"the leg {leg} has gaps on the sessions of study portfolio/000's funds ({int(x.isna().sum())} sessions from {start}): check the series dates")
                f[leg] = x / x.iloc[0]
            self._p[start] = Ruler(f"P|{start}", f, self.pre)
        return self._p[start]


def held(Rr: Ruler, w: W.World, name: str, lag: int = 1) -> pd.DataFrame:
    return C21.held_weights(w.decided[name], Rr.idx, w.off_of[name], lag)


def p_weights(Rr: Ruler, w: W.World, name: str, lag: int = 1) -> pd.DataFrame:
    return C20.compose(held(Rr, w, name, lag), BASE_F, SLICE_W)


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


# ---- replication: the author's own convention against the number the legacy recorded ------------------------------

def vector_run(weights: pd.DataFrame, legs: pd.DataFrame, *, delay: int, cost: float, cash: pd.Series, start: str, end: str) -> dict:
    """The legacy's simple engine: the target decided at the close of t is held from t + 1 + delay, rebalanced to the target every session, `cost` per side on the change of weight,
    no tax. `legs` are total-return levels; `cash` the daily return of the CASH leg. Returns CAGR (calendar years) and the maximum drawdown between `start` and `end`."""
    held_w = weights.shift(1 + delay).fillna(0.0)
    r = legs.reindex(held_w.index).pct_change(fill_method=None)
    r["CASH"] = cash.reindex(held_w.index).fillna(0.0)
    cols = [c for c in held_w.columns if (held_w[c] != 0).any()]
    miss = [c for c in cols if c not in r]
    if miss:
        raise KeyError(f"legs {miss} missing from the replication frame: check the claim's legs")
    rr = r[cols].loc[start:end]
    hh = held_w[cols].loc[start:end]
    if (hh.ne(0) & rr.isna()).any(axis=None):
        bad = [c for c in cols if bool((hh[c].ne(0) & rr[c].isna()).any())]
        raise ValueError(f"the rule holds {bad} on sessions with no return between {start} and {end}")
    turn = held_w[cols].diff().abs().sum(axis=1).loc[start:end]
    net = (hh * rr.fillna(0.0)).sum(axis=1) - cost * turn
    eq = (1.0 + net).cumprod()
    years = (eq.index[-1] - eq.index[0]).days / 365.25
    return {"cagr": float(eq.iloc[-1] ** (1 / years) - 1), "max_drawdown": float((eq / eq.cummax() - 1).min()), "first": str(eq.index[0].date()), "last": str(eq.index[-1].date()), "years": float(years)}


def cash_daily(w: W.World, rate: float | None) -> pd.Series:
    c = w.cash.pct_change(fill_method=None).fillna(0.0)
    return c if rate is None else pd.Series((1 + rate) ** (1 / 252) - 1, c.index)


def replicate(w: W.World, rl: Rulers, claim: dict) -> dict:
    """One cell of `public_claims`: the rule rebuilt in the author's convention, against the published number."""
    cid, (a, b) = claim["id"], claim["window"]
    tol = META["public_claims"]["tolerance"]
    px = w.px
    sim = pd.DataFrame({"TQQQ": px["TQQQSIM"], "QLD": px["QLDSIM"], "BTAL": px["BTALSIM"], "TLT": px["TLTSIM"], "QQQ": px["QQQSIM"], "SPY": px["SPYSIM"], "UPRO": px["UPROSIM"]}).dropna(how="all")
    real = rl.levels
    delay, cost = claim["delay"], claim["cost_bps"] / 10_000
    rate = claim.get("cash_rate")
    cash = cash_daily(w, rate)
    out = {"id": cid, "rule": claim["rule"], "window": claim["window"], "delay": delay, "cost_bps": claim["cost_bps"], "published": claim["published"], "source": claim["source"]}
    if cid == "carlson_gross":
        f = pd.DataFrame({"BTAL": px["BTALSIM"], "QLD": px["QLDSIM"], "CASH": w.cash}).dropna().loc[a:b]
        Rr = Ruler("carlson", f / f.iloc[0], pd.DataFrame(False, f.index, f.columns))
        c = Rr.curves("c", C21.held_weights(w.weights["CARLSON"], Rr.idx, "CASH", 1), cost=cost)
        h = head(c.gross, Rr.cash)
        got = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "first": str(Rr.idx[0].date()), "last": str(Rr.idx[-1].date())}
    elif cid in ("fs4_phase_median", "fs4_phase_best"):
        legs = real[["UPRO", "SPY", "TLT", "IEF"]]
        rs = [vector_run(w.weights[f"FS4_P{k}"], legs, delay=delay, cost=cost, cash=cash, start=a, end=b) for k in range(5)]
        out["phases"] = [{"cagr": r["cagr"], "max_drawdown": r["max_drawdown"]} for r in rs]
        if cid == "fs4_phase_median":
            got = {"cagr": float(np.median([r["cagr"] for r in rs])), "first": rs[0]["first"], "last": rs[0]["last"]}
        else:
            best = max(rs, key=lambda r: r["cagr"])
            got = {"cagr": best["cagr"], "max_drawdown": best["max_drawdown"], "first": best["first"], "last": best["last"]}
    elif cid == "upro_buy_hold":
        got = vector_run(pd.DataFrame({"UPRO": 1.0}, real.index), real, delay=0, cost=0.0, cash=cash, start=a, end=b)
    elif cid == "caa_author_std":
        got = vector_run(w.weights["CAA_AUTHOR_STD"], real, delay=delay, cost=cost, cash=cash, start=a, end=b)
    elif cid in ("gate_long", "gate_tlt", "gate_vt"):
        name = {"gate_long": "GATE", "gate_tlt": "GATE_TLT", "gate_vt": "GATE_VT"}[cid]
        got = vector_run(w.weights[name], sim, delay=delay, cost=cost, cash=cash, start=a, end=b)
    elif cid == "gate_real":
        got = vector_run(w.weights["GATE"], real, delay=delay, cost=cost, cash=cash, start=a, end=b)
    elif cid == "lrs_networthcast":
        on = ma_signal(w.qqq, 200).astype(float).reindex(w.cal).fillna(0.0)
        got = vector_run(pd.DataFrame({"TQQQ": on, "CASH": 1 - on}), real, delay=delay, cost=cost, cash=cash, start=a, end=b)
    elif cid == "dip_davidwang":
        qi = w.qqq.loc[a:]
        wd = R.github("DIP", qqq=qi, tqqq=w.tqqq.reindex(qi.index), spy=w.spy.reindex(qi.index))
        got = vector_run(W.pad(wd, w.cal, "CASH"), sim, delay=delay, cost=cost, cash=cash, start=a, end=b)
    elif cid == "med41_original":
        sqqq = load_prices(["QQQSIM?L=-3&E=0.95"]).iloc[:, 0].dropna()
        st = R.med41_state(w.tqqq)
        wm = pd.DataFrame({"TQQQ": st.eq("normal").astype(float), "SQQQ": st.eq("over").astype(float), "CASH": st.eq("crash").astype(float) + st.isna().astype(float)}).reindex(w.cal).fillna(0.0)
        got = vector_run(wm, pd.concat([real, sqqq.rename("SQQQ")], axis=1), delay=delay, cost=cost, cash=cash, start=a, end=b)
    else:
        raise KeyError(f"claim {cid!r} has no replication: add it to run.replicate")
    pub = claim["published"]
    d_cagr = got["cagr"] - pub["cagr"]
    d_mdd = got["max_drawdown"] - pub["mdd"] if "mdd" in pub and "max_drawdown" in got else None
    out |= {"rebuilt": got, "cagr_diff": d_cagr, "mdd_diff": d_mdd,
            "reproduces": bool(abs(d_cagr) <= tol["cagr"] and (d_mdd is None or abs(d_mdd) <= tol["mdd"]))}
    return out


def replication_block(w: W.World, rl: Rulers) -> dict:
    cells = [replicate(w, rl, c) for c in META["public_claims"]["cells"]]
    n_ok = sum(c["reproduces"] for c in cells)
    return {"cells": cells, "n": len(cells), "n_reproduce": int(n_ok), "share": n_ok / len(cells), "not_claimed": META["public_claims"]["not_claimed"]}


def credit_proxy_block(w: W.World) -> dict:
    """The day-by-day agreement of the credit vote between the BAA10Y proxy and the real HY OAS on the stretch where both exist."""
    proxy, real = R.credit_bull(w.baa), R.credit_bull(w.hy_oas)
    both = pd.concat([proxy, real], axis=1, keys=["proxy", "real"], sort=True).dropna()
    return {"sessions": int(len(both)), "first": str(both.index[0].date()) if len(both) else None, "last": str(both.index[-1].date()) if len(both) else None,
            "agreement": float((both.proxy == both.real).mean()) if len(both) else None, "hy_oas_first_obs": str(w.hy_oas.index[0].date()), "hy_oas_observations": int(len(w.hy_oas)),
            "baa10y_first_obs": str(w.baa.index[0].date()), "credit_vote_first": str(R.credit_bull(w.baa).first_valid_index().date())}


# ---- the slice alone (ruler S) ----------------------------------------------------------------------------------

def s_row(w: W.World, rl: Rulers, name: str, start: str, end: str | None = None, *, lag: int = 1) -> dict:
    """A rule and the base on the slice alone, after the 15% tax with the final liquidation and before it."""
    Rr = rl.s(start, end)
    out = {"window": [str(Rr.idx[0].date()), str(Rr.idx[-1].date())], "sessions": int(len(Rr.idx))}
    cs = {}
    for n in dict.fromkeys([name, "BASE"]):
        wt = held(Rr, w, n, lag)
        c = Rr.curves(f"{n}|{lag}", wt)
        cs[n] = c
        out[n] = {"after_tax": head(c.after_tax, Rr.cash), "pre_tax": head(c.gross, Rr.cash), "growth_10k": float(c.after_tax.iloc[-1]), "switches": switches_per_year(wt)}
    out["vs_base"] = gap_stats(cs[name].after_tax, cs["BASE"].after_tax) if name != "BASE" else None
    out["cagr_gap"] = out[name]["after_tax"]["cagr"] - out["BASE"]["after_tax"]["cagr"]
    out["mdd_gap"] = out[name]["after_tax"]["max_drawdown"] - out["BASE"]["after_tax"]["max_drawdown"]
    return out


def slice_block(w: W.World, rl: Rulers, starts: dict, ready: dict) -> dict:
    out = {}
    for n in NAMES:
        blk = {"MAIN": s_row(w, rl, n, MAIN_FROM), "RULE": s_row(w, rl, n, starts[n])}
        ls = long_start(n)
        blk["LONG"] = s_row(w, rl, n, max(ls, ready[n])) if ls else None
        out[n] = blk
    return out


# ---- the final portfolio (ruler P) ----------------------------------------------------------------------------

def p_pair(w: W.World, rl: Rulers, name: str, start: str, *, lag: int = 1, cost: float = COST):
    Rr = rl.p(start)
    c = Rr.curves(f"{name}|{lag}", p_weights(Rr, w, name, lag), cost=cost)
    b = Rr.curves(f"BASE|{lag}", p_weights(Rr, w, "BASE", lag), cost=cost)
    return Rr, c, b


def p_row(w: W.World, rl: Rulers, name: str, start: str, *, lag: int = 1, cost: float = COST) -> dict:
    Rr, c, b = p_pair(w, rl, name, start, lag=lag, cost=cost)
    h, hb, hp = head(c.after_tax, Rr.cash), head(b.after_tax, Rr.cash), head(c.gross, Rr.cash)
    return {"window": [str(Rr.idx[0].date()), str(Rr.idx[-1].date())], "sessions": int(len(Rr.idx)), "cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "sharpe": h.get("sharpe_post", h.get("sharpe")),
            "cagr_pre": hp["cagr"], "mdd_pre": hp["max_drawdown"], "growth_10k": float(c.after_tax.iloc[-1]), "base_cagr": hb["cagr"], "base_mdd": hb["max_drawdown"], "base_growth_10k": float(b.after_tax.iloc[-1]),
            "vs_base": gap_stats(c.after_tax, b.after_tax), "vs_base_pre_tax": gap_stats(c.gross, b.gross), "delta_mdd": h["max_drawdown"] - hb["max_drawdown"],
            "eras": {k: {"rule": C21.era_cagr(c.after_tax, max(ts(a), Rr.idx[0]), z), "base": C21.era_cagr(b.after_tax, max(ts(a), Rr.idx[0]), z)} for k, (a, z) in ERAS.items()}}


def decision_row(row: dict, gates: dict | None) -> dict:
    clauses = {"p_cagr": row["vs_base"]["p"] >= RULE["p_cagr_min"], "drawdown": row["delta_mdd"] >= -RULE["mdd_worse_max"]}
    if gates is None:
        return {"swap": False, "clauses": {k: bool(v) for k, v in clauses.items()}, "failed": [k for k, v in clauses.items() if not v], "gates_computed": False}
    d = C21.decide({"p_cagr": row["vs_base"]["p"], "gates": {k: gates["passes"][k] for k in RULE["gates"]}, "mdd_gap": row["delta_mdd"]}, RULE)
    return {**d, "gates_computed": True}


def portfolio_block(w: W.World, rl: Rulers, starts: dict, t0: float) -> tuple[dict, dict]:
    out = {"rule": {}, "common": {}, "robust": {}}
    for n in NAMES:
        out["rule"][n] = p_row(w, rl, n, starts[n])
    t0 = tick("portfolio, rule windows", t0)
    for n in NAMES:
        out["common"][n] = p_row(w, rl, n, COMMON_FROM)
    base_common = p_row(w, rl, "BASE", COMMON_FROM)
    out["base"] = {"rule": {n: {"cagr": out["rule"][n]["base_cagr"], "max_drawdown": out["rule"][n]["base_mdd"]} for n in NAMES}, "common": {"cagr": base_common["cagr"], "max_drawdown": base_common["max_drawdown"]}}
    t0 = tick("portfolio, common", t0)
    for n in NAMES:
        r = out["rule"][n]
        rb: dict = {}
        for m in WIN_STRESS:
            _, c, b = p_pair(w, rl, n, starts[n], cost=COST * m)
            Rr = rl.p(starts[n])
            rb[f"cost_{m}x"] = head(c.after_tax, Rr.cash)["cagr"] - head(b.after_tax, Rr.cash)["cagr"]
        for lag, key in ((0, "d0"), (2, "d2")):
            row = p_row(w, rl, n, starts[n], lag=lag)
            rb[key] = {"gap": row["vs_base"]["gap"], "p": row["vs_base"]["p"], "delta_mdd": row["delta_mdd"], "cagr": row["cagr"]}
        rb["entries"] = {}
        for d in WIN["entry_dates"]:
            st = max(str(d), starts[n])
            row = p_row(w, rl, n, st)
            rb["entries"][str(d)] = {"start": st, "gap": row["vs_base"]["gap"], "p": row["vs_base"]["p"], "delta_mdd": row["delta_mdd"], "cagr": row["cagr"]}
        rb["eras"] = {k: (None if v["rule"] is None or v["base"] is None else v["rule"] - v["base"]) for k, v in r["eras"].items()}
        out["robust"][n] = rb
    t0 = tick("portfolio, robustness", t0)
    return out, {"t0": t0}


WIN_STRESS = META["costs"]["stress"]


def common_matrices(w: W.World, rl: Rulers) -> tuple[np.ndarray, list[str], np.ndarray]:
    """The daily pre-tax returns of the base and the 65 rules in P on COMMON (the PBO's matrix) and the 65 daily differences to the base (the SPA's)."""
    cols = ["BASE", *NAMES]
    rets = {}
    for n in cols:
        Rr, c, b = p_pair(w, rl, n, COMMON_FROM) if n != "BASE" else p_pair(w, rl, "BASE", COMMON_FROM)
        rets[n] = c.gross.pct_change().fillna(0.0)
    mat = np.column_stack([rets[n].to_numpy() for n in cols])
    D = np.column_stack([(rets[n] - rets["BASE"]).to_numpy() for n in NAMES])
    return mat, cols, D


def decisions_block(w: W.World, rl: Rulers, p: dict, starts: dict, mat: np.ndarray, t0: float) -> dict:
    """Clauses (i) and (iii) decide first; the seven gates are computed for the rules that pass both and for the best gap in the rule window and in COMMON."""
    rows = p["rule"]
    best_rule = max(NAMES, key=lambda n: rows[n]["vs_base"]["gap"])
    best_common = max(NAMES, key=lambda n: p["common"][n]["vs_base"]["gap"])
    passing = [n for n in NAMES if rows[n]["vs_base"]["p"] >= RULE["p_cagr_min"] and rows[n]["delta_mdd"] >= -RULE["mdd_worse_max"]]
    cand = list(dict.fromkeys([*passing, best_rule, best_common]))
    out = {"best_gap_rule": best_rule, "best_gap_common": best_common, "passing_i_and_iii": passing, "gates_for": cand, "rows": {}}
    for n in cand:
        Rr, c, b = p_pair(w, rl, n, starts[n])
        g = gates_of(C17.diff_equity(c.gross, b.gross),
                     lambda m, n=n: C17.diff_equity(p_pair(w, rl, n, starts[n], cost=COST * m)[1].gross, p_pair(w, rl, n, starts[n], cost=COST * m)[2].gross), mat)
        out["rows"][n] = {"gates": g}
    for n in NAMES:
        out["rows"].setdefault(n, {})["decision"] = decision_row(rows[n], out["rows"].get(n, {}).get("gates"))
    out["n_swap"] = int(sum(v["decision"]["swap"] for v in out["rows"].values()))
    tick("gates", t0)
    return out


# ---- the registered controls, the relative lens and the GEM diagnostic (outside the 65) ------------------------------------

CTRL = ("CTRL_LRS", "CTRL_QQQ", "CTRL_TQQQ", "CTRL_UPRO", "CTRL_SPY")
RIVALS = ("MED44", "MED41")


def add_controls(w: W.World) -> None:
    """The controls of meta.yaml (`controls`, not counted) as weight frames on the slice: LRS (QQQ above its SMA200 into TQQQ, cash off) and QQQ, TQQQ, UPRO, SPY held; and the GEM
    diagnostic, GEM_LETF with the 2x ex-US fund replaced by UPRO (what is left of the gain once the ex-US leg is never chosen)."""
    cal = w.cal
    on = ma_signal(w.qqq, 200).astype(float).reindex(cal).fillna(0.0)
    held1 = lambda leg: pd.DataFrame({leg: 1.0}, index=cal)   # noqa: E731
    w.weights.update({"CTRL_LRS": pd.DataFrame({"TQQQ": on, "CASH": 1.0 - on}), "CTRL_QQQ": held1("QQQ"), "CTRL_TQQQ": held1("TQQQ"), "CTRL_UPRO": held1("UPRO"), "CTRL_SPY": held1("SPY")})
    w.off.update({k: "CASH" for k in CTRL})
    g = w.weights["GEM_LETF"].copy()
    g["UPRO"] = g["UPRO"] + g.pop("EFOX") if "EFOX" in g else g["UPRO"]
    w.weights["DIAG_GEM_NOEXUS"] = g
    w.off["DIAG_GEM_NOEXUS"] = w.off["GEM_LETF"]


def controls_block(w: W.World, rl: Rulers) -> dict:
    """The base, MED44, MED41 and the five controls on the ruler S and the ruler P, in MAIN and COMMON: CAGR, drawdown, the gap to the base, the gap of MED44 and MED41 over each
    control (paired bootstrap, P(ahead)) and the CAGR of each curve by era. After tax with the final liquidation, D+1, 5 bps."""
    out: dict = {}
    for tag in ("S", "P"):
        for win, start in (("MAIN", MAIN_FROM), ("COMMON", COMMON_FROM)):
            Rr = rl.s(start) if tag == "S" else rl.p(start)
            wt = (lambda n, Rr=Rr: held(Rr, w, n)) if tag == "S" else (lambda n, Rr=Rr: p_weights(Rr, w, n))
            cur = {n: Rr.curves(f"{n}|1", wt(n)).after_tax for n in ("BASE", *RIVALS, *CTRL)}
            rows = {}
            for n, c in cur.items():
                h = head(c, Rr.cash)
                rows[n] = {"cagr": h["cagr"], "max_drawdown": h["max_drawdown"], "growth_10k": float(c.iloc[-1]), "vs_base": None if n == "BASE" else gap_stats(c, cur["BASE"]),
                           "eras": {k: C21.era_cagr(c, max(ts(a), Rr.idx[0]), z) for k, (a, z) in ERAS.items()}}
                if n in RIVALS:
                    rows[n]["over"] = {k: gap_stats(c, cur[k]) for k in CTRL}
            out.setdefault(tag, {})[win] = {"window": [str(Rr.idx[0].date()), str(Rr.idx[-1].date())], "rows": rows}
    return out


def relative_block(s: dict, w: W.World, rl: Rulers) -> dict:
    """The relative lens of `oq_tools.core.relative`: the base, the best rule of each family on COMMON and the controls TQQQ and QQQ held (ruler P, after tax) against SPY and QQQ held
    (the buy-and-hold levels, before tax): the relative equity, and the telltale (the final ratio of every holding period of 5 and of 10 years)."""
    from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
    Rr = rl.p(COMMON_FROM)
    best = {fam: max((n for n in NAMES if family_of(n) == fam), key=lambda n: s["portfolio"]["common"][n]["vs_base"]["gap"]) for fam in R.FAMILY_COUNTS}
    names = ["BASE", *best.values(), "CTRL_TQQQ", "CTRL_QQQ"]
    bench = {"SPY": Rr.f["SPY"], "QQQ": Rr.f["QQQ"]}
    out: dict = {"window": [str(Rr.idx[0].date()), str(Rr.idx[-1].date())], "best_by_family": best, "horizons": [5, 10], "curves": {}}
    for n in names:
        eq = Rr.curves(f"{n}|1", p_weights(Rr, w, n)).after_tax
        out["curves"][n] = {b: {"relative": relative_summary(relative_equity(eq, bm)), "telltale": {str(y): telltale(windows(eq, bm, y), y) for y in out["horizons"]}} for b, bm in bench.items()}
    return out


# ---- integrity -----------------------------------------------------------------------------------------------------

def identities(w: W.World, rl: Rulers) -> dict:
    spec, out = META["integrity"], {}
    S = rl.s(MAIN_FROM)
    h = head(S.curves("BASE|1", held(S, w, "BASE")).net, S.cash)
    P = rl.p(MAIN_FROM)
    h15 = head(P.curves("BASE|1", p_weights(P, w, "BASE")).net, P.cash)
    for name, hh in (("S_base_is_017", h), ("FINAL_base_is_015", h15)):
        s = spec[name]
        row = {"tolerance": s["tolerance"]}
        for key, got in (("cagr_key", hh["cagr"]), ("mdd_key", hh["max_drawdown"])):
            if key in s:
                want = C15.cited(s["study"], s[key])
                row[key[:-4]] = {"this": got, "cited": want["value"], "source": want["source"], "abs_diff": abs(got - want["value"])}
        out[name] = row
    sums = [float((w.weights[n].sum(axis=1) - 1).abs().max()) for n in NAMES]
    out["weights_sum"] = {"max_abs_diff": max(sums), "tolerance": 1e-12, "rules": len(sums)}
    return out


NO_LOOK_AHEAD = ("CARLSON", "FS4_STAG", "CAA_STD", "GATE", "MED44", "SPX_TOPG", "NDX_TTR", "CARVER_VA")


def look_ahead_block(w: W.World, n_cuts: int = 20) -> dict:
    """Cut every input at t and rebuild the target of the representative rules: the 130 rows up to t must not move. A monthly rule reads the last session of the cut as a month end
    (the calendar is known in advance, but a cut in mid-month is not a real month end), so for those the row of t itself is left out."""
    rng = np.random.default_rng(SEED)
    cal = w.cal[w.cal >= pd.Timestamp("2010-06-01")]
    cuts = [cal[i] for i in sorted(rng.choice(len(cal) - 1, n_cuts, replace=False))]
    changed = {n: 0 for n in NO_LOOK_AHEAD}
    for t in cuts:
        part = w.cut(t).build(only=set(NO_LOOK_AHEAD))
        lo = w.cal[max(w.cal.get_loc(t) - 130, 0)]
        for n in NO_LOOK_AHEAD:
            cols = sorted(set(part[n].columns) | set(w.weights[n].columns))
            x = part[n].reindex(columns=cols, fill_value=0.0).loc[lo:t]
            y = w.weights[n].reindex(columns=cols, fill_value=0.0).loc[lo:t]
            if CELLS[n] in ("carlson", "caa"):
                x, y = x.iloc[:-1], y.iloc[:-1]
            changed[n] += int(float((x - y).abs().to_numpy().max()) > 1e-9)
    return {"cuts": n_cuts, "rules": list(NO_LOOK_AHEAD), "changed": changed, "total_changed": int(sum(changed.values())), "tolerance": 0, "rows_checked": 130}


# ---- hypotheses ----------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    b, out = BARS, {}
    rep = s["replication"]
    out["H1"] = {"pass": bool(rep["share"] >= b["h1"]["cells_share_min"]), "share": rep["share"], "n": rep["n"], "n_reproduce": rep["n_reproduce"],
                 "failed": [c["id"] for c in rep["cells"] if not c["reproduces"]]}
    dec = s["decision"]
    out["H2"] = {"pass": bool(dec["n_swap"] == 0), "n_swap": dec["n_swap"], "swap": [n for n, v in dec["rows"].items() if v["decision"]["swap"]],
                 "p_at_least_095": int(sum(1 for n in NAMES if s["portfolio"]["rule"][n]["vs_base"]["p"] >= RULE["p_cagr_min"])), "best_gap_rule": dec["best_gap_rule"],
                 "best_gap": s["portfolio"]["rule"][dec["best_gap_rule"]]["vs_base"]["gap"]}
    gaps = [s["portfolio"]["common"][n]["vs_base"]["gap"] for n in NAMES]
    out["H3"] = {"pass": bool(float(np.median(gaps)) <= b["h3"]["median_gap_max"]), "median_gap": float(np.median(gaps)), "n_positive": int(sum(g > 0 for g in gaps)), "max_gap": float(max(gaps)), "min_gap": float(min(gaps))}
    out["H4"] = {"pass": bool(s["spa"]["spa_p"] >= b["h4"]["p_min"]), "spa_p": s["spa"]["spa_p"], "rc_p": s["spa"]["rc_p"], "best": NAMES[s["spa"]["k_best"]], "T": s["spa"]["T"]}
    g = s["slice"]["GEM_LETF"]
    gem_s = s["h5_slice"]
    gem_p = s["portfolio"]["robust"]["GEM_LETF"]["entries"]["2015-01-02"]
    out["H5"] = {"pass": bool(gem_s["cagr_gap"] >= b["h5"]["slice_gap_min"] and gem_p["gap"] <= b["h5"]["portfolio_gap_max"]), "slice_gap": gem_s["cagr_gap"], "portfolio_gap_2015": gem_p["gap"], "slice_window": gem_s["window"],
                 "long_window_gap": g["LONG"]["cagr_gap"] if g["LONG"] else None}
    h6 = s["h6"]
    out["H6"] = {"pass": bool(h6["from_1968"]["mdd_gap"] >= b["h6"]["gain_1968_min"] and h6["from_1988"]["mdd_gap"] < b["h6"]["gain_1988_max"]), "gain_1968": h6["from_1968"]["mdd_gap"], "gain_1988": h6["from_1988"]["mdd_gap"]}
    nc, st = s["slice"]["CAA_NOCANARY"]["RULE"], s["slice"]["CAA_STD"]["RULE"]
    deeper = st["CAA_STD"]["after_tax"]["max_drawdown"] - nc["CAA_NOCANARY"]["after_tax"]["max_drawdown"]
    out["H7"] = {"pass": bool(deeper >= b["h7"]["mdd_worse_min"]), "nocanary_mdd": nc["CAA_NOCANARY"]["after_tax"]["max_drawdown"], "std_mdd": st["CAA_STD"]["after_tax"]["max_drawdown"], "deeper": deeper}
    d, g_ = s["slice"]["FS4_DAILY"]["MAIN"]["FS4_DAILY"]["after_tax"]["cagr"], s["slice"]["FS4_STAG"]["MAIN"]["FS4_STAG"]["after_tax"]["cagr"]
    out["H8"] = {"pass": bool(d - g_ >= b["h8"]["cagr_gap_min"]), "daily": d, "stag": g_, "gap": d - g_}
    return out


# ---- the run ---------------------------------------------------------------------------------------------------

def run() -> tuple[dict, dict]:
    t0 = time.time()
    w = W.World()
    w.build()
    t0 = tick("world and weights", t0)
    base = R.base_weights(w.spy)
    w.weights["BASE"] = base
    w.off["BASE"] = "IEF"
    w.decided = w.weights
    w.off_of = w.off
    starts = {}
    for n in NAMES:
        r = str(w.ready(n).date())
        want = WIN["ready_dates_measured"][n]
        if r != str(want):
            raise ValueError(f"the rule {n} starts to decide on {r}, not on {want} as measured before the first run (meta.yaml windows.ready_dates_measured)")
        starts[n] = max(MAIN_FROM, r)
    mom = store.read("factor", "MOM") / 100
    S13, *_ = R13.build(w.px, mom)
    funds, _ = R15.extended(S13.funds, w.px, R15.META["costs"]["er"]["JPFP"])
    rl = Rulers(w, funds)
    s: dict = {"data": {"end": w.end, "sessions_spysim": int(len(w.cal)), "rules": len(NAMES), "common_from": COMMON_FROM}}
    s["data"]["stale_legs"] = rl.stale
    s["starts"] = {n: starts[n] for n in NAMES}
    s["ready"] = {n: str(w.ready(n).date()) for n in NAMES}
    s["identities"] = identities(w, rl)
    for k, v in s["identities"].items():
        if k in ("S_base_is_017", "FINAL_base_is_015"):
            for key in ("cagr", "mdd"):
                if key in v and v[key]["abs_diff"] > TOL:
                    raise ValueError(f"integrity {k}.{key}: this {v[key]['this']:.10f}, cited {v[key]['cited']:.10f} ({v[key]['source']}): stop and investigate before the run proceeds")
    t0 = tick("identities", t0)
    add_controls(w)
    s["replication"] = replication_block(w, rl)
    s["credit_proxy"] = credit_proxy_block(w)
    t0 = tick("replication", t0)
    s["slice"] = slice_block(w, rl, starts, s["ready"])
    t0 = tick("slice", t0)
    s["h5_slice"] = s_row(w, rl, "GEM_LETF", "1971-01-29", "1987-12-31")
    s["h5_diag_no_exus"] = s_row(w, rl, "DIAG_GEM_NOEXUS", "1971-01-29", "1987-12-31")
    s["h6"] = {"from_1968": s_row(w, rl, "SPX_TOPG_EXIT", WIN["H6"]["from_1968"]), "from_1988": s_row(w, rl, "SPX_TOPG_EXIT", WIN["H6"]["from_1988"])}
    s["portfolio"], aux = portfolio_block(w, rl, starts, t0)
    t0 = aux["t0"]
    mat, cols, D = common_matrices(w, rl)
    s["spa"] = reality_check(D, resamples=TEST["spa"]["paths"], block_mean=TEST["spa"]["mean_block_days"], seed=SEED)
    t0 = tick("spa", t0)
    s["pbo_columns"] = cols
    s["decision"] = decisions_block(w, rl, s["portfolio"], starts, mat, t0)
    s["controls"] = controls_block(w, rl)
    s["relative"] = relative_block(s, w, rl)
    t0 = tick("controls and relative", t0)
    s["no_look_ahead"] = look_ahead_block(w)
    s["identities"]["no_look_ahead"] = s["no_look_ahead"]
    t0 = tick("look-ahead", t0)
    s["inventory"] = META["inventory"]
    s["legacy_numbers"] = META["legacy_numbers"]
    s["family"] = {"n": int(FAMILY_N), "also_at": VALIDATION["dsr_also_at_n"], "registered": META["n_trials"], "counted": len(NAMES)}
    s = R13._plain(s)
    s["hypotheses"] = R13._plain(hypotheses(s))
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    tick("summary", t0)
    return s, {"w": w, "rl": rl, "starts": starts}


# ---- tables ---------------------------------------------------------------------------------------------------

def tb(rows: list[dict], cols: list[str]) -> str:
    return markdown_table(rows, cols)


def pc(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:.{d}f}%"


def pp(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:+.{d}f}"


def f2(x, d: int = 2) -> str | None:
    return None if x is None else f"{x:.{d}f}"


def t_replication(s: dict) -> str:
    rows = [{"cell": c["id"], "rule": c["rule"], "window": f"{c['rebuilt']['first']} to {c['rebuilt']['last']}", "delay": c["delay"], "cost (bps)": c["cost_bps"], "published CAGR": pc(c["published"]["cagr"], 2), "rebuilt CAGR": pc(c["rebuilt"]["cagr"], 2),
             "diff (pts)": pp(c["cagr_diff"], 2), "published max DD": pc(c["published"].get("mdd"), 1), "rebuilt max DD": pc(c["rebuilt"].get("max_drawdown"), 1), "diff DD (pts)": pp(c["mdd_diff"], 1), "reproduces": "yes" if c["reproduces"] else "no"} for c in s["replication"]["cells"]]
    return tb(rows, ["cell", "rule", "window", "delay", "cost (bps)", "published CAGR", "rebuilt CAGR", "diff (pts)", "published max DD", "rebuilt max DD", "diff DD (pts)", "reproduces"])


def t_credit(s: dict) -> str:
    c = s["credit_proxy"]
    return tb([{"item": "sessions where both votes exist", "value": c["sessions"]}, {"item": "first to last", "value": f"{c['first']} to {c['last']}"}, {"item": "day-by-day agreement of vote C", "value": pc(c["agreement"], 1)},
               {"item": "HY OAS first observation in the store", "value": c["hy_oas_first_obs"]}, {"item": "BAA10Y first observation", "value": c["baa10y_first_obs"]}, {"item": "first credit vote (proxy)", "value": c["credit_vote_first"]}], ["item", "value"])


def _slice_rows(s: dict, key: str) -> list[dict]:
    rows = []
    for n in NAMES:
        r = s["slice"][n][key]
        if r is None:
            continue
        rows.append({"rule": n, "family": family_of(n), "window": f"{r['window'][0]} to {r['window'][1]}", "CAGR after tax": pc(r[n]["after_tax"]["cagr"]), "max DD": pc(r[n]["after_tax"]["max_drawdown"], 0), "base CAGR": pc(r["BASE"]["after_tax"]["cagr"]),
                     "base max DD": pc(r["BASE"]["after_tax"]["max_drawdown"], 0), "gap (pts)": pp(r["vs_base"]["gap"], 2), "P(beats)": f2(r["vs_base"]["p"]), "switches/yr": f2(r[n]["switches"], 1)})
    return rows


SCOLS = ["rule", "family", "window", "CAGR after tax", "max DD", "base CAGR", "base max DD", "gap (pts)", "P(beats)", "switches/yr"]


def t_slice_main(s: dict) -> str:
    return tb(_slice_rows(s, "MAIN"), SCOLS)


def t_slice_rule(s: dict) -> str:
    return tb(_slice_rows(s, "RULE"), SCOLS)


def t_slice_long(s: dict) -> str:
    return tb(_slice_rows(s, "LONG"), SCOLS)


def _p_rows(s: dict, key: str) -> list[dict]:
    rows = []
    for n in NAMES:
        r = s["portfolio"][key][n]
        d = s["decision"]["rows"][n]["decision"]
        rows.append({"rule": n, "family": family_of(n), "window": f"{r['window'][0]} to {r['window'][1]}", "CAGR after tax": pc(r["cagr"]), "base CAGR": pc(r["base_cagr"]), "gap (pts)": pp(r["vs_base"]["gap"], 2), "P(beats)": f2(r["vs_base"]["p"]),
                     "max DD": pc(r["max_drawdown"], 0), "DD vs base (pts)": pp(r["delta_mdd"], 1), "swap": "yes" if d["swap"] else "no"})
    return rows


PCOLS = ["rule", "family", "window", "CAGR after tax", "base CAGR", "gap (pts)", "P(beats)", "max DD", "DD vs base (pts)", "swap"]


def t_portfolio_rule(s: dict) -> str:
    return tb(_p_rows(s, "rule"), PCOLS)


def t_portfolio_common(s: dict) -> str:
    return tb(_p_rows(s, "common"), PCOLS)


def t_family(s: dict) -> str:
    rows = []
    for fam in R.FAMILY_COUNTS:
        ns = [n for n in NAMES if family_of(n) == fam]
        g = [s["portfolio"]["rule"][n]["vs_base"]["gap"] for n in ns]
        gc = [s["portfolio"]["common"][n]["vs_base"]["gap"] for n in ns]
        best = max(ns, key=lambda n: s["portfolio"]["rule"][n]["vs_base"]["gap"])
        rows.append({"family": fam, "rules": len(ns), "best in own window": best, "best gap (pts)": pp(max(g), 2), "its P(beats)": f2(s["portfolio"]["rule"][best]["vs_base"]["p"]), "median gap own window (pts)": pp(float(np.median(g)), 2),
                     "median gap COMMON (pts)": pp(float(np.median(gc)), 2), "rules ahead on COMMON": f"{sum(x > 0 for x in gc)} of {len(ns)}"})
    return tb(rows, ["family", "rules", "best in own window", "best gap (pts)", "its P(beats)", "median gap own window (pts)", "median gap COMMON (pts)", "rules ahead on COMMON"])


def t_robust(s: dict) -> str:
    rows = []
    for n in NAMES:
        r = s["portfolio"]["robust"][n]
        rows.append({"rule": n, "gap 2x cost (pts)": pp(r["cost_2x"], 2), "gap 3x cost (pts)": pp(r["cost_3x"], 2), "gap D+0 (pts)": pp(r["d0"]["gap"], 2), "gap D+2 (pts)": pp(r["d2"]["gap"], 2),
                     "gap 2000-09 (pts)": pp(r["eras"].get("2000-09"), 1), "gap 2010-26 (pts)": pp(r["eras"].get("2010-26"), 1), **{f"gap from {d} (pts)": pp(v["gap"], 2) for d, v in r["entries"].items()}})
    return tb(rows, ["rule", "gap 2x cost (pts)", "gap 3x cost (pts)", "gap D+0 (pts)", "gap D+2 (pts)", "gap 2000-09 (pts)", "gap 2010-26 (pts)", *[f"gap from {d} (pts)" for d in WIN["entry_dates"]]])


def t_gates(s: dict) -> str:
    rows = []
    for n in s["decision"]["gates_for"]:
        v = s["decision"]["rows"][n]
        g = v["gates"]
        rows.append({"rule": n, **{k: ("pass" if g["passes"][k] else "fail") for k in ("pbo", "walk_forward", "bootstrap", "cost_stress")}, "DSR p (family n)": f2(g["detail"]["dsr_p_family"], 3), "PBO": f2(g["detail"]["pbo"]),
                     "walk-forward": f"{g['detail']['walk_forward'][0]} of {g['detail']['walk_forward'][1]}", "swap": "yes" if v["decision"]["swap"] else "no", "fails": ", ".join(v["decision"]["failed"]) or "none"})
    return tb(rows, ["rule", "pbo", "walk_forward", "bootstrap", "cost_stress", "DSR p (family n)", "PBO", "walk-forward", "swap", "fails"])


def t_identities(s: dict) -> str:
    rows = []
    for k in ("S_base_is_017", "FINAL_base_is_015"):
        for key in ("cagr", "mdd"):
            v = s["identities"][k].get(key)
            if v:
                rows.append({"identity": f"{k}.{key}", "this": f"{v['this']:.8f}", "cited": f"{v['cited']:.8f}", "abs diff": f"{v['abs_diff']:.2e}", "source": v["source"]})
    rows.append({"identity": "weights sum to 1", "this": f"{s['identities']['weights_sum']['max_abs_diff']:.1e}", "cited": "0", "abs diff": f"{s['identities']['weights_sum']['max_abs_diff']:.1e}", "source": "all 65 rules"})
    la = s["no_look_ahead"]
    rows.append({"identity": "no look-ahead", "this": str(la["total_changed"]), "cited": "0", "abs diff": str(la["total_changed"]), "source": f"{la['cuts']} cuts x {len(la['rules'])} rules"})
    return tb(rows, ["identity", "this", "cited", "abs diff", "source"])


def t_spa(s: dict) -> str:
    p = s["spa"]
    return tb([{"item": "rules (N)", "value": p["N"]}, {"item": "daily observations (T)", "value": p["T"]}, {"item": "SPA p", "value": f2(p["spa_p"], 3)}, {"item": "Reality Check p", "value": f2(p["rc_p"], 3)}, {"item": "best rule (largest mean)", "value": NAMES[p["k_best"]]}], ["item", "value"])


def t_inventory(s: dict) -> str:
    rows = [{"study": k, "rule": v["rule"], "source": v["source"], "window": v["window"], "legacy CAGR": pc(v["legacy"].get("cagr"), 2), "legacy max DD": pc(v["legacy"].get("mdd"), 1), "benchmark": v["legacy"]["benchmark"], "killed by": v["killed_by"], "n": v["n"]}
            for k, v in s["inventory"]["studies"].items()]
    return tb(rows, ["study", "rule", "source", "window", "legacy CAGR", "legacy max DD", "benchmark", "killed by", "n"])


def t_inventory_families(s: dict) -> str:
    return tb(s["inventory"]["families"], ["family", "status", "n", "source"])


def t_hyp(s: dict) -> str:
    h = s["hypotheses"]
    rows = [{"hypothesis": "H1 replication", "bar": f">= {pc(BARS['h1']['cells_share_min'], 0)} of the cells within 1.5 pts CAGR and 3 pts DD", "result": f"{h['H1']['n_reproduce']} of {h['H1']['n']} ({pc(h['H1']['share'], 0)}); failed: {', '.join(h['H1']['failed']) or 'none'}"},
            {"hypothesis": "H2 no swap", "bar": "none of 65 swaps the base", "result": f"{h['H2']['n_swap']} swap; {h['H2']['p_at_least_095']} reach P >= 0.95; best gap {pp(h['H2']['best_gap'], 2)} pts ({h['H2']['best_gap_rule']})"},
            {"hypothesis": "H3 no edge", "bar": "median gap on COMMON <= 0", "result": f"median {pp(h['H3']['median_gap'], 2)} pts; {h['H3']['n_positive']} of 65 positive"},
            {"hypothesis": "H4 no discovery", "bar": "SPA p >= 0.05", "result": f"SPA p {f2(h['H4']['spa_p'], 3)}; best {h['H4']['best']}"},
            {"hypothesis": "H5 GEM on the slice, not in the portfolio", "bar": ">= +5 pts 1971-87 on S; <= 0 in P from 2015", "result": f"S {pp(h['H5']['slice_gap'], 1)} pts; P {pp(h['H5']['portfolio_gap_2015'], 2)} pts"},
            {"hypothesis": "H6 top detector is one event", "bar": ">= 2 pts DD gain from 1968; < 2 from 1988", "result": f"{pp(h['H6']['gain_1968'], 1)} from 1968; {pp(h['H6']['gain_1988'], 1)} from 1988"},
            {"hypothesis": "H7 the canary matters", "bar": "no canary >= 10 pts deeper", "result": f"{pc(h['H7']['nocanary_mdd'], 1)} against {pc(h['H7']['std_mdd'], 1)} ({pp(-h['H7']['deeper'], 1)} pts)"},
            {"hypothesis": "H8 the weekly review costs", "bar": "daily >= +0.5 pts over staggered", "result": f"{pc(h['H8']['daily'], 2)} against {pc(h['H8']['stag'], 2)} ({pp(h['H8']['gap'], 2)} pts)"}]
    for r, k in zip(rows, h):
        r["verdict"] = "holds" if h[k]["pass"] else "falls"
    return tb(rows, ["hypothesis", "bar", "result", "verdict"])


def t_controls(s: dict) -> str:
    rows = []
    for tag in ("S", "P"):
        for win in ("MAIN", "COMMON"):
            blk = s["controls"][tag][win]
            for n, r in blk["rows"].items():
                rows.append({"ruler": tag, "window": f"{win} {blk['window'][0]}", "curve": n, "CAGR": pc(r["cagr"], 2), "max DD": pc(r["max_drawdown"], 1),
                             "gap to base (pts)": pp(r["vs_base"]["gap"], 2) if r["vs_base"] else None, "P(ahead of base)": f2(r["vs_base"]["p"], 3) if r["vs_base"] else None,
                             "era 2000-09": pc(r["eras"]["2000-09"], 1), "era 2010-26": pc(r["eras"]["2010-26"], 1)})
    return tb(rows, ["ruler", "window", "curve", "CAGR", "max DD", "gap to base (pts)", "P(ahead of base)", "era 2000-09", "era 2010-26"])


def t_controls_over(s: dict) -> str:
    rows = []
    for tag in ("S", "P"):
        for win in ("MAIN", "COMMON"):
            blk = s["controls"][tag][win]
            for n in RIVALS:
                rows.append({"ruler": tag, "window": f"{win} {blk['window'][0]}", "rule": n, **{f"over {k[5:]}": f"{pp(blk['rows'][n]['over'][k]['gap'], 2)} (P {f2(blk['rows'][n]['over'][k]['p'], 2)})" for k in CTRL}})
    return tb(rows, ["ruler", "window", "rule", *[f"over {k[5:]}" for k in CTRL]])


def t_relative(s: dict) -> str:
    r = s["relative"]
    rows = []
    for n, d in r["curves"].items():
        for b, x in d.items():
            t = x["telltale"]["10"]
            rows.append({"curve": n, "against": b, "end ratio": f2(x["relative"]["end"], 2), "excess CAGR (pts)": pp(x["relative"]["excess_cagr"], 2), "% of days above 1": pc(x["relative"]["pct_above"], 0),
                         "max relative DD": pc(x["relative"]["max_relative_drawdown"], 0), "10y P(ratio > 1)": f2(t["p_gt1"], 2), "10y median ratio": f2(t["median"], 2), "10y independent windows": t["independent"]})
    return tb(rows, ["curve", "against", "end ratio", "excess CAGR (pts)", "% of days above 1", "max relative DD", "10y P(ratio > 1)", "10y median ratio", "10y independent windows"])


TABLES = (t_replication, t_credit, t_slice_main, t_slice_rule, t_slice_long, t_portfolio_rule, t_portfolio_common, t_family, t_robust, t_gates, t_spa, t_identities, t_inventory, t_inventory_families, t_hyp, t_controls, t_controls_over, t_relative)


def write_tables(summary: dict) -> None:
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")


# ---- figures --------------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, art: dict) -> None:
    from oq_tools.report import charts
    w, rl, starts = art["w"], art["rl"], art["starts"]
    # fig01: the gap to the base of every rule in its own window (each bar carries its family in the label, P(beats) in the text)
    order = sorted(NAMES, key=lambda n: s["portfolio"]["rule"][n]["vs_base"]["gap"], reverse=True)
    df = pd.DataFrame({"gap (pts a year)": [100 * s["portfolio"]["rule"][n]["vs_base"]["gap"] for n in order]}, index=[f"{FAM_TAG[family_of(n)]} {n}" for n in order])
    _save(charts.bar(df, title="Every rule in the final portfolio against the base slice", subtitle="After-tax CAGR gap, each rule in its own window; none reaches the swap rule", y_title="gap to the base (points a year)", value_format="{:.1f}"), "fig01-portfolio-gap-by-rule.png")
    # fig02: growth of the best rule of each family against the base, P on COMMON
    best = {fam: max((n for n in NAMES if family_of(n) == fam), key=lambda n: s["portfolio"]["common"][n]["vs_base"]["gap"]) for fam in R.FAMILY_COUNTS}
    cur = {"BASE": p_pair(w, rl, "BASE", COMMON_FROM)[2].after_tax}
    dd = {"BASE": cur["BASE"]}
    for fam, n in best.items():
        c = p_pair(w, rl, n, COMMON_FROM)[1]
        cur[f"{n} ({fam})"], dd[f"{n} ({fam})"] = c.after_tax, c.after_tax
    gr = pd.DataFrame(cur) * 10_000 / pd.DataFrame(cur).iloc[0]
    _save(charts.line(gr, title="Growth of US$ 10,000: the best rule of each family against the base", subtitle="Final portfolio, after tax, from 2007-02-28", benchmark="BASE", dashes=True, log=True, y_title="US$ (log)", x_title="date"), "fig02-growth-best-per-family.png")
    # fig03: drawdowns of the same curves
    dfd = pd.DataFrame({k: 100 * (v / v.cummax() - 1) for k, v in dd.items()})
    _save(charts.line(dfd, title="Drawdowns of the same curves", subtitle="Final portfolio, after tax, from 2007-02-28", benchmark="BASE", dashes=True, y_title="drawdown (%)", x_title="date"), "fig03-drawdowns.png")
    # fig04: replication, published against rebuilt
    cells = s["replication"]["cells"]
    rep = pd.DataFrame({"published": [100 * c["published"]["cagr"] for c in cells], "rebuilt": [100 * c["rebuilt"]["cagr"] for c in cells]}, index=[c["id"] for c in cells])
    _save(charts.bar(rep, title="Replication: the author's CAGR against the rebuilt rule", subtitle=f"{s['replication']['n_reproduce']} of {s['replication']['n']} cells within 1.5 points; each in the author's convention, no tax", y_title="CAGR (% a year)", value_format="{:.1f}"), "fig04-replication.png")
    # fig05: gap by era
    raw = pd.DataFrame({f"era {k}": [s["portfolio"]["robust"][n]["eras"].get(k) for n in order] for k in ERAS}, index=[f"{FAM_TAG[family_of(n)]} {n}" for n in order]).astype(float) * 100
    _save(charts.heatmap(raw.fillna(0.0), diverging=True, title="Gap to the base by era", subtitle="Points a year in the final portfolio after tax; the rule's window, a blank cell is an era it does not cover", text=raw.map(lambda v: "" if v != v else f"{v:.1f}")), "fig05-eras.png")
    # fig06: the best rule and the base relative to SPY held
    spy = rl.p(COMMON_FROM).f["SPY"]
    from oq_tools.core.relative import relative_equity
    rel = pd.DataFrame({k: relative_equity(v, spy) for k, v in dd.items() if k != "BASE"})
    rel["BASE"] = relative_equity(dd["BASE"], spy)
    rel["SPY held"] = 1.0
    _save(charts.line(rel, title="Relative to SPY held: the base and the best rule of each family", subtitle="Final portfolio, after tax, from 2007-02-28; above 1 is ahead of SPY", benchmark="SPY held", dashes=True, log=True, y_title="ratio to SPY (log)", x_title="date"), "fig06-relative-to-spy.png")


def csvs(s: dict) -> None:
    rows = [{"rule": n, "family": family_of(n), "start": s["starts"][n], **{f"{k}_{kk}": v for k, d in (("rule", s["portfolio"]["rule"][n]), ("common", s["portfolio"]["common"][n])) for kk, v in
            {"cagr": d["cagr"], "max_drawdown": d["max_drawdown"], "gap": d["vs_base"]["gap"], "p": d["vs_base"]["p"], "delta_mdd": d["delta_mdd"]}.items()}} for n in NAMES]
    pd.DataFrame(rows).to_csv(RESULTS / "portfolio.csv", index=False, float_format="%.8g")
    rows = [{"rule": n, "window": k, "cagr": r[n]["after_tax"]["cagr"], "max_drawdown": r[n]["after_tax"]["max_drawdown"], "base_cagr": r["BASE"]["after_tax"]["cagr"], "gap": r["vs_base"]["gap"]} for n in NAMES for k, r in s["slice"][n].items() if r]
    pd.DataFrame(rows).to_csv(RESULTS / "slice.csv", index=False, float_format="%.8g")
    pd.DataFrame([{k: v for k, v in c.items() if not isinstance(v, (dict, list))} | {"rebuilt_cagr": c["rebuilt"]["cagr"], "published_cagr": c["published"]["cagr"]} for c in s["replication"]["cells"]]).to_csv(RESULTS / "replication.csv", index=False, float_format="%.8g")


def main() -> None:
    if "--tables" in sys.argv:        # the tables again from results/summary.json, with no run
        write_tables(json.loads((RESULTS / "summary.json").read_text()))
        return
    summary, art = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    figures(summary, art)
    write_tables(summary)
    csvs(summary)
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
