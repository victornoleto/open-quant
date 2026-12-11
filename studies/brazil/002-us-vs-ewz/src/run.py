"""Study brazil/002: United States equity against Brazilian equity (EWZ) in fixed mixes, in dollars and in reais, after the post of 2024-04-16.

`uv run python studies/brazil/002-us-vs-ewz/src/run.py` writes results/ and assets/ and prints the verdicts; `--tables` rebuilds results/tables.md from
the written summary with no run. Windows, bars, costs and the family come from meta.yaml, written before the first run. Nothing here writes to the
database; the whole run takes about 15 seconds.
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

import oq_data.store as store  # noqa: E402
from oq_tools.core import relative  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.core.market import load_ptax  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.validation import power, trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402

warnings.filterwarnings("ignore")
META, STUDY, BARS = C.META, C.STUDY, C.BARS
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 10_000
WEIGHTS = META["configs"]["weights_ewz"]
HEAD_W = META["configs"]["headline"]["weight_ewz"]
HORIZONS = META["windows"]["rolling"]["horizons_years"]
LEGS = META["configs"]["us_legs"]
WIN = {k: (pd.Timestamp(str(v["start"])), pd.Timestamp(str(v["end"]))) for k, v in META["windows"].items() if "start" in v and "end" in v}
G: dict = {}


def plain(x):
    """JSON-safe copy: numpy scalars to python, NaN to null, dates to text."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set, frozenset)):
        return [plain(v) for v in x]
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else float(x)
    if isinstance(x, pd.Timestamp):
        return x.date().isoformat()
    if isinstance(x, datetime.date):
        return x.isoformat()
    return x


# ---------------------------------------------------------------- data and curves
def load() -> None:
    px = load_prices(["SPYSIM", "VTISIM", "EWZ", "CASHX"])
    G["px"], G["ptax"] = px, load_ptax()
    G["rf"] = px["CASHX"].pct_change()
    G["bvsp"] = store.bars("^BVSP", "1d", provider="yfinance")["c"]
    ewz_yf = store.bars("EWZ", "1d", provider="yfinance")
    G["ewz_yf"], G["ewz_price"] = ewz_yf["adj_c"], ewz_yf["c"]
    G["spy_price"] = load_prices(["SPY.price"])["SPY.price"]
    full = WIN["full"]
    common = px[["SPYSIM", "VTISIM", "EWZ"]].loc[full[0]:full[1]].dropna()
    if common.index[0] != full[0] or common.index[-1] != full[1]:
        raise ValueError(f"the common sessions run {common.index[0].date()} to {common.index[-1].date()}, not the registered {full[0].date()} to {full[1].date()}")
    gaps = common.index.to_series().diff().dt.days
    G["data"] = {"full_rows": len(common), "full_years": (full[1] - full[0]).days / 365.25, "gaps_over_5_days": {str(d.date()): int(v) for d, v in gaps[gaps > 5].items()},
                 "ptax_last": str(G["ptax"].index[-1].date()), "bvsp_last": str(G["bvsp"].index[-1].date()),
                 "ewz_rows": int(px["EWZ"].dropna().shape[0]), "ewz_yf_rows": int(G["ewz_yf"].shape[0])}


def leg(name: str, win: str) -> pd.Series:
    a, b = WIN[win]
    return G["px"][name].loc[a:b].dropna()


def build(us: str, w: float, win: str, cost: float = COST, **kw) -> pd.Series:
    return C.mix(leg(us, win), leg("EWZ", win), w, cost=cost, **kw)


def lens(curve: pd.Series) -> pd.Series:
    return C.to_brl(curve, G["ptax"])


def growth(curve: pd.Series, years: int) -> np.ndarray:
    return relative.windows(curve, pd.Series(1.0, curve.index), years)["growth_s"].to_numpy()


def cagr(curve: pd.Series) -> float:
    return float((curve.iloc[-1] / curve.iloc[0]) ** (365.25 / (curve.index[-1] - curve.index[0]).days) - 1)


def block(curve: pd.Series, rf: pd.Series | None = None) -> dict:
    """Daily statistics, the share of losing windows and the median compound annual growth rate of the holding periods, by horizon."""
    r = curve.pct_change().dropna()
    out = {"final": float(curve.iloc[-1] / curve.iloc[0]), "cagr": cagr(curve), "vol": float(r.std() * np.sqrt(252)), "max_dd": float((curve / curve.cummax() - 1).min())}
    if rf is not None:
        ex = r - rf.reindex(r.index).fillna(0.0)
        out["sharpe"] = float(ex.mean() / ex.std() * np.sqrt(252))
    out["neg"] = {str(h): C.loss_share(curve, h) for h in HORIZONS if len(curve) - 1 >= h * 252}
    out["median_cagr"] = {str(h): float(np.median(growth(curve, h)) ** (1 / h) - 1) for h in HORIZONS if len(curve) - 1 >= h * 252}
    return out


def name_of(us: str, w: float) -> str:
    return "EWZ_100" if w == 1.0 else f"{us}_{round(w * 100)}"


def configs() -> list[tuple[str, str, float]]:
    """The 21 registered configurations: the 11 weights over VTISIM and the 10 with some United States over SPYSIM."""
    return [(name_of(us, w), us, w) for us in LEGS for w in WEIGHTS if not (us != LEGS[0] and w == 1.0)]


# ---------------------------------------------------------------- post parity
def post_block() -> tuple[dict, dict]:
    a, b = WIN["post"]
    cur = {"EWZ": build("VTISIM", 1.0, "post", cost=0.0), "US": build("VTISIM", 0.0, "post", cost=0.0), "MIX_80_20": build("VTISIM", HEAD_W, "post", cost=0.0)}
    rf = G["px"]["CASHX"].loc[a:b]
    post = META["post_parity"]["portfolios"]
    rows, ann = {}, {k: C.annual_returns(v) for k, v in cur.items()}
    for k, v in cur.items():
        s = C.monthly_stats(v, rf, market=cur["US"])
        s["final_usd"] = float(s.pop("final") * META["post_parity"]["initial_usd"])
        mine = {x: s[x] for x in ("final_usd", "cagr", "stdev", "best_year", "worst_year", "max_dd", "sharpe", "sortino", "market_corr")}
        rows[k] = {"rebuilt": mine, "post": {"final_usd": post[k]["final"], **{x: post[k][x] for x in ("cagr", "stdev", "best_year", "worst_year", "max_dd", "sharpe", "sortino", "market_corr")}}}
        rows[k]["diff"] = {x: mine[x] - rows[k]["post"][x] for x in mine}
    # Added after the validation round (not registered): the 80/20 of the post window under other rebalance frequencies, to see which one the post's table matches.
    rebal = {}
    for f in ("Yearly", "Quarterly", "Monthly", "None"):
        st = C.monthly_stats(build("VTISIM", HEAD_W, "post", cost=0.0, freq=f), rf)
        rebal[f] = {k: st[k] for k in ("cagr", "best_year", "worst_year", "max_dd", "stdev")}
    return {"start": str(a.date()), "end": str(b.date()), "portfolios": rows, "rebalance_variants": rebal, "annual": {k: {str(int(y)): float(r) for y, r in v.items()} for k, v in ann.items()},
            "years": C.monthly_stats(cur["US"], rf)["years"]}, cur


# ---------------------------------------------------------------- the video
def video_block() -> dict:
    cur = {w: build("SPYSIM", w, "video", cost=0.0) for w in WEIGHTS}
    neg = {w: C.loss_share(c, 5) for w, c in cur.items()}
    mix = growth(cur[HEAD_W], 5)
    a, b = WIN["video"]
    # Added after H2 was read (not in the registered robustness list): both legs as bare prices, the way a price-only data source would show the two ETFs.
    po = {w: C.mix(G["spy_price"].loc[a:b].dropna(), G["ewz_price"].loc[a:b].dropna(), w, cost=0.0) for w in WEIGHTS}
    po_neg = {w: C.loss_share(c, 5) for w, c in po.items()}
    # Also added after the validation round: the total-return video window under other rebalance frequencies.
    rebal = {}
    for f in ("Monthly", "None"):
        nf = {w: C.loss_share(build("SPYSIM", w, "video", cost=0.0, freq=f), 5) for w in WEIGHTS}
        rebal[f] = {"neg5_mix": nf[HEAD_W], "min_weight": C.min_loss_weight(nf)}
    return {"rebalance_variants": rebal, "price_only": {"acc": {str(w): float(c.iloc[-1] / c.iloc[0] - 1) for w, c in po.items()}, "neg5": {str(w): v for w, v in po_neg.items()}, "min_weight": C.min_loss_weight(po_neg)},
            **{"start": str(WIN["video"][0].date()), "end": str(WIN["video"][1].date()), "acc": {str(w): float(c.iloc[-1] / c.iloc[0] - 1) for w, c in cur.items()},
            "neg5": {str(w): v for w, v in neg.items()}, "min_weight": C.min_loss_weight(neg), "windows_5y": int(len(mix)), "negative_5y_mix": int((mix < 1).sum()),
            "positive_5y_mix": int((mix >= 1).sum())}}


# ---------------------------------------------------------------- the full window
def full_window() -> tuple[dict, dict]:
    curves = {n: build(us, w, "full") for n, us, w in configs()}
    grid = {}
    for n, us, w in configs():
        grid[n] = {"leg": us, "weight_ewz": w, "usd": block(curves[n], G["rf"]), "brl": block(lens(curves[n]))}
    return grid, curves


def relative_block(cur: dict) -> dict:
    us = cur["VTISIM_0"]
    out = {}
    for n in (f"VTISIM_{round(HEAD_W * 100)}", "EWZ_100"):
        rel = relative.relative_equity(cur[n], us)
        out[n] = {"summary": relative.relative_summary(rel), "telltale": {str(h): relative.telltale(relative.windows(cur[n], us, h), h) for h in HORIZONS}}
    return out


def correlation_block(cur: dict) -> dict:
    us, ewz = cur["VTISIM_0"], cur["EWZ_100"]
    ru, rb = C.rolling_correlation(us, ewz), C.rolling_correlation(lens(us), lens(ewz))
    return {"usd": C.correlation(us, ewz), "brl": C.correlation(lens(us), lens(ewz)), "rolling_usd": {"min": float(ru.min()), "max": float(ru.max()), "last": float(ru.iloc[-1])},
            "rolling_brl": {"min": float(rb.min()), "max": float(rb.max()), "last": float(rb.iloc[-1])}, "share_months_brl_below_usd": float((rb < ru.reindex(rb.index)).mean())}, ru, rb


def since_2015_block() -> dict:
    out = {}
    for us in LEGS:
        c = {w: build(us, w, "since_2015") for w in (0.0, HEAD_W, 1.0)}
        out[us] = {"cagr": {str(w): cagr(v) for w, v in c.items()}, "gap_80_20": cagr(c[HEAD_W]) - cagr(c[0.0]), "max_dd": {str(w): float((v / v.cummax() - 1).min()) for w, v in c.items()}}
    return out


def extended_block() -> dict:
    a, b = WIN["extended"]
    ptax, bv = G["ptax"], G["bvsp"]
    asof = ptax.reindex(ptax.index.union(bv.index)).ffill().reindex(bv.index)
    old = (bv / asof).loc[a:]
    new = G["px"]["EWZ"].dropna()
    br = C.splice(old, new).loc[a:b]
    us = G["px"]["VTISIM"].loc[a:b].dropna()
    cur = {w: C.mix(us, br, w, cost=COST) for w in (0.0, HEAD_W, 1.0)}
    out = {"start": str(cur[0.0].index[0].date()), "end": str(cur[0.0].index[-1].date()), "sessions": int(len(cur[0.0])), "ewz_first": str(new.index[0].date()),
           "old_has_the_splice_date": bool(new.index[0] in old.index)}
    out["blocks"] = {str(w): block(c) for w, c in cur.items()}
    out["telltale_10y"] = relative.telltale(relative.windows(cur[HEAD_W], cur[0.0], 10), 10)
    return out


def last_days() -> dict:
    """The jump of the last sessions: EWZ against the Ibovespa over the PTAX, the two ways to see it."""
    px, bv, ptax = G["px"], G["bvsp"], G["ptax"]
    d1 = WIN["full"][1]
    d0 = px["EWZ"].dropna().index[px["EWZ"].dropna().index.get_loc(d1) - 1]
    ew = px["EWZ"]
    at = lambda s, d: float(s.reindex(s.index.union([d])).ffill().loc[d])  # noqa: E731
    out = {"from": str(d0.date()), "to": str(d1.date()), "ewz": float(ew.loc[d1] / ew.loc[d0] - 1), "bvsp_brl": at(bv, d1) / at(bv, d0) - 1, "ptax": at(ptax, d1) / at(ptax, d0) - 1}
    out["bvsp_usd"] = (1 + out["bvsp_brl"]) / (1 + out["ptax"]) - 1
    out["ewz_yfinance"] = float(G["ewz_yf"].loc[d1] / G["ewz_yf"].loc[d0] - 1)
    out["last_sessions_ewz"] = {str(d.date()): float(r) for d, r in ew.pct_change().dropna().iloc[-4:].items()}
    return out


def jump_effect() -> dict:
    """The full-window growth rates with the window cut before the jump of the last sessions (added after the validation round): how much of the headline the last session carries (EWZ has no session on 2026-11-26, a US holiday)."""
    ew = G["px"]["EWZ"].dropna()
    d0 = ew.index[ew.index.get_loc(WIN["full"][1]) - 1]
    us, e = G["px"]["VTISIM"].loc[WIN["full"][0]:d0].dropna(), ew.loc[WIN["full"][0]:d0]
    c = {w: C.mix(us, e, w, cost=COST) for w in (0.0, HEAD_W)}
    out = {"end": str(d0.date()), "usd": {"us": cagr(c[0.0]), "mix": cagr(c[HEAD_W])}, "brl": {"us": cagr(lens(c[0.0])), "mix": cagr(lens(c[HEAD_W]))}}
    out["gap_usd"], out["gap_brl"] = out["usd"]["mix"] - out["usd"]["us"], out["brl"]["mix"] - out["brl"]["us"]
    return out


def breakpoints() -> list:
    rows = []
    for y in (2000, 2005, 2010, 2015, 2020):
        a = G["px"]["EWZ"].dropna().index
        start = a[a >= pd.Timestamp(f"{y}-01-01")][0]
        us, ew = G["px"]["VTISIM"].loc[start:WIN["full"][1]].dropna(), G["px"]["EWZ"].loc[start:WIN["full"][1]].dropna()
        c = {w: C.mix(us, ew, w, cost=COST) for w in (0.0, HEAD_W, 1.0)}
        rows.append({"entry": str(start.date()), "cagr_us": cagr(c[0.0]), "cagr_80_20": cagr(c[HEAD_W]), "cagr_ewz": cagr(c[1.0]), "gap_80_20": cagr(c[HEAD_W]) - cagr(c[0.0]),
                     "neg5_us": C.loss_share(c[0.0], 5), "neg5_80_20": C.loss_share(c[HEAD_W], 5)})
    return rows


# ---------------------------------------------------------------- gates and robustness
def excess_curve(us: str, mult: float = 1.0, **kw) -> pd.Series:
    a, b = build(us, HEAD_W, "full", COST * mult, **kw), build(us, 0.0, "full", COST * mult, **kw)
    return (1.0 + (a.pct_change() - b.pct_change()).fillna(0.0)).cumprod()


def gates(curves: dict) -> dict:
    cfg = {k: v for k, v in META["validation"].items() if isinstance(v, dict)}
    mat = np.column_stack([c.pct_change().fillna(0.0).to_numpy() for c in curves.values()])
    out = {}
    for us in LEGS:
        g = run_gates(excess_curve(us), config=cfg, rerun=lambda m, u=us: excess_curve(u, m), pbo_returns=mat, seed=SEED)
        out[us] = {"passed_required": int(sum(g["passes"].get(x, False) for x in REQUIRED)), "passes": g["passes"], "detail": g["gates"], "overall_pass": g["overall_pass"]}
    return out


VARIANTS = {"base": {}, "cost_2x": {"mult": 2.0}, "cost_3x": {"mult": 3.0}, "d_plus_1": {"delay": 1}, "monthly_rebalance": {"freq": "Monthly"}, "no_rebalance": {"freq": "None"}}


def robustness() -> list:
    rows = []
    for us in LEGS:
        for name, v in VARIANTS.items():
            kw = {k: x for k, x in v.items() if k != "mult"}
            cost = COST * v.get("mult", 1.0)
            a, u = build(us, HEAD_W, "full", cost, **kw), build(us, 0.0, "full", cost, **kw)
            a15, u15 = build(us, HEAD_W, "since_2015", cost, **kw), build(us, 0.0, "since_2015", cost, **kw)
            p10 = relative.telltale(relative.windows(a, u, 10), 10)["p_gt1"]
            neg_gap = C.loss_share(a, 5) - C.loss_share(u, 5)
            gap15 = cagr(a15) - cagr(u15)
            rows.append({"leg": us, "variant": name, "cagr_80_20": cagr(a), "cagr_us": cagr(u), "gap_full": cagr(a) - cagr(u), "p_gt1_10y": p10, "neg5_gap": neg_gap, "gap_2015": gap15,
                         "H3": bool(p10 >= BARS["h3"]["p_gt1_min"]), "H4": bool(neg_gap <= BARS["h4"]["neg5_share_gap_max"]), "H6": bool(gap15 < BARS["h6"]["cagr_gap_max"])})
    return rows


def identities(cur: dict) -> dict:
    us, mix, ewz = cur["VTISIM_0"], cur[f"VTISIM_{round(HEAD_W * 100)}"], cur["EWZ_100"]
    r_usd = relative.relative_equity(mix, us)
    r_brl = relative.relative_equity(lens(mix), lens(us))
    free0, free1 = build("VTISIM", 0.0, "full", 0.0), build("VTISIM", 1.0, "full", 0.0)
    leg0, leg1 = leg("VTISIM", "full"), leg("EWZ", "full")
    yf = G["ewz_yf"].reindex(leg1.index).dropna()
    al = leg1.reindex(yf.index)
    d = (al.pct_change() - yf.pct_change()).abs().dropna()
    return {"i_brl_ratio_equals_usd_ratio": {"gap": float((r_brl / r_usd - 1).abs().max())},
            "ii_extremes": {"gap_us": float((free0 / (leg0 / leg0.iloc[0]) - 1).abs().max()), "gap_ewz": float((free1 / (leg1 / leg1.iloc[0]) - 1).abs().max())},
            "iii_ewz_vendors": {"cagr_gap": float(abs(cagr(al) - cagr(yf))), "max_daily_gap": float(d.max()), "max_daily_gap_date": str(d.idxmax().date()), "rows_compared": int(len(yf))},
            "tolerance": META["identities"]["tolerance"]}


# ---------------------------------------------------------------- summary
def build_summary() -> tuple[dict, dict]:
    t0 = time.time()
    tick = lambda m: print(f"[{time.time() - t0:6.0f}s] {m}", flush=True)  # noqa: E731
    load()
    post, post_cur = post_block()
    tick("post parity")
    video = video_block()
    tick("video window")
    grid, curves = full_window()
    tick("the 21 configurations")
    rel = relative_block(curves)
    corr, ru, rb = correlation_block(curves)
    s15 = since_2015_block()
    ext = extended_block()
    ld = last_days()
    jump = jump_effect()
    bp = breakpoints()
    tick("relative, correlation, 2015, extended")
    gate = gates(curves)
    tick("gates")
    rob = robustness()
    ident = identities(curves)
    tick("robustness and identities")
    rows = META["validation"]["dsr"]["ledger_rows"]
    fam = trials.family_n(META["family"], rows=rows)
    head = f"VTISIM_{round(HEAD_W * 100)}"
    neg_by_w = {lens_: {w: grid[name_of("VTISIM", w)][lens_]["neg"]["5"] for w in WEIGHTS} for lens_ in ("usd", "brl")}
    parts = {"parity": {k: {"cagr": v["rebuilt"]["cagr"], "max_dd": v["rebuilt"]["max_dd"]} for k, v in post["portfolios"].items()},
             "video": {"acc_mix": video["acc"][str(HEAD_W)], "acc_us": video["acc"]["0.0"], "acc_ewz": video["acc"]["1.0"], "neg5_mix": video["neg5"][str(HEAD_W)], "min_weight": video["min_weight"]},
             "p_gt1": rel[head]["telltale"][str(BARS["h3"]["horizon_years"])]["p_gt1"], "neg5_mix": grid[head]["usd"]["neg"]["5"], "neg5_us": grid["VTISIM_0"]["usd"]["neg"]["5"],
             "corr_usd": corr["usd"], "corr_brl": corr["brl"], "min_weight_usd": C.min_loss_weight(neg_by_w["usd"]), "min_weight_brl": C.min_loss_weight(neg_by_w["brl"]),
             "cagr_gap_2015": s15["VTISIM"]["gap_80_20"], "passed_required": gate["VTISIM"]["passed_required"]}
    V = C.verdicts(parts)
    s = {"slug": META["slug"], "n_trials": META["n_trials"], "family": META["family"], "seed": SEED, "bars": META["bars"], "head_weight": HEAD_W,
         "family_n": {"family_snapshot": fam, "program_snapshot": trials.totals(rows=rows)["program"], "this_study": META["n_trials"]},
         "power": power.p_pass(years=G["data"]["full_years"], sharpe=META["power"]["expected_sharpe"], trials=fam), "data": G["data"], "windows": {k: [str(a.date()), str(b.date())] for k, (a, b) in WIN.items()},
         "post": post, "video": video, "grid": grid, "relative": rel, "correlation": corr, "since_2015": s15, "extended": ext, "last_days": ld, "jump_effect": jump, "breakpoints": bp, "gates": gate,
         "robustness": rob, "identities": ident, "parts": parts, "verdicts": {h: v["pass"] for h, v in V.items()}, "hypotheses": V}
    G["series"] = {"post": post_cur, "curves": curves, "rolling": (ru, rb)}
    return plain(s), G["series"]


# ---------------------------------------------------------------- results files
def pct(x, d=2) -> str:
    return "—" if x is None else f"{100 * x:.{d}f}%"


def tables(s: dict) -> str:
    out = []
    p = s["post"]["portfolios"]
    rows = [{"portfolio": k, **{f"{m} {w}": p[k][w][m] for m in ("cagr", "max_dd") for w in ("post", "rebuilt")}} for k in p]
    out += ["## Parity with the post (2001-12-31 to 2024-03-28, month ends)", markdown_table(rows, ["portfolio", "cagr post", "cagr rebuilt", "max_dd post", "max_dd rebuilt"], {c: "{:.4f}" for c in ("cagr post", "cagr rebuilt", "max_dd post", "max_dd rebuilt")}), ""]
    g = s["grid"]
    rows = [{"weight EWZ": f"{int(w * 100)}%", "cagr usd": g[n]["usd"]["cagr"], "vol": g[n]["usd"]["vol"], "max dd usd": g[n]["usd"]["max_dd"], "neg5 usd": g[n]["usd"]["neg"]["5"], "cagr brl": g[n]["brl"]["cagr"],
             "max dd brl": g[n]["brl"]["max_dd"], "neg5 brl": g[n]["brl"]["neg"]["5"]} for w in META["configs"]["weights_ewz"] for n in [name_of("VTISIM", w)]]
    out += ["## The VTISIM mixes over the full window", markdown_table(rows, list(rows[0]), {c: "{:.4f}" for c in rows[0] if c != "weight EWZ"}), ""]
    rows = [{"pair": f"{k} vs VTISIM_0", "years": h, **{m: v["telltale"][h][m] for m in ("n_windows", "independent", "p_gt1", "median", "p10", "p90")}} for k, v in s["relative"].items() for h in v["telltale"]]
    out += ["## Telltale: final ratio over 100% VTISIM, every holding period (dollars; the ratio in reais is the same)", markdown_table(rows, list(rows[0]), {"p_gt1": "{:.3f}", "median": "{:.3f}", "p10": "{:.3f}", "p90": "{:.3f}", "independent": "{:.1f}"}), ""]
    rows = [{"hypothesis": h, "pass": s["verdicts"][h]} for h in s["verdicts"]]
    out += ["## Verdicts", markdown_table(rows, ["hypothesis", "pass"]), ""]
    rows = s["robustness"]
    out += ["## Robustness", markdown_table(rows, list(rows[0]), {c: "{:.4f}" for c in ("cagr_80_20", "cagr_us", "gap_full", "p_gt1_10y", "neg5_gap", "gap_2015")}), ""]
    return "\n".join(out) + "\n"


def write_results(s: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    rows = [{"portfolio": k, "metric": m, "post": v["post"][m], "rebuilt": v["rebuilt"][m], "diff": v["diff"][m]} for k, v in s["post"]["portfolios"].items() for m in v["post"]]
    pd.DataFrame(rows).to_csv(RESULTS / "parity.csv", index=False, float_format="%.6f")
    rows = [{"config": n, "leg": v["leg"], "weight_ewz": v["weight_ewz"], "lens": lens_, **{k: x for k, x in v[lens_].items() if not isinstance(x, dict)},
             **{f"neg{h}": x for h, x in v[lens_]["neg"].items()}, **{f"median_cagr{h}": x for h, x in v[lens_]["median_cagr"].items()}} for n, v in s["grid"].items() for lens_ in ("usd", "brl")]
    pd.DataFrame(rows).to_csv(RESULTS / "grid.csv", index=False, float_format="%.6f")
    rows = [{"pair": k, "years": int(h), **t} for k, v in s["relative"].items() for h, t in v["telltale"].items()]
    pd.DataFrame(rows).to_csv(RESULTS / "windows.csv", index=False, float_format="%.6f")
    pd.DataFrame(s["robustness"]).to_csv(RESULTS / "robustness.csv", index=False, float_format="%.6f")
    (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))


# ---------------------------------------------------------------- figures
def figures(s: dict, ser: dict) -> None:
    ASSETS.mkdir(exist_ok=True)
    sv = lambda fig, name: charts.save(fig, ASSETS / name)  # noqa: E731
    pc = ser["post"]
    f1 = pd.DataFrame({"80/20": pc["MIX_80_20"], "EWZ": pc["EWZ"], "US": pc["US"]}) * META["post_parity"]["initial_usd"]
    sv(charts.line(f1, title="US$ 10,000 in the post's three portfolios", subtitle="2001-12-31 to 2024-03-28, VTISIM and EWZ, 80/20 rebalanced yearly, no cost, log scale", y_title="US$", log=True, benchmark="US"), "fig01-post-parity.png")
    f2 = pd.DataFrame(s["post"]["annual"]).rename(columns={"MIX_80_20": "80/20"})
    sv(charts.bar(f2[["80/20", "EWZ", "US"]], title="Annual returns, 2002 to 2024", subtitle="Calendar years from month ends, the last one to March; the post's second image", y_title="return", value_format=None), "fig02-annual-returns.png")
    cur = ser["curves"]
    head, us = cur[f"VTISIM_{round(HEAD_W * 100)}"], cur["VTISIM_0"]
    f3 = pd.DataFrame({"80/20 over US": relative.relative_equity(head, us), "EWZ over US": relative.relative_equity(cur["EWZ_100"], us)})
    f3["US alone"] = 1.0
    sv(charts.line(f3, title="Relative equity against the United States alone", subtitle="2000-07-14 to 2026-11-27, VTISIM, base cost; in reais the curves are the same", log=True, benchmark="US alone"), "fig03-relative-equity.png")
    g = s["grid"]
    f4 = pd.DataFrame({lens_: {int(round(w * 100)): g[name_of("VTISIM", w)][lens_]["neg"]["5"] for w in WEIGHTS} for lens_ in ("usd", "brl")}).rename(columns={"usd": "dollars", "brl": "reais"})
    sv(charts.line(f4, title="Share of five-year holding periods that lose money", subtitle="By weight of EWZ (%), VTISIM leg, 2000-07-14 to 2026-11-27", y_title="share of windows", x_title="weight of EWZ (%)", percent=True), "fig04-loss-share-by-weight.png")
    f5 = pd.DataFrame({"80/20": relative.windows(head, us, 10).set_index("start")["ratio"], "50/50": relative.windows(cur["VTISIM_50"], us, 10).set_index("start")["ratio"]})
    f5["US alone"] = 1.0
    sv(charts.line(f5, title="Ten-year ratio to the United States alone, by entry date", subtitle="Final ratio of each ten-year holding period; above 1 the mix wins", log=True, benchmark="US alone"), "fig05-ten-year-ratio.png")
    ru, rb = ser["rolling"]
    f6 = pd.DataFrame({"dollars": ru, "reais": rb})
    sv(charts.line(f6, title="Correlation of the United States and EWZ", subtitle="Rolling 36 months of monthly returns, VTISIM and EWZ", y_title="correlation"), "fig06-rolling-correlation.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", action="store_true")
    a = ap.parse_args()
    if a.tables:
        (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))
        return
    s, ser = build_summary()
    write_results(s)
    figures(s, ser)
    print(json.dumps({h: v for h, v in s["verdicts"].items()}))


if __name__ == "__main__":
    main()
