"""Study composer/001: the Blend 4 (four public rule trees, 25% each) and its leveraged and unified forms, the optimization under a
protocol written before the run (242 configurations in 8 families), the path to the M4UX and its robustness (the 7 gates at the
honest n, costs 2x and 3x, one more session of delay, the same close, entry dates, the window after the trees' last edit, perturbed
windows and thresholds, ablated branches and synthetic markets that run the four trees again on every path).

`uv run python studies/composer/001-blend4-to-m4ux/src/run.py` writes results/ and assets/ and prints the verdicts; `--tables`
rebuilds results/tables.md from the written results with no run. Bars, windows, costs and the family come from meta.yaml, written
before the first run. The four trees live in a private provider of the market store: they are read by store id and only this
study's own statistics are written (meta.yaml `content_policy`). Nothing here writes to the database. The configurations and the
robustness battery run in worker processes (fork): run it inside `systemd-run --user --quiet --wait --collect --pipe
-p MemoryMax=10G -p MemorySwapMax=0` (`--workers`, default 6).
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.core import relative  # noqa: E402
from oq_tools.core import tickers as T  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.tactical import symphony as S  # noqa: E402
from oq_tools.tactical import symphony_robust as RB  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.sharpe import dsr, sharpe  # noqa: E402

warnings.filterwarnings("ignore")
META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
BARS, SEED = META["bars"], META["seed"]
REAL = ["QQQ", "SPY", "SHY", "BIL", "BND", "IEF", "TLT", "QLD", "TQQQ", "SSO", "PSQ", "ZROZ", "GLD", "TMF", "UUP", "TECL", "SOXL",
        "ROM", "USD", "QID", "SQQQ"]
SPLICE = {"SGOV": "SGOV?FB=BIL", "KMLM": "KMLM?FB=KMLMSIM"}
LONG = {"QQQ": "QQQSIM", "SPY": "SPYSIM", "QLD": "QLDSIM", "TQQQ": "TQQQSIM", "SSO": "SSOSIM", "PSQ": "QQQSIM?L=-1",
        "QID": "QQQSIM?L=-2", "SQQQ": "QQQSIM?L=-3", "SHY": "SHYSIM", "BIL": "CASHX", "SGOV": "CASHX", "IEF": "IEFSIM",
        "TLT": "TLTSIM", "BND": "BNDSIM", "ZROZ": "ZROZSIM", "TMF": "TMFSIM", "GLD": "GLDSIM", "KMLM": "KMLMSIM"}
LONG_FROM = pd.Timestamp("1986-12-11")      # the first session of every series the four trees read (BNDSIM)
G: dict = {}                                # state shared with the forked workers (set before the pool starts)
# the legacy study's numbers, for the parity table only (reports/02-blend4-optimization.md); real panel to 2026-11-27, after tax
LEGACY = {"M4": {"cagr_ir": .185, "sh_ir": .99, "dd_ir": None}, "M4X": {"cagr_ir": .321, "sh_ir": .997, "dd_ir": -.368,
          "long_sh_ir": .752, "long_dd_ir": -.622}, "M4U": {"cagr_ir": .322, "sh_ir": .998, "dd_ir": -.369, "long_sh_ir": .744,
          "long_dd_ir": -.638}, "M4U_ZROZ": {"cagr_ir": .342, "sh_ir": 1.042, "dd_ir": -.357, "long_sh_ir": .792, "long_dd_ir": -.63},
          "M4UX": {"cagr_ir": .340, "sh_ir": 1.048, "dd_ir": -.358, "long_sh_ir": .833, "long_dd_ir": -.60, "q_bear22": -.039},
          "NOHEDGE": {"cagr_ir": .334, "sh_ir": 1.034, "dd_ir": -.354, "long_sh_ir": .828, "long_dd_ir": -.608, "q_bear22": -.113},
          "CONST": {"cagr_ir": .257, "sh_ir": .746, "dd_ir": -.669, "long_sh_ir": .468, "long_dd_ir": -.99}}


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
    return x


# ---------------------------------------------------------------- the panels
def load() -> None:
    """The four trees (and the variant), the real panel and the long simulated panel, into `G`."""
    trees = {k: store.symphony_tree(i) for k, i in META["rules"].items()}
    need = sorted(set(REAL).union(*(S.Symphony(t).tickers() for t in trees.values())))
    Cr = S.prices(need)
    for name, tk in SPLICE.items():
        Cr[name] = T.series(tk)
    Cr = Cr.loc[:C.END]
    Or = S.opens(Cr)
    cash = T.series("CASHX").pct_change()
    real = C.make_panel(Cr, Or, cash, trees, C.START, C.END)
    missing = sorted(set().union(*(S.Symphony(t).tickers() for t in trees.values())) - set(LONG))
    if missing:
        raise KeyError(f"no long series for the trees' tickers {missing}: add them to LONG")
    Cl = pd.concat({k: T.series(v) for k, v in LONG.items()}, axis=1, sort=True).loc[LONG_FROM:C.END]
    long = C.make_panel(Cl, Cl.shift(1), cash, trees, C.LONG_START, C.END)
    corr = {}
    for t, sim in (("QQQ", "QQQSIM"), ("TQQQ", "TQQQSIM"), ("ZROZ", "ZROZSIM")):
        a, b = Cr[t].pct_change(), T.series(sim).pct_change().reindex(Cr.index)
        j = pd.concat([a, b], axis=1).loc[C.START:C.END].dropna()
        corr[t] = float(j.corr().iloc[0, 1])
    store.reset()                       # the workers never open the database
    G.update(trees=trees, real=real, long=long, cfgs=C.configs(), data={
        "real_first": Cr.index[0], "real_first_all_columns": Cr[REAL].dropna().index[0], "real_last": Cr.index[-1], "long_first": Cl.index[0], "long_last": Cl.index[-1],
        "real_columns": sorted(Cr.columns), "long_columns": sorted(Cl.columns), "sim_vs_real_daily_corr_2011_end": corr,
        "rules_first_ready_real_range": [str(min(real.ready.values()).date()), str(max(real.ready.values()).date())],
        "rules_first_ready_long_range": [str(min(long.ready.values()).date()), str(max(long.ready.values()).date())]})
    if max(real.ready.values()) >= C.START or max(long.ready.values()) >= C.LONG_START:
        raise ValueError("a tree is not ready at the start of a window: " + str({"real": real.ready, "long": long.ready}))
    G["cfgmap"] = {c.key: c for c in G["cfgs"]}


def pool(fn, items, workers: int):
    if workers <= 1:
        return [fn(x) for x in items]
    with mp.get_context("fork").Pool(workers) as p:
        return p.map(fn, items, chunksize=1)


# ---------------------------------------------------------------- the 242 configurations
def _eval(i: int):
    cfg = G["cfgs"][i]
    row, rets = C.evaluate(cfg, G["real"], G["long"])
    return row, rets


def evaluate_all(workers: int):
    out = pool(_eval, range(len(G["cfgs"])), workers)
    rows = sorted((o[0] for o in out), key=lambda r: r["key"])
    return rows, {o[0]["key"]: o[1] for o in out}


def benchmark(name: str) -> dict:
    """A one-ticker buy-and-hold through the same engine (after tax), real window and long window."""
    out = {}
    for tag, P, a in (("", G["real"], C.START), ("long_", G["long"], C.LONG_START)):
        W = pd.DataFrame({name: 1.0}, P.C.index)
        res = C.run(W, P, a, C.END)
        s = C.stats(res, P.rf)
        out |= {f"{tag}{k}": s[k] for k in ("cagr_ir", "sh_ir", "dd_ir")}
        if not tag:
            out |= C.crash_returns(res.net.equity)
    return out


# ---------------------------------------------------------------- the robustness battery
def _m4ux_sharpe(tree: dict) -> float:
    P = G["real"]
    sym = S.Symphony(tree)
    Wm = sym.weights(P.C[sorted(sym.tickers())]).reindex(P.C.index).fillna(0.0)
    return C.stats(C.run(C.m4ux_weights(Wm, P.C), P, C.START, C.END), P.rf)["sh_ir"]


def composite() -> dict:
    """The four trees at 25% each as one tree (the catalog's equal-weight root over them)."""
    return {"step": "root", "rebalance": "daily", "children": [G["trees"][k] for k in C.M4]}


def perturbation(workers: int) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    b = META["robustness"]["perturbation"]
    comp = composite()
    smp = RB.variants(comp, mode="sample", n=b["sample"]["n"], window=b["sample"]["window"], threshold=b["sample"]["threshold"],
                      rsi_points=b["sample"]["rsi_points"], seed=b["sample"]["seed"])
    grd = RB.variants(comp, mode="grid", window=b["sample"]["window"], threshold=b["sample"]["threshold"],
                      rsi_points=b["sample"]["rsi_points"])
    trees = [comp] + [t for _, t in smp] + [t for _, t in grd]
    sh = pool(_m4ux_sharpe, trees, workers)
    orig = sh[0]
    ps = pd.DataFrame({"label": [l for l, _ in smp], "sharpe": sh[1:1 + len(smp)]})
    ps["delta"] = ps["sharpe"] - orig
    pg = pd.DataFrame({"label": [f"grid {i}" for i, _ in enumerate(grd)], "sharpe": sh[1 + len(smp):]})
    pg["delta"] = pg["sharpe"] - orig
    P = G["real"]
    ref = C.stats(C.run(C.mix(P.RW).pipe(C.m4ux_weights, P.C), P, C.START, C.END), P.rf)["sh_ir"]
    s = {"original_sharpe": orig, "m4ux_sharpe_from_the_four_trees": ref, "n": len(ps), "share_ge": float((ps["sharpe"] >= orig - 1e-12).mean()),
         "median_delta": float(ps["delta"].median()), "mean_delta": float(ps["delta"].mean()), "p10_delta": float(ps["delta"].quantile(.1)),
         "p90_delta": float(ps["delta"].quantile(.9)), "grid_n": len(pg), "grid_share_ge": float((pg["sharpe"] >= orig - 1e-12).mean()),
         "grid_median_delta": float(pg["delta"].median()), "grid_worst_delta": float(pg["delta"].min()),
         "grid_best_delta": float(pg["delta"].max())}
    return s, ps.assign(mode="sample"), pg.assign(mode="grid")


def ablation(workers: int) -> tuple[dict, pd.DataFrame]:
    abl = RB.ablations(composite(), replace="else")
    sh = pool(_m4ux_sharpe, [composite()] + [t for _, t in abl], workers)
    df = pd.DataFrame({"branch": [f"branch {i}" for i, _ in enumerate(abl)], "sharpe": sh[1:]})
    df["delta"] = df["sharpe"] - sh[0]
    dead = df["delta"].abs() < 1e-9
    return {"original_sharpe": sh[0], "branches": len(df), "dead": int(dead.sum()), "largest_abs_delta": float(df["delta"].abs().max()),
            "most_helpful_branch": df.loc[df["delta"].idxmin(), "branch"], "most_helpful_delta": float(df["delta"].min()),
            "share_that_helped": float((df["delta"] < -1e-9).mean())}, df


def _syn_job(args):
    i, Cp, Op, keys = args
    rf = Cp["BIL"].pct_change().fillna(0.0)
    P = C.make_panel(Cp, Op, rf, G["trees"], Cp.index[260], Cp.index[-1])
    start = Cp.index[260]
    out = {"path": i}
    for name, key in keys.items():
        cfg = G["cfgmap"][key]
        try:
            out[name] = C.stats(C.run(cfg.build(P), P, start, spec=cfg.sim), rf)["sh_ir"]
        except Exception:  # noqa: BLE001  a finalist needs a column the path does not have: recorded as missing
            out[name] = float("nan")
    W = pd.DataFrame({"QQQ": 1.0}, Cp.index)
    out["QQQ"] = C.stats(C.run(W, P, start), rf)["sh_ir"]
    return out


def synthetic(finalists: list[str], workers: int) -> tuple[dict, pd.DataFrame]:
    b = META["robustness"]["synthetic"]
    P = G["real"]
    src = P.C.dropna()
    rng = np.random.default_rng(b["seed"])
    keys = {"M4": C.REF["u"], "M4X": C.REF["l"], "M4UX": C.M4UX_KEY, **{f"fin{i}": k for i, k in enumerate(finalists)}}
    jobs = []
    for i in range(b["paths"]):
        Cp, Op = RB.synthetic_prices(src, block=b["block"], rng=rng, length=b["length"], scheme=b["scheme"], opens=P.O.reindex(src.index)[src.columns])
        jobs.append((i, Cp, Op, keys))
    df = pd.DataFrame(pool(_syn_job, jobs, workers)).set_index("path")
    d = df["M4UX"] - df["M4X"]
    s = {"paths": len(df), "length": b["length"], "block": b["block"], "median_sharpe_m4ux": float(df["M4UX"].median()),
         "median_sharpe_m4x": float(df["M4X"].median()), "median_sharpe_m4": float(df["M4"].median()),
         "median_sharpe_qqq": float(df["QQQ"].median()), "p_m4ux_gt_m4x": float((d > 0).mean()), "median_delta_m4ux_m4x": float(d.median()),
         "p_m4ux_gt_qqq": float((df["M4UX"] > df["QQQ"]).mean()), "p_m4x_gt_m4": float((df["M4X"] > df["M4"]).mean()),
         "finalists": {k: {"p_gt_m4x": float((df[f"fin{i}"] > df["M4X"]).mean()), "median_delta": float((df[f"fin{i}"] - df["M4X"]).median())}
                       for i, k in enumerate(finalists)}}
    return s, df.rename(columns={f"fin{i}": k for i, k in enumerate(finalists)})


def scenario(W: pd.DataFrame, P: C.Panel, spec: dict, *, mult: float = 1.0, shift: bool = False, exec: str = "next_open",
             start=C.START, end=C.END) -> dict:
    W = W.shift(1).fillna(0.0) if shift else W
    s = C.stats(C.run(W, P, start, end, cost=C.COST * mult, exec=exec, spec=spec), P.rf)
    return {k: s[k] for k in ("cagr_ir", "sh_ir", "dd_ir", "turns")}


def robustness_table() -> pd.DataFrame:
    P, rows = G["real"], []
    names = {"M4": C.REF["u"], "M4X": C.REF["l"], "M4UX": C.M4UX_KEY}
    for name, key in names.items():
        cfg = G["cfgmap"][key]
        W = cfg.build(P)
        for label, kw in (("base", {}), ("cost x2", {"mult": 2.0}), ("cost x3", {"mult": 3.0}), ("one session late (D+1)", {"shift": True}),
                          ("same close", {"exec": "close"})):
            rows.append({"strategy": name, "case": label, **scenario(W, P, cfg.sim, **kw)})
        for y in range(2011, 2022):
            a = P.C.index[P.C.index >= pd.Timestamp(f"{y}-01-01")][0]
            rows.append({"strategy": name, "case": f"entry {y}", **scenario(W, P, cfg.sim, start=a)})
        rows.append({"strategy": name, "case": "after the last edit", **scenario(W, P, cfg.sim, start=pd.Timestamp(WIN_EDIT))})
    for y in range(2011, 2022):
        a = P.C.index[P.C.index >= pd.Timestamp(f"{y}-01-01")][0]
        rows.append({"strategy": "QQQ", "case": f"entry {y}", **scenario(pd.DataFrame({"QQQ": 1.0}, P.C.index), P, {}, start=a)})
    rows.append({"strategy": "QQQ", "case": "after the last edit", **scenario(pd.DataFrame({"QQQ": 1.0}, P.C.index), P, {}, start=pd.Timestamp(WIN_EDIT))})
    return pd.DataFrame(rows)


WIN_EDIT = META["windows"]["post_edit_start"]


def gates(key: str, rets: dict) -> dict:
    cfg, P = G["cfgmap"][key], G["real"]
    W = cfg.build(P)
    eq = C.run(W, P, C.START, C.END, spec=cfg.sim).net.equity

    def curve(mult: float = 1.0) -> pd.Series:
        return C.run(W, P, C.START, C.END, cost=C.COST * mult, spec=cfg.sim).net.equity

    mat = pd.DataFrame(rets).sort_index().to_numpy()
    out = run_gates(eq, config=META["validation"], rerun=curve, pbo_returns=mat, seed=SEED)
    return {"key": key, "passed_required": int(sum(out["passes"].get(g, False) for g in REQUIRED)), **out}


# ---------------------------------------------------------------- summary
def named(rows: list[dict]) -> dict:
    by = {r["key"]: r for r in rows}
    return {n: by[k] for n, k in C.NAMED.items()}


def finalists(cands: list[dict], n: int = 6) -> list[str]:
    ok = [c for c in cands if c["version"] == "l" and c["family"] != "F8" and c["verdict"] in ("accepted", "inconclusive", "risk choice")]
    return [c["key"] for c in sorted(ok, key=lambda c: -c["bs_p_accept"])[:n]]


def build_summary(rows, cands, rets, gate_m4ux, gate_m4x, rob, pert, abl, syn, bench, tell, workers) -> dict:
    fam = trials.family_n(META["family"], rows=META["validation"]["dsr"]["ledger_rows"])
    refs = named(rows)
    V = C.verdicts(rows, cands, gate_m4ux["passed_required"], pert, syn)
    counts = pd.Series([c["verdict"] for c in cands if c["version"] == "l" and c["family"] in ("F1", "F2", "F3", "F4", "F5", "F6", "F7")]).value_counts()
    best = {}
    ref_ret = {"u": rets[C.REF["u"]], "l": rets[C.REF["l"]]}
    for v in ("u", "l"):
        pool_ = [c for c in cands if c["version"] == v and c["family"] in ("F1", "F3", "F4", "F5", "F6", "F7") and c["key"] != C.REF[v]]
        top = max(pool_, key=lambda c: c["dsh"])
        d = rets[top["key"]] - ref_ret[v]
        best[v] = {"key": top["key"], "dsh": top["dsh"], "ddd": top["ddd"], "verdict": top["verdict"],
                   "dsr_p_at_n_study": dsr(d, META["n_trials"])["p_value"], "dsr_p_at_n_family": dsr(d, fam)["p_value"],
                   "p_undeflated_psr": dsr(d, 2)["dsr"]}
    g = gate_m4ux["gates"]["dsr"]
    n_rets = rets[C.M4UX_KEY]
    return plain({
        "slug": META["slug"], "n_trials": META["n_trials"], "family": META["family"], "seed": SEED, "bars": BARS,
        "family_n": {"family_snapshot": fam, "program_snapshot": trials.totals(rows=META["validation"]["dsr"]["ledger_rows"])["program"],
                     "this_study": META["n_trials"]},
        "windows": {k: [str(x) for x in v] if isinstance(v, tuple) else str(v) for k, v in
                    {"start": C.START, "end": C.END, "is_end": C.IS_END, "oos_start": C.OOS_START, "long_start": C.LONG_START,
                     "pre_end": C.PRE_END}.items()},
        "data": G["data"], "workers": workers,
        "counts": {"families": C.family_counts(G["cfgs"]), "judged_rows": len(rows), "candidates": len(cands),
                   "verdicts_l_F1_F7": counts.to_dict(),
                   "verdicts_all": pd.Series([c["verdict"] for c in cands]).value_counts().to_dict()},
        "references": refs, "benchmarks": bench, "verdicts": {h: v["pass"] for h, v in V.items()},
        "hypotheses": V, "best_gain": best,
        "gates": {"M4UX": gate_m4ux, "M4X": gate_m4x},
        "dsr": {"family": g["family"], "n_family": g["n_trials_family"], "n_program": g["n_trials_program"],
                "p_family": g["p_value_family"], "p_program": g["p_value_program"],
                "p_study_only_n242": dsr(n_rets, META["n_trials"])["p_value"], "sharpe_periodic": g["sr_periodic"]},
        "robustness": {"table": rob.to_dict("records")}, "perturbation": pert, "ablation": abl, "synthetic": syn, "telltale": tell,
        "walk_forward": {c["key"]: {k: c[k] for k in ("wf_dsh", "wf_ddd", "wf_picks")} for c in cands if "wf_dsh" in c},
        "legacy": LEGACY})


def parity(S_: dict) -> list[dict]:
    r, out = S_["references"], []
    for name, leg in LEGACY.items():
        for k, v in leg.items():
            if v is not None:
                out.append({"strategy": name, "metric": k, "legacy": v, "rebuilt": r[name].get(k)})
    return out


# ---------------------------------------------------------------- results files
def write_results(rows, cands, rets, summary, pg, ps, ab, syn_df, rob) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    cols = ["key", "family", "group", "param", "version", "parametric", "cagr", "cagr_ir", "sh", "sh_ir", "dd_ir", "turnover", "turns",
            "exposure", "is_sh_ir", "is_dd_ir", "oos_sh_ir", "oos_dd_ir", "long_cagr_ir", "long_sh_ir", "long_dd_ir", "pre_sh_ir",
            "pre_dd_ir", "dsh", "ddd", "ok", "oos_ok", "pre_ok", "bs_p_accept", "bs_p_sh", "bs_p_dd", "q_covid", "q_bear22", "q_tariffs25"]
    cols += [f"era_{t}_sh_ir" for t in C.ERAS]
    pd.DataFrame(rows).reindex(columns=cols).to_csv(RESULTS / "trials.csv", index=False, float_format="%.6f")
    pd.DataFrame(cands).drop(columns=["wf_picks"], errors="ignore").to_csv(RESULTS / "candidates.csv", index=False, float_format="%.6f")
    pts = [r for r in rows if r["family"] == "F2" and r["group"] in ("remap", "cash")]
    pd.DataFrame(pts)[["key", "version", "cagr_ir", "sh_ir", "dd_ir", "exposure"]].sort_values(["version", "cagr_ir"]).to_csv(
        RESULTS / "frontier.csv", index=False, float_format="%.6f")
    eras = [r for r in rows if "era_1988-99_sh_ir" in r and (r["family"] in ("F7", "F8") or r["key"] in (C.REF["l"], C.REF["u"]))]
    pd.DataFrame(eras)[["key", "long_sh_ir", "long_dd_ir", *[f"era_{t}_sh_ir" for t in C.ERAS]]].to_csv(RESULTS / "defense_eras.csv", index=False,
                                                                                                    float_format="%.6f")
    var = [r for r in rows if r["group"] in ("m4ux_variants", "m4ux_sma", "m4u_zroz") or r["key"] in (C.NAMED["M4X"], C.NAMED["M4U"])]
    pd.DataFrame(var).reindex(columns=["key", "cagr_ir", "sh_ir", "dd_ir", "turns", "exposure", "long_cagr_ir", "long_sh_ir", "long_dd_ir",
                                       "q_bear22", "bs_p_accept"]).to_csv(RESULTS / "m4ux_variants.csv", index=False, float_format="%.6f")
    rob.to_csv(RESULTS / "robustness.csv", index=False, float_format="%.6f")
    pd.concat([ps, pg]).to_csv(RESULTS / "perturbation.csv", index=False, float_format="%.6f")
    ab.to_csv(RESULTS / "ablation.csv", index=False, float_format="%.6f")
    syn_df.to_csv(RESULTS / "synthetic.csv", float_format="%.6f")
    pd.DataFrame(parity(summary)).to_csv(RESULTS / "parity.csv", index=False, float_format="%.6f")
    (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))


def _pct(x) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:.1f}%"


def _f(x, d=3) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def tables(s: dict) -> str:
    """The markdown tables of the report, from the summary and the written csv files."""
    out = []
    r = s["references"]
    out.append("## References (after tax, real panel; long panel on the right)\n")
    ref_rows = [{"strategy": n, "CAGR": _pct(x["cagr_ir"]), "Sharpe": _f(x["sh_ir"], 2), "Max DD": _pct(x["dd_ir"]), "Trades/yr": _f(x["turns"], 0),
                 "Exposure": _f(x["exposure"], 2), "Long Sharpe": _f(x.get("long_sh_ir"), 2), "Long DD": _pct(x.get("long_dd_ir"))}
                for n, x in r.items()]
    ref_rows += [{"strategy": f"{k} (buy and hold)", "CAGR": _pct(v["cagr_ir"]), "Sharpe": _f(v["sh_ir"], 2), "Max DD": _pct(v["dd_ir"]),
                  "Trades/yr": "—", "Exposure": "—", "Long Sharpe": _f(v.get("long_sh_ir"), 2), "Long DD": _pct(v.get("long_dd_ir"))}
                 for k, v in s["benchmarks"].items()]
    out.append(markdown_table(ref_rows, list(ref_rows[0])))
    c = pd.read_csv(RESULTS / "candidates.csv")
    out.append("\n## Candidates, version l (after tax; delta against the M4X)\n")
    cl = c[(c["version"] == "l") & (c["family"] != "F8")].copy()
    cl["label"] = cl["key"].str.replace("|", " ", regex=False)
    rows = [{"candidate": x.label, "CAGR": _pct(x.cagr_ir), "Sharpe": _f(x.sh_ir, 2), "Max DD": _pct(x.dd_ir), "dSharpe": f"{x.dsh:+.3f}",
             "dDD (pp)": f"{x.ddd * 100:+.1f}", "oos dSharpe": f"{x.oos_dsh:+.3f}", "pre-2011 dSharpe": "—" if pd.isna(getattr(x, "pre_dsh", np.nan)) else f"{x.pre_dsh:+.3f}",
             "Bootstrap": f"{x.bs_p_accept * 100:.0f}%", "Verdict": x.verdict} for x in cl.itertuples()]
    out.append(markdown_table(rows, list(rows[0])))
    out.append("\n## Candidates, version u (delta against the M4)\n")
    cu = c[c["version"] == "u"]
    rows = [{"candidate": x.key.replace("|", " "), "CAGR": _pct(x.cagr_ir), "Sharpe": _f(x.sh_ir, 2), "dSharpe": f"{x.dsh:+.3f}",
             "dDD (pp)": f"{x.ddd * 100:+.1f}", "Bootstrap": f"{x.bs_p_accept * 100:.0f}%", "Verdict": x.verdict} for x in cu.itertuples()]
    out.append(markdown_table(rows, list(rows[0])))
    f = pd.read_csv(RESULTS / "frontier.csv")
    out.append("\n## The leverage dial and the cash frontier (after tax)\n")
    rows = [{"point": x.key.replace("|", " "), "CAGR": _pct(x.cagr_ir), "Sharpe": _f(x.sh_ir, 3), "Max DD": _pct(x.dd_ir), "Exposure": _f(x.exposure, 2)}
            for x in f.itertuples()]
    out.append(markdown_table(rows, list(rows[0])))
    e = pd.read_csv(RESULTS / "defense_eras.csv")
    out.append("\n## Defense by era (Sharpe after tax, long panel)\n")
    ecols = [f"era_{t}_sh_ir" for t in C.ERAS]
    rows = [{"config": x["key"].replace("|", " "), **{t: _f(x[f"era_{t}_sh_ir"], 2) for t in C.ERAS}, "1988-end": _f(x["long_sh_ir"], 3), "DD": _pct(x["long_dd_ir"])}
            for _, x in e.iterrows() if not pd.isna(x[ecols[0]])]
    out.append(markdown_table(rows, list(rows[0])))
    v = pd.read_csv(RESULTS / "m4ux_variants.csv")
    out.append("\n## The M4UX and its variants (after tax)\n")
    rows = [{"variant": x.key.replace("|", " "), "CAGR": _pct(x.cagr_ir), "Sharpe": _f(x.sh_ir, 3), "Max DD": _pct(x.dd_ir), "Bear 21-22": _pct(x.q_bear22),
             "Long Sharpe": _f(x.long_sh_ir, 3), "Long DD": _pct(x.long_dd_ir), "Trades/yr": _f(x.turns, 0)} for x in v.itertuples()]
    out.append(markdown_table(rows, list(rows[0])))
    rb = pd.DataFrame(s["robustness"]["table"])
    out.append("\n## Costs, delay, same close, entry dates and the window after the last edit\n")
    rows = [{"strategy": x.strategy, "case": x.case, "CAGR": _pct(x.cagr_ir), "Sharpe": _f(x.sh_ir, 2), "Max DD": _pct(x.dd_ir)} for x in rb.itertuples()]
    out.append(markdown_table(rows, list(rows[0])))
    out.append("\n## Verdicts\n")
    rows = [{"hypothesis": h, "pass": "yes" if ok else "no"} for h, ok in s["verdicts"].items()]
    out.append(markdown_table(rows, list(rows[0])))
    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------- figures
def figures(rows, cands, summary, curves, syn_df, ps) -> None:
    ASSETS.mkdir(exist_ok=True)
    sv = lambda fig, name: charts.save(fig, ASSETS / name)  # noqa: E731
    eq = pd.DataFrame(curves)
    eq = eq / eq.iloc[0]
    sv(charts.line(eq, title="Equity after tax: M4, M4X, M4UX and QQQ", subtitle="Real panel, next open, 5 bps, 15% tax, log scale; start = 1",
                   log=True, benchmark="QQQ", dashes=True), "fig01-equity.png")
    dd = eq / eq.cummax() - 1
    sv(charts.line(dd, title="Drawdown from the peak", subtitle="The same curves, after tax", percent=True, benchmark="QQQ", dashes=True), "fig02-drawdown.png")
    c = pd.DataFrame(cands)
    c = c[(c["version"] == "l") & (c["family"] != "F8")].copy()
    c["who"] = np.where(c["verdict"] == "rejected", "rejected", np.where(c["verdict"] == "accepted", "accepted", "inconclusive or risk choice"))
    c["tag"] = np.where(c["verdict"] == "rejected", "", c["family"] + " " + c["param"])
    sv(charts.scatter(c.assign(ddd=c["ddd"] * 100), x="dsh", y="ddd", label="tag", color="who", x_title="delta Sharpe after tax, against the M4X",
                      y_title="delta max drawdown (points; positive = falls less)", title="Every candidate of the leveraged version",
                      subtitle="F1 to F7; the verdict of the registered protocol"), "fig03-candidates.png")
    f = pd.DataFrame([r for r in rows if r["family"] == "F2" and r["group"] in ("remap", "cash")])
    f["who"] = np.where(f["group"] == "remap", "leverage degree (lambda)", np.where(f["version"] == "l", "cash + M4X", "cash + M4"))
    f["tag"] = f["param"]
    sv(charts.scatter(f.assign(cagr_ir=f["cagr_ir"] * 100, dd_ir=f["dd_ir"] * 100), x="cagr_ir", y="dd_ir", label="tag", color="who",
                      x_title="CAGR after tax (%)", y_title="max drawdown (%)", title="The risk dial", subtitle="Using less leverage or holding cash moves along one frontier"),
                "fig04-frontier.png")
    e = pd.read_csv(RESULTS / "defense_eras.csv").set_index("key")
    keep = ["F2|remap|1.0|l", "F7|fixed|BIL|l", "F7|fixed|IEF|l", "F7|fixed|TLT|l", "F8|m4x_with_defense|ZROZ|l", "F8|m4x_with_defense|TMF|l", "F7|fixed|GLD|l"]
    d = e.loc[[k for k in keep if k in e.index], [f"era_{t}_sh_ir" for t in C.ERAS]]
    d.index = [k.split("|")[-2] if k.startswith("F8") or k.startswith("F7") else "M4X" for k in d.index]
    d.columns = list(C.ERAS)
    sv(charts.bar(d.T, title="Defense asset by era", subtitle="Sharpe after tax of the M4X with the defense changed; long simulated panel", y_title="Sharpe",
                  value_format="{:.2f}"), "fig05-defense-eras.png")
    v = pd.read_csv(RESULTS / "m4ux_variants.csv").set_index("key")
    v = v[v.index.str.startswith("F8|m4ux_variants") | v.index.isin([C.M4UX_KEY, C.NAMED["M4U_ZROZ"]])]
    v.index = [k.split("|")[-2] if "variants" in k else ("M4UX (TQQQ only)" if k == C.M4UX_KEY else "M4U (QLD + TQQQ)") for k in v.index]
    sv(charts.dot(v[["sh_ir", "long_sh_ir"]].rename(columns={"sh_ir": "real panel", "long_sh_ir": "long panel"}), title="The M4UX and its variants",
                  subtitle="Sharpe after tax", x_title="Sharpe"), "fig06-m4ux-variants.png")
    p = ps.sort_values("delta").reset_index(drop=True)
    sv(charts.line(pd.DataFrame({"delta Sharpe of the perturbed M4UX": p["delta"].to_numpy(), "no change": 0.0}, index=pd.RangeIndex(1, len(p) + 1)),
                   title="Perturbed windows and thresholds", subtitle="Sharpe after tax of each of 200 variants less the original's, sorted", x_title="variant (sorted)",
                   dashes=True), "fig07-perturbation.png")
    dl = (syn_df["M4UX"] - syn_df["M4X"]).sort_values().reset_index(drop=True)
    sv(charts.line(pd.DataFrame({"M4UX less M4X": dl.to_numpy(), "no change": 0.0}, index=pd.RangeIndex(1, len(dl) + 1)), title="Synthetic markets, rules run again",
                   subtitle="Sharpe after tax of the M4UX less the M4X's on each of 200 paths, sorted", x_title="path (sorted)", dashes=True), "fig08-synthetic.png")
    rel = relative.relative_equity(curves["M4UX"], curves["QQQ"])
    sv(charts.line(pd.DataFrame({"M4UX / QQQ": rel, "parity": 1.0}), title="The M4UX against QQQ, after tax", subtitle="Relative equity, both = 1 at the start",
                   dashes=True), "fig09-relative-qqq.png")


# ---------------------------------------------------------------- main
def verdict_lines(s: dict) -> str:
    return "\n".join(f"{h}: {'PASS' if ok else 'FAIL'}  {json.dumps(s['hypotheses'][h]['measured'], default=str)[:150]}" for h, ok in s["verdicts"].items())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--tables", action="store_true")
    a = ap.parse_args()
    if a.tables:
        (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))
        return
    t0 = time.time()

    def tick(msg: str) -> None:
        print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)

    load()
    tick("panels loaded")
    rows0, rets = evaluate_all(a.workers)
    tick(f"{len(rows0)} configurations evaluated")
    ix = C.boot_indices(len(rets[C.REF["l"]]))
    rows, cands = C.classify(rows0, rets, G["real"].rf, ix)
    tick("protocol applied")
    bench = {"QQQ": benchmark("QQQ"), "TQQQ": benchmark("TQQQ")}
    gm, gx = gates(C.M4UX_KEY, rets), gates(C.REF["l"], rets)
    tick("gates done")
    pert, ps, pg = perturbation(a.workers)
    tick("perturbation done")
    abl, ab = ablation(a.workers)
    tick("ablation done")
    fin = finalists(cands)
    syn, syn_df = synthetic(fin, a.workers)
    tick("synthetic markets done")
    rob = robustness_table()
    P = G["real"]
    curves = {}
    for n, k in (("M4", C.REF["u"]), ("M4X", C.REF["l"]), ("M4UX", C.M4UX_KEY)):
        cfg = G["cfgmap"][k]
        curves[n] = C.run(cfg.build(P), P, C.START, C.END, spec=cfg.sim).net.equity
    curves["QQQ"] = C.run(pd.DataFrame({"QQQ": 1.0}, P.C.index), P, C.START, C.END).net.equity
    tt = {}
    rel = relative.relative_equity(curves["M4UX"], curves["QQQ"])
    tt["summary"] = relative.relative_summary(rel)
    tt["telltale_5y"] = relative.telltale(relative.windows(curves["M4UX"], curves["QQQ"], 5), 5)
    summary = build_summary(rows, cands, rets, gm, gx, rob, pert, abl, syn, bench, tt, a.workers)
    summary["finalists"] = fin
    write_results(rows, cands, rets, summary, pg, ps, ab, syn_df, rob)
    figures(rows, cands, summary, curves, syn_df, ps)
    tick("written")
    print(verdict_lines(summary))


if __name__ == "__main__":
    main()
