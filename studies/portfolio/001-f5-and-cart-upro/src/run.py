"""Study portfolio/001: F5 (35 RSST / 30 GDE / 20 SPMO / 15 AVUV, yearly) against CART-UPRO (40 RSST / 40 GDE / a 20% SMA200 +-2% slice, monthly), the legacy's A / B / C verdict and the search
over the weights of both.

`uv run python studies/portfolio/001-f5-and-cart-upro/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, gates, dates and the family come from meta.yaml, written before the
first run. The *base* runs from 1999-12-31 to the end of the database with study portfolio/000's conventions (RSST without discount, the 15% tax in USD, SPY untaxed); the *parity* version cuts at
the legacy's end (2026-10-26) with the RSST discount of 2 points a year, its main scenario. Study return-stacking/004's code (`Setup`, the bootstraps, the headline) is loaded from its file, not copied.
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

from oq_data import store
from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.gates import REQUIRED, run_gates
from oq_tools.validation.pbo import pbo as pbo_fn
from oq_tools.validation.sharpe import dsr

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C15, C13, R13 = C.load_015(), C.load_013(), C.load_run_013()
C7, P3 = C13.load_007(), C13.load_003()
BARS, VALIDATION, SEED = META["bars"], META["validation"], META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["costs"]["tax_rate"]
BOOT = META["bootstrap"]["cagr"]
INITIAL = C13.INITIAL
PARITY_END = str(META["windows"]["parity_legacy"]["to"])
CW_END = "2026-11-20"   # the end of `cart-upro-weights` (its SPEC), a deviation from the registered parity window, declared in the REPORT
LONG_END = str(META["windows"]["long"]["to"])
LONG_START = str(META["windows"]["long"]["from"])
RSST_PP = META["rsst_scenarios"]
LP = META["legacy_parity"]
TOL = LP["tolerance"]
SEC = META["secondary"]["bootstrap"]
SUB = "5 bps a side, after the 15% tax"
FAMILY_N = trials.family_n(VALIDATION["dsr"]["family"], rows=VALIDATION["dsr"]["ledger_rows"])

# ---- the portfolios --------------------------------------------------------------------------------

F5_W = {"RSST": 0.35, "GDE": 0.30, "SPMO": 0.20, "AVUV": 0.15}
FIXED = {"F5": F5_W, "F5_M": F5_W, "F1": {"RSST": 0.40, "GDE": 0.40, "SPMO": 0.20}, "F3": {"RSST": 0.25, "GDE": 0.25, "SPMO": 0.25, "AVUV": 0.25},
         "F4": {"RSST": 0.30, "GDE": 0.30, "SPMO": 0.25, "AVUV": 0.15}, "CART_NOSLICE": {"RSST": 0.50, "GDE": 0.50}}
YEARLY = ("F5", "F1", "F3", "F4", "F4_PROT")
GRID = C.cart_grid()


def grid_name(rsst: float) -> str:
    """The name of the CART-UPRO cell with `rsst` of RSST (a fraction): CART for 40, CART45 for 45, CG<points> for the others."""
    pts = round(rsst * 100)
    return {40: "CART", 45: "CART45"}.get(pts, f"CG{pts:02d}")


SPLIT = {grid_name(r): (r, g) for r, g in GRID}
GRID_NAMES = [grid_name(r) for r, _ in GRID]
NAMED = ("F5", "CART", "CART45", "CART_NOSLICE", "F4_PROT", "F1", "F3", "F4")
LABEL = {"F5": "F5 (35 RSST / 30 GDE / 20 SPMO / 15 AVUV)", "CART": "CART-UPRO (40 RSST / 40 GDE / 20 slice)", "CART45": "45 RSST / 35 GDE / 20 slice", "SPY": "SPY",
         "CART_NOSLICE": "50 RSST / 50 GDE (no slice)", "F4_PROT": "F4 with SPMO held as IEF when off", "F1": "F1 (40 / 40 / 20 SPMO)", "F3": "F3 (25 each)",
         "F4": "F4 (30 / 30 / 25 / 15)", "F5_M": "F5 rebalanced monthly"}
MARK = {"F5": "F5", "F1": "F1", "F3": "F3", "F4": "F4"}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


class FS(R13.Setup):
    """Study return-stacking/004's `Setup` (the funds, the signal cache, the curve cache) with this study's portfolios."""

    def __init__(self, tag: str, funds: pd.DataFrame, px: pd.DataFrame):
        super().__init__(tag, funds, funds, px, False)

    def sliced(self, start: str) -> "FS":
        f = self.funds.loc[pd.Timestamp(str(start)):]
        return FS(f"{self.tag}@{start}", f / f.iloc[0], self.px)

    def weights(self, name: str, lag: int = 1) -> pd.DataFrame:
        if name in FIXED:
            return C13.fixed_weights(self.idx, FIXED[name])
        state = self.state("SPY", "sma_2")
        if name == "F4_PROT":
            return C.f4_prot_weights(state, lag)
        r, g = SPLIT[name]
        return C.cart_weights(state, r, g, lag)

    def curve(self, name: str, *, tax: float = 0.0, **kw) -> pd.Series:
        kw.setdefault("freq", "Y" if name in YEARLY else "M")
        return super().curve(name, tax=tax, **kw)


def head(eq: pd.Series, cash: pd.Series) -> dict:
    return R13.head(eq, cash)


def window_mdd(eq: pd.Series, a: str, b: str) -> float:
    """The maximum drawdown inside the window [a, b]: the deepest fall from the running peak of the window."""
    x = eq.loc[str(a):str(b)]
    return float((x / x.cummax()).min() - 1)


def window_extremes(eq: pd.Series, years: int = 10) -> dict:
    """Worst and median CAGR of the windows of `years` entering at each month end, with the month the worst window ends."""
    w = C13.window_stats(eq, C13.month_end_positions(eq.index), years)
    return {"worst": float(w["cagr"].min()), "worst_end": str(w.loc[w["cagr"].idxmin(), "end"].date()), "median": float(w["cagr"].median()), "windows": int(len(w))}


def block(S: FS, name: str) -> dict:
    """One portfolio's block on the setup's window: before and after tax, the lens relative to SPY, the 10-year windows, the drawdowns of the stress windows, the calendar-window returns."""
    pre = S.curve(name) if name != "SPY" else None
    net = S.curve(name, tax=TAX)
    st = {k: window_mdd(net, *v) for k, v in BARS["stress"].items()}
    cal = {k: R13.window_return(net, *BARS["stress"][k]) for k in ("calendar 2000-02", "calendar 2008", "calendar 2020", "calendar 2022")}
    uses_slice = name in SPLIT or name == "F4_PROT"
    return {"cagr_pre": head(pre, S.cash)["cagr"] if pre is not None else head(net, S.cash)["cagr"], "headline_net": head(net, S.cash), "lens": R13.lens(net, S.spy),
            "growth_10k": float(net.iloc[-1]), "window10": window_extremes(net), "stress_dd": st, "calendar": cal,
            "switches_per_year": C13.switches_per_year(S.state("SPY", "sma_2")) if uses_slice else 0.0}


def one_bar(S: FS, c: str, a: str, kw_c: dict | None = None, kw_a: dict | None = None) -> dict:
    """C against A under the one bar: the paired bootstrap of the CAGR, both maximum drawdowns, the CAGR gap and the verdict."""
    ec, ea = S.curve(c, tax=TAX, **(kw_c or {})), S.curve(a, tax=TAX, **(kw_a or {}))
    boot = R13.cagr_bootstrap(ec, ea, BOOT["paths"], BOOT["mean_block_months"], SEED)
    hc, ha = head(ec, S.cash), head(ea, S.cash)
    return {"c": c, "a": a, "p": boot["p_above"], "gap_median": boot["gap_median"], "cagr_c": hc["cagr"], "cagr_a": ha["cagr"], "cagr_gap": hc["cagr"] - ha["cagr"],
            "mdd_c": hc["max_drawdown"], "mdd_a": ha["max_drawdown"], "mdd_gap": hc["max_drawdown"] - ha["max_drawdown"], "verdict": C.verdict(boot["p_above"], hc["max_drawdown"], ha["max_drawdown"])}


def three_bars(S: FS, f5: str = "F5", kw: dict | None = None) -> dict:
    """H1, H2 and H3 on one setup; `kw` maps a portfolio name to the curve arguments of the scenario (cost, lag, d1)."""
    kw = kw or {}
    k = lambda n: kw.get(n, {})  # noqa: E731
    return {"H1": one_bar(S, "CART", f5, k("CART"), k(f5)), "H2": one_bar(S, f5, "SPY", k(f5)), "H3": one_bar(S, "CART", "SPY", k("CART"))}


# ---- the funds -------------------------------------------------------------------------------------

def with_rsst(funds: pd.DataFrame, pp: float) -> pd.DataFrame:
    """The fund frame with `pp` points a year taken off RSST (0 returns it as it is)."""
    if pp == 0:
        return funds
    out = funds.copy()
    out["RSST"] = C.discount_level(funds["RSST"], pp)
    return out


def cut(funds: pd.DataFrame, end: str | None, start: str | None = None) -> pd.DataFrame:
    f = funds.loc[start:end]
    return f / f.iloc[0]


def long_funds(px: pd.DataFrame, mom: pd.Series, info: dict) -> pd.DataFrame:
    """The long frame from 1987-12-31 to the end of the database, the columns of the base frame the two portfolios use (SPY, TBILL, RSST, GDE, SPMO, AVUV, UPRO, IEF), each built as study static-leverage/003 and
    study return-stacking/004 build them: the real fund spliced on its simulated series less the expense ratio of the rule. RSST before 2000-01-03 is SPY + KMLMSIM - CASHX (100 / 100 / -100, no
    expense ratio: a ceiling) and the RSST column of the base frame after it, so from 1999-12-31 the two frames are the same series."""
    spy, cash, kml = (px[c].dropna() for c in ("SPYSIM", "CASHX", "KMLMSIM"))
    comps = {"SPY": spy, "TBILL": cash}
    for fund, sim in {"GDE": "GDESIM", "AVUV": "VBRSIM", "UPRO": "UPROSIM", "IEF": "IEFSIM"}.items():
        comps[fund] = P3.splice(px[fund].dropna(), P3.less_er(px[sim].dropna().pct_change(), info["er_pre"].get(fund, 0.0) / 100))
    fit = info["spmo_fit"]
    comps["SPMO"] = P3.splice(px["SPMO"].dropna(), C7.spmo_before(spy, mom, fit["alpha_day"], fit["beta"]))
    pre = C.long_rsst(spy.pct_change(), kml.pct_change(), cash.pct_change())
    pre = pre.loc[kml.index[0]:"1999-12-31"]        # the first session has no return: `levels` takes it as the base day (1987-12-31)
    trend = C15.levels(pre)
    real = P3.splice(px["RSST"].dropna(), px["RSSTSIM"].dropna().pct_change())
    comps["RSST"] = pd.concat([trend.iloc[:-1], trend.iloc[-1] * real.loc["1999-12-31":]])
    frame = pd.DataFrame(comps)[["SPY", "TBILL", "RSST", "GDE", "SPMO", "AVUV", "UPRO", "IEF"]].dropna()
    return frame / frame.iloc[0]


# ---- the gates -------------------------------------------------------------------------------------

def gates_for(S: FS, name: str) -> dict:
    """The seven gates on `name` (pre-tax curve, DSR with the family's n); the PBO over the named portfolios of meta.yaml (monthly rebalance days included, daily returns)."""
    cfg = {k: v for k, v in VALIDATION.items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
    mat = np.column_stack([S.curve(n).pct_change().fillna(0.0).to_numpy() for n in VALIDATION["pbo_configs"]])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = run_gates(S.curve(name), config=cfg, seed=SEED, rerun=lambda m: S.curve(name, cost=COST * m), pbo_returns=mat)
    required = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
    return {"passes": g["passes"], "required": required, "required_passed": int(sum(required.values())), "overall_pass": all(required.values()), "all_passed": int(sum(bool(v) for v in g["passes"].values())),
            "detail": g["gates"], "pbo_configs": list(VALIDATION["pbo_configs"])}


# ---- the simplex -----------------------------------------------------------------------------------

def rank_of(values: np.ndarray, i: int) -> int:
    """The rank of cell `i` among all cells (1 = the highest value)."""
    return int(1 + (values > values[i]).sum())


def simplex_block(S: FS, t0: float) -> tuple[dict, pd.DataFrame, dict]:
    """The 1,771 cells before tax (vectorised: exact against the simulator, checked on the four named cells), the ranks of the named ones, the PBO, the deflated Sharpe of the best cell
    and the annual re-optimisation after tax against the fixed F5."""
    grid = C.simplex(META["strategies"]["simplex"]["step"])
    lv = S.funds[list(C.LEGS)].to_numpy()
    rebal = S.idx.get_indexer(P3.period_ends(S.idx, "Y"))
    L = C.fixed_curves_vectorised(lv, grid, rebal, COST, INITIAL)
    pos = C13.month_end_positions(S.idx)
    cash = S.cash.to_numpy()
    st = C.cell_stats(L, cash, pos, (S.idx[-1] - S.idx[0]).days)
    ex = C.monthly_returns(L, pos) - C.monthly_returns(cash[None, :], pos)
    tick("simplex curves", t0)
    named = {n: C.cell_index(grid, tuple(FIXED[n][k] if k in FIXED[n] else 0.0 for k in C.LEGS)) for n in ("F5", "F1", "F3", "F4")}
    exact = {n: float(np.max(np.abs(L[i] / S.curve(n).to_numpy() - 1))) for n, i in named.items()}
    best_s, best_c = int(np.argmax(st["sharpe"])), int(np.argmax(st["cagr"]))
    ranks = {n: {"cagr_rank": rank_of(st["cagr"], i), "sharpe_rank": rank_of(st["sharpe"], i), "cagr": float(st["cagr"][i]), "sharpe": float(st["sharpe"][i]), "max_drawdown": float(st["max_drawdown"][i]),
                 "share_cells_better_sharpe": float((st["sharpe"] > st["sharpe"][i]).mean()), "share_cells_better_cagr": float((st["cagr"] > st["cagr"][i]).mean())} for n, i in named.items()}
    n_blocks = BARS["h6"]["n_blocks"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pb = pbo_fn(ex.T, n_blocks)
    daily_best = pd.Series(L[best_s]).pct_change().dropna()
    d = dsr(daily_best, FAMILY_N)
    tick("simplex pbo", t0)
    month_ends = S.idx[pos[1:]]
    picks = C.walk_forward_picks(ex.T, month_ends, BARS["h6"]["min_history_months"])
    Ss = S.sliced(str(picks[0][0].date()))
    w = C.track_weights(Ss.idx, picks, grid, C.LEGS)
    track = C13.portfolio_curve(w, Ss.funds, COST, tax=TAX, freq="Y")
    f5 = Ss.curve("F5", tax=TAX)
    ht, hf = head(track, Ss.cash), head(f5, Ss.cash)
    distinct = sorted({tuple(grid[c]) for _, c in picks})
    reopt = {"first_pick": str(picks[0][0].date()), "last_pick": str(picks[-1][0].date()), "n_picks": len(picks), "n_distinct_cells": len(distinct), "min_history_months": BARS["h6"]["min_history_months"],
             "picks": [{"date": str(dt.date()), "weights": dict(zip(C.LEGS, [float(x) for x in grid[c]]))} for dt, c in picks],
             "track": ht, "f5": hf, "cagr_net": ht["cagr"], "f5_cagr_net": hf["cagr"], "cagr_gap": ht["cagr"] - hf["cagr"], "below_f5": bool(ht["cagr"] < hf["cagr"]),
             "track_vs_f5": R13.cagr_bootstrap(track, f5, BOOT["paths"], BOOT["mean_block_months"], SEED)["p_above"]}
    tick("simplex reopt", t0)
    out = {"cells": int(len(grid)), "step": META["strategies"]["simplex"]["step"], "exact_vs_simulator_max_rel_diff": exact, "ranks": ranks,
           "sharpe_quantiles": {str(q): float(np.quantile(st["sharpe"], q)) for q in (0.05, 0.25, 0.5, 0.75, 0.95)}, "cagr_quantiles": {str(q): float(np.quantile(st["cagr"], q)) for q in (0.05, 0.25, 0.5, 0.75, 0.95)},
           "best_sharpe": {"weights": dict(zip(C.LEGS, [float(x) for x in grid[best_s]])), "sharpe": float(st["sharpe"][best_s]), "cagr": float(st["cagr"][best_s]), "max_drawdown": float(st["max_drawdown"][best_s])},
           "best_cagr": {"weights": dict(zip(C.LEGS, [float(x) for x in grid[best_c]])), "sharpe": float(st["sharpe"][best_c]), "cagr": float(st["cagr"][best_c]), "max_drawdown": float(st["max_drawdown"][best_c])},
           "spread_sharpe": float(st["sharpe"].max() - st["sharpe"].min()), "pbo": {"pbo": float(pb["pbo"]), "n_blocks": int(pb["n_blocks"]), "n_combinations": int(pb["n_combinations"])},
           "dsr_best": {"p_value": float(d["p_value"]), "dsr": float(d["dsr"]), "sr": float(d["sr"]), "sr0": float(d["sr0"]), "n_trials": int(FAMILY_N)}, "reopt": reopt}
    table = pd.DataFrame({**{f"w_{k}": grid[:, i] for i, k in enumerate(C.LEGS)}, "cagr": st["cagr"], "sharpe": st["sharpe"], "max_drawdown": st["max_drawdown"]})
    return out, table, {"cagr": st["cagr"], "sharpe": st["sharpe"], "named": named, "grid": grid, "reopt_track": track, "reopt_f5": f5}


# ---- the CART-UPRO grid and the slice ---------------------------------------------------------------

def grid_block(S: FS, t0: float) -> tuple[dict, pd.DataFrame]:
    """The 17 RSST / GDE cells after tax: CAGR, Sharpe, drawdown, and the paired bootstrap of every cell against 40 / 40 and against 45 / 35, in CAGR and Sharpe, on the same paths."""
    nets = {n: S.curve(n, tax=TAX) for n in GRID_NAMES}
    pos = C13.month_end_positions(S.idx)
    R = C.monthly_returns(np.vstack([nets[n].to_numpy() for n in GRID_NAMES]), pos).T
    cash_m = C.monthly_returns(S.cash.to_numpy()[None, :], pos)[0]
    idx = C.path_indices(R.shape[0], BOOT["paths"], BOOT["mean_block_months"], SEED)
    cg, sg = C.path_cagr(R, idx), C.path_sharpe(R - cash_m[:, None], idx)
    cells = {}
    for k, n in enumerate(GRID_NAMES):
        h = head(nets[n], S.cash)
        cells[n] = {"rsst": SPLIT[n][0], "gde": SPLIT[n][1], "cagr": h["cagr"], "sharpe": h["sharpe_post"], "max_drawdown": h["max_drawdown"]}
    refs = {}
    for ref in ("CART", "CART45"):
        j = GRID_NAMES.index(ref)
        pc, ps = C.p_better(cg, cg[:, j]), C.p_better(sg, sg[:, j])
        for k, n in enumerate(GRID_NAMES):
            cells[n][f"p_cagr_over_{ref}"], cells[n][f"p_sharpe_over_{ref}"] = float(pc[k]), float(ps[k])
        others = [k for k in range(len(GRID_NAMES)) if k != j]
        top_c, top_s = max(others, key=lambda k: pc[k]), max(others, key=lambda k: ps[k])
        refs[ref] = {"max_p_cagr": float(pc[top_c]), "best_cagr_cell": GRID_NAMES[top_c], "max_p_sharpe": float(ps[top_s]), "best_sharpe_cell": GRID_NAMES[top_s],
                     "cells_at_or_above_0.95": [GRID_NAMES[k] for k in others if max(pc[k], ps[k]) >= BARS["h7"]["p_max"]]}
    gde = np.array([SPLIT[n][1] for n in GRID_NAMES])
    cagr = np.array([cells[n]["cagr"] for n in GRID_NAMES])
    sharpe = np.array([cells[n]["sharpe"] for n in GRID_NAMES])
    # the same paths in the one-bar bootstrap of study return-stacking/004 give the same probability: a check that this vectorised version is that function
    j40, j45 = GRID_NAMES.index("CART"), GRID_NAMES.index("CART45")
    chk = R13.cagr_bootstrap(nets["CART"], nets["CART45"], BOOT["paths"], BOOT["mean_block_months"], SEED)["p_above"]
    out = {"cells": cells, "refs": refs, "spearman_gde_cagr": C.spearman(gde, cagr), "spearman_gde_sharpe": C.spearman(gde, sharpe), "best_cagr_cell": GRID_NAMES[int(np.argmax(cagr))],
           "best_sharpe_cell": GRID_NAMES[int(np.argmax(sharpe))], "cagr_range": [float(cagr.min()), float(cagr.max())], "cagr_range_40_to_45": [float(min(cagr[j40], cagr[j45])), float(max(cagr[j40], cagr[j45]))],
           "check_cart_over_cart45": {"vectorised": float(C.p_better(cg, cg[:, j45])[j40]), "study_013": float(chk)},
           "all_cells_pass_nothing": bool(all(r["max_p_cagr"] < BARS["h7"]["p_max"] and r["max_p_sharpe"] < BARS["h7"]["p_max"] for r in refs.values()))}
    return out, pd.DataFrame([{"cell": n, **cells[n]} for n in GRID_NAMES])


def slice_block(S: FS) -> dict:
    """H8: CART against the same legs without the slice (50 / 50): P(CAGR higher) and P(maximum drawdown at least 5 points shallower), on the same monthly paths."""
    pos = C13.month_end_positions(S.idx)
    a, b = S.curve("CART", tax=TAX), S.curve("CART_NOSLICE", tax=TAX)
    r = C.monthly_returns(np.vstack([a.to_numpy(), b.to_numpy()]), pos)
    idx = C.path_indices(r.shape[1], BOOT["paths"], BOOT["mean_block_months"], SEED)
    cg = C.path_cagr(r.T, idx)
    cut_ = C.drawdown_cut(r[0], r[1], idx, BARS["h8"]["mdd_cut_points"] / 100)
    ha, hb = head(a, S.cash), head(b, S.cash)
    return {"p_cagr": float((cg[:, 0] > cg[:, 1]).mean()), "p_mdd_cut": cut_["p"], "median_mdd_cut": cut_["median_cut"], "cart": ha, "no_slice": hb, "cagr_gap": ha["cagr"] - hb["cagr"],
            "mdd_gap": ha["max_drawdown"] - hb["max_drawdown"], "one_bar": one_bar(S, "CART", "CART_NOSLICE"), "bar": {"p_cagr_max": BARS["h8"]["p_cagr_max"], "p_mdd_cut_max": BARS["h8"]["p_mdd_cut_max"]}}


# ---- the secondary criterion and the A / B / C verdict -----------------------------------------------

def secondary_block(S: FS, L: FS) -> dict:
    """The legacy's secondary criterion on the base window and on the long one (1988-1999), after tax, for the three RSST scenarios of meta.yaml."""
    out = {}
    for tag, pp in (("main", RSST_PP["main"]), ("legacy", RSST_PP["legacy"]), ("harsher", RSST_PP["harsher"])):
        row = {}
        for win, X in (("base", S), ("long", L)):
            F = FS(f"{win}_{tag}", with_rsst(X.funds, pp), X.px) if pp else X
            row[win] = C.excess_ci(F.curve("F5", tax=TAX), F.curve("SPY"), block=SEC["mean_block_sessions"], resamples=SEC["resamples"], seed=SEC["seed"], level=SEC["interval"])
        out[tag] = row
    return out


# ---- robustness ------------------------------------------------------------------------------------

def robustness(S: FS, funds: pd.DataFrame, px: pd.DataFrame, t0: float) -> dict:
    """H1, H2 and H3 under 2x and 3x costs, one session later, F5 rebalanced monthly and the two harsher RSST scenarios; the two sub-windows."""
    out = {"base": three_bars(S)}
    for m in META["costs"]["stress"]:
        out[f"cost_{m}x"] = three_bars(S, kw={"F5": {"cost": COST * m}, "CART": {"cost": COST * m}})
    out["one_session_later"] = three_bars(S, kw={"F5": {"d1": True}, "CART": {"lag": 2}})
    out["f5_monthly"] = three_bars(S, "F5_M")
    for tag, pp in (("rsst_minus_2", RSST_PP["legacy"]), ("rsst_minus_4", RSST_PP["harsher"])):
        out[tag] = three_bars(FS(tag, with_rsst(funds, pp), px))
    tick("robustness scenarios", t0)
    spy = S.curve("SPY")
    out["sub_windows"] = {}
    for name, (a, b) in META["windows"]["sub_windows"].items():
        a, b = str(a), None if b is None else str(b)
        row = {}
        for n in ("F5", "CART", "CART45", "SPY"):
            eq = (S.curve(n, tax=TAX) if n != "SPY" else spy).loc[a:b]
            row[n] = head(eq / eq.iloc[0], S.cash.loc[a:b])
        row["f5_over_spy"] = row["F5"]["cagr"] - row["SPY"]["cagr"]
        row["cart_over_f5"] = row["CART"]["cagr"] - row["F5"]["cagr"]
        out["sub_windows"][name] = row
    return out


def relative_block(S: FS) -> dict:
    out, spy = {}, S.curve("SPY")
    for n in ("F5", "CART"):
        eq = S.curve(n, tax=TAX)
        out[n] = {"relative": relative_summary(relative_equity(eq, spy), warmup=BARS["warmup"]), "telltale": {str(h): telltale(windows(eq, spy, h, warmup=BARS["warmup"]), h) for h in (5, 10)}}
    return out


# ---- the legacy's own numbers ------------------------------------------------------------------------

def pcell(cells: list, step: str, name: str, post, got, key: str) -> None:
    R13.cell(cells, step, name, post, got, TOL[key])


def parity_block(funds: pd.DataFrame, long_f: pd.DataFrame, px: pd.DataFrame, t0: float) -> dict:
    """The legacy's numbers on its window (1999-12-31 to 2026-10-26, RSST minus 2 points a year; 1987-12-31 to 1999-12-31 for the long window), one cell each."""
    cells: list = []
    Pf = FS("parity", cut(with_rsst(funds, RSST_PP["legacy"]), PARITY_END), px)
    Pl = FS("parity_long", cut(with_rsst(long_f, RSST_PP["legacy"]), LONG_END), px)
    fg = LP["f5_gates"]
    f5, spy = Pf.curve("F5", tax=TAX), Pf.curve("SPY")
    hf, hs = head(f5, Pf.cash), head(spy, Pf.cash)
    for tag, h, post in (("F5", hf, fg["F5_2000"]), ("SPY", hs, fg["SPY_2000"])):
        pcell(cells, "f5-gates 2000+", f"{tag}: CAGR", post["cagr"], h["cagr"], "cagr")
        pcell(cells, "f5-gates 2000+", f"{tag}: max drawdown", post["max_drawdown"], h["max_drawdown"], "max_drawdown")
        pcell(cells, "f5-gates 2000+", f"{tag}: Sharpe", post["sharpe"], h["sharpe_post"], "sharpe")
    f5l, spyl = Pl.curve("F5", tax=TAX), Pl.curve("SPY")
    for tag, eq, post in (("F5", f5l, fg["F5_1988"]), ("SPY", spyl, fg["SPY_1988"])):
        h = head(eq, Pl.cash)
        pcell(cells, "f5-gates 1988-99", f"{tag}: CAGR", post["cagr"], h["cagr"], "cagr")
        pcell(cells, "f5-gates 1988-99", f"{tag}: max drawdown", post["max_drawdown"], h["max_drawdown"], "max_drawdown")
    sec = {"2000": C.excess_ci(f5, spy, block=SEC["mean_block_sessions"], resamples=SEC["resamples"], seed=SEC["seed"], level=SEC["interval"]),
           "1988": C.excess_ci(f5l, spyl, block=SEC["mean_block_sessions"], resamples=SEC["resamples"], seed=SEC["seed"], level=SEC["interval"])}
    for k, key in (("2000", "excess_2000"), ("1988", "excess_1988")):
        pcell(cells, f"f5-gates secondary {k}", "excess over SPY", fg[key]["excess"], sec[k]["excess"], "excess")
        pcell(cells, f"f5-gates secondary {k}", "lower bound of the 90% interval", fg[key]["ci_low"], sec[k]["low"], "ci_low")
    g = gates_for(Pf, "F5")
    pcell(cells, "f5-gates gates", "PBO", fg["pbo"], g["detail"]["pbo"]["pbo"], "pbo")
    pcell(cells, "f5-gates gates", "gates passed (of 7)", fg["gates_passed"], g["all_passed"], "gates_passed")
    nos = fg["slice_vs_no_slice_2000"]
    hc45, hns = head(Pf.curve("CART45", tax=TAX), Pf.cash), head(Pf.curve("CART_NOSLICE", tax=TAX), Pf.cash)
    pcell(cells, "f5-gates slice", "45/35/20: CAGR", nos["ours"]["cagr"], hc45["cagr"], "cagr")
    pcell(cells, "f5-gates slice", "45/35/20: max drawdown", nos["ours"]["max_drawdown"], hc45["max_drawdown"], "max_drawdown")
    pcell(cells, "f5-gates slice", "no slice (legacy 56.25/43.75, here 50/50): CAGR", nos["no_slice"]["cagr"], hns["cagr"], "cagr")
    pcell(cells, "f5-gates slice", "no slice (legacy 56.25/43.75, here 50/50): max drawdown", nos["no_slice"]["max_drawdown"], hns["max_drawdown"], "max_drawdown")
    sl = slice_block(Pf)
    pcell(cells, "f5-gates slice", "P(slice CAGR higher) (legacy 45/35 against 56.25/43.75, here 40/40 against 50/50)", nos["p_better_cagr"], sl["p_cagr"], "p")
    pcell(cells, "f5-gates slice", "P(drawdown at least 5 points shallower) (same pairs)", nos["p_mdd_cut_5pp"], sl["p_mdd_cut"], "p")
    nm = LP["no_upro_fixed_mix_B"]
    # `no-upro-fixed-mix` carries RSST as RSSTSIM with no discount (its own REPORT), so its cells are rebuilt at 0 points; the registered parity
    # run used the f5-gates scenario (minus 2 points) for them too, which a validator caught (the REPORT declares the deviation).
    P0 = FS("parity0", cut(with_rsst(funds, RSST_PP["main"]), PARITY_END), px)
    for tag, name, post in (("F5", "F5", nm["F5"]), ("F1", "F1", nm["F1"]), ("current (45/35/20 here)", "CART45", nm["current"])):
        h = head(P0.curve(name, tax=TAX), P0.cash)
        pcell(cells, "no-upro-fixed-mix B", f"{tag}: CAGR", post["cagr"], h["cagr"], "cagr")
        pcell(cells, "no-upro-fixed-mix B", f"{tag}: max drawdown", post["max_drawdown"], h["max_drawdown"], "max_drawdown")
        pcell(cells, "no-upro-fixed-mix B", f"{tag}: Sharpe", post["sharpe"], h["sharpe_post"], "sharpe")
    cw = LP["cart_upro_weights"]
    h45, h40 = head(Pf.curve("CART45", tax=TAX), Pf.cash), head(Pf.curve("CART", tax=TAX), Pf.cash)
    # `cart-upro-weights` runs to 2026-11-20 (its SPEC), not to 2026-10-26: its cells are rebuilt on that window (RSST minus 2 points, as its SPEC says)
    Pc = FS("parity_cw", cut(with_rsst(funds, RSST_PP["legacy"]), CW_END), px)
    c45, c40 = Pc.curve("CART45", tax=TAX), Pc.curve("CART", tax=TAX)
    hc45, hc40 = head(c45, Pc.cash), head(c40, Pc.cash)
    for tag, h, post in (("R45G35 (45/35)", hc45, cw["R45G35"]), ("R40G40 (40/40)", hc40, cw["R40G40"])):
        pcell(cells, "cart-upro-weights", f"{tag}: CAGR", post["cagr"], h["cagr"], "cagr")
        pcell(cells, "cart-upro-weights", f"{tag}: Sharpe", post["sharpe"], h["sharpe_post"], "sharpe")
        pcell(cells, "cart-upro-weights", f"{tag}: max drawdown", post["max_drawdown"], h["max_drawdown"], "max_drawdown")
    pos = C13.month_end_positions(Pc.idx)
    R = C.monthly_returns(np.vstack([c40.to_numpy(), c45.to_numpy()]), pos).T
    cm = C.monthly_returns(Pc.cash.to_numpy()[None, :], pos)[0]
    idx = C.path_indices(R.shape[0], BOOT["paths"], BOOT["mean_block_months"], SEED)
    pc, ps = C.path_cagr(R, idx), C.path_sharpe(R - cm[:, None], idx)
    p_c, p_s = float((pc[:, 0] > pc[:, 1]).mean()), float((ps[:, 0] > ps[:, 1]).mean())
    pcell(cells, "cart-upro-weights", "P(40/40 over 45/35) in CAGR", cw["p_cagr_40_over_45"], p_c, "p")
    pcell(cells, "cart-upro-weights", "P(40/40 over 45/35) in Sharpe", cw["p_sharpe_40_over_45"], p_s, "p")
    tick("parity", t0)
    outside = [c for c in cells if c["within"] is False]
    return {"n": len(cells), "within": sum(c["within"] is True for c in cells), "outside": len(outside), "cells": cells, "window": [str(Pf.idx[0].date()), str(Pf.idx[-1].date())], "cw_window": [str(Pc.idx[0].date()), str(Pc.idx[-1].date())],
            "long_window": [str(Pl.idx[0].date()), str(Pl.idx[-1].date())], "secondary": sec, "gates_all_passed": g["all_passed"], "p_cagr_40_over_45": p_c, "p_sharpe_40_over_45": p_s,
            "head": {"F5": hf, "SPY": hs, "CART": h40, "CART45": h45}}


# ---- the cited numbers and the integrity checks ------------------------------------------------------

def cited_block() -> dict:
    return {k: {kk: C15.cited(v["study"], key) for kk, key in v["keys"].items()} for k, v in META["cited"].items()}


def integrity_block(S: FS, portfolio: dict, long_f: pd.DataFrame, funds: pd.DataFrame) -> dict:
    """The identities that tie this study to the rest: CART is study portfolio/000's R40_IEF column, CART45 is its FINAL, SPY is its SPY, and the long frame is the base frame from 1999-12-31 on."""
    spec = META["integrity"]
    got = {"CART_cagr": portfolio["CART"]["headline_net"]["cagr"], "CART_mdd": portfolio["CART"]["headline_net"]["max_drawdown"], "CART45_cagr": portfolio["CART45"]["headline_net"]["cagr"],
           "SPY_cagr": portfolio["SPY"]["headline_net"]["cagr"]}
    want = {"CART_cagr": C15.cited(spec["CART_is_R40_IEF"]["study"], spec["CART_is_R40_IEF"]["cagr_key"]), "CART_mdd": C15.cited(spec["CART_is_R40_IEF"]["study"], spec["CART_is_R40_IEF"]["mdd_key"]),
            "CART45_cagr": C15.cited(spec["CART45_is_FINAL"]["study"], spec["CART45_is_FINAL"]["cagr_key"]), "SPY_cagr": C15.cited(spec["SPY"]["study"], spec["SPY"]["cagr_key"])}
    diff = {k: abs(got[k] - want[k]["value"]) for k in got}
    lf = long_f.loc["1999-12-31":]
    lf = (lf / lf.iloc[0]).reindex(funds.index).ffill()
    ff = funds[lf.columns] / funds[lf.columns].iloc[0]
    return {"vs_study_015": {k: {"this": got[k], "study_015": want[k]["value"], "source": want[k]["source"], "abs_diff": diff[k]} for k in got}, "tolerance": spec["CART_is_R40_IEF"]["tolerance"],
            "long_frame_vs_base_max_abs_diff": float((lf - ff).abs().max().max()), "long_frame_columns": list(lf.columns)}


# ---- the run ---------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    b, h = BARS, {}
    for k, key in (("H1", "H1"), ("H2", "H2"), ("H3", "H3")):
        r = s["bars"][key]
        h[k] = {"pass": r["verdict"] == b[k.lower()]["verdict"], "verdict": r["verdict"], "registered": b[k.lower()]["verdict"], "p": r["p"], "cagr_gap": r["cagr_gap"], "mdd_gap": r["mdd_gap"]}
    g = s["gates"]["F5"]
    h["H4"] = {"pass": g["required_passed"] <= b["h4"]["required_gates_passed_max"], "required_passed": g["required_passed"], "required": g["required"], "all_passed": g["all_passed"]}
    sec, abc = s["secondary"]["main"], s["abc"]
    h["H5"] = {"pass": bool(sec["base"]["passes"] and not sec["long"]["passes"] and not g["overall_pass"] and abc["verdict"] == b["h5"]["verdict"]), "verdict": abc["verdict"], "registered": b["h5"]["verdict"],
               "secondary_base": sec["base"]["passes"], "secondary_long": sec["long"]["passes"], "gates_pass": g["overall_pass"]}
    sx = s["simplex"]
    h["H6"] = {"pass": bool(sx["pbo"]["pbo"] >= b["h6"]["pbo_min"] and sx["dsr_best"]["p_value"] > b["h6"]["dsr_p_min"] and sx["reopt"]["below_f5"]), "pbo": sx["pbo"]["pbo"], "dsr_p": sx["dsr_best"]["p_value"],
               "reopt_cagr": sx["reopt"]["cagr_net"], "f5_cagr": sx["reopt"]["f5_cagr_net"], "reopt_below_f5": sx["reopt"]["below_f5"]}
    gr = s["grid"]
    h["H7"] = {"pass": bool(gr["all_cells_pass_nothing"] and gr["spearman_gde_cagr"] >= b["h7"]["spearman_min"]), "nothing_beats_the_references": gr["all_cells_pass_nothing"], "spearman_gde_cagr": gr["spearman_gde_cagr"],
               "max_p": {k: {"cagr": v["max_p_cagr"], "sharpe": v["max_p_sharpe"]} for k, v in gr["refs"].items()}}
    sl = s["slice"]
    h["H8"] = {"pass": bool(sl["p_cagr"] < b["h8"]["p_cagr_max"] and sl["p_mdd_cut"] < b["h8"]["p_mdd_cut_max"]), "p_cagr": sl["p_cagr"], "p_mdd_cut": sl["p_mdd_cut"]}
    return h


def verdicts(s: dict) -> dict:
    return {k: v["pass"] for k, v in s["hypotheses"].items()}


def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = load_prices(META["datasets"]["tickers"])
    mom = store.read("factor", "MOM") / 100
    S13, _, _, info = R13.build(px, mom)
    funds = S13.funds
    long_f = long_funds(px, mom, info)
    t0 = tick("funds ready", t0)
    S = FS("base", funds, px)
    L = FS("long", cut(long_f, LONG_END), px)
    portfolio = {n: block(S, n) for n in (*NAMED, "SPY")}
    t0 = tick("portfolios", t0)
    bars = three_bars(S)
    gates = {n: gates_for(S, n) for n in ("F5", "CART")}
    t0 = tick("gates", t0)
    sec = secondary_block(S, L)
    abc = {"verdict": C.abc_verdict(gates["F5"]["overall_pass"], {w: sec["main"][w]["passes"] for w in ("base", "long")}),
           "by_scenario": {tag: C.abc_verdict(gates["F5"]["overall_pass"], {w: sec[tag][w]["passes"] for w in ("base", "long")}) for tag in sec}}
    t0 = tick("secondary", t0)
    sx, sx_table, sx_extra = simplex_block(S, t0)
    gr, gr_table = grid_block(S, t0)
    sl = slice_block(S)
    t0 = tick("grid and slice", t0)
    long_block = {"window": [str(L.idx[0].date()), str(L.idx[-1].date())], "sessions": int(len(L.idx)), **{n: {"headline_net": head(L.curve(n, tax=TAX) if n != "SPY" else L.curve("SPY"), L.cash)} for n in ("F5", "SPY")}}
    long_block["f5_over_spy"] = long_block["F5"]["headline_net"]["cagr"] - long_block["SPY"]["headline_net"]["cagr"]
    rob = robustness(S, funds, px, t0)
    rel = relative_block(S)
    par = parity_block(funds, long_f, px, t0)
    cited = cited_block()
    integ = integrity_block(S, portfolio, long_f, funds)
    summary = {"window": [str(S.idx[0].date()), str(S.idx[-1].date())],
               "data": {"sessions": int(len(S.idx)), "long_sessions": int(len(long_f)), "long_first": str(long_f.index[0].date()), "er_pre": info["er_pre"], "spmo_fit": info["spmo_fit"], "cpi_cagr": info["cpi_cagr"]},
               "trials": {"registered": META["n_trials"], "counted": int(sx["cells"] + len(GRID_NAMES) + 2), "family": META["n_trials_family"], "ledger_family": int(FAMILY_N)},
               "integrity": integ, "portfolio": portfolio, "bars": bars, "gates": gates, "secondary": sec, "abc": abc, "simplex": sx, "grid": gr, "slice": sl, "long": long_block, "robustness": rob,
               "relative": rel, "parity": par, "cited": cited}
    summary["hypotheses"] = hypotheses(summary)
    summary["verdicts"] = verdicts(summary)
    tick("done", t0)
    return summary, {"S": S, "simplex_table": sx_table, "grid_table": gr_table, "sx": sx_extra}


# ---- tables ----------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def tb(rows: list, cols: list) -> str:
    return markdown_table(rows, cols)


def t_head(s: dict) -> str:
    rows = []
    for n in (*NAMED, "SPY"):
        b = s["portfolio"][n]
        h = b["headline_net"]
        rows.append({"portfolio": LABEL[n], "CAGR before tax": pc(b["cagr_pre"], 2), "CAGR after tax": pc(h["cagr"], 2), "max drawdown": pc(h["max_drawdown"]), "Sharpe": f"{h['sharpe_post']:.2f}", "x SPY": f"{b['lens']['wealth']:.2f}",
                     "worst 10y": pc(b["window10"]["worst"]), "median 10y": pc(b["window10"]["median"]), "2000-02": pc(b["calendar"]["calendar 2000-02"]), "2008": pc(b["calendar"]["calendar 2008"]),
                     "2022": pc(b["calendar"]["calendar 2022"])})
    return tb(rows, ["portfolio", "CAGR before tax", "CAGR after tax", "max drawdown", "Sharpe", "x SPY", "worst 10y", "median 10y", "2000-02", "2008", "2022"])


def t_bars(s: dict) -> str:
    rows = [{"H": k, "C": r["c"], "A": r["a"], "P(CAGR C > A)": f"{r['p']:.3f}", "CAGR gap": f"{r['cagr_gap'] * 100:+.2f} pp", "drawdown gap": f"{r['mdd_gap'] * 100:+.1f} pp", "verdict": r["verdict"],
             "registered": META["one_bar"]["registered_verdicts"][k]} for k, r in s["bars"].items()]
    return tb(rows, ["H", "C", "A", "P(CAGR C > A)", "CAGR gap", "drawdown gap", "verdict", "registered"])


def t_gates(s: dict) -> str:
    rows = []
    for n, g in s["gates"].items():
        rows.append({"portfolio": n, **{k: "pass" if v else "fail" for k, v in g["passes"].items()}, "required passed": f"{g['required_passed']} of {len(REQUIRED)}", "verdict A": "yes" if g["overall_pass"] else "no"})
    cols = ["portfolio", *s["gates"]["F5"]["passes"].keys(), "required passed", "verdict A"]
    return tb(rows, cols)


def t_secondary(s: dict) -> str:
    rows = []
    for tag, row in s["secondary"].items():
        for w, r in row.items():
            rows.append({"RSST scenario": f"{tag} ({RSST_PP[tag]} pp)", "window": w, "excess": pc(r["excess"], 2), "interval low": pc(r["low"], 2), "interval high": pc(r["high"], 2), "passes": "yes" if r["passes"] else "no"})
    return tb(rows, ["RSST scenario", "window", "excess", "interval low", "interval high", "passes"]) + f"\n\nVerdict by scenario: {s['abc']['by_scenario']}"


def t_simplex(s: dict) -> str:
    sx = s["simplex"]
    rows = [{"cell": n, "CAGR": pc(r["cagr"], 2), "CAGR rank (of 1771)": r["cagr_rank"], "Sharpe": f"{r['sharpe']:.3f}", "Sharpe rank": r["sharpe_rank"], "max drawdown": pc(r["max_drawdown"]),
             "cells with a higher Sharpe": pc(r["share_cells_better_sharpe"])} for n, r in sx["ranks"].items()]
    for tag, key in (("best by Sharpe", "best_sharpe"), ("best by CAGR", "best_cagr")):
        b = sx[key]
        rows.append({"cell": f"{tag}: " + " / ".join(f"{k} {v * 100:.0f}" for k, v in b["weights"].items()), "CAGR": pc(b["cagr"], 2), "CAGR rank (of 1771)": "—", "Sharpe": f"{b['sharpe']:.3f}", "Sharpe rank": "—",
                     "max drawdown": pc(b["max_drawdown"]), "cells with a higher Sharpe": "—"})
    return tb(rows, ["cell", "CAGR", "CAGR rank (of 1771)", "Sharpe", "Sharpe rank", "max drawdown", "cells with a higher Sharpe"])


def t_search(s: dict) -> str:
    sx = s["simplex"]
    r = sx["reopt"]
    rows = [{"test": "PBO of the 1,771 cells (CSCV, 10 blocks)", "value": f"{sx['pbo']['pbo']:.3f}", "bar": ">= 0.5"},
            {"test": f"deflated Sharpe of the best cell, p at n = {sx['dsr_best']['n_trials']}", "value": f"{sx['dsr_best']['p_value']:.3f}", "bar": "> 0.05"},
            {"test": f"re-optimised every year since {r['first_pick']} ({r['n_picks']} picks, {r['n_distinct_cells']} cells), CAGR after tax", "value": pc(r["cagr_net"], 2), "bar": f"below F5 fixed ({pc(r['f5_cagr_net'], 2)})"},
            {"test": "spread of Sharpe over the cells (max - min)", "value": f"{sx['spread_sharpe']:.3f}", "bar": "—"}]
    return tb(rows, ["test", "value", "bar"])


def t_grid(s: dict) -> str:
    rows = [{"RSST / GDE": f"{c['rsst'] * 100:.0f} / {c['gde'] * 100:.0f}", "CAGR after tax": pc(c["cagr"], 2), "Sharpe": f"{c['sharpe']:.3f}", "max drawdown": pc(c["max_drawdown"]),
             "P over 40/40 (CAGR)": f"{c['p_cagr_over_CART']:.3f}", "P over 40/40 (Sharpe)": f"{c['p_sharpe_over_CART']:.3f}", "P over 45/35 (CAGR)": f"{c['p_cagr_over_CART45']:.3f}",
             "P over 45/35 (Sharpe)": f"{c['p_sharpe_over_CART45']:.3f}"} for c in s["grid"]["cells"].values()]
    return tb(rows, ["RSST / GDE", "CAGR after tax", "Sharpe", "max drawdown", "P over 40/40 (CAGR)", "P over 40/40 (Sharpe)", "P over 45/35 (CAGR)", "P over 45/35 (Sharpe)"])


def t_slice(s: dict) -> str:
    sl = s["slice"]
    rows = [{"measure": "CAGR after tax", "CART-UPRO": pc(sl["cart"]["cagr"], 2), "no slice": pc(sl["no_slice"]["cagr"], 2), "gap": f"{sl['cagr_gap'] * 100:+.2f} pp"},
            {"measure": "maximum drawdown", "CART-UPRO": pc(sl["cart"]["max_drawdown"]), "no slice": pc(sl["no_slice"]["max_drawdown"]), "gap": f"{sl['mdd_gap'] * 100:+.1f} pp"},
            {"measure": "P(CAGR higher)", "CART-UPRO": f"{sl['p_cagr']:.3f}", "no slice": "—", "gap": "bar < 0.95"},
            {"measure": "P(maximum drawdown at least 5 points shallower)", "CART-UPRO": f"{sl['p_mdd_cut']:.3f}", "no slice": "—", "gap": "bar < 0.95"}]
    return tb(rows, ["measure", "CART-UPRO", "no slice", "gap"])


def t_robust(s: dict) -> str:
    rows = []
    for tag, r in s["robustness"].items():
        if tag == "sub_windows":
            continue
        rows.append({"scenario": tag, "F5 CAGR": pc(r["H2"]["cagr_c"], 2), "CART CAGR": pc(r["H3"]["cagr_c"], 2), "SPY CAGR": pc(r["H2"]["cagr_a"], 2), "H1 P": f"{r['H1']['p']:.3f}", "H1": r["H1"]["verdict"],
                     "H2 P": f"{r['H2']['p']:.3f}", "H2": r["H2"]["verdict"], "H3 P": f"{r['H3']['p']:.3f}", "H3": r["H3"]["verdict"]})
    return tb(rows, ["scenario", "F5 CAGR", "CART CAGR", "SPY CAGR", "H1 P", "H1", "H2 P", "H2", "H3 P", "H3"])


def t_subwindows(s: dict) -> str:
    rows = []
    for w, r in s["robustness"]["sub_windows"].items():
        rows.append({"window": w, "F5": pc(r["F5"]["cagr"], 2), "CART": pc(r["CART"]["cagr"], 2), "45/35": pc(r["CART45"]["cagr"], 2), "SPY": pc(r["SPY"]["cagr"], 2), "F5 - SPY": f"{r['f5_over_spy'] * 100:+.2f} pp",
                     "CART - F5": f"{r['cart_over_f5'] * 100:+.2f} pp", "F5 drawdown": pc(r["F5"]["max_drawdown"]), "CART drawdown": pc(r["CART"]["max_drawdown"]), "SPY drawdown": pc(r["SPY"]["max_drawdown"])})
    lg = s["long"]
    rows.append({"window": f"1988-1999 ({lg['window'][0]} to {lg['window'][1]})", "F5": pc(lg["F5"]["headline_net"]["cagr"], 2), "CART": "—", "45/35": "—", "SPY": pc(lg["SPY"]["headline_net"]["cagr"], 2),
                 "F5 - SPY": f"{lg['f5_over_spy'] * 100:+.2f} pp", "CART - F5": "—", "F5 drawdown": pc(lg["F5"]["headline_net"]["max_drawdown"]), "CART drawdown": "—", "SPY drawdown": pc(lg["SPY"]["headline_net"]["max_drawdown"])})
    return tb(rows, ["window", "F5", "CART", "45/35", "SPY", "F5 - SPY", "CART - F5", "F5 drawdown", "CART drawdown", "SPY drawdown"])


def t_parity(s: dict) -> str:
    rows = [{"step": c["step"], "cell": c["cell"], "legacy": f"{c['post']:.4f}", "rebuilt": "—" if c["rebuilt"] is None else f"{c['rebuilt']:.4f}", "tolerance": f"{c['tolerance']:.4f}",
             "within": "yes" if c["within"] else "no"} for c in s["parity"]["cells"]]
    return tb(rows, ["step", "cell", "legacy", "rebuilt", "tolerance", "within"])


def t_cited(s: dict) -> str:
    rows = [{"study": k, "key": kk, "value": f"{v['value']:.4f}" if isinstance(v["value"], (int, float)) else str(v["value"]), "source": v["source"]} for k, d in s["cited"].items() for kk, v in d.items()]
    return tb(rows, ["study", "key", "value", "source"])


def t_integrity(s: dict) -> str:
    g = s["integrity"]
    rows = [{"identity": k, "this study": f"{v['this']:.6f}", "study portfolio/000": f"{v['study_015']:.6f}", "abs diff": f"{v['abs_diff']:.2e}"} for k, v in g["vs_study_015"].items()]
    rows.append({"identity": "long frame = base frame from 1999-12-31 (max abs diff of the levels)", "this study": "—", "study portfolio/000": "—", "abs diff": f"{g['long_frame_vs_base_max_abs_diff']:.2e}"})
    return tb(rows, ["identity", "this study", "study portfolio/000", "abs diff"])


def t_hyp(s: dict) -> str:
    rows = [{"H": k, "passes": "yes" if v["pass"] else "no", "measured": ", ".join(f"{kk} {vv:.3f}" if isinstance(vv, float) else f"{kk} {vv}" for kk, vv in v.items() if kk != "pass" and not isinstance(vv, (dict, list)))}
            for k, v in s["hypotheses"].items()]
    return tb(rows, ["H", "passes", "measured"])


TABLES = (t_head, t_bars, t_gates, t_secondary, t_simplex, t_search, t_grid, t_slice, t_robust, t_subwindows, t_parity, t_cited, t_integrity, t_hyp)


# ---- figures ---------------------------------------------------------------------------------------

def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    import plotly.graph_objects as go
    from oq_tools.report import charts

    S = extra["S"]
    show = ["F5", "CART", "SPY"]
    eq = pd.DataFrame({LABEL[n]: S.curve(n, tax=TAX) / INITIAL for n in show})
    _save(charts.line(eq, title="Growth of 1 after the 15% tax, 2000-2026", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date", subtitle=SUB), "fig01-growth-after-tax.png")

    dd = pd.DataFrame({LABEL[n]: S.curve(n, tax=TAX) for n in show})
    dd = dd / dd.cummax() - 1
    _save(charts.line(dd, title="Drawdown from the previous peak, after tax", percent=True, benchmark="SPY", dashes=True, y_title="drawdown", x_title="date", subtitle=SUB), "fig02-drawdowns.png")

    sx = extra["sx"]
    tab = extra["simplex_table"]
    named = pd.DataFrame({"cell": list(MARK.values()), "cagr": [sx["cagr"][sx["named"][n]] for n in MARK], "sharpe": [sx["sharpe"][sx["named"][n]] for n in MARK], "group": "named cells"})
    fig = charts.scatter(named, x="cagr", y="sharpe", label="cell", color="group", title="The 1,771 weight cells of F5, before tax: Sharpe against CAGR",
                         subtitle="Grey dots: every cell of the simplex in steps of 5%; labelled markers: F5, F1, F3 and F4", x_title="CAGR before tax", y_title="Sharpe (monthly, in excess of T-bills)")
    fig.add_trace(go.Scatter(x=tab["cagr"], y=tab["sharpe"], mode="markers", marker=dict(size=4, color="rgba(120,120,120,0.35)", symbol="circle-open"), name="all 1,771 cells", hoverinfo="skip"))
    fig.update_layout(showlegend=True)
    fig.update_xaxes(tickformat=".1%")
    _save(fig, "fig03-simplex-cells.png")

    g = pd.DataFrame(s["grid"]["cells"]).T
    gdx = (g["gde"].astype(float) * 100).round().astype(int)
    fig = charts.line(pd.DataFrame({"CAGR after tax": g["cagr"].astype(float).to_numpy()}, index=gdx.to_numpy()), title="CART-UPRO: the RSST / GDE split with the 20% slice fixed", percent=True, dashes=True,
                      y_title="CAGR after tax", x_title="GDE weight, points (RSST = 80 - GDE); 40 = the 40 / 40 split, 35 = the 45 / 35 split",
                      subtitle="Solid line with circles: CAGR after tax; dashed line with diamonds: Sharpe (right axis). Labelled: 40 / 40 and 45 / 35")
    fig.update_traces(mode="lines+markers", marker=dict(symbol="circle", size=8))
    fig.add_trace(go.Scatter(x=gdx.to_numpy(), y=g["sharpe"].astype(float).to_numpy(), name="Sharpe (right axis)", yaxis="y2", mode="lines+markers", line=dict(dash="dash", color="#555555"), marker=dict(symbol="diamond", size=8)))
    for lab, key in (("40 / 40", "CART"), ("45 / 35", "CART45")):
        c = s["grid"]["cells"][key]
        fig.add_annotation(x=round(c["gde"] * 100), y=c["cagr"], text=lab, showarrow=True, arrowhead=2, ax=0, ay=-34)
    fig.update_layout(yaxis=dict(tickformat=".1%"), yaxis2=dict(title="Sharpe", overlaying="y", side="right", showgrid=False), showlegend=True)
    _save(fig, "fig04-cart-grid.png")

    w = {LABEL[n]: C13.window_stats(S.curve(n, tax=TAX), C13.month_end_positions(S.idx), 10).set_index("end")["cagr"] for n in ("F5", "CART")}
    w["SPY"] = C13.window_stats(S.curve("SPY"), C13.month_end_positions(S.idx), 10).set_index("end")["cagr"]
    _save(charts.line(pd.DataFrame(w), title="10-year CAGR by window end month, after tax", percent=True, benchmark="SPY", dashes=True, y_title="10-year CAGR", x_title="end of the window", subtitle=SUB), "fig05-ten-year.png")

    r = sx["reopt_track"], sx["reopt_f5"]
    d = pd.DataFrame({"Re-optimised every December": r[0] / r[0].iloc[0], "F5 fixed": r[1] / r[1].iloc[0]})
    _save(charts.line(d, title=f"Re-optimising the weights every year against F5 fixed, from {s['simplex']['reopt']['first_pick']}", log=True, dashes=True, y_title="growth of 1 (log)", x_title="date", subtitle=SUB), "fig06-walk-forward.png")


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
    extra["simplex_table"].to_csv(RESULTS / "simplex.csv", index=False, float_format="%.8g")
    extra["grid_table"].to_csv(RESULTS / "cart_grid.csv", index=False, float_format="%.8g")
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
