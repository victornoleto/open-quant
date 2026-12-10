"""Study composer/000: the public catalog of decision-tree strategies ("symphonies"), rebuilt with our own interpreter: the
reproduction of the official backtests, the decay of the Sharpe across each author's last edit, the effect of the execution
(the same close, the next open, one session late) and the robustness battery (the 7 gates at the honest n, costs 2x and 3x,
perturbed windows and thresholds, ablated branches, synthetic markets that re-run the rule).

`uv run python studies/composer/000-composer-2000-symphonies/src/run.py` writes results/ and assets/ and prints the
verdicts; `--tables` rebuilds results/tables.md from results/summary.json with no run. Bars, windows, costs and the family
come from meta.yaml, written before the first run. The catalog and its official backtests live in a private provider of the
market store: only our own statistics and the symphonies' store ids are written (meta.yaml `content_policy`). Nothing here
writes to the database. The universe runs in worker processes (fork): run it inside `systemd-run --user --quiet --wait
--collect --pipe -p MemoryMax=10G -p MemorySwapMax=0` (`--workers`, default 6).
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import signal
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.tactical import symphony as S  # noqa: E402
from oq_tools.tactical import symphony_robust as RB  # noqa: E402
from oq_tools.validation import trials  # noqa: E402
from oq_tools.validation.gates import DEFAULTS, REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.sharpe import sharpe  # noqa: E402

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
BARS, SEED, WIN = META["bars"], META["seed"], META["windows"]
CAP = 300                       # seconds per symphony (meta.universe.time_cap)
ROBUST_CAP = 3600               # seconds per symphony of the robustness battery (a guard, not a rule)
FIRST_CASE = "baeJiuASyGwMZGYRfQmn"
NODE_CAP = 2500                 # the post's tree-size cap; the study has none, this only reads the sensitivity to it (added after the first validation round)
POST_FIRST_START = pd.Timestamp("2016-01-04")    # the first day of the daily bars that only one provider holds
G: dict = {}                    # state shared with the forked workers (set before the pool starts)


class Timeout(Exception):
    pass


def _alarm(*_):
    raise Timeout()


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
    if isinstance(x, (pd.Timestamp,)):
        return x.date().isoformat()
    return x


# ---------------------------------------------------------------- the universe
def load_universe() -> None:
    """The catalog, the prices of every ticker of every tree, QQQ and the official backtests, into `G`."""
    cat = store.sql("select symphony_id, edited_at, node_count, tree::varchar as tree from symphony where tree is not null "
                    "order by symphony_id")
    n_listed = int(store.sql("select count(*) n from symphony")["n"].iloc[0])
    trees, tickers = {}, set()
    for r in cat.itertuples():
        try:
            tickers |= S.Symphony(json.loads(r.tree)).tickers()
        except Exception:  # noqa: BLE001  the worker records the error of the tree
            pass
        trees[r.symphony_id] = {"edit": pd.Timestamp(r.edited_at), "nodes": int(r.node_count), "tree": r.tree}
    cols, missing = {}, []
    for t in sorted(tickers | {"QQQ"}):
        try:
            cols[t] = S.prices([t])[t]
        except Exception:  # noqa: BLE001  a ticker the store does not hold: the symphonies that use it are recorded
            missing.append(t)
    closes = pd.concat(cols, axis=1, sort=True)
    opens = S.opens(closes)
    official_ids = store.sql("select distinct symphony_id from symphony_backtest order by 1")["symphony_id"].tolist()
    official = {i: (lambda eq, w: (w, eq))(*store.symphony_backtest(i)) for i in official_ids}
    store.reset()  # the workers never open the database
    G.update(cat=trees, n_listed=n_listed, closes=closes, opens=opens, q=closes["QQQ"], qo=opens["QQQ"], official=official,
             missing=set(missing), suspects=C.suspect(closes),
             floor=frozenset(t for t in closes if closes[t].first_valid_index() == POST_FIRST_START))


def _eval(sid: str):
    g = G
    rec = g["cat"][sid]
    out = {"symphony_id": sid, "node_count": rec["nodes"], "status": "ok"}
    ret = repro = None
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(CAP)
    try:
        tree = json.loads(rec["tree"])
        tickers = sorted(S.Symphony(tree).tickers())
        gone = [t for t in tickers if t in g["missing"]]
        if gone:
            out |= {"status": "missing_prices", "n_missing": len(gone)}
        else:
            cl, op = g["closes"][tickers], g["opens"][tickers]
            row, ret = C.evaluate(tree, cl, op, g["q"], g["qo"], rec["edit"], suspects=g["suspects"])
            out |= row | {"floor": bool(set(tickers) & g["floor"]) and pd.Timestamp(row["start"]) >= POST_FIRST_START}
            if sid in g["official"]:
                repro = C.reproduction(tree, cl, op, *g["official"][sid])
    except Timeout:
        out["status"] = "timeout"
    except NotImplementedError:
        out["status"] = "unsupported"
    except Exception as e:  # noqa: BLE001  every tree is a trial: the error is the record
        out["status"] = f"error:{type(e).__name__}"
    finally:
        signal.alarm(0)
    return out, ret, repro


def pool(fn, items, workers: int):
    with mp.get_context("fork").Pool(workers) as p:
        return list(p.imap(fn, items, chunksize=4))


def evaluate_universe(workers: int):
    ids = sorted(G["cat"])
    res = pool(_eval, ids, workers)
    rows = pd.DataFrame([r[0] for r in res])
    rets = {r[0]["symphony_id"]: r[1] for r in res if r[1] is not None}
    repro = pd.DataFrame([{"symphony_id": r[0]["symphony_id"], **r[2]} for r in res if r[2] is not None])
    return rows, rets, repro


# ---------------------------------------------------------------- robustness (tool 8) on the registered sample
def _metric_before(edit: pd.Timestamp):
    def metric(res):
        r = res.gross.equity.pct_change()
        return sharpe(r[r.index < edit].dropna())
    return metric


def _robust(args):
    sid, start = args
    g, rec = G, G["cat"][args[0]]
    tree = json.loads(rec["tree"])
    tickers = sorted(S.Symphony(tree).tickers())
    cl, op = g["closes"][tickers], g["opens"][tickers]
    metric, sim = _metric_before(rec["edit"]), {"execution": "next_open", "cost": C.COST}
    pr, ab, sy = META["robustness"]["perturbation"], META["robustness"]["ablation"], META["robustness"]["synthetic"]
    out = {"symphony_id": sid, "node_count": rec["nodes"]}
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(ROBUST_CAP)
    try:
        try:
            t = RB.perturbation_test(tree, cl, metric=metric, mode=pr["mode"], n=pr["n"], window=pr["window"], threshold=pr["threshold"],
                                     rsi_points=pr["rsi_points"], seed=pr["seed"], opens=op, start=start, **sim)
            v = t["metric"].iloc[1:]
            out |= {"sh_orig": float(t["metric"].iloc[0]), "variants": len(v), "pert_median": float(v.median()),
                    "fragility": float(t["metric"].iloc[0] - v.median()), "share_ge": float((v >= t["metric"].iloc[0]).mean())}
        except Exception as e:  # noqa: BLE001
            out["pert_error"] = type(e).__name__
        try:
            t = RB.ablation_test(tree, cl, replace=ab["replace"], metric=metric, opens=op, start=start, **sim)
            d = t["delta"].iloc[1:].abs()
            out |= {"branches": len(d), "dead_share": float((d < 1e-9).mean()), "max_abs_delta": float(d.max())}
        except Exception as e:  # noqa: BLE001
            out["abl_error"] = type(e).__name__
        try:
            both = sorted({*tickers, "QQQ"})
            allc, allo = g["closes"][both], g["opens"][both]
            t = RB.synthetic_test({"symphony": tree, "QQQ": C.qqq_tree()}, allc, paths=sy["paths"], block=sy["block"], seed=sy["seed"],
                                  scheme=sy["scheme"], opens=allo, **sim)
            out |= {"paths": len(t), "p_gt_qqq": float((t["symphony"] > t["QQQ"]).mean()),
                    "synth_median_diff": float((t["symphony"] - t["QQQ"]).median())}
        except Exception as e:  # noqa: BLE001
            out["synth_error"] = type(e).__name__
    except Timeout:
        out["timeout"] = True
    finally:
        signal.alarm(0)
    return out


# ---------------------------------------------------------------- aggregation
def share(mask) -> float:
    return float(np.mean(mask)) if len(mask) else float("nan")


def gates_of(sid: str, rows: pd.DataFrame, pbo_matrix: np.ndarray) -> dict:
    """The 7 gates on the whole next-open curve of one symphony; `rerun(m)` is the same symphony at cost x m."""
    rec, row = G["cat"][sid], rows.set_index("symphony_id").loc[sid]
    tree = json.loads(rec["tree"])
    tickers = sorted(S.Symphony(tree).tickers())
    cl, op = G["closes"][tickers], G["opens"][tickers]
    prep, start = C._prepare(tree, cl), pd.Timestamp(row["start"])

    def curve(mult: float = 1.0) -> pd.Series:
        return C._run(prep, cl, op, start=start, execution="next_open", cost=C.COST * mult).gross.equity

    cfg = {k: v for k, v in META["validation"].items() if k in DEFAULTS}
    out = run_gates(curve(), config=cfg, rerun=curve, pbo_returns=pbo_matrix, seed=SEED)
    return {"symphony_id": sid, "passed_required": int(sum(out["passes"].get(g, False) for g in REQUIRED)), **out}


def within_cohorts(pp: pd.DataFrame) -> dict:
    q = pd.PeriodIndex(pd.to_datetime(pp["edit"]), freq="Q")
    got = [(len(g), C.spearman(g["sh_before"], g["sh_after"])) for _, g in pp.groupby(q) if len(g) >= 20]
    n, rho = np.array([a for a, _ in got]), np.array([b for _, b in got])
    return {"cohorts": len(got), "weighted_rho": float(np.average(rho, weights=n)) if len(got) else float("nan"),
            "share_negative": share(rho < 0)}


def build_summary(rows: pd.DataFrame, rets: dict, repro: pd.DataFrame, rob: pd.DataFrame, gates: dict, case: dict, workers: int) -> dict:
    rows = rows.copy()
    rows["floor"] = rows["floor"].fillna(False).astype(bool)
    rows["in_sample"] = C.decay_sample(rows)
    rows["paired"] = rows["in_sample"] & C.paired(rows.fillna({"n_before": 0}))
    ds, pp = rows[rows["in_sample"]], rows[rows["paired"]]
    ok = rows[rows["status"] == "ok"]
    out = {"n_trials": int(META["n_trials"]), "family": META["family"], "seed": SEED, "bars": BARS}
    out["funnel"] = {"listed": G["n_listed"], "with_tree": len(rows), "by_status": rows["status"].value_counts().sort_index().to_dict(),
                     "ran": len(ok), "years_ge_5": int((ok["years"] >= 5).sum()), "with_if": int(((ok["years"] >= 5) & (ok["n_if"] >= 1)).sum()),
                     "decay_sample": len(ds), "paired": len(pp), "floor_2016": int(ok["floor"].sum()), "floor_tickers": len(G["floor"]),
                     "floor_2016_in_sample": int(ds["floor"].sum()), "median_nodes": float(rows["node_count"].median()),
                     "max_nodes": int(rows["node_count"].max()), "official": len(G["official"]), "workers": workers,
                     "suspect_dropped": int((ok["suspect"] > 0).sum()), "nodes_over_cap": int((rows["node_count"] > NODE_CAP).sum()),
                 "nodes_over_cap_in_sample": int((ds["node_count"] > NODE_CAP).sum())}
    # H1: reproduction (the gap to the official CAGR only in aggregate)
    n_off, r = len(G["official"]), repro
    gap = r["gap"].abs() if len(r) else pd.Series(dtype=float)
    out["h1"] = {"official": n_off, "reproduced": len(r), "share_equal": float((r["equal"] >= BARS["h1"]["equal_min"]).sum() / n_off),
                 "equal_median": float(r["equal"].median()), "equal_p10": float(r["equal"].quantile(0.10)),
                 "share_equal_99": float((r["equal"] >= 0.99).sum() / n_off), "gap_median_abs": float(gap.median()),
                 "gap_p25_abs": float(gap.quantile(0.25)), "gap_p75_abs": float(gap.quantile(0.75)),
                 "gap_median_signed": float(r["gap"].median()), "share_gap_le_1_5": float((gap <= BARS["h1"]["cagr_gap_median_max"]).sum() / n_off),
                 "sessions_median": float(r["sessions"].median())}
    # H2 and H3: the decay
    rho, lo, hi = C.spearman_ci(pp["sh_before"], pp["sh_after"], BARS["h2"]["resamples"], BARS["h2"]["seed"])
    rn = pp.dropna(subset=["sh_before_net", "sh_after_net"])
    ex = pp.assign(a=pp["sh_before"] - pp["q_sh_before"], b=pp["sh_after"] - pp["q_sh_after"])
    out["h2"] = {"n": len(pp), "rho": rho, "ci_lo": lo, "ci_hi": hi, "rho_net": C.spearman(rn["sh_before_net"], rn["sh_after_net"]),
                 "rho_excess": C.spearman(ex["a"], ex["b"]), "within": within_cohorts(pp),
                 "median_before": float(pp["sh_before"].median()), "median_after": float(pp["sh_after"].median()),
                 "median_qqq_before": float(pp["q_sh_before"].median()), "median_qqq_after": float(pp["q_sh_after"].median())}
    liq = pp.dropna(subset=["liq_before", "liq_after"])
    cap = pp[pp["node_count"] <= NODE_CAP]
    crho, clo, chi = C.spearman_ci(cap["sh_before"], cap["sh_after"], BARS["h2"]["resamples"], BARS["h2"]["seed"])
    out["cap2500"] = {"n": len(cap), "excluded": len(pp) - len(cap), "rho": crho, "ci_lo": clo, "ci_hi": chi,
                      "before": share(cap["sh_before"] > cap["q_sh_before"]), "after": share(cap["sh_after"] > cap["q_sh_after"]),
                      "best": gates["best_before_cap2500"]["symphony_id"], "passed_required": gates["best_before_cap2500"]["passed_required"],
                      "gates": gates["best_before_cap2500"]["passes"], "dsr_p": gates["best_before_cap2500"]["gates"]["dsr"]["p_value_family"]}
    out["h3"] = {"n_paired": len(pp), "before": share(pp["sh_before"] > pp["q_sh_before"]), "after": share(pp["sh_after"] > pp["q_sh_after"]),
                 "n_decay": len(ds), "after_decay_sample": share(ds["sh_after"] > ds["q_sh_after"]),
                 "liq_before": share(liq["liq_before"] > liq["q_liq_before"]), "liq_after": share(liq["liq_after"] > liq["q_liq_after"]),
                 "rel_after_median": float(ds["rel_after"].median()), "rel_after_ahead": share(ds["rel_after"] > 1)}
    dec, bk = C.deciles(pp), C.complexity_buckets(ds).astype({"n": int})
    lab = pd.qcut(pp["sh_before"].rank(method="first"), 10, labels=dec.index)
    out["h4"] = {"deciles": dec.reset_index().to_dict("records"),
                 "d10_median_below_d1": bool(dec.loc["D10", "sh_after"] < dec.loc["D1", "sh_after"]),
                 "d10_beats_below_d1": bool(dec.loc["D10", "beats_after"] < dec.loc["D1", "beats_after"]),
                 "beats_before": {k: float(v) for k, v in (pp["sh_before"] > pp["q_sh_before"]).groupby(lab, observed=True).mean().items()}}
    high = ds[ds["n_if"] > 60]
    low = ds[ds["n_if"] <= 5]
    out["h5"] = {"buckets": bk.reset_index(names="bucket").to_dict("records"), "low_beats": share(low["sh_after"] > low["q_sh_after"]),
                 "high_beats": share(high["sh_after"] > high["q_sh_after"]), "n_low": len(low), "n_high": len(high)}
    # H6: Reality Check and SPA
    R = pd.concat({i: rets[i] for i in ds["symphony_id"]}, axis=1)
    q = G["q"].pct_change()
    starts = ds.set_index("symphony_id")["start"].pipe(pd.to_datetime)
    edits = ds.set_index("symphony_id")["edit"].pipe(pd.to_datetime)
    rc_cfg = BARS["h6"]
    out["h6"] = {k: C.cohort_rc(R, q, starts, edits, spec, resamples=rc_cfg["resamples"], block_mean=rc_cfg["block_mean"], seed=rc_cfg["seed"])
                 for k, spec in WIN["reality_check"].items()}
    # descriptive, added after the second validation round: most symphonies end on the last session where every ticker has a
    # price (a tail of NaN in the matrix), so the cohorts are also judged up to that common end date
    end = pd.Timestamp(ds["end"].mode().iloc[0])
    out["h6_trim"] = {"end": end, "share_ending_there": share(pd.to_datetime(ds["end"]) == end),
                      **{k: C.cohort_rc(R.loc[:end], q, starts, edits, spec, resamples=rc_cfg["resamples"], block_mean=rc_cfg["block_mean"], seed=rc_cfg["seed"])
                         for k, spec in WIN["reality_check"].items()}}
    # H7 and the costs: execution
    lost = ds["close_cagr"] - ds["open_cagr"]
    quint = pd.qcut(ds["open_tpy"].rank(method="first"), 5, labels=[f"Q{i}" for i in range(1, 6)])
    out["h7"] = {"n": len(ds), "open_below_close": share(ds["open_sharpe"] < ds["close_sharpe"]),
                 "late_below_open_sharpe": share(ds["late_sharpe"] < ds["open_sharpe"]),
                 "median_sharpe": {m: float(ds[f"{m}_sharpe"].median()) for m in ("close", "open", "late")},
                 "median_cagr": {m: float(ds[f"{m}_cagr"].median()) for m in ("close", "open", "late")},
                 "median_trades_year": {m: float(ds[f"{m}_tpy"].median()) for m in ("close", "open")},
                 "median_qqq_sharpe": float(ds["q_sharpe"].median()), "median_qqq_cagr": float(ds["q_cagr"].median()),
                 "beats_qqq_sharpe": {m: share(ds[f"{m}_sharpe"] > ds["q_sharpe"]) for m in ("close", "open", "late")},
                 "quintiles": [{"quintile": k, "n": int(len(g)), "trades_year": float(g["open_tpy"].median()),
                                "close": float(g["close_cagr"].median()), "open": float(g["open_cagr"].median()),
                                "late": float(g["late_cagr"].median()), "lost": float(lost[g.index].median())}
                               for k, g in ds.groupby(quint, observed=True)]}
    qs = out["h7"]["quintiles"]
    out["h7"]["q5_loss_above_q1"] = bool(qs[-1]["lost"] > qs[0]["lost"])
    out["costs"] = {}
    for m in (1, *C.STRESS):
        sfx = "" if m == 1 else f"_c{m}"
        b, a, qb, qa = pp[f"sh_before{sfx}"], pp[f"sh_after{sfx}"], pp["q_sh_before"], pp["q_sh_after"]
        out["costs"][f"{5 * m}bps"] = {"rho": C.spearman(b, a), "after_beats_qqq": share(a > qa), "before_beats_qqq": share(b > qb),
                                       "median_cagr": float(ds[f"open_cagr{sfx}"].median()), "median_sharpe": float(ds[f"open_sharpe{sfx}"].median())}
    # H8: the gates
    out["h8"] = {"best_before": gates["best_before"], "best_after": gates["best_after"]}
    out["h8"]["passed_required"] = gates["best_before"]["passed_required"]
    # H9 and H10: robustness
    ok_r = rob[rob["symphony_id"] != FIRST_CASE]
    pert = ok_r.dropna(subset=["share_ge"]) if "share_ge" in ok_r else ok_r.iloc[0:0]
    merged = pert.merge(pp[["symphony_id", "sh_before", "sh_after"]], on="symphony_id")
    syn = ok_r.dropna(subset=["p_gt_qqq"]) if "p_gt_qqq" in ok_r else ok_r.iloc[0:0]
    abl = ok_r.dropna(subset=["dead_share"]) if "dead_share" in ok_r else ok_r.iloc[0:0]
    out["h9"] = {"sample": len(ok_r), "perturbed": len(pert), "share_ge_median": float(pert["share_ge"].median()),
                 "share_ge_mean": float(pert["share_ge"].mean()), "share_ge_zero": int((pert["share_ge"] == 0).sum()),
                 "fragility_median": float(pert["fragility"].median()),
                 "spearman_fragility_decay": C.spearman(merged["fragility"], merged["sh_before"] - merged["sh_after"]),
                 "spearman_fragility_before": C.spearman(merged["fragility"], merged["sh_before"]),
                 "spearman_fragility_after": C.spearman(merged["fragility"], merged["sh_after"]),
                 "partial_fragility_decay": C.partial_spearman(merged["fragility"], merged["sh_before"] - merged["sh_after"], merged["sh_before"]),
                 "ablated": len(abl), "dead_share_median": float(abl["dead_share"].median()), "max_abs_delta_median": float(abl["max_abs_delta"].median())}
    out["h10"] = {"sample": len(ok_r), "with_paths": len(syn), "p_median": float(syn["p_gt_qqq"].median()), "p_mean": float(syn["p_gt_qqq"].mean()),
                  "share_p_above_half": share(syn["p_gt_qqq"] > 0.5), "median_sharpe_diff": float(syn["synth_median_diff"].median())}
    out["case"] = case
    out["errors"] = {"robustness_timeouts": int(rob["timeout"].sum()) if "timeout" in rob else 0}
    out["verdicts"] = verdicts(out)
    return plain(out)


def verdicts(S_: dict, b: dict = BARS) -> dict:
    """H1..H10 recomputed from the summary's numbers and the registered bars."""
    h = S_
    return {"H1": h["h1"]["share_equal"] >= b["h1"]["share_min"] and h["h1"]["gap_median_abs"] <= b["h1"]["cagr_gap_median_max"],
            "H2": h["h2"]["rho"] < b["h2"]["rho_max"] and h["h2"]["ci_hi"] < b["h2"]["ci_upper_max"],
            "H3": h["h3"]["after"] <= b["h3"]["after_max"] and h["h3"]["before"] - h["h3"]["after"] >= b["h3"]["gap_min"],
            "H4": h["h4"]["d10_median_below_d1"] and h["h4"]["d10_beats_below_d1"],
            "H5": h["h5"]["low_beats"] > h["h5"]["high_beats"],
            "H6": h["h6"]["in_sample"]["spa_p"] < b["h6"]["in_sample_spa_max"]
                  and all(h["h6"][k]["spa_p"] > b["h6"]["oos_spa_min"] for k in ("oos_2023", "oos_2024", "oos_2025")),
            "H7": h["h7"]["open_below_close"] >= b["h7"]["share_min"] and h["h7"]["q5_loss_above_q1"],
            "H8": h["h8"]["passed_required"] <= b["h8"]["max_passed_required"],
            "H9": h["h9"]["share_ge_median"] <= b["h9"]["share_ge_median_max"] and h["h9"]["spearman_fragility_decay"] > b["h9"]["spearman_min"],
            "H10": h["h10"]["p_median"] <= b["h10"]["p_median_max"]}


# ---------------------------------------------------------------- the case of the post's first symphony
def case_study(rows: pd.DataFrame, repro: pd.DataFrame, rob: pd.DataFrame) -> dict:
    """The post's first rebuilt symphony (by id): our modes and our own numbers only, never the official CAGR."""
    row = rows.set_index("symphony_id").loc[FIRST_CASE]
    tree = json.loads(G["cat"][FIRST_CASE]["tree"])
    tickers = sorted(S.Symphony(tree).tickers())
    cl, op = G["closes"][tickers], G["opens"][tickers]
    prep, start = C._prepare(tree, cl), pd.Timestamp(row["start"])
    c20 = C._run(prep, cl, op, start=start, execution="next_open", cost=0.002).gross
    keys = ("start", "n_if", "n_before", "n_after", "close_cagr", "open_cagr", "late_cagr", "close_sharpe", "open_sharpe", "late_sharpe",
            "sh_before", "sh_after", "q_sh_before", "q_sh_after", "open_tpy", "rel_after", "q_cagr")
    r = repro.set_index("symphony_id").loc[FIRST_CASE]
    rb = rob.set_index("symphony_id").loc[FIRST_CASE] if FIRST_CASE in set(rob["symphony_id"]) else pd.Series(dtype=float)
    return {"id": FIRST_CASE, **{k: row[k] for k in keys}, "open_cagr_20bps": C._cagr(c20.equity), "equal": r["equal"],
            "sessions": r["sessions"], **{k: rb[k] for k in ("sh_orig", "share_ge", "fragility", "dead_share", "p_gt_qqq") if k in rb}}


# ---------------------------------------------------------------- outputs
def universe_csv(rows: pd.DataFrame, rets: dict) -> pd.DataFrame:
    rows = rows.copy()
    rows["in_decay_sample"] = C.decay_sample(rows)
    keep = ["symphony_id", "status", "node_count", "n_if", "start", "end", "edit", "years", "n_before", "n_after", "floor", "suspect",
            "open_cagr", "open_sharpe", "open_vol", "open_tpy", "close_cagr", "close_sharpe", "close_tpy", "late_cagr", "late_sharpe",
            "sh_before", "sh_after", "q_sh_before", "q_sh_after", "liq_before", "liq_after", "q_liq_before", "q_liq_after", "rel_after",
            "in_decay_sample"]
    return rows[[c for c in keep if c in rows]]


def write_results(rows, rets, repro, rob, summary) -> None:
    RESULTS.mkdir(exist_ok=True)
    kw = {"index": False, "float_format": "%.6g"}
    uni = universe_csv(rows, rets)
    uni.to_csv(RESULTS / "universe.csv", **kw)
    repro[["symphony_id", "equal", "cagr"]].to_csv(RESULTS / "reproduction.csv", **kw)
    pd.DataFrame(summary["h4"]["deciles"]).to_csv(RESULTS / "deciles.csv", **kw)
    pd.DataFrame(summary["h5"]["buckets"]).to_csv(RESULTS / "complexity.csv", **kw)
    pd.DataFrame([{"cohort": k, **v} for k, v in summary["h6"].items()]).to_csv(RESULTS / "reality_check.csv", **kw)
    rob.to_csv(RESULTS / "robustness.csv", **kw)
    pd.DataFrame(parity_rows(summary)).to_csv(RESULTS / "parity.csv", index=False)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))  # the file's key order, as `--tables`


def parity_rows(s: dict) -> list[dict]:
    """The cells of the post against the rebuilt ones (the post's numbers are the text of the post; ours are summary.json)."""
    c, d = s["case"], {r["decile"]: r for r in s["h4"]["deciles"]}
    bk = {r["bucket"]: r for r in s["h5"]["buckets"]}
    return [
        {"cell": "strategies listed / with a tree / ran cleanly", "post": "2,702 / 2,699 / 2,036", "rebuilt": f"{s['funnel']['listed']:,} / {s['funnel']['with_tree']:,} / {s['funnel']['ran']:,}"},
        {"cell": "decay sample (>= 5 years, a condition, vol >= 8%, no duplicate, >= 1 year after the edit)", "post": "1,571", "rebuilt": f"{s['funnel']['decay_sample']:,}"},
        {"cell": "official backtests compared / allocation equal on 96% of days or more", "post": "38 / 34", "rebuilt": f"{s['h1']['official']} / {round(s['h1']['share_equal'] * s['h1']['official'])}"},
        {"cell": "first rebuilt symphony: allocation equal on (sessions)", "post": "99.3% (3,746)", "rebuilt": f"{c['equal']:.1%} ({int(c['sessions']):,})"},
        {"cell": "beats QQQ on Sharpe before / after the last edit", "post": "79% / 31%", "rebuilt": f"{s['h3']['before']:.0%} / {s['h3']['after']:.0%}"},
        {"cell": "Spearman, Sharpe before x after (gross)", "post": "-0.20", "rebuilt": f"{s['h2']['rho']:+.2f}"},
        {"cell": "Spearman after tax / excess over QQQ", "post": "-0.22 / -0.23 (legacy)", "rebuilt": f"{s['h2']['rho_net']:+.2f} / {s['h2']['rho_excess']:+.2f}"},
        {"cell": "within edit quarters: weighted Spearman / share negative", "post": "-0.21 / 87% (legacy)", "rebuilt": f"{s['h2']['within']['weighted_rho']:+.2f} / {s['h2']['within']['share_negative']:.0%}"},
        {"cell": "D1 Sharpe before / after / beats QQQ", "post": "0.54 / 0.78 / 42%", "rebuilt": f"{d['D1']['sh_before']:.2f} / {d['D1']['sh_after']:.2f} / {d['D1']['beats_after']:.0%}"},
        {"cell": "D10 Sharpe before / after / beats QQQ", "post": "2.57 / 0.53 / 17%", "rebuilt": f"{d['D10']['sh_before']:.2f} / {d['D10']['sh_after']:.2f} / {d['D10']['beats_after']:.0%}"},
        {"cell": "<= 5 conditions: Sharpe after / beats QQQ", "post": "0.79 / 38%", "rebuilt": f"{bk['<=5']['sh_after']:.2f} / {bk['<=5']['beats_after']:.0%}"},
        {"cell": "61-200 conditions: Sharpe after / beats QQQ", "post": "0.56 / 22%", "rebuilt": f"{bk['61-200']['sh_after']:.2f} / {bk['61-200']['beats_after']:.0%}"},
        {"cell": "Reality Check / SPA p, in-sample", "post": "0.02 / 0.008 (the post says 0.02; 0.008 is the legacy's SPA)", "rebuilt": f"{s['h6']['in_sample']['rc_p']:.3f} / {s['h6']['in_sample']['spa_p']:.3f}"},
        {"cell": "Reality Check / SPA p, out of sample 2023, 2024, 2025", "post": "0.90/0.70, 0.77/0.78, 0.67/0.64 (legacy; the post: p between 0.64 and 0.90)",
         "rebuilt": ", ".join(f"{s['h6'][k]['rc_p']:.2f}/{s['h6'][k]['spa_p']:.2f}" for k in ("oos_2023", "oos_2024", "oos_2025"))},
        {"cell": "first symphony CAGR: same close / next open / one day late", "post": "44.6% / 34.2% / 15.9% (legacy; the post: 45% / 34% / 16%)", "rebuilt": f"{c['close_cagr']:.1%} / {c['open_cagr']:.1%} / {c['late_cagr']:.1%}"},
        {"cell": "first symphony CAGR at the next open with 20 bps a side", "post": "19.1% (28.4% at the same close) (legacy; the post: 19%)", "rebuilt": f"{c['open_cagr_20bps']:.1%}"},
        {"cell": "first symphony Sharpe after its edit, and QQQ's", "post": "0.48 / 0.58 (legacy)", "rebuilt": f"{c['sh_after']:.2f} / {c['q_sh_after']:.2f}"},
        {"cell": "the next open lowers the Sharpe (share of the sample)", "post": "88% (legacy, a different universe: 402 screened symphonies, Sharpe after tax)", "rebuilt": f"{s['h7']['open_below_close']:.0%}"},
    ]


def tables(s: dict) -> str:
    f = s["funnel"]
    t = ["# Tables (from results/summary.json)\n", "## Funnel\n",
         markdown_table([{"step": k, "n": v} for k, v in [("listed", f["listed"]), ("with a tree (trials)", f["with_tree"]), ("ran cleanly", f["ran"]),
                                                      ("at least 5 years", f["years_ge_5"]), ("and at least one `if`", f["with_if"]),
                                                      ("decay sample", f["decay_sample"]), ("paired (250+ sessions before the edit)", f["paired"])]], ["step", "n"], {"n": "{:,}"}),
         "\n## Reproduction of the official backtests\n"]
    h = s["h1"]
    t.append(markdown_table([{"measure": k, "value": v} for k, v in [
        ("official backtests", h["official"]), ("rebuilt", h["reproduced"]), ("equal on 96% of sessions or more", f"{h['share_equal']:.1%}"),
        ("equal on 99% or more", f"{h['share_equal_99']:.1%}"), ("median share of equal sessions", f"{h['equal_median']:.1%}"),
        ("median |CAGR gap| (points)", f"{h['gap_median_abs'] * 100:.2f}"), ("25th-75th percentile |gap|", f"{h['gap_p25_abs'] * 100:.2f}-{h['gap_p75_abs'] * 100:.2f}"),
        ("median gap, signed (ours less official)", f"{h['gap_median_signed'] * 100:+.2f}")]], ["measure", "value"]))
    t += ["\n## Before and after the last edit\n", markdown_table([
        {"measure": "Sharpe, median", "before": s["h2"]["median_before"], "after": s["h2"]["median_after"], "QQQ before": s["h2"]["median_qqq_before"], "QQQ after": s["h2"]["median_qqq_after"]},
        {"measure": "beats QQQ on Sharpe (paired sample)", "before": s["h3"]["before"], "after": s["h3"]["after"], "QQQ before": None, "QQQ after": None},
        {"measure": "beats QQQ on the CAGR liquidated after tax", "before": s["h3"]["liq_before"], "after": s["h3"]["liq_after"], "QQQ before": None, "QQQ after": None}],
        ["measure", "before", "after", "QQQ before", "QQQ after"], {k: "{:.2f}" for k in ("before", "after", "QQQ before", "QQQ after")}),
        f"\nSpearman {s['h2']['rho']:+.3f} (95% interval {s['h2']['ci_lo']:+.3f} to {s['h2']['ci_hi']:+.3f}, n = {s['h2']['n']:,}).\n", "## Deciles of the Sharpe before the edit\n",
        markdown_table(s["h4"]["deciles"], ["decile", "n", "sh_before", "sh_after", "q_sh_after", "beats_after"], {"sh_before": "{:.2f}", "sh_after": "{:.2f}", "q_sh_after": "{:.2f}", "beats_after": "{:.0%}"}),
        "\n## Complexity (`if` nodes)\n", markdown_table(s["h5"]["buckets"], ["bucket", "n", "sh_before", "sh_after", "beats_after"], {"n": "{:,.0f}", "sh_before": "{:.2f}", "sh_after": "{:.2f}", "beats_after": "{:.0%}"}),
        "\n## Reality Check and SPA\n", markdown_table([{"cohort": k, **v} for k, v in s["h6"].items()], ["cohort", "n_ids", "N", "T", "rc_p", "spa_p"], {"rc_p": "{:.3f}", "spa_p": "{:.3f}"}),
        "\n## Execution (median over the decay sample)\n", markdown_table([{"mode": m, "Sharpe": s["h7"]["median_sharpe"][m], "CAGR": s["h7"]["median_cagr"][m], "beats QQQ on Sharpe": s["h7"]["beats_qqq_sharpe"][m]} for m in ("close", "open", "late")],
                                                                          ["mode", "Sharpe", "CAGR", "beats QQQ on Sharpe"], {"Sharpe": "{:.2f}", "CAGR": "{:.1%}", "beats QQQ on Sharpe": "{:.0%}"}),
        "\n## Execution by quintile of trades a year\n", markdown_table(s["h7"]["quintiles"], ["quintile", "n", "trades_year", "close", "open", "late", "lost"], {"trades_year": "{:.1f}", "close": "{:.1%}", "open": "{:.1%}", "late": "{:.1%}", "lost": "{:.1%}"}),
        "\n## Costs\n", markdown_table([{"cost": k, **v} for k, v in sorted(s["costs"].items(), key=lambda kv: int(kv[0][:-3]))], ["cost", "rho", "before_beats_qqq", "after_beats_qqq", "median_cagr", "median_sharpe"], {"rho": "{:+.3f}", "before_beats_qqq": "{:.0%}", "after_beats_qqq": "{:.0%}", "median_cagr": "{:.1%}", "median_sharpe": "{:.2f}"}),
        "\n## Sensitivity to the post's tree-size cap (descriptive, added after the first validation round)\n",
        markdown_table([{"measure": k, "value": v} for k, v in [
            ("trees over 2,500 nodes / in the decay sample", f"{f['nodes_over_cap']} / {f['nodes_over_cap_in_sample']}"), ("symphonies at or under the cap", f"{s['cap2500']['n']:,}"),
            ("Spearman, Sharpe before x after", f"{s['cap2500']['rho']:+.3f} ({s['cap2500']['ci_lo']:+.3f} to {s['cap2500']['ci_hi']:+.3f})"),
            ("beats QQQ before / after", f"{s['cap2500']['before']:.1%} / {s['cap2500']['after']:.1%}"), ("best backtest under the cap", f"`{s['cap2500']['best']}`: {s['cap2500']['passed_required']} of 5 required gates, DSR p {s['cap2500']['dsr_p']:.3f}")]],
                       ["measure", "value"]),
        "\n## Reality Check judged up to the common end date (descriptive, added after the second validation round)\n",
        markdown_table([{"cohort": k, **v} for k, v in s["h6_trim"].items() if isinstance(v, dict)], ["cohort", "n_ids", "N", "T", "rc_p", "spa_p"], {"rc_p": "{:.3f}", "spa_p": "{:.3f}"}),
        f"\nCommon end date {s['h6_trim']['end']}, the last session of {s['h6_trim']['share_ending_there']:.1%} of the decay sample.\n",
        "\n## Gates on the best backtest and the best after the edit\n"]
    for k in ("best_before", "best_after"):
        g = s["h8"][k]
        t.append(markdown_table([{"gate": n, "passed": g["passes"].get(n)} for n in g["passes"]], ["gate", "passed"]) + f"\n\n{k}: `{g['symphony_id']}`, {g['passed_required']} of 5 required.\n")
    t += ["\n## Robustness (sample of 50)\n", markdown_table([{"measure": k, "value": f"{v:,}" if isinstance(v, int) else f"{v:.3f}"} for k, v in s["h9"].items()] + [{"measure": f"synthetic {k}", "value": f"{v:,}" if isinstance(v, int) else f"{v:.3f}"} for k, v in s["h10"].items()], ["measure", "value"]),
          "\n## Verdicts\n", markdown_table([{"hypothesis": k, "holds": v} for k, v in s["verdicts"].items()], ["hypothesis", "holds"]),
          "\n## The post against the rebuilt\n", markdown_table(parity_rows(s), ["cell", "post", "rebuilt"]).replace("| post |", "| post or legacy |")]
    return "\n".join(t) + "\n"


def figures(rows: pd.DataFrame, summary: dict, rob: pd.DataFrame, repro: pd.DataFrame) -> None:
    ASSETS.mkdir(exist_ok=True)
    rows = rows.assign(in_sample=C.decay_sample(rows))
    ds = rows[rows["in_sample"]]
    pp = ds[ds["n_before"] >= C.MIN_BEFORE]
    sv = lambda fig, name: charts.save(fig, ASSETS / name)  # noqa: E731
    d = pd.DataFrame(summary["h4"]["deciles"]).set_index("decile")
    pts = pp.assign(who=np.where(pp["sh_after"] > pp["q_sh_after"], "beats QQQ after the edit", "trails QQQ after the edit"), tag="")
    lo, hi = np.floor(pp["sh_after"].quantile(0.005) * 2) / 2, np.ceil(pp["sh_after"].quantile(0.995) * 2) / 2
    clipped = int(((pp["sh_after"] < lo) | (pp["sh_after"] > hi)).sum())
    fig = charts.scatter(pts, x="sh_before", y="sh_after", label="tag", color="who", x_title="Sharpe before the last edit", y_title="Sharpe after the last edit",
                         title="The better the backtest, the worse what came next",
                         subtitle=f"{len(pp):,} symphonies, next-open fills, 5 bps; Spearman {summary['h2']['rho']:+.2f}; {clipped} points beyond the vertical axis are not shown")
    sv(fig.update_yaxes(range=[lo, hi]), "fig01-decay-scatter.png")
    sv(charts.bar(d[["sh_before", "sh_after", "q_sh_after"]].rename(columns={"sh_before": "before the edit", "sh_after": "after the edit", "q_sh_after": "QQQ after"}),
                  title="Median Sharpe by decile of the backtest", subtitle="D1 = worst backtests, D10 = best; gross, next open", y_title="Sharpe", value_format="{:.2f}"), "fig02-deciles.png")
    b = pd.DataFrame({"before the edit": pd.Series(summary["h4"]["beats_before"]), "after the edit": d["beats_after"]})
    b.loc["All"] = [summary["h3"]["before"], summary["h3"]["after"]]
    sv(charts.bar(b.loc[["All", *d.index]] * 100, title="Share that beats QQQ on Sharpe, before and after the last edit", subtitle="Same symphonies, same window as QQQ", y_title="% of symphonies", value_format="{:.0f}"), "fig03-beats-qqq-before-after.png")
    bk = pd.DataFrame(summary["h5"]["buckets"]).set_index("bucket")
    sv(charts.bar((bk[["beats_after"]].rename(columns={"beats_after": "beats QQQ after the edit"}) * 100), title="Complexity: share that beats QQQ after the edit", subtitle="By number of `if` blocks in the tree", y_title="% of symphonies", value_format="{:.0f}"), "fig04-complexity.png")
    q = pd.DataFrame(summary["h7"]["quintiles"]).set_index("quintile")
    sv(charts.bar(q[["close", "open", "late"]].rename(columns={"close": "same close", "open": "next open", "late": "one session late"}) * 100,
                  title="Median CAGR by execution, by quintile of trades a year", subtitle="Q1 trades least, Q5 most; gross, 5 bps a side", y_title="CAGR (% a year)", value_format="{:.0f}"), "fig05-execution.png")
    edges = pd.cut(repro["equal"], [-0.001, 0.5, 0.9, 0.96, 0.99, 1.0], labels=["under 50%", "50-90%", "90-96%", "96-99%", "99-100%"])
    sv(charts.bar(edges.value_counts().reindex(edges.cat.categories).to_frame("official backtests"), title="Reproduction: share of sessions with the same allocation", subtitle=f"{len(repro)} symphonies with an official backtest", y_title="symphonies", value_format="{:.0f}"), "fig06-reproduction.png")
    rb = rob[rob["symphony_id"] != FIRST_CASE].merge(pp[["symphony_id", "sh_before", "sh_after"]], on="symphony_id").dropna(subset=["fragility"])
    rb = rb.assign(decay=rb["sh_before"] - rb["sh_after"], tag="")
    sv(charts.scatter(rb, x="fragility", y="decay", label="tag", x_title="fragility: Sharpe before the edit less the median of 50 perturbed variants", y_title="decay: Sharpe before less after",
                      title="Fragility of the backtest and decay after the edit", subtitle=f"{len(rb)} symphonies; Spearman {summary['h9']['spearman_fragility_decay']:+.2f}"), "fig07-perturbation-fragility.png")
    rc = pd.DataFrame({k: v["spa_p"] for k, v in summary["h6"].items()}, index=["SPA p"]).T.rename(index={"in_sample": "in-sample", "oos_2023": "frozen 2022, judged 2023+", "oos_2024": "frozen 2023, judged 2024+", "oos_2025": "frozen 2024, judged 2025+"})
    sv(charts.bar(rc, title="Reality Check / SPA: is the best symphony better than QQQ beyond luck?", subtitle="p below 0.05 says yes; in-sample against three frozen-then-judged cohorts", y_title="SPA p-value", value_format="{:.2f}"), "fig08-reality-check.png")


# ---------------------------------------------------------------- main
def main() -> None:
    global RESULTS, ASSETS
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", action="store_true", help="rebuild results/tables.md from results/summary.json")
    ap.add_argument("--limit", type=int, help="smoke test: every k-th symphony plus the official ones, written under /tmp, not to results/")
    ap.add_argument("--workers", type=int, default=min(6, os.cpu_count() or 1))
    a = ap.parse_args()
    if a.tables:
        (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))
        return
    warnings.filterwarnings("ignore")
    t0 = time.time()

    def tick(msg: str) -> None:
        print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)

    load_universe()
    if a.limit:
        RESULTS, ASSETS = Path("/tmp/s036/out/results"), Path("/tmp/s036/out/assets")
        RESULTS.mkdir(parents=True, exist_ok=True)
        every = sorted(G["cat"])[:: max(1, len(G["cat"]) // a.limit)]
        keep = set(every) | set(G["official"]) | {FIRST_CASE}
        G["cat"] = {k: v for k, v in G["cat"].items() if k in keep}
    tick(f"loaded {len(G['cat'])} trees, {G['closes'].shape[1]} tickers, {len(G['official'])} official backtests")
    rows, rets, repro = evaluate_universe(a.workers)
    tick(f"evaluated: {rows['status'].value_counts().to_dict()}")
    rows["in_sample"] = C.decay_sample(rows)
    pairs = rows[rows["in_sample"] & (rows["n_before"].fillna(0) >= C.MIN_BEFORE)]
    ids = C.robust_sample(pairs, per_decile=META["robustness"]["perturbation"]["n"] // 10, max_nodes=300, seed=SEED)
    starts = rows.set_index("symphony_id")["start"]
    rob = pd.DataFrame(pool(_robust, [(i, starts[i]) for i in [*ids, FIRST_CASE]], a.workers)).sort_values("symphony_id").reset_index(drop=True)
    tick(f"robustness on {len(ids)} + 1")
    ds = rows[rows["in_sample"]].set_index("symphony_id")
    best = {"best_before": pairs.set_index("symphony_id")["sh_before"].idxmax(), "best_after": ds["sh_after"].idxmax(),
            "best_before_cap2500": pairs[pairs["node_count"] <= NODE_CAP].set_index("symphony_id")["sh_before"].idxmax()}
    R = pd.concat({i: rets[i] for i in ds.index}, axis=1).loc[WIN["pbo"]["from"].isoformat():]
    pbo_matrix = R.dropna(axis=1, how="any").to_numpy(float)
    gates = {k: gates_of(v, rows, pbo_matrix) for k, v in best.items()}
    tick(f"gates: {({k: v['passed_required'] for k, v in gates.items()})}")
    case = case_study(rows, repro, rob)
    summary = build_summary(rows, rets, repro, rob, gates, case, a.workers)
    write_results(rows, rets, repro, rob, summary)
    figures(rows, summary, rob, repro)
    tick(f"verdicts {summary['verdicts']}")


if __name__ == "__main__":
    main()
