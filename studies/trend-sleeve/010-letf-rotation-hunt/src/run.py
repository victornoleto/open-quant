"""Study trend-sleeve/010: five LETF rotation families in one search. One entry point:
`uv run python studies/trend-sleeve/010-letf-rotation-hunt/src/run.py` (writes results/summary.json, results/tables.md and assets/fig*.png;
every number of the REPORT is in the summary).

Sections: the data, parity with the legacy numbers (pass `legacy`), the search of 366 configurations (pass `main`) and the order of the
families (H2, H3), the signal source (main signals against legacy signals on the same window), the overfit battery (PBO, eras), the deflated
Sharpe at the honest n (H5), the relative equity against SPY and QQQ (H6, H7), tax (H8), cohorts (H10), robustness, the gates (H9) and the
verdict of every hypothesis.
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
import engine as E  # noqa: E402
import rules as R  # noqa: E402

from oq_tools.core import market, sim  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.pbo import pbo  # noqa: E402
from oq_tools.validation.power import p_pass  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402

META, STUDY = R.META, R.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 10_000
BARS = META["bars"]
ANCH = {k: v["id"] for k, v in META["anchors"].items()}
WINNER, CANON, T1C, POST = ANCH["winner"], ANCH["canonical"], ANCH["t1c"], ANCH["post_stated"]
GATE_CFG = {k: v for k, v in META["validation"].items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
LEDGER_ROWS = META["validation"]["dsr"]["ledger_rows"]
TICKERS = META["datasets"]["tickers"]
FAMILY_NAME = {"t1": "T1 one fund", "t2": "T2 HFEA basket", "t3": "T3 composite signal", "t4": "T4 cross-sectional", "t5": "T5 vol target"}
HORIZONS = META["windows"]["rolling"]["horizons"]
COHORTS = META["windows"]["cohorts"]
POST_N = META["post_numbers"]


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
    if isinstance(o, pd.Timestamp):
        return o.strftime("%Y-%m-%d")
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, int)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return _f(o)
    return o


# ---- the matrices ---------------------------------------------------------------------------------------------

def matrix(m: R.Market, cfgs: list[R.Cfg], pass_: str, w: R.Window, *, delay: int, cost: float) -> np.ndarray:
    """T x len(cfgs) net daily returns of every configuration of one pass over a window."""
    cols = []
    for c in cfgs:
        W, series = R.target(m, c, pass_)
        cols.append(E.net_returns(W, m.returns_matrix(series), w.i0, w.T, delay=delay, cost=cost))
    return np.column_stack(cols)


def bench(m: R.Market, series: str, w: R.Window) -> np.ndarray:
    """Buy-and-hold daily returns over the window (day 0 is the base: 0)."""
    r = m.returns(series)[w.i0:w.i0 + w.T].copy()
    r[0] = 0.0
    return r


def table_of(cfgs: list[R.Cfg], R_: np.ndarray, rc: np.ndarray, w: R.Window, tag: str, eras: bool = False) -> pd.DataFrame:
    """One row per configuration with its metrics, columns suffixed by `tag` (and by `_e1` / `_e2` for the two eras)."""
    years = E.years_between(w.dates)
    m_ = E.matrix_metrics(R_, rc, years)
    df = pd.DataFrame({"id": [c.id for c in cfgs], "family": [c.family for c in cfgs], "sub": [c.sub for c in cfgs]})
    for k, v in m_.items():
        df[f"{k}_{tag}"] = v
    if eras:
        b = int(np.searchsorted(w.dates, pd.Timestamp(META["windows"]["eras"]["split"])))
        for name, (lo, hi) in (("e1", (0, b)), ("e2", (b, w.T))):
            part = E.matrix_metrics(R_[lo:hi], rc[lo:hi], E.years_between(w.dates[lo:hi]))
            for k in ("CAGR", "S", "SORTINO", "MDD"):
                df[f"{k}_{name}"] = part[k]
    return df


def spearman(a, b) -> float:
    s = pd.DataFrame({"a": np.asarray(a, float), "b": np.asarray(b, float)}).dropna()
    return float(s["a"].rank().corr(s["b"].rank()))


def row_of(cells: pd.DataFrame, cid: str) -> pd.Series:
    return cells.loc[cells["id"] == cid].iloc[0]


def best_per(cells: pd.DataFrame, col: str, by: str = "family") -> dict:
    out = {}
    for key, part in cells.groupby(by, sort=False):
        r = part.loc[part[col].idxmax()]
        out[key] = {"id": r["id"], **{k: _f(r[k]) for k in cells.columns if k.endswith(("_main", "_legacy", "_sig")) and isinstance(r[k], (float, np.floating))}}
    return out


def pick(cells: pd.DataFrame, cid: str, tag: str) -> dict:
    r = row_of(cells, cid)
    return {k: _f(r[f"{k}_{tag}"]) for k in ("CAGR", "VOL", "S", "S_RAW", "SORTINO", "MDD")}


# ---- block: data ------------------------------------------------------------------------------------------------

def data_block(frame: pd.DataFrame, m: R.Market) -> dict:
    ds = {}
    for t in TICKERS:
        s = frame[t].dropna()
        ds[t] = [s.index[0].strftime("%Y-%m-%d"), s.index[-1].strftime("%Y-%m-%d")]
    ptax = market.load_ptax()
    ds["PTAX"] = [ptax.index[0].strftime("%Y-%m-%d"), ptax.index[-1].strftime("%Y-%m-%d")]
    return {"history": ds, "calendar": [m.idx[0], m.idx[-1], len(m.idx)]}


# ---- block: parity (pass legacy) ----------------------------------------------------------------------------

def stats_of(r: np.ndarray, rc: np.ndarray, spy: np.ndarray, dates: pd.DatetimeIndex) -> dict:
    s = E.summarize(r, rc, dates)
    eq, bq = E.curve(r, dates), E.curve(spy, dates)
    s["pct_above_spy"] = relative_summary(relative_equity(eq, bq))["pct_above"]
    s["final_ratio_spy"] = float(eq.iloc[-1] / bq.iloc[-1])
    return s


def parity_block(cells: pd.DataFrame, Rl: np.ndarray, cfgs: list[R.Cfg], rc: np.ndarray, spy: np.ndarray, w: R.Window) -> dict:
    ids = {c.id: i for i, c in enumerate(cfgs)}
    out = {"window": [w.dates[0], w.dates[-1], w.T]}
    out["anchors"] = {name: stats_of(Rl[:, ids[cid]], rc, spy, w.dates) for name, cid in ANCH.items()}
    out["spy"] = E.summarize(spy, rc, w.dates)
    bars = BARS["h1"]
    a, t1, sp = out["anchors"]["winner"], out["anchors"]["t1c"], out["spy"]
    out["gaps"] = {"winner_sharpe_raw": a["S_RAW"] - bars["winner_sharpe_raw"][0], "winner_cagr": a["CAGR"] - bars["winner_cagr"][0],
                   "t1c_sharpe_raw": t1["S_RAW"] - bars["t1c_sharpe_raw"][0], "spy_sharpe_raw": sp["S_RAW"] - bars["spy_sharpe_raw"][0]}
    out["best_by_family"] = best_per(cells, "SORTINO_legacy")
    out["post"] = {"t1c": POST_N["t1c"], "t3_winner": POST_N["t3_winner"], "spy": POST_N["spy"], "legacy_report": POST_N["legacy_report"]}
    iter022 = [f"t3d_k{k}" for k in (2, 3)] + [f"t3d_ext_{t}_k{k}" for t in "bcdef" for k in (2, 3)]
    p = pbo(Rl[:, [ids[i] for i in iter022]], n_blocks=10, stat="sharpe")
    out["pbo_iter022"] = {"pbo": p["pbo"], "n_configs": len(iter022), "n_blocks": p["n_blocks"], "post": POST_N["gates"]["pbo"]}
    return out


# ---- block: the search (pass main) --------------------------------------------------------------------------------

def search_block(cells: pd.DataFrame, Rm: np.ndarray, cfgs: list[R.Cfg], rc: np.ndarray, spy: np.ndarray, qqq: np.ndarray, w: R.Window) -> dict:
    out: dict = {"window": [w.dates[0], w.dates[-1], w.T]}
    col = "SORTINO_main"
    n = len(cells)
    rank = lambda cid: int((cells[col] > row_of(cells, cid)[col]).sum() + 1)  # noqa: E731
    out["best_by_family"] = best_per(cells, col)
    out["best_by_sub"] = best_per(cells, col, "sub")
    best_fam = {f: v[col] for f, v in out["best_by_family"].items()}
    out["family_margin"] = {f: best_fam["t3"] - best_fam[f] for f in R.FAMILIES if f != "t3"}
    out["anchors"] = {name: {"id": cid, "rank_sortino": rank(cid), "rank_sharpe": int((cells["S_main"] > row_of(cells, cid)["S_main"]).sum() + 1),
                             **pick(cells, cid, "main")} for name, cid in ANCH.items()}
    out["winner_rank_share"] = out["anchors"]["winner"]["rank_sortino"] / n
    t3b = cells[cells["id"].str.startswith("t3b")]  # the VIX-managed one: ZROZ-only before VXX exists (2009-01-30 plus its warm-up)
    out["t3b"] = {"ids": list(t3b["id"]), "SORTINO": [float(x) for x in t3b[col]], "rank": [rank(i) for i in t3b["id"]],
                  "share_days_before_2010": float((pd.DatetimeIndex(w.dates) < pd.Timestamp("2010-02-01")).mean())}
    out["top10"] = [{"id": r["id"], "family": r["family"], **{k: _f(r[f"{k}_main"]) for k in ("CAGR", "S", "SORTINO", "MDD")}}
                    for _, r in cells.sort_values(col, ascending=False).head(10).iterrows()]
    out["family_stats"] = {f: {"n": int((cells.family == f).sum()), "best": _f(part[col].max()), "median": _f(part[col].median()), "worst": _f(part[col].min()),
                               "share_above_spy_sortino": _f((part[col] > E.sortino(spy)).mean())} for f, part in cells.groupby("family", sort=False)}
    out["spy"] = E.summarize(spy, rc, w.dates)
    out["qqq"] = E.summarize(qqq, rc, w.dates)
    out["post_stated_vs_winner"] = {"post_stated": pick(cells, POST, "main"), "winner": pick(cells, WINNER, "main")}
    out["post"] = {k: POST_N[k] for k in ("t1c", "t2_best", "t3_winner", "t4b", "t5", "spy")}
    return out


def signal_block(cells: pd.DataFrame) -> dict:
    """Main signals against legacy signals on the same window, the same close and no cost: only the source of the signal differs."""
    d = cells["SORTINO_sig"] - cells["SORTINO_leg2"]
    out = {"spearman_sortino": spearman(cells["SORTINO_sig"], cells["SORTINO_leg2"]), "mean_gap": _f(d.mean()), "share_main_better": _f((d > 0).mean()),
           "by_family": {f: {"mean_sortino_underlying": _f(p["SORTINO_sig"].mean()), "mean_sortino_fund": _f(p["SORTINO_leg2"].mean()), "mean_gap": _f((p["SORTINO_sig"] - p["SORTINO_leg2"]).mean()),
                             "median_gap": _f((p["SORTINO_sig"] - p["SORTINO_leg2"]).median())} for f, p in cells.groupby("family", sort=False)}}
    out["anchors"] = {name: {"underlying": _f(row_of(cells, cid)["SORTINO_sig"]), "fund": _f(row_of(cells, cid)["SORTINO_leg2"])} for name, cid in ANCH.items()}
    return out


def overfit_block(cells: pd.DataFrame, Rm: np.ndarray) -> tuple[dict, dict]:
    p = pbo(Rm, n_blocks=META["overfit"]["pbo"]["blocks"], stat="sharpe")
    lg = np.array(p["logits"])
    counts, edges = np.histogram(lg, bins=np.linspace(-6, 6, 25))
    out = {"pbo": {"pbo": p["pbo"], "n_blocks": p["n_blocks"], "n_combinations": p["n_combinations"], "n_configs": int(Rm.shape[1]), "logit_median": float(np.median(lg)),
                   "is_mean_best": float(np.mean(p["is_best"])), "oos_mean_best": float(np.mean(p["oos_best"])), "logit_counts": counts.tolist(), "logit_edges": edges.tolist()},
           "eras": {"spearman_S": spearman(cells["S_e1"], cells["S_e2"]), "spearman_SORTINO": spearman(cells["SORTINO_e1"], cells["SORTINO_e2"]),
                    "by_family": {f: spearman(part["S_e1"], part["S_e2"]) if len(part) >= 3 else None for f, part in cells.groupby("family", sort=False)},
                    "winner": {"S_e1": _f(row_of(cells, WINNER)["S_e1"]), "S_e2": _f(row_of(cells, WINNER)["S_e2"]),
                               "rank_e1": int((cells["S_e1"] > row_of(cells, WINNER)["S_e1"]).sum() + 1), "rank_e2": int((cells["S_e2"] > row_of(cells, WINNER)["S_e2"]).sum() + 1)},
                    "best_e1": {"id": cells.loc[cells["S_e1"].idxmax(), "id"], "S_e1": _f(cells["S_e1"].max())},
                    "best_e2": {"id": cells.loc[cells["S_e2"].idxmax(), "id"], "S_e2": _f(cells["S_e2"].max())}}}
    return out, p


def dsr_block(rw: np.ndarray, dates: pd.DatetimeIndex, n_family: int, rc: np.ndarray) -> dict:
    # `p_by_n` is the DSR of the raw daily returns (what `run_gates` also reads: it takes an equity curve); `p_by_n_excess` is the
    # registered metric (`meta.yaml` metrics.S: Sharpe in excess of CASHX), added after the first run (see the REPORT's Caveats).
    s = pd.Series(rw[1:], dates[1:])
    se = pd.Series((rw - rc)[1:], dates[1:])
    ns = {"n_hunt": META["n_hunt"], "post_426": POST_N["gates"]["n_trials"], "n_trials": META["n_trials"], "n_rebuilt": 366, "n_family": n_family}
    return {"p_by_n": {k: dsr(s, v)["p_value"] for k, v in ns.items()}, "p_by_n_excess": {k: dsr(se, v)["p_value"] for k, v in ns.items()}, "n": ns,
            "sr_periodic": dsr(s, 2)["sr"], "sr_periodic_excess": dsr(se, 2)["sr"], "post_p": POST_N["gates"]["dsr_p"]}


# ---- block: relative equity ---------------------------------------------------------------------------------------

def rolling_block(eq: pd.Series, bq: pd.Series) -> dict:
    out = {}
    for y in HORIZONS:
        win = windows(eq, bq, y, warmup=0)
        monthly = win.groupby(win["start"].dt.to_period("M")).head(1)
        q = monthly["ratio"].to_numpy()
        lose = q[q < 1]
        out[str(y)] = {"n_windows": int(len(q)), "share_gt1": float((q > 1).mean()), "worst": float(q.min()), "median": float(np.median(q)),
                       "n_losing": int(len(lose)), "median_losing": _f(np.median(lose)) if len(lose) else None, "telltale_daily": telltale(win, y)}
    return out


def relative_block(rets: dict[str, np.ndarray], spy: np.ndarray, qqq: np.ndarray, dates: pd.DatetimeIndex, rc: np.ndarray) -> dict:
    curves = {k: E.curve(v, dates) for k, v in rets.items()}
    sb, qb = E.curve(spy, dates), E.curve(qqq, dates)
    out = {}
    for name, eq in curves.items():
        out[name] = {"vs_spy": {"summary": relative_summary(relative_equity(eq, sb)), "rolling": rolling_block(eq, sb)},
                     "vs_qqq": {"summary": relative_summary(relative_equity(eq, qb)), "rolling": rolling_block(eq, qb)},
                     "sortino_edge_spy": float(E.sortino(rets[name]) - E.sortino(spy)), "sortino_edge_qqq": float(E.sortino(rets[name]) - E.sortino(qqq)),
                     "sharpe_edge_spy": float(E.sharpe_excess(rets[name], rc) - E.sharpe_excess(spy, rc)), "sharpe_edge_qqq": float(E.sharpe_excess(rets[name], rc) - E.sharpe_excess(qqq, rc))}
    out["post"] = {"rolling": POST_N["rolling"], "t3_winner": POST_N["t3_winner"]}
    return out


# ---- block: tax -------------------------------------------------------------------------------------------------------

def taxed(frame: pd.DataFrame, m: R.Market, w: R.Window, W: np.ndarray, cols: list[str], regime: str, *, delay: int = 1) -> dict:
    """The target weights through the share simulator, with the 15% tax of `regime`: `none`, `m2` (marked to market with a carried
    loss: the legacy's M2) or `br` (Law 14,754 in reais, realised, PTAX)."""
    idx = w.dates
    Wd = pd.DataFrame(W[w.i0 - delay:w.i0 - delay + w.T], idx, cols)
    px = frame[cols].loc[idx]
    kw = dict(exec="close", cost=COST, min_change=0.0, schedule=idx)
    if regime == "m2":
        res = sim.simulate(Wd, px, px, tax_rate=META["tax"]["rate"], carry_loss=True, mtm=cols, **kw)
    elif regime == "br":
        res = sim.simulate(Wd, px, px, tax_rate=META["tax"]["rate"], carry_loss=True, fx=market.load_ptax(), **kw)
    else:
        res = sim.simulate(Wd, px, px, **kw)
    n, g = res.net, res.gross
    years = E.years_between(idx)
    rn = n.equity.pct_change().dropna().to_numpy()
    return {"cagr_gross": float((g.equity.iloc[-1] / g.equity.iloc[0]) ** (1 / years) - 1), "cagr_net": float((n.equity.iloc[-1] / g.equity.iloc[0]) ** (1 / years) - 1),
            "cagr_liquidated": float((n.liquidation_after_tax / g.equity.iloc[0]) ** (1 / years) - 1), "sortino_net": float(E.sortino(rn)),
            "tax_paid": float(n.taxes["tax"].sum()) if "tax" in n.taxes else 0.0, "final_net": float(n.equity.iloc[-1] / 10_000.0),
            "final_liquidated": float(n.liquidation_after_tax / 10_000.0), "mdd_net": float(E.max_drawdown(rn)), "equity": n.equity / 10_000.0}


def tax_block(frame: pd.DataFrame, m: R.Market, w: R.Window, winner: R.Cfg) -> tuple[dict, dict]:
    Ww, cw = R.target(m, winner, "main")
    held = {"winner": (Ww, cw)}
    for name, series in (("SPY", "SPYSIM"), ("QQQ", "QQQSIM")):
        held[name] = (np.column_stack([np.ones(len(m.idx))]), [series])
    out, curves = {}, {}
    for regime in ("none", "m2", "br"):
        out[regime] = {}
        for name, (W, cols) in held.items():
            res = taxed(frame, m, w, W, cols, regime)
            curves[(regime, name)] = res.pop("equity")
            out[regime][name] = res
    # the engine against the simulator, before tax: the winner's equity
    eng = np.cumprod(1 + E.net_returns(Ww, m.returns_matrix(cw), w.i0, w.T, delay=1, cost=COST))
    sim_eq = taxed(frame, m, w, Ww, cw, "none")["equity"].to_numpy()
    out["engine_vs_sim_max_rel_gap"] = float(np.abs(eng / sim_eq - 1).max())
    out["m2"]["sortino_edge_spy"] = out["m2"]["winner"]["sortino_net"] - out["m2"]["SPY"]["sortino_net"]
    out["m2"]["sortino_edge_qqq"] = out["m2"]["winner"]["sortino_net"] - out["m2"]["QQQ"]["sortino_net"]
    out["post"] = {"winner_net_m2": POST_N["winner_net_m2"], "winner_net_m1": POST_N["winner_net_m1"]}
    return out, curves


# ---- block: cohorts -------------------------------------------------------------------------------------------------

def cohorts_block(rw: dict[str, np.ndarray], spy: dict[str, np.ndarray], dates: dict[str, pd.DatetimeIndex]) -> dict:
    out = {}
    for d in COHORTS:
        row = {"post": POST_N["cohorts_cagr_5y"][d]}
        for tag in ("main", "legacy"):
            (s, held), (b, _) = R.cohort_cagr(rw[tag], dates[tag], d), R.cohort_cagr(spy[tag], dates[tag], d)
            row[tag] = {"strategy": s, "spy": b, "beats": bool(s > b), "years_held": held}
        out[d] = row
    out["beats_main"] = sum(v["main"]["beats"] for v in out.values() if isinstance(v, dict) and "main" in v)
    out["beats_legacy"] = sum(v["legacy"]["beats"] for v in out.values() if isinstance(v, dict) and "legacy" in v)
    return out


# ---- block: robustness ----------------------------------------------------------------------------------------------

def robustness_block(m: R.Market, cfgs: list[R.Cfg], cells: pd.DataFrame, w: R.Window, rc: np.ndarray, spy: np.ndarray, qqq: np.ndarray) -> dict:
    by_id = {c.id: c for c in cfgs}
    best = {f: v["id"] for f, v in best_per(cells, "SORTINO_main").items()}
    ids = list(dict.fromkeys([WINNER, CANON, T1C, POST, *best.values()]))
    b = int(np.searchsorted(w.dates, pd.Timestamp(META["windows"]["eras"]["split"])))
    out = {"ids": ids, "best_by_family": best, "rows": {}}
    for cid in ids:
        W, series = R.target(m, by_id[cid], "main")
        Rm = m.returns_matrix(series)
        row = {}
        for label, delay, mult in (("base", 1, 1), ("cost_2x", 1, 2), ("cost_3x", 1, 3), ("delay_0", 0, 1), ("delay_2", 2, 1)):
            r = E.net_returns(W, Rm, w.i0, w.T, delay=delay, cost=COST * mult)
            row[label] = {"CAGR": float(E.cagr(r, E.years_between(w.dates))), "S": float(E.sharpe_excess(r, rc)), "SORTINO": float(E.sortino(r)),
                          "MDD": float(E.max_drawdown(r))}
            if label == "base":
                row["turnover_per_year"] = E.turnover_per_year(W, Rm, w.i0, w.T, delay=1)
                row["eras"] = {"e1": {"S": float(E.sharpe_excess(r[:b], rc[:b])), "SORTINO": float(E.sortino(r[:b])), "CAGR": float(E.cagr(r[:b], E.years_between(w.dates[:b])))},
                               "e2": {"S": float(E.sharpe_excess(r[b:], rc[b:])), "SORTINO": float(E.sortino(r[b:])), "CAGR": float(E.cagr(r[b:], E.years_between(w.dates[b:])))}}
        if cid == WINNER:
            row["path"] = {lab: float(E.sortino(E.net_returns(W, Rm, w.i0, w.T, delay=d, cost=c))) for lab, d, c in (("d0_no_cost", 0, 0.0), ("d1_no_cost", 1, 0.0), ("d1_cost", 1, COST))}
        out["rows"][cid] = row
    out["spy_eras"] = {"e1": {"S": float(E.sharpe_excess(spy[:b], rc[:b])), "SORTINO": float(E.sortino(spy[:b]))}, "e2": {"S": float(E.sharpe_excess(spy[b:], rc[b:])), "SORTINO": float(E.sortino(spy[b:]))}}
    out["qqq_eras"] = {"e1": {"S": float(E.sharpe_excess(qqq[:b], rc[:b])), "SORTINO": float(E.sortino(qqq[:b]))}, "e2": {"S": float(E.sharpe_excess(qqq[b:], rc[b:])), "SORTINO": float(E.sortino(qqq[b:]))}}
    return out


# ---- block: gates ---------------------------------------------------------------------------------------------------

def gates_block(m: R.Market, cfgs: list[R.Cfg], Rm: np.ndarray, w: R.Window, p: dict) -> dict:
    by_id = {c.id: c for c in cfgs}
    idx = {c.id: i for i, c in enumerate(cfgs)}
    cfg = {k: v for k, v in GATE_CFG.items() if k != "pbo"}
    out = {}
    for name in META["validation"]["series"]:
        cid = ANCH[name]
        W, series = R.target(m, by_id[cid], "main")
        Rs = m.returns_matrix(series)
        eq = E.curve(Rm[:, idx[cid]], w.dates)
        g = run_gates(eq, config=cfg, seed=SEED, rerun=lambda mult, W=W, Rs=Rs: E.curve(E.net_returns(W, Rs, w.i0, w.T, delay=1, cost=COST * mult), w.dates))
        g["gates"]["pbo"] = {"pbo": p["pbo"], "n_blocks": p["n_blocks"], "n_combinations": p["n_combinations"], "n_configs": int(Rm.shape[1])}
        g["passes"]["pbo"] = bool(p["pbo"] < GATE_CFG["pbo"].get("max", 0.5))
        g["overall_pass"] = all(g["passes"].get(k, False) for k in REQUIRED)
        out[name] = _plain(g)
    return out


# ---- hypotheses -----------------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    h: dict = {}
    b = BARS
    par = s["parity"]
    g = par["gaps"]
    h["H1"] = {"winner_sharpe_raw": par["anchors"]["winner"]["S_RAW"], "gap_winner_sharpe_raw": g["winner_sharpe_raw"], "winner_cagr": par["anchors"]["winner"]["CAGR"], "gap_winner_cagr": g["winner_cagr"],
               "t1c_sharpe_raw": par["anchors"]["t1c"]["S_RAW"], "gap_t1c_sharpe_raw": g["t1c_sharpe_raw"], "spy_sharpe_raw": par["spy"]["S_RAW"], "gap_spy_sharpe_raw": g["spy_sharpe_raw"],
               "pass": bool(abs(g["winner_sharpe_raw"]) <= b["h1"]["winner_sharpe_raw"][1] and abs(g["winner_cagr"]) <= b["h1"]["winner_cagr"][1]
                            and abs(g["t1c_sharpe_raw"]) <= b["h1"]["t1c_sharpe_raw"][1] and abs(g["spy_sharpe_raw"]) <= b["h1"]["spy_sharpe_raw"][1])}
    mg = s["search"]["family_margin"]
    h["H2"] = {"margin_over": mg, "min_margin": min(mg.values()), "best_t3": s["search"]["best_by_family"]["t3"]["SORTINO_main"], "pass": bool(min(mg.values()) >= b["h2"]["margin"])}
    n = s["trials"]["n_rebuilt"]
    rk = s["search"]["anchors"]["winner"]["rank_sortino"]
    h["H3"] = {"rank": rk, "of": n, "share": s["search"]["winner_rank_share"], "max_rank": int(np.floor(b["h3"]["top_share"] * n)), "pass": bool(rk <= np.floor(b["h3"]["top_share"] * n))}
    pb = s["overfit"]["pbo"]["pbo"]
    h["H4"] = {"pbo": pb, "post": POST_N["gates"]["pbo"], "pass": bool(pb < b["h4"]["pbo_max"])}
    p5 = s["dsr"]["p_by_n"]
    h["H5"] = {"p_n_hunt": p5["n_hunt"], "p_426": p5["post_426"], "p_n_trials": p5["n_trials"], "p_family": p5["n_family"], "post_p": POST_N["gates"]["dsr_p"], "pass": bool(p5["n_hunt"] < b["h5"]["p_max"])}
    rl = s["relative"]["winner"]
    shares = {y: rl["vs_spy"]["rolling"][str(y)]["share_gt1"] for y in b["h6"]["horizons"]}
    tt = rl["vs_spy"]["rolling"]["10"]["telltale_daily"]["p_gt1"]
    h["H6"] = {"pct_days_above_spy": rl["vs_spy"]["summary"]["pct_above"], "share_windows_gt1": shares, "telltale_10y_p_gt1": tt, "telltale_10y_above_bar": bool(tt > b["h6"]["telltale_10y_p_gt1_min"]),
               "pass": bool(rl["vs_spy"]["summary"]["pct_above"] >= b["h6"]["share_days_above_spy_min"] and all(v >= b["h6"]["share_windows_above_1_min"] for v in shares.values()))}
    h["H7"] = {"sortino_edge_qqq": rl["sortino_edge_qqq"], "winner_sortino": s["search"]["anchors"]["winner"]["SORTINO"], "qqq_sortino": s["search"]["qqq"]["SORTINO"],
               "pass": bool(rl["sortino_edge_qqq"] >= b["h7"]["sortino_edge_min"])}
    tx = s["tax"]
    h["H8"] = {"m2_sortino_edge_spy": tx["m2"]["sortino_edge_spy"], "br_cagr_liquidated": {k: tx["br"][k]["cagr_liquidated"] for k in ("winner", "SPY", "QQQ")},
               "pass": bool(tx["m2"]["sortino_edge_spy"] >= b["h8"]["m2_sortino_edge_min"] and tx["br"]["winner"]["cagr_liquidated"] > max(tx["br"]["SPY"]["cagr_liquidated"], tx["br"]["QQQ"]["cagr_liquidated"]))}
    gw = s["gates"]["winner"]
    h["H9"] = {"passes": gw["passes"], "overall_pass": gw["overall_pass"], "n_trials_family": gw["gates"]["dsr"]["n_trials_family"], "p_value_family": gw["gates"]["dsr"]["p_value_family"],
               "power": s["trials"]["power"]["p_pass"], "pass": bool(gw["overall_pass"])}
    h["H10"] = {"beats_main": s["cohorts"]["beats_main"], "of": len(COHORTS), "beats_legacy": s["cohorts"]["beats_legacy"], "pass": bool(s["cohorts"]["beats_main"] >= b["h10"]["cohorts_beaten_min"])}
    return h


# ---- the run ------------------------------------------------------------------------------------------------------------

def run() -> tuple[dict, dict]:
    t0 = time.time()
    frame = load_prices(TICKERS).loc[:R.END]
    m = R.Market(frame)
    cfgs = R.cells()
    wm = R.make_window(m, META["windows"]["main"]["start"], META["windows"]["main"]["end"])
    wl = R.make_window(m, META["windows"]["parity"]["start"], META["windows"]["parity"]["end"])
    t0 = tick(f"frame {frame.shape}; main {wm.dates[0]:%Y-%m-%d} to {wm.dates[-1]:%Y-%m-%d} ({wm.T}); legacy {wl.dates[0]:%Y-%m-%d} to {wl.dates[-1]:%Y-%m-%d} ({wl.T})", t0)
    rcm, rcl = bench(m, "CASHX", wm), bench(m, "CASHX", wl)
    spym, qqqm, spyl = bench(m, "SPYSIM", wm), bench(m, "QQQSIM", wm), bench(m, "SPYSIM", wl)
    Rm = matrix(m, cfgs, "main", wm, delay=1, cost=COST)
    Rl = matrix(m, cfgs, "legacy", wl, delay=0, cost=0.0)
    Rs = matrix(m, cfgs, "main", wl, delay=0, cost=0.0)           # main signals on the legacy window and execution: the source of the signal alone
    t0 = tick(f"matrices {Rm.shape} x3", t0)
    cells = table_of(cfgs, Rm, rcm, wm, "main", eras=True)
    leg = table_of(cfgs, Rl, rcl, wl, "legacy")
    cells = cells.merge(leg[["id"] + [c for c in leg.columns if c.endswith("_legacy")]], on="id")
    cells["SORTINO_leg2"] = leg["SORTINO_legacy"].to_numpy()                 # the same as SORTINO_legacy, named for the signal comparison
    cells["SORTINO_sig"] = table_of(cfgs, Rs, rcl, wl, "sig")["SORTINO_sig"].to_numpy()
    ids = {c.id: i for i, c in enumerate(cfgs)}
    n_family = trials.family_n(META["family"], rows=LEDGER_ROWS)

    s: dict = {"window": {"main": [wm.dates[0], wm.dates[-1], wm.T], "legacy": [wl.dates[0], wl.dates[-1], wl.T]}, "data": data_block(frame, m)}
    s["trials"] = {"n_trials": META["n_trials"], "n_hunt": META["n_hunt"], "n_rebuilt": len(cfgs), "ledger_rows": LEDGER_ROWS, "n_family": n_family,
                   "n_program": trials.totals(rows=LEDGER_ROWS)["program"], "power": p_pass(years=39.7, sharpe=0.9, trials=n_family)}
    s["parity"] = parity_block(cells, Rl, cfgs, rcl, spyl, wl)
    s["search"] = search_block(cells, Rm, cfgs, rcm, spym, qqqm, wm)
    s["signal_source"] = signal_block(cells)
    t0 = tick("parity, search, signal source", t0)
    s["overfit"], p = overfit_block(cells, Rm)
    t0 = tick("overfit (PBO)", t0)
    rw = Rm[:, ids[WINNER]]
    s["dsr"] = dsr_block(rw, wm.dates, n_family, rcm)
    rets = {name: Rm[:, ids[cid]] for name, cid in ANCH.items()}
    s["relative"] = relative_block(rets, spym, qqqm, wm.dates, rcm)
    t0 = tick("dsr and relative equity", t0)
    s["tax"], tax_curves = tax_block(frame, m, wm, cfgs[ids[WINNER]])
    t0 = tick("tax", t0)
    s["cohorts"] = cohorts_block({"main": rw, "legacy": Rl[:, ids[WINNER]]}, {"main": spym, "legacy": spyl}, {"main": wm.dates, "legacy": wl.dates})
    s["robustness"] = robustness_block(m, cfgs, cells, wm, rcm, spym, qqqm)
    t0 = tick("cohorts and robustness", t0)
    s["gates"] = gates_block(m, cfgs, Rm, wm, p)
    t0 = tick("gates", t0)
    s["hypotheses"] = hypotheses(s)
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    s["cells"] = [{k: (_f(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()} for r in cells.to_dict("records")]
    art = {"cells": cells, "Rm": Rm, "cfgs": cfgs, "ids": ids, "wm": wm, "spy": spym, "qqq": qqqm, "tax_curves": tax_curves, "m": m, "rc": rcm}
    return _plain(s), art


# ---- tables ---------------------------------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def t_parity(s: dict) -> str:
    p = s["parity"]
    post = POST_N
    rows = [{"rule": "T3 winner (T3d-ext b)", "Sortino": f"{p['anchors']['winner']['SORTINO']:.3f}", "post": f"{post['t3_winner']['sortino']:.3f}", "Sharpe no rf": f"{p['anchors']['winner']['S_RAW']:.3f}",
             "post Sharpe": f"{post['t3_winner']['sharpe']:.3f}", "CAGR": pc(p["anchors"]["winner"]["CAGR"]), "% days > SPY": pc(p["anchors"]["winner"]["pct_above_spy"], 2),
             "final / SPY": f"{p['anchors']['winner']['final_ratio_spy']:.0f}x"},
            {"rule": "T1c (QLD / ZROZ SMA200)", "Sortino": f"{p['anchors']['t1c']['SORTINO']:.3f}", "post": f"{post['t1c']['sortino']:.2f}", "Sharpe no rf": f"{p['anchors']['t1c']['S_RAW']:.3f}",
             "post Sharpe": f"{post['t1c']['sharpe']:.3f}", "CAGR": pc(p["anchors"]["t1c"]["CAGR"]), "% days > SPY": pc(p["anchors"]["t1c"]["pct_above_spy"], 2),
             "final / SPY": f"{p['anchors']['t1c']['final_ratio_spy']:.0f}x"},
            {"rule": "T3d K2 (SMA200/50)", "Sortino": f"{p['anchors']['canonical']['SORTINO']:.3f}", "post": f"{post['legacy_report']['canonical_sortino']:.3f}", "Sharpe no rf": f"{p['anchors']['canonical']['S_RAW']:.3f}",
             "post Sharpe": "—", "CAGR": pc(p["anchors"]["canonical"]["CAGR"]), "% days > SPY": pc(p["anchors"]["canonical"]["pct_above_spy"], 2), "final / SPY": f"{p['anchors']['canonical']['final_ratio_spy']:.0f}x"},
            {"rule": "SPY buy and hold", "Sortino": f"{p['spy']['SORTINO']:.3f}", "post": f"{post['spy']['sortino']:.3f}", "Sharpe no rf": f"{p['spy']['S_RAW']:.3f}", "post Sharpe": f"{post['spy']['sharpe']:.3f}",
             "CAGR": pc(p["spy"]["CAGR"]), "% days > SPY": "—", "final / SPY": "1x"}]
    return markdown_table(rows, list(rows[0]))


def t_families(s: dict) -> str:
    rows = []
    for f, v in s["search"]["best_by_family"].items():
        st = s["search"]["family_stats"][f]
        rows.append({"family": FAMILY_NAME[f], "configs": st["n"], "best": v["id"], "Sortino": f"{v['SORTINO_main']:.3f}", "Sharpe": f"{v['S_main']:.3f}", "CAGR": pc(v["CAGR_main"]), "MDD": pc(v["MDD_main"], 0),
                     "median Sortino": f"{st['median']:.3f}", "worst": f"{st['worst']:.3f}"})
    return markdown_table(rows, list(rows[0]))


def t_top(s: dict) -> str:
    rows = [{"#": i + 1, "configuration": r["id"], "family": r["family"], "Sortino": f"{r['SORTINO']:.3f}", "Sharpe": f"{r['S']:.3f}", "CAGR": pc(r["CAGR"]), "MDD": pc(r["MDD"], 0)} for i, r in enumerate(s["search"]["top10"])]
    return markdown_table(rows, list(rows[0]))


def t_anchors(s: dict) -> str:
    q, sp = s["search"]["qqq"], s["search"]["spy"]
    rows = [{"rule": k, "id": v["id"], "rank (Sortino)": v["rank_sortino"], "Sortino": f"{v['SORTINO']:.3f}", "Sharpe": f"{v['S']:.3f}", "CAGR": pc(v["CAGR"]), "MDD": pc(v["MDD"], 0)} for k, v in s["search"]["anchors"].items()]
    rows += [{"rule": "SPY buy and hold", "id": "SPYSIM", "rank (Sortino)": "—", "Sortino": f"{sp['SORTINO']:.3f}", "Sharpe": f"{sp['S']:.3f}", "CAGR": pc(sp["CAGR"]), "MDD": pc(sp["MDD"], 0)},
             {"rule": "QQQ buy and hold", "id": "QQQSIM", "rank (Sortino)": "—", "Sortino": f"{q['SORTINO']:.3f}", "Sharpe": f"{q['S']:.3f}", "CAGR": pc(q["CAGR"]), "MDD": pc(q["MDD"], 0)}]
    return markdown_table(rows, list(rows[0]))


def t_signal(s: dict) -> str:
    rows = [{"family": FAMILY_NAME[f], "mean Sortino, fund signal": f"{v['mean_sortino_fund']:.3f}", "mean Sortino, underlying signal": f"{v['mean_sortino_underlying']:.3f}", "mean gap": f"{v['mean_gap']:+.3f}",
             "median gap": f"{v['median_gap']:+.3f}"} for f, v in s["signal_source"]["by_family"].items()]
    return markdown_table(rows, list(rows[0]))


def t_overfit(s: dict) -> str:
    o, e = s["overfit"]["pbo"], s["overfit"]["eras"]
    rows = [{"measure": "PBO (CSCV, 16 blocks, 366 columns)", "value": f"{o['pbo']:.3f}", "reference": f"post {POST_N['gates']['pbo']} (no source in the legacy for this grid)"},
            {"measure": "PBO, iteration 022 (12 configurations, 10 blocks, pass legacy)", "value": f"{s['parity']['pbo_iter022']['pbo']:.3f}", "reference": f"legacy 0.421 (post {POST_N['gates']['pbo']}, no legacy source)"},
            {"measure": "median logit", "value": f"{o['logit_median']:.2f}", "reference": "below 0: the in-sample winner is below the median out of sample"},
            {"measure": "Spearman of the Sharpe, era 1 against era 2", "value": f"{e['spearman_S']:.3f}", "reference": "1987-2000 against 2000-2026"},
            {"measure": "winner's rank by Sharpe, era 1 / era 2", "value": f"{e['winner']['rank_e1']} / {e['winner']['rank_e2']}", "reference": "of 366"}]
    return markdown_table(rows, list(rows[0]))


def t_dsr(s: dict) -> str:
    d = s["dsr"]
    rows = [{"n": k, "trials": f"{v:,}", "DSR p-value": f"{d['p_by_n'][k]:.4f}"} for k, v in d["n"].items()]
    return markdown_table(rows, list(rows[0]))


def t_relative(s: dict) -> str:
    rows = []
    for name in ("winner", "canonical", "t1c", "post_stated"):
        r = s["relative"][name]
        row = {"rule": name, "% days above SPY": pc(r["vs_spy"]["summary"]["pct_above"], 2), "% days above QQQ": pc(r["vs_qqq"]["summary"]["pct_above"], 2),
               "Sortino edge vs SPY": f"{r['sortino_edge_spy']:+.3f}", "vs QQQ": f"{r['sortino_edge_qqq']:+.3f}"}
        for y in (10, 15, 20):
            row[f"windows {y}y > SPY"] = pc(r["vs_spy"]["rolling"][str(y)]["share_gt1"], 0)
        for y in (10, 20):
            row[f"windows {y}y > QQQ"] = pc(r["vs_qqq"]["rolling"][str(y)]["share_gt1"], 0)
        rows.append(row)
    return markdown_table(rows, list(rows[0]))


def t_rolling(s: dict) -> str:
    r = s["relative"]["winner"]
    post = POST_N["rolling"]["share_above_1"]
    rows = [{"horizon": f"{y} years", "post": pc(post.get(f"{y}y"), 1), "vs SPY": pc(r["vs_spy"]["rolling"][str(y)]["share_gt1"], 1), "windows": r["vs_spy"]["rolling"][str(y)]["n_windows"],
             "worst ratio": f"{r['vs_spy']['rolling'][str(y)]['worst']:.2f}", "vs QQQ": pc(r["vs_qqq"]["rolling"][str(y)]["share_gt1"], 1), "worst ratio vs QQQ": f"{r['vs_qqq']['rolling'][str(y)]['worst']:.2f}"} for y in HORIZONS]
    return markdown_table(rows, list(rows[0]))


def t_tax(s: dict) -> str:
    rows = []
    for regime in ("none", "m2", "br"):
        for name in ("winner", "SPY", "QQQ"):
            v = s["tax"][regime][name]
            rows.append({"regime": regime, "series": name, "CAGR gross": pc(v["cagr_gross"]), "CAGR net": pc(v["cagr_net"]), "CAGR liquidated": pc(v["cagr_liquidated"]), "Sortino (net)": f"{v['sortino_net']:.3f}",
                         "tax paid (x initial)": f"{v['tax_paid'] / 10_000:.1f}", "final liquidated (x)": f"{v['final_liquidated']:.0f}"})
    return markdown_table(rows, list(rows[0]))


def t_cohorts(s: dict) -> str:
    rows = [{"entry": d, "post strategy": pc(v["post"][0]), "post SPY": pc(v["post"][1]), "main strategy": pc(v["main"]["strategy"]), "main SPY": pc(v["main"]["spy"]), "beats (main)": "yes" if v["main"]["beats"] else "no",
             "legacy strategy": pc(v["legacy"]["strategy"]), "legacy SPY": pc(v["legacy"]["spy"])} for d, v in s["cohorts"].items() if isinstance(v, dict) and "main" in v]
    return markdown_table(rows, list(rows[0]))


def t_robustness(s: dict) -> str:
    rows = []
    for cid, r in s["robustness"]["rows"].items():
        rows.append({"configuration": cid, "base Sortino": f"{r['base']['SORTINO']:.3f}", "cost 2x": f"{r['cost_2x']['SORTINO']:.3f}", "cost 3x": f"{r['cost_3x']['SORTINO']:.3f}", "same close": f"{r['delay_0']['SORTINO']:.3f}",
                     "2 sessions": f"{r['delay_2']['SORTINO']:.3f}", "era 1": f"{r['eras']['e1']['SORTINO']:.3f}", "era 2": f"{r['eras']['e2']['SORTINO']:.3f}", "traded a year (x)": f"{r['turnover_per_year']:.1f}"})
    ro = s["robustness"]
    rows.append({"configuration": "SPY buy and hold", "base Sortino": f"{s['search']['spy']['SORTINO']:.3f}", "cost 2x": "—", "cost 3x": "—", "same close": "—", "2 sessions": "—", "era 1": f"{ro['spy_eras']['e1']['SORTINO']:.3f}",
                 "era 2": f"{ro['spy_eras']['e2']['SORTINO']:.3f}", "traded a year (x)": "—"})
    rows.append({"configuration": "QQQ buy and hold", "base Sortino": f"{s['search']['qqq']['SORTINO']:.3f}", "cost 2x": "—", "cost 3x": "—", "same close": "—", "2 sessions": "—", "era 1": f"{ro['qqq_eras']['e1']['SORTINO']:.3f}",
                 "era 2": f"{ro['qqq_eras']['e2']['SORTINO']:.3f}", "traded a year (x)": "—"})
    return markdown_table(rows, list(rows[0]))


def t_gates(s: dict) -> str:
    rows = []
    for name, g in s["gates"].items():
        d = g["gates"]["dsr"]
        rows.append({"series": name, "PBO": "pass" if g["passes"]["pbo"] else "fail", "DSR (family n)": f"{d['p_value_family']:.3f} {'pass' if g['passes']['dsr'] else 'fail'}",
                     "walk-forward": f"{g['gates']['walk_forward'].get('positive_windows')}/{g['gates']['walk_forward'].get('n_windows')} {'pass' if g['passes']['walk_forward'] else 'fail'}",
                     "bootstrap": f"{g['gates']['bootstrap']['ci_low']:.2f} {'pass' if g['passes']['bootstrap'] else 'fail'}", "cost stress": "pass" if g["passes"]["cost_stress"] else "fail", "all five": "yes" if g["overall_pass"] else "no"})
    return markdown_table(rows, list(rows[0]))


def t_hypotheses(s: dict) -> str:
    rows = [{"H": k, "measured": json.dumps({a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items() if a != "pass"}, separators=(",", ":"))[:240], "pass": "yes" if v["pass"] else "no"} for k, v in s["hypotheses"].items()]
    return markdown_table(rows, list(rows[0]))


TABLES = [t_hypotheses, t_parity, t_families, t_top, t_anchors, t_signal, t_overfit, t_dsr, t_relative, t_rolling, t_tax, t_cohorts, t_robustness, t_gates]


# ---- figures ----------------------------------------------------------------------------------------------------------------

def figures(s: dict, art: dict) -> None:
    from oq_tools.report import charts

    ASSETS.mkdir(exist_ok=True)
    cells, Rm, ids, wm = art["cells"], art["Rm"], art["ids"], art["wm"]
    dates = wm.dates
    sub = "Pass main: signals on the underlying index, decision at the close and trade at the next, 5 bps a side; 1987-03-11 to 2026-11-27; before tax"
    best = s["search"]["best_by_family"]
    d = {f"{FAMILY_NAME[f]} ({v['id']})": E.curve(Rm[:, ids[v["id"]]], dates) for f, v in best.items()}
    d["SPY buy and hold"], d["QQQ buy and hold"] = E.curve(art["spy"], dates), E.curve(art["qqq"], dates)
    charts.save(charts.line(pd.DataFrame(d), title="Growth of 1: the best configuration of each family", log=True, benchmark="SPY buy and hold", dashes=True, y_title="growth of 1 (log)", subtitle=sub),
                ASSETS / "fig01-family-best-growth.png")

    sb, qb = E.curve(art["spy"], dates), E.curve(art["qqq"], dates)
    rel = {"winner over SPY": relative_equity(E.curve(Rm[:, ids[WINNER]], dates), sb), "winner over QQQ": relative_equity(E.curve(Rm[:, ids[WINNER]], dates), qb),
           "T1c over SPY": relative_equity(E.curve(Rm[:, ids[T1C]], dates), sb), "post rule (5% band, monthly) over SPY": relative_equity(E.curve(Rm[:, ids[POST]], dates), sb)}
    charts.save(charts.line(pd.DataFrame(rel), title="Strategy over buy and hold (the telltale)", log=True, dashes=True, y_title="ratio (log)",
                            subtitle="Above 1 the strategy is ahead; every curve starts at 1 on 1987-03-11; pass main, before tax"), ASSETS / "fig02-relative-to-spy.png")

    fs = s["search"]["family_stats"]
    df = pd.DataFrame({"best": [fs[f]["best"] for f in R.FAMILIES], "median": [fs[f]["median"] for f in R.FAMILIES], "worst": [fs[f]["worst"] for f in R.FAMILIES]}, index=[FAMILY_NAME[f] for f in R.FAMILIES])
    charts.save(charts.dot(df, title="Sortino of the configurations of each family", x_title="Sortino (target 0, no risk-free rate)",
                           subtitle=f"Best, median and worst of the family; SPY buy and hold {s['search']['spy']['SORTINO']:.2f}, QQQ {s['search']['qqq']['SORTINO']:.2f}; pass main"), ASSETS / "fig03-sortino-by-family.png")

    r = s["relative"]["winner"]["vs_spy"]["rolling"]
    post = POST_N["rolling"]["share_above_1"]
    hz = [str(y) for y in HORIZONS]
    df = pd.DataFrame({"post (1970 window)": [post[f"{y}y"] for y in hz], "rebuilt (1987 window)": [r[y]["share_gt1"] for y in hz]}, index=[f"{y} years" for y in hz])
    charts.save(charts.bar(df, title="Share of rolling windows in which the winner ends above SPY", value_format="{:.0%}", y_title="share of windows",
                           subtitle="One entry on the first session of each month; the post counts 909 windows from 1970"), ASSETS / "fig04-rolling-win-share.png")

    sg = s["signal_source"]["by_family"]
    df = pd.DataFrame({"signal on the fund (legacy)": [sg[f]["mean_sortino_fund"] for f in R.FAMILIES], "signal on the underlying (main)": [sg[f]["mean_sortino_underlying"] for f in R.FAMILIES]},
                      index=[FAMILY_NAME[f] for f in R.FAMILIES])
    charts.save(charts.bar(df, title="Mean Sortino by family: where the signal is read", value_format="{:.2f}", y_title="mean Sortino",
                           subtitle="Same window (1986-2026-04), same close, no cost; only the series the indicators read changes"), ASSETS / "fig05-signal-source.png")

    pb = s["overfit"]["pbo"]
    e = np.array(pb["logit_edges"])
    hist = pd.DataFrame({"share of splits": np.array(pb["logit_counts"]) / sum(pb["logit_counts"])}, index=[f"{a:.1f}" for a in (e[:-1] + e[1:]) / 2])
    charts.save(charts.bar(hist, title="CSCV logits of the in-sample winner (16 blocks, 366 configurations)", value_format="{:.0%}", y_title=f"share of the {pb['n_combinations']:,} splits",
                           subtitle=f"A logit below zero means the in-sample winner ranks below the median out of sample; PBO {pb['pbo']:.2f}"), ASSETS / "fig06-pbo-logits.png")

    tc = art["tax_curves"]
    eq = {"winner, before tax": E.curve(Rm[:, ids[WINNER]], dates), "winner, 15% marked to market (M2)": tc[("m2", "winner")], "winner, Brazil Law 14,754 (liquidated tax paid)": tc[("br", "winner")],
          "SPY buy and hold, M2": tc[("m2", "SPY")], "QQQ buy and hold, M2": tc[("m2", "QQQ")]}
    charts.save(charts.line(pd.DataFrame(eq), title="Growth of 1 after tax", log=True, benchmark="SPY buy and hold, M2", dashes=True, y_title="growth of 1 (log)",
                            subtitle="Net equity: only the tax already paid is deducted; 5 bps a side; pass main"), ASSETS / "fig07-tax-tracks.png")

    eqw = E.curve(Rm[:, ids[WINNER]], dates)
    w10 = {}
    for label, b in (("winner over SPY", sb), ("winner over QQQ", qb)):
        win = windows(eqw, b, 10, warmup=0)
        w10[f"{label}, 10-year windows"] = pd.Series(win["ratio"].to_numpy(), win["start"])
    w10["break-even (ratio 1)"] = pd.Series(1.0, w10["winner over SPY, 10-year windows"].index)
    charts.save(charts.line(pd.DataFrame(w10), title="Final ratio of every 10-year holding period, by entry date", log=True, dashes=True, y_title="final ratio (log)",
                            subtitle="Each point is the strategy's growth over the benchmark's after ten years from that entry; below 1 the strategy lost"), ASSETS / "fig08-telltale.png")


def main() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    summary, art = run()
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")
    figures(summary, art)
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
