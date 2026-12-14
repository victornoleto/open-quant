"""Study portfolio/006: which rule holds the tactical slice of the account in use (study portfolio/002's 55 GDE / 45 RSST core), at 20% or 30%, under a high-risk objective
frozen in meta.yaml before the first run.

`uv run python studies/portfolio/006-tactical-sleeve-shootout/src/run.py` writes results/ and assets/ and prints the decision; `--tables` rewrites results/tables.md from
results/summary.json with no run. The candidates are the source studies' own code, loaded from their files under other module names, never copied and never edited: the base
slice and TAT-NDXDIP-MACRO of study trend-sleeve/007 (through study trend-sleeve/014's world, which adds its TMF leg), ADAPTIVE and LOGVOL of study trend-sleeve/014, Aroon of
study trend-sleeve/005, MED44 of study trend-sleeve/012, and the M4UX and the core of study portfolio/002 (which loads composer/001 and return-stacking/000). The account is
`oq_tools.tactical.core_sleeve.simulate_account`. Nothing here writes to the database. The figures need Chrome through kaleido: run it in an ordinary terminal or a
`systemd-run --user --scope`.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shootout as S  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.tactical.core_sleeve import joint_bootstrap, simulate_account  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.pbo import pbo  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402

warnings.filterwarnings("ignore")
META, STUDY = S.META, S.STUDY
STUDIES = STUDY.parents[1]
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
ACC, WIN, MC, TH, SEED = META["account"], META["windows"], META["monte_carlo"], S.TH, META["seed"]
TEST, ROB, VALIDATION = META["tests"], META["robustness"], META["validation"]
CANDS = tuple(META["candidates"])[:-2]            # the seven keys (the last two entries are notes)
REF = S.RULE["reference"]
WEIGHTS = tuple(float(w) for w in ACC["targets"])
CORE = dict(ACC["core"])
OFF = {"BASE": "T:IEF", "TAT": "T:IEF", "ADAPTIVE": "T:CASH", "LOGVOL": "T:CASH", "MED44": "T:CASH", "AROON": "A:CASH", "M4UX": "M:BIL",
       "ADAPTIVE_SPX": "T:CASH", "AROON_SPX": "A:CASH"}
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
LONG, REAL = (pd.Timestamp(str(WIN[k]["from"])) for k in ("LONG", "REAL"))
END = pd.Timestamp(str(WIN["LONG"]["to"]))
SYN_NDX, SYN_SPX = pd.Timestamp(str(WIN["SYN_NDX"]["from"])), pd.Timestamp(str(WIN["SYN_SPX"]["from"]))
ERAS = {k: (pd.Timestamp(str(a)), pd.Timestamp(str(b))) for k, (a, b) in WIN["eras"].items()}
CRASHES = {k: v for k, v in ERAS.items() if k != "1962-85"}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def _load(name: str, path: Path, core=None):
    """A source study's module under another name; with `core`, the name `core` points at that module while it loads (its `import core`), and `sys.path` and
    `sys.modules['core']` are put back after."""
    saved_path, saved_core = list(sys.path), sys.modules.get("core")
    if core is not None:
        sys.modules["core"] = core
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        if core is not None:
            sys.path[:] = saved_path
            if saved_core is None:
                sys.modules.pop("core", None)
            else:
                sys.modules["core"] = saved_core


def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else float(x)
    if isinstance(x, pd.Timestamp):
        return x.date().isoformat()
    return x


# ---- the world: every candidate's decided weights and the account's prices --------------------------------------------

class World:
    def __init__(self):
        t0 = time.time()
        # trend-sleeve/014 (and 007 through it): the base, TAT, ADAPTIVE, LOGVOL and their legs
        self.r14 = _load("run_014", STUDIES / "trend-sleeve/014-adaptive-trend" / "src" / "run.py")
        self.R7 = self.r14.r007()
        self.w14 = self.r14.World()
        self.w14.decided = {}
        w7, A = self.w14.w7, self.r14.A
        self.w7, self.A = w7, A
        cal = w7.cal
        T = lambda d: S.prefixed(d, "T")  # noqa: E731
        dec = {"BASE": T(w7.decided["BASE"]), "TAT": T(w7.decided["TAT-NDXDIP-MACRO"]),
               "ADAPTIVE": T(self.r14.adaptive_decided(self.w14, A.DEFAULTS)), "LOGVOL": T(self.r14.adaptive_decided(self.w14, self.r14.LOGVOL))}
        sp = self.R7.C21.index_price(self.w14.spx, cal)
        on = A.band_state(w7.levels["TMF"].dropna(), 200, A.DEFAULTS["tmf_band"])
        d = A.decided(A.machine(sp, **A.DEFAULTS)["fund"], on).rename(columns={"FUND": "UPRO"}).reindex(cal)
        d["CASH"] = d["CASH"].fillna(1.0)
        dec["ADAPTIVE_SPX"] = T(d.fillna(0.0))
        t0 = tick("world: 007 and 014", t0)
        # trend-sleeve/012: MED44 (CASH before the Nasdaq series, as that study pads it)
        r12 = _load("rules_012", STUDIES / "trend-sleeve/012-public-rules-vs-sleeve" / "src" / "rules.py")
        px = load_prices(["SPYSIM", "QQQSIM", "TQQQSIM"])
        q = px["QQQSIM"].dropna()
        m = r12.github("MED44", qqq=q, tqqq=px["TQQQSIM"].reindex(q.index), spy=px["SPYSIM"].reindex(q.index), nfci=store.read("indicator", "NFCI").dropna())
        dec["MED44"] = T(m)
        # trend-sleeve/005: Aroon (A_FULL_SITE on ^NDX; the same spec on ^GSPC into UPRO, SPXU off, for SYN_SPX)
        c5 = _load("core_005", STUDIES / "trend-sleeve/005-aroon-vs-sma200" / "src" / "core.py")
        tick5 = list(dict.fromkeys([*c5.META["datasets"]["tickers"],
                                    *yaml.safe_load((STUDIES / "trend-sleeve/004-sleeve-signal-upgrades" / "meta.yaml").read_text())["datasets"]["tickers"]]))
        px5 = load_prices(tick5)
        cal5 = px5["SPYSIM"].dropna().index
        lv5 = c5.leg_levels(px5)
        close = {s: store.bars(s, provider="yfinance")["c"] for s in ("^NDX", "^GSPC")}
        spec = c5.RULES["A_FULL_SITE"]
        dec["AROON"] = S.prefixed(c5.rule_weights(c5.index_price(close["^NDX"], cal5), cal5, spec), "A")
        dec["AROON_SPX"] = S.prefixed(c5.rule_weights(c5.index_price(close["^GSPC"], cal5), cal5, {**spec, "sig": "SPX", "on": "UPRO", "off": "SPXU"}), "A")
        t0 = tick("world: 012 and 005", t0)
        # portfolio/002 (composer/001, return-stacking/000): the core funds, the two panels and the M4UX (last: composer/001's load closes the store)
        self.c002 = _load("core_002", STUDIES / "portfolio/002-core-plus-m4ux" / "src" / "core.py")
        self.r002 = _load("run_002", STUDIES / "portfolio/002-core-plus-m4ux" / "src" / "run.py", core=self.c002)
        self.r002.load()
        G = self.r002.G
        self.G = G
        t0 = tick("world: 002", t0)
        self.dec = dec
        self.m4ux = {tag: S.prefixed(G[tag]["W"], "M") for tag in ("long", "real")}
        legsT, legsA = S.prefixed(w7.levels, "T"), S.prefixed(lv5, "A")
        self.prices, self.rf = {}, {}
        for tag in ("long", "real"):
            op, cl = G[tag]["prices"]
            idx = cl.index
            other = pd.concat([legsT, legsA], axis=1)
            other = other.reindex(other.index.union(idx)).ffill(limit=3).reindex(idx)   # a session of composer/001's panel missing from SPYSIM's carries the last close (at most 3)
            mcols = ["TQQQ", "PSQ", "ZROZ", "BIL"]
            C = pd.concat([cl[list(CORE)], S.prefixed(cl[mcols], "M"), other], axis=1)
            O = pd.concat([op[list(CORE)], S.prefixed(op[mcols], "M"), other], axis=1)
            self.prices[tag], self.rf[tag] = (O, C), G[tag]["P"].rf
        # SYN_SPX: the slice alone on SPYSIM's calendar (no core: T-bills stand in and hold nothing at target 1)
        idx = cal[cal >= SYN_SPX]
        other = pd.concat([legsT, legsA], axis=1).reindex(idx)
        self.prices["spx"], self.rf["spx"] = (other, other), w7.levels["CASH"].pct_change().reindex(idx).fillna(0.0)
        self.legs = {"T": legsT, "A": legsA}

    def decided(self, cand: str, panel: str) -> pd.DataFrame:
        return self.m4ux["long" if panel in ("long", "spx") else panel] if cand == "M4UX" else self.dec[cand]


def run(w: World, cand: str, target: float, panel: str = "long", *, start=None, end=END, delay: int = ACC["delay"], cost_mult: float = 1.0,
        tax: float | None = None, contrib: float | None = None, exec_: str | None = None, core: dict | None = None):
    O, C = w.prices[panel]
    lo = start if start is not None else {"long": LONG, "real": REAL, "spx": SYN_SPX}[panel]
    W = S.held(w.decided(cand, panel), C.index, delay=delay, off=OFF[cand])
    core = core or (CORE if panel != "spx" else {"T:CASH": 1.0})
    return simulate_account(core, W, O, C, target=target, transfer=ACC["transfer"], band=ACC["band"],
                            contrib=ACC["contrib"] if contrib is None else contrib, contrib_mode=ACC["contrib_mode"], core_band=ACC["core_band"],
                            exec=exec_ or ACC["exec"], cost=ACC["cost"] * cost_mult, min_change=ACC["min_change"],
                            tax_rate=ACC["tax_rate"] if tax is None else tax, initial=ACC["initial"], start=lo, end=end)


def st(w: World, res, panel: str) -> dict:
    return w.c002.stats(res, w.rf[panel])


def p_over(w: World, a: pd.Series, b: pd.Series) -> dict:
    C18 = w.R7.C18
    d = C18.log_diff_monthly(a, b)
    return {"p": float(C18.p_beats(d, paths=TEST["bootstrap"]["paths"], block=TEST["bootstrap"]["mean_block_months"], seed=TEST["bootstrap"]["seed"])),
            "gap_log": C18.delta_annual(d), "months": int(len(d))}


# ---- the blocks ---------------------------------------------------------------------------------------------------

def objective_block(w: World) -> tuple[dict, dict]:
    """The 14 accounts on LONG and REAL, and the stress runs clause (c) and the robustness read: rows keyed `cand|weight`."""
    rows, keep = {}, {}
    for tw in WEIGHTS:
        runs = {}
        for c in CANDS:
            runs[c] = {"long": run(w, c, tw), "real": run(w, c, tw, "real"), "cost2": run(w, c, tw, cost_mult=2), "cost3": run(w, c, tw, cost_mult=3),
                       "d2": run(w, c, tw, delay=ACC["delay"] + 1), "tax0": run(w, c, tw, tax=0.0), "tax225": run(w, c, tw, tax=ROB["tax"][1]),
                       "real_pre": run(w, c, tw, "real", tax=0.0)}
            for d in WIN["entry_dates"]:
                runs[c][f"from_{d}"] = run(w, c, tw, "real" if pd.Timestamp(str(d)) >= REAL else "long", start=pd.Timestamp(str(d)))
            print(f"  {c}|{tw}", file=sys.stderr, flush=True)
        stats = {c: {k: st(w, r, "real" if k.startswith("real") or (k.startswith("from_") and pd.Timestamp(k[5:]) >= REAL) else "long") for k, r in rr.items()} for c, rr in runs.items()}
        ref = stats[REF]
        for c in CANDS:
            s_ = stats[c]
            row = {"cagr_long": s_["long"]["cagr"], "irr_long": s_["long"]["irr"], "mdd_long": s_["long"]["max_dd"], "sharpe_long": s_["long"]["sharpe"],
                   "worst_year_long": s_["long"]["worst_year"], "tax_total_long": s_["long"]["tax_total"], "final_long": s_["long"]["final"],
                   "cagr_real": s_["real"]["cagr"], "irr_real": s_["real"]["irr"], "mdd_real": s_["real"]["max_dd"], "sharpe_real": s_["real"]["sharpe"],
                   "cagr_pre_long": s_["tax0"]["cagr"], "cagr_tax225_long": s_["tax225"]["cagr"], "cagr_cost3_long": s_["cost3"]["cagr"], "cagr_d2_long": s_["d2"]["cagr"],
                   "mdd_d2_long": s_["d2"]["max_dd"], "share_max_long": s_["long"]["share_max"],
                   "entry": {k[5:]: {"cagr": v["cagr"], "mdd": v["max_dd"]} for k, v in s_.items() if k.startswith("from_")},
                   "crashes": {k: S.crash_return(runs[c]["long"].net.unit, a, b) for k, (a, b) in CRASHES.items()}}
            if c != REF:
                row |= {"p_long": p_over(w, runs[c]["long"].net.unit, runs[REF]["long"].net.unit)["p"],
                        "p_real": p_over(w, runs[c]["real"].net.unit, runs[REF]["real"].net.unit)["p"],
                        "gap_long": s_["long"]["cagr"] - ref["long"]["cagr"], "gap_real": s_["real"]["cagr"] - ref["real"]["cagr"],
                        "gap_cost2": s_["cost2"]["cagr"] - ref["cost2"]["cagr"], "gap_cost3": s_["cost3"]["cagr"] - ref["cost3"]["cagr"],
                        "gap_d2": s_["d2"]["cagr"] - ref["d2"]["cagr"], "gap_tax0": s_["tax0"]["cagr"] - ref["tax0"]["cagr"],
                        "gap_tax225": s_["tax225"]["cagr"] - ref["tax225"]["cagr"],
                        "gap_entry": {k[5:]: s_[k]["cagr"] - ref[k]["cagr"] for k in s_ if k.startswith("from_")}}
                row |= S.admissible(row)
            rows[f"{c}|{tw}"] = row
            keep[f"{c}|{tw}"] = {"long": runs[c]["long"].net.unit, "real": runs[c]["real"].net.unit, "real_pre": runs[c]["real_pre"].net.unit,
                                 "share": runs[c]["long"].net.share}
    return {"rows": rows, "decision": S.decide(rows)}, keep


def slice_block(w: World) -> tuple[dict, dict]:
    """The slice alone (target 1, no contribution): SYN_NDX from 1987 for the seven, SYN_SPX from 1962 for the S&P rules and the 1962-85 era as its own run."""
    out, keep = {"SYN_NDX": {}, "SYN_SPX": {}, "1962-85": {}}, {}
    for c in CANDS:
        r = run(w, c, 1.0, start=SYN_NDX, contrib=0.0, core={"T:CASH": 1.0})   # no core before 1988: T-bills stand in and hold nothing at target 1
        s_ = st(w, r, "long")
        out["SYN_NDX"][c] = {"cagr": s_["cagr"], "mdd": s_["max_dd"], "sharpe": s_["sharpe"], "worst_year": s_["worst_year"],
                             "crashes": {k: S.crash_return(r.net.unit, a, b) for k, (a, b) in CRASHES.items()}}
        keep[c] = r.net.unit
    cash = w.w7.levels["CASH"]
    for c in ("BASE", "ADAPTIVE_SPX", "AROON_SPX"):
        for tag, end in (("SYN_SPX", END), ("1962-85", ERAS["1962-85"][1])):
            s_ = st(w, run(w, c, 1.0, "spx", end=end, contrib=0.0), "spx")
            out[tag][c] = {"cagr": s_["cagr"], "mdd": s_["max_dd"], "sharpe": s_["sharpe"]}
    a, b = ERAS["1962-85"]
    x = cash.loc[a:b].dropna()
    out["1962-85"]["TBILL"] = {"cagr": float((x.iloc[-1] / x.iloc[0]) ** (252 / (len(x) - 1)) - 1)}
    return out, keep


def mc_block(w: World) -> dict:
    """Joint stationary bootstrap of the core alone and each slice alone (after tax, LONG, no contribution) on the same rows and seed."""
    core = run(w, REF, 0.0, contrib=0.0).net.unit.pct_change()
    sl = {c: run(w, c, 1.0, contrib=0.0).net.unit.pct_change() for c in CANDS}
    rows = pd.concat([core, *sl.values()], axis=1).dropna().index
    L = MC["years"] * 252
    frames = {c: joint_bootstrap(core.loc[rows], sl[c].loc[rows], shares=WEIGHTS, years=MC["years"], paths=MC["paths"], block=MC["block"], band=MC["band"],
                                 initial=MC["initial"], contrib=MC["contrib"], every=MC["every"], seed=MC["seed"]) for c in CANDS}
    out = {}
    for c in CANDS:
        for tw in WEIGHTS:
            fc, fr = (frames[k][frames[k]["share"] == tw].reset_index(drop=True) for k in (c, REF))
            out[f"{c}|{tw}"] = S.mc_read(fc, fr, floor=TH["mdd_floor"], initial=MC["initial"], contrib=MC["contrib"], every=MC["every"], L=L)
    out["_rows"] = [str(rows[0].date()), str(rows[-1].date()), len(rows)]
    return out


def overfit_block(w: World, keep: dict, dec: dict) -> tuple[dict, dict]:
    """The PBO of the 14 accounts on REAL before tax, and the seven gates on the winner's (ADAPTIVE at 30% with no winner) daily difference over the M4UX at the same weight."""
    keys = [f"{c}|{tw}" for tw in WEIGHTS for c in CANDS]
    mat = np.column_stack([keep[k]["real_pre"].pct_change().fillna(0.0).to_numpy() for k in keys])
    p = pbo(mat, ROB["pbo"]["blocks"])
    key = dec["key"] if not dec["kept_reference"] else "ADAPTIVE|0.3"
    cand, tw = key.split("|")
    tw = float(tw)
    C17 = w.R7.C17
    eq = C17.diff_equity(keep[key]["real_pre"], keep[f"{REF}|{tw}"]["real_pre"])
    rerun = lambda m: C17.diff_equity(run(w, cand, tw, "real", tax=0.0, cost_mult=m).net.unit, run(w, REF, tw, "real", tax=0.0, cost_mult=m).net.unit)  # noqa: E731
    cfg = {k: v for k, v in VALIDATION.items() if k in GATE_KEYS}
    g = run_gates(eq, config=cfg, seed=SEED, rerun=rerun, pbo_returns=mat)
    rets = eq.pct_change().dropna()
    gates = {"of": key, "passes": {k: bool(v) for k, v in g["passes"].items()}, "required_passed": int(sum(bool(g["passes"].get(k, False)) for k in REQUIRED)),
             "required": list(REQUIRED), "dsr_p_family": float(g["gates"]["dsr"]["p_value_family"]), "n_family": int(g["gates"]["dsr"]["n_trials_family"]),
             "dsr_p_at_n": {str(n): float(dsr(rets, n)["p_value"]) for n in VALIDATION["dsr_also_at_n"]},
             "walk_forward": [int(g["gates"]["walk_forward"]["positive_windows"]), int(g["gates"]["walk_forward"]["n_windows"])],
             "bootstrap_ci": [float(g["gates"]["bootstrap"]["ci_low"]), float(g["gates"]["bootstrap"]["ci_high"])]}
    return {"pbo": float(p["pbo"]), "n_configs": len(keys), "blocks": int(p["n_blocks"]), "columns": keys}, gates


def identities(w: World) -> dict:
    out = {}
    R7, r14 = w.R7, w.r14
    # 1. the base in portfolio/000's FINAL through 007's ruler P equals portfolio/000
    mom = store.read("factor", "MOM") / 100
    S13, *_ = R7.R13.build(w.w7.px, mom)
    w.w14.funds, _ = R7.R15.extended(S13.funds, w.w7.px, R7.R15.META["costs"]["er"]["JPFP"])
    pm = r14.p_ruler(w.w14, "1999-12-31")
    hb = R7.head(pm.curves("BASE|1", R7.C20.compose(r14.held(pm, w.w14, "BASE"), R7.BASE_F, 0.20)).net, pm.cash)
    d0 = json.loads((STUDIES / "portfolio/000-return-stacking-final-portfolio" / "results" / "summary.json").read_text())["portfolio"]["FINAL"]["headline_net"]
    tol = META["integrity"]["FINAL_base_is_000"]["tolerance"]
    diff = max(abs(hb["cagr"] - d0["cagr"]), abs(hb["max_drawdown"] - d0["max_drawdown"]))
    out["FINAL_base_is_000"] = {"cagr": hb["cagr"], "mdd": hb["max_drawdown"], "cited": [d0["cagr"], d0["max_drawdown"]], "abs_diff": diff, "ok": diff <= tol}
    # 2. the M4UX at 30% with portfolio/002's exact account equals portfolio/002
    d2 = {(r["key"], r["panel"]): r for r in json.loads((STUDIES / "portfolio/002-core-plus-m4ux" / "results" / "summary.json").read_text())["configs"]}
    tol = META["integrity"]["M4UX_is_002"]["tolerance"]
    a2 = w.c002.ACCOUNT
    rows = {}
    for tag in ("long", "real"):
        O, C = w.prices[tag]
        res = simulate_account(CORE, w.m4ux[tag], O, C, target=0.30, transfer=a2["transfer"], band=a2["band"], contrib=a2["contrib"], contrib_mode=a2["contrib_mode"],
                               core_band=a2["core_band"], exec=a2["exec"], cost=a2["cost"], min_change=a2["min_change"], tax_rate=a2["tax_rate"], initial=a2["initial"],
                               start=w.G[tag]["start"], end=w.c002.END)
        s_ = st(w, res, tag)
        want = d2["S|0.3", tag]
        rows[tag] = {k: {"this": s_[k], "002": want[k], "abs_diff": abs(s_[k] - want[k])} for k in ("irr", "cagr", "max_dd")}
    out["M4UX_is_002"] = rows | {"ok": all(v["abs_diff"] <= tol for r in rows.values() for v in r.values())}
    # 3. the core drift
    res = run(w, REF, 0.0, cost_mult=0.0, tax=0.0, contrib=0.0)
    bh = w.c002.buy_and_hold(w.G["funds"], res.net.equity.index)
    rel = float((res.net.equity / bh - 1).abs().max())
    out["core_drift"] = {"max_rel_diff": rel, "ok": rel <= META["integrity"]["core_drift"]["tolerance"]}
    # 4. the rows of every candidate's decided weights add up to 1
    sums = {c: float((w.decided(c, p).sum(axis=1) - 1).abs().max()) for c in (*CANDS, "ADAPTIVE_SPX", "AROON_SPX") for p in (("long", "real") if c == REF else ("long",))}
    out["weights_sum"] = {"max_abs_diff": max(sums.values()), "ok": max(sums.values()) <= 1e-9}
    # 5. no look-ahead in ADAPTIVE (study trend-sleeve/014's check, 12 cuts)
    A, cal, full = w.A, w.w7.cal, w.r14.adaptive_decided(w.w14, w.A.DEFAULTS)
    rng = np.random.default_rng(SEED)
    lo = cal.get_loc(cal[cal >= LONG][0])
    changed = 0
    for c in sorted(rng.integers(lo, len(cal) - 1, 12)):
        t = cal[c]
        nd = R7.C21.index_price(w.w14.ndx.loc[:t], cal[: c + 1])
        on = A.band_state(w.w7.levels["TMF"].loc[:t].dropna(), 200, A.DEFAULTS["tmf_band"])
        d = A.decided(A.machine(nd, **A.DEFAULTS)["fund"], on).rename(columns={"FUND": "TQQQ"}).reindex(cal[: c + 1])
        d["CASH"] = d["CASH"].fillna(1.0)
        changed += int((d.fillna(0.0) - full.iloc[: c + 1]).abs().to_numpy().max() > 1e-12)
    out["no_look_ahead"] = {"cuts": 12, "changed": changed, "ok": changed == 0}
    bad = [k for k, v in out.items() if not v["ok"]]
    if bad:
        raise RuntimeError(f"integrity checks failed: {bad}: {json.dumps(plain({k: out[k] for k in bad}))}")
    return out


def post_hoc(w: World, keep: dict, obj: dict) -> dict:
    """Not registered, descriptive only: the winner against every other admissible account at the same weight (paired P on LONG and REAL, after tax)."""
    dec = obj["decision"]
    if dec["kept_reference"]:
        return {}
    win, tw = dec["key"], dec["key"].split("|")[1]
    out = {}
    for k in dec["admissible"]:
        if k != win and k.endswith(f"|{tw}"):
            out[k] = {"long": p_over(w, keep[win]["long"], keep[k]["long"]), "real": p_over(w, keep[win]["real"], keep[k]["real"])}
    return {"winner": win, "against": out}


# ---- the run ------------------------------------------------------------------------------------------------------

def main_run() -> tuple[dict, dict]:
    t0 = time.time()
    w = World()
    t0 = tick("world", t0)
    s: dict = {"slug": META["slug"], "seed": SEED, "family": META["family"], "n_trials": META["n_trials"], "thresholds": TH, "reference": REF}
    s["identities"] = identities(w)
    t0 = tick("identities", t0)
    s["objective"], keep = objective_block(w)
    t0 = tick("objective", t0)
    s["slice"], skeep = slice_block(w)
    s["eras_spx"] = {k: v["cagr"] for k, v in s["slice"]["1962-85"].items()}
    t0 = tick("slice", t0)
    s["mc"] = mc_block(w)
    t0 = tick("monte carlo", t0)
    s["pbo"], s["gates"] = overfit_block(w, keep, s["objective"]["decision"])
    t0 = tick("overfit", t0)
    s["hypotheses"] = S.verdicts(s)
    s["post_hoc"] = post_hoc(w, keep, s["objective"])
    s["windows"] = {"long": [str(keep[f"{REF}|0.2"]["long"].index[i].date()) for i in (0, -1)], "real": [str(keep[f"{REF}|0.2"]["real"].index[i].date()) for i in (0, -1)]}
    return plain(s), {"keep": keep, "slice": skeep}


# ---- tables and figures -------------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "n/a" if x is None else f"{100 * x:.{d}f}%"


def pp(x, d: int = 2) -> str:
    return "n/a" if x is None else f"{100 * x:+.{d}f}"


def tb(rows: list[dict]) -> str:
    return markdown_table(rows, list(dict.fromkeys(k for r in rows for k in r)))


def tables(s: dict) -> str:
    o = s["objective"]
    rows = o["rows"]
    dec = o["decision"]
    keys = [f"{c}|{tw}" for tw in WEIGHTS for c in CANDS]
    out = ["# portfolio/006 tables\n", f"Generated by src/run.py from results/summary.json. LONG {s['windows']['long'][0]} to {s['windows']['long'][1]}, REAL {s['windows']['real'][0]} to {s['windows']['real'][1]}.\n"]
    out.append("## Hypotheses\n\n" + tb([{"hypothesis": k, "holds": v} for k, v in s["hypotheses"].items()]) + "\n")
    out.append(f"## Decision\n\nWinner: **{dec['winner']} at {dec['weight']:.0%}** (kept reference: {dec['kept_reference']}); admissible pairs: {', '.join(dec['admissible']) or 'none'}.\n")
    out.append("## The 14 accounts (after the single 15% tax, 5 bps, D+1 close)\n\n" + tb([
        {"account": k, "CAGR LONG": pc(rows[k]["cagr_long"]), "IRR LONG": pc(rows[k]["irr_long"]), "max DD LONG": pc(rows[k]["mdd_long"]), "Sharpe LONG": f"{rows[k]['sharpe_long']:.2f}",
         "worst year": pc(rows[k]["worst_year_long"]), "CAGR REAL": pc(rows[k]["cagr_real"]), "max DD REAL": pc(rows[k]["mdd_real"]),
         "gap vs M4UX LONG (pp)": pp(rows[k].get("gap_long")), "P LONG": "n/a" if rows[k].get("p_long") is None else f"{rows[k]['p_long']:.3f}",
         "(a) DD": rows[k].get("a_drawdown", ""), "(b) P": rows[k].get("b_p", ""), "(c) gaps": rows[k].get("c_gap", ""), "admissible": rows[k].get("admissible", "reference")}
        for k in keys]) + "\n")
    out.append("## Clause (c) and the stress gaps over the M4UX at the same weight (CAGR points)\n\n" + tb([
        {"account": k, "REAL": pp(rows[k]["gap_real"]), "cost 2x": pp(rows[k]["gap_cost2"]), "cost 3x": pp(rows[k]["gap_cost3"]), "D+2": pp(rows[k]["gap_d2"]),
         "tax 0%": pp(rows[k]["gap_tax0"]), "tax 22.5%": pp(rows[k]["gap_tax225"]), "P REAL": f"{rows[k]['p_real']:.3f}",
         **{f"from {d}": pp(v) for d, v in rows[k]["gap_entry"].items()}} for k in keys if not k.startswith(REF)]) + "\n")
    out.append("## Crashes (return of the account over the S&P 500's peak-to-trough window, LONG run)\n\n" + tb([
        {"account": k, **{e: pc(v) for e, v in rows[k]["crashes"].items()}} for k in keys]) + "\n")
    out.append("## Bootstrap (5,000 paths of 20 years, mean block 63 sessions, 10k USD + 1k USD every 21 sessions)\n\n" + tb([
        {"account": k, "P(max DD >= -55%)": f"{s['mc'][k]['p_mdd_ok']:.3f}", "median max DD": pc(s["mc"][k]["mdd_median"]), "5th pct max DD": pc(s["mc"][k]["mdd_p5"]),
         "median IRR": pc(s["mc"][k]["irr_median"]), "5th pct IRR": pc(s["mc"][k]["irr_p5"]), "P(beats M4UX)": f"{s['mc'][k]['p_beats_ref']:.3f}",
         "P(beats core)": f"{s['mc'][k]['p_beats_core']:.3f}"} for k in keys]) + f"\n\nRows: {s['mc']['_rows'][0]} to {s['mc']['_rows'][1]} ({s['mc']['_rows'][2]} sessions).\n")
    sl = s["slice"]
    out.append("## The slice alone (target 1, no contribution, after tax)\n\n" + tb([
        {"slice": c, "panel": tag, "CAGR": pc(v["cagr"]), "max DD": pc(v.get("mdd")), "Sharpe": "n/a" if v.get("sharpe") is None else f"{v['sharpe']:.2f}"}
        for tag in ("SYN_NDX", "SYN_SPX", "1962-85") for c, v in sl[tag].items()]) + "\n")
    out.append("## Slice alone in the crashes (SYN_NDX)\n\n" + tb([{"slice": c, **{e: pc(x) for e, x in v["crashes"].items()}} for c, v in sl["SYN_NDX"].items()]) + "\n")
    g = s["gates"]
    out.append(f"## Overfit\n\nPBO of the {s['pbo']['n_configs']} accounts on REAL before tax ({s['pbo']['blocks']} blocks): {s['pbo']['pbo']:.3f}.\n\n"
               f"Gates on {g['of']}'s daily difference over the M4UX before tax (REAL): {g['required_passed']} of {len(g['required'])} required pass; "
               + ", ".join(f"{k} {'passes' if v else 'fails'}" for k, v in g["passes"].items())
               + f". DSR p at the family's n ({g['n_family']:,}): {g['dsr_p_family']:.3f}; at n = 14: {g['dsr_p_at_n']['14']:.3f}. Walk-forward {g['walk_forward'][0]} of {g['walk_forward'][1]}; "
               f"bootstrap interval of the Sharpe [{g['bootstrap_ci'][0]:.2f}, {g['bootstrap_ci'][1]:.2f}].\n")
    ph = s.get("post_hoc") or {}
    if ph:
        out.append(f"## Post hoc (not registered): {ph['winner']} against the other admissible accounts at its weight\n\n" + tb([
            {"against": k, "P LONG": f"{v['long']['p']:.3f}", "gap LONG (log, pp)": pp(v["long"]["gap_log"]), "P REAL": f"{v['real']['p']:.3f}", "gap REAL (log, pp)": pp(v["real"]["gap_log"])}
            for k, v in ph["against"].items()]) + "\n")
    i = s["identities"]
    out.append("## Integrity\n\n" + tb([
        {"check": "FINAL_base_is_000", "result": f"abs diff {i['FINAL_base_is_000']['abs_diff']:.2e}", "ok": i["FINAL_base_is_000"]["ok"]},
        {"check": "M4UX_is_002", "result": f"max abs diff {max(v['abs_diff'] for t in ('long', 'real') for v in i['M4UX_is_002'][t].values()):.2e}", "ok": i["M4UX_is_002"]["ok"]},
        {"check": "core_drift", "result": f"max rel diff {i['core_drift']['max_rel_diff']:.2e}", "ok": i["core_drift"]["ok"]},
        {"check": "weights_sum", "result": f"max abs diff {i['weights_sum']['max_abs_diff']:.2e}", "ok": i["weights_sum"]["ok"]},
        {"check": "no_look_ahead", "result": f"{i['no_look_ahead']['changed']} of {i['no_look_ahead']['cuts']} cuts changed", "ok": i["no_look_ahead"]["ok"]}]) + "\n")
    return "\n".join(out)


def figures(s: dict, art: dict) -> None:
    ASSETS.mkdir(exist_ok=True)
    keep = art["keep"]
    dec = s["objective"]["decision"]
    tw = dec["weight"]
    names = [f"{c}|{tw}" for c in CANDS]
    eq = pd.DataFrame({k.replace("|", " at "): keep[k]["long"] for k in names})
    sub = f"Core 55 GDE / 45 RSST + the slice at {tw:.0%}, after the single 15% tax, 5 bps, D+1 close, 10k USD + 1k USD a month (time-weighted), LONG"
    charts.save(charts.line(eq, title="Value of one unit of the account, by slice", subtitle=sub + ", log scale", log=True, benchmark=f"{REF} at {tw}", dashes=True), ASSETS / "fig01-equity-long.png")
    charts.save(charts.line(eq / eq.cummax() - 1, title="Drawdown of the account, by slice", subtitle=sub, percent=True, benchmark=f"{REF} at {tw}", dashes=True), ASSETS / "fig02-drawdown-long.png")
    rows = s["objective"]["rows"]
    pts = pd.DataFrame([{"account": k.replace("|", " at "), "max drawdown": rows[k]["mdd_long"], "CAGR": rows[k]["cagr_long"]} for k in rows])
    charts.save(charts.scatter(pts, x="max drawdown", y="CAGR", label="account", title="CAGR against maximum drawdown, the 14 accounts (LONG)",
                               subtitle="After tax; the objective keeps the accounts right of -55% with P 0.95 over the M4UX"), ASSETS / "fig03-cagr-vs-drawdown.png")


def write(s: dict, art: dict | None) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    (RESULTS / "tables.md").write_text(tables(s))
    if art is not None:
        try:
            figures(s, art)
        except Exception as e:     # kaleido needs Chrome: the numbers are written either way
            print(f"figures skipped: {e}", file=sys.stderr)


if __name__ == "__main__":
    if "--tables" in sys.argv:
        s = json.loads((RESULTS / "summary.json").read_text())
        (RESULTS / "tables.md").write_text(tables(s))
    else:
        s, art = main_run()
        write(s, art)
        d = s["objective"]["decision"]
        print(json.dumps({"decision": d, "hypotheses": s["hypotheses"]}, indent=1))
