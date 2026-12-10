"""Study trend-sleeve/009: do fees and taxes kill the leveraged rotation (LRS)? One entry point:
`uv run python studies/trend-sleeve/009-lrs-fees-and-taxes/src/run.py` (`--render` redoes tables and figures from the stored summary).
Writes results/summary.json (every number of the REPORT), results/tables.md and assets/fig*.png.

Sections: parity with the post (H1) and with the legacy (H2), the base case in every tax regime, the 26 rolling windows (H3), short term
against long term (H4), the top US bracket (H5), the ranking of 132 settings before and after tax (H6), costs (H7), execution on the real
fund (H8), the relative measure, the wash-sale count, the Brazilian exchange-rate effect and the gates (H9).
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
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows as rel_windows  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.power import p_pass  # noqa: E402

META, STUDY = R.META, R.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
WIN = {k: (str(v["start"]), str(v["end"])) for k, v in META["windows"].items() if k != "rolling"}
BARS = META["bars"]
POST = META["post_numbers"]
LEGACY = META["legacy_reference"]
# YAML 1.1 reads the keys `on` and `off` as booleans: put them back so an anchor is {signal, kind, n, tol, on, off}
ANCHOR = {k: {{True: "on", False: "off"}.get(a, a): b for a, b in v.items()} for k, v in META["anchors"].items()}
COMP = META["comparators"]
BASE = R.BASE_COST                    # percent, the tool's unit
GATE_CFG = {k: v for k, v in META["validation"].items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
LEDGER_ROWS = META["validation"]["dsr"]["ledger_rows"]
COMMISSION = {"min": META["costs"]["commission"]["min"]}
DUST = 1.0                            # percentage points of target change below which `min_change` does not trade (commission runs)
LIQUIDATED = {"none": False, "br_usd": False, "br": True, "br_old": False, "br30": True, "us_base": True, "us_high": True}
TICKERS = ["SPYSIM", "UPROSIM", "CASHX", "SSOSIM", "ZROZSIM", "GLDSIM", "IEFSIM"]


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", flush=True)
    return time.time()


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
        return float(o) if np.isfinite(o) else None
    return o


class World:
    """The data every block reads, loaded once."""

    def __init__(self):
        full = load_prices(TICKERS, ("1800-01-01", "2100-01-01"))
        self.frame = full
        self.dates = full["SPYSIM"].dropna().index
        self.ptax = market.load_ptax()
        self.cash = full["CASHX"]
        self.last = self.dates[-1].strftime("%Y-%m-%d")

    def closes(self, tickers, start, end) -> pd.DataFrame:
        return self.frame[list(tickers)].loc[start:end].dropna()


# ---- one evaluation ----------------------------------------------------------------------------------------------------

def rule_body(name: str, win: tuple[str, str], *, delay: int = 1, cost: float = BASE, on: str | None = None, **extra) -> dict:
    a = ANCHOR[name]
    body = R.ma_body(a["kind"], a["n"], a["tol"], on or a["on"], a["off"], signal=a["signal"], delay=delay, start=win[0], end=win[1], cost=cost)
    return {**body, **extra}


def rule_row(W: World, body: dict, regime: str, *, commission: dict | None = None, min_change: bool = False, curves: dict | None = None,
             label: str | None = None) -> dict:
    """One rule in one tax regime. Brazilian regimes go through `core.sim` (with the PTAX where the regime takes it), US ones through the
    lot report. `curves`: collects the taxed and the gross equity of the run under `label`. With a commission (or `min_change`) the run
    trades only when the target moves by DUST percentage points: with the simulator's default of rebalancing every session, the
    cash residue left by the fees would be topped up by an order of a few cents each session (about 250 orders a year, each charged)."""
    if R.is_us(regime):
        rep = R.run_us(body, regime)
        row = R.us_row(rep, cash=W.cash)
        if curves is not None:
            _, pre, post = rep["turnover_taxes"]["after_tax_overlay"]["chart"]
            idx = pd.to_datetime(rep["turnover_taxes"]["after_tax_overlay"]["chart"][0], unit="s").normalize()
            curves[label] = {"gross": pd.Series(pre, idx), "net": pd.Series(post, idx)}
        return row
    if commission or min_change:
        body = {**body, "min_change": DUST}
    res = R.run_br(body, regime, fx=W.ptax, commission=commission)
    row = R.br_row(res, liquidated=LIQUIDATED[regime], cash=W.cash)
    if curves is not None:
        curves[label] = {"gross": res.gross.equity, "net": res.net.equity}
    return row


def static_row(W: World, name: str, win: tuple[str, str], regime: str, *, cost: float = BASE, curves: dict | None = None,
               label: str | None = None) -> dict:
    c = COMP[name]
    weights, reb = c["tickers"], c["rebalance"]
    if R.is_us(regime):
        rep = R.run_static_us(weights, reb, regime, start=win[0], end=win[1], cost=cost)
        row = R.us_row(rep, cash=W.cash)
        if curves is not None:
            ch = rep["turnover_taxes"]["after_tax_overlay"]["chart"]
            idx = pd.to_datetime(ch[0], unit="s").normalize()
            curves[label] = {"gross": pd.Series(ch[1], idx), "net": pd.Series(ch[2], idx)}
        return row
    res = R.run_static_br(weights, reb, regime, closes=W.closes(weights, *win), cost=cost, fx=W.ptax)
    row = R.br_row(res, liquidated=LIQUIDATED[regime], cash=W.cash)
    if curves is not None:
        curves[label] = {"gross": res.gross.equity, "net": res.net.equity}
    return row


def slim(row: dict) -> dict:
    """The row without the per-year tax series (kept apart where the report uses them)."""
    return {k: v for k, v in row.items() if not k.startswith("tax_by_year")}


# ---- blocks ------------------------------------------------------------------------------------------------------------

def parity_post(W: World, t0: float) -> dict:
    """H1: D+0, no cost, 15% in dollars, the net curve (no liquidation), against the post."""
    out = {}
    for w in ("post58", "post30"):
        r = {"lrs": slim(rule_row(W, rule_body("lrs", WIN[w], delay=0, cost=0.0), "br_usd")),
             "spy": slim(static_row(W, "spy", WIN[w], "br_usd", cost=0.0)),
             "sso_zroz_gld": slim(static_row(W, "sso_zroz_gld", WIN[w], "br_usd", cost=0.0))}
        p = POST[w]
        r["post"] = {"lrs_cagr": p["lrs"]["cagr"], "lrs_tax_cagr": p["lrs_tax"]["cagr"], "drag_pp": p["drag_pp"], "lrs_mdd": p["lrs"]["mdd"],
                     "lrs_mdd_table": p["lrs"].get("mdd_in_table"), "spy_cagr": p["spy"]["cagr"], "spy_mdd": p["spy"]["mdd"],
                     "sso_cagr": p["sso_zroz_gld"]["cagr"], "sso_mdd": p["sso_zroz_gld"]["mdd"]}
        r["drag_gap_pp"] = r["lrs"]["drag_pp"] - p["drag_pp"]
        r["rule_of_thumb"] = {"cagr_085": 0.85 * r["lrs"]["cagr"], "measured": r["lrs"]["cagr_tax"], "gap_pp": (r["lrs"]["cagr_tax"] - 0.85 * r["lrs"]["cagr"]) * 100}
        out[w] = r
    rolling = []
    post_rows = {int(y): (c, m, ct, td) for y, c, m, ct, td in META["post_numbers"]["rolling_31y"]}
    for y, a, b in R.rolling_windows(W.dates):
        row = slim(rule_row(W, rule_body("lrs", (a, b), delay=0, cost=0.0), "br_usd"))
        rec = {"start_year": y, "start": a, "end": b, **{k: row[k] for k in ("cagr", "mdd", "cagr_tax", "drag_pp", "total_drag")}}
        if y in post_rows:
            c, m, ct, td = post_rows[y]
            rec["post"] = {"cagr": c / 100, "mdd": m / 100, "cagr_tax": ct / 100, "total_drag": td}
        rolling.append(rec)
    out["rolling"] = rolling
    sel = [r for r in rolling if "post" in r]
    out["rolling_post_rows"] = {"n": len(sel), "median_total_drag": float(np.median([r["total_drag"] for r in sel])),
                                "post_median": POST["median_total_drag"], "median_gross_gap_pp": float(np.median([(r["cagr"] - r["post"]["cagr"]) * 100 for r in sel])),
                                "median_drag_pp": float(np.median([r["drag_pp"] for r in sel])),
                                "median_post_drag_pp": float(np.median([(r["post"]["cagr"] - r["post"]["cagr_tax"]) * 100 for r in sel]))}
    tick("parity with the post", t0)
    return out


def parity_legacy(W: World, t0: float) -> dict:
    """H2: TAT, D+1, 5 bps, the legacy's window, against verify.json."""
    body = rule_body("tat", WIN["legacy_a"], delay=1, cost=BASE)
    out = {"gross_cost": slim(rule_row(W, body, "none"))}
    for regime in ("br_old", "br_usd", "br"):
        res = R.run_br(body, regime, fx=W.ptax)
        out[regime] = {"net_curve": slim(R.br_row(res, liquidated=False, cash=W.cash)), "liquidated": slim(R.br_row(res, liquidated=True, cash=W.cash))}
    gross = out["gross_cost"]["cagr"]
    out["legacy"] = {"gross": LEGACY["cagr_gross"], "old": LEGACY["old"], "law": LEGACY["law"], "law_liq": LEGACY["law_liq"],
                     "drag_old_pp": (LEGACY["cagr_gross"] - LEGACY["old"]) * 100, "drag_law_liq_pp": (LEGACY["cagr_gross"] - LEGACY["law_liq"]) * 100}
    out["gaps"] = {"br_liquidated_drag_pp": out["br"]["liquidated"]["drag_pp"], "br_old_drag_pp": out["br_old"]["net_curve"]["drag_pp"], "gross_gap_pp": (gross - LEGACY["cagr_gross"]) * 100}
    tick("parity with the legacy", t0)
    return out


def regimes_block(W: World, t0: float, curves: dict) -> dict:
    out = {}
    regimes = ("none", "br_usd", "br", "us_base", "us_high", "br30")
    for w in ("main", "post58", "post30"):
        out[w] = {}
        for name, kind in (("lrs", "rule"), ("gayed", "rule"), ("spy", "static"), ("sso_zroz_gld", "static")):
            out[w][name] = {}
            for regime in regimes:
                label = f"{name}|{w}|{regime}" if w == "main" else None
                cv = curves if label else None
                if kind == "rule":
                    row = rule_row(W, rule_body(name, WIN[w]), regime, curves=cv, label=label)
                else:
                    row = static_row(W, name, WIN[w], regime, curves=cv, label=label)
                out[w][name][regime] = row
        tick(f"regimes {w}", t0)
    return out


def rolling_base(W: World, t0: float) -> dict:
    """H3: 26 windows of 31 years at the base case, Brazilian regime liquidated; the US middle bracket for the figure."""
    rows = []
    for y, a, b in R.rolling_windows(W.dates):
        rec = {"start_year": y, "start": a, "end": b}
        for name, kind in (("lrs", "rule"), ("spy", "static")):
            for regime in ("br", "us_base"):
                row = rule_row(W, rule_body(name, (a, b)), regime) if kind == "rule" else static_row(W, name, (a, b), regime)
                rec[f"{name}|{regime}"] = {k: row[k] for k in ("cagr", "cagr_tax", "net_final", "gross_final", "total_drag", "drag_pp", "mdd_tax")}
        rows.append(rec)
    wins = sum(r["lrs|br"]["net_final"] > r["spy|br"]["net_final"] for r in rows)
    wins_us = sum(r["lrs|us_base"]["net_final"] > r["spy|us_base"]["net_final"] for r in rows)
    tick("rolling windows", t0)
    return {"windows": rows, "lrs_beats_spy_br": int(wins), "lrs_beats_spy_us_base": int(wins_us), "n": len(rows),
            "share_br": wins / len(rows), "share_us_base": wins_us / len(rows),
            "median_total_drag_br": float(np.median([r["lrs|br"]["total_drag"] for r in rows])),
            "median_total_drag_us_base": float(np.median([r["lrs|us_base"]["total_drag"] for r in rows]))}


def ranking(W: World, t0: float) -> tuple[dict, np.ndarray, pd.DatetimeIndex]:
    """H6: 132 settings, post58, base case, gross against taxed and liquidated (Brazilian and US middle bracket). Also the net
    returns of the same 132 on the main window (the panel of the PBO gate)."""
    cells = R.grid_cells()
    rows = []
    for kind, n, tol in cells:
        body = R.ma_body(kind, n, tol, "UPROSIM", "CASHX", delay=1, start=WIN["post58"][0], end=WIN["post58"][1], cost=BASE)
        res = R.run_br(body, "br", fx=W.ptax)
        br = R.br_row(res, liquidated=True)
        us = R.us_row(R.run_us(body, "us_base"))
        rows.append({"kind": kind, "n": n, "tol": tol, "cagr": br["cagr"], "cagr_br": br["cagr_tax"], "cagr_us_gross": us["cagr"],
                     "cagr_us": us["cagr_tax"], "drag_br_pp": br["drag_pp"], "drag_us_pp": us["drag_pp"], "trades_per_year": br["trade_days_per_year"]})
    df = pd.DataFrame(rows)
    sp_br, sp_us = R.spearman(df["cagr"], df["cagr_br"]), R.spearman(df["cagr_us_gross"], df["cagr_us"])
    sp_cross = R.spearman(df["cagr"], df["cagr_us"])
    top = lambda col: df.sort_values(col, ascending=False).head(10)[["kind", "n", "tol", col]].to_dict("records")      # noqa: E731
    out = {"cells": rows, "spearman_br": sp_br, "spearman_us_base": sp_us, "spearman_gross_vs_us_base": sp_cross,
           "top10_gross": top("cagr"), "top10_br": top("cagr_br"), "top10_us": top("cagr_us"),
           "top10_overlap_br": len({(r["kind"], r["n"], r["tol"]) for r in top("cagr")} & {(r["kind"], r["n"], r["tol"]) for r in top("cagr_br")}),
           "drag_br_pp": {"min": float(df["drag_br_pp"].min()), "median": float(df["drag_br_pp"].median()), "max": float(df["drag_br_pp"].max())},
           "drag_us_pp": {"min": float(df["drag_us_pp"].min()), "median": float(df["drag_us_pp"].median()), "max": float(df["drag_us_pp"].max())},
           "trades_vs_drag_spearman": R.spearman(df["trades_per_year"], df["drag_br_pp"]),
           "n_cells": len(rows)}
    t0 = tick("ranking (post58)", t0)
    panel, idx = [], None
    for kind, n, tol in cells:
        body = R.ma_body(kind, n, tol, "UPROSIM", "CASHX", delay=1, start=WIN["main"][0], end=WIN["main"][1], cost=BASE)
        eq = R.run_br(body, "br", fx=W.ptax).net.equity
        if idx is None:
            idx = eq.index
        assert eq.index.equals(idx), "the 132 settings must share one calendar for the PBO panel"
        panel.append(eq.pct_change().fillna(0).to_numpy())
    tick("ranking (main panel)", t0)
    return out, np.stack(panel, axis=1), idx


def costs_block(W: World, t0: float) -> dict:
    """H7: main window, Brazilian regime liquidated: 1x, 2x, 3x of the 5 bps, with and without the US$ 1 commission."""
    out = {}
    for name in ("lrs", "gayed"):
        rows = {}
        for label, mult, comm in (("zero", 0, None), ("1x", 1, None), ("2x", 2, None), ("3x", 3, None), ("1x+min_change", 1, None), ("1x+commission", 1, COMMISSION),
                                  ("3x+commission", 3, COMMISSION)):
            rows[label] = slim(rule_row(W, rule_body(name, WIN["main"], cost=BASE * mult), "br", commission=comm, min_change=label == "1x+min_change"))
        rows["drop_3x_commission_pp"] = (rows["1x"]["cagr_tax"] - rows["3x+commission"]["cagr_tax"]) * 100
        rows["drop_3x_pp"] = (rows["1x"]["cagr_tax"] - rows["3x"]["cagr_tax"]) * 100
        rows["drop_2x_pp"] = (rows["1x"]["cagr_tax"] - rows["2x"]["cagr_tax"]) * 100
        rows["commission_alone_pp"] = (rows["1x+min_change"]["cagr_tax"] - rows["1x+commission"]["cagr_tax"]) * 100
        rows["min_change_alone_pp"] = (rows["1x"]["cagr_tax"] - rows["1x+min_change"]["cagr_tax"]) * 100
        out[name] = rows
    tick("costs", t0)
    return out


def execution_block(W: World, t0: float, curves: dict) -> dict:
    """H8: the real fund (UPRO) from 2009-06-26, Brazilian regime liquidated, 5 bps and the US$ 1 commission."""
    out = {}
    win = WIN["real"]
    for label, extra, delay in (("D+0 close", {}, 0), ("D+1 close", {}, 1), ("D+2 close", {}, 2), ("next_open", {"execution": "next_open"}, 0)):
        body = rule_body("lrs", win, delay=delay, cost=BASE, on="UPRO", min_change=DUST, **extra)      # DUST: see `rule_row`
        res = R.run_br(body, "br", fx=W.ptax, commission=COMMISSION)
        out[label] = slim(R.br_row(res, liquidated=True, cash=W.cash))
        curves[f"real|{label}"] = {"gross": res.gross.equity, "net": res.net.equity}
    out["gap_next_open_pp"] = (out["next_open"]["cagr_tax"] - out["D+0 close"]["cagr_tax"]) * 100
    out["gap_gross_next_open_pp"] = (out["next_open"]["cagr"] - out["D+0 close"]["cagr"]) * 100
    spy = static_row(W, "spy", win, "br")           # SPYSIM buy and hold on the same window, for scale
    out["spy_bh"] = slim(spy)
    tick("execution", t0)
    return out


def fx_block(regimes: dict, W: World, t0: float) -> dict:
    """The Brazilian base with and without the exchange rate (both liquidated)."""
    out = {}
    for w in ("main", "post58", "post30"):
        out[w] = {}
        for name in ("lrs", "gayed"):
            body = rule_body(name, WIN[w])
            usd = R.br_row(R.run_br(body, "br_usd"), liquidated=True, cash=W.cash)
            brl = regimes[w][name]["br"]
            out[w][name] = {"cagr_br": brl["cagr_tax"], "cagr_usd": usd["cagr_tax"], "fx_effect_pp": (brl["cagr_tax"] - usd["cagr_tax"]) * 100,
                            "tax_br": brl["tax_paid"], "tax_usd": usd["tax_paid"]}
    tick("fx effect", t0)
    return out


def wash_block(W: World, t0: float) -> dict:
    out = {}
    for name in ("lrs", "gayed"):
        rep = R.run_us(rule_body(name, WIN["main"]), "us_base")
        sales, buys = rep["turnover_taxes"]["events"], R.purchases(rep)
        losses = [s for s in sales if s["realized_gain"] < 0 and s["event_type"] != "liquidation"]
        cand = R.wash_sale_candidates(sales, buys)
        out[name] = {"loss_sales": len(losses), "candidates": cand, "loss_sum": float(sum(s["realized_gain"] for s in losses)),
                     "sales_truncated": bool(rep["turnover_taxes"]["event_rows_limited"]), "purchases": len(buys)}
    tick("wash sale", t0)
    return out


def relative_block(W: World, curves: dict, t0: float) -> dict:
    """lrs against SPY, both Brazilian regime (net equity), main window."""
    eq, b = curves["lrs|main|br"]["net"], curves["spy|main|br"]["net"].reindex(curves["lrs|main|br"]["net"].index).ffill()
    b = b / b.iloc[0]
    rel = relative_equity(eq, b)
    out = {"summary": relative_summary(rel), "telltale": {str(y): telltale(rel_windows(eq, b, y, warmup=0), y) for y in (3, 5, 10)}}
    tick("relative", t0)
    return out


def gates_block(W: World, panel: np.ndarray, t0: float) -> dict:
    cfg = GATE_CFG
    body = rule_body("lrs", WIN["main"])
    eq = R.run_br(body, "br", fx=W.ptax).net.equity
    rerun = lambda m: R.run_br(rule_body("lrs", WIN["main"], cost=BASE * m), "br", fx=W.ptax).net.equity      # noqa: E731
    g = run_gates(eq, config=cfg, seed=SEED, pbo_returns=panel, rerun=rerun)
    tick("gates", t0)
    return _plain(g)


# ---- hypotheses ----------------------------------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    h: dict = {}
    b1 = BARS["h1"]
    p58, p30, rr = s["parity_post"]["post58"], s["parity_post"]["post30"], s["parity_post"]["rolling_post_rows"]
    h["H1"] = {"post58_drag_pp": p58["lrs"]["drag_pp"], "post58_gap_pp": p58["drag_gap_pp"], "post30_drag_pp": p30["lrs"]["drag_pp"], "post30_gap_pp": p30["drag_gap_pp"],
               "median_total_drag": rr["median_total_drag"], "median_gap": rr["median_total_drag"] - b1["median_total_drag"],
               "gross_gap_post58_pp": (p58["lrs"]["cagr"] - POST["post58"]["lrs"]["cagr"]) * 100, "gross_gap_post30_pp": (p30["lrs"]["cagr"] - POST["post30"]["lrs"]["cagr"]) * 100}
    h["H1"]["pass"] = bool(abs(h["H1"]["post58_gap_pp"]) <= b1["drag_gap_max_pp"] and abs(h["H1"]["post30_gap_pp"]) <= b1["drag_gap_max_pp"] and abs(h["H1"]["median_gap"]) <= b1["median_gap_max"])
    pl, b2 = s["parity_legacy"], BARS["h2"]
    h["H2"] = {"br_liquidated_drag_pp": pl["gaps"]["br_liquidated_drag_pp"], "br_liquidated_gap_pp": pl["gaps"]["br_liquidated_drag_pp"] - b2["law_liq_drag_pp"],
               "br_old_drag_pp": pl["gaps"]["br_old_drag_pp"], "br_old_gap_pp": pl["gaps"]["br_old_drag_pp"] - b2["old_drag_pp"]}
    h["H2"]["pass"] = bool(abs(h["H2"]["br_liquidated_gap_pp"]) <= b2["gap_max_pp"] and abs(h["H2"]["br_old_gap_pp"]) <= b2["gap_max_pp"])
    rg, ro = s["regimes"], s["rolling_base"]
    cmp = {w: {k: rg[w][k]["br"]["cagr_tax"] for k in ("lrs", "spy", "sso_zroz_gld")} for w in ("post58", "post30", "main")}
    h["H3"] = {"cagr_br": cmp, "rolling_share": ro["share_br"], "rolling_wins": ro["lrs_beats_spy_br"], "rolling_n": ro["n"],
               "ahead_everywhere": {w: bool(v["lrs"] > v["spy"] and v["lrs"] > v["sso_zroz_gld"]) for w, v in cmp.items()}}
    h["H3"]["pass"] = bool(all(h["H3"]["ahead_everywhere"].values()) and ro["share_br"] >= BARS["h3"]["rolling_share_min"])
    m = rg["main"]
    gap = lambda n: m[n]["us_base"]["drag_pp"] - m[n]["br"]["drag_pp"]      # noqa: E731
    h["H4"] = {"lrs_gap_pp": gap("lrs"), "gayed_gap_pp": gap("gayed"), "gayed_st_share": m["gayed"]["us_base"]["st_share"], "lrs_st_share": m["lrs"]["us_base"]["st_share"]}
    h["H4"]["pass"] = bool(h["H4"]["lrs_gap_pp"] >= BARS["h4"]["us_minus_br_drag_min_pp"] and h["H4"]["gayed_st_share"] >= BARS["h4"]["gayed_short_share_min"]
                           and h["H4"]["gayed_gap_pp"] > h["H4"]["lrs_gap_pp"])
    h["H5"] = {"lrs_cagr_us_high": m["lrs"]["us_high"]["cagr_tax"], "spy_cagr_us_high": m["spy"]["us_high"]["cagr_tax"],
               "sso_zroz_gld_cagr_us_high": m["sso_zroz_gld"]["us_high"]["cagr_tax"]}
    h["H5"]["pass"] = bool(h["H5"]["lrs_cagr_us_high"] > h["H5"]["spy_cagr_us_high"])
    rk, b6 = s["ranking"], BARS["h6"]
    h["H6"] = {"spearman_br": rk["spearman_br"], "pass": bool(rk["spearman_br"] >= b6["spearman_min"])}
    h["H6b"] = {"spearman_us_base": rk["spearman_us_base"], "spearman_gross_vs_us_base": rk["spearman_gross_vs_us_base"], "pass": bool(rk["spearman_us_base"] >= b6["spearman_min"])}
    c = s["costs"]
    h["H7"] = {"lrs_drop_pp": c["lrs"]["drop_3x_commission_pp"], "gayed_drop_pp": c["gayed"]["drop_3x_commission_pp"]}
    h["H7"]["pass"] = bool(h["H7"]["lrs_drop_pp"] < BARS["h7"]["lrs_drop_max_pp"] and h["H7"]["gayed_drop_pp"] >= BARS["h7"]["gayed_drop_min_pp"])
    e = s["execution"]
    h["H8"] = {"gap_next_open_pp": e["gap_next_open_pp"], "d0_cagr": e["D+0 close"]["cagr_tax"], "next_open_cagr": e["next_open"]["cagr_tax"], "d1_cagr": e["D+1 close"]["cagr_tax"]}
    h["H8"]["pass"] = bool(abs(h["H8"]["gap_next_open_pp"]) < BARS["h8"]["next_open_gap_max_pp"])
    g = s["gates"]
    h["H9"] = {"overall_pass": bool(g["overall_pass"]), "passes": g["passes"]}
    h["H9"]["pass"] = bool(not g["overall_pass"])
    return h


# ---- tables and figures ----------------------------------------------------------------------------------------------

def pct(x, d=2) -> str:
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def tables(s: dict) -> str:
    L = []
    L.append("## Parity with the post (D+0, no cost, 15% a year in dollars, the net curve)\n")
    rows = []
    for w, label in (("post58", "58 years"), ("post30", "30 years")):
        p = s["parity_post"][w]
        for who, key in (("LRS", "lrs"), ("SPY", "spy"), ("SSO/ZROZ/GLD", "sso_zroz_gld")):
            r = p[key]
            rows.append({"window": label, "series": who, "CAGR": pct(r["cagr"]), "CAGR taxed": pct(r["cagr_tax"]), "drag (pp)": f"{r['drag_pp']:.2f}",
                         "max drawdown": pct(r["mdd"], 1)})
    L.append(markdown_table(rows, list(rows[0])))
    L.append("\n## Rolling windows of 31 years, LRS at D+0 with no cost, 15% in dollars (the post's table, rows 13 to 26)\n")
    rows = []
    for r in s["parity_post"]["rolling"]:
        if "post" in r:
            rows.append({"start": r["start_year"], "CAGR": pct(r["cagr"]), "post CAGR": pct(r["post"]["cagr"]), "taxed": pct(r["cagr_tax"]), "post taxed": pct(r["post"]["cagr_tax"]),
                         "total drag": f"{r['total_drag']:.3f}", "post total drag": f"{r['post']['total_drag']:.3f}"})
    L.append(markdown_table(rows, list(rows[0])))
    L.append("\n## Base case by regime, main window (D+1, 5 bps a side)\n")
    rows = []
    for name, label in (("lrs", "LRS"), ("gayed", "Gayed"), ("spy", "SPY"), ("sso_zroz_gld", "SSO/ZROZ/GLD")):
        for regime, rl in (("none", "gross"), ("br_usd", "BR in USD"), ("br", "BR in BRL"), ("us_base", "US 24/15"), ("us_high", "US 40.8/23.8"), ("br30", "BR 30%")):
            r = s["regimes"]["main"][name][regime]
            rows.append({"series": label, "regime": rl, "CAGR": pct(r["cagr"]), "CAGR taxed": pct(r["cagr_tax"]), "drag (pp)": f"{r['drag_pp']:.2f}", "max drawdown": pct(r["mdd_tax"], 1),
                         "Sharpe": "n/a" if r["sharpe_tax"] is None else f"{r['sharpe_tax']:.2f}", "tax years": r["tax_years"], "trades/yr": f"{r['trade_days_per_year']:.1f}"})
    L.append(markdown_table(rows, list(rows[0])))
    L.append("\n## Rolling windows of 31 years at the base case (Brazilian regime, liquidated)\n")
    rows = [{"start": r["start_year"], "LRS": pct(r["lrs|br"]["cagr_tax"]), "SPY": pct(r["spy|br"]["cagr_tax"]), "LRS final": f"{r['lrs|br']['net_final']:,.0f}",
             "SPY final": f"{r['spy|br']['net_final']:,.0f}", "total drag BR": f"{r['lrs|br']['total_drag']:.3f}", "total drag US": f"{r['lrs|us_base']['total_drag']:.3f}"}
            for r in s["rolling_base"]["windows"]]
    L.append(markdown_table(rows, list(rows[0])))
    L.append("\n## Costs (main window, Brazilian regime liquidated)\n")
    rows = [{"series": n, "cost": k, "CAGR taxed": pct(v["cagr_tax"]), "trades/yr": f"{v['trade_days_per_year']:.1f}", "commissions (US$)": f"{v['commissions']:,.0f}"}
            for n, d in s["costs"].items() for k, v in d.items() if isinstance(v, dict)]
    L.append(markdown_table(rows, list(rows[0])))
    L.append("\n## Execution on the real fund (UPRO from 2009-06-26, Brazilian regime liquidated, 5 bps plus US$ 1)\n")
    rows = [{"execution": k, "CAGR": pct(v["cagr"]), "CAGR taxed": pct(v["cagr_tax"]), "drag (pp)": f"{v['drag_pp']:.2f}", "max drawdown": pct(v["mdd_tax"], 1), "trades/yr": f"{v['trade_days_per_year']:.1f}"}
            for k, v in s["execution"].items() if isinstance(v, dict) and "cagr_tax" in v]
    L.append(markdown_table(rows, list(rows[0])))
    L.append("\n## Ranking of the 132 settings (post58): top 10 before and after the Brazilian tax\n")
    rk = s["ranking"]
    top = lambda key, col: [f"{r['kind'].upper()}{r['n']} {r['tol']}%: {pct(r[col])}" for r in rk[key]]      # noqa: E731
    rows = [{"rank": i + 1, "gross": a, "taxed (BR)": b, "taxed (US 24/15)": c} for i, (a, b, c) in enumerate(zip(top("top10_gross", "cagr"), top("top10_br", "cagr_br"), top("top10_us", "cagr_us")))]
    L.append(markdown_table(rows, list(rows[0])))
    return "\n".join(L) + "\n"


def figures(s: dict, curves: dict) -> None:
    from oq_tools.report import charts

    ASSETS.mkdir(exist_ok=True)

    def growth(c):
        return c / c.iloc[0]

    d = {}
    for label, key in (("LRS gross", ("lrs|main|none", "net")), ("LRS BR in BRL", ("lrs|main|br", "net")), ("LRS US 24/15", ("lrs|main|us_base", "net")),
                       ("LRS US 40.8/23.8", ("lrs|main|us_high", "net")), ("SPY BR in BRL", ("spy|main|br", "net")),
                       ("SSO/ZROZ/GLD BR in BRL", ("sso_zroz_gld|main|br", "net"))):
        d[label] = growth(curves[key[0]][key[1]])
    frame = pd.DataFrame(d).ffill()
    charts.save(charts.line(frame, title="Growth of 1: LRS in four tax regimes against taxed SPY and SSO/ZROZ/GLD", log=True, benchmark="SPY BR in BRL", dashes=True,
                            y_title="growth of 1 (log)", subtitle="Main window 1968-2026; D+1, 5 bps a side; each curve net of the tax already paid, liquidation not shown"),
                ASSETS / "fig01-growth-by-regime.png")
    rb = s["rolling_base"]["windows"]
    df = pd.DataFrame({"BR in BRL (LRS)": [r["lrs|br"]["total_drag"] for r in rb], "US 24/15 (LRS)": [r["lrs|us_base"]["total_drag"] for r in rb]}, index=[r["start_year"] for r in rb])
    post = {r["start_year"]: r["post"]["total_drag"] for r in s["parity_post"]["rolling"] if "post" in r}
    df["the post (15% in dollars)"] = pd.Series(post)
    charts.save(charts.line(df, title="Total drag of the tax on LRS over 31-year windows", dashes=True, y_title="1 - taxed final value / gross final value", x_title="first year of the window",
                            subtitle="Total drag = share of the final value the tax takes; the post's rows are the 14 windows it published"), ASSETS / "fig02-rolling-total-drag.png")
    us = s["regimes"]["main"]["lrs"]["us_base"]
    br = s["regimes"]["main"]["lrs"]["br"]
    by = lambda d: {int(k): v for k, v in d.items()}      # noqa: E731  (JSON keys are text)
    tb, ts, tl = by(br["tax_by_year"]), by(us["tax_by_year_short"]), by(us["tax_by_year_long"])
    years = sorted(set(tb) | set(ts) | set(tl))
    # The lot report's yearly tax is computed on the pre-tax path (tax_paid is what the overlay actually paid after reinvesting the
    # remainder), so scale each US year by tax_paid / sum of the yearly estimates; the split by year then adds up to the tax paid.
    k = us["tax_paid"] / (sum(ts.values()) + sum(tl.values()))
    frame = pd.DataFrame({"BR in BRL": [tb.get(y, 0.0) for y in years], "US short term": [ts.get(y, 0.0) * k for y in years],
                          "US long term": [tl.get(y, 0.0) * k for y in years]}, index=years)
    first = years[0]
    frame = frame.groupby(first + ((frame.index - first) // 5) * 5).sum()
    frame.index = [f"{y}-{y + 4}" for y in frame.index]
    charts.save(charts.bar(frame / 1e6, title="Tax paid by LRS, five-year blocks (US$ million)", value_format="{:.1f}", y_title="US$ million",
                           subtitle="Main window; US = lot report (FIFO, 24% short, 15% long) with every year scaled by one factor so the total is the tax paid; BR = Law 14,754 paid in dollars"), ASSETS / "fig03-tax-by-year.png")
    rk = pd.DataFrame(s["ranking"]["cells"])
    rk["label"] = ""
    charts.save(charts.scatter(rk.assign(x=rk["cagr"] * 100, y=rk["cagr_br"] * 100), x="x", y="y", label="label", title="The 132 settings: gross CAGR against CAGR taxed in BRL",
                               x_title="gross CAGR (%)", y_title="taxed and liquidated CAGR (%)",
                               subtitle=f"post58, D+1, 5 bps; Spearman {s['ranking']['spearman_br']:.3f}"), ASSETS / "fig04-ranking-before-after-tax.png")
    ex = {k: growth(curves[f"real|{k}"]["net"]) for k in ("D+0 close", "D+1 close", "next_open")}
    charts.save(charts.line(pd.DataFrame(ex), title="LRS on the real fund (UPRO): same close, next session, next open", log=True, dashes=True, y_title="growth of 1 (log)",
                            subtitle="2009-2026; Brazilian regime; 5 bps a side and US$ 1 an order; net of the tax already paid"), ASSETS / "fig05-execution-real-upro.png")
    lrs, spy = curves["lrs|main|br"]["net"], curves["spy|main|br"]["net"]
    spy = spy.reindex(lrs.index).ffill()
    rel = {"LRS over SPY (both BR)": relative_equity(lrs, spy / spy.iloc[0])}
    g, sp = curves["lrs|main|none"]["net"], curves["spy|main|none"]["net"].reindex(curves["lrs|main|none"]["net"].index).ffill()
    rel["LRS over SPY (both gross)"] = relative_equity(g, sp / sp.iloc[0])
    charts.save(charts.line(pd.DataFrame(rel), title="LRS over SPY buy and hold, with and without the tax", log=True, dashes=True, y_title="ratio (log)",
                            subtitle="Above 1 the rule is ahead; every curve starts at 1 on 1968-04-01"), ASSETS / "fig06-telltale.png")


# ---- main ----------------------------------------------------------------------------------------------------------------

def run() -> dict:
    warnings.filterwarnings("ignore")
    t0 = time.time()
    W = World()
    t0 = tick("data loaded", t0)
    curves: dict = {}
    s: dict = {}
    s["data"] = {"windows": {k: list(v) for k, v in WIN.items()}, "last_session": W.last, "spysim": [W.dates[0].strftime("%Y-%m-%d"), W.last],
                 "ptax_first": W.ptax.index[0].strftime("%Y-%m-%d"), "sessions_main": int(len(W.dates[(W.dates >= WIN["main"][0]) & (W.dates <= WIN["main"][1])])),
                 "years_main": R.years_of(W.dates[(W.dates >= WIN["main"][0]) & (W.dates <= WIN["main"][1])]), "initial": R.INITIAL, "us_cost_factor": R.US_COST_FACTOR}
    s["parity_post"] = parity_post(W, t0)
    s["parity_legacy"] = parity_legacy(W, t0)
    s["regimes"] = regimes_block(W, t0, curves)
    s["rolling_base"] = rolling_base(W, t0)
    s["ranking"], panel, _ = ranking(W, t0)
    s["costs"] = costs_block(W, t0)
    s["execution"] = execution_block(W, t0, curves)
    s["fx_effect"] = fx_block(s["regimes"], W, t0)
    s["wash_sale"] = wash_block(W, t0)
    s["relative"] = relative_block(W, curves, t0)
    s["gates"] = gates_block(W, panel, t0)
    n_rows = LEDGER_ROWS
    s["trials"] = {"n_trials": META["n_trials"], "ledger_rows": n_rows, "n_family": trials.family_n(META["family"], rows=n_rows),
                   "n_program": trials.totals(rows=n_rows)["program"],
                   "power": p_pass(years=s["data"]["years_main"], sharpe=META["power"]["expected_sharpe"], trials=trials.family_n(META["family"], rows=n_rows))}
    s["hypotheses"] = hypotheses(s)
    s["verdicts"] = {k: v["pass"] for k, v in s["hypotheses"].items()}
    s = _plain(s)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    (RESULTS / "tables.md").write_text(tables(s))
    figures(s, curves)
    tick("done", t0)
    return s


def render() -> None:
    """Tables and the figures that need no curve, from the stored summary (the curves need the run)."""
    s = json.loads((RESULTS / "summary.json").read_text())
    (RESULTS / "tables.md").write_text(tables(s))


if __name__ == "__main__":
    render() if "--render" in sys.argv else run()
