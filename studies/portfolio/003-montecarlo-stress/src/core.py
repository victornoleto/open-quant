"""Rules of study portfolio/003: the legs, the portfolios, the allocator universes, the summaries and the verdicts of the Monte Carlo stress.

The engine is `oq_tools.portfolio.stress` (joint stationary bootstrap, fixed weights or refitted allocators, one resampling per path for every
configuration) and the allocators are `oq_tools.optimization.allocators`. The legs come from other studies' files, loaded under other module names and
never copied or edited: the RSST discount (portfolio/001), the RSSX model and the bitcoin-neutral stress (return-stacking/001), the SMA200 slice
(static-leverage/004) and the M4UX curve (portfolio/002, which loads composer/001). The panel is put together by
`oq_tools.retirement.montecarlo.sample(..., synthetic=)`, which checks every curve against the market calendar.

What lives here is new and small: how the legs are built from the store's series, the panel of each window, the summary of a stress table (quantiles,
paired shares) and the verdicts of H1 to H10 from the measured numbers (so the tests can recompute them from the written results).

Everything takes plain frames and series, so the tests run on synthetic data.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from functools import cache, partial
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.optimization import allocators as A
from oq_tools.retirement import montecarlo
from oq_tools.validation.sharpe import sharpe

STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
BARS = META["bars"]
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 1e4
END = pd.Timestamp(META["windows"]["main"]["end"])
PORTFOLIOS = {k: dict(v) for k, v in META["portfolios"].items()}
UNIVERSES = {"P1": list(META["allocators"]["universe_P1"]["assets"]), "CUR": list(META["allocators"]["universe_CUR"]["assets"])}
LONG_COLS = list(META["windows"]["long"]["columns"])
MAIN_COLS = ["RSST", "GDE", "SPMO", "SCV", "RSSX", "RSSX_BTCN", "SMA_UPRO", "M4UX", "SPY"]
RSST_DISCOUNT_PP = 2.0
ER = {"SPMO": 0.0013, "AVUV": 0.0025, "SPY": 0.000945}      # a year: the SIMs of SPMO, VBR and SPY are fee-free (the fee rules of the legacy's `sim_fees`)
SMA = {"n": 200, "band": 0.02, "cost": COST}
BTC_NEUTRAL_START = "2010-07-19"
PX_TICKERS = ["RSSTSIM", "GDESIM", "SPMOSIM", "VBRSIM", "AVUV", "SPYSIM", "UPROSIM", "IEFSIM", "GLDSIM", "BTCSIM", "BTC-USD", "CASHX"]
_PREFIX = "LEG_"


# ---- the files of the other studies ------------------------------------------------------------------

def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_p001():
    """Study portfolio/001's core (`rsst_discount`), under another module name."""
    return _load("core_p001", STUDIES / "portfolio/001-f5-and-cart-upro" / "src" / "core.py")


@cache
def load_rs001():
    """Study return-stacking/001's core (`rssx`, `btc_neutral`, `align_btc`, `FEES`), under another module name."""
    return _load("core_rs001", STUDIES / "return-stacking/001-rssx-vs-gde" / "src" / "core.py")


@cache
def load_sl004():
    """Study static-leverage/004's core (`sleeve_returns`: the SMA200 slice), under another module name."""
    return _load("core_sl004", STUDIES / "static-leverage/004-ex-us-rolling-windows" / "src" / "core.py")


def rssx_spread() -> float:
    """The financing spread (a year) calibrated by return-stacking/001 on the real GDE, read from that study's written summary."""
    path = STUDIES / "return-stacking/001-rssx-vs-gde" / "results" / "summary.json"
    return float(json.loads(path.read_text())["spread"]["spread"])


def m4ux_curve() -> pd.Series:
    """The M4UX's net curve as portfolio/002 builds it (long panel, target 1, no contribution, no tax), from 1988-01-04 to the sleeve's end.
    portfolio/002's run module imports a sibling called `core`, so that name is pointed at portfolio/002's core while it loads and put back after."""
    src = STUDIES / "portfolio/002-core-plus-m4ux" / "src"
    saved_path, saved_core = list(sys.path), sys.modules.get("core")
    try:
        sys.modules["core"] = _load("core_p002", src / "core.py")
        sys.path.insert(0, str(src))
        run = _load("run_p002", src / "run.py")
        run.load()
        return run.sim("long", target=1.0, contrib=0.0, tax_rate=0.0).net.unit
    finally:
        sys.path[:] = saved_path
        if saved_core is None:
            sys.modules.pop("core", None)
        else:
            sys.modules["core"] = saved_core


# ---- the legs ----------------------------------------------------------------------------------------

def less_er(r: pd.Series, er: float, until=None) -> pd.Series:
    """Daily returns less `er` a year (per session); with `until`, only up to that date, inclusive."""
    fee = pd.Series(er / 252, index=r.index)
    if until is not None:
        fee = fee.where(r.index <= pd.Timestamp(until), 0.0)
    return r - fee


def levels(r: pd.Series) -> pd.Series:
    """Level (1 on the first date, the series' first price) of daily returns whose first value is missing; a missing return anywhere else raises."""
    r = r.copy()
    r.iloc[0] = 0.0
    if r.isna().any():
        raise ValueError(f"levels: no return on {r.index[r.isna().to_numpy().argmax()]:%Y-%m-%d}; cut or fill the series before building its level")
    return (1 + r).cumprod()


def splice_btc(btcsim: pd.Series, btcusd: pd.Series) -> pd.Series:
    """Bitcoin's daily returns: the reference site's BTCSIM up to the first BTC-USD price (the only source before 2014-09-17), BTC-USD after."""
    first = btcusd.dropna().index[0]
    rs, ru = btcsim.pct_change(), btcusd.pct_change()
    return pd.concat([rs.loc[:first], ru.loc[first:].iloc[1:]])


def stack_inputs(px: pd.DataFrame) -> pd.DataFrame:
    """SPY, GOLD, BTC and CASH daily returns on the SPYSIM sessions, from bitcoin's first price (bitcoin's seven-day price carried to the session, so Monday holds the weekend)."""
    rs = load_rs001()
    spy = px["SPYSIM"].dropna()
    btc = levels(splice_btc(px["BTCSIM"].dropna(), px["BTC-USD"].dropna()))
    lv = pd.DataFrame({"SPY": spy, "GOLD": px["GLDSIM"].dropna().reindex(spy.index), "BTC": rs.align_btc(btc, spy.index),
                       "CASH": px["CASHX"].dropna().reindex(spy.index)})
    return lv.loc[btc.index[0]:].pct_change(fill_method=None)


def rssx_legs(px: pd.DataFrame, spread: float, neutral_end) -> tuple[pd.Series, pd.Series]:
    """(RSSX, RSSX_BTCN) levels: the 60-session weekly model, and the same with the bitcoin it earns replaced by bitcoin at gold's mean log return over
    (BTC_NEUTRAL_START, neutral_end]. The weights keep coming from the real bitcoin returns."""
    rs, r = load_rs001(), stack_inputs(px)
    seg = r.loc[BTC_NEUTRAL_START:neutral_end].iloc[1:]
    hold = r["BTC"].copy()
    hold.loc[seg.index] = rs.btc_neutral(seg["BTC"], seg["GOLD"])
    rssx = rs.rssx(r, spread, 60, "W")[0]
    btcn = rs.rssx(r, spread, 60, "W", btc_hold=hold)[0]
    return rssx, btcn


def build_legs(px: pd.DataFrame, m4ux: pd.Series, spread: float, neutral_end=END) -> dict[str, pd.Series]:
    """Every leg of the panel as a level series, from the `load_prices` frame of PX_TICKERS and the M4UX curve."""
    ret = {t: px[t].dropna().pct_change() for t in ("RSSTSIM", "GDESIM", "SPMOSIM", "VBRSIM", "AVUV", "SPYSIM", "UPROSIM", "IEFSIM")}
    avuv_start = px["AVUV"].dropna().index[0]
    scv = pd.concat([ret["VBRSIM"].loc[:avuv_start], ret["AVUV"].loc[avuv_start:].iloc[1:]])
    sleeve = load_sl004().sleeve_returns(px["SPYSIM"].dropna(), ret["UPROSIM"], ret["IEFSIM"], SMA["n"], SMA["band"], SMA["cost"])
    rssx, btcn = rssx_legs(px, spread, neutral_end)
    return {"RSST": levels(load_p001().rsst_discount(ret["RSSTSIM"], RSST_DISCOUNT_PP)),
            "GDE": levels(ret["GDESIM"]),
            "SPMO": levels(less_er(ret["SPMOSIM"], ER["SPMO"])),
            "SCV": levels(less_er(scv, ER["AVUV"], avuv_start)),
            "RSSX": rssx / rssx.dropna().iloc[0], "RSSX_BTCN": btcn / btcn.dropna().iloc[0],
            "SMA_UPRO": levels(sleeve.loc[px["IEFSIM"].dropna().index[0]:]),      # IEFSIM starts in 1962: before it the slice has gaps whenever the signal is off
            "M4UX": m4ux,
            "SPY": levels(less_er(ret["SPYSIM"], ER["SPY"]))}


# ---- the panel ---------------------------------------------------------------------------------------

def panel(legs: dict[str, pd.Series], cols: list[str], start=None, end=END) -> tuple[pd.DataFrame, pd.Series]:
    """(daily simple returns of `cols`, CASHX's) on the sessions every column and CASHX share from `start` (default: the first common one) to `end`.
    `oq_tools.retirement.montecarlo.sample` loads CASHX and checks each curve against its calendar (a gap or an off-calendar date raises)."""
    names = [_PREFIX + c for c in cols]
    body = {"start_date": str(pd.Timestamp(start).date()) if start is not None else None, "end_date": str(pd.Timestamp(end).date()), "start_val": 1}
    ports = [{"allocation": {n: 100 / len(cols) for n in names}}]
    s = montecarlo.sample(body, ports, synthetic={_PREFIX + c: legs[c] for c in cols})
    idx = s["index"][1:]
    r = pd.DataFrame(s["R"], index=idx, columns=s["tickers"]).rename(columns=lambda c: c.removeprefix(_PREFIX))[cols]
    return r, pd.Series(s["rf"], index=idx, name="CASHX")


def weights(name: str, cols) -> dict[str, float]:
    """The fixed weights of portfolio `name` on every column of the panel (zero where it holds nothing)."""
    w = PORTFOLIOS[name]
    unknown = set(w) - set(cols)
    if unknown:
        raise ValueError(f"portfolio {name} holds {sorted(unknown)}, which the panel does not have: panel columns are {list(cols)}")
    return {c: float(w.get(c, 0.0)) for c in cols}


def equal_weight(cols) -> dict[str, float]:
    return {c: 1 / len(cols) for c in cols}


def allocator_set(universe: str) -> dict[str, object]:
    """The configurations of one universe: equal weight (a dict) and the allocators; the bootstrap variants only over P1's assets (they answer H8)."""
    cfg = META["allocators"]["boot"]
    boot = partial(A.bootstrap_weights, n=cfg["inner_resamples"], block_mean=cfg["block_mean"], sample_frac=cfg["sample_frac"], seed=cfg["seed"])
    det = {"inverse_vol": A.inverse_vol, "min_variance": A.min_variance, "max_sharpe": A.max_sharpe, "min_cvar": A.min_cvar, "hrp": A.hrp}
    if universe == "P1":
        return {"deterministic": det, "bootstrap": {"boot_hrp": partial(boot, allocator=A.hrp), "boot_max_sharpe": partial(boot, allocator=A.max_sharpe)}}
    if universe == "CUR":
        return {"deterministic": det, "bootstrap": {}}
    raise ValueError(f"unknown allocator universe {universe!r}: use one of {sorted(UNIVERSES)}")


# ---- the summary of a stress table -------------------------------------------------------------------

def quantiles(df: pd.DataFrame, cols=("cagr", "mdd", "sharpe")) -> dict[str, float]:
    return {f"{c}_p{q}": float(df[c].quantile(q / 100)) for c in cols for q in (5, 50, 95)}


def summarize(stress_df: pd.DataFrame, refs: dict[str, str] | None = None) -> dict[str, dict]:
    """Per config of a stress table (`config`, `path`, `cagr`, `mdd`, `sharpe`, `w_<col>`): the quantiles p5/p50/p95 of cagr, mdd and sharpe, the shares of paths with a
    maximum drawdown worse than -30% and -40%, and for each `refs` entry `{key: config}` the share of paths in which the config's CAGR is above that config's on the same
    path (`p_beats_<key>`, null for the reference itself). The weight columns give the p5/p50/p95 of the mean target weight."""
    refs = refs or {}
    wide = stress_df.pivot(index="path", columns="config", values="cagr")
    if wide.isna().any().any():
        raise ValueError("the configs do not share the same paths: a pairing needs every config on every path")
    out = {}
    for cfg, g in stress_df.groupby("config", sort=False):
        row = {**quantiles(g), "n_paths": int(len(g)), "p_mdd_below_30": float((g["mdd"] < -0.30).mean()), "p_mdd_below_40": float((g["mdd"] < -0.40).mean())}
        for key, ref in refs.items():
            row[f"p_beats_{key}"] = None if cfg == ref else float((wide[cfg] > wide[ref]).mean())
        wcols = [c for c in g.columns if c.startswith("w_") and g[c].notna().any()]
        if wcols:
            row["weights"] = {c[2:]: {f"p{q}": float(g[c].quantile(q / 100)) for q in (5, 50, 95)} for c in wcols}
        out[cfg] = row
    return out


def widest_range(weights_row: dict) -> tuple[str, float]:
    """The asset whose p5-p95 range of the mean target weight is the widest, and that range."""
    asset = max(weights_row, key=lambda a: weights_row[a]["p95"] - weights_row[a]["p5"])
    return asset, weights_row[asset]["p95"] - weights_row[asset]["p5"]


# ---- the counted configurations ----------------------------------------------------------------------

def counted() -> list[tuple[str, str, int]]:
    """The 27 configurations of the registered n: (name, window, block). Portfolios 15, then the allocators of each universe (`<universe>|<allocator>`)."""
    out = [(p, "main", b) for b in (21, 63) for p in ("P1", "P2", "P3", "CUR")] + [("P3_BTCN", "main", 21)] + [(p, "long", b) for b in (21, 63) for p in ("P1", "P2", "CUR")]
    for uni in UNIVERSES:
        sets = allocator_set(uni)
        out += [(f"{uni}|{a}", "main", 21) for group in sets.values() for a in group]
    return out


# ---- the single history ------------------------------------------------------------------------------

def excess_sharpe(nav: pd.Series, rf: pd.Series) -> float:
    """Annualised Sharpe of the NAV's daily returns in excess of the CASHX return of the same day (the repository's convention for a single path)."""
    r = nav.pct_change().dropna()
    return sharpe(r - rf.reindex(r.index).fillna(0.0))


# ---- the verdicts ------------------------------------------------------------------------------------

EPS = 1e-12


def _row(mc: dict, key: str, cfg: str) -> dict:
    try:
        return mc[key][cfg]
    except KeyError as exc:
        raise KeyError(f"the Monte Carlo table has no row {cfg!r} in {key!r} (rows: {sorted(mc.get(key, {}))})") from exc


def verdicts(mc: dict, alloc: dict, hist: dict, bars: dict = BARS) -> dict:
    """H1 to H10 from the measured numbers. `mc` maps "<window>|<block>" to the `summarize` rows (refs spy and p2); `alloc` maps the universe ("P1", "CUR") to the
    `summarize` rows of its allocators (ref ew; `EW` the reference, `EW_200` the one of the bootstrap runs); `hist` has `p_jkm` and `required_passed` per portfolio."""
    out = {}
    b = bars["h1"]
    m = {p: _row(mc, "main|21", p)["p_beats_spy"] for p in b["portfolios"]}
    out["H1"] = {"pass": all(v >= b["p_beats_spy_min"] - EPS for v in m.values()), "measured": m}
    b = bars["h2"]
    spy = _row(mc, "main|21", "SPY")["sharpe_p50"]
    m = {p: _row(mc, "main|21", p)["sharpe_p50"] - spy for p in b["portfolios"]}
    out["H2"] = {"pass": all(abs(v) <= b["sharpe_gap_max"] + EPS for v in m.values()), "measured": m}
    b = bars["h3"]
    spy = _row(mc, "main|21", "SPY")["p_mdd_below_40"]
    m = {p: _row(mc, "main|21", p)["p_mdd_below_40"] - spy for p in b["portfolios"]}
    out["H3"] = {"pass": all(v >= b["p_mdd_below_40_excess_min"] - EPS for v in m.values()), "measured": m}
    b = bars["h4"]
    m = {p: _row(mc, "long|21", p)["p_beats_spy"] for p in b["portfolios"]}
    out["H4"] = {"pass": all(v >= b["p_beats_spy_min"] - EPS for v in m.values()), "measured": m}
    b = bars["h5"]
    p3, bn = _row(mc, "main|21", "P3"), _row(mc, "main|21", "P3_BTCN")
    m = {"cagr_p50_gap": p3["cagr_p50"] - bn["cagr_p50"], "p_beats_spy_btcn": bn["p_beats_spy"]}
    out["H5"] = {"pass": m["cagr_p50_gap"] >= b["cagr_p50_gap_min"] - EPS and m["p_beats_spy_btcn"] >= b["p_beats_spy_min"] - EPS, "measured": m}
    b = bars["h6"]
    gaps = {}
    for win in ("main", "long"):
        for cfg in mc[f"{win}|21"]:
            if cfg in mc[f"{win}|63"]:                       # P3_BTCN runs at block 21 only
                lo, hi = mc[f"{win}|21"][cfg], mc[f"{win}|63"][cfg]
                gaps[f"{cfg}|{win}"] = {"cagr_p50": hi["cagr_p50"] - lo["cagr_p50"], "mdd_p50": hi["mdd_p50"] - lo["mdd_p50"]}
    out["H6"] = {"pass": all(abs(g["cagr_p50"]) <= b["cagr_p50_gap_max"] + EPS and abs(g["mdd_p50"]) <= b["mdd_p50_gap_max"] + EPS for g in gaps.values()),
                 "measured": {"rows": len(gaps), "max_abs_cagr_p50": max(abs(g["cagr_p50"]) for g in gaps.values()),
                              "max_abs_mdd_p50": max(abs(g["mdd_p50"]) for g in gaps.values()), "gaps": gaps}}
    b = bars["h7"]
    m, ok = {}, True
    for uni in b["universes"]:
        rows = alloc[uni]
        for cfg, row in rows.items():
            if cfg.startswith("EW"):
                continue
            ref = rows["EW_200"] if cfg.startswith("boot") else rows["EW"]
            gap, p = row["cagr_p50"] - ref["cagr_p50"], row["p_beats_ew"]
            m[f"{uni}|{cfg}"] = {"cagr_p50_gap": gap, "p_beats_ew": p}
            ok &= abs(gap) <= b["cagr_p50_gap_max"] + EPS and b["p_beats_ew_range"][0] - EPS <= p <= b["p_beats_ew_range"][1] + EPS
    out["H7"] = {"pass": bool(ok), "measured": m}
    b = bars["h8"]
    rows = alloc[b["universe"]]
    sharpe_p50 = {c: r["sharpe_p50"] for c, r in rows.items() if c != "EW_200"}
    lowest = min(sharpe_p50, key=sharpe_p50.get)
    strictly_lowest = sharpe_p50[b["lowest_sharpe_p50"]] < min(v for c, v in sharpe_p50.items() if c != b["lowest_sharpe_p50"])
    ms, ms_range = widest_range(rows["max_sharpe"]["weights"])
    bs, bs_range = widest_range(rows["boot_max_sharpe"]["weights"])
    m = {"lowest_sharpe_p50": lowest, "sharpe_p50": sharpe_p50, "max_sharpe_range": ms_range, "max_sharpe_asset": ms,
         "boot_range": bs_range, "boot_asset": bs, "range_ratio": bs_range / ms_range}
    out["H8"] = {"pass": strictly_lowest and m["range_ratio"] <= b["boot_range_ratio_max"] + EPS, "measured": m}
    b = bars["h9"]
    cur = _row(mc, "main|21", "CUR")
    m = {"p_beats_spy": cur["p_beats_spy"], "p_beats_p2": cur["p_beats_p2"]}
    out["H9"] = {"pass": m["p_beats_spy"] >= b["p_beats_spy_min"] - EPS and m["p_beats_p2"] >= b["p_beats_p2_min"] - EPS, "measured": m}
    b = bars["h10"]
    m = {p: {"p_jkm": hist["p_jkm"][p], "required_passed": hist["required_passed"][p]} for p in b["portfolios"]}
    out["H10"] = {"pass": all(v["p_jkm"] > b["p_jkm_min"] and v["required_passed"] <= b["required_gates_max_passed"] for v in m.values()), "measured": m}
    return out
