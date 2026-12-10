"""Study trend-sleeve/008: the LRS sweep and the overfit lesson. One entry point: `uv run python studies/trend-sleeve/008-lrs-sweep-and-overfit/src/run.py`
(`--fresh` ignores the cache, `--render` redoes tables and figures from the stored summary). Writes results/summary.json (every number of the
REPORT), results/tables.md and assets/fig*.png.

Sections: parity with the three posts, the 5,280-cell grid on the main window, SPY against QQQ as the signal (H2), the post #83 score rebuilt
on the 1970 window (H3), the overfit battery (H4), switches and costs (H5, H6), execution and the 15% tax, the relative measure, the EQ5
portfolio (H7) and the seven gates (H8).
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
import grid as G  # noqa: E402
import rules as R  # noqa: E402

from oq_tools.core import sim  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.pbo import pbo  # noqa: E402
from oq_tools.validation.power import p_pass  # noqa: E402
from oq_tools.validation.sharpe import dsr, sharpe  # noqa: E402
from oq_tools.validation.spa import reality_check  # noqa: E402

META, STUDY = G.META, G.STUDY
RESULTS, ASSETS, CACHE = STUDY / "results", STUDY / "assets", G.CACHE
SEED = META["seed"]
COST = G.COST
END = "2026-11-27"
ANCHORS = META["anchors"]
PARITY = META["parity"]
TOL = PARITY["tolerance"]
GATE_CFG = {k: v for k, v in META["validation"].items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
LEDGER_ROWS = META["validation"]["dsr"]["ledger_rows"]
PARITY_TICKERS = [f"{a}SIM?L={lev}&E=0" for a in ("SPY", "QQQ") for lev in (2, 3)] + [f"{a}SIM?L={lev}" for a in ("SPY", "QQQ") for lev in (2, 3)]
TICKERS = [t for t in META["datasets"]["tickers"] if "&E=0" not in t] + PARITY_TICKERS
INDEX_OF = {"SPY": "SPYSIM", "QQQ": "QQQSIM"}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", flush=True)
    return time.time()


def _f(x) -> float | None:
    x = float(x)
    return x if np.isfinite(x) else None


def _plain(o):
    """JSON-safe: numpy scalars and arrays to Python, NaN and inf to null, Timestamps to dates."""
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.ndarray):
        return _plain(o.tolist())
    if isinstance(o, (pd.Timestamp,)):
        return o.strftime("%Y-%m-%d")
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, int)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return _f(o)
    return o


# ---- windows and anchors ------------------------------------------------------------------------

def windows_of(frame: pd.DataFrame) -> dict:
    start = G.first_session_with_history(frame["QQQSIM"], 300)
    return {"main": G.make_window(frame, start, END), "long": G.make_window(frame, "1970-01-02", END),
            "post_92": G.make_window(frame, *META["windows"]["parity"]["post_92"]),
            "post_84": G.make_window(frame, *META["windows"]["parity"]["post_84"]),
            "post_83": G.make_window(frame, *META["windows"]["parity"]["post_83"])}


def cell_of(name: str) -> dict:
    a = ANCHORS[name]
    return {"signal": a["signal"], "asset": a["asset"], "kind": a["kind"], "n": int(a["n"]), "tol": float(a["tol"]), "lev": int(a["lev"]),
            "gold": float(a["gold"])}


def bh(frame: pd.DataFrame, col: str, w: G.Window) -> np.ndarray:
    return G.daily_returns(frame, col, w)


def stats(r: np.ndarray, pos: np.ndarray, rc: np.ndarray, dates: pd.DatetimeIndex) -> dict:
    return G.summarize(r, pos, rc, dates)


# ---- parity ----------------------------------------------------------------------------------------

def _cmp(got: float, post: float, tol: float) -> dict:
    return {"post": post, "got": got, "gap": got - post, "pass": bool(abs(got - post) <= tol)}


def parity_run(frame: pd.DataFrame, w: G.Window, name: str, cell: dict, spec: G.Spec) -> dict:
    pos, r = G.cell_run(frame, w, spec=spec, **cell)
    rc = G.daily_returns(frame, "CASHX", w)
    return stats(r, pos, rc, w.dates)


def parity_block(frame: pd.DataFrame, wins: dict) -> dict:
    drag, gdrag = 0.0087, 0.002
    # the three fund variants of the registered parity (A is the registered one; B and C are reported)
    funds_a = {(a, lev): f"{a}SIM?L={lev}&E=0" for a in ("SPY", "QQQ") for lev in (2, 3)}
    funds_c = {(a, lev): f"{a}SIM?L={lev}" for a in ("SPY", "QQQ") for lev in (2, 3)}
    variants = {"A": G.Spec(funds=funds_a, drag=drag, gold_drag=gdrag, cost=0.0, delay=0),
                "B": G.Spec(cost=0.0, delay=0),
                "C": G.Spec(funds=funds_c, drag=drag, gold_drag=gdrag, cost=0.0, delay=0),
                "D": G.Spec(funds=funds_a, drag=drag, gold_drag=gdrag, cost=0.0, delay=-1)}
    out: dict = {"variants": {"A": "SIM?L=<lev>&E=0 minus the fixed drag 0.87% a year (0.20% x gold share while out); registered",
                              "B": "the grid's own funds (SSOSIM, UPROSIM, QLDSIM, TQQQSIM), no drag", "C": "SIM?L=<lev> with the default fee plus the drag (counts the fee twice)",
                              "D": "diagnostic, not registered: A with the position of a session equal to the state of the same close (the earn-on-the-signal-day reading of the site's delay 0)"}}
    p92, p84, p83 = PARITY["post_92"], PARITY["post_84"], PARITY["post_83"]
    # post #92
    w = wins["post_92"]
    bh_spy = stats(bh(frame, "SPYSIM", w), np.ones(w.T, np.int8), G.daily_returns(frame, "CASHX", w), w.dates)
    bh_qqq = stats(bh(frame, "QQQSIM", w), np.ones(w.T, np.int8), G.daily_returns(frame, "CASHX", w), w.dates)
    out["post_92"] = {"window": [w.dates[0], w.dates[-1]],
                      "bh_spy": {"cagr": _cmp(bh_spy["CAGR"], p92["bh_spy"]["cagr"], TOL["cagr"]), "mdd": _cmp(bh_spy["MDD"], p92["bh_spy"]["mdd"], TOL["max_drawdown"])},
                      "bh_qqq": {"cagr": _cmp(bh_qqq["CAGR"], p92["bh_qqq"]["cagr"], TOL["cagr"]), "mdd": _cmp(bh_qqq["MDD"], p92["bh_qqq"]["mdd"], TOL["max_drawdown"])}}
    for key, anchor, post in (("spy", "post92_spy", p92["spy_ema125_5_2x_gold0"]), ("qqq", "post92_qqq", p92["qqq_ema75_1_2x_gold100"])):
        out["post_92"][key] = {}
        for vn, spec in variants.items():
            s = parity_run(frame, w, anchor, cell_of(anchor), spec)
            out["post_92"][key][vn] = {"cagr": _cmp(s["CAGR"], post["cagr"], TOL["cagr"]), "mdd": _cmp(s["MDD"], post["mdd"], TOL["max_drawdown"]),
                                        "vol": _cmp(s["VOL"], post["vol"], 0.01), "tpy": s["TPY"]}
    # post #84: EMA125 5% Gold25 on the six pairs
    w = wins["post_84"]
    out["post_84"] = {"window": [w.dates[0], w.dates[-1]]}
    base = {"kind": "ema", "n": 125, "tol": 0.05, "gold": 0.25}
    for key, (sig, asset, lev) in {"spy_2x": ("SPYSIM", "SPY", 2), "spy_3x": ("SPYSIM", "SPY", 3), "qqq_2x": ("QQQSIM", "QQQ", 2), "qqq_3x": ("QQQSIM", "QQQ", 3),
                                   "spy_qqq_2x": ("SPYSIM", "QQQ", 2), "spy_qqq_3x": ("SPYSIM", "QQQ", 3)}.items():
        post = p84[key]
        out["post_84"][key] = {}
        for vn, spec in variants.items():
            s = parity_run(frame, w, key, {**base, "signal": sig, "asset": asset, "lev": lev}, spec)
            out["post_84"][key][vn] = {"cagr": _cmp(s["CAGR"], post["cagr"], TOL["cagr"]), "mdd": _cmp(s["MDD"], post["mdd"], TOL["max_drawdown"]),
                                        "vol": _cmp(s["VOL"], post["vol"], 0.01), "sharpe": _cmp(s["S"], post["sharpe"], TOL["sharpe"])}
    # post #83 (1970)
    w = wins["post_83"]
    out["post_83"] = {"window": [w.dates[0], w.dates[-1]]}
    for key, anchor in (("sma200_0_3x_gold0", "gayed"), ("ema125_5_3x_gold0", "post83_pick")):
        post = p83[key]
        out["post_83"][key] = {}
        for vn, spec in variants.items():
            s = parity_run(frame, w, anchor, cell_of(anchor), spec)
            years = (w.dates[-1] - w.dates[0]).days / 365.25
            out["post_83"][key][vn] = {"cagr": _cmp(s["CAGR"], post["cagr"], TOL["cagr"]), "mdd": _cmp(s["MDD"], post["mdd"], TOL["max_drawdown"]),
                                        "sharpe": _cmp(s["S"], post["sharpe"], TOL["sharpe"]),
                                        "trades": {"post": post["trades"], "got": s["TPY"] * years, "switches_per_year": s["TPY"]}}
    bh83 = stats(bh(frame, "SPYSIM", w), np.ones(w.T, np.int8), G.daily_returns(frame, "CASHX", w), w.dates)
    win_cell = cell_of("post83_winner")
    out["post_83"]["winner"] = {}
    for vn, spec in variants.items():
        s = parity_run(frame, w, "post83_winner", win_cell, spec)
        out["post_83"]["winner"][vn] = {"final_multiple_of_bh": s["final"] / bh83["final"], "mdd_gap_to_bh_points": s["MDD"] - bh83["MDD"],
                                         "cagr": s["CAGR"], "mdd": s["MDD"], "post_multiple": 12.0, "post_mdd_gap_points": 0.128}
    out["post_83"]["bh_spy"] = {"cagr": bh83["CAGR"], "mdd": bh83["MDD"], "final": bh83["final"]}
    return out


# ---- the main grid -----------------------------------------------------------------------------------

def main_grid(frame: pd.DataFrame, w: G.Window, fresh: bool) -> G.GridResult:
    CACHE.mkdir(exist_ok=True)
    f_cells, f_ret = CACHE / "main_cells.pkl", CACHE / "main_returns.npy"
    if not fresh and f_cells.exists() and f_ret.exists():
        return G.GridResult(pd.read_pickle(f_cells), np.load(f_ret), w.dates, G.daily_returns(frame, "CASHX", w))
    res = G.run_grid(frame, w, G.FULL, G.Spec())
    res.cells.to_pickle(f_cells)
    np.save(f_ret, res.returns)
    return res


def top_cells(cells: pd.DataFrame, by: str, n: int = 10, era: str = "full") -> list[dict]:
    col = f"{by}_{era}"
    t = cells.sort_values(col, ascending=False).head(n)
    keep = ["signal", "asset", "kind", "n", "tol", "lev", "gold", f"S_{era}", f"CAGR_{era}", f"MDD_{era}", f"CALMAR_{era}", f"TPY_{era}"]
    return t[keep].to_dict("records")


def grid_block(cells: pd.DataFrame, res: G.GridResult, frame: pd.DataFrame, w: G.Window) -> dict:
    out: dict = {"n_cells": len(cells), "window": [w.dates[0], w.dates[-1]], "sessions": w.T, "pairs": {}}
    rc = res.rc
    for idx in ("SPYSIM", "QQQSIM"):
        out[f"bh_{idx[:3].lower()}"] = stats(bh(frame, idx, w), np.ones(w.T, np.int8), rc, w.dates)
    for (sig, asset), part in cells.groupby(["signal", "asset"], sort=False):
        key = f"{sig[:3]}->{asset}"
        bh_idx = out[f"bh_{asset.lower()}"]
        out["pairs"][key] = {
            "cells": len(part), "top_S": top_cells(part, "S", 10), "top_CAGR": top_cells(part, "CAGR", 5), "top_CALMAR": top_cells(part, "CALMAR", 5),
            "median_S": _f(part["S_full"].median()), "median_CAGR": _f(part["CAGR_full"].median()), "share_beating_bh_sharpe": _f((part["S_full"] > bh_idx["S"]).mean()),
            "share_beating_bh_cagr_and_mdd": _f(((part["CAGR_full"] > bh_idx["CAGR"]) & (part["MDD_full"] > bh_idx["MDD"])).mean()),
            "by_tol": part.groupby("tol").agg(S=("S_full", "median"), CAGR=("CAGR_full", "median"), TPY=("TPY_full", "median")).reset_index().to_dict("records"),
            "by_lookback": part.groupby("n").agg(S=("S_full", "median"), CAGR=("CAGR_full", "median"), TPY=("TPY_full", "median")).reset_index().to_dict("records"),
            "by_kind": part.groupby("kind").agg(S=("S_full", "median"), CAGR=("CAGR_full", "median")).reset_index().to_dict("records"),
            "by_gold": part.groupby("gold").agg(S=("S_full", "median"), CAGR=("CAGR_full", "median"), MDD=("MDD_full", "median")).reset_index().to_dict("records"),
            "by_lev": part.groupby("lev").agg(S=("S_full", "median"), CAGR=("CAGR_full", "median"), MDD=("MDD_full", "median")).reset_index().to_dict("records")}
    sub = cells[(cells["signal"] == "SPYSIM") & (cells["asset"] == "SPY") & (cells["kind"] == "ema") & (cells["lev"] == 3) & (cells["gold"] == 0.0)]
    out["heatmap_spy_ema_3x_gold0"] = {"CAGR": sub.pivot(index="n", columns="tol", values="CAGR_full").round(6).to_dict("split"),
                                      "S": sub.pivot(index="n", columns="tol", values="S_full").round(6).to_dict("split")}
    out["anchors"] = {}
    for name in ANCHORS:
        i = G.cell_index(G.FULL, **cell_of(name))
        row = cells.iloc[i]
        out["anchors"][name] = {**{f"{k}_{e}": _f(row[f"{k}_{e}"]) for e in G.ERAS for k in G.METRICS}, "index": i,
                                "rank_S": int((cells["S_full"] > row["S_full"]).sum() + 1), "of": len(cells)}
    return out


# ---- H2: the signal ---------------------------------------------------------------------------------

def signal_block(cells: pd.DataFrame) -> dict:
    key = ["asset", "kind", "n", "tol", "lev", "gold"]
    out: dict = {}
    for asset in ("QQQ", "SPY"):
        a = cells[(cells["asset"] == asset)]
        spy = a[a["signal"] == "SPYSIM"].set_index(key[1:])
        qqq = a[a["signal"] == "QQQSIM"].set_index(key[1:])
        d = spy["S_full"] - qqq["S_full"]
        dc = spy["CAGR_full"] - qqq["CAGR_full"]
        dm = spy["MDD_full"] - qqq["MDD_full"]
        out[asset] = {"pairs": len(d), "spy_signal_sharpe_wins": _f((d > 0).mean()), "mean_sharpe_gap": _f(d.mean()), "median_sharpe_gap": _f(d.median()),
                      "spy_signal_cagr_wins": _f((dc > 0).mean()), "spy_signal_mdd_better": _f((dm > 0).mean()), "median_mdd_gap": _f(dm.median()),
                      "wins_by_lev": {int(k): _f((d[d.index.get_level_values("lev") == k] > 0).mean()) for k in (2, 3)},
                      "wins_by_kind": {k: _f((d[d.index.get_level_values("kind") == k] > 0).mean()) for k in ("sma", "ema")},
                      "gap_hist": np.histogram(d.to_numpy(), bins=np.linspace(-0.6, 0.6, 13))[0].tolist()}
        for e in G.ERAS[1:]:
            de = spy[f"S_{e}"] - qqq[f"S_{e}"]
            out[asset][f"era_{e}"] = {"spy_signal_sharpe_wins": _f((de > 0).mean()), "median_sharpe_gap": _f(de.median())}
    base = {"kind": "ema", "n": 125, "tol": 0.05, "lev": 3, "gold": 0.25}
    pt = {}
    for label, sig, asset in (("SPY->QQQ", "SPYSIM", "QQQ"), ("QQQ->QQQ", "QQQSIM", "QQQ"), ("SPY->SPY", "SPYSIM", "SPY"), ("QQQ->SPY", "QQQSIM", "SPY")):
        row = cells.iloc[G.cell_index(G.FULL, signal=sig, asset=asset, **base)]
        pt[label] = {k: _f(row[f"{k}_full"]) for k in ("S", "CAGR", "MDD", "VOL", "TPY")}
    out["post_point"] = pt
    out["gap_hist_edges"] = np.linspace(-0.6, 0.6, 13).tolist()
    return out


# ---- H3: the post's score -----------------------------------------------------------------------------

def score_block(frame: pd.DataFrame, wl: G.Window) -> tuple[dict, G.GridResult]:
    ax = G.Axes(signals=("SPYSIM",), assets=("SPY",))
    res = G.run_grid(frame, wl, ax, G.Spec())
    cells = res.cells
    rc = res.rc
    bhr = bh(frame, "SPYSIM", wl)
    diffs = R.rolling_diffs(res.returns, bhr, rc, wl.dates)
    s_all = R.score(diffs)
    s_until = R.score(diffs, keep=lambda r: r["end"] <= 2010)
    s_after = R.score(diffs, keep=lambda r: r["start"] >= 2010)
    s_alt = R.score(diffs, winsor="windows")
    win_i = G.cell_index(ax, **{k: v for k, v in cell_of("post83_winner").items()})
    pick_i = G.cell_index(ax, **cell_of("post83_pick"))
    gayed_i = G.cell_index(ax, **cell_of("gayed"))
    order = np.argsort(-s_all)
    cells = cells.assign(score=s_all, score_until_2010=s_until, score_after_2010=s_after)
    top = cells.iloc[order[:10]][["kind", "n", "tol", "lev", "gold", "score", "score_until_2010", "score_after_2010", "S_full", "CAGR_full", "MDD_full", "TPY_full"]]
    # the post's "ranking until 2010" as a selection rule: the winner of the score over windows that end by 2010, followed afterwards
    pick_until = int(np.argmax(s_until))
    later = (wl.dates >= pd.Timestamp("2011-01-01"))
    r_later = res.returns[later].astype(float)
    ex_later = r_later - rc[later][:, None]
    s_later = ex_later.mean(axis=0) / ex_later.std(axis=0) * np.sqrt(252)
    cagr_later = np.expm1(np.log1p(r_later).sum(axis=0) / ((wl.dates[later][-1] - wl.dates[later][0]).days / 365.25))
    out = {"window": [wl.dates[0], wl.dates[-1]], "n_windows": len(diffs),
           "windows_by_length": {int(L): sum(1 for d in diffs if d["length"] == L) for L in R.LENGTHS},
           "winner_rank": R.rank_of(s_all, win_i), "pick_rank": R.rank_of(s_all, pick_i), "gayed_rank": R.rank_of(s_all, gayed_i), "of": len(cells),
           "winner_score": _f(s_all[win_i]), "top10": top.to_dict("records"),
           "winner_rank_winsor_windows": R.rank_of(s_alt, win_i), "top1_winsor_windows": cells.iloc[int(np.argmax(s_alt))][["kind", "n", "tol", "lev", "gold"]].to_dict(),
           "spearman_until2010_vs_all": R.spearman(s_until, s_all), "spearman_until2010_vs_after2010": R.spearman(s_until, s_after),
           "spearman_after_vs_all": R.spearman(s_after, s_all),
           "windows_until_2010": sum(1 for d in diffs if d["end"] <= 2010), "windows_from_2010": sum(1 for d in diffs if d["start"] >= 2010),
           "selection_until_2010": {"cell": cells.iloc[pick_until][["kind", "n", "tol", "lev", "gold"]].to_dict(), "rank_in_all_windows": R.rank_of(s_all, pick_until),
                                   "rank_in_windows_from_2010": R.rank_of(s_after, pick_until), "S_after_2011": _f(s_later[pick_until]), "S_after_2011_median_cell": _f(np.median(s_later)),
                                   "S_after_2011_pct_rank": _f((s_later < s_later[pick_until]).mean()), "CAGR_after_2011": _f(cagr_later[pick_until]),
                                   "CAGR_after_2011_median_cell": _f(np.median(cagr_later)), "winner_S_after_2011": _f(s_later[win_i]), "winner_CAGR_after_2011": _f(cagr_later[win_i])},
           "rank_hist": np.histogram2d(pd.Series(s_until).rank(pct=True), pd.Series(s_after).rank(pct=True), bins=10, range=[[0, 1], [0, 1]])[0].tolist(),
           "anchors_1970": {name: {k: _f(cells.iloc[G.cell_index(ax, **cell_of(name))][f"{k}_full"]) for k in G.METRICS} for name in ("gayed", "post83_pick", "post83_winner", "comment_4pct")
                            if cell_of(name)["signal"] == "SPYSIM" and cell_of(name)["asset"] == "SPY"},
           "bh_spy_1970": stats(bhr, np.ones(wl.T, np.int8), rc, wl.dates)}
    return out, res


def long_block(frame: pd.DataFrame, wl: G.Window, res_long: G.GridResult) -> dict:
    """H5 (switches), H6 (costs 1x, 2x, 3x) on the 1970 window, and the same-close / two-session runs."""
    rc = res_long.rc
    out: dict = {"switches": {}, "costs": {}}
    for name in ("gayed", "comment_4pct", "post83_pick", "post83_winner"):
        c = cell_of(name)
        out["costs"][name] = {}
        for m in (1, 2, 3):
            pos, r = G.cell_run(frame, wl, cost=COST * m, **c)
            s = stats(r, pos, rc, wl.dates)
            out["costs"][name][str(m)] = {k: s[k] for k in ("CAGR", "S", "MDD", "TPY")}
        out["switches"][name] = {"per_year": out["costs"][name]["1"]["TPY"], "total": out["costs"][name]["1"]["TPY"] * (wl.dates[-1] - wl.dates[0]).days / 365.25}
        out["costs"][name]["drop_3x"] = out["costs"][name]["1"]["CAGR"] - out["costs"][name]["3"]["CAGR"]
    return out


# ---- H4: the overfit battery ----------------------------------------------------------------------------

def overfit_block(cells: pd.DataFrame, res: G.GridResult, frame: pd.DataFrame, w: G.Window, score: dict, t0: float) -> tuple[dict, dict]:
    out: dict = {}
    p = pbo(res.returns, n_blocks=16, stat="sharpe")
    lg = np.array(p["logits"])
    counts, edges = np.histogram(lg, bins=np.linspace(-6, 6, 25))
    out["pbo"] = {"pbo": p["pbo"], "n_blocks": p["n_blocks"], "n_combinations": p["n_combinations"], "n_configs": int(res.returns.shape[1]), "logit_median": float(np.median(lg)),
                  "is_mean_best": float(np.mean(p["is_best"])), "oos_mean_best": float(np.mean(p["oos_best"])), "logit_counts": counts.tolist(), "logit_edges": edges.tolist()}
    t0 = tick("pbo", t0)
    # per pair PBO (4 x 1,320 columns)
    out["pbo_by_pair"] = {}
    for (sig, asset), part in cells.groupby(["signal", "asset"], sort=False):
        out["pbo_by_pair"][f"{sig[:3]}->{asset}"] = pbo(res.returns[:, part.index.to_numpy()], n_blocks=16, stat="sharpe")["pbo"]
    # eras
    e1, e2 = cells["S_e1"].to_numpy(), cells["S_e2"].to_numpy()
    out["eras"] = {"spearman_S": R.spearman(e1, e2), "spearman_CAGR": R.spearman(cells["CAGR_e1"], cells["CAGR_e2"]),
                   "spearman_MDD": R.spearman(cells["MDD_e1"], cells["MDD_e2"]),
                   "by_pair": {f"{sig[:3]}->{asset}": R.spearman(part["S_e1"], part["S_e2"]) for (sig, asset), part in cells.groupby(["signal", "asset"], sort=False)},
                   "top5pct_era1_in_top_half_era2": _f((pd.Series(e2).rank(pct=True)[pd.Series(e1).rank(pct=True) >= 0.95] > 0.5).mean()),
                   "best_era1": cells.iloc[int(np.argmax(e1))][["signal", "asset", "kind", "n", "tol", "lev", "gold", "S_e1", "S_e2"]].to_dict(),
                   "best_era2": cells.iloc[int(np.argmax(e2))][["signal", "asset", "kind", "n", "tol", "lev", "gold", "S_e1", "S_e2"]].to_dict(),
                   "rank_hist": np.histogram2d(pd.Series(e1).rank(pct=True), pd.Series(e2).rank(pct=True), bins=10, range=[[0, 1], [0, 1]])[0].tolist()}
    # Reality Check and SPA of every pair against SMA200 0% of the same (pair, leverage, gold)
    out["reality_check"] = {}
    kw = {"resamples": META["overfit"]["reality_check"]["resamples"], "block_mean": META["overfit"]["reality_check"]["mean_block_days"], "seed": SEED}
    for (sig, asset), part in cells.groupby(["signal", "asset"], sort=False):
        base = np.array([G.cell_index(G.FULL, signal=sig, asset=asset, kind="sma", n=200, tol=0.0, lev=int(r.lev), gold=float(r.gold)) for r in part.itertuples()])
        D = res.returns[:, part.index.to_numpy()].astype(float) - res.returns[:, base].astype(float)
        rcr = reality_check(D, **kw)
        out["reality_check"][f"{sig[:3]}->{asset}"] = {"rc_p": rcr["rc_p"], "spa_p": rcr["spa_p"], "N": rcr["N"], "best": part.iloc[rcr["k_best"]][["kind", "n", "tol", "lev", "gold"]].to_dict()}
    t0 = tick("eras and reality check", t0)
    # neighbours of the anchors
    out["neighbours"] = {}
    for name in ANCHORS:
        c = cell_of(name)
        i = G.cell_index(G.FULL, **c)
        nb = R.neighbours(G.FULL, c)
        s_nb = cells["S_full"].to_numpy()[nb]
        cg = cells["CAGR_full"].to_numpy()[nb]
        out["neighbours"][name] = {"n_neighbours": len(nb), "S": _f(cells["S_full"].iloc[i]), "neighbours_S_mean": _f(s_nb.mean()), "neighbours_S_min": _f(s_nb.min()),
                                   "neighbours_S_max": _f(s_nb.max()), "CAGR": _f(cells["CAGR_full"].iloc[i]), "neighbours_CAGR_mean": _f(cg.mean()),
                                   "neighbours_CAGR_min": _f(cg.min()), "share_neighbours_with_S_above_cell": _f((s_nb > cells["S_full"].iloc[i]).mean())}
    return out, p


# ---- execution, costs, tax ------------------------------------------------------------------------------

def execution_block(frame: pd.DataFrame, w: G.Window, rc: np.ndarray) -> dict:
    out: dict = {}
    for name in ANCHORS:
        c = cell_of(name)
        out[name] = {}
        for label, over in (("D+0", {"delay": 0}), ("D+1", {}), ("D+2", {"delay": 2}), ("cost 2x", {"cost": 2 * COST}), ("cost 3x", {"cost": 3 * COST}), ("no cost", {"cost": 0.0})):
            pos, r = G.cell_run(frame, w, **over, **c)
            s = stats(r, pos, rc, w.dates)
            out[name][label] = {k: s[k] for k in ("CAGR", "S", "MDD", "TPY")}
    return out


def taxed(frame: pd.DataFrame, w: G.Window, weights: pd.DataFrame, rate: float, schedule=None) -> dict:
    px = frame[list(weights.columns)].loc[w.dates]
    res = sim.simulate(weights, px, px, exec="close", cost=COST, min_change=0.0, tax_rate=rate, schedule=schedule)
    years = (w.dates[-1] - w.dates[0]).days / 365.25
    return {"cagr_gross": R.eq_cagr(res.gross.equity), "cagr_net": R.eq_cagr(res.net.equity),
            "drag": R.eq_cagr(res.gross.equity) - R.eq_cagr(res.net.equity), "mdd_net": float((res.net.equity / res.net.equity.cummax() - 1).min()),
            "liquidation_cagr": float((res.net.liquidation_after_tax / res.net.equity.iloc[0]) ** (1 / years) - 1)}


def anchor_weights(pos: np.ndarray, cell: dict, w: G.Window) -> pd.DataFrame:
    nxt = np.r_[pos[1:], pos[-1]].astype(float)
    fund = G.FUNDS[(cell["asset"], cell["lev"])]
    g = cell["gold"]
    return pd.DataFrame({fund: nxt, "GLDSIM": (1 - nxt) * g, "CASHX": (1 - nxt) * (1 - g)}, w.dates)


def tax_block(frame: pd.DataFrame, w: G.Window) -> dict:
    out = {}
    for name in ANCHORS:
        c = cell_of(name)
        pos, _ = G.cell_run(frame, w, **c)
        out[name] = taxed(frame, w, anchor_weights(pos, c, w), META["tax"]["rate"])
    return out


# ---- robustness: the window from 1988 (post-validation addition, not pre-registered) -----------------

FROM_1988, CRASH_DAY = "1988-01-01", "1987-10-19"


def from1988_block(frame: pd.DataFrame, w: G.Window, res: G.GridResult) -> dict:
    """The same grid and anchors without the 1987-10-19 session: one day moves the drawdowns, the D+0 versus D+1 gap and the
    era split. Added after the validation round; the registered window and verdicts are untouched."""
    w88 = G.make_window(frame, FROM_1988, END)
    r88 = G.run_grid(frame, w88, G.FULL, G.Spec())
    cells = r88.cells
    day = list(w.dates).index(pd.Timestamp(CRASH_DAY))
    crash = res.returns[day].astype(float)
    out: dict = {"window": [w88.dates[0], w88.dates[-1], w88.T], "crash_day": CRASH_DAY,
                 "crash_share_cells_below_minus_20pct": _f((crash < -0.20).mean()), "crash_median_cell_return": _f(np.median(crash)),
                 "crash_min_cell_return": _f(crash.min()), "era_spearman_S": R.spearman(cells["S_e1"], cells["S_e2"]),
                 "signal": {}, "anchors": {}}
    key = ["kind", "n", "tol", "lev", "gold"]
    for asset in ("QQQ", "SPY"):
        a = cells[cells["asset"] == asset]
        d = a[a["signal"] == "SPYSIM"].set_index(key)["S_full"] - a[a["signal"] == "QQQSIM"].set_index(key)["S_full"]
        out["signal"][asset] = {"spy_signal_sharpe_wins": _f((d > 0).mean()), "median_sharpe_gap": _f(d.median())}
    for name in ANCHORS:
        c = cell_of(name)
        out["anchors"][name] = {}
        for label, over in (("D+0", {"delay": 0}), ("D+1", {})):
            pos, r = G.cell_run(frame, w88, **over, **c)
            st = stats(r, pos, r88.rc, w88.dates)
            out["anchors"][name][label] = {k: st[k] for k in ("CAGR", "S", "MDD", "TPY")}
    return out


# ---- relative to buy-and-hold ----------------------------------------------------------------------

def relative_block(curves: dict[str, pd.Series], frame: pd.DataFrame, w: G.Window) -> dict:
    out = {}
    for name, (eq, idx) in curves.items():
        b = frame[idx].loc[w.dates]
        b = b / b.iloc[0]
        rel = relative_equity(eq, b)
        out[name] = {"benchmark": idx, "summary": relative_summary(rel),
                     "telltale": {str(y): telltale(windows(eq, b, y, warmup=0), y) for y in META["bars"]["relative_horizons"]}}
    return out


# ---- EQ5 ---------------------------------------------------------------------------------------------

def eq5_block(frame: pd.DataFrame, w: G.Window, t0: float) -> tuple[dict, dict]:
    variants = R.eq_variants()
    runs = {n: R.eq_run(frame, w, v, tax_rate=META["tax"]["rate"]) for n, v in variants.items()}
    out: dict = {"window": [w.dates[0], w.dates[-1]], "variants": {n: R.eq_summary(r) for n, r in runs.items()}, "legacy": META["eq5"]["legacy_reference"]}
    out["bh_spy"] = stats(bh(frame, "SPYSIM", w), np.ones(w.T, np.int8), G.daily_returns(frame, "CASHX", w), w.dates)
    out["bh_qqq"] = stats(bh(frame, "QQQSIM", w), np.ones(w.T, np.int8), G.daily_returns(frame, "CASHX", w), w.dates)
    eq5 = runs["EQ5_3x"]
    out["trade_days_per_year"] = {n: r.net.trade_days / ((w.dates[-1] - w.dates[0]).days / 365.25) for n, r in runs.items()}
    out["taxes_paid_eq5_3x"] = float(eq5.net.taxes["tax"].sum()) if "tax" in eq5.net.taxes else None
    t0 = tick("eq5 runs", t0)
    return out, runs


# ---- gates ---------------------------------------------------------------------------------------------

def _clean_gates(res: dict) -> dict:
    return _plain(res)


def gates_anchors(frame: pd.DataFrame, w: G.Window, res: G.GridResult, p: dict) -> dict:
    out = {}
    cfg = {k: v for k, v in GATE_CFG.items() if k != "pbo"}
    for name in ANCHORS:
        c = cell_of(name)
        i = G.cell_index(G.FULL, **c)
        eq = G.curve(res.returns[:, i], res.dates)
        g = run_gates(eq, config=cfg, seed=SEED, rerun=lambda m, c=c: G.curve(G.cell_run(frame, w, cost=COST * m, **c)[1], res.dates))
        g["gates"]["pbo"] = {"pbo": p["pbo"], "n_blocks": p["n_blocks"], "n_combinations": p["n_combinations"], "n_configs": int(res.returns.shape[1])}
        g["passes"]["pbo"] = bool(p["pbo"] < GATE_CFG["pbo"].get("max", 0.5))
        g["overall_pass"] = all(g["passes"].get(k, False) for k in REQUIRED)
        out[name] = _clean_gates(g)
    return out


def gates_eq5(frame: pd.DataFrame, w: G.Window, runs: dict) -> dict:
    v = R.eq_variants()
    eq = runs["EQ5_3x"].net.equity
    panel = np.stack([runs[n].net.equity.pct_change().fillna(0).to_numpy() for n in v], axis=1)
    g = run_gates(eq, config=GATE_CFG, seed=SEED, pbo_returns=panel,
                  rerun=lambda m: R.eq_run(frame, w, v["EQ5_3x"], cost=COST * m, tax_rate=META["tax"]["rate"]).net.equity)
    gross = run_gates(runs["EQ5_3x"].gross.equity, config={"dsr": GATE_CFG["dsr"]}, seed=SEED)
    out = _clean_gates(g)
    out["dsr_before_tax"] = _clean_gates(gross)["gates"]["dsr"]
    return out


# ---- hypotheses ---------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    h: dict = {}
    pa = s["parity"]["post_92"]
    gaps = {k: {"cagr_gap": pa[k]["A"]["cagr"]["gap"], "mdd_gap": pa[k]["A"]["mdd"]["gap"]} for k in ("spy", "qqq")}
    h["H1"] = {"gaps": gaps, "bar": {"cagr": TOL["cagr"], "mdd": TOL["max_drawdown"]},
               "pass": all(abs(v["cagr_gap"]) <= TOL["cagr"] and abs(v["mdd_gap"]) <= TOL["max_drawdown"] for v in gaps.values())}
    sg = s["signal_vs_asset"]
    pt = sg["post_point"]
    point = pt["SPY->QQQ"]["S"] > pt["QQQ->QQQ"]["S"] and pt["SPY->QQQ"]["S"] > pt["SPY->SPY"]["S"]
    h["H2"] = {"share_spy_signal_wins_on_qqq": sg["QQQ"]["spy_signal_sharpe_wins"], "pairs": sg["QQQ"]["pairs"], "point_sharpe": {k: v["S"] for k, v in pt.items()}, "point_holds": bool(point),
               "bar": 0.5, "pass": bool(sg["QQQ"]["spy_signal_sharpe_wins"] >= 0.5 and point)}
    sc = s["post_score"]
    h["H3"] = {"winner_rank": sc["winner_rank"], "of": sc["of"], "bar": 10, "pass": bool(sc["winner_rank"] <= 10)}
    ov = s["overfit"]
    h["H4"] = {"pbo": ov["pbo"]["pbo"], "era_spearman": ov["eras"]["spearman_S"], "honest_spearman": sc["spearman_until2010_vs_after2010"],
               "post_version_spearman": sc["spearman_until2010_vs_all"],
               "pass": bool(ov["pbo"]["pbo"] >= 0.5 and ov["eras"]["spearman_S"] < 0.5 and sc["spearman_until2010_vs_after2010"] < sc["spearman_until2010_vs_all"])}
    lg = s["long"]
    h["H5"] = {"sma200_switches_per_year": lg["switches"]["gayed"]["per_year"], "ema125_switches_per_year": lg["switches"]["post83_pick"]["per_year"],
               "pass": bool(lg["switches"]["gayed"]["per_year"] >= 4.0 and lg["switches"]["post83_pick"]["per_year"] <= 1.0)}
    h["H6"] = {"winner_cagr_drop": lg["costs"]["post83_winner"]["drop_3x"], "sma200_cagr_drop": lg["costs"]["gayed"]["drop_3x"],
               "pass": bool(lg["costs"]["post83_winner"]["drop_3x"] < 0.01 and lg["costs"]["gayed"]["drop_3x"] >= 0.01)}
    eq = s["eq5"]["variants"]["EQ5_3x"]
    dsr_p = s["gates_eq5"]["gates"]["dsr"]["p_value_family"]
    h["H7"] = {"cagr_net": eq["cagr_net"], "legacy_cagr": 0.2675, "gap": eq["cagr_net"] - 0.2675, "dsr_p_family": dsr_p, "dsr_p_program": s["gates_eq5"]["gates"]["dsr"]["p_value_program"],
               "n_trials_family": s["gates_eq5"]["gates"]["dsr"]["n_trials_family"],
               "pass": bool(abs(eq["cagr_net"] - 0.2675) <= 0.03 and dsr_p >= 0.05)}
    passing = {k: v["overall_pass"] for k, v in s["gates_anchors"].items()}
    passing["EQ5_3x"] = s["gates_eq5"]["overall_pass"]
    h["H8"] = {"overall_pass": passing, "n_passing": int(sum(passing.values())), "pass": bool(not any(passing.values()))}
    return h


# ---- the run -------------------------------------------------------------------------------------------

def run(fresh: bool = False) -> tuple[dict, pd.DataFrame, dict]:
    t0 = time.time()
    frame = load_prices(TICKERS)
    frame = frame.loc[:END]
    wins = windows_of(frame)
    t0 = tick(f"frame {frame.shape}, main window {wins['main'].dates[0]:%Y-%m-%d} to {wins['main'].dates[-1]:%Y-%m-%d} ({wins['main'].T} sessions)", t0)
    ds = {t: [frame[t].dropna().index[0].strftime("%Y-%m-%d"), frame[t].dropna().index[-1].strftime("%Y-%m-%d")] for t in TICKERS}
    s: dict = {"window": {k: [v.dates[0], v.dates[-1], v.T] for k, v in wins.items()}, "data": ds}
    s["parity"] = parity_block(frame, wins)
    t0 = tick("parity", t0)
    res = main_grid(frame, wins["main"], fresh)
    cells = res.cells
    t0 = tick("main grid", t0)
    s["grid"] = grid_block(cells, res, frame, wins["main"])
    s["signal_vs_asset"] = signal_block(cells)
    s["post_score"], res_long = score_block(frame, wins["long"])
    t0 = tick("post score (1970)", t0)
    s["long"] = long_block(frame, wins["long"], res_long)
    s["overfit"], p = overfit_block(cells, res, frame, wins["main"], s["post_score"], t0)
    t0 = tick("overfit", t0)
    s["execution"] = execution_block(frame, wins["main"], res.rc)
    s["tax"] = tax_block(frame, wins["main"])
    t0 = tick("execution and tax", t0)
    s["from_1988"] = from1988_block(frame, wins["main"], res)
    t0 = tick("window from 1988", t0)
    curves = {}
    for name in ANCHORS:
        i = G.cell_index(G.FULL, **cell_of(name))
        curves[name] = (G.curve(res.returns[:, i], res.dates), INDEX_OF[ANCHORS[name]["asset"]])
    s["eq5"], runs = eq5_block(frame, wins["main"], t0)
    curves["EQ5_3x"] = (runs["EQ5_3x"].gross.equity, "SPYSIM")
    s["relative"] = relative_block(curves, frame, wins["main"])
    s["gates_anchors"] = gates_anchors(frame, wins["main"], res, p)
    t0 = tick("gates (anchors)", t0)
    s["gates_eq5"] = gates_eq5(frame, wins["main"], runs)
    t0 = tick("gates (eq5)", t0)
    n_rows = LEDGER_ROWS
    s["trials"] = {"n_trials": META["n_trials"], "ledger_rows": n_rows, "n_family": trials.family_n(META["family"], rows=n_rows),
                   "n_program": trials.totals(rows=n_rows)["program"], "power": p_pass(years=39, sharpe=0.6, trials=trials.family_n(META["family"], rows=n_rows))}
    rel0 = json.loads((STUDY.parent / "000-sma200-band-overfit" / "results" / "summary.json").read_text())
    u1, u3 = rel0["universes"]["U1"], rel0["universes"]["U3"]
    s["related"] = {"trend_sleeve_000": {"pbo_S_u1": u1["pbo10"]["S"]["pbo"], "pbo_S_u3": u3["pbo10"]["S"]["pbo"], "pbo_blocks": u1["pbo10"]["S"]["n_blocks"],
                                         "plateau_min": rel0["plateau"]["min"], "plateau_max": rel0["plateau"]["max"], "plateau_anchors": rel0["plateau"]["anchors_cagr"],
                                         "h1_pass": rel0["hypotheses"]["H1"]["pass"], "h2_ranks": rel0["hypotheses"]["H2"]["ranks"], "h6_pass": rel0["hypotheses"].get("H6", {}).get("pass")}}
    s["hypotheses"] = hypotheses(s)
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    return _plain(s), frame, {"res": res, "res_long": res_long, "runs": runs, "wins": wins}


# ---- tables ----------------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def t_parity(s: dict) -> str:
    rows = []
    for key, label in (("spy", "SPY EMA125 5% 2x Gold0"), ("qqq", "QQQ EMA75 1% 2x Gold100")):
        for vn in ("A", "B", "C", "D"):
            v = s["parity"]["post_92"][key][vn]
            rows.append({"post": "#92", "rule": label, "variant": vn, "CAGR post": pc(v["cagr"]["post"], 2), "CAGR here": pc(v["cagr"]["got"], 2), "gap pp": f"{v['cagr']['gap'] * 100:+.2f}",
                         "MDD post": pc(v["mdd"]["post"], 2), "MDD here": pc(v["mdd"]["got"], 2), "gap pp ": f"{v['mdd']['gap'] * 100:+.2f}"})
    for key, label in (("spy_2x", "SPY 2x"), ("spy_3x", "SPY 3x"), ("qqq_2x", "QQQ 2x"), ("qqq_3x", "QQQ 3x"), ("spy_qqq_2x", "SPY -> QQQ 2x"), ("spy_qqq_3x", "SPY -> QQQ 3x")):
        for vn in ("A", "C"):
            v = s["parity"]["post_84"][key][vn]
            rows.append({"post": "#84", "rule": f"{label} EMA125 5% Gold25", "variant": vn, "CAGR post": pc(v["cagr"]["post"], 2), "CAGR here": pc(v["cagr"]["got"], 2),
                         "gap pp": f"{v['cagr']['gap'] * 100:+.2f}", "MDD post": pc(v["mdd"]["post"], 2), "MDD here": pc(v["mdd"]["got"], 2), "gap pp ": f"{v['mdd']['gap'] * 100:+.2f}"})
    for (key, label), vn in ((k, v) for k in (("sma200_0_3x_gold0", "SPY SMA200 0% 3x Gold0"), ("ema125_5_3x_gold0", "SPY EMA125 5% 3x Gold0")) for v in ("A", "C", "D")):
        v = s["parity"]["post_83"][key][vn]
        rows.append({"post": "#83", "rule": label, "variant": vn, "CAGR post": pc(v["cagr"]["post"], 2), "CAGR here": pc(v["cagr"]["got"], 2), "gap pp": f"{v['cagr']['gap'] * 100:+.2f}",
                     "MDD post": pc(v["mdd"]["post"], 2), "MDD here": pc(v["mdd"]["got"], 2), "gap pp ": f"{v['mdd']['gap'] * 100:+.2f}"})
    return markdown_table(rows, list(rows[0]))


def t_hypotheses(s: dict) -> str:
    rows = [{"H": k, "measured": json.dumps({a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items() if a != "pass"}, separators=(",", ":"))[:230], "pass": "yes" if v["pass"] else "no"}
            for k, v in s["hypotheses"].items()]
    return markdown_table(rows, ["H", "measured", "pass"])


def t_top(s: dict) -> str:
    rows = []
    for pair, v in s["grid"]["pairs"].items():
        for r in v["top_S"][:5]:
            rows.append({"pair": pair, "rule": f"{r['kind'].upper()}{r['n']} {r['tol'] * 100:g}% {r['lev']}x Gold{r['gold'] * 100:g}", "Sharpe": f"{r['S_full']:.2f}", "CAGR": pc(r["CAGR_full"]),
                         "MDD": pc(r["MDD_full"]), "switches/yr": f"{r['TPY_full']:.1f}"})
    return markdown_table(rows, list(rows[0]))


def t_plateau(s: dict) -> str:
    rows = []
    for pair, v in s["grid"]["pairs"].items():
        for r in v["by_tol"]:
            rows.append({"pair": pair, "tolerance": pc(r["tol"], 0), "median Sharpe": f"{r['S']:.2f}", "median CAGR": pc(r["CAGR"]), "median switches/yr": f"{r['TPY']:.1f}"})
    return markdown_table(rows, list(rows[0]))


def t_signal(s: dict) -> str:
    sg = s["signal_vs_asset"]
    rows = [{"asset": a, "pairs": v["pairs"], "SPY signal wins on Sharpe": pc(v["spy_signal_sharpe_wins"]), "median Sharpe gap": f"{v['median_sharpe_gap']:+.3f}",
             "SPY signal wins on CAGR": pc(v["spy_signal_cagr_wins"]), "SPY signal shallower MDD": pc(v["spy_signal_mdd_better"]), "median MDD gap (pp)": f"{v['median_mdd_gap'] * 100:+.1f}"}
            for a, v in ((k, sg[k]) for k in ("QQQ", "SPY"))]
    pt = [{"signal -> asset": k, "Sharpe": f"{v['S']:.2f}", "CAGR": pc(v["CAGR"]), "MDD": pc(v["MDD"]), "vol": pc(v["VOL"]), "switches/yr": f"{v['TPY']:.1f}"} for k, v in sg["post_point"].items()]
    return markdown_table(rows, list(rows[0])) + "\n\n" + markdown_table(pt, list(pt[0]))


def t_signal_eras(s: dict) -> str:
    sg = s["signal_vs_asset"]
    rows = [{"asset": a, "era 1987-99 wins": pc(sg[a]["era_e1"]["spy_signal_sharpe_wins"]), "era 1 median gap": f"{sg[a]['era_e1']['median_sharpe_gap']:+.3f}",
             "era 2000-26 wins": pc(sg[a]["era_e2"]["spy_signal_sharpe_wins"]), "era 2 median gap": f"{sg[a]['era_e2']['median_sharpe_gap']:+.3f}"} for a in ("QQQ", "SPY")]
    return markdown_table(rows, list(rows[0]))


def t_from1988(s: dict) -> str:
    f = s["from_1988"]
    rows = [{"rule": k, "D+1 CAGR": pc(v["D+1"]["CAGR"]), "D+0 CAGR": pc(v["D+0"]["CAGR"]), "D+0 minus D+1 pp": f"{(v['D+0']['CAGR'] - v['D+1']['CAGR']) * 100:+.2f}",
             "D+1 MDD (from 1988)": pc(v["D+1"]["MDD"]), "D+1 MDD (main window)": pc(s["execution"][k]["D+1"]["MDD"])} for k, v in f["anchors"].items()]
    return markdown_table(rows, list(rows[0]))


def t_score(s: dict) -> str:
    sc = s["post_score"]
    rows = [{"rank": i + 1, "rule": f"{r['kind'].upper()}{r['n']} {r['tol'] * 100:g}% {r['lev']}x Gold{r['gold'] * 100:g}", "score": f"{r['score']:.3f}", "Sharpe": f"{r['S_full']:.2f}",
             "CAGR": pc(r["CAGR_full"]), "MDD": pc(r["MDD_full"])} for i, r in enumerate(sc["top10"])]
    return markdown_table(rows, list(rows[0]))


def t_overfit(s: dict) -> str:
    ov, sc = s["overfit"], s["post_score"]
    rows = [{"measure": "PBO, CSCV 16 blocks, 5,280 cells", "value": f"{ov['pbo']['pbo']:.3f}"}]
    rows += [{"measure": f"PBO {k} (1,320 cells)", "value": f"{v:.3f}"} for k, v in ov["pbo_by_pair"].items()]
    rows += [{"measure": "Spearman of Sharpe, era 1 against era 2", "value": f"{ov['eras']['spearman_S']:.3f}"},
             {"measure": "Spearman of CAGR, era 1 against era 2", "value": f"{ov['eras']['spearman_CAGR']:.3f}"},
             {"measure": "Spearman of MDD, era 1 against era 2", "value": f"{ov['eras']['spearman_MDD']:.3f}"},
             {"measure": "post's check: score until 2010 against all windows", "value": f"{sc['spearman_until2010_vs_all']:.3f}"},
             {"measure": "honest check: score until 2010 against windows from 2010", "value": f"{sc['spearman_until2010_vs_after2010']:.3f}"}]
    rows += [{"measure": f"Reality Check / SPA p, {k} against SMA200 0%", "value": f"{v['rc_p']:.3f} / {v['spa_p']:.3f}"} for k, v in ov["reality_check"].items()]
    return markdown_table(rows, ["measure", "value"])


def t_costs(s: dict) -> str:
    rows = []
    for name, v in s["execution"].items():
        rows.append({"rule": name, **{k: f"{v[k]['CAGR'] * 100:.1f}% / {v[k]['S']:.2f}" for k in ("no cost", "D+1", "cost 2x", "cost 3x", "D+0", "D+2")}})
    return markdown_table(rows, list(rows[0]))


def t_tax(s: dict) -> str:
    rows = [{"rule": k, "CAGR before tax (sim, both-sides cost)": pc(v["cagr_gross"]), "after 15% tax": pc(v["cagr_net"]), "drag pp": f"{v['drag'] * 100:.2f}", "MDD after tax": pc(v["mdd_net"], 0),
             "liquidation CAGR": pc(v["liquidation_cagr"])} for k, v in s["tax"].items()]
    return markdown_table(rows, list(rows[0]))


def t_eq5(s: dict) -> str:
    rows = [{"variant": k, "CAGR before tax": pc(v["cagr_gross"]), "after 15% tax": pc(v["cagr_net"]), "MDD after tax": pc(v["mdd_net"], 0), "Sharpe after tax (raw, no T-bill deduction)": f"{v['sharpe_net']:.2f}"}
            for k, v in s["eq5"]["variants"].items()]
    return markdown_table(rows, list(rows[0]))


def t_gates(s: dict) -> str:
    rows = []
    for k, v in {**s["gates_anchors"], "EQ5_3x": s["gates_eq5"]}.items():
        p = v["passes"]
        d = v["gates"]["dsr"]
        rows.append({"series": k, **{g: ("pass" if p.get(g) else "fail") for g in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress")}, "DSR p (family)": f"{d['p_value_family']:.3f}",
                     "overall": "pass" if v["overall_pass"] else "fail"})
    return markdown_table(rows, list(rows[0]))


def t_relative(s: dict) -> str:
    rows = []
    for k, v in s["relative"].items():
        t5, t10 = v["telltale"]["5"], v["telltale"]["10"]
        rows.append({"series": k, "benchmark": v["benchmark"], "end ratio": f"{v['summary']['end']:.2f}", "excess CAGR": pc(v["summary"]["excess_cagr"]), "ahead 5y": pc(t5["p_gt1"], 0), "ahead 10y": pc(t10["p_gt1"], 0)})
    return markdown_table(rows, list(rows[0]))


TABLES = [t_parity, t_hypotheses, t_top, t_plateau, t_signal, t_signal_eras, t_from1988, t_score, t_overfit, t_costs, t_tax, t_eq5, t_gates, t_relative]


# ---- figures -------------------------------------------------------------------------------------------

def figures(s: dict, frame: pd.DataFrame, art: dict | None) -> None:
    from oq_tools.report import charts

    ASSETS.mkdir(exist_ok=True)
    w = G.make_window(frame, s["window"]["main"][0], s["window"]["main"][1])
    res = art["res"] if art else G.GridResult(pd.read_pickle(CACHE / "main_cells.pkl"), np.load(CACHE / "main_returns.npy"), w.dates, G.daily_returns(frame, "CASHX", w))
    sub = "Main window 1987-2026; decision at the close, trade at the next, 5 bps a side; before tax"
    show = {"post92_spy": "SPY EMA125 5% 2x Gold0", "post92_qqq": "QQQ EMA75 1% 2x Gold100", "post83_pick": "SPY EMA125 5% 3x Gold0", "post84_cross": "SPY->QQQ EMA125 5% 3x Gold25", "gayed": "SPY SMA200 0% 3x"}
    d = {label: G.curve(res.returns[:, G.cell_index(G.FULL, **cell_of(k))], res.dates) for k, label in show.items()}
    for label, col in (("SPY buy and hold", "SPYSIM"), ("QQQ buy and hold", "QQQSIM")):
        x = frame[col].loc[w.dates]
        d[label] = x / x.iloc[0]
    charts.save(charts.line(pd.DataFrame(d), title="Growth of 1: the anchors against buy and hold", log=True, benchmark="SPY buy and hold", dashes=True, y_title="growth of 1 (log)", subtitle=sub), ASSETS / "fig01-anchors-growth.png")

    hm = s["grid"]["heatmap_spy_ema_3x_gold0"]["CAGR"]
    df = pd.DataFrame(hm["data"], index=[f"EMA{n}" for n in hm["index"]], columns=[f"{c * 100:g}%" for c in hm["columns"]])
    charts.save(charts.heatmap(df, title="CAGR by lookback and tolerance, SPY -> SPY 3x Gold0, EMA", text=df.map(lambda v: f"{v * 100:.1f}"),
                               subtitle="Rows: lookback; columns: tolerance; each cell printed in %; main window"), ASSETS / "fig02-heatmap-lookback-tolerance.png")

    sg = s["signal_vs_asset"]
    edges = sg["gap_hist_edges"]
    lab = [f"{a:+.1f}" for a in edges[:-1]]
    hist = pd.DataFrame({f"asset {a}": np.array(sg[a]["gap_hist"]) / sum(sg[a]["gap_hist"]) for a in ("QQQ", "SPY")}, index=lab)
    charts.save(charts.bar(hist, title="Sharpe with the SPY signal minus Sharpe with the QQQ signal", value_format="{:.0%}", y_title="share of the 1,320 pairs",
                           subtitle="Bins are the lower edge of the gap; positive means the SPY average is the better signal; main window"), ASSETS / "fig03-signal-gap.png")

    eh = np.array(s["overfit"]["eras"]["rank_hist"])
    lab10 = [f"{i * 10}-{i * 10 + 10}" for i in range(10)]
    dec = pd.DataFrame(eh / eh.sum(), index=lab10, columns=lab10)
    charts.save(charts.heatmap(dec, title="Sharpe percentile of each cell in 1987-1999 against 2000-2026", text=dec.map(lambda v: f"{v * 100:.1f}"),
                               subtitle=f"Rows: percentile in era 1; columns: era 2; share of the 5,280 cells (%); Spearman {s['overfit']['eras']['spearman_S']:.2f}"), ASSETS / "fig04-eras-rank.png")

    pb = s["overfit"]["pbo"]
    e = np.array(pb["logit_edges"])
    hist = pd.DataFrame({"share of splits": np.array(pb["logit_counts"]) / sum(pb["logit_counts"])}, index=[f"{a:.1f}" for a in (e[:-1] + e[1:]) / 2])
    charts.save(charts.bar(hist, title="CSCV logits of the in-sample winner (16 blocks, 5,280 cells)", value_format="{:.0%}", y_title="share of the 12,870 splits",
                           subtitle=f"A logit below zero means the in-sample winner ranks below the median out of sample; PBO {pb['pbo']:.2f}"), ASSETS / "fig05-pbo-logits.png")

    eq = {"EQ5_3x (15% tax)": art["runs"]["EQ5_3x"].net.equity / 10_000, "EQ5_3x (before tax)": art["runs"]["EQ5_3x"].gross.equity / 10_000} if art else None
    if eq is None:
        runs = {"EQ5_3x": R.eq_run(frame, w, R.eq_variants()["EQ5_3x"], tax_rate=META["tax"]["rate"])}
        eq = {"EQ5_3x (15% tax)": runs["EQ5_3x"].net.equity / 10_000, "EQ5_3x (before tax)": runs["EQ5_3x"].gross.equity / 10_000}
    for label, col in (("SPY buy and hold", "SPYSIM"), ("QQQ buy and hold", "QQQSIM")):
        x = frame[col].loc[w.dates]
        eq[label] = x / x.iloc[0]
    charts.save(charts.line(pd.DataFrame(eq), title="Growth of 1: EQ5_3x against buy and hold", log=True, benchmark="SPY buy and hold", dashes=True, y_title="growth of 1 (log)",
                            subtitle="Five legs, each on its own average, 20% each, monthly rebalance, 5 bps a side"), ASSETS / "fig06-eq5-growth.png")

    rel = {}
    for k, label in (("post83_pick", "SPY EMA125 5% 3x Gold0"), ("post92_spy", "SPY EMA125 5% 2x Gold0"), ("gayed", "SPY SMA200 0% 3x")):
        c = G.curve(res.returns[:, G.cell_index(G.FULL, **cell_of(k))], res.dates)
        b = frame["SPYSIM"].loc[w.dates]
        rel[label] = relative_equity(c, b / b.iloc[0])
    rel["EQ5_3x"] = relative_equity(eq["EQ5_3x (before tax)"], eq["SPY buy and hold"])
    charts.save(charts.line(pd.DataFrame(rel), title="Strategy over SPY buy and hold (the telltale)", log=True, dashes=True, y_title="ratio (log)",
                            subtitle="Above 1 the strategy is ahead of SPY; every curve starts at 1 on 1987-03-11"), ASSETS / "fig07-telltale.png")

    sc = s["post_score"]
    rh = np.array(sc["rank_hist"])
    dec = pd.DataFrame(rh / rh.sum(), index=lab10, columns=lab10)
    charts.save(charts.heatmap(dec, title="The post's score: windows ending by 2010 against windows starting in 2010 or later", text=dec.map(lambda v: f"{v * 100:.1f}"),
                               subtitle=f"Rows: percentile of the 1,320 SPY -> SPY cells in the first; columns: the second; Spearman {sc['spearman_until2010_vs_after2010']:.2f}"), ASSETS / "fig08-score-until-2010.png")

    pr = s["grid"]["pairs"]
    d = pd.DataFrame({k: [r["TPY"] for r in v["by_tol"]] for k, v in pr.items()}, index=[f"{r['tol'] * 100:g}%" for r in next(iter(pr.values()))["by_tol"]])
    charts.save(charts.bar(d, title="Switches a year by tolerance (median of the cells)", value_format="{:.1f}", y_title="switches a year", subtitle="Each bar is the median over the cells of the pair at that tolerance; main window"),
                ASSETS / "fig09-switches-by-tolerance.png")


def render(summary: dict, frame: pd.DataFrame, art: dict | None = None) -> None:
    RESULTS.mkdir(exist_ok=True)
    figures(summary, frame, art)
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")


def main() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    if "--render" in sys.argv:
        frame = load_prices(TICKERS).loc[:END]
        render(json.loads((RESULTS / "summary.json").read_text()), frame)
        return
    summary, frame, art = run(fresh="--fresh" in sys.argv)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    render(summary, frame, art)
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
