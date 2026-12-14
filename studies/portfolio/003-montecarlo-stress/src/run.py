"""Study portfolio/003: Monte Carlo stress of P1, P2, P3 and the current portfolio against SPY, and of the allocators refitted inside every path.

`uv run python studies/portfolio/003-montecarlo-stress/src/run.py` writes results/ and assets/ and prints the verdicts; `--dry` times 10 paths of each job and
projects the total, writing nothing; `--tables` rebuilds results/tables.csv from the written summary. Bars, windows, costs and counts come from meta.yaml,
written before the first run. Nothing here writes to the database. Run it inside
`systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0`.

The engine is serial (`oq_tools.portfolio.stress`); the paths are shared out in ranges (`paths=range(a, b)`) to forked workers, which see the jobs through a
module global. Path i is the same whatever range it travels in, so the split changes nothing in the numbers.
"""

from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):    # one BLAS thread per worker: the workers are the parallelism
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import json  # noqa: E402
import multiprocessing  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import warnings  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_tools.core import relative  # noqa: E402
from oq_tools.core.backtest import load_prices  # noqa: E402
from oq_tools.portfolio.stress import path_metrics, simulate, stress  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.validation import power, trials  # noqa: E402
from oq_tools.validation.bootstrap import sharpe_diff  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402

warnings.filterwarnings("ignore")
META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED, COST = C.SEED, C.COST
WORKERS = 12
N = {"portfolios": 5000, "alloc": 1000, "boot": 200, "robust": 1000}
GATES = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
MAIN_NAMES = ["P1", "P2", "P3", "CUR", "SPY"]
JOBS: dict[str, dict] = {}

# The legacy's numbers, for the parity tables only (legacy REPORT.md and the post draft; 2010 window = main, 2000 = long). cagr/mdd/sharpe p5, p50, p95; the shares.
LEGACY_MC = {
    "main|21|P1": {"cagr_p50": .161, "mdd_p50": -.343, "sharpe_p50": .90, "p_mdd_below_30": .65, "p_mdd_below_40": .21, "p_beats_spy": .86},
    "main|21|P2": {"cagr_p50": .165, "mdd_p50": -.345, "sharpe_p50": .87, "p_mdd_below_30": .68, "p_mdd_below_40": .20, "p_beats_spy": .78},
    "main|21|P3": {"cagr_p50": .233, "mdd_p50": -.362, "sharpe_p50": 1.05, "p_mdd_below_30": .79, "p_mdd_below_40": .30, "p_beats_spy": .999},
    "main|21|P3_BTCN": {"cagr_p50": .196, "mdd_p50": -.372, "sharpe_p50": .92, "p_mdd_below_30": .84, "p_mdd_below_40": .37, "p_beats_spy": .96},
    "main|21|SPY": {"cagr_p50": .145, "mdd_p50": -.320, "sharpe_p50": .89, "p_mdd_below_30": .56, "p_mdd_below_40": .13},
    "long|21|P1": {"cagr_p50": .119, "mdd_p50": -.423, "sharpe_p50": .66, "p_mdd_below_30": .95, "p_mdd_below_40": .61, "p_beats_spy": .99},
    "long|21|P2": {"cagr_p50": .128, "mdd_p50": -.426, "sharpe_p50": .67, "p_mdd_below_30": .96, "p_mdd_below_40": .62, "p_beats_spy": .97},
    "long|21|SPY": {"cagr_p50": .083, "mdd_p50": -.442, "sharpe_p50": .52, "p_mdd_below_30": .96, "p_mdd_below_40": .67}}
LEGACY_ALLOC = {   # cagr p50, mdd p50, sharpe p50, P(MDD < -30%), P(CAGR > EW)
    "EW": (.163, -.340, .91, .65, None), "inverse_vol": (.163, -.339, .91, .64, .52), "hrp": (.164, -.337, .91, .64, .53), "min_variance": (.163, -.334, .91, .64, .54),
    "min_cvar": (.162, -.336, .89, .65, .46), "max_sharpe": (.161, -.358, .84, .76, .46), "boot_hrp": (.163, -.326, .92, .59, .58), "boot_max_sharpe": (.165, -.332, .92, .64, .52)}
POST_HISTORY = {"P1": (.161, -.366, .89), "P2": (.164, -.345, .86), "P3": (.233, -.359, 1.05), "SPY": (.144, -.337, .88)}    # the post draft's single-history table
TOLERANCE = {"cagr_p50": .015, "mdd_p50": .03, "sharpe_p50": .10, "p_mdd_below_30": .07, "p_mdd_below_40": .07, "p_beats_spy": .07, "p_beats_ew": .07}


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def plain(x):
    """JSON-safe copy: numpy scalars to python, NaN to null, dates to text."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set, frozenset)):
        return [plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return plain(x.tolist())
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else float(x)
    if isinstance(x, pd.Timestamp):
        return x.date().isoformat()
    return x


# ---------------------------------------------------------------- the data
def load() -> dict:
    """The legs, the two panels and the spread, from the store and the sibling studies' files."""
    px = load_prices(C.PX_TICKERS)
    m4ux = C.m4ux_curve()
    spread = C.rssx_spread()
    legs = C.build_legs(px, m4ux, spread)
    main, rf_main = C.panel(legs, C.MAIN_COLS)
    long, rf_long = C.panel(legs, C.LONG_COLS)
    return {"main": main, "rf_main": rf_main, "long": long, "rf_long": rf_long, "spread": spread,
            "legs_dates": {k: [str(v.dropna().index[0].date()), str(v.dropna().index[-1].date()), int(v.notna().sum())] for k, v in legs.items()}}


# ---------------------------------------------------------------- the jobs
def job(R: pd.DataFrame, targets: dict, n_paths: int, block: int, chunk: int, *, cost: float = COST, offset: int = 0) -> dict:
    return {"R": R, "targets": targets, "n_paths": n_paths, "block": block, "chunk": chunk, "cost": cost, "offset": offset}


def build_jobs(main: pd.DataFrame, long: pd.DataFrame) -> dict[str, dict]:
    fixed = lambda names, R: {n: C.weights(n, R.columns) for n in names}  # noqa: E731
    jobs = {}
    for block in META["bootstrap"]["blocks"].values():
        jobs[f"port|main|{block}"] = job(main, fixed(MAIN_NAMES + (["P3_BTCN"] if block == 21 else []), main), N["portfolios"], block, 500)
        jobs[f"port|long|{block}"] = job(long, fixed(["P1", "P2", "CUR", "SPY"], long), N["portfolios"], block, 500)
    for uni, cols in C.UNIVERSES.items():
        R, sets = main[cols], C.allocator_set(uni)
        ew = {"EW": C.equal_weight(R.columns)}
        jobs[f"alloc|{uni}|det"] = job(R, ew | sets["deterministic"], N["alloc"], 21, 40)
        if sets["bootstrap"]:
            jobs[f"alloc|{uni}|boot"] = job(R, ew | sets["bootstrap"], N["boot"], 21, 2)
    for mult in META["costs"]["stress"]:
        jobs[f"cost|{mult}"] = job(main, fixed(MAIN_NAMES, main), N["robust"], 21, 500, cost=COST * mult)
    jobs["d1"] = job(main, fixed(MAIN_NAMES, main), N["robust"], 21, 500, offset=1)
    return jobs


def _work(task: tuple[str, int, int]) -> tuple[str, pd.DataFrame]:
    key, a, b = task
    j = JOBS[key]
    return key, stress(j["R"], j["targets"], n_paths=j["n_paths"], block_mean=j["block"], cost=j["cost"], offset=j["offset"], seed=SEED, paths=range(a, b))


def run_jobs(jobs: dict[str, dict], t0: float) -> dict[str, pd.DataFrame]:
    """Every job's stress table, the path ranges handed to forked workers (the jobs are module state, copied by the fork)."""
    JOBS.clear()
    JOBS.update(jobs)
    tasks = [(k, a, min(a + j["chunk"], j["n_paths"])) for k, j in jobs.items() for a in range(0, j["n_paths"], j["chunk"])]
    parts: dict[str, list] = {k: [] for k in jobs}
    left = {k: sum(1 for t in tasks if t[0] == k) for k in jobs}
    with ProcessPoolExecutor(WORKERS, mp_context=multiprocessing.get_context("fork")) as pool:
        for key, df in pool.map(_work, tasks):
            parts[key].append(df)
            left[key] -= 1
            if left[key] == 0:
                tick(f"job {key}: {jobs[key]['n_paths']} paths", t0)
    return {k: pd.concat(v, ignore_index=True).sort_values("path", kind="stable", ignore_index=True) for k, v in parts.items()}


def dry(jobs: dict[str, dict]) -> None:
    """Time guard: a few paths of each job in this process, projected to the real number of paths and spread over the workers."""
    total = 0.0
    for key, j in jobs.items():
        n = 2 if key.endswith("boot") else 10
        t = time.perf_counter()
        stress(j["R"], j["targets"], n_paths=j["n_paths"], block_mean=j["block"], cost=j["cost"], offset=j["offset"], seed=SEED, paths=range(n))
        s = (time.perf_counter() - t) / n * j["n_paths"]
        total += s
        print(f"{key:14s} {len(j['targets'])} configs x {j['n_paths']:5d} paths  ~{s / 60:6.1f} CPU-min")
    print(f"projected total ~{total / 60:.1f} CPU-min, ~{total / 60 / WORKERS:.1f} min on {WORKERS} workers")


# ---------------------------------------------------------------- the summaries
def summaries(frames: dict[str, pd.DataFrame]) -> tuple[dict, dict, dict, dict]:
    """(mc, alloc, mc_costs, mc_d1): the Monte Carlo of the portfolios by '<window>|<block>', of the allocators by universe, of the 2x/3x costs and of D+1."""
    refs = {"spy": "SPY", "p2": "P2"}
    mc = {f"{w}|{b}": C.summarize(frames[f"port|{w}|{b}"], refs) for w in ("main", "long") for b in META["bootstrap"]["blocks"].values()}
    alloc = {}
    for uni in C.UNIVERSES:
        rows = C.summarize(frames[f"alloc|{uni}|det"], {"ew": "EW"})
        if f"alloc|{uni}|boot" in frames:
            boot = C.summarize(frames[f"alloc|{uni}|boot"], {"ew": "EW"})
            rows["EW_200"] = boot.pop("EW")
            rows |= boot
        alloc[uni] = rows
    first = frames["port|main|21"]
    base = first[(first["path"] < N["robust"]) & first["config"].isin(MAIN_NAMES)]      # the base cost over the same 1,000 paths the 2x, 3x and D+1 runs use
    mc_costs = {"x1": C.summarize(base, refs)} | {f"x{m}": C.summarize(frames[f"cost|{m}"], refs) for m in META["costs"]["stress"]}
    return mc, alloc, mc_costs, {"d1": C.summarize(frames["d1"], refs), "base": mc_costs["x1"]}


# ---------------------------------------------------------------- the single history
def history(R: pd.DataFrame, rf: pd.Series, target, *, cost: float = COST, offset: int = 0) -> tuple[dict, pd.Series]:
    """One walk over the real sessions: (CAGR, drawdown, gross Sharpe, excess Sharpe, final value), and the equity curve with its base day."""
    nav, tgt = simulate(R, target, cost=cost, offset=offset)
    eq = pd.concat([pd.Series([1.0], index=[R.index[0] - pd.Timedelta(days=1)]), nav])
    return {**path_metrics(nav), "sharpe_excess": C.excess_sharpe(eq, rf), "final": float(nav.iloc[-1])}, eq


def single_history(d: dict) -> tuple[dict, dict, dict]:
    """(rows, curves, targets): the history of every configuration on the main window, the curves they leave and what each runs."""
    R, rf = d["main"], d["rf_main"]
    targets = {n: C.weights(n, R.columns) for n in ("P1", "P2", "P3", "P3_BTCN", "CUR", "SPY")}
    for uni, cols in C.UNIVERSES.items():
        sets = C.allocator_set(uni)
        for name, a in (sets["deterministic"] | sets["bootstrap"]).items():
            targets[f"{uni}|{name}"] = (cols, a)
    rows, curves = {}, {}
    for name, t in targets.items():
        panel, tgt = (R[t[0]], t[1]) if isinstance(t, tuple) else (R, t)
        rows[name], curves[name] = history(panel, rf, tgt)
    return rows, curves, targets


def history_variants(d: dict, targets: dict) -> dict:
    """D+1, costs 2x/3x and the four entry dates, each for the five main names."""
    R, rf = d["main"], d["rf_main"]
    out = {"d1": {n: history(R, rf, targets[n], offset=1)[0] for n in MAIN_NAMES}}
    out["costs"] = {f"x{m}": {n: history(R, rf, targets[n], cost=COST * m)[0] for n in MAIN_NAMES} for m in META["costs"]["stress"]}
    out["entry"] = {}
    for date in META["windows"]["entry_dates"]["history"]:
        sub, rf_sub = R.loc[str(date):], rf.loc[str(date):]
        out["entry"][str(date)] = {n: history(sub, rf_sub, targets[n])[0] for n in MAIN_NAMES}
    return out


def gates_block(d: dict, rows: dict, curves: dict, targets: dict) -> tuple[dict, dict]:
    """(gates, hist): the seven gates on each portfolio's history curve, the PBO matrix being the 17 configurations' daily returns, and the paired Sharpe test and the
    relative lens against SPY."""
    R, rf = d["main"], d["rf_main"]
    names = ["P1", "P2", "P3", "P3_BTCN", "CUR"] + [k for k in targets if "|" in k]
    matrix = np.column_stack([curves[n].pct_change().dropna().to_numpy() for n in names])
    cfg = {k: v for k, v in META["validation"].items() if k in GATES}
    gates, diff, lens = {}, {}, {}
    spy = curves["SPY"]
    excess = lambda eq: eq.pct_change().dropna() - rf.reindex(eq.index[1:]).fillna(0.0)  # noqa: E731
    for name in ("P1", "P2", "P3", "CUR"):
        rerun = lambda m, n=name: history(R, rf, targets[n], cost=COST * m)[1]  # noqa: E731
        g = run_gates(curves[name], config=cfg, rerun=rerun, pbo_returns=matrix, seed=SEED)
        req = {k: bool(g["passes"].get(k, False)) for k in REQUIRED}
        gates[name] = {"passes": g["passes"], "required": req, "required_passed": int(sum(req.values())), "overall_pass": bool(g["overall_pass"]), "detail": g["gates"], "pbo_configs": len(names)}
    for name in ("P1", "P2", "P3", "P3_BTCN", "CUR"):
        diff[name] = sharpe_diff(excess(curves[name]), excess(spy), seed=SEED)
        ratio = relative.relative_equity(curves[name], spy)
        lens[name] = {"summary": relative.relative_summary(ratio, warmup=252),
                      **{f"telltale_{y}": relative.telltale(relative.windows(curves[name], spy, y), y) for y in (5, 10)}}
    hist = {"p_jkm": {n: diff[n]["p_jkm"] for n in diff}, "required_passed": {n: gates[n]["required_passed"] for n in gates}}
    return {"gates": gates, "sharpe_diff": diff, "relative": lens, "pbo_columns": names}, hist


# ---------------------------------------------------------------- the parity
def parity(mc: dict, alloc: dict, rows: dict) -> dict:
    cells = []
    for key, legacy in LEGACY_MC.items():
        window, block, cfg = key.split("|")
        new = mc[f"{window}|{block}"][cfg]
        for metric, old in legacy.items():
            cells.append({"table": "mc", "row": key, "metric": metric, "legacy": old, "rebuilt": new[metric], "diff": new[metric] - old, "tolerance": TOLERANCE[metric],
                          "within": abs(new[metric] - old) <= TOLERANCE[metric]})
    for cfg, vals in LEGACY_ALLOC.items():
        new = alloc["P1"][cfg]
        for metric, old in zip(("cagr_p50", "mdd_p50", "sharpe_p50", "p_mdd_below_30", "p_beats_ew"), vals):
            if old is None:
                continue
            cells.append({"table": "alloc", "row": cfg, "metric": metric, "legacy": old, "rebuilt": new[metric], "diff": new[metric] - old, "tolerance": TOLERANCE[metric],
                          "within": abs(new[metric] - old) <= TOLERANCE[metric]})
    post = []
    for name, (cagr, mdd, sh) in POST_HISTORY.items():
        r = rows[name]
        post.append({"portfolio": name, "post": {"cagr": cagr, "mdd": mdd, "sharpe": sh},
                     "rebuilt": {"cagr": r["cagr"], "mdd": r["mdd"], "sharpe_gross": r["sharpe"], "sharpe_excess": r["sharpe_excess"]}})
    return {"cells": cells, "within": int(sum(c["within"] for c in cells)), "total": len(cells), "post_history": post, "tolerance": TOLERANCE}


# ---------------------------------------------------------------- the figures
def figures(mc: dict, alloc: dict, curves: dict, rows: dict) -> list[str]:
    names = ["P1", "P2", "P3", "CUR", "SPY"]
    growth = pd.DataFrame({n: curves[n] * 10_000 for n in names}).iloc[1:]
    f1 = charts.line(growth, title="Growth of $10,000 in the one real history", subtitle=f"{growth.index[0]:%Y-%m-%d} to {growth.index[-1]:%Y-%m-%d}, monthly rebalance, 5 bps a side, before tax; log scale",
                     y_title="Portfolio value ($)", log=True, benchmark="SPY")
    out = [str(charts.save(f1, ASSETS / "fig01-history.png"))]

    def quantile_dot(key: str, order: list[str]) -> pd.DataFrame:
        return pd.DataFrame({q: [mc[key][c][f"cagr_p{q[1:]}"] for c in order] for q in ("p5", "p50", "p95")}, index=order)

    for fig_name, key, order, label in (("fig02-cagr-main", "main|21", ["P1", "P2", "P3", "P3_BTCN", "CUR", "SPY"], "2010-10 window"),
                                         ("fig03-cagr-long", "long|21", ["P1", "P2", "CUR", "SPY"], "2000-01 window")):
        d = quantile_dot(key, order)
        f = charts.dot(d, title=f"Annual return over the bootstrap paths, {label}", subtitle="5th, 50th and 95th percentile of the CAGR; mean block 21 sessions; 5,000 paths", x_title="CAGR")
        out.append(str(charts.save(f, ASSETS / f"{fig_name}.png")))
    tail = pd.DataFrame({"P(drawdown worse than -30%)": {c: r["p_mdd_below_30"] for c, r in mc["main|21"].items()},
                         "P(drawdown worse than -40%)": {c: r["p_mdd_below_40"] for c, r in mc["main|21"].items()}})
    f4 = charts.bar(tail, title="The drawdown tail, 2010-10 window", subtitle="Share of 5,000 paths whose maximum drawdown is worse than the line; block 21", orientation="h", value_format="{:.0%}")
    out.append(str(charts.save(f4, ASSETS / "fig04-drawdown-tail.png")))
    beats = pd.DataFrame({"2010-10, block 21": {c: r["p_beats_spy"] for c, r in mc["main|21"].items() if r["p_beats_spy"] is not None},
                          "2010-10, block 63": {c: r["p_beats_spy"] for c, r in mc["main|63"].items() if r["p_beats_spy"] is not None},
                          "2000-01, block 21": {c: r["p_beats_spy"] for c, r in mc["long|21"].items() if r["p_beats_spy"] is not None}})
    f5 = charts.bar(beats, title="How often each portfolio beats SPY on the same path", subtitle="Share of paths with a CAGR above SPY's; the same resampled days for both", orientation="h", value_format="{:.0%}")
    out.append(str(charts.save(f5, ASSETS / "fig05-beats-spy.png")))
    rr = pd.DataFrame({"mdd": {c: r["mdd_p50"] for c, r in mc["main|21"].items()}, "cagr": {c: r["cagr_p50"] for c, r in mc["main|21"].items()}})
    rr["label"] = rr.index
    rr["group"] = ["benchmark" if c == "SPY" else "portfolio" for c in rr.index]
    f6 = charts.scatter(rr.reset_index(drop=True), x="mdd", y="cagr", label="label", color="group", title="Median return against median drawdown, 2010-10 window",
                        subtitle="Medians over 5,000 paths, block 21", x_title="Median maximum drawdown", y_title="Median CAGR")
    out.append(str(charts.save(f6, ASSETS / "fig06-risk-return.png")))
    alloc_rows = {f"{u}|{c}": r for u, rs in alloc.items() for c, r in rs.items() if not c.startswith("EW")}
    gap = pd.DataFrame({"P(CAGR above equal weight)": {k: r["p_beats_ew"] for k, r in alloc_rows.items()}})
    f7 = charts.bar(gap, title="Allocators refitted inside each path against equal weight", subtitle="Share of paths with a CAGR above the equal-weight portfolio of the same assets; bars at 50% are a coin flip",
                    orientation="h", value_format="{:.0%}")
    out.append(str(charts.save(f7, ASSETS / "fig07-allocators.png")))
    wr = {}
    for cfg in ("inverse_vol", "hrp", "min_variance", "min_cvar", "max_sharpe", "boot_hrp", "boot_max_sharpe"):
        asset, _ = C.widest_range(alloc["P1"][cfg]["weights"])
        w = alloc["P1"][cfg]["weights"][asset]
        wr[f"{cfg} ({asset})"] = {"p5": w["p5"], "p50": w["p50"], "p95": w["p95"]}
    f8 = charts.dot(pd.DataFrame(wr).T, title="How far the allocators' weights swing, over P1's assets", subtitle="Mean target weight of the asset with the widest range, 5th, 50th and 95th percentile over the paths", x_title="Mean target weight")
    out.append(str(charts.save(f8, ASSETS / "fig08-weight-ranges.png")))
    return out


# ---------------------------------------------------------------- the run
def tables(s: dict) -> pd.DataFrame:
    rows = []
    for key, cfgs in s["mc"].items():
        for cfg, r in cfgs.items():
            rows.append({"table": "mc", "key": key, "config": cfg, **{k: v for k, v in r.items() if k != "weights"}})
    for uni, cfgs in s["alloc"].items():
        for cfg, r in cfgs.items():
            rows.append({"table": "alloc", "key": uni, "config": cfg, **{k: v for k, v in r.items() if k != "weights"}})
    for name, mcx in (("costs", s["mc_costs"]), ("d1", {"d1": s["mc_d1"]["d1"]})):
        for key, cfgs in mcx.items():
            for cfg, r in cfgs.items():
                rows.append({"table": name, "key": key, "config": cfg, **{k: v for k, v in r.items() if k != "weights"}})
    return pd.DataFrame(rows)


def run() -> dict:
    t0 = time.time()
    d = load()
    t = tick(f"data: main {d['main'].index[0].date()} to {d['main'].index[-1].date()} ({len(d['main'])}), long {d['long'].index[0].date()} ({len(d['long'])}); spread {d['spread']}", t0)
    jobs = build_jobs(d["main"], d["long"])
    frames = run_jobs(jobs, t0)
    t = tick("monte carlo", t0)
    mc, alloc, mc_costs, mc_d1 = summaries(frames)
    rows, curves, targets = single_history(d)
    variants = history_variants(d, targets)
    t = tick("single history", t0)
    robust, hist = gates_block(d, rows, curves, targets)
    t = tick("gates and lens", t0)
    ver = C.verdicts(mc, alloc, hist)
    fam = trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"])
    years = len(d["main"]) / 252
    summary = {
        "params": {"seed": SEED, "cost_bps": META["costs"]["base_bps"], "paths": N, "blocks": list(META["bootstrap"]["blocks"].values()), "rebalance": "ME", "lookback": 252,
                   "main_window": [str(d["main"].index[0].date()), str(d["main"].index[-1].date()), len(d["main"])],
                   "long_window": [str(d["long"].index[0].date()), str(d["long"].index[-1].date()), len(d["long"])],
                   "rssx_spread": d["spread"], "legs": d["legs_dates"], "workers": WORKERS, "boot": META["allocators"]["boot"], "seconds": round(time.time() - t0, 1)},
        "history": rows, "history_variants": variants, "mc": mc, "alloc": alloc, "mc_costs": mc_costs, "mc_d1": mc_d1, **robust,
        "n_trials": META["n_trials"], "n_trials_family": fam, "family": META["family"], "counted": len(C.counted()),
        "power": power.p_pass(years=years, sharpe=META["power"]["expected_sharpe"], trials=fam),
        "bars": META["bars"], "hypotheses": ver, "verdicts": {h: v["pass"] for h, v in ver.items()}}
    summary["parity"] = parity(mc, alloc, rows)
    summary = plain(summary)
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    tables(summary).to_csv(RESULTS / "tables.csv", index=False, float_format="%.6g")
    figs = figures(mc, alloc, curves, rows)
    tick(f"written, {len(figs)} figures", t0)
    print("\n".join(f"{h}: {'PASS' if ok else 'FAIL'}  {json.dumps(summary['hypotheses'][h]['measured'], default=str)[:200]}" for h, ok in summary["verdicts"].items()))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--tables", action="store_true")
    args = ap.parse_args()
    if args.dry:
        data = load()
        dry(build_jobs(data["main"], data["long"]))
    elif args.tables:
        s = json.loads((RESULTS / "summary.json").read_text())
        tables(s).to_csv(RESULTS / "tables.csv", index=False, float_format="%.6g")
    else:
        run()
