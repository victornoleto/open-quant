"""Study trend-sleeve/011: the 13 QLD/TQQQ rotation rules of post #49. One entry point:
`uv run python studies/trend-sleeve/011-qld-tqqq-rotation/src/run.py` (writes results/summary.json, results/tables.md and assets/fig*.png;
every number of the REPORT is in the summary).

Sections: the data, parity with the post's table (pass `parity`: the post's formula, the LRS1.20 scalar, no cost), the execution modes
(pass `main` D+0 / D+1 / D+2 and pass `real` close / next open / next close), the exit asset, the weekly check, the signal read on QQQ, the
46-week high gate, the order of the post and the regime of Quint, the relative equity, the tax, the robustness, the gates and the verdict of
every hypothesis.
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

from oq_tools.core import market  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.core.relative import relative_equity, relative_summary, windows  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.tactical import symphony  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.power import p_pass  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402

META, STUDY = R.META, R.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 10_000
STRESS = META["costs"]["stress"]
BARS = META["bars"]
POST = META["post_numbers"]
END = "2026-11-27"
HISTORY_START = "1962-01-02"                     # ZROZSIM, the longest series the indicators read
PARITY0, PARITY1 = (str(d) for d in META["passes"]["parity"]["window"])
MAIN0, MAIN1 = (str(d) for d in META["passes"]["main"]["window"])
REAL0, REAL1 = (str(d) for d in META["passes"]["real"]["window"])
ERA_SPLIT = str(META["eras"]["split"])
SIM_COLS = list(R.LEGS["sim"].values()) + ["SPYSIM"]
SIM_LEGS = R.LEGS["sim"] | {"SPY": "SPYSIM"}
REAL_LEGS = R.LEGS["real"]
LEDGER_ROWS = META["validation"]["dsr"]["ledger_rows"]
GATE_CFG = {k: v for k, v in META["validation"].items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
INITIAL = 10_000.0
TRADING_DAYS_Y = 252
RULE_IDS = [r.id for r in R.RULES]
LABEL = {r.id: r.label for r in R.RULES} | {"spy_bh": "SPY B&H", "qqq_bh": "QQQ B&H"}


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


# ---- the engine for the passes main and real ------------------------------------------------------------------------

class Ctx:
    """The prices, the signals and the cash series of the run."""

    def __init__(self):
        full = load_prices(META["datasets"]["tickers"]).loc[:END]
        self.full = full
        self.sim = full[SIM_COLS].loc[HISTORY_START:]
        self.real = full[[R.LEGS["real"][k] for k in R.LEGS["real"]]].dropna()
        self.opens_sim = symphony.opens(self.sim)
        self.opens_real = symphony.opens(self.real)
        self.sig = R.Signals(self.sim)                                      # the whole history of each series
        f86 = self.sim.loc["1986-01-02":]
        self.sig86 = R.Signals(f86)                                         # the post's panel's own frame (parity)
        inv = {v: k for k, v in SIM_LEGS.items()}
        self.rets86 = f86.pct_change(fill_method=None).rename(columns=inv)
        self.cash_ret = self.sim["CASHX"].pct_change()
        self.ptax = market.load_ptax()


def simrun(c: Ctx, W: pd.DataFrame, mode: str, cost: float, window: tuple[str, str], *, real: bool = False, **tax):
    start, end = window
    if real:
        return R.run_sim(W, c.real, mode, cost, start, end, legs=REAL_LEGS, opens=c.opens_real, initial=INITIAL, **tax)
    return R.run_sim(W, c.sim, mode, cost, start, end, legs=SIM_LEGS, opens=c.opens_sim, initial=INITIAL, **tax)


def trades_of(W: pd.DataFrame, closes: pd.DataFrame, mode: str, legs: dict, window: tuple[str, str]) -> float:
    cols = [k for k in W.columns if (W[k] != 0).any()]
    Wm = W[cols].rename(columns=legs).reindex(closes.index).shift(R.DELAY[mode]).bfill().loc[window[0]:window[1]]
    return R.trades_per_year(Wm)


def row(ret: pd.Series, cash: pd.Series | None, extra: dict | None = None) -> dict:
    m = R.perf(ret, cash)
    return m | (extra or {})


def bh_returns(c: Ctx, series: str, window: tuple[str, str]) -> pd.Series:
    """Buy-and-hold daily returns over a window (the first session is the base: its return is not counted)."""
    return c.sim[series].loc[window[0]:window[1]].pct_change().dropna()


# ---- blocks ---------------------------------------------------------------------------------------------------------------

def data_block(c: Ctx) -> dict:
    ds = {}
    for t in META["datasets"]["tickers"]:
        s = c.full[t].dropna()
        ds[t] = [s.index[0].strftime("%Y-%m-%d"), s.index[-1].strftime("%Y-%m-%d")]
    ds["PTAX"] = [c.ptax.index[0].strftime("%Y-%m-%d"), c.ptax.index[-1].strftime("%Y-%m-%d")]
    ropen = {t: [market.open_ratio(t).dropna().index[0].strftime("%Y-%m-%d"), market.open_ratio(t).dropna().index[-1].strftime("%Y-%m-%d")] for t in REAL_LEGS.values() if t != "CASHX"}
    return {"history": ds, "opens": ropen, "windows": {"parity": [PARITY0, PARITY1], "main": [MAIN0, MAIN1], "real": [REAL0, REAL1]},
            "sessions": {"main": int(len(c.sim.loc[MAIN0:MAIN1])), "real": int(len(c.real.loc[REAL0:REAL1])), "parity": int(len(c.sig86.idx[(c.sig86.idx >= PARITY0) & (c.sig86.idx <= PARITY1)]))}}


def parity_block(c: Ctx) -> dict:
    """The post's table: the post's formula (scalar LRS1.20, E0, no cost) on the frame of the panel, and the same on the whole history."""
    rows, full = {}, {}
    cash = c.cash_ret
    for r in R.RULES:
        ret = R.parity_returns(R.target(c.sig86, r, mode="scalar"), c.rets86, PARITY0, PARITY1)
        rows[r.id] = row(ret, cash)
        # the same rule with the indicators computed on the whole history (the ZROZ volatility percentile has years of warm-up)
        inv = {v: k for k, v in SIM_LEGS.items()}
        rets_full = c.sim.pct_change(fill_method=None).rename(columns=inv)
        full[r.id] = row(R.parity_returns(R.target(c.sig, r, mode="scalar"), rets_full, PARITY0, PARITY1), cash)
    for b, s in R.BENCHMARKS.items():
        rows[b] = row(c.rets86[{v: k for k, v in SIM_LEGS.items()}[s]].loc[PARITY0:PARITY1], cash)
    bar = BARS["h1"]
    out_rows = {}
    for k, m in rows.items():
        p = POST[k]
        out_rows[k] = {**{x: m[x] for x in ("cagr_n252", "mdd", "sharpe_raw", "sortino", "sharpe")}, "post": p,
                       "gap_cagr_pp": (m["cagr_n252"] - p["cagr"]) * 100, "gap_sharpe": m["sharpe_raw"] - p["sharpe"], "gap_sortino": m["sortino"] - p["sortino"],
                       "gap_mdd_pp": (m["mdd"] - p["mdd"]) * 100,
                       "within": bool(abs(m["cagr_n252"] - p["cagr"]) * 100 <= bar["cagr_pp"] and abs(m["sharpe_raw"] - p["sharpe"]) <= bar["sharpe"])}
    return {"rows": out_rows, "n_within": sum(v["within"] for v in out_rows.values()), "n_rows": len(out_rows), "sessions": int(rows["quad_k2"]["n"]),
            "full_history": {k: {"cagr_n252": v["cagr_n252"], "sharpe_raw": v["sharpe_raw"], "sortino": v["sortino"]} for k, v in full.items()}}


def main_runs(c: Ctx) -> tuple[dict, dict]:
    """Every cell of the grids in the pass main (E2, 5 bps) plus D+0, D+2, costs and tax-free comparators for the 13 rules.
    Returns the metrics and the artefacts (targets, curves)."""
    window = (MAIN0, MAIN1)
    cash = c.cash_ret.loc[MAIN0:MAIN1]
    art: dict = {"W": {}, "eq": {}, "ret": {}}
    out: dict = {"cells": {}, "execution": {}, "robustness": {}}
    cells = R.cells()
    for cell in cells:
        if cell.grid == "parity_scalar":
            continue
        W = R.cell_target(c.sig, cell)
        res = simrun(c, W, "E2", COST, window)
        ret = R.sim_returns(res.gross)
        art["W"][cell.id], art["eq"][cell.id], art["ret"][cell.id] = W, res.gross.equity, ret
        out["cells"][cell.id] = row(ret, cash.reindex(ret.index), {"grid": cell.grid, "trades_per_year": trades_of(W, c.sim, "E2", SIM_LEGS, window)})
    # the scalar cells: the post's formula with the target one session later, no cost (the D+1 of the pass parity)
    inv = {v: k for k, v in SIM_LEGS.items()}
    rets_full = c.sim.pct_change(fill_method=None).rename(columns=inv)
    for cell in (x for x in cells if x.grid == "parity_scalar"):
        W = R.cell_target(c.sig, cell)
        ret = R.parity_returns(W.shift(1), rets_full, MAIN0, MAIN1).iloc[1:]
        art["W"][cell.id], art["ret"][cell.id] = W, ret
        out["cells"][cell.id] = row(ret, cash.reindex(ret.index), {"grid": "parity_scalar"})
    # benchmarks
    for b, s in R.BENCHMARKS.items():
        ret = bh_returns(c, s, window)
        art["ret"][b] = ret
        art["eq"][b] = (1 + ret).cumprod()
        out["cells"][b] = row(ret, cash.reindex(ret.index), {"grid": "benchmark"})
    # execution modes and the cost ladder, for the 13 rules
    for r in R.RULES:
        W = art["W"][r.id]
        ex = {}
        for label, mode, cost in (("E0", "E0", COST), ("E2", "E2", COST), ("D2", "D2", COST), ("E0_free", "E0", 0.0), ("E2_free", "E2", 0.0)):
            res = simrun(c, W, mode, cost, window)
            ret = R.sim_returns(res.gross)
            ex[label] = row(ret, cash.reindex(ret.index), {"trades_per_year": trades_of(W, c.sim, mode, SIM_LEGS, window)})
            if label == "E0":
                art["eq"][f"{r.id}|E0"] = res.gross.equity
            if label == "E2":
                ex[label]["final_ratio_spy"] = float(res.gross.equity.iloc[-1] / res.gross.equity.iloc[0] / ((1 + art["ret"]["spy_bh"]).prod()))
                ex[label]["final_ratio_qqq"] = float(res.gross.equity.iloc[-1] / res.gross.equity.iloc[0] / ((1 + art["ret"]["qqq_bh"]).prod()))
        for mult in STRESS:
            res = simrun(c, W, "E2", COST * mult, window)
            ex[f"E2_cost_x{mult}"] = row(R.sim_returns(res.gross), cash.reindex(R.sim_returns(res.gross).index))
        out["execution"][r.id] = ex
    for b in R.BENCHMARKS:
        out["execution"][b] = {"E2": out["cells"][b]}
    # eras: the returns of the main run read inside each era
    for cid, ret in art["ret"].items():
        if cid in out["cells"] and out["cells"][cid]["grid"] != "parity_scalar":
            e1, e2 = ret.loc[:ERA_SPLIT], ret.loc[ERA_SPLIT:]
            out["cells"][cid]["era1"] = row(e1, cash.reindex(e1.index))
            out["cells"][cid]["era2"] = row(e2, cash.reindex(e2.index))
    return out, art


def real_block(c: Ctx, art: dict) -> dict:
    window = (REAL0, REAL1)
    cash = c.cash_ret.loc[REAL0:REAL1]
    out = {"rows": {}, "window": [REAL0, REAL1], "sessions": int(len(c.real.loc[REAL0:REAL1]))}
    for r in R.RULES:
        W = art["W"][r.id]
        d = {}
        for mode in ("E0", "E1", "E2"):
            res = simrun(c, W, mode, COST, window, real=True)
            ret = R.sim_returns(res.gross)
            d[mode] = row(ret, cash.reindex(ret.index), {"trades_per_year": trades_of(W, c.real, mode, REAL_LEGS, window)})
        out["rows"][r.id] = d
    for b, s in R.BENCHMARKS.items():
        ret = bh_returns(c, s, window)
        out["rows"][b] = {"E2": row(ret, cash.reindex(ret.index))}
    return out


def overnight_block(c: Ctx) -> dict:
    """Added after the first run (a diagnostic, not a hypothesis): the annualised return of each real fund split into the night (open of t over
    the close of t-1) and the session (close of t over the open of t), over the real window."""
    out = {}
    cl, op = c.real.loc[REAL0:REAL1], c.opens_real.loc[REAL0:REAL1]
    for t in cl.columns:
        if t == "CASHX":
            continue
        night = (op[t] / cl[t].shift(1) - 1).dropna()
        day = (cl[t] / op[t] - 1).loc[night.index]
        n = len(night)
        out[t] = {"night_cagr": float((1 + night).prod() ** (TRADING_DAYS_Y / n) - 1), "session_cagr": float((1 + day).prod() ** (TRADING_DAYS_Y / n) - 1),
                  "total_cagr": float(((1 + night) * (1 + day)).prod() ** (TRADING_DAYS_Y / n) - 1), "sessions": int(n)}
    return out


def exit_block(c: Ctx, main: dict, art: dict) -> dict:
    """The 7 on/off rules over the 7 exit assets: the 42 new cells plus the 7 that are the post's own rules."""
    window_cash = c.cash_ret
    rows: dict = {r.id: {} for r in R.EXIT_RULES}
    for r in R.EXIT_RULES:
        for e in R.EXIT_ASSETS:
            cid = f"exit_{r.id}_{e}"
            if cid in main["cells"]:
                m = main["cells"][cid]
            else:
                m = main["cells"][r.id]                      # the post's own rule: ZROZ, or CASHX for the LRS
                assert e == r.off or e == ("ZROZ" if r.off == "ZROZ" else "CASHX")
            rows[r.id][e] = {k: m[k] for k in ("cagr", "mdd", "sortino", "sharpe", "trades_per_year")} | {"sortino_e1": m["era1"]["sortino"], "sortino_e2": m["era2"]["sortino"],
                                                                                                      "cagr_e1": m["era1"]["cagr"], "cagr_e2": m["era2"]["cagr"]}
    rank = {}
    for rid, d in rows.items():
        order = sorted(d, key=lambda e: -d[e]["sortino"])
        rank[rid] = {"order": order, "zroz_first": order[0] == "ZROZ", "ief_ge_cash": bool(d["IEF"]["sortino"] >= d["CASHX"]["sortino"]),
                     "kmlm_not_above_ief": bool(d["KMLM"]["sortino"] <= d["IEF"]["sortino"]),
                     "best": order[0], "worst": order[-1], "cash_rank": order.index("CASHX") + 1}
    q = rows["quad_k2"]
    exits = list(q)
    rho = R.spearman([q[e]["sortino_e1"] for e in exits], [q[e]["sortino_e2"] for e in exits])
    by_rule = {rid: R.spearman([d[e]["sortino_e1"] for e in exits], [d[e]["sortino_e2"] for e in exits]) for rid, d in rows.items()}
    era_order = {rid: {"era1": sorted(d, key=lambda e: -d[e]["sortino_e1"]), "era2": sorted(d, key=lambda e: -d[e]["sortino_e2"])} for rid, d in rows.items()}
    return {"rows": rows, "rank": rank, "n_rules": len(rows), "counts": {"zroz_first": sum(v["zroz_first"] for v in rank.values()), "ief_ge_cash": sum(v["ief_ge_cash"] for v in rank.values()),
                                                                          "kmlm_not_above_ief": sum(v["kmlm_not_above_ief"] for v in rank.values())},
            "quad_spearman_eras": rho, "spearman_eras_by_rule": by_rule, "era_order": era_order}


def weekly_block(main: dict) -> dict:
    out = {}
    for r in R.RULES:
        d, w = main["cells"][r.id], main["cells"][f"weekly_{r.id}"]
        out[r.id] = {"daily": {k: d[k] for k in ("cagr", "sortino", "mdd", "trades_per_year")}, "weekly": {k: w[k] for k in ("cagr", "sortino", "mdd", "trades_per_year")},
                     "loss_cagr_pp": (d["cagr"] - w["cagr"]) * 100, "trades_share": w["trades_per_year"] / d["trades_per_year"] if d["trades_per_year"] else None}
    return out


def qqq_signal_block(main: dict) -> dict:
    return {i: {"qld": {k: main["cells"][i][k] for k in ("cagr", "sortino", "mdd")}, "qqq": {k: main["cells"][f"qqq_{i}"][k] for k in ("cagr", "sortino", "mdd")},
                "gap_sortino": main["cells"][f"qqq_{i}"]["sortino"] - main["cells"][i]["sortino"]} for i in R.QQQ_SIGNAL_IDS}


def relative_block(main: dict, art: dict) -> dict:
    out = {}
    spy, qqq = art["eq"]["spy_bh"], art["eq"]["qqq_bh"]
    for rid in RULE_IDS + ["ath_gate"]:
        eq = art["eq"][rid]
        d = {}
        for name, b in (("spy", spy), ("qqq", qqq)):
            summ = relative_summary(relative_equity(eq, b))
            win = windows(eq, b, 10, warmup=0)
            monthly = win.groupby(win["start"].dt.to_period("M")).head(1)["ratio"].to_numpy()
            d[name] = {"pct_above": summ["pct_above"], "end": summ["end"], "excess_cagr": summ["excess_cagr"], "max_relative_drawdown": summ["max_relative_drawdown"],
                       "share_10y_gt1": float((monthly > 1).mean()), "n_10y": int(len(monthly)), "worst_10y": float(monthly.min())}
        out[rid] = d
    return out


def tax_block(c: Ctx, art: dict) -> dict:
    window = (MAIN0, MAIN1)
    out = {}
    jobs = {r.id: art["W"][r.id] for r in R.RULES} | {"spy_bh": pd.DataFrame({"SPY": 1.0}, c.sim.index), "qqq_bh": pd.DataFrame({"QQQ": 1.0}, c.sim.index)}
    for k, W in jobs.items():
        res = simrun(c, W, "E2", COST, window, tax_rate=0.15, fx=c.ptax, carry_loss=True)
        eq0, eq1 = res.gross.equity, res.net.equity
        days = (eq0.index[-1] - eq0.index[0]).days
        liq = res.net.liquidation_after_tax
        out[k] = {"cagr_gross": float((eq0.iloc[-1] / INITIAL) ** (365.25 / days) - 1), "cagr_net_equity": float((eq1.iloc[-1] / INITIAL) ** (365.25 / days) - 1),
                  "cagr_liquidated": float((liq / INITIAL) ** (365.25 / days) - 1), "final_gross": float(eq0.iloc[-1]), "liquidated": float(liq),
                  "tax_paid": float(res.net.taxes["tax"].sum()), "mdd_net": R.perf(eq1.pct_change().dropna())["mdd"]}
    return out


def matrix_of(main: dict, art: dict) -> tuple[np.ndarray, list[str]]:
    ids = [x.id for x in R.cells()]
    idx = art["ret"]["quad_k2"].index
    mat = np.column_stack([art["ret"][i].reindex(idx).fillna(0.0).to_numpy() for i in ids])
    return mat, ids


def gates_block(c: Ctx, art: dict, mat: np.ndarray) -> dict:
    window = (MAIN0, MAIN1)
    cfg = {k: v for k, v in GATE_CFG.items()}
    out = {}
    for sid in META["validation"]["series"]:
        W = art["W"][sid]
        eq = art["eq"][sid]
        g = run_gates(eq, config=cfg, seed=SEED, pbo_returns=mat, rerun=lambda mult, W=W: simrun(c, W, "E2", COST * mult, window).gross.equity)
        out[sid] = _plain(g)
    return out


def dsr_block(art: dict, n_family: int, cash: pd.Series) -> dict:
    ns = {"n_78": META["n_trials"], "n_family": n_family, "n_vote_hunt": META["legacy_trials"]["vote_hunt"]["n"]}
    out = {"n": ns, "series": {}}
    for sid in META["validation"]["series"]:
        r = art["ret"][sid]
        ex = r - cash.reindex(r.index)
        out["series"][sid] = {"p_raw": {k: dsr(r, v)["p_value"] for k, v in ns.items()}, "p_excess": {k: dsr(ex, v)["p_value"] for k, v in ns.items()},
                              "sr_periodic": dsr(r, 2)["sr"], "sr_periodic_excess": dsr(ex, 2)["sr"]}
    return out


# ---- hypotheses -------------------------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    h: dict = {}
    b = BARS
    par = s["parity"]
    h["H1"] = {"n_within": par["n_within"], "of": par["n_rows"], "min": b["h1"]["rows_min"], "outside": [k for k, v in par["rows"].items() if not v["within"]],
               "pass": bool(par["n_within"] >= b["h1"]["rows_min"])}
    loss = {r: (s["execution"][r]["E0"]["cagr"] - s["execution"][r]["E2"]["cagr"]) * 100 for r in RULE_IDS}
    med = float(np.median(list(loss.values())))
    h["H2"] = {"median_loss_pp": med, "quad_loss_pp": loss["quad_k2"], "loss_pp": loss,
               "pass": bool(med <= b["h2"]["median_loss_pp_max"] and loss["quad_k2"] <= b["h2"]["quad_loss_pp_max"])}
    rr = s["real"]["rows"]
    gap = (rr["quad_k2"]["E1"]["cagr"] - rr["quad_k2"]["E0"]["cagr"]) * 100
    ge = {r: bool(rr[r]["E1"]["cagr"] >= rr[r]["E2"]["cagr"]) for r in RULE_IDS}
    h["H3"] = {"quad_gap_pp": gap, "open_ge_close_d1": int(sum(ge.values())), "of": len(RULE_IDS), "by_rule": ge,
               "pass": bool(abs(gap) <= b["h3"]["quad_gap_pp_max"] and sum(ge.values()) >= b["h3"]["rules_open_ge_close_min"])}
    ex = s["exit"]
    cnt = ex["counts"]
    h["H4"] = {"zroz_first": cnt["zroz_first"], "ief_ge_cash": cnt["ief_ge_cash"], "kmlm_not_above_ief": cnt["kmlm_not_above_ief"], "of": ex["n_rules"],
               "a": bool(cnt["zroz_first"] >= b["h4"]["zroz_first_min"]), "b": bool(cnt["ief_ge_cash"] >= b["h4"]["ief_ge_cash_min"]), "c": bool(cnt["kmlm_not_above_ief"] >= b["h4"]["kmlm_not_above_ief_min"])}
    h["H4"]["pass"] = bool(h["H4"]["a"] and h["H4"]["b"] and h["H4"]["c"])
    h["H5"] = {"spearman": ex["quad_spearman_eras"], "pass": bool(ex["quad_spearman_eras"] >= b["h5"]["spearman_min"])}
    rk = s["ranking"]
    h["H6"] = {"spearman": rk["spearman"], "octa_qld_rank": rk["rank_rebuilt"]["octa_k6_qld"], "pass": bool(rk["spearman"] >= b["h6"]["spearman_min"] and rk["rank_rebuilt"]["octa_k6_qld"] <= b["h6"]["octa_qld_top"])}
    rg = s["regime"]["quint_k3_tqqq"]
    h["H7"] = {"sortino_era1": rg["era1"], "sortino_era2": rg["era2"], "diff": rg["diff"], "pass": bool(rg["diff"] >= b["h7"]["sortino_diff_min"])}
    g = s["gates"]
    h["H8"] = {"passes_five": {k: v["overall_pass"] for k, v in g.items()}, "gate_passes": {k: v["passes"] for k, v in g.items()},
               "p_family": {k: v["gates"]["dsr"]["p_value_family"] for k, v in g.items()}, "pass": bool(not any(v["overall_pass"] for v in g.values()))}
    wk = s["weekly"]["quad_k2"]
    h["H9"] = {"loss_cagr_pp": wk["loss_cagr_pp"], "trades_share": wk["trades_share"], "pass": bool(wk["loss_cagr_pp"] <= b["h9"]["cagr_loss_pp_max"] and wk["trades_share"] <= b["h9"]["trades_share_max"])}
    return h


# ---- the run ----------------------------------------------------------------------------------------------------------------

def run() -> tuple[dict, dict]:
    t0 = time.time()
    c = Ctx()
    t0 = tick(f"data: sim {c.sim.shape}, real {c.real.shape} from {c.real.index[0]:%Y-%m-%d}", t0)
    n_family = trials.family_n(META["family"], rows=LEDGER_ROWS)
    s: dict = {"data": data_block(c)}
    s["trials"] = {"n_trials": META["n_trials"], "ledger_rows": LEDGER_ROWS, "n_family": n_family, "n_program": trials.totals(rows=LEDGER_ROWS)["program"],
                   "legacy": {"vote_hunt": META["legacy_trials"]["vote_hunt"]["n"], "rest": META["legacy_trials"]["rest"]["n"]},
                   "power": p_pass(years=38.9, sharpe=0.9, trials=n_family)}
    s["parity"] = parity_block(c)
    t0 = tick(f"parity: {s['parity']['n_within']} of {s['parity']['n_rows']} rows within the bars", t0)
    main, art = main_runs(c)
    t0 = tick("main: 74 cells, 13 rules x 5 modes, costs", t0)
    s["execution"] = main["execution"]
    s["cells"] = main["cells"]
    s["real"] = real_block(c, art)
    t0 = tick("real window: 13 rules x 3 modes", t0)
    s["overnight"] = overnight_block(c)
    s["exit"] = exit_block(c, main, art)
    s["weekly"] = weekly_block(main)
    s["qqq_signal"] = qqq_signal_block(main)
    s["ath_gate"] = {**{k: main["cells"]["ath_gate"][k] for k in ("cagr", "mdd", "sortino", "sharpe", "trades_per_year")}, "post_legacy": POST["legacy_numbers"]["ath_gate"],
                     "qqq": {k: main["cells"]["qqq_bh"][k] for k in ("cagr", "mdd", "sortino")}}
    order_rebuilt = sorted(RULE_IDS, key=lambda r: -main["cells"][r]["sortino"])
    order_post = sorted(RULE_IDS, key=lambda r: -POST[r]["sortino"])
    s["ranking"] = {"order_rebuilt": order_rebuilt, "order_post": order_post, "rank_rebuilt": {r: order_rebuilt.index(r) + 1 for r in RULE_IDS}, "rank_post": {r: order_post.index(r) + 1 for r in RULE_IDS},
                    "spearman": R.spearman([POST[r]["sortino"] for r in RULE_IDS], [main["cells"][r]["sortino"] for r in RULE_IDS]),
                    "spearman_parity": R.spearman([POST[r]["sortino"] for r in RULE_IDS], [s["parity"]["rows"][r]["sortino"] for r in RULE_IDS])}
    s["regime"] = {r: {"era1": main["cells"][r]["era1"]["sortino"], "era2": main["cells"][r]["era2"]["sortino"], "diff": main["cells"][r]["era2"]["sortino"] - main["cells"][r]["era1"]["sortino"],
                       "cagr_era1": main["cells"][r]["era1"]["cagr"], "cagr_era2": main["cells"][r]["era2"]["cagr"]} for r in RULE_IDS + list(R.BENCHMARKS)}
    t0 = tick("exit, weekly, qqq signal, ranking, regime", t0)
    s["relative"] = relative_block(main, art)
    s["tax"] = tax_block(c, art)
    t0 = tick("relative, tax", t0)
    mat, ids = matrix_of(main, art)
    s["gates"] = gates_block(c, art, mat)
    s["dsr"] = dsr_block(art, n_family, c.cash_ret)
    s["matrix"] = {"shape": list(mat.shape), "ids": ids}
    t0 = tick("gates and DSR", t0)
    s["hypotheses"] = hypotheses(s)
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    return _plain(s), art | {"ctx": c}


# ---- tables -----------------------------------------------------------------------------------------------------------------

def pct(x):
    return None if x is None else f"{x * 100:.2f}%"


def t_hypotheses(s):
    h = s["hypotheses"]
    rows = [{"H": k, "pass": "pass" if v["pass"] else "fail"} for k, v in h.items()]
    return markdown_table(rows, ["H", "pass"])


def t_parity(s):
    rows = []
    for k, v in s["parity"]["rows"].items():
        p = v["post"]
        rows.append({"rule": LABEL[k], "CAGR": pct(v["cagr_n252"]), "post CAGR": pct(p["cagr"]), "Sharpe": v["sharpe_raw"], "post Sharpe": p["sharpe"], "Sortino": v["sortino"], "post Sortino": p["sortino"],
                     "MDD": pct(v["mdd"]), "post MDD": pct(p["mdd"]), "within bars": "yes" if v["within"] else "no"})
    return markdown_table(rows, list(rows[0]), {"Sharpe": "{:.3f}", "post Sharpe": "{:.3f}", "Sortino": "{:.3f}", "post Sortino": "{:.3f}"})


def t_execution(s):
    rows = []
    for r in RULE_IDS:
        e = s["execution"][r]
        rows.append({"rule": LABEL[r], "E0 CAGR": pct(e["E0"]["cagr"]), "E2 CAGR": pct(e["E2"]["cagr"]), "D+2 CAGR": pct(e["D2"]["cagr"]), "loss E0 to E2 (pp)": (e["E0"]["cagr"] - e["E2"]["cagr"]) * 100,
                     "E0 Sortino": e["E0"]["sortino"], "E2 Sortino": e["E2"]["sortino"], "E2 MDD": pct(e["E2"]["mdd"]), "trades/yr E2": e["E2"]["trades_per_year"]})
    for b in R.BENCHMARKS:
        e = s["execution"][b]["E2"]
        rows.append({"rule": LABEL[b], "E0 CAGR": None, "E2 CAGR": pct(e["cagr"]), "D+2 CAGR": None, "loss E0 to E2 (pp)": None, "E0 Sortino": None, "E2 Sortino": e["sortino"], "E2 MDD": pct(e["mdd"]), "trades/yr E2": None})
    return markdown_table(rows, list(rows[0]), {"loss E0 to E2 (pp)": "{:.2f}", "E0 Sortino": "{:.3f}", "E2 Sortino": "{:.3f}", "trades/yr E2": "{:.1f}"})


def t_real(s):
    rows = []
    for r in RULE_IDS:
        e = s["real"]["rows"][r]
        rows.append({"rule": LABEL[r], "close D+0 CAGR": pct(e["E0"]["cagr"]), "next open CAGR": pct(e["E1"]["cagr"]), "close D+1 CAGR": pct(e["E2"]["cagr"]), "open - D+0 (pp)": (e["E1"]["cagr"] - e["E0"]["cagr"]) * 100,
                     "open - D+1 (pp)": (e["E1"]["cagr"] - e["E2"]["cagr"]) * 100, "open Sortino": e["E1"]["sortino"], "open MDD": pct(e["E1"]["mdd"])})
    for b in R.BENCHMARKS:
        e = s["real"]["rows"][b]["E2"]
        rows.append({"rule": LABEL[b], "close D+0 CAGR": None, "next open CAGR": None, "close D+1 CAGR": pct(e["cagr"]), "open - D+0 (pp)": None, "open - D+1 (pp)": None, "open Sortino": e["sortino"], "open MDD": pct(e["mdd"])})
    return markdown_table(rows, list(rows[0]), {"open - D+0 (pp)": "{:.2f}", "open - D+1 (pp)": "{:.2f}", "open Sortino": "{:.3f}"})


def t_exit(s):
    rows = []
    for rid, d in s["exit"]["rows"].items():
        rows.append({"rule": LABEL[rid], **{e: d[e]["sortino"] for e in R.EXIT_ASSETS}, "best": s["exit"]["rank"][rid]["best"], "worst": s["exit"]["rank"][rid]["worst"]})
    return markdown_table(rows, list(rows[0]), {e: "{:.3f}" for e in R.EXIT_ASSETS})


def t_exit_cagr(s):
    rows = []
    for rid, d in s["exit"]["rows"].items():
        rows.append({"rule": LABEL[rid], **{e: pct(d[e]["cagr"]) for e in R.EXIT_ASSETS}})
    return markdown_table(rows, list(rows[0]))


def t_exit_eras(s):
    rows = []
    for e in R.EXIT_ASSETS:
        d = s["exit"]["rows"]["quad_k2"][e]
        rows.append({"exit": e, "Sortino 1988-2009": d["sortino_e1"], "Sortino 2010-2026": d["sortino_e2"], "CAGR 1988-2009": pct(d["cagr_e1"]), "CAGR 2010-2026": pct(d["cagr_e2"])})
    return markdown_table(rows, list(rows[0]), {"Sortino 1988-2009": "{:.3f}", "Sortino 2010-2026": "{:.3f}"})


def t_weekly(s):
    rows = [{"rule": LABEL[r], "daily CAGR": pct(v["daily"]["cagr"]), "weekly CAGR": pct(v["weekly"]["cagr"]), "loss (pp)": v["loss_cagr_pp"], "daily trades/yr": v["daily"]["trades_per_year"],
             "weekly trades/yr": v["weekly"]["trades_per_year"], "daily Sortino": v["daily"]["sortino"], "weekly Sortino": v["weekly"]["sortino"]} for r, v in s["weekly"].items()]
    return markdown_table(rows, list(rows[0]), {"loss (pp)": "{:.2f}", "daily trades/yr": "{:.1f}", "weekly trades/yr": "{:.1f}", "daily Sortino": "{:.3f}", "weekly Sortino": "{:.3f}"})


def t_qqq(s):
    rows = [{"rule": LABEL[r], "Sortino (signal on the fund)": v["qld"]["sortino"], "Sortino (signal on QQQ, vol cap 20%)": v["qqq"]["sortino"], "gap": v["gap_sortino"], "CAGR fund": pct(v["qld"]["cagr"]), "CAGR QQQ signal": pct(v["qqq"]["cagr"])}
            for r, v in s["qqq_signal"].items()]
    return markdown_table(rows, list(rows[0]), {"Sortino (signal on the fund)": "{:.3f}", "Sortino (signal on QQQ, vol cap 20%)": "{:.3f}", "gap": "{:.3f}"})


def t_ranking(s):
    k = s["ranking"]
    rows = [{"rule": LABEL[r], "post rank": k["rank_post"][r], "rebuilt rank": k["rank_rebuilt"][r], "post Sortino": POST[r]["sortino"], "rebuilt Sortino (main)": s["cells"][r]["sortino"],
             "rebuilt Sortino (parity)": s["parity"]["rows"][r]["sortino"]} for r in k["order_post"]]
    return markdown_table(rows, list(rows[0]), {"post Sortino": "{:.3f}", "rebuilt Sortino (main)": "{:.3f}", "rebuilt Sortino (parity)": "{:.3f}"})


def t_regime(s):
    rows = [{"rule": LABEL[r], "Sortino 1988-2009": v["era1"], "Sortino 2010-2026": v["era2"], "difference": v["diff"], "CAGR 1988-2009": pct(v["cagr_era1"]), "CAGR 2010-2026": pct(v["cagr_era2"])} for r, v in s["regime"].items()]
    return markdown_table(rows, list(rows[0]), {"Sortino 1988-2009": "{:.3f}", "Sortino 2010-2026": "{:.3f}", "difference": "{:.3f}"})


def t_relative(s):
    rows = [{"rule": LABEL.get(r, r), "days above QQQ": pct(v["qqq"]["pct_above"]), "10y windows above QQQ": pct(v["qqq"]["share_10y_gt1"]), "final ratio vs QQQ": v["qqq"]["end"],
             "days above SPY": pct(v["spy"]["pct_above"]), "10y windows above SPY": pct(v["spy"]["share_10y_gt1"]), "final ratio vs SPY": v["spy"]["end"]} for r, v in s["relative"].items()]
    return markdown_table(rows, list(rows[0]), {"final ratio vs QQQ": "{:.2f}", "final ratio vs SPY": "{:.2f}"})


def t_tax(s):
    rows = [{"rule": LABEL[r], "CAGR before tax": pct(v["cagr_gross"]), "CAGR net of tax paid": pct(v["cagr_net_equity"]), "CAGR liquidated": pct(v["cagr_liquidated"]), "tax paid (USD)": v["tax_paid"]} for r, v in s["tax"].items()]
    return markdown_table(rows, list(rows[0]), {"tax paid (USD)": "{:,.0f}"})


def t_robustness(s):
    rows = []
    for r in RULE_IDS:
        e = s["execution"][r]
        rows.append({"rule": LABEL[r], "E2 CAGR": pct(e["E2"]["cagr"]), "E2 free CAGR": pct(e["E2_free"]["cagr"]), **{f"E2 {m}x cost CAGR": pct(e[f"E2_cost_x{m}"]["cagr"]) for m in STRESS},
                     "era 1 Sortino": s["cells"][r]["era1"]["sortino"], "era 2 Sortino": s["cells"][r]["era2"]["sortino"], "longest underwater (years)": e["E2"]["longest_underwater_years"]})
    return markdown_table(rows, list(rows[0]), {"era 1 Sortino": "{:.3f}", "era 2 Sortino": "{:.3f}", "longest underwater (years)": "{:.1f}"})


def t_gates(s):
    rows = []
    for k, v in s["gates"].items():
        rows.append({"series": LABEL[k], **{g: ("pass" if v["passes"].get(g) else "fail") for g in REQUIRED}, "all five": "pass" if v["overall_pass"] else "fail"})
    return markdown_table(rows, list(rows[0]))


def t_dsr(s):
    rows = []
    for k, v in s["dsr"]["series"].items():
        rows.append({"series": LABEL[k], **{f"p raw {n}": v["p_raw"][n] for n in s["dsr"]["n"]}, **{f"p excess {n}": v["p_excess"][n] for n in s["dsr"]["n"]}})
    return markdown_table(rows, list(rows[0]), {c: "{:.4f}" for c in rows[0] if c.startswith("p ")})


def t_overnight(s):
    rows = [{"fund": t, "night CAGR": pct(v["night_cagr"]), "session CAGR": pct(v["session_cagr"]), "total CAGR": pct(v["total_cagr"])} for t, v in s["overnight"].items()]
    return markdown_table(rows, list(rows[0]))


TABLES = [t_hypotheses, t_parity, t_execution, t_real, t_overnight, t_exit, t_exit_cagr, t_exit_eras, t_weekly, t_qqq, t_ranking, t_regime, t_relative, t_tax, t_robustness, t_gates, t_dsr]


# ---- figures ----------------------------------------------------------------------------------------------------------------

def figures(s: dict, art: dict) -> None:
    from oq_tools.report import charts

    ASSETS.mkdir(exist_ok=True)
    c: Ctx = art["ctx"]
    # fig01: the post's formula against the investable rule, the two anchors
    d = {}
    inv = {v: k for k, v in SIM_LEGS.items()}
    for rid in ("quad_k2", "rearm_t35d60"):
        r = R.BY_ID[rid]
        pr = R.parity_returns(R.target(c.sig86, r, mode="scalar"), c.rets86, PARITY0, PARITY1)
        d[f"{LABEL[rid]}, the post's formula (1986-2026, no cost)"] = (1 + pr).cumprod()
        d[f"{LABEL[rid]}, investable D+1 with 5 bps (1988-2026)"] = art["eq"][rid] / art["eq"][rid].iloc[0]
    q = c.rets86["SPY"].loc[PARITY0:PARITY1]
    d["SPY buy and hold"] = (1 + q).cumprod()
    d["QQQ buy and hold"] = (1 + c.rets86["QQQ"].loc[PARITY0:PARITY1]).cumprod()
    charts.save(charts.line(pd.DataFrame(d), title="Growth of 1: the post's formula and the rule you can trade", log=True, benchmark="SPY buy and hold", dashes=True, y_title="growth of 1 (log)",
                            subtitle="Dashes tell the lines apart; Rearm T35D60 is x1.20 in the post and 60% QLD + 40% TQQQ here"), ASSETS / "fig01-post-rules-growth.png")
    rows = s["real"]["rows"]
    df = pd.DataFrame({"close of the same day (D+0)": [rows[r]["E0"]["cagr"] for r in RULE_IDS], "next open": [rows[r]["E1"]["cagr"] for r in RULE_IDS],
                       "next close (D+1)": [rows[r]["E2"]["cagr"] for r in RULE_IDS]}, index=[LABEL[r] for r in RULE_IDS])
    charts.save(charts.bar(df, title="CAGR by execution: same close, next open, next close", orientation="h", value_format="{:.1%}", y_title=None,
                           subtitle="Real funds, 2010-02-11 to 2026-11-27, 5 bps a side; signals on the SIM series"), ASSETS / "fig02-execution-gap.png")
    ex = s["exit"]["rows"]
    hm = pd.DataFrame({e: [ex[r][e]["sortino"] for r in ex] for e in R.EXIT_ASSETS}, index=[LABEL[r] for r in ex])
    charts.save(charts.heatmap(hm, title="Sortino by exit asset", text=hm.map(lambda v: f"{v:.2f}"),
                               subtitle="Rows are the 7 on/off rules, columns the 7 exits; pass main (D+1, 5 bps), 1988-2026"), ASSETS / "fig03-exit-asset-sortino.png")
    q2 = ex["quad_k2"]
    df = pd.DataFrame({"1988-2009": [q2[e]["sortino_e1"] for e in R.EXIT_ASSETS], "2010-2026": [q2[e]["sortino_e2"] for e in R.EXIT_ASSETS]}, index=R.EXIT_ASSETS)
    charts.save(charts.dot(df, title="Quad Risk K2: Sortino of each exit asset, by era", x_title="Sortino (target 0, no risk-free rate)",
                           subtitle=f"Spearman of the two orders {s['exit']['quad_spearman_eras']:.2f}; pass main"), ASSETS / "fig04-exit-by-era.png")
    wk = s["weekly"]
    df = pd.DataFrame({"daily check": [wk[r]["daily"]["cagr"] for r in RULE_IDS], "weekly check": [wk[r]["weekly"]["cagr"] for r in RULE_IDS]}, index=[LABEL[r] for r in RULE_IDS])
    charts.save(charts.bar(df, title="CAGR with the daily check and the weekly check", orientation="h", value_format="{:.1%}", subtitle="Pass main (D+1, 5 bps), 1988-2026; the weekly state is read on the last session of the week"),
                ASSETS / "fig05-weekly-vs-daily.png")
    dd = {}
    for k in ("quad_k2", "rearm_t35d60"):
        e = art["eq"][k]
        dd[LABEL[k]] = e / e.cummax() - 1
    for k in R.BENCHMARKS:
        e = art["eq"][k]
        dd[LABEL[k]] = e / e.cummax() - 1
    charts.save(charts.line(pd.DataFrame(dd), title="Drawdown from the running high", percent=True, benchmark="SPY B&H", dashes=True,
                            subtitle="Pass main (D+1, 5 bps), 1988-2026, before tax"), ASSETS / "fig06-drawdowns.png")
    qb = art["eq"]["qqq_bh"]
    rel = {LABEL[k]: relative_equity(art["eq"][k], qb) for k in ("quad_k2", "octa_k6_qld", "rearm_t35d60")}
    rel["SPY B&H"] = relative_equity(art["eq"]["spy_bh"], qb)
    charts.save(charts.line(pd.DataFrame(rel), title="Strategy over QQQ buy and hold", log=True, benchmark="SPY B&H", dashes=True, y_title="ratio (log)",
                            subtitle="Above 1 the strategy is ahead of QQQ; every curve starts at 1 on 1988-01-04; pass main"), ASSETS / "fig07-relative-to-qqq.png")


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
