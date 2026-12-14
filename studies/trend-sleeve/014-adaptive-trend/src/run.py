"""Study trend-sleeve/014: the Adaptive Trend rule of u/No-State5924 (r/TQQQ, 2026-12-14) rebuilt, taken apart, moved around and put in the slice's place.

`uv run python studies/trend-sleeve/014-adaptive-trend/src/run.py` writes results/ and assets/ and prints the verdicts (`--tables` rewrites tables.md from summary.json). Bars, windows,
costs, the 751 configurations and the family come from meta.yaml, committed before the first run. The rule and the author's account are `adaptive.py`. The rulers S and P, the base
slice, TAT-NDXDIP-MACRO, the site's synthetic 3x fund and the swap rule are study trend-sleeve/007's (its run.py and core.py, loaded from their files, never copied and never edited;
they load studies return-stacking/004, portfolio/000 and trend-sleeve/001 to /006). Nothing here writes to the database. The figures need Chrome through kaleido: run it in a
`systemd-run --user --scope` or an ordinary terminal.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
import warnings
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive as A  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.validation.bootstrap import stationary_indices  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.pbo import pbo  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402

META, STUDY = A.meta(), A.STUDY
STUDIES = STUDY.parents[1]
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
BARS, WIN, MC, VALIDATION, SEED = META["bars"], META["windows"], META["monte_carlo"], META["validation"], META["seed"]
PAGE_BP = META["costs"]["page_bps"] / 10_000
COST = META["costs"]["base_bps"] / 10_000
RULE = META["decision_rule"]["thresholds"]
TEST = META["tests"]
PANELS = META["panels"]
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
SLICE_W = 0.20
ADDENDUM = yaml.safe_load((STUDY / "addendum.yaml").read_text())
LOGVOL = {**A.DEFAULTS, "vol_log": True}
H1_RULE_CELLS = ("full_open", "full_late", "syn_ndx", "syn_spx")
CONTROLS = ("BASE", "TAT-NDXDIP-MACRO", "TQQQ_BH")
DIAG_P = ("NO_TMF", "NO_DIP", "NO_SIZE")       # diagnostics in ruler P (counted among the 751, not candidates)
P_ERAS = {"2000-09": ("2000-01-01", "2009-12-31"), "2010-26": ("2010-01-01", None)}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


@cache
def r007():
    """Study trend-sleeve/007's run.py (its World, rulers, controls and helpers) under another module name; it imports its own `core`."""
    spec = importlib.util.spec_from_file_location("run_007", STUDIES / "trend-sleeve/007-tqqq-dipbuy-shield" / "src" / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.ndarray):
        return _plain(o.tolist())
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, pd.Timestamp):
        return str(o.date())
    return o


# ---- the panels of the author's convention ----------------------------------------------------------------------------

def _legs(sym: str) -> pd.DataFrame:
    """The close-to-close, overnight and intraday returns of a fund from its bars (the open on the adjusted scale), as study trend-sleeve/007's `page_real`."""
    b = store.bars(sym, provider="yfinance")[["o", "c", "adj_c"]].dropna()
    adj = b["adj_c"]
    o = b["o"] * b["adj_c"] / b["c"]
    prev = adj.shift()
    out = pd.DataFrame({"r": adj / prev - 1, "gap": o / prev - 1, "intra": adj / o - 1}).fillna(0.0)
    out["level"] = adj
    return out


class Panel:
    """One panel: the sessions, the signal close (with its whole history), the fund's and TMF's returns, the TMF level the TMF state reads, cash, and the fill."""

    def __init__(self, name: str, sig: pd.Series, fund: pd.DataFrame, tmf: pd.DataFrame, tmf_level: pd.Series, cash: pd.Series, fill: str, hold_warmup: bool = False):
        self.name, self.fill, self.hold_warmup = name, fill, hold_warmup
        self.idx = fund.index
        self.sig = sig.dropna()
        self.sig = self.sig[self.sig > 0]
        self.fund = fund
        self.tmf = tmf.reindex(self.idx).fillna(0.0)
        self.tmf_level = tmf_level.dropna()
        self.cash = cash.reindex(self.idx).fillna(0.0)

    def decided(self, cfgs: list[dict]) -> tuple[np.ndarray, np.ndarray]:
        """The fund weight and the TMF weight decided at each close of the panel's sessions, one column per configuration."""
        cfgs = [{**c, "hold_warmup": self.hold_warmup} for c in cfgs]
        P = len(cfgs)
        m = A.machine_panel(np.repeat(self.sig.to_numpy(float)[:, None], P, axis=1), cfgs)["fund"]
        fund = pd.DataFrame(m, self.sig.index).reindex(self.sig.index.union(self.idx)).ffill().reindex(self.idx).fillna(0.0).to_numpy()
        bands = np.array([c["tmf_band"] for c in cfgs])
        on = A.band_state_panel(np.repeat(self.tmf_level.to_numpy(float)[:, None], P, axis=1), 200, bands)
        on = pd.DataFrame(on, self.tmf_level.index).reindex(self.tmf_level.index.union(self.idx)).ffill().reindex(self.idx).fillna(0.0).to_numpy()
        use = np.array([float(c["use_tmf"]) for c in cfgs])
        return fund, (1 - fund) * on * use

    def returns(self, cfgs: list[dict] | None, *, start=None, end=None, delay: int = 1, drift: bool = False, bp: float = PAGE_BP, fill: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
        """The daily returns (sessions x configurations) in the author's convention and the fund weights decided; `cfgs` None is the fund held."""
        fill = fill or self.fill
        if cfgs is None:
            fund = np.ones((len(self.idx), 1))
            tmf = np.zeros_like(fund)
            cols = ["HOLD"]
        else:
            fund, tmf = self.decided(cfgs)
            cols = list(range(len(cfgs)))
        sel = (self.idx >= pd.Timestamp(str(start or self.idx[0]))) & (self.idx <= pd.Timestamp(str(end or self.idx[-1])))
        W = np.stack([fund[sel], tmf[sel]], axis=-1)
        T = int(sel.sum())
        rc = np.repeat(self.cash.to_numpy()[sel][:, None], W.shape[1], axis=1)
        if fill == "open":
            G = np.stack([np.repeat(self.fund["gap"].to_numpy()[sel][:, None], W.shape[1], 1), np.repeat(self.tmf["gap"].to_numpy()[sel][:, None], W.shape[1], 1)], -1)
            I = np.stack([np.repeat(self.fund["intra"].to_numpy()[sel][:, None], W.shape[1], 1), np.repeat(self.tmf["intra"].to_numpy()[sel][:, None], W.shape[1], 1)], -1)
            out = A.account(W, None, rc, fill="open", delay=delay, bp=bp, drift=drift, gap=G, intra=I)
        else:
            Rr = np.stack([np.repeat(self.fund["r"].to_numpy()[sel][:, None], W.shape[1], 1), np.repeat(self.tmf["r"].to_numpy()[sel][:, None], W.shape[1], 1)], -1)
            out = A.account(W, Rr, rc, fill="close", delay=delay, bp=bp, drift=drift)
        idx = self.idx[sel]
        assert out.shape == (T, len(cols))
        return pd.DataFrame(out, idx, cols), pd.DataFrame(fund[sel], idx, cols)


def irx_cash(irx: pd.Series, idx: pd.DatetimeIndex) -> pd.Series:
    """The previous session's ^IRX (carried forward) over 252, the page's cash."""
    rf = irx.reindex(irx.index.union(idx)).ffill().reindex(idx) / 100
    return (rf.shift().fillna(0.0) / A.PPY)


def close_frame(level: pd.Series, idx: pd.DatetimeIndex) -> pd.DataFrame:
    lv = level.dropna()
    x = lv.reindex(lv.index.union(idx)).ffill().reindex(idx)
    r = x.pct_change().fillna(0.0)
    return pd.DataFrame({"r": r, "gap": 0.0, "intra": r, "level": x})


class World:
    """The panels of the author's convention and study trend-sleeve/007's world (the rulers' legs, the base and TAT-NDXDIP-MACRO)."""

    def __init__(self):
        R7 = r007()
        self.w7 = R7.World()
        self.C = R7.C
        p3 = R7.C13.load_003()
        tm = load_prices(["TMF", "TMFSIM"])
        self.tmf_leg = p3.splice(tm["TMF"].dropna(), p3.less_er(tm["TMFSIM"].dropna().pct_change(), 0.0))
        self.w7.levels["TMF"] = self.tmf_leg.reindex(self.tmf_leg.index.union(self.w7.levels.index)).ffill().reindex(self.w7.levels.index)
        irx = store.bars("^IRX", provider="yfinance")["c"]
        ndx = store.bars("^NDX", provider="yfinance")["c"].dropna()
        spx = store.bars("^GSPC", provider="yfinance")["c"].dropna()
        self.ndx, self.spx, self.irx = ndx[ndx > 0], spx[spx > 0], irx
        tq, tmf, upro = _legs("TQQQ"), _legs("TMF"), _legs("UPRO")
        real = PANELS["REAL"]
        tq = tq.loc[str(real["from"]):str(real["to"])]
        self.real = Panel("REAL", self.ndx, tq, tmf, tmf["level"], irx_cash(irx, tq.index), "open")
        ru = PANELS["REAL_UPRO"]
        up = upro.loc[str(ru["from"]):str(ru["to"])]
        self.real_upro = Panel("REAL_UPRO", self.spx, up, tmf, tmf["level"], irx_cash(irx, up.index), "open")
        nd = self.ndx.loc[str(PANELS["SYN_NDX"]["from"]):]
        syn = self.C.page_synthetic(nd, irx)
        fund = pd.DataFrame({"r": syn["fund"], "gap": 0.0, "intra": syn["fund"]})
        self.syn_ndx = Panel("SYN_NDX", self.ndx, fund, close_frame(self.tmf_leg, nd.index), self.tmf_leg, syn["cash"], "close", hold_warmup=True)
        sx = self.spx.loc[str(PANELS["SYN_SPX"]["from"]):]
        uplev = self.w7.levels["UPRO"].dropna()
        sx = sx.loc[:uplev.index[-1]]
        self.syn_spx = Panel("SYN_SPX", self.spx, close_frame(uplev, sx.index), close_frame(self.tmf_leg, sx.index), self.tmf_leg, irx_cash(irx, sx.index), "close")
        self.end_sim = str(min(self.tmf_leg.index[-1], uplev.index[-1]).date())

    def panel(self, name: str) -> Panel:
        return {"REAL": self.real, "REAL_UPRO": self.real_upro, "SYN_NDX": self.syn_ndx, "SYN_SPX": self.syn_spx}[name]


# ---- A: the replication -------------------------------------------------------------------------------------------

def run_cell(w: World, spec: dict, override: dict | None = None) -> dict:
    p = w.panel(spec["panel"])
    rule = spec["rule"]
    cfg = None if rule == "HOLD" else ([A.DEFAULTS] if rule == "FULL" else [A.ablations()[rule]])
    if override is not None:
        cfg = [override]
    fill = spec.get("fill")
    kw = {"start": spec.get("from"), "end": spec.get("to")}
    if fill == "late":
        r, f = p.returns(cfg, delay=2, **kw)
    elif fill == "next_close":
        r, f = p.returns(cfg, fill="close", **kw)
    else:
        r, f = p.returns(cfg, **kw)
    s = A.stats(r.iloc[:, 0])
    s["trades"] = A.trades_per_year(f.iloc[:, 0]) if cfg is not None else 0.0
    return s


def judge(spec: dict, got: dict, tol: dict) -> dict:
    out = {"panel": spec["panel"], "rule": spec["rule"], "fill": spec.get("fill", PANELS[spec["panel"]]["fill"]), "window": [got["start"], got["end"]], "ok": True}
    for k, t in (("cagr", tol["cagr"]), ("mdd", tol["mdd"]), ("trades", tol["trades"])):
        if k in spec:
            d = got[k] - spec[k]
            out[k] = {"post": spec[k], "rebuilt": got[k], "diff": d, "within": bool(abs(d) <= t + 1e-12)}
            out["ok"] &= out[k]["within"]
    return out


def replication_block(w: World) -> dict:
    tol = BARS["h1"]["tol"]
    post = {k: judge(v, run_cell(w, v), tol) for k, v in BARS["h1"]["post"].items()}
    comments = {k: judge(v, run_cell(w, v), tol) | {"who": v["who"]} for k, v in BARS["h1"]["comments"].items()}
    r_free, _ = w.real.returns([A.DEFAULTS])
    r_drift, _ = w.real.returns([A.DEFAULTS], drift=True)
    r0, _ = w.real.returns([A.DEFAULTS], bp=0.0)
    return {"post": post, "comments": comments, "n_ok": int(sum(c["ok"] for c in post.values())), "n": len(post),
            "half_state": {"held": A.stats(r_free.iloc[:, 0]), "drift": A.stats(r_drift.iloc[:, 0])}, "zero_cost": A.stats(r0.iloc[:, 0])}


# ---- B: the ablation, C: the robustness, D: the eras and the overfit ------------------------------------------------

def ablation_block(w: World) -> dict:
    names = ["FULL", *A.ABLATIONS]
    cfgs = [A.DEFAULTS, *A.ablations().values()]
    out = {}
    for pn, kw in (("REAL", {}), ("REAL_next_close", {"fill": "close"}), ("SYN_NDX", {}), ("SYN_SPX", {})):
        p = w.panel(pn.split("_next")[0] if pn.startswith("REAL") else pn)
        r, f = p.returns(cfgs, **kw)
        hold, _ = p.returns(None, **kw)
        out[pn] = {n: {**A.stats(r[i]), "trades": A.trades_per_year(f[i])} for i, n in enumerate(names)}
        out[pn]["HOLD"] = A.stats(hold["HOLD"])
    return out


def configs_block(w: World) -> tuple[dict, pd.DataFrame, dict]:
    """The 28 one-at-a-time moves and the 729 grid cells on the real TQQQ and SYN_NDX (and the grid on SYN_NDX before 2010); returns the summary, the grid table and the SYN_NDX
    grid's daily returns for the PBO."""
    oat, grid = A.oat(), A.factorial()
    centre = A.cell_name(A.DEFAULTS)
    out: dict = {"oat": {}, "grid": {}}
    rows = []
    keep = {}
    for pn in ("REAL", "SYN_NDX"):
        p = w.panel(pn)
        ro, _ = p.returns(list(oat.values()))
        r0, _ = p.returns([A.DEFAULTS])
        base = A.stats(r0.iloc[:, 0])["cagr"]
        st = {k: A.stats(ro[i]) for i, k in enumerate(oat)}
        ratios = np.array([st[k]["cagr"] / base for k in oat])
        out["oat"][pn] = {"base_cagr": base, "cells": st, "ratio_median": float(np.median(ratios)), "ratio_worst": float(ratios.min()),
                          "worst": list(oat)[int(ratios.argmin())], "mdd_range": [float(min(s["mdd"] for s in st.values())), float(max(s["mdd"] for s in st.values()))]}
        rg, _ = p.returns(list(grid.values()))
        keep[pn] = rg
        cg = {k: A.stats(rg[i]) for i, k in enumerate(grid)}
        cagr = pd.Series({k: v["cagr"] for k, v in cg.items()})
        out["grid"][pn] = {"rank": int(cagr.rank(ascending=False, method="min")[centre]), "n": len(cagr), "median_cagr": float(cagr.median()), "best": cagr.idxmax(),
                           "best_cagr": float(cagr.max()), "worst_cagr": float(cagr.min()), "centre_cagr": float(cagr[centre]),
                           "share_above_hold": None}
        for k, v in cg.items():
            rows.append({"panel": pn, "cell": k, "cagr": v["cagr"], "mdd": v["mdd"]})
    pre = WIN["PRE2010"]
    p = w.syn_ndx
    rg = keep["SYN_NDX"].loc[str(pre[0]):str(pre[1])]
    cagr = pd.Series({k: A.stats(rg[i])["cagr"] for i, k in enumerate(grid)})
    out["grid"]["SYN_NDX_PRE2010"] = {"rank": int(cagr.rank(ascending=False, method="min")[centre]), "n": len(cagr), "median_cagr": float(cagr.median()), "best": cagr.idxmax(),
                                      "best_cagr": float(cagr.max()), "centre_cagr": float(cagr[centre])}
    for i, k in enumerate(grid):
        rows.append({"panel": "SYN_NDX_PRE2010", "cell": k, "cagr": float(cagr[k]), "mdd": A.stats(rg[i])["mdd"]})
    hold_real = A.stats(w.real.returns(None)[0]["HOLD"])["cagr"]
    real_c = pd.Series({r["cell"]: r["cagr"] for r in rows if r["panel"] == "REAL"})
    out["grid"]["REAL"]["share_above_hold"] = float((real_c > hold_real).mean())
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pb = pbo(keep["SYN_NDX"].to_numpy(), BARS["h5"]["blocks"])
        pb_real = pbo(keep["REAL"].to_numpy(), BARS["h5"]["blocks"])
    out["pbo"] = {"SYN_NDX": {k: pb[k] for k in ("pbo", "n_blocks", "n_combinations")}, "REAL": {k: pb_real[k] for k in ("pbo", "n_blocks", "n_combinations")}}
    return out, pd.DataFrame(rows), keep


def eras_block(w: World) -> dict:
    out = {}
    for pn, eras in (("SYN_NDX", WIN["ERAS_NDX"]), ("SYN_SPX", WIN["ERAS_SPX"]), ("REAL", {"2010-26": [None, None]})):
        p = w.panel(pn)
        out[pn] = {}
        for era, (a, b) in eras.items():
            r, _ = p.returns([A.DEFAULTS], start=a, end=b)
            h, _ = p.returns(None, start=a, end=b)
            c = p.cash.loc[r.index[0]:r.index[-1]]
            out[pn][era] = {"rule": A.stats(r.iloc[:, 0]), "hold": A.stats(h["HOLD"]), "tbills": A.stats(c)}
    return out


# ---- E: the Monte Carlo ---------------------------------------------------------------------------------------------

def mc_sample(w: World, u: str) -> pd.DataFrame:
    p = w.syn_ndx if u == "NDX" else w.syn_spx
    start = "1986-01-02" if u == "NDX" else "1962-01-02"
    sig = p.sig.reindex(p.sig.index.union(p.idx)).ffill().reindex(p.idx)
    tl = p.tmf_level.reindex(p.tmf_level.index.union(p.idx)).ffill().reindex(p.idx)
    df = pd.DataFrame({"idx": sig.pct_change(), "fund": p.fund["r"], "tmf": tl.pct_change(), "cash": p.cash}).loc[start:w.end_sim].dropna()
    return df


def mc_block(w: World) -> dict:
    T = MC["warmup"] + MC["years"] * A.PPY
    out = {}
    for u in ("NDX", "SPX"):
        S = mc_sample(w, u).to_numpy()
        seeds = np.random.SeedSequence(MC["seed"]).spawn(MC["paths"] // MC["chunk"])
        res = {"rule_cagr": [], "rule_mdd": [], "hold_cagr": [], "hold_mdd": []}
        for sd in seeds:
            rng = np.random.default_rng(sd)
            ix = np.stack([stationary_indices(len(S), T, MC["mean_block"], rng) for _ in range(MC["chunk"])], axis=1)
            X = S[ix]                                                            # T x paths x 4
            lvl = np.cumprod(1 + X[:, :, 0], axis=0)
            tl = np.cumprod(1 + X[:, :, 2], axis=0)
            cfgs = [A.DEFAULTS] * MC["chunk"]
            fund = A.machine_panel(lvl, cfgs)["fund"]
            on = A.band_state_panel(tl, 200, A.DEFAULTS["tmf_band"])
            W = np.stack([fund, (1 - fund) * on], axis=-1)
            r = A.account(W, X[:, :, [1, 2]], X[:, :, 3], fill="close", delay=1, bp=PAGE_BP)[MC["warmup"]:]
            a, b = A.path_stats(r), A.path_stats(X[MC["warmup"]:, :, 1])
            res["rule_cagr"].append(a["cagr"]), res["rule_mdd"].append(a["mdd"]), res["hold_cagr"].append(b["cagr"]), res["hold_mdd"].append(b["mdd"])
        res = {k: np.concatenate(v) for k, v in res.items()}
        q = lambda x: {f"p{k}": float(np.percentile(x, k)) for k in (5, 25, 50, 75, 95)}  # noqa: E731
        out[u] = {"paths": int(len(res["rule_cagr"])), "p_mdd_shallower": float((res["rule_mdd"] > res["hold_mdd"]).mean()), "p_cagr_higher": float((res["rule_cagr"] > res["hold_cagr"]).mean()),
                  "rule_cagr": q(res["rule_cagr"]), "hold_cagr": q(res["hold_cagr"]), "rule_mdd": q(res["rule_mdd"]), "hold_mdd": q(res["hold_mdd"]),
                  "p_rule_mdd_worse_than_50": float((res["rule_mdd"] < -0.5).mean()), "sample": [str(mc_sample(w, u).index[0].date()), str(mc_sample(w, u).index[-1].date())]}
        out[u]["_raw"] = res
    return out


# ---- F: the rulers S and P and the decision --------------------------------------------------------------------------

def adaptive_decided(w: World, cfg: dict) -> pd.DataFrame:
    """The rule's decided weights on study trend-sleeve/007's calendar (TQQQ, TMF, CASH), decided on the ^NDX close and the TMF leg; CASH before the ^NDX exists."""
    cal = w.w7.cal
    nd = r007().C21.index_price(w.ndx, cal)
    fund = A.machine(nd, **cfg)["fund"]
    tl = w.w7.levels["TMF"].dropna()
    on = A.band_state(tl, 200, cfg["tmf_band"])
    d = A.decided(fund, on, use_tmf=bool(cfg["use_tmf"])).rename(columns={"FUND": "TQQQ"}).reindex(cal)
    d["CASH"] = d["CASH"].fillna(1.0)
    return d.fillna(0.0)


def held(R, w: World, name: str, lag: int = 1) -> pd.DataFrame:
    if name in w.decided:
        return r007().C21.held_weights(w.decided[name], R.idx, "CASH", lag)
    return r007().held(R, w.w7, name, lag)


def s_ruler(w: World, tag: str, start: str, end: str | None = None):
    R7 = r007()
    return R7.Ruler(tag, R7.C21.frame(w.w7.levels, (*R7.SLICE_COLS, "TMF"), start, end))


def p_ruler(w: World, start: str, end: str | None = None, tag: str = "P"):
    R7 = r007()
    f = R7.cut(w.funds[["SPY", "TBILL", "RSST", "JPFP", "GDE", "UPRO", "IEF"]], start, end)
    for leg in ("QQQ", "TQQQ", "ZROZ", "TMF"):
        x = w.w7.levels[leg].reindex(f.index)
        if x.isna().any():
            raise ValueError(f"the leg {leg} has gaps on the sessions of study portfolio/000's funds ({int(x.isna().sum())} sessions): check the series dates in meta.yaml")
        f[leg] = x / x.iloc[0]
    return R7.Ruler(tag, f, "P")


def gap_stats(a: pd.Series, b: pd.Series) -> dict:
    C18 = r007().C18
    d = C18.log_diff_monthly(a, b)
    return {"gap": C18.delta_annual(d), "p": C18.p_beats(d, paths=TEST["bootstrap"]["paths"], block=TEST["bootstrap"]["mean_block_months"], seed=SEED), "months": int(len(d))}


def gates_of(eq: pd.Series, rerun, mat: np.ndarray) -> dict:
    cfg = {k: v for k, v in VALIDATION.items() if k in GATE_KEYS}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = run_gates(eq, config=cfg, seed=SEED, rerun=rerun, pbo_returns=mat)
    required = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
    rets = eq.dropna().pct_change().dropna()
    return {"passes": {k: bool(v) for k, v in g["passes"].items()}, "required_passed": int(sum(required.values())), "overall_pass": all(required.values()),
            "dsr_p_at_n": {str(n): float(dsr(rets, n)["p_value"]) for n in VALIDATION["dsr_also_at_n"]},
            "detail": {"pbo": float(g["gates"]["pbo"]["pbo"]), "pbo_configs": int(g["gates"]["pbo"]["n_configs"]), "dsr_p_family": float(g["gates"]["dsr"]["p_value_family"]),
                       "n_family": int(g["gates"]["dsr"]["n_trials_family"]), "walk_forward": [int(g["gates"]["walk_forward"]["positive_windows"]), int(g["gates"]["walk_forward"]["n_windows"])],
                       "bootstrap_ci": [float(g["gates"]["bootstrap"]["ci_low"]), float(g["gates"]["bootstrap"]["ci_high"])],
                       "cost_stress": {k: float(v) for k, v in g["gates"]["cost_stress"]["sharpe_by_multiplier"].items()}}}


def ruler_rows(R, w: World, names, *, lag: int = 1, compose: bool) -> tuple[dict, dict]:
    R7 = r007()
    wts = {n: (R7.C20.compose(held(R, w, n, lag), R7.BASE_F, SLICE_W) if compose else held(R, w, n, lag)) for n in names}
    cs = {n: R.curves(f"{n}|{lag}", wts[n]) for n in names}
    hb = R7.head(cs["BASE"].after_tax, R.cash)
    rows = {}
    for n in names:
        h = R7.head(cs[n].after_tax, R.cash)
        hp = R7.head(cs[n].gross, R.cash)
        row = {"cagr": h["cagr"], "mdd": h["max_drawdown"], "sharpe": h["sharpe"], "cagr_pre": hp["cagr"], "mdd_pre": hp["max_drawdown"], "multiple": float(cs[n].after_tax.iloc[-1] / cs[n].after_tax.iloc[0])}
        if n != "BASE":
            row["vs_base"] = gap_stats(cs[n].after_tax, cs["BASE"].after_tax)
            row["delta_mdd"] = h["max_drawdown"] - hb["max_drawdown"]
        if n not in ("TAT-NDXDIP-MACRO", "BASE") and "TAT-NDXDIP-MACRO" in cs:
            row["vs_tat"] = gap_stats(cs[n].after_tax, cs["TAT-NDXDIP-MACRO"].after_tax)
            row["delta_mdd_tat"] = h["max_drawdown"] - R7.head(cs["TAT-NDXDIP-MACRO"].after_tax, R.cash)["max_drawdown"]
        rows[n] = row
    return {"window": [str(R.idx[0].date()), str(R.idx[-1].date())], "rows": rows}, {"wts": wts, "cs": cs}


def decision_block(w: World, R, variants: list[str]) -> dict:
    """ADAPTIVE against the base in ruler P: the headline rows, the seven gates on the daily difference before tax (the PBO over the base, ADAPTIVE and its 34 variants), the swap rule."""
    R7 = r007()
    names = ["BASE", *CONTROLS[1:], "ADAPTIVE", *DIAG_P]
    blk, c = ruler_rows(R, w, names, compose=True)
    wv = {n: R7.C20.compose(held(R, w, n), R7.BASE_F, SLICE_W) for n in variants}
    pbo_cols = ["BASE", "ADAPTIVE", *variants]
    gross = {n: (c["cs"][n] if n in c["cs"] else R.curves(f"{n}|1", wv[n])).gross for n in pbo_cols}
    mat = np.column_stack([gross[n].pct_change().fillna(0.0).to_numpy() for n in pbo_cols])
    cand = "ADAPTIVE"
    g = gates_of(R7.C17.diff_equity(c["cs"][cand].gross, c["cs"]["BASE"].gross),
                 lambda m: R7.C17.diff_equity(R.pre(f"{cand}|1", c["wts"][cand], cost=COST * m), R.pre("BASE|1", c["wts"]["BASE"], cost=COST * m)), mat)
    row = blk["rows"][cand]
    d = R7.C21.decide({"p_cagr": row["vs_base"]["p"], "gates": {k: g["passes"][k] for k in RULE["gates"]}, "mdd_gap": row["delta_mdd"]}, RULE)
    stress = {f"{m}x": R7.head(R.curves(f"{cand}|1", c["wts"][cand], cost=COST * m).after_tax, R.cash)["cagr"] - R7.head(R.curves("BASE|1", c["wts"]["BASE"], cost=COST * m).after_tax, R.cash)["cagr"] for m in (2, 3)}
    blk["gates"], blk["decision"], blk["cost_gap"], blk["pbo_columns"] = g, d, stress, pbo_cols
    blk["_curves"] = {n: c["cs"][n].after_tax for n in ["BASE", *CONTROLS[1:], "ADAPTIVE"]}
    C21 = R7.C21
    at = {n: c["cs"][n].after_tax for n in ("BASE", "TAT-NDXDIP-MACRO", "ADAPTIVE")}
    blk["eras"] = {era: {n: C21.era_cagr(at[n], a, b) for n in at} for era, (a, b) in P_ERAS.items()}
    blk["last12"] = {ref: float(np.expm1(R7.C18.log_diff_monthly(at["ADAPTIVE"], at[ref])[-12:].sum())) for ref in ("BASE", "TAT-NDXDIP-MACRO")}
    return blk


def rulers_block(w: World, t0: float) -> tuple[dict, float]:
    R7 = r007()
    variants = {**{k: v for k, v in A.ablations().items()}, **A.oat()}
    w.decided = {"ADAPTIVE": adaptive_decided(w, A.DEFAULTS)}
    for k, v in variants.items():
        w.decided[k] = adaptive_decided(w, v)
    mom = store.read("factor", "MOM") / 100
    S13, *_ = R7.R13.build(w.w7.px, mom)
    w.funds, _ = R7.R15.extended(S13.funds, w.w7.px, R7.R15.META["costs"]["er"]["JPFP"])
    t0 = tick("rulers: decided", t0)
    out: dict = {"S": {}, "P": {}}
    s_names = ["BASE", "TAT-NDXDIP-MACRO", "TQQQ_BH", "ADAPTIVE", "NO_TMF", "NO_DIP", "NO_SIZE"]
    for tag, start in (("MAIN", str(WIN["MAIN"]["from"])), ("NA", "1986-11-03"), ("E1", "2010-02-11")):
        blk, c = ruler_rows(s_ruler(w, f"S|{tag}", start), w, s_names, compose=False)
        out["S"][tag] = blk
        if tag == "NA":
            out["_s_curves"] = {n: c["cs"][n].after_tax for n in s_names}
    t0 = tick("rulers: S", t0)
    p_main = p_ruler(w, str(WIN["MAIN"]["from"]), None, "P|MAIN")
    w.p_main = p_main
    out["P"]["MAIN"] = decision_block(w, p_main, list(variants))
    t0 = tick("rulers: P decision", t0)
    out["P"]["D2"], _ = ruler_rows(p_main, w, ["BASE", *CONTROLS[1:], "ADAPTIVE"], lag=2, compose=True)
    for d in WIN["entry_dates"]:
        out["P"][f"from_{d}"], _ = ruler_rows(p_ruler(w, str(d), None, f"P|{d}"), w, ["BASE", *CONTROLS[1:], "ADAPTIVE"], compose=True)
    t0 = tick("rulers: P robustness", t0)
    return out, t0


# ---- the addendum: LOGVOL -----------------------------------------------------------------------------------------

def addendum_block(w: World) -> dict:
    """The addendum's LOGVOL: the four rule cells of the replication against the author and against the registered rule, and LOGVOL in ruler P on MAIN (reported, not decided)."""
    tol = BARS["h1"]["tol"]
    cells = {k: judge(BARS["h1"]["post"][k], run_cell(w, BARS["h1"]["post"][k], LOGVOL), tol) for k in H1_RULE_CELLS}
    r, f = w.real.returns([LOGVOL])
    w.decided["LOGVOL"] = adaptive_decided(w, LOGVOL)
    blk, _ = ruler_rows(w.p_main, w, ["BASE", "TAT-NDXDIP-MACRO", "ADAPTIVE", "LOGVOL"], compose=True)
    lv = blk["rows"]["LOGVOL"]
    clauses = {"p_cagr": lv["vs_base"]["p"] >= RULE["p_cagr_min"], "drawdown": lv["delta_mdd"] >= -RULE["mdd_worse_max"]}
    return {"cells": cells, "trades": A.trades_per_year(f.iloc[:, 0]), "p_main": blk, "clauses_i_iii": clauses}


# ---- integrity -----------------------------------------------------------------------------------------------------

def identities(w: World, s: dict) -> dict:
    d015 = json.loads((STUDIES / "portfolio/000-return-stacking-final-portfolio" / "results" / "summary.json").read_text())["portfolio"]["FINAL"]["headline_net"]
    R7 = r007()
    hb = R7.head(w.p_main.curves("BASE|1", R7.C20.compose(held(w.p_main, w, "BASE"), R7.BASE_F, SLICE_W)).net, w.p_main.cash)    # the net curve (no final liquidation), as study trend-sleeve/007
    b = {"cagr": hb["cagr"], "mdd": hb["max_drawdown"]}
    hold = s["replication"]["post"]["bh_tqqq"]
    out = {"FINAL_base_is_015": {"cagr": {"this": b["cagr"], "015": d015["cagr"], "abs_diff": abs(b["cagr"] - d015["cagr"])},
                                 "mdd": {"this": b["mdd"], "015": d015["max_drawdown"], "abs_diff": abs(b["mdd"] - d015["max_drawdown"])}},
           "bh_is_post": {"cagr_diff": hold["cagr"]["diff"], "mdd_diff": hold["mdd"]["diff"], "ok": abs(hold["cagr"]["diff"]) <= 0.0005 and abs(hold["mdd"]["diff"]) <= 0.0005}}
    ws = [w.decided[n] for n in w.decided]
    out["weights_sum"] = {"max_abs_diff": float(max((x.sum(axis=1) - 1).abs().max() for x in ws)), "rules": len(ws)}
    rng = np.random.default_rng(SEED)
    full = adaptive_decided(w, A.DEFAULTS)
    cal = full.index
    lo = cal.get_loc(cal[cal >= pd.Timestamp("2000-01-03")][0])
    changed = 0
    cuts = sorted(rng.integers(lo, len(cal) - 1, 12))
    for c in cuts:
        t = cal[c]
        nd = r007().C21.index_price(w.ndx.loc[:t], cal[: c + 1])
        fund = A.machine(nd, **A.DEFAULTS)["fund"]
        on = A.band_state(w.w7.levels["TMF"].loc[:t].dropna(), 200, A.DEFAULTS["tmf_band"])
        d = A.decided(fund, on).rename(columns={"FUND": "TQQQ"}).reindex(cal[: c + 1])
        d["CASH"] = d["CASH"].fillna(1.0)
        changed += int((d.fillna(0.0) - full.iloc[: c + 1]).abs().to_numpy().max() > 1e-12)
    out["no_look_ahead"] = {"cuts": len(cuts), "changed": changed}
    return out


# ---- the hypotheses -----------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    h: dict = {}
    rep = s["replication"]
    need = int(np.ceil(0.75 * rep["n"]))
    h["H1"] = {"pass": rep["n_ok"] >= need, "n_ok": rep["n_ok"], "n": rep["n"], "failed": [k for k, v in rep["post"].items() if not v["ok"]]}
    b = BARS["h2"]
    ab = s["ablation"]
    sign = {}
    for pn in ("REAL", "SYN_NDX"):
        a = ab[pn]
        sign[pn] = {"dip_cost": a["FULL"]["cagr"] - a["NO_DIP"]["cagr"], "size_mdd": a["FULL"]["mdd"] - a["NO_SIZE"]["mdd"], "tmf_cost": a["FULL"]["cagr"] - a["NO_TMF"]["cagr"]}
    h["H2"] = {"pass": sign["REAL"]["dip_cost"] >= b["dip_cagr_min"] and sign["REAL"]["size_mdd"] >= b["size_mdd_min"] and sign["SYN_NDX"]["dip_cost"] > 0 and sign["SYN_NDX"]["size_mdd"] > 0
               and sign["REAL"]["tmf_cost"] >= b["tmf_cagr_min"], **sign}
    o = s["configs"]["oat"]
    b3 = BARS["h3"]
    h["H3"] = {"pass": all(o[p]["ratio_median"] >= b3["median_min"] and o[p]["ratio_worst"] >= b3["worst_min"] for p in ("REAL", "SYN_NDX")),
               **{p: {"median": o[p]["ratio_median"], "worst": o[p]["ratio_worst"], "worst_move": o[p]["worst"]} for p in ("REAL", "SYN_NDX")}}
    e = s["eras"]
    sp = e["SYN_SPX"][BARS["h4"]["era"]]
    nd = {k: v["rule"]["cagr"] - v["hold"]["cagr"] for k, v in e["SYN_NDX"].items()}
    h["H4"] = {"pass": sp["rule"]["cagr"] < sp["tbills"]["cagr"] and all(v > 0 for v in nd.values()), "spx_1962_85_rule": sp["rule"]["cagr"], "spx_1962_85_tbills": sp["tbills"]["cagr"],
               "spx_1962_85_hold": sp["hold"]["cagr"], "ndx_gap_by_era": nd}
    pb = s["configs"]["pbo"]["SYN_NDX"]["pbo"]
    h["H5"] = {"pass": pb < BARS["h5"]["pbo_max"], "pbo": pb, "pbo_real": s["configs"]["pbo"]["REAL"]["pbo"]}
    g = s["configs"]["grid"]
    top = BARS["h6"]["top_share"]
    real_top = g["REAL"]["rank"] <= top * g["REAL"]["n"]
    pre_top = g["SYN_NDX_PRE2010"]["rank"] <= top * g["SYN_NDX_PRE2010"]["n"]
    h["H6"] = {"pass": real_top and not pre_top, "rank_real": g["REAL"]["rank"], "rank_pre2010": g["SYN_NDX_PRE2010"]["rank"], "rank_syn_ndx": g["SYN_NDX"]["rank"], "n": g["REAL"]["n"]}
    p = s["rulers"]["P"]["MAIN"]
    ad = p["rows"]["ADAPTIVE"]
    h["H7"] = {"pass": (not p["decision"]["swap"]) and ad["vs_tat"]["p"] < BARS["h7"]["p_vs_tat_max"], "swap": p["decision"]["swap"], "failed": p["decision"].get("failed"),
               "p_vs_base": ad["vs_base"]["p"], "gap_vs_base": ad["vs_base"]["gap"], "delta_mdd": ad["delta_mdd"], "p_vs_tat": ad["vs_tat"]["p"], "gap_vs_tat": ad["vs_tat"]["gap"]}
    m = s["mc"]
    b8 = BARS["h8"]
    h["H8"] = {"pass": m["NDX"]["p_mdd_shallower"] >= b8["ndx"]["mdd_min"] and m["NDX"]["p_cagr_higher"] >= b8["ndx"]["cagr_min"]
               and m["SPX"]["p_mdd_shallower"] >= b8["spx"]["mdd_min"] and m["SPX"]["p_cagr_higher"] < b8["spx"]["cagr_max"],
               **{u: {"mdd": m[u]["p_mdd_shallower"], "cagr": m[u]["p_cagr_higher"]} for u in ("NDX", "SPX")}}
    f, l = rep["post"]["full_open"]["cagr"]["rebuilt"], rep["post"]["full_late"]["cagr"]["rebuilt"]
    fm, lm = rep["post"]["full_open"]["mdd"]["rebuilt"], rep["post"]["full_late"]["mdd"]["rebuilt"]
    h["H9"] = {"pass": f - l >= BARS["h9"]["cagr_cost_min"] and lm < fm, "cost": f - l, "mdd_on_time": fm, "mdd_late": lm}
    rep_cells = rep["post"]
    ad = s["addendum"]["cells"]
    mean_full = float(np.mean([abs(rep_cells[k]["cagr"]["diff"]) for k in H1_RULE_CELLS]))
    mean_log = float(np.mean([abs(ad[k]["cagr"]["diff"]) for k in H1_RULE_CELLS]))
    h["H10"] = {"pass": all(ad[k]["ok"] for k in H1_RULE_CELLS) and mean_log < mean_full, "mean_abs_gap_logvol": mean_log, "mean_abs_gap_registered": mean_full,
                "failed": [k for k in H1_RULE_CELLS if not ad[k]["ok"]]}
    return h


def run() -> tuple[dict, dict]:
    t0 = time.time()
    w = World()
    t0 = tick("world", t0)
    s: dict = {"data": {"end_bars": str(w.real.idx[-1].date()), "end_sim": w.end_sim}}
    s["replication"] = replication_block(w)
    t0 = tick("replication", t0)
    s["ablation"] = ablation_block(w)
    t0 = tick("ablation", t0)
    s["configs"], grid_rows, _ = configs_block(w)
    t0 = tick("configs", t0)
    s["eras"] = eras_block(w)
    t0 = tick("eras", t0)
    s["mc"] = mc_block(w)
    raw = {u: s["mc"][u].pop("_raw") for u in ("NDX", "SPX")}
    t0 = tick("monte carlo", t0)
    s["rulers"], t0 = rulers_block(w, t0)
    curves = {"P": s["rulers"]["P"]["MAIN"].pop("_curves"), "S_NA": s["rulers"].pop("_s_curves")}
    s["addendum"] = addendum_block(w)
    t0 = tick("addendum", t0)
    s["identities"] = identities(w, s)
    s["trials"] = {"factorial": len(A.factorial()), "oat_new": 16, "ablations": len(A.ABLATIONS), "addendum": ADDENDUM["n_trials"], "counted": 751 + ADDENDUM["n_trials"],
                   "registered": META["n_trials"] + ADDENDUM["n_trials"]}
    s = _plain(s)
    s["hypotheses"] = _plain(hypotheses(s))
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    tick("summary", t0)
    real_r, _ = w.real.returns([A.DEFAULTS, A.ablations()["NO_DIP"], A.ablations()["NO_SIZE"]])
    real_h, _ = w.real.returns(None)
    return s, {"grid": grid_rows, "mc": raw, "curves": curves, "real": pd.concat([real_r.set_axis(["FULL", "NO_DIP", "NO_SIZE"], axis=1), real_h], axis=1)}


# ---- tables -------------------------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str | None:
    return None if x is None else f"{100 * x:.{d}f}%"


def pp(x, d: int = 2) -> str | None:
    return None if x is None else f"{100 * x:+.{d}f}"


def tb(rows: list[dict], cols: list[str]) -> str:
    return markdown_table(rows, cols)


def t_replication(s: dict) -> str:
    rows = []
    for grp in ("post", "comments"):
        for k, v in s["replication"][grp].items():
            rows.append({"cell": k, "source": v.get("who", "author"), "panel": v["panel"], "rule": v["rule"], "fill": v["fill"], "window": f"{v['window'][0]} to {v['window'][1]}",
                         "claimed CAGR": pc(v.get("cagr", {}).get("post"), 2), "rebuilt CAGR": pc(v.get("cagr", {}).get("rebuilt"), 2), "diff (pts)": pp(v.get("cagr", {}).get("diff")),
                         "claimed max DD": pc(v.get("mdd", {}).get("post"), 2), "rebuilt max DD": pc(v.get("mdd", {}).get("rebuilt"), 2), "diff DD (pts)": pp(v.get("mdd", {}).get("diff")),
                         "within": "yes" if v["ok"] else "no"})
    t = tb(rows, list(rows[0]))
    h = s["replication"]["half_state"]
    t += f"\n\nThe 50% state held every session: {pc(h['held']['cagr'], 2)} / {pc(h['held']['mdd'], 2)}; left to drift until the target changes: {pc(h['drift']['cagr'], 2)} / {pc(h['drift']['mdd'], 2)}. Zero cost: {pc(s['replication']['zero_cost']['cagr'], 2)}.\n"
    return "### Replication (author's convention)\n\n" + t


def t_ablation(s: dict) -> str:
    out = "### Ablation\n\n"
    for pn, blk in s["ablation"].items():
        rows = [{"rule": n, "CAGR": pc(v["cagr"], 2), "max DD": pc(v["mdd"], 1), "trades/yr": None if "trades" not in v else f"{v['trades']:.1f}", "x of 1": f"{v['multiple']:,.1f}"} for n, v in blk.items()]
        out += f"**{pn}** ({blk['FULL']['start']} to {blk['FULL']['end']})\n\n" + tb(rows, list(rows[0])) + "\n\n"
    return out


def t_oat(s: dict) -> str:
    o = s["configs"]["oat"]
    rows = []
    for k in o["REAL"]["cells"]:
        rows.append({"move": k, "REAL CAGR": pc(o["REAL"]["cells"][k]["cagr"], 1), "REAL / post": f"{o['REAL']['cells'][k]['cagr'] / o['REAL']['base_cagr']:.2f}",
                     "REAL max DD": pc(o["REAL"]["cells"][k]["mdd"], 1), "SYN_NDX CAGR": pc(o["SYN_NDX"]["cells"][k]["cagr"], 1),
                     "SYN_NDX / post": f"{o['SYN_NDX']['cells'][k]['cagr'] / o['SYN_NDX']['base_cagr']:.2f}", "SYN_NDX max DD": pc(o["SYN_NDX"]["cells"][k]["mdd"], 1)})
    return "### One-at-a-time moves\n\n" + tb(rows, list(rows[0])) + "\n"


def t_grid(s: dict) -> str:
    rows = [{"panel": k, "rank of the post's cell": f"{v['rank']} of {v['n']}", "post's cell CAGR": pc(v["centre_cagr"], 1), "median CAGR": pc(v["median_cagr"], 1), "best cell": v["best"],
             "best CAGR": pc(v["best_cagr"], 1)} for k, v in s["configs"]["grid"].items()]
    pb = s["configs"]["pbo"]
    return "### The 729-cell grid\n\n" + tb(rows, list(rows[0])) + f"\n\nPBO (CSCV, 16 blocks, Sharpe): SYN_NDX {pb['SYN_NDX']['pbo']:.3f}, REAL {pb['REAL']['pbo']:.3f}.\n"


def t_eras(s: dict) -> str:
    rows = []
    for pn, eras in s["eras"].items():
        for era, v in eras.items():
            rows.append({"panel": pn, "era": era, "rule CAGR": pc(v["rule"]["cagr"], 1), "rule max DD": pc(v["rule"]["mdd"], 1), "3x held CAGR": pc(v["hold"]["cagr"], 1),
                         "3x held max DD": pc(v["hold"]["mdd"], 1), "T-bills CAGR": pc(v["tbills"]["cagr"], 1)})
    return "### Eras\n\n" + tb(rows, list(rows[0])) + "\n"


def t_mc(s: dict) -> str:
    rows = []
    for u, v in s["mc"].items():
        rows.append({"sample": f"{u} {v['sample'][0]} to {v['sample'][1]}", "paths": v["paths"], "P(shallower max DD)": f"{v['p_mdd_shallower']:.2f}", "P(higher CAGR)": f"{v['p_cagr_higher']:.2f}",
                     "rule CAGR p5 / p50 / p95": f"{pc(v['rule_cagr']['p5'])} / {pc(v['rule_cagr']['p50'])} / {pc(v['rule_cagr']['p95'])}",
                     "3x held CAGR p5 / p50 / p95": f"{pc(v['hold_cagr']['p5'])} / {pc(v['hold_cagr']['p50'])} / {pc(v['hold_cagr']['p95'])}",
                     "rule max DD p50 / p5": f"{pc(v['rule_mdd']['p50'])} / {pc(v['rule_mdd']['p5'])}", "P(rule max DD below -50%)": f"{v['p_rule_mdd_worse_than_50']:.2f}"})
    return "### Monte Carlo (20 years)\n\n" + tb(rows, list(rows[0])) + "\n"


def _ruler_table(blk: dict) -> str:
    rows = []
    for n, v in blk["rows"].items():
        rows.append({"rule": n, "CAGR after tax": pc(v["cagr"], 2), "max DD": pc(v["mdd"], 1), "CAGR before tax": pc(v["cagr_pre"], 2), "gap vs BASE (pts)": pp(v.get("vs_base", {}).get("gap")),
                     "P(above BASE)": None if "vs_base" not in v else f"{v['vs_base']['p']:.3f}", "DD vs BASE (pts)": pp(v.get("delta_mdd"), 1),
                     "gap vs TAT (pts)": pp(v.get("vs_tat", {}).get("gap")), "P(above TAT)": None if "vs_tat" not in v else f"{v['vs_tat']['p']:.3f}"})
    return tb(rows, list(rows[0]))


def t_rulers(s: dict) -> str:
    out = "### Ruler S (the slice alone, after tax)\n\n"
    for tag, blk in s["rulers"]["S"].items():
        out += f"**{tag}** ({blk['window'][0]} to {blk['window'][1]})\n\n" + _ruler_table(blk) + "\n\n"
    out += "### Ruler P (the final portfolio, after tax)\n\n"
    for tag, blk in s["rulers"]["P"].items():
        out += f"**{tag}** ({blk['window'][0]} to {blk['window'][1]})\n\n" + _ruler_table(blk) + "\n\n"
    m = s["rulers"]["P"]["MAIN"]
    g = m["gates"]
    out += (f"Swap rule: {'swap' if m['decision']['swap'] else 'no swap'}; failed: {m['decision'].get('failed')}. Gates passed {g['required_passed']} of {len(REQUIRED)} required: "
            f"{', '.join(k for k, v in g['passes'].items() if v)} pass; {', '.join(k for k, v in g['passes'].items() if not v)} fail. PBO {g['detail']['pbo']:.3f} over {g['detail']['pbo_configs']} columns; "
            f"DSR p {g['detail']['dsr_p_family']:.4f} at n {g['detail']['n_family']:,}; at n 751 {g['dsr_p_at_n']['751']:.4f}, at n 35 {g['dsr_p_at_n']['35']:.4f}; walk-forward {g['detail']['walk_forward'][0]} of {g['detail']['walk_forward'][1]}. "
            f"Gap at 2x and 3x cost: {pp(m['cost_gap']['2x'])} and {pp(m['cost_gap']['3x'])} pts. "
            f"Era CAGR after tax (BASE / TAT / ADAPTIVE): " + "; ".join(f"{e} {pc(v['BASE'])} / {pc(v['TAT-NDXDIP-MACRO'])} / {pc(v['ADAPTIVE'])}" for e, v in m["eras"].items()) +
            f". Last 12 months, ADAPTIVE over BASE {pp(m['last12']['BASE'])} and over TAT {pp(m['last12']['TAT-NDXDIP-MACRO'])} (% of wealth).\n")
    return out


def t_addendum(s: dict) -> str:
    a = s["addendum"]
    rows = [{"cell": k, "claimed CAGR": pc(v["cagr"]["post"], 2), "registered rule": pc(s["replication"]["post"][k]["cagr"]["rebuilt"], 2), "LOGVOL": pc(v["cagr"]["rebuilt"], 2),
             "diff (pts)": pp(v["cagr"]["diff"]), "claimed max DD": pc(v["mdd"]["post"], 2), "LOGVOL max DD": pc(v["mdd"]["rebuilt"], 2), "within": "yes" if v["ok"] else "no"} for k, v in a["cells"].items()]
    return ("### Addendum: LOGVOL (volatility on log returns)\n\n" + tb(rows, list(rows[0])) + f"\n\nTrades a year on the real TQQQ: {a['trades']:.1f}.\n\n**Ruler P, MAIN** "
            f"({a['p_main']['window'][0]} to {a['p_main']['window'][1]})\n\n" + _ruler_table(a["p_main"]) + f"\n\nClauses (i) and (iii) for LOGVOL: {a['clauses_i_iii']} (reported, not decided).\n")


def t_identities(s: dict) -> str:
    i = s["identities"]
    return (f"### Integrity\n\nBASE in P on MAIN against portfolio/000: CAGR diff {i['FINAL_base_is_015']['cagr']['abs_diff']:.2e}, max DD diff {i['FINAL_base_is_015']['mdd']['abs_diff']:.2e}. "
            f"TQQQ held against the post: {pp(i['bh_is_post']['cagr_diff'], 3)} pts CAGR, {pp(i['bh_is_post']['mdd_diff'], 3)} pts max DD. Weights sum to 1 within {i['weights_sum']['max_abs_diff']:.1e} "
            f"({i['weights_sum']['rules']} rules). No look-ahead: {i['no_look_ahead']['changed']} of {i['no_look_ahead']['cuts']} cuts changed an earlier row.\n")


def t_hyp(s: dict) -> str:
    rows = [{"hypothesis": k, "verdict": "holds" if v["pass"] else "falls", "detail": json.dumps({a: b for a, b in v.items() if a != "pass"})[:300]} for k, v in s["hypotheses"].items()]
    return "### Hypotheses\n\n" + tb(rows, list(rows[0])) + "\n"


TABLES = [t_hyp, t_replication, t_ablation, t_oat, t_grid, t_eras, t_mc, t_rulers, t_addendum, t_identities]


def write_tables(s: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "tables.md").write_text("# trend-sleeve/014 tables\n\nGenerated by src/run.py from results/summary.json.\n\n" + "\n".join(t(s) for t in TABLES))


# ---- figures ------------------------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, art: dict) -> None:
    from oq_tools.report import charts
    real = art["real"]
    gr = (1 + real).cumprod() * 10_000
    gr.columns = ["Adaptive Trend", "without the dip-buy", "without the sizing", "TQQQ held"]
    SUB = "the real TQQQ, the author's convention (next open, 10 bps a side, no tax), 2010-02-11 to 2026-12-11"
    _save(charts.line(gr, title="Growth of US$ 10,000: Adaptive Trend, two of its ablations and TQQQ held", subtitle=SUB, benchmark="TQQQ held", dashes=True, log=True, y_title="US$ (log)", x_title="date"), "fig01-growth-real.png")
    dd = 100 * (gr / gr.cummax() - 1)
    _save(charts.line(dd, title="Drawdown from the previous high", subtitle=SUB, benchmark="TQQQ held", dashes=True, y_title="% below the high", x_title="date"), "fig02-drawdowns-real.png")
    o = s["configs"]["oat"]
    rat = pd.DataFrame({p: {k: v["cagr"] / o[p]["base_cagr"] for k, v in o[p]["cells"].items()} for p in ("REAL", "SYN_NDX")})
    rat.columns = ["real TQQQ 2010-26", "synthetic 3x Nasdaq 1985-26"]
    _save(charts.dot(rat, title="CAGR of each one-at-a-time move as a share of the post's setting", subtitle="each of 14 parameters times 0.75 and 1.25; 1.00 is the post's own CAGR", x_title="share of the post's CAGR"), "fig03-oat.png")
    g = art["grid"]
    piv = g.pivot(index="cell", columns="panel", values="cagr")
    sc = pd.DataFrame({"x": 100 * piv["SYN_NDX_PRE2010"], "y": 100 * piv["REAL"], "label": "", "group": "grid cell"})
    centre = A.cell_name(A.DEFAULTS)
    sc.loc[centre, ["label", "group"]] = ["post", "post's cell"]
    _save(charts.scatter(sc.reset_index(drop=True), x="x", y="y", label="label", color="group", title="The 729 grid cells: CAGR before 2010 against CAGR on the real TQQQ",
                         subtitle="x: synthetic 3x Nasdaq, 1986-2009; y: real TQQQ, 2010-02-11 to 2026-12-11; the author's convention", x_title="CAGR 1986-2009 (%)", y_title="CAGR 2010-2026 (%)"), "fig04-grid-before-after-2010.png")
    mc = art["mc"]
    rows = {}
    for u in ("NDX", "SPX"):
        rows[f"{u}: rule"] = np.percentile(100 * mc[u]["rule_cagr"], [5, 25, 50, 75, 95])
        rows[f"{u}: 3x held"] = np.percentile(100 * mc[u]["hold_cagr"], [5, 25, 50, 75, 95])
    q = pd.DataFrame(rows, index=["p5", "p25", "p50", "p75", "p95"]).T
    _save(charts.dot(q, title="Monte Carlo: CAGR percentiles over 5,000 paths of 20 years", subtitle="stationary bootstrap of daily rows, mean block 63 sessions; next close, 10 bps, no tax", x_title="CAGR (%)"), "fig05-monte-carlo.png")
    pc_ = pd.DataFrame(art["curves"]["P"]).dropna()
    pc_ = pc_ / pc_.iloc[0] * 10_000
    _save(charts.line(pc_, title="The final portfolio with each slice, after tax", subtitle="30 RSST / 15 JPFP / 35 GDE / 20 slice, 5 bps, the 15% tax with the final liquidation, from 1999-12-31", benchmark="BASE", dashes=True, log=True, y_title="US$ (log)", x_title="date"), "fig06-portfolio.png")


def main() -> None:
    if "--tables" in sys.argv:
        write_tables(json.loads((RESULTS / "summary.json").read_text()))
        return
    summary, art = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    art["grid"].to_csv(RESULTS / "grid.csv", index=False, float_format="%.6f")
    write_tables(summary)
    if "--no-figures" not in sys.argv:
        figures(summary, art)
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
