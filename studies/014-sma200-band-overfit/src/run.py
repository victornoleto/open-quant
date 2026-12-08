"""Study 014: the SPY 200-day-average +4% / -3% rule against 762,960 alternatives.

`uv run python studies/014-sma200-band-overfit/src/run.py` runs the ten grids (cached in cache/, untracked; `--fresh` rebuilds them),
the overfitting battery, the walk-forward, the synthetic histories, the Reddit rule and the author's search, the sector pairs, the tax
and the robustness, then writes results/ and assets/ and prints the verdicts. Bars, gates, dates and the family come from meta.yaml,
written before the first run.
"""

from __future__ import annotations

import datetime
import json
import shutil
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grid as G  # noqa: E402
import overfit as O  # noqa: E402
import reddit as RD  # noqa: E402
import sectors as SE  # noqa: E402
import synthetic as SY  # noqa: E402

from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation import trials
from oq_tools.validation.gates import REQUIRED, run_gates
from oq_tools.validation.power import p_pass

META, STUDY, CACHE = G.META, G.STUDY, G.CACHE
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
BARS = META["bars"]
SEED = META["seed"]
COST = G.COST
UNIVERSES = [f"U{i}" for i in range(1, 11)]
PAIR = ("U1", "U3")
ANCHORS = {"SMA200 0/0": ("sma", 200, 0.0, 0.0, 1, "Daily"), "SMA200 +-2%": ("sma", 200, 0.02, 0.02, 1, "Daily"), "+4/-3": ("sma", 200, 0.04, 0.03, 1, "Daily")}
DESCRIPTIVE = {"U1": "SPY -> UPRO / T-bills", "U2": "SPY -> SSO / T-bills", "U3": "QQQ -> TQQQ / T-bills", "U4": "QQQ -> QLD / T-bills",
               "U5": "SPY -> UPRO / IEF", "U6": "SPY -> SSO / IEF", "U7": "QQQ -> TQQQ / IEF", "U8": "QQQ -> QLD / IEF",
               "U9": "SPY -> TQQQ / QQQ", "U10": "SPY -> TQQQ / T-bills"}
PARITY_END = str(META["parity"]["window_end"])
TOL = META["parity"]["tolerance"]
END = str(G.UNIVERSES["end"])


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


# ---- data -------------------------------------------------------------------------------------------

def prices() -> pd.DataFrame:
    """The store frame on SPYSIM's calendar, plus the 3x funds built by the reference site's formula on SPY and QQQ (ON3_SPY, ON3_QQQ),
    which the synthetic histories and their real counterpart share."""
    f = load_prices(META["datasets"]["tickers"])
    f = f.loc[f["SPYSIM"].dropna().index]
    fr = f["EFFRX"].pct_change().fillna(0.0).to_numpy()
    for name, col in (("ON3_SPY", "SPYSIM"), ("ON3_QQQ", "QQQSIM")):
        r = np.nan_to_num(f[col].pct_change().to_numpy())
        f[name] = np.cumprod(1 + SY.leveraged(r, fr))
        f.loc[f[col].isna(), name] = np.nan
    return f


def start_of(frame: pd.DataFrame, name: str):
    """The first day of a universe's window (the base day): a date, 300 sessions of QQQSIM (U3, U4, U7, U8) or the first return of TQQQSIM."""
    s = G.UNIVERSES[name]["start"]
    if isinstance(s, (datetime.date, datetime.datetime)):
        return pd.Timestamp(s)
    col, extra = ("QQQSIM", 300) if name in ("U3", "U4", "U7", "U8") else ("TQQQSIM", 1)
    return frame.index[int(frame.index.get_loc(frame[col].first_valid_index())) + extra]


def setup_of(frame: pd.DataFrame, name: str, end=None) -> G.Setup:
    u = G.UNIVERSES[name]
    return G.build_setup(frame, u["signal"], u["on"], u["off"], start_of(frame, name), end or END)


def cache_path(kind: str, name: str) -> Path:
    return CACHE / f"{kind}_{name}{'.pkl' if kind == 'cells' else '.npy'}"


def grid_of(frame: pd.DataFrame, name: str, fresh: bool) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, pd.DatetimeIndex, G.Setup]:
    """The grid of a universe, from the cache when it exists."""
    setup = setup_of(frame, name)
    files = {k: cache_path(k, name) for k in ("cells", "monthly", "cash", "months")}
    if not fresh and all(p.exists() for p in files.values()):
        return (pd.read_pickle(files["cells"]), np.load(files["monthly"], mmap_mode="r"), np.load(files["cash"]),
                pd.DatetimeIndex(np.load(files["months"])), setup)
    out = G.grid_universe(setup)
    CACHE.mkdir(exist_ok=True)
    out["cells"].to_pickle(files["cells"])
    np.save(files["monthly"], out["monthly"])
    np.save(files["cash"], out["cash"])
    np.save(files["months"], out["months"].to_numpy())
    return out["cells"], out["monthly"], out["cash"], out["months"], setup


def monthly_of(setup: G.Setup, r: np.ndarray) -> np.ndarray:
    return np.add.reduceat(np.log1p(r), G.month_starts(setup.window))


def curve(setup: G.Setup, r: np.ndarray) -> pd.Series:
    return pd.Series(10_000.0 * np.cumprod(1 + r), setup.window)


# ---- one universe -----------------------------------------------------------------------------------

def anchor_rows(cells: pd.DataFrame, sc: pd.DataFrame) -> dict:
    out = {}
    for name, cell in ANCHORS.items():
        j = G.cell_index(*cell)
        row = cells.loc[j]
        d = {f"{m}_{era}": float(row[f"{m}_{era}"]) for m in G.METRICS for era in G.ERAS}
        d.update({f"pct_nb{m}_{era}": float(O.pct_rank(sc[f"nb{m}_{era}"])[j]) for m in ("G", "S") for era in G.ERAS})
        d.update({"rank_G_full": int((cells["G_full"] >= row["G_full"]).sum()), "rank_S_full": int((cells["S_full"] >= row["S_full"]).sum()),
                  "peak_G": bool(sc.loc[j, "peakG"]), "index": int(j)})
        out[name] = d
    return out


def universe_block(name: str, cells, monthly, cash, months, setup: G.Setup, frame: pd.DataFrame, t0: float) -> tuple[dict, pd.DataFrame]:
    sc = O.scores(cells)
    j0 = G.cell_index(*ANCHORS["SMA200 0/0"])
    excess = O.excess_matrix(monthly, cash)
    out = {"description": DESCRIPTIVE[name], "span": [str(setup.window[0].date()), str(setup.window[-1].date())], "sessions": int(setup.T),
           "months": int(len(months)), "anchors": anchor_rows(cells, sc), "eras": O.eras_block(sc, cells)}
    out["pbo10"] = O.pbo_block(excess, BARS["h6"]["blocks"])
    del excess
    cols = O.sample_columns(G.N_CELLS, 2000, SEED, always=[G.cell_index(*c) for c in ANCHORS.values()])
    out["pbo16_sample"] = O.pbo_block(O.excess_matrix(monthly[:, cols], cash), 16)
    out["n_eff"] = O.n_effective(monthly, O.sample_columns(G.N_CELLS, 2000, SEED))
    out["n_eff_timing"] = O.n_effective(monthly, O.sample_columns(G.N_CELLS, 2000, SEED), against=np.asarray(monthly[:, j0], dtype=np.float64))
    # Reality Check and SPA against the plain SMA200 of the universe and the unlevered index
    index_col = G.UNIVERSES[name]["signal"]
    r_index = np.nan_to_num(frame[index_col].pct_change().iloc[setup.i0:setup.i0 + setup.T].to_numpy())
    kw = {"resamples": META["reality_check"]["resamples"], "block_mean": META["reality_check"]["mean_block_months"], "seed": SEED}
    out["rc_spa"] = {"sma200": O.rc_spa(monthly, cash, np.asarray(monthly[:, j0], dtype=np.float64), **kw),
                     "index_1x": O.rc_spa(monthly, cash, monthly_of(setup, r_index), **kw)}
    for b in out["rc_spa"].values():
        for m in ("G", "S"):
            b[m]["best"] = O.label(cells.loc[b[m]["k_best"]])
    # the best cell by Sharpe, deflated
    jb = int(np.argmax(cells["S_full"].to_numpy()))
    row = cells.loc[jb]
    _, r = G.cell_run(setup, row.kind, int(row.n), float(row.enter), float(row.exit), int(row.k), row.check)
    ex = (r - setup.rc)[1:]
    ne = max(2, int(round(out["n_eff"])))
    out["best_S"] = {"cell": O.label(row), "S": float(row.S_full), "G": float(row.G_full), "CAGR": float(row.CAGR_full), "MDD": float(row.MDD_full),
                     "deflated": O.deflated(ex, cells["S_full"].to_numpy(float) / np.sqrt(252),
                                            {"N_U": G.N_CELLS, "N_total": 10 * G.N_CELLS, "N_eff": ne})}
    tick(f"{name} battery", t0)
    return out, sc


# ---- the region and the walk-forward ------------------------------------------------------------------

def region_block(cells: dict, sc: dict, uni: dict, frame: pd.DataFrame, setups: dict, t0: float) -> tuple[dict, np.ndarray, list | None]:
    R, tag = O.region_with_relaxing(sc)
    out = {"rule": tag, "size": int(R.sum()), "in_R": {n: bool(R[G.cell_index(*c)]) for n, c in ANCHORS.items()}}
    if not R.any():
        return out, R, None
    c = O.medoid(cells["U1"], R)
    row = cells["U1"].loc[c]
    rr = cells["U1"][R]
    out.update({"centre": O.label(row), "centre_index": int(c), "centre_cell": [row.kind, int(row.n), float(row.enter), float(row.exit), int(row.k), row.check],
                "span": {"kind": sorted(rr.kind.unique()), "n": [int(rr.n.min()), int(rr.n.max())], "enter": [float(rr.enter.min()), float(rr.enter.max())],
                         "exit": [float(rr.exit.min()), float(rr.exit.max())], "k": sorted(map(int, rr.k.unique())), "check": sorted(rr.check.unique())}})
    out["centre_metrics"] = {u: {**{k: float(cells[u].loc[c, k]) for k in ("G_full", "S_full", "CAGR_full", "MDD_full", "TPY_full", "CAGR_e1", "CAGR_e2", "MDD_e1", "MDD_e2")},
                                 "pct_nbG_full": float(O.pct_rank(sc[u]["nbG_full"])[c]) if u in sc else None} for u in UNIVERSES}
    out["pbo_in_region"] = {}
    for u in PAIR:
        if R.sum() >= 4:
            monthly, cash = np.load(cache_path("monthly", u), mmap_mode="r"), np.load(cache_path("cash", u))
            out["pbo_in_region"][u] = O.pbo_block(O.excess_matrix(monthly[:, np.flatnonzero(R)], cash), 16)
    return out, R, c


def walk_block(cells: dict, frame: pd.DataFrame, R, t0: float) -> dict:
    out = {}
    for u, year in (("U1", 1950), ("U3", 2000)):
        monthly, cash = np.load(cache_path("monthly", u), mmap_mode="r"), np.load(cache_path("cash", u))
        months = pd.DatetimeIndex(np.load(cache_path("months", u)))
        fixed = {n: G.cell_index(*c) for n, c in ANCHORS.items()}
        out[u] = {"walk_forward": O.walk_forward(monthly, cash, months, fixed, year), "stability": O.stability(monthly, cash, cells[u], R)}
        for r in out[u]["walk_forward"]["rules"].values():
            r.pop("picks")
        tick(f"{u} walk-forward and stability", t0)
    return out


# ---- the synthetic histories (section 2) -----------------------------------------------------------

def synthetic_block(frame: pd.DataFrame, t0: float) -> dict:
    """1,000 histories in three cases; the real world is the same formula-built 3x fund on the real rows."""
    out = {}
    cases = {"U1": ("SPYSIM", "SPYSIM", "ON3_SPY", False, "CASHX", SY.PLANE, ("1928-01-03", END), None),
             "U9": ("SPYSIM", "QQQSIM", "ON3_QQQ", True, "QQQSIM", SY.PLANE, ("1986-01-03", END), None),
             "U10_author": ("SPYSIM", "QQQSIM", "ON3_QQQ", False, "CASHX", SY.AUTHOR, ("1986-01-03", END), ("2010-02-11", "2025-09-16"))}
    for case, (sig, idx_on, on3, off_index, off, cells, (a, b), span) in cases.items():
        rows = pd.DataFrame({"sig": frame[sig].pct_change(), "idx_on": frame[idx_on].pct_change(), "fr": frame["EFFRX"].pct_change(), "cash": frame["CASHX"].pct_change()})
        rows = rows.loc[a:b].dropna()
        length = len(frame.loc[span[0]:span[1]]) if span else len(rows)
        sim_g, sim_s = SY.simulate(rows, cells, off_index, length)
        start, end = span if span else (a, b)
        real = G.build_setup(frame, sig, on3, off, start, end)
        real_g, real_s = SY.plane_stats(real, cells)
        out[case] = SY.analyse(cells, sim_g, sim_s, real_g, real_s)
        out[case]["real_world"] = {"span": [str(real.window[0].date()), str(real.window[-1].date())], "sessions": int(real.T)}
        out[case]["argmax_counts"] = _argmax_counts(cells, sim_g)
        tick(f"synthetic {case}", t0)
    return out


def _argmax_counts(cells: list, sim: np.ndarray) -> list:
    """How often each cell was the argmax of G, as (enter, exit, count) rows."""
    best = pd.Series(sim.argmax(axis=1)).value_counts()
    return [[cells[int(j)][0], cells[int(j)][1], int(n)] for j, n in best.items()]


# ---- the Reddit rule and the author's search (section 1) ---------------------------------------------

PERIODS = {"author_tradingview": ("2010-02-11", "2025-09-16"), "author_reference": ("2003-01-01", "2025-09-16"), "before_2010": ("1986-01-03", "2010-02-10"),
           "since_the_post": ("2025-09-17", END), "whole": ("1986-01-03", END)}


def reddit_block(frame: pd.DataFrame, end: str, t0: float) -> dict:
    """The rule in each period of the post's table, with delay 1 and delay 0, the three exits, buy and hold, the author's 25 cells, the 5 x 5
    neighbourhood. `end` replaces the last date of the periods that run to the end (the parity version stops on 2026-10-26)."""
    res = {"periods": {}, "author_grid": {}, "neighbourhood": {}}
    per = {k: (a, end if b == END else b) for k, (a, b) in PERIODS.items()}
    for name, (a, b) in per.items():
        d = {"span": [a, b], **{f"buyhold_{t}": RD.buy_hold(frame, t, a, b) for t in ("QQQSIM", "TQQQSIM", "SPYSIM")}}
        for v in ("U9", "U10", "VDCA"):
            for delay in (1, 0):
                d[f"{v}_delay{delay}"] = RD.run_rule(frame, v, a, b, delay)[0]
            d[f"{v}_sma200"] = RD.run_rule(frame, v, a, b, 1, RD.PLAIN)[0]
        res["periods"][name] = d
    for name in ("author_tradingview", "before_2010", "since_the_post"):
        for delay in (1, 0):
            res["author_grid"][f"{name}_delay{delay}"] = RD.author_search(frame, *per[name], delay)
    for v, name in (("U10", "author_tradingview"), ("U9", "whole"), ("U9", "author_reference")):
        res["neighbourhood"][f"{v}_{name}"] = RD.neighbourhood(frame, v, *per[name])
    tick("reddit", t0)
    return res


def vdca_pair(frame: pd.DataFrame, a: str, b: str) -> dict:
    """The V-DCA exit against the plain exits over one period (delay 1)."""
    return {v: RD.run_rule(frame, v, a, b, 1)[0] for v in ("U9", "U10", "VDCA")}


# ---- tax, robustness, gates, relative ---------------------------------------------------------------

def tax_block(frame: pd.DataFrame, centre_cell) -> dict:
    """The 15% tax on the three rules and the centre of R: exit into T-bills (U1) or IEF (U5), 1928 / 1962 and 2000 on, and U9 from 1987."""
    rules = {**ANCHORS, "centre of R": tuple(centre_cell) if centre_cell else None}
    runs = [("U1", "1928-01-03"), ("U1", "2000-01-03"), ("U5", "1962-03-01"), ("U5", "2000-01-03"), ("U9", "1987-01-02")]
    out = {}
    for u, start in runs:
        spec = G.UNIVERSES[u]
        s = G.build_setup(frame, spec["signal"], spec["on"], spec["off"], start, END)
        for name, cell in rules.items():
            if cell is None:
                continue
            pos, _ = G.cell_run(s, *cell)
            out[f"{u} {start[:4]}+ {name}"] = SE.taxed(frame, s, pos, spec["on"], spec["off"])
    return out


def spliced_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """UPRO and IEF as the real fund from its launch on the simulation less the fund's expense ratio before it (study 013's convention)."""
    f = frame.copy()
    for name, real, sim_col, er in (("UPRO_SP", "UPRO", "UPROSIM", 0.91), ("IEF_SP", "IEF", "IEFSIM", 0.15)):
        r_sim = frame[sim_col].dropna().pct_change() - er / 100 / G.TRADING_DAYS
        real_s = frame[real].dropna()
        t0 = real_s.index[0]
        r = pd.concat([r_sim.loc[:t0].iloc[1:], real_s.pct_change().iloc[1:]])
        f[name] = pd.Series((1 + r).cumprod().to_numpy(), r.index).reindex(f.index)
    return f


def stats_of(setup: G.Setup, pos: np.ndarray, r: np.ndarray, rel: bool = False, frame: pd.DataFrame | None = None) -> dict:
    m = G.summarize(r, pos, setup.rc, setup.window)
    out = {"cagr": m["CAGR"], "mdd": m["MDD"], "tpy": m["TPY"], "sharpe": m["S"], "final": m["final"]}
    if rel:
        spy = frame["SPYSIM"].loc[setup.window]
        eq = curve(setup, r)
        out["relative"] = relative_summary(relative_equity(eq, spy), warmup=BARS["warmup"])
        out["telltale"] = {str(h): telltale(windows(eq, spy / spy.iloc[0] * 10_000, h, warmup=BARS["warmup"]), h) for h in BARS["relative_horizons"]}
    return out


def robustness_block(frame: pd.DataFrame, setups: dict, centre_cell) -> dict:
    """The anchor rules (and the centre) in U1: decision at the same close and one session later, costs 2x and 3x, eras, the metric relative
    to SPY, the real funds spliced onto the simulations, and the exit into IEF over 1962 on."""
    cells = {**ANCHORS, **({"centre of R": tuple(centre_cell)} if centre_cell else {})}
    s = setups["U1"]
    out = {}
    for name, cell in cells.items():
        base_pos, base_r = G.cell_run(s, *cell)
        d = {"base": stats_of(s, base_pos, base_r, rel=True, frame=frame)}
        for delay in (0, 2):
            p, r = G.cell_run(s, *cell, delay=delay)
            d[f"delay{delay}"] = stats_of(s, p, r)
        for mult in META["costs"]["stress"]:
            p, r = G.cell_run(s, *cell, cost=COST * mult)
            d[f"cost{mult}x"] = stats_of(s, p, r)
        d["eras"] = {}
        for era, (a, b) in {"1928-1961": ("1928-01-01", "1961-12-31"), "1962-1999": ("1962-01-01", "1999-12-31"), "2000-end": ("2000-01-01", END)}.items():
            keep = (s.window >= pd.Timestamp(a)) & (s.window <= pd.Timestamp(b))
            w = s.window[keep]
            nav = np.cumprod(1 + base_r[keep])
            years = (w[-1] - w[0]).days / 365.25
            d["eras"][era] = {"cagr": float(nav[-1] ** (1 / years) - 1), "mdd": float((nav / np.maximum.accumulate(nav) - 1).min())}
        out[name] = d
    sp = spliced_frame(frame)
    for name, cell in cells.items():
        spl = G.build_setup(sp, "SPYSIM", "UPRO_SP", "CASHX", "1928-01-03", END)
        p, r = G.cell_run(spl, *cell)
        out[name]["spliced_upro"] = stats_of(spl, p, r)
        ief = G.build_setup(sp, "SPYSIM", "UPRO_SP", "IEF_SP", "1962-03-01", END)
        p, r = G.cell_run(ief, *cell)
        out[name]["spliced_upro_ief_1962"] = stats_of(ief, p, r)
        sim_ief = G.build_setup(frame, "SPYSIM", "UPROSIM", "IEFSIM", "1962-03-01", END)
        p, r = G.cell_run(sim_ief, *cell)
        out[name]["sim_upro_ief_1962"] = stats_of(sim_ief, p, r)
    return out


def gates_block(setups: dict, cells: pd.DataFrame, pbo_s: float, centre_cell) -> dict:
    """The seven gates on each anchor of U1 before tax; the pbo gate is the 10-block CSCV of the whole U1 matrix by S (run_gates would need 16)."""
    cfg = {k: v for k, v in META["validation"].items() if k in ("dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
    s = setups["U1"]
    out = {}
    for name, cell in {**ANCHORS, **({"centre of R": tuple(centre_cell)} if centre_cell else {})}.items():
        _, r = G.cell_run(s, *cell)
        g = run_gates(curve(s, r), config=cfg, seed=SEED, rerun=lambda m, cell=cell: curve(s, G.cell_run(s, *cell, cost=COST * m)[1]))
        g["passes"]["pbo"] = bool(pbo_s < 0.5)
        g["gates"]["pbo"] = {"pbo": pbo_s, "n_blocks": BARS["h6"]["blocks"], "n_configs": G.N_CELLS, "note": "10-block CSCV of the whole U1 matrix by S"}
        g["overall_pass"] = all(g["passes"].get(x, False) for x in REQUIRED)
        out[name] = {"passes": g["passes"], "overall_pass": g["overall_pass"], "detail": g["gates"]}
    return out


# ---- sectors and behaviour (sections 6 and 7) --------------------------------------------------------

BEHAVIOUR = {"SPY": ("SPYSIM", "UPROSIM"), "QQQ": ("QQQSIM", "TQQQSIM"), "XLK": ("XLKSIM", "TECLSIM"), "VGT": ("VGT", None), "SMH": ("SMH", "SOXLSIM")}


def sector_block(frame: pd.DataFrame, stop, t0: float) -> dict:
    out = SE.sectors_block(frame, stop)
    first, last = META["behaviour"]["window"]
    last = min(pd.Timestamp(str(last)), pd.Timestamp(stop)) if stop else pd.Timestamp(str(last))
    out["behaviour"] = {}
    for name, (col, held) in BEHAVIOUR.items():
        a = max(pd.Timestamp(str(first)), SE.first_valid_plus(frame, [col]) if col in ("VGT", "SMH") else pd.Timestamp(str(first)))
        b = SE.last_valid(frame, [c for c in (col, held) if c], last)
        out["behaviour"][name] = {"span": [str(a.date()), str(b.date())], **SE.behaviour(frame, col, held, a, b)}
    tick("sectors", t0)
    return out


# ---- the hypotheses -----------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    """The eight registered bars, each with what was measured and whether it passed (read from the summary only)."""
    b = BARS
    out = {}
    u1 = s["plateau"]
    h = b["h1"]
    gaps = {k: abs(u1["anchors_cagr"][k] - u1["anchors_cagr"]["SMA200 0/0"]) for k in ("SMA200 +-2%", "+4/-3")}
    out["H1"] = {"block_min": u1["min"], "block_max": u1["max"], "cells": u1["cells"], "anchor_gaps": gaps,
                 "pass": bool(u1["min"] >= h["cagr_min"] and u1["max"] <= h["cagr_max"] and all(g <= h["anchors_gap_max"] for g in gaps.values()))}
    ag = s["reddit"]["author_grid"]
    ranks = {"main": ag["author_tradingview_delay1"]["rank_4_3"], "before": ag["before_2010_delay1"]["rank_4_3"], "since": ag["since_the_post_delay1"]["rank_4_3"]}
    out["H2"] = {"ranks": ranks, "pass": bool(ranks["main"] == b["h2"]["rank_main"] and ranks["before"] >= b["h2"]["rank_before_min"] and ranks["since"] >= b["h2"]["rank_since_min"])}
    syn = s["synthetic"]["U1"]["G"]
    h3 = {n: {"p_search_beats_edge": syn[n]["p_search_beats_edge"], "p_cell_is_argmax": syn[n]["p_cell_is_argmax"]} for n in ("+4/-3", "+-2%")}
    out["H3"] = {"by_rule": h3, "pass": bool(all(v["p_search_beats_edge"] >= b["h3"]["search_beats_edge_min"] and v["p_cell_is_argmax"] <= b["h3"]["argmax_share_max"] for v in h3.values()))}
    ps = {u: {f"{t}_{m}": s["universes"][u]["rc_spa"]["sma200"][m][k] for t, k in (("rc", "rc_p"), ("spa", "spa_p")) for m in ("G", "S")} for u in UNIVERSES}
    out["H4"] = {"p_min": min(v for d in ps.values() for v in d.values()), "p": ps, "pass": bool(all(v >= b["h4"]["p_min"] for d in ps.values() for v in d.values()))}
    wf = {u: {r: v["cagr"] for r, v in s["walk_forward"][u]["walk_forward"]["rules"].items()} for u in PAIR}
    fixed = {u: s["walk_forward"][u]["walk_forward"]["fixed"]["SMA200 0/0"]["cagr"] for u in PAIR}
    out["H5"] = {"reoptimised": wf, "fixed_sma200": fixed, "pass": bool(all(c < fixed[u] for u in PAIR for c in wf[u].values()))}
    pb = {u: {m: s["universes"][u]["pbo10"][m]["pbo"] for m in ("G", "S")} for u in PAIR}
    out["H6"] = {"pbo10": pb, "pass": bool(all(v >= b["h6"]["pbo_min"] for d in pb.values() for v in d.values()))}
    sp = {u: s["universes"][u]["eras"]["G"]["spearman_nb"] for u in ("U1", "U9")}
    out["H7"] = {"spearman": sp, "pass": bool(sp["U1"] < b["h7"]["universes"]["U1"]["spearman_below"] and sp["U9"] < b["h7"]["universes"]["U9"]["spearman_below"])}
    t = {k: s["universes"]["U1"]["anchors"][k]["TPY_full"] for k in ANCHORS}
    out["H8"] = {"switches_per_year": t, "pass": bool(all(t[k] <= b["h8"]["band_switches_max"] for k in ("SMA200 +-2%", "+4/-3")) and t["SMA200 0/0"] >= b["h8"]["sma200_switches_min"])}
    return out


# ---- the post's numbers and the parity ---------------------------------------------------------------

POST = {
    "plateau": {"SMA200 0/0": 0.175, "SMA200 +-2%": 0.181, "+4/-3": 0.180, "block_min": 0.149, "block_max": 0.189, "SPY": 0.102},
    "tpy": {"SMA200 0/0": 5.5, "SMA200 +-2%": 1.5},
    "table": {"author_tradingview": {"+4/-3": (0.421, -0.60), "SMA200": (0.358, -0.69), "TQQQ": (0.421, -0.82)},
              "author_reference": {"+4/-3": (0.331, -0.63), "SMA200": (0.282, -0.69), "TQQQ": (0.275, -0.95)},
              "before_2010": {"+4/-3": (0.168, -0.96), "SMA200": (0.152, -0.96), "TQQQ": (-0.032, -1.00)},
              "since_the_post": {"+4/-3": (0.080, -0.37), "SMA200": (0.286, -0.34), "TQQQ": (0.359, -0.37)},
              "whole": {"+4/-3": (0.257, -0.96), "SMA200": (0.232, -0.96), "TQQQ": (0.132, -1.00)}},
    "author_ranks": {"author_tradingview_delay1": 1, "author_tradingview_delay0": 3, "before_2010_delay1": 6, "since_the_post_delay1": 23},
    "rc_spa": {"U1": {"G": (0.997, 0.945), "S": (0.942, 0.096)}, "U3": {"G": (0.84, 0.37), "S": (0.95, 0.30)}, "U9": {"G": (0.98, 0.61), "S": (0.56, 0.54)}},
    "pbo": {"U1": (0.55, 0.56), "U5": (0.76, 0.34), "U2": (0.62, 0.55), "U6": (0.79, 0.52), "U3": (0.60, 0.84), "U7": (0.62, 0.78), "U4": (0.46, 0.81),
            "U8": (0.51, 0.80), "U9": (0.83, 0.46)},
    "kept": {"U1": 0.58, "U3": 0.48}, "spearman": {"U1": 0.26, "U9": -0.28},
    "wf": {"U1": {"fixed": (0.177, 0.191, 0.197), "reopt": (0.121, 0.146)}, "U3": {"fixed": 0.147, "reopt": (-0.001, 0.090)}},
    "bootstrap": {"+4/-3 U9": (0.81, 0.011, 0.021), "+4/-3 U1": (0.95, 0.005, 0.0035), "+-2% U1": (0.92, 0.006, 0.0050)},
    "sectors": {"SPY -> SSO": (0.147, 0.151, 0.150, 0.114), "QQQ -> QLD": (0.174, 0.174, 0.175, 0.162), "SMH -> USD (2x)": (0.160, 0.149, 0.186, 0.149),
                "SMH -> SOXL": (0.123, 0.104, 0.167, -0.023), "VGT -> TECL": (0.270, 0.273, 0.253, 0.270), "XLK -> TECL": (0.148, 0.132, 0.103, 0.034)},
    "behaviour": {"SPY": (0.189, 0.108, 3.4, 6.3, 0.097, 0.115), "QQQ": (0.233, 0.162, 2.7, 7.0, 0.127, 0.152), "XLK": (0.239, 0.171, 2.7, 6.0, 0.125, 0.137),
                  "VGT": (0.230, 0.158, 2.8, 6.2, 0.165, None), "SMH": (0.327, 0.320, 1.9, 8.1, 0.148, -0.023)},
    "region": {"size": 357},
}


def cell(cells: list, group: str, name: str, post, got, kind: str) -> None:
    tol = {"cagr": TOL["cagr"], "mdd": TOL["max_drawdown"], "tpy": TOL["switches_per_year"], "rank": TOL["rank"], "prob": TOL["probability"], "pbo": TOL["pbo"],
           "p": TOL["p_value"], "rho": TOL["spearman"], "frac": TOL["fraction"], "days": TOL["days"]}[kind]
    ok = None if got is None or post is None else bool(abs(got - post) <= tol + 1e-12)
    cells.append({"group": group, "name": name, "post": post, "rebuilt": got, "diff": None if ok is None else got - post, "tolerance": tol, "within": ok})


def parity(s: dict, par: dict) -> list:
    """Each number the post printed against the rebuilt one: the anchors and tables at the post's own end date (`par`), the statistics of the whole
    grid on the base data (one more month, 10 blocks, '<=')."""
    c: list = []
    a = par["u1_anchors"]
    for k in ANCHORS:
        cell(c, "plateau", f"U1 {k} CAGR", POST["plateau"][k], a[k]["cagr"], "cagr")
    cell(c, "plateau", "U1 block 0-5% x 0-4% min CAGR", POST["plateau"]["block_min"], par["u1_block"]["min"], "cagr")
    cell(c, "plateau", "U1 block 0-5% x 0-4% max CAGR", POST["plateau"]["block_max"], par["u1_block"]["max"], "cagr")
    for k, v in POST["tpy"].items():
        cell(c, "plateau", f"U1 {k} switches a year", v, a[k]["tpy"], "tpy")
    for per, d in POST["table"].items():
        for rule, (cg, dd) in d.items():
            key = {"+4/-3": "U9_delay1", "SMA200": "U9_sma200", "TQQQ": "buyhold_TQQQSIM"}[rule]
            got = par["reddit"]["periods"][per][key]
            cell(c, "period table", f"{per} {rule} CAGR", cg, got["cagr"], "cagr")
            cell(c, "period table", f"{per} {rule} max drawdown", dd, got["mdd"], "mdd")
    for k, v in POST["author_ranks"].items():
        cell(c, "author search", f"rank of +4/-3, {k}", v, par["reddit"]["author_grid"][k]["rank_4_3"], "rank")
    for u, d in POST["rc_spa"].items():
        for m, (rc, spa) in d.items():
            rr = s["universes"][u]["rc_spa"]["sma200"][m]
            cell(c, "reality check", f"{u} {m} RC p", rc, rr["rc_p"], "p")
            cell(c, "reality check", f"{u} {m} SPA p", spa, rr["spa_p"], "p")
    for u, (g, sh) in POST["pbo"].items():
        cell(c, "pbo", f"{u} G (10 blocks)", g, s["universes"][u]["pbo10"]["G"]["pbo"], "pbo")
        cell(c, "pbo", f"{u} S (10 blocks)", sh, s["universes"][u]["pbo10"]["S"]["pbo"], "pbo")
    for u, v in POST["kept"].items():
        cell(c, "pbo", f"{u} G kept out of sample", v, s["universes"][u]["pbo10"]["G"]["kept"], "prob")
    for u, v in POST["spearman"].items():
        cell(c, "eras", f"{u} Spearman of the G neighbourhood", v, s["universes"][u]["eras"]["G"]["spearman_nb"], "rho")
    wf = s["walk_forward"]["U1"]["walk_forward"]
    for k, v in zip(("SMA200 0/0", "SMA200 +-2%", "+4/-3"), POST["wf"]["U1"]["fixed"]):
        cell(c, "walk-forward", f"U1 fixed {k} CAGR", v, wf["fixed"][k]["cagr"], "cagr")
    cell(c, "walk-forward", "U1 lowest re-picking CAGR", POST["wf"]["U1"]["reopt"][0], min(r["cagr"] for r in wf["rules"].values()), "cagr")
    cell(c, "walk-forward", "U1 highest re-picking CAGR", POST["wf"]["U1"]["reopt"][1], max(r["cagr"] for r in wf["rules"].values()), "cagr")
    w3 = s["walk_forward"]["U3"]["walk_forward"]
    cell(c, "walk-forward", "U3 fixed SMA200 CAGR", POST["wf"]["U3"]["fixed"], w3["fixed"]["SMA200 0/0"]["cagr"], "cagr")
    cell(c, "walk-forward", "U3 lowest re-picking CAGR", POST["wf"]["U3"]["reopt"][0], min(r["cagr"] for r in w3["rules"].values()), "cagr")
    cell(c, "walk-forward", "U3 highest re-picking CAGR", POST["wf"]["U3"]["reopt"][1], max(r["cagr"] for r in w3["rules"].values()), "cagr")
    for k, (p_beat, p_arg, edge) in POST["bootstrap"].items():
        case, rule = ("U9", "+4/-3") if "U9" in k else ("U1", k.split(" ")[0])
        d = s["synthetic"][case]["G"][rule]
        cell(c, "bootstrap", f"{k} P(best of 289 beats the edge)", p_beat, d["p_search_beats_edge"], "prob")
        cell(c, "bootstrap", f"{k} P(it is the argmax)", p_arg, d["p_cell_is_argmax"], "prob")
        cell(c, "bootstrap", f"{k} real edge over the SMA200", edge, d["real_edge_vs_0_0"], "cagr")
    for pair, vals in POST["sectors"].items():
        for rule, v, got in zip(("SMA200 0/0", "SMA200 +-2%", "+4/-3"), vals[:3], [par["sectors"]["pairs"][pair][r]["cagr"] for r in ("SMA200 0/0", "SMA200 +-2%", "+4/-3")]):
            cell(c, "sectors", f"{pair} {rule} CAGR", v, got, "cagr")
        cell(c, "sectors", f"{pair} held CAGR", vals[3], par["sectors"]["pairs"][pair]["held"]["cagr"], "cagr")
    for idx, v in POST["behaviour"].items():
        b = par["sectors"]["behaviour"][idx]
        for name, post, got, kind in (("volatility", v[0], b["vol"], "frac"), ("3x volatility drag", v[1], b["vol_drag_3x"], "frac"), ("4% band in days", v[2], b["band4_days"], "days"),
                                      ("SMA200 crossings a year", v[3], b["crossings_per_year"], "tpy"), ("index CAGR", v[4], b["cagr_index"], "cagr"),
                                      ("3x fund held CAGR", v[5], b.get("cagr_held"), "cagr")):
            cell(c, "behaviour", f"{idx} {name}", post, got, kind)
    cell(c, "region", "cells in the robust region", POST["region"]["size"], s["region"]["size"], "rank")
    return c


# ---- the run ----------------------------------------------------------------------------------------

def plateau_block(cells: pd.DataFrame) -> dict:
    """H1: the SMA200 entry x exit plane of U1 (k = 1, daily): the CAGR of the 0-5% x 0-4% block, of the three anchors, the best cell."""
    m = (cells.kind == "sma") & (cells.n == 200) & (cells.k == 1) & (cells.check == "Daily")
    plane = cells[m]
    block = plane[(plane.enter <= 0.05 + 1e-9) & (plane.exit <= 0.04 + 1e-9)]
    best = plane.loc[plane.CAGR_full.idxmax()]
    return {"min": float(block.CAGR_full.min()), "max": float(block.CAGR_full.max()), "cells": int(len(block)), "plane_cells": int(len(plane)),
            "anchors_cagr": {k: float(cells.loc[G.cell_index(*c), "CAGR_full"]) for k, c in ANCHORS.items()},
            "best_cell": {"label": O.label(best), "cagr": float(best.CAGR_full), "enter": float(best.enter), "exit": float(best.exit)},
            "plane": {f"{e:g}/{x:g}": float(v) for e, x, v in zip(plane.enter * 100, plane.exit * 100, plane.CAGR_full)}}


def parity_block(frame: pd.DataFrame, t0: float) -> dict:
    """The post's own tables re-run to its end date (2026-10-26) by the same engine."""
    s = setup_of(frame, "U1", PARITY_END)
    a = {}
    for k, cell_ in ANCHORS.items():
        pos, r = G.cell_run(s, *cell_)
        a[k] = stats_of(s, pos, r)
    _, r = G.plane_run(s, G.BANDS, G.BANDS)
    years = (s.window[-1] - s.window[0]).days / 365.25
    cagr = np.expm1(np.log1p(r).sum(axis=0) / years).reshape(len(G.BANDS), len(G.BANDS))
    block = cagr[:int(round(0.05 / 0.005)) + 1, :int(round(0.04 / 0.005)) + 1]
    out = {"end": PARITY_END, "u1_anchors": a, "u1_block": {"min": float(block.min()), "max": float(block.max())},
           "reddit": reddit_block(frame, PARITY_END, t0), "sectors": sector_block(frame, PARITY_END, t0)}
    return out


# ---- the run ----------------------------------------------------------------------------------------

def memo(key: str, fn, fresh: bool):
    """A block's result as JSON in cache/ (untracked): a crash late in the run costs only the blocks after it. `--fresh` recomputes."""
    path = CACHE / f"memo_{key}.json"
    if not fresh and path.exists():
        return json.loads(path.read_text())
    v = _plain(fn())
    CACHE.mkdir(exist_ok=True)
    path.write_text(json.dumps(v, allow_nan=False))
    return v


def plateau_block(cells: pd.DataFrame) -> dict:
    """H1: the SMA200 entry x exit plane of U1 (k = 1, daily): the CAGR of the 0-5% x 0-4% block, the three anchors, the best cell."""
    plane = cells[(cells.kind == "sma") & (cells.n == 200) & (cells.k == 1) & (cells.check == "Daily")]
    block = plane[(plane.enter <= 0.05 + 1e-9) & (plane.exit <= 0.04 + 1e-9)]
    best = plane.loc[plane.CAGR_full.idxmax()]
    return {"min": float(block.CAGR_full.min()), "max": float(block.CAGR_full.max()), "cells": int(len(block)), "plane_cells": int(len(plane)),
            "anchors_cagr": {k: float(cells.loc[G.cell_index(*c), "CAGR_full"]) for k, c in ANCHORS.items()},
            "best_cell": {"label": O.label(best), "cagr": float(best.CAGR_full)},
            "plane": {f"{e * 100:g}/{x * 100:g}": float(v) for e, x, v in zip(plane.enter, plane.exit, plane.CAGR_full)}}


def parity_block(frame: pd.DataFrame, t0: float) -> dict:
    """The post's own tables re-run to its end date (2026-10-26) by the same engine."""
    s = setup_of(frame, "U1", PARITY_END)
    anchors = {k: stats_of(s, *G.cell_run(s, *c)) for k, c in ANCHORS.items()}
    _, r = G.plane_run(s, G.BANDS, G.BANDS)
    years = (s.window[-1] - s.window[0]).days / 365.25
    cagr = np.expm1(np.log1p(r).sum(axis=0) / years).reshape(len(G.BANDS), len(G.BANDS))
    block = cagr[: int(round(0.05 / 0.005)) + 1, : int(round(0.04 / 0.005)) + 1]
    return {"end": PARITY_END, "u1_anchors": anchors, "u1_block": {"min": float(block.min()), "max": float(block.max())},
            "reddit": reddit_block(frame, PARITY_END, t0), "sectors": sector_block(frame, PARITY_END, t0)}


def run(fresh: bool = False) -> tuple[dict, pd.DataFrame]:
    t0 = time.time()
    frame = prices()
    cells, setups, sc, uni = {}, {}, {}, {}
    for u in UNIVERSES:
        c, monthly, cash, months, setup = grid_of(frame, u, fresh)
        t0 = tick(f"{u} grid ({len(c)} cells)", t0)
        cells[u], setups[u], sc[u] = c, setup, O.scores(c)
        uni[u] = memo(f"universe_{u}", lambda: universe_block(u, c, monthly, cash, months, setup, frame, t0)[0], fresh)
        del monthly
    reg, R, _ = region_block(cells, sc, uni, frame, setups, t0)
    reg = _plain(reg)
    centre = reg.get("centre_cell")
    wf = memo("walk", lambda: walk_block(cells, frame, R, t0), fresh)
    syn = memo("synthetic", lambda: synthetic_block(frame, t0), fresh)
    red = memo("reddit", lambda: reddit_block(frame, END, t0), fresh)
    sec = memo("sectors", lambda: sector_block(frame, None, t0), fresh)
    sec["semis_map"] = memo("semis_map", lambda: {f"{e * 100:g}/{x * 100:g}": float(v) for (e, x), v in zip(SY.PLANE, SE.map_semis(frame).ravel())}, fresh)
    tax = memo("tax", lambda: tax_block(frame, centre), fresh)
    rob = memo("robustness", lambda: robustness_block(frame, setups, centre), fresh)
    gates = memo("gates", lambda: gates_block(setups, cells["U1"], uni["U1"]["pbo10"]["S"]["pbo"], centre), fresh)
    par = memo("parity_runs", lambda: parity_block(frame, t0), fresh)
    t0 = tick("blocks done", t0)
    ledger_rows = META["validation"]["dsr"]["ledger_rows"]
    summary = {"window": {"end": END, "parity_end": PARITY_END}, "data": {"sessions_u1": int(setups["U1"].T), "calendar": [str(frame.index[0].date()), str(frame.index[-1].date())]},
               "trials": {"registered": META["n_trials"], "grid": 10 * G.N_CELLS, "others": META["n_trials"] - 10 * G.N_CELLS,
                          "family_total": trials.family_n(META["family"], rows=ledger_rows), "program_total": trials.totals(rows=ledger_rows)["program"]},
               "power": p_pass(years=98, sharpe=META["power"]["expected_sharpe"], trials=META["n_trials"]),
               "plateau": plateau_block(cells["U1"]), "universes": uni, "region": reg, "walk_forward": wf, "synthetic": syn, "reddit": red, "sectors": sec,
               "tax": tax, "robustness": rob, "gates": gates, "parity_runs": {k: par[k] for k in ("end", "u1_anchors", "u1_block")}}
    summary = _plain(summary)
    summary["hypotheses"] = hypotheses(summary)
    summary["verdicts"] = {k: v["pass"] for k, v in summary["hypotheses"].items()}
    cs = parity(summary, par)
    summary["parity"] = {"n": len(cs), "within": sum(c["within"] is True for c in cs), "outside": sum(c["within"] is False for c in cs), "unmeasured": sum(c["within"] is None for c in cs), "cells": cs}
    return _plain(summary), frame


def verdicts(s: dict) -> dict:
    """The verdicts, recomputed from a summary (the test compares them with what the run stored)."""
    return {k: v["pass"] for k, v in hypotheses(s).items()}


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.ndarray):
        return _plain(o.tolist())
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, np.floating)):
        return o.item()
    if isinstance(o, (datetime.date, pd.Timestamp)):
        return o.isoformat()
    return o


# ---- tables -----------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def tb(rows: list, cols: list | None = None) -> str:
    return markdown_table(rows, cols or list(rows[0]))


def t_parity(s: dict) -> str:
    by: dict = {}
    for c in s["parity"]["cells"]:
        b = by.setdefault(c["group"], [0, 0])
        b[0] += c["within"] is True
        b[1] += 1
    rows = [{"group": k, "numbers": v[1], "within the tolerance": v[0], "outside": v[1] - v[0]} for k, v in by.items()]
    rows.append({"group": "all", "numbers": s["parity"]["n"], "within the tolerance": s["parity"]["within"], "outside": s["parity"]["outside"]})
    return tb(rows)


def t_parity_outside(s: dict) -> str:
    rows = [{"group": c["group"], "number": c["name"], "post": f"{c['post']:.4g}", "rebuilt": f"{c['rebuilt']:.4g}", "tolerance": f"{c['tolerance']:.3g}"}
            for c in s["parity"]["cells"] if c["within"] is False]
    return tb(rows, ["group", "number", "post", "rebuilt", "tolerance"]) if rows else "none"


def t_hypotheses(s: dict) -> str:
    h = s["hypotheses"]
    name = {"H1": "U1 plateau", "H2": "author's search ranks", "H3": "bootstrap, search beats the real edge", "H4": "Reality Check and SPA", "H5": "walk-forward below fixed SMA200",
            "H6": "PBO, 10 blocks", "H7": "Spearman of the eras", "H8": "switches a year"}
    rows = [{"bar": k, "what": name[k], "measured": _measured(k, h[k]), "pass": "yes" if h[k]["pass"] else "NO"} for k in h]
    return tb(rows)


def _measured(k: str, v: dict) -> str:
    if k == "H1":
        return f"block {pc(v['block_min'])} to {pc(v['block_max'])}; gaps to the SMA200 {pc(v['anchor_gaps']['SMA200 +-2%'], 2)} (+-2%), {pc(v['anchor_gaps']['+4/-3'], 2)} (+4/-3)"
    if k == "H2":
        return f"+4/-3 ranks {v['ranks']['main']} (2010-25), {v['ranks']['before']} (before 2010), {v['ranks']['since']} (since the post)"
    if k == "H3":
        return "; ".join(f"{n}: {pc(d['p_search_beats_edge'], 0)} / {pc(d['p_cell_is_argmax'], 1)}" for n, d in v["by_rule"].items())
    if k == "H4":
        return f"lowest p {v['p_min']:.3f} over 40 tests"
    if k == "H5":
        return "; ".join(f"{u}: best re-picking {pc(max(c.values()))} vs fixed {pc(v['fixed_sma200'][u])}" for u, c in v["reoptimised"].items())
    if k == "H6":
        return "; ".join(f"{u} G {d['G']:.2f}, S {d['S']:.2f}" for u, d in v["pbo10"].items())
    if k == "H7":
        return "; ".join(f"{u} {x:.2f}" for u, x in v["spearman"].items())
    return "; ".join(f"{n} {x:.1f}" for n, x in v["switches_per_year"].items())


def t_anchors(s: dict) -> str:
    rows = []
    for u, d in s["universes"].items():
        for k, a in d["anchors"].items():
            rows.append({"universe": f"{u}: {d['description']}", "rule": k, "CAGR": pc(a["CAGR_full"]), "max DD": pc(a["MDD_full"], 0), "Sharpe": f"{a['S_full']:.2f}",
                         "switches/yr": f"{a['TPY_full']:.1f}", "rank by G (of 76,296)": a["rank_G_full"], "neighbourhood percentile, G": f"{a['pct_nbG_full']:.2f}"})
    return tb(rows)


def t_plateau(s: dict) -> str:
    p = s["plateau"]
    bands = [0, 1, 2, 3, 4, 5, 6, 7, 8]
    rows = [{"entry \\ exit": f"{e}%", **{f"{x}%": pc(p["plane"][f"{e}/{x}"]) for x in bands}} for e in bands]
    return tb(rows)


def t_eras(s: dict) -> str:
    rows = []
    for u, d in s["universes"].items():
        g, sh = d["eras"]["G"], d["eras"]["S"]
        rows.append({"universe": u, "Spearman G": f"{g['spearman_nb']:.2f}", "Spearman S": f"{sh['spearman_nb']:.2f}", "top-quartile overlap G": pc(g["top_quartile_overlap"], 0),
                     "best of era 1 sits at the percentile (era 2)": f"{g['best_e1_pct_in_e2']:.2f}", "best of era 2 at (era 1)": f"{g['best_e2_pct_in_e1']:.2f}",
                     "isolated peaks (G)": g["peaks"]})
    return tb(rows)


def t_pbo(s: dict) -> str:
    rows = []
    for u, d in s["universes"].items():
        for m in ("G", "S"):
            p = d["pbo10"][m]
            rows.append({"universe": u, "statistic": m, "PBO, 10 blocks": f"{p['pbo']:.2f}", "winner kept out of sample": pc(p["kept"], 0), "16 blocks, 2,000-cell sample": f"{d['pbo16_sample'][m]['pbo']:.2f}"})
    return tb(rows)


def t_neff(s: dict) -> str:
    rows = [{"universe": u, "effective N (returns)": f"{d['n_eff']:.1f}", "effective N (timing against the SMA200)": f"{d['n_eff_timing']:.1f}",
             "best cell by S": d["best_S"]["cell"], "Sharpe": f"{d['best_S']['S']:.2f}", "DSR p, N 76,296": f"{d['best_S']['deflated']['N_U']['p_value']:.3f}",
             "DSR p, N 762,960": f"{d['best_S']['deflated']['N_total']['p_value']:.3f}", "DSR p, N effective": f"{d['best_S']['deflated']['N_eff']['p_value']:.3f}"} for u, d in s["universes"].items()]
    return tb(rows)


def t_rc(s: dict) -> str:
    rows = []
    for u, d in s["universes"].items():
        r = d["rc_spa"]["sma200"]
        i = d["rc_spa"]["index_1x"]
        rows.append({"universe": u, "G: RC p / SPA p (vs SMA200)": f"{r['G']['rc_p']:.3f} / {r['G']['spa_p']:.3f}", "S: RC p / SPA p (vs SMA200)": f"{r['S']['rc_p']:.3f} / {r['S']['spa_p']:.3f}",
                     "G vs the index": f"{i['G']['rc_p']:.3f} / {i['G']['spa_p']:.3f}", "S vs the index": f"{i['S']['rc_p']:.3f} / {i['S']['spa_p']:.3f}", "best cell by G": r["G"]["best"]})
    return tb(rows)


def t_region(s: dict) -> str:
    r = s["region"]
    rows = [{"universe": u, "CAGR": pc(m["CAGR_full"]), "max DD": pc(m["MDD_full"], 0), "Sharpe": f"{m['S_full']:.2f}", "switches/yr": f"{m['TPY_full']:.1f}",
             "CAGR, era 1 / era 2": f"{pc(m['CAGR_e1'])} / {pc(m['CAGR_e2'])}"} for u, m in r.get("centre_metrics", {}).items()]
    inside = [k for k, v in r["in_R"].items() if v]
    head = f"Region R ({r['rule']}): {r['size']} cells; centre {r.get('centre', 'none')}; rules inside R: {', '.join(inside) or 'none of the three'}.\n\n"
    return head + (tb(rows) if rows else "")


def t_walk(s: dict) -> str:
    rows = []
    for u, d in s["walk_forward"].items():
        w = d["walk_forward"]
        for k, v in w["fixed"].items():
            rows.append({"universe": f"{u} (tests from {w['first_test_year']})", "rule": f"fixed {k}", "CAGR": pc(v["cagr"]), "max DD (monthly)": pc(v["mdd_monthly"], 0), "Sharpe": f"{v['sharpe']:.2f}"})
        for k, v in w["rules"].items():
            rows.append({"universe": f"{u} (tests from {w['first_test_year']})", "rule": f"re-pick every year: {k}", "CAGR": pc(v["cagr"]), "max DD (monthly)": pc(v["mdd_monthly"], 0),
                         "Sharpe": f"{v['sharpe']:.2f}", "years ahead of the SMA200": f"{v['years_won']} of {v['years']}", "distinct cells": v["distinct_cells"]})
    return tb(rows, ["universe", "rule", "CAGR", "max DD (monthly)", "Sharpe", "years ahead of the SMA200", "distinct cells"])


def t_stability(s: dict) -> str:
    rows = []
    for u, d in s["walk_forward"].items():
        for h, per in d["stability"].items():
            for k, v in per.items():
                rows.append({"universe": u, "window": h, "criterion": k, "windows": v["windows"], "distinct argmax cells": v["distinct_cells"], "months it jumps": pc(v["monthly_jumps"], 0),
                             "median lookback": int(v["lookback_median"]), "falls in R": pc(v["share_in_region"], 0)})
    return tb(rows)


def t_synthetic(s: dict) -> str:
    rows = []
    for case, d in s["synthetic"].items():
        for m in ("G", "S"):
            for rule in ("+4/-3", "+-2%"):
                if rule not in d[m]:
                    continue
                v = d[m][rule]
                rows.append({"case": case, "statistic": m, "rule": rule, "real edge over SMA200": pc(v["real_edge_vs_0_0"], 2), "P(best of the plane beats it)": pc(v["p_search_beats_edge"], 0),
                             "P(the rule is the argmax)": pc(v["p_cell_is_argmax"], 1), "median rank in the histories": int(v["sim_rank_median"]), "its rank in the real history": v["real_rank"]})
    return tb(rows)


def t_periods(s: dict) -> str:
    rows = []
    for per, d in s["reddit"]["periods"].items():
        rows.append({"period": f"{per} ({d['span'][0]} to {d['span'][1]})", "+4/-3, QQQ off": f"{pc(d['U9_delay1']['cagr'])} / {pc(d['U9_delay1']['mdd'], 0)}",
                     "+4/-3, T-bills off": f"{pc(d['U10_delay1']['cagr'])} / {pc(d['U10_delay1']['mdd'], 0)}", "plain SMA200, QQQ off": f"{pc(d['U9_sma200']['cagr'])} / {pc(d['U9_sma200']['mdd'], 0)}",
                     "same close (D+0)": pc(d["U9_delay0"]["cagr"]), "V-DCA exit": pc(d["VDCA_delay1"]["cagr"]), "TQQQ held": f"{pc(d['buyhold_TQQQSIM']['cagr'])} / {pc(d['buyhold_TQQQSIM']['mdd'], 0)}"})
    return tb(rows)


def t_author(s: dict) -> str:
    rows = [{"search": k, "winner": v["winner"], "rank of +4/-3": f"{v['rank_4_3']} of {v['of']}", "top five (final wealth)": ", ".join(f"{a}: {b:g}" for a, b in v["top5"].items())}
            for k, v in s["reddit"]["author_grid"].items()]
    return tb(rows)


def t_sectors(s: dict) -> str:
    rows = [{"pair": k, "span": " to ".join(v["span"]), "SMA200 0/0": pc(v["SMA200 0/0"]["cagr"]), "+-2%": pc(v["SMA200 +-2%"]["cagr"]), "+4/-3": pc(v["+4/-3"]["cagr"]),
             "3x held": pc(v["held"]["cagr"]), "rank of +4/-3 in the plane": f"{s['sectors']['ranks'][k]['rank_4_3']} of {s['sectors']['ranks'][k]['of']}"} for k, v in s["sectors"]["pairs"].items()]
    return tb(rows)


def t_behaviour(s: dict) -> str:
    rows = [{"index": k, "span": " to ".join(v["span"]), "volatility": pc(v["vol"]), "3x drag": pc(v["vol_drag_3x"]), "4% band in days": f"{v['band4_days']:.1f}",
             "SMA200 crossings/yr": f"{v['crossings_per_year']:.1f}", "variance ratio 12m": f"{v['variance_ratio_12m']:.2f}", "index CAGR": pc(v["cagr_index"]), "3x held CAGR": pc(v.get("cagr_held"))}
            for k, v in s["sectors"]["behaviour"].items()]
    return tb(rows)


def t_tax(s: dict) -> str:
    rows = [{"run": k, "CAGR before tax": pc(v["cagr_gross"]), "after 15% tax": pc(v["cagr_net"]), "tax drag (pp)": f"{v['drag'] * 100:.2f}", "max DD after tax": pc(v["mdd_net"], 0),
             "after liquidation": pc(v["liquidation_cagr"])} for k, v in s["tax"].items()]
    return tb(rows)


def t_robustness(s: dict) -> str:
    rows = []
    for k, d in s["robustness"].items():
        rows.append({"rule (U1)": k, "base": f"{pc(d['base']['cagr'])} / {pc(d['base']['mdd'], 0)}", "D+0": pc(d["delay0"]["cagr"]), "D+2": pc(d["delay2"]["cagr"]),
                     "costs 2x": pc(d["cost2x"]["cagr"]), "costs 3x": pc(d["cost3x"]["cagr"]), "real UPRO spliced": pc(d["spliced_upro"]["cagr"]),
                     "UPRO / IEF from 1962": pc(d["sim_upro_ief_1962"]["cagr"]), "real funds spliced, UPRO / IEF": pc(d["spliced_upro_ief_1962"]["cagr"])})
    return tb(rows)


def t_gates(s: dict) -> str:
    rows = [{"rule (U1)": k, **{g: "pass" if p else "fail" for g, p in v["passes"].items()}, "all required": "pass" if v["overall_pass"] else "fail"} for k, v in s["gates"].items()]
    return tb(rows)


TABLES = [t_hypotheses, t_parity, t_parity_outside, t_anchors, t_plateau, t_eras, t_pbo, t_neff, t_rc, t_region, t_walk, t_stability, t_synthetic, t_periods, t_author, t_sectors,
          t_behaviour, t_tax, t_robustness, t_gates]


# ---- figures ----------------------------------------------------------------------------------------

SUB = "Entry and exit bands on the 200-day average; costs 5 bps a side; before tax"


def _save(fig, name: str, every_tick: bool = False) -> None:
    """Writes the figure; `every_tick` prints every category on both axes (the 17-band maps, where Plotly would skip every other label)."""
    from oq_tools.report import charts
    if every_tick:
        h = fig.data[0]
        fig.update_xaxes(tickmode="array", tickvals=list(h.x), ticktext=list(h.x)).update_yaxes(tickmode="array", tickvals=list(h.y), ticktext=list(h.y))
    charts.save(fig, ASSETS / name)


def _grid(values: dict, marks: dict | None = None, fmt=lambda v: f"{v * 100:.1f}") -> tuple[pd.DataFrame, pd.DataFrame]:
    """A 17 x 17 entry (rows) by exit (columns) table from {"e/x": value} (percent keys), with the cell text."""
    bands = [f"{b * 100:g}" for b in G.BANDS]
    df = pd.DataFrame([[values[f"{e}/{x}"] for x in bands] for e in bands], index=[f"{e}%" for e in bands], columns=[f"{x}%" for x in bands])
    txt = df.map(fmt)
    for key, sym in (marks or {}).items():
        e, x = key.split("/")
        txt.loc[f"{e}%", f"{x}%"] = f"{sym}{txt.loc[f'{e}%', f'{x}%']}"
    return df, txt


def figures(s: dict, frame: pd.DataFrame) -> None:
    from oq_tools.report import charts

    ASSETS.mkdir(exist_ok=True)
    cells = pd.read_pickle(cache_path("cells", "U1"))
    for fig, u, extra_cols in (("fig01-growth-u1.png", "U1", {"SPY": "SPYSIM"}), ("fig02-growth-u9.png", "U9", {"QQQ held": "QQQSIM", "TQQQ held": "TQQQSIM"})):
        st = setup_of(frame, u)
        d = {k: curve(st, G.cell_run(st, *c)[1]) / 10_000 for k, c in ANCHORS.items()}
        for name, col in extra_cols.items():
            x = frame[col].loc[st.window]
            d[name] = x / x.iloc[0]
        title = "Growth of 1: SPY -> UPRO / T-bills, from 1928" if u == "U1" else "Growth of 1: SPY -> TQQQ / QQQ, from 1987"
        _save(charts.line(pd.DataFrame(d), title=title, log=True, benchmark=list(extra_cols)[0] if u == "U1" else "TQQQ held", dashes=True, y_title="growth of 1 (log)", x_title="date", subtitle=SUB), fig)

    df, txt = _grid(s["plateau"]["plane"], {"0/0": "● ", "2/2": "▲ ", "4/3": "◆ "})
    _save(charts.heatmap(df, title="CAGR of the SMA200 band plane, SPY -> UPRO / T-bills, 1928-2026",
                         text=txt, subtitle="Rows: entry band; columns: exit band; ● 0/0, ▲ ±2%, ◆ +4/-3; each cell is printed in %"), "fig03-heatmap-u1.png", every_tick=True)

    n = np.zeros((len(G.BANDS), len(G.BANDS)))
    for e, x, c in s["synthetic"]["U1"]["argmax_counts"]:
        n[int(round(e / 0.005)), int(round(x / 0.005))] = c
    share = pd.DataFrame(n / n.sum(), index=[f"{b * 100:g}%" for b in G.BANDS], columns=[f"{b * 100:g}%" for b in G.BANDS])
    _save(charts.heatmap(share, title="Where the best of the 289 cells lands in 1,000 histories without the rule's edge",
                         text=share.map(lambda v: f"{v * 100:.1f}" if v >= 0.0005 else ""), subtitle="Share of histories whose argmax of G is each cell (%); rows entry, columns exit"), "fig04-argmax-cloud.png", every_tick=True)

    lh = s["universes"]["U1"]["pbo10"]
    edges = np.array(lh["S"]["logit_hist"]["edges"])
    hist = pd.DataFrame({m: np.array(lh[m]["logit_hist"]["counts"]) / sum(lh[m]["logit_hist"]["counts"]) for m in ("G", "S")},
                        index=[f"{a:.1f}" for a in (edges[:-1] + edges[1:]) / 2][: len(lh["S"]["logit_hist"]["counts"])])
    _save(charts.bar(hist, title="CSCV logits of the in-sample winner, U1 (10 blocks, 76,296 cells)", value_format="{:.0%}", y_title="share of the 252 splits",
                     subtitle="A logit below zero means the in-sample winner ranks below the median out of sample; the bin edges differ between G and S, so the labels are G's"), "fig05-pbo-logits.png")

    sc = O.scores(cells)
    pa, pb = O.pct_rank(sc["nbG_e1"]), O.pct_rank(sc["nbG_e2"])
    h2d, _, _ = np.histogram2d(pa, pb, bins=10, range=[[0, 1], [0, 1]])
    lab = [f"{i * 10}-{i * 10 + 10}" for i in range(10)]
    dec = pd.DataFrame(h2d / h2d.sum(), index=lab, columns=lab)
    _save(charts.heatmap(dec, title="Neighbourhood score of each cell in 1928-1999 against 2000-2026, U1 (G)", text=dec.map(lambda v: f"{v * 100:.1f}"),
                         subtitle=f"Rows: percentile in era 1; columns: percentile in era 2; share of the 76,296 cells (%); Spearman {s['universes']['U1']['eras']['G']['spearman_nb']:.2f}"), "fig06-eras-percentiles.png")

    pr = s["sectors"]["pairs"]
    d = pd.DataFrame({"SMA200 0/0": [v["SMA200 0/0"]["cagr"] for v in pr.values()], "SMA200 ±2%": [v["SMA200 +-2%"]["cagr"] for v in pr.values()],
                      "+4/-3": [v["+4/-3"]["cagr"] for v in pr.values()], "3x held": [v["held"]["cagr"] for v in pr.values()]}, index=list(pr))
    _save(charts.bar(d, title="CAGR of the rule on each index -> leveraged fund pair", value_format="{:.1%}", y_title="CAGR", subtitle="Each pair over its own full period; exit into T-bills"), "fig07-sector-pairs.png")

    df, txt = _grid(s["sectors"]["semis_map"], {"0/0": "● ", "2/2": "▲ ", "4/3": "◆ "})
    _save(charts.heatmap(df, title="CAGR of the band plane, SMH -> SOXL", text=txt, subtitle="Rows: entry band; columns: exit band; ● 0/0, ▲ ±2%, ◆ +4/-3; each cell is printed in %"), "fig08-heatmap-semis.png", every_tick=True)


def render(summary: dict, frame: pd.DataFrame) -> None:
    RESULTS.mkdir(exist_ok=True)
    figures(summary, frame)
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")
    pd.DataFrame(summary["parity"]["cells"]).to_csv(RESULTS / "parity.csv", index=False)


def main() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    if "--render" in sys.argv:      # tables and figures from the stored summary and the cached grids, no recomputation
        render(json.loads((RESULTS / "summary.json").read_text()), prices())
        return
    summary, frame = run(fresh="--fresh" in sys.argv)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    render(summary, frame)
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
