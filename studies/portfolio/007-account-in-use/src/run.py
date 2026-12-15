"""Study portfolio/007: the account in use (55 GDE / 45 RSST core, LOGVOL at 30%) measured in full. Every loader, rule and account
comes from the source studies (portfolio/006's `World`, `run`, `execution` and `indices`; portfolio/005's proxy; portfolio/002's stats),
loaded by importlib; this file only assembles the blocks of meta.yaml. `--smoke` runs the identities and one account per block and prints
the timings; `--tables` rebuilds results/tables.md from results/summary.json."""

from __future__ import annotations

import importlib.util
import json
import multiprocessing as mp
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import account as A  # noqa: E402

STUDY = HERE.parent
STUDIES = STUDY.parents[1]
SRC6 = STUDIES / "portfolio/006-tactical-sleeve-shootout" / "src"
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
ACC, WIN, MC, ROB, ROLL = META["account"], META["windows"], META["monte_carlo"], META["robustness"], META["rolling"]
SEED, TH = META["seed"], META["choice_rule"]["thresholds"]
T = {k: (pd.Timestamp(str(v["from"])), pd.Timestamp(str(v["to"]))) for k, v in WIN.items()}
END = T["LONG"][1]
CORE = dict(ACC["core"])
TARGET = float(ACC["target"])
FLOOR = -0.55
CONFIGS = {k: v for k, v in META["rebalancing"].items() if k not in ("report", "tools_added")}
CURRENT = META["choice_rule"]["current"]
GATE_KEYS = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")
warnings.filterwarnings("ignore")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


EX = _load("execution_006", SRC6 / "execution.py")       # loads trend-sleeve/014's execution and portfolio/006's run
R6 = EX.R6
S = R6.S
_saved_run = sys.modules.get("run")
sys.modules["run"] = R6                                   # portfolio/006's indices.py imports its run by that name
IND = _load("indices_006", SRC6 / "indices.py")
if _saved_run is None:
    sys.modules.pop("run", None)
else:
    sys.modules["run"] = _saved_run

from oq_tools.core.backtest import stats as bt_stats  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.tactical.core_sleeve import joint_bootstrap, simulate_account  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402
from oq_tools.validation.pbo import pbo  # noqa: E402
from oq_tools.validation.sharpe import dsr  # noqa: E402

plain, tick = R6.plain, R6.tick

# the accounts: the account in use, the core alone, the three benchmarks held and the three shadow slices at 30%
BENCH = {"CORE": CORE, "SPY": {"T:SPY": 1.0}, "QQQ": {"T:QQQ": 1.0}, "60/40": {"T:SPY": 0.6, "T:IEF": 0.4}}
SHADOWS = ("M4UX", "ADAPTIVE", "AROON")
ACCOUNTS = ("ACCOUNT", *BENCH, *SHADOWS)


def spec(name: str) -> dict:
    """The keyword arguments of `acct` for one of `ACCOUNTS`."""
    if name == "ACCOUNT":
        return {}
    if name in BENCH:
        return {"core": BENCH[name], "target": 0.0, "core_band": 1e-6 if name == "60/40" else None}
    return {"slice_": name}


class World:
    """portfolio/006's world, plus LOGVOL on the S&P 500 (addendum 3), real opens for LOGVOL's legs and the 1968-87 core."""

    def __init__(self, era: bool = True):
        t0 = time.time()
        self.w = R6.World()
        IND.add_rules(self.w)
        O, C = self.w.prices["real"]
        self.open_real = (EX.real_opens(O, C), C)
        t0 = tick("world: portfolio/006", t0)
        if era:
            self.era = self._era()
            tick("world: 1968-87 (portfolio/005)", t0)

    def _era(self) -> dict:
        c5 = R6._load("core_005_007", STUDIES / "portfolio/005-final-portfolio-1968-mf-proxy" / "src" / "core.py")
        r5 = R6._load("run_005_007", STUDIES / "portfolio/005-final-portfolio-1968-mf-proxy" / "src" / "run.py", core=c5)
        d = r5.load()
        pr = r5.proxy_block(d)
        if pr["summary"]["selected"] != "GFP_XEQ":
            raise RuntimeError(f"portfolio/005 now selects {pr['summary']['selected']}, not the registered GFP_XEQ: re-register the era")
        b = r5.build(d, pr)
        lv = b["levels"]
        a, z = T["ERA"]
        idx = lv.loc[a:z].index

        def less(level: pd.Series, er: float) -> pd.Series:
            r = level.loc[:z].pct_change().fillna(0.0) - er / 252
            return (1 + r).cumprod().reindex(idx)

        _, C = self.w.prices["spx"]
        cols = {"E:GDE": less(lv["GDESIM"], 0.0020), "E:RSST": less(lv["STACK_GFP_XEQ_C2"], 0.0099), "E:RSST_C3": less(lv["STACK_GFP_XEQ_C3"], 0.0099)}
        P = pd.concat([C.reindex(idx), pd.DataFrame(cols, idx)], axis=1)
        return {"prices": (P, P), "rf": self.w.rf["spx"].reindex(idx).fillna(0.0)}

    def prices(self, panel: str, fill: str):
        if panel == "era":
            return self.era["prices"]
        if fill == "d1_open":
            return self.open_real
        return self.w.prices["long" if panel == "long" else "real"]

    def rf(self, panel: str) -> pd.Series:
        return self.era["rf"] if panel == "era" else self.w.rf["long" if panel == "long" else "real"]


def acct(W: World, panel: str = "long", *, slice_: str = "LOGVOL", target: float = TARGET, core: dict | None = None, start=None, end=None,
         fill: str | None = None, delay: int | None = None, cost_mult: float = 1.0, tax: float | None = None, contrib: float | None = None,
         transfer: str | None = None, band: float | None = None, contrib_mode: str | None = None, core_band: float | None = None):
    """One account of meta.yaml `account` on a panel (long, real, intra, era). LOGVOL fills at D+1 close on LONG and ERA and at the next
    open on REAL and INTRA; the shadows fill at D+1 close everywhere (as in portfolio/006)."""
    if fill is None:
        fill = "d1_open" if panel in ("real", "intra") and slice_ == "LOGVOL" else "d1_close"
    O, C = W.prices(panel, fill)
    cand = "LOGVOL_SPX" if panel == "era" else slice_
    held = S.held(W.w.decided(cand, "real" if panel in ("real", "intra") else "long"), C.index, delay=(1 if fill == "d1_close" else 0) if delay is None else delay, off=R6.OFF[cand])
    lo, hi = T[panel.upper()] if panel != "intra" else T["INTRA"]
    return simulate_account(core or CORE, held, O, C, target=target, transfer=transfer or ACC["transfer"], band=ACC["band"] if band is None else band,
                            contrib=ACC["contrib"] if contrib is None else contrib, contrib_mode=contrib_mode or ACC["contrib_mode"],
                            core_band=core_band, exec="next_open" if fill == "d1_open" else "close", cost=ACC["cost"] * cost_mult,
                            min_change=ACC["min_change"], tax_rate=ACC["tax_rate"] if tax is None else tax, initial=ACC["initial"],
                            start=start or lo, end=end or hi)


def metrics(W: World, res, panel: str) -> dict:
    """portfolio/002's stats, Sortino and Ulcer of the after-tax unit curve, time underwater and turnover."""
    s = W.w.c002.stats(res, W.rf(panel))
    unit = res.net.unit
    rf = W.rf(panel).reindex(unit.index).fillna(0.0).to_numpy()[1:]
    b = bt_stats(unit, float(res.net.liquidation_after_tax), rf, float(res.net.flows.sum() + res.net.initial))
    keep = ("final", "irr", "cagr", "sharpe", "max_dd", "worst_year", "share_min", "share_max", "transfers_year", "tax_total", "contributed")
    return {k: s[k] for k in keep} | {"sortino": b["sortino"], "ulcer": b["ulcer_index"] / 100, **A.underwater(unit), "turnover": A.turnover(res.net),
                                     "start": str(unit.index[0].date()), "end": str(unit.index[-1].date())}


# ---- the blocks ---------------------------------------------------------------------------------------------------

def identities(W: World) -> dict:
    integ = META["integrity"]
    s6 = json.loads((SRC6.parent / "results" / "summary.json").read_text())["objective"]["rows"]["LOGVOL|0.3"]
    e6 = json.loads((SRC6.parent / "results" / "execution.json").read_text())["windows"]["REAL"]["D1_OPEN"]
    out = {}
    long_, real = acct(W, "long"), acct(W, "real", fill="d1_close")
    sl, sr = W.w.c002.stats(long_, W.rf("long")), W.w.c002.stats(real, W.rf("real"))
    diffs = {"cagr_long": sl["cagr"] - s6["cagr_long"], "mdd_long": sl["max_dd"] - s6["mdd_long"], "cagr_real": sr["cagr"] - s6["cagr_real"], "mdd_real": sr["max_dd"] - s6["mdd_real"]}
    out["I1_LOGVOL_is_006"] = {"diffs": diffs, "ok": max(map(abs, diffs.values())) <= integ["I1_LOGVOL_is_006"]["tolerance"]}
    so = W.w.c002.stats(acct(W, "real"), W.rf("real"))
    diffs = {"cagr": so["cagr"] - e6["cagr"], "max_dd": so["max_dd"] - e6["max_dd"]}
    out["I2_open_is_006_addendum2"] = {"diffs": diffs, "ok": max(map(abs, diffs.values())) <= integ["I2_open_is_006_addendum2"]["tolerance"]}
    res = acct(W, "long", target=0.0, cost_mult=0.0, tax=0.0, contrib=0.0)
    bh = W.w.c002.buy_and_hold(W.w.G["funds"], res.net.equity.index)
    rel = float((res.net.equity / bh - 1).abs().max())
    out["I3_core_drift"] = {"max_rel_diff": rel, "ok": rel <= integ["I3_core_drift"]["tolerance"]}
    bad = [k for k, v in out.items() if not v["ok"]]
    if bad:
        raise RuntimeError(f"integrity checks failed: {bad}: {json.dumps(plain({k: out[k] for k in bad}))}")
    return out


def performance(W: World, names=ACCOUNTS, panels=("long", "real", "intra")) -> tuple[dict, dict]:
    """Q1: every account on every panel, and the paired P of the account over each other account (same panel)."""
    rows, units = {}, {}
    for p in panels:
        for n in names:
            res = acct(W, p, **spec(n))
            rows[f"{n}|{p}"], units[f"{n}|{p}"] = metrics(W, res, p), res.net.unit
        for n in names:
            if n != "ACCOUNT":
                rows[f"ACCOUNT|{p}"][f"p_over_{n}"] = R6.p_over(W.w, units[f"ACCOUNT|{p}"], units[f"{n}|{p}"])["p"]
    return rows, units


_POOL_W: World | None = None


def _window(task):
    name, start, end = task
    try:
        u = acct(_POOL_W, "long", start=start, end=end, **spec(name)).net.unit
    except ValueError:                                     # a leg with no close inside the window: the window is skipped and counted
        return None
    years = (len(u) - 1) / 252
    return float(u.iloc[-1] ** (1 / years) - 1), float((u / u.cummax() - 1).min())


def rolling(W: World, names=ACCOUNTS, lengths=None, limit: int | None = None) -> dict:
    """Q2: a fresh account per monthly start, for every length and account (a fork pool of 4)."""
    global _POOL_W
    _POOL_W = W
    lengths = lengths or ROLL["years"]
    idx = W.w.prices["long"][1].loc[T["LONG"][0]:END].index
    out = {}
    for y in lengths:
        wins = A.window_starts(idx, y, END)[:limit]
        tasks = [(n, a, b) for n in names for a, b in wins]
        with mp.get_context("fork").Pool(4) as pool:
            got = pool.map(_window, tasks, chunksize=8)
        res = {n: [g for (m, _, _), g in zip(tasks, got) if m == n] for n in names}
        ok = [i for i in range(len(wins)) if all(res[n][i] is not None for n in names)]
        cagr = {n: np.array([res[n][i][0] for i in ok]) for n in names}
        mdd = {n: np.array([res[n][i][1] for i in ok]) for n in names}
        out[str(y)] = {"windows": len(wins), "skipped": len(wins) - len(ok), "first": str(wins[0][0].date()), "last": str(wins[-1][0].date()),
                       "cagr": {n: A.quantiles(cagr[n]) for n in names}, "max_dd": {n: A.quantiles(mdd[n]) for n in names},
                       "worst_cagr": {n: float(cagr[n].min()) for n in names}, "worst_dd": {n: float(mdd[n].min()) for n in names},
                       "account_above": {n: float((cagr["ACCOUNT"] > cagr[n]).mean()) for n in names if n != "ACCOUNT"},
                       "account_dd_shallower": {n: float((mdd["ACCOUNT"] > mdd[n]).mean()) for n in names if n != "ACCOUNT"}}
        print(f"  rolling {y}y: {len(wins)} windows", file=sys.stderr, flush=True)
    return out


def monte_carlo(W: World, horizons=None, paths: int | None = None) -> dict:
    """Q3: joint_bootstrap on the LONG rows every series has, the same seed and rows for every call (path i is the same days everywhere)."""
    horizons = horizons or MC["years"]
    paths = paths or MC["paths"]
    core = acct(W, "long", target=0.0, contrib=0.0).net.unit.pct_change()
    alone = {n: acct(W, "long", slice_=n, target=1.0, contrib=0.0).net.unit.pct_change() for n in ("LOGVOL", *SHADOWS)}
    alone |= {n: acct(W, "long", contrib=0.0, **spec(n)).net.unit.pct_change() for n in ("SPY", "QQQ", "60/40")}
    rows = pd.concat([core, *alone.values()], axis=1).dropna().index
    core, alone = core.loc[rows], {k: v.loc[rows] for k, v in alone.items()}
    edge_d = W.w.c002.edge_shifts(core, alone["LOGVOL"])["no_edge"]
    kw = dict(paths=paths, block=MC["block"], band=MC["band"], initial=MC["initial"], contrib=MC["contrib"], every=MC["every"], seed=MC["seed"])
    out = {"rows": [str(rows[0].date()), str(rows[-1].date()), len(rows)], "edge_daily": edge_d, "horizons": {}}
    for y in horizons:
        L = y * 252
        f = {}
        for e in MC["edge"]["scenarios"]:
            f[f"ACCOUNT@{e:g}"] = joint_bootstrap(core, alone["LOGVOL"], shares=(TARGET,), years=y, shift=(1 - e) * edge_d, **kw)
        for n in SHADOWS:
            f[n] = joint_bootstrap(core, alone[n], shares=(TARGET,), years=y, **kw)
        for n in ("SPY", "QQQ", "60/40"):
            f[n] = joint_bootstrap(core, alone[n], shares=(1.0,), years=y, **kw)
        f["CORE"] = joint_bootstrap(core, core, shares=(0.0,), years=y, **kw)
        spy, cr = f["SPY"]["final"].to_numpy(), f["CORE"]["final"].to_numpy()
        h = {}
        for k, fr in f.items():
            if not np.array_equal(fr["path"].to_numpy(), f["CORE"]["path"].to_numpy()):
                raise ValueError("the bootstrap paths are not aligned across accounts")
            fin = fr["final"].to_numpy()
            irr = S.path_irr(fin, initial=MC["initial"], contrib=MC["contrib"], every=MC["every"], L=L)
            h[k] = {"p_dd_below_floor": float((fr["max_dd"] < FLOOR).mean()), "p_beats_core": float((fin > cr).mean()), "p_beats_spy": float((fin > spy).mean()),
                    "final": A.quantiles(fin), "irr": A.quantiles(irr), "max_dd": A.quantiles(fr["max_dd"])}
        out["horizons"][str(y)] = h
        print(f"  monte carlo {y}y", file=sys.stderr, flush=True)
    return out


def rebalancing(W: World, configs=None) -> tuple[dict, dict]:
    """Q4: the seven configurations on LONG (D+1 close) and REAL (next open), after tax, and REAL before tax for the PBO."""
    configs = configs or CONFIGS
    rows, units = {}, {}
    for k, c in configs.items():
        rule = {"transfer": c["transfer"], "band": c.get("band", ACC["band"]), "contrib_mode": c["contrib_mode"]}
        runs = {"long": acct(W, "long", **rule), "real": acct(W, "real", **rule), "real_pre": acct(W, "real", tax=0.0, **rule)}
        m = {p: metrics(W, runs[p], p) for p in ("long", "real")}
        rows[k] = {"long": m["long"], "real": m["real"], "long_cagr": m["long"]["cagr"], "long_dd": m["long"]["max_dd"], "real_dd": m["real"]["max_dd"]}
        units[k] = {p: r.net.unit for p, r in runs.items()}
    if CURRENT in units:
        for k in rows:
            rows[k]["p_vs_current"] = None if k == CURRENT else R6.p_over(W.w, units[k]["long"], units[CURRENT]["long"])["p"]
            rows[k]["p_vs_current_real"] = None if k == CURRENT else R6.p_over(W.w, units[k]["real"], units[CURRENT]["real"])["p"]
        choice = A.choose(rows, CURRENT, TH)
    else:
        choice = None
    return {"rows": rows, "choice": choice}, units


def robustness(W: World) -> dict:
    """Q5 on LONG: the account and the core alone under each stress, from each entry date, and over each crash."""
    out = {}
    stresses = {"base": {}, "cost2": {"cost_mult": 2}, "cost3": {"cost_mult": 3}, "d2": {"delay": 2}, "tax0": {"tax": 0.0}, "tax225": {"tax": ROB["tax"][1]}}
    for k, kw in stresses.items():
        a, c = acct(W, "long", **kw), acct(W, "long", target=0.0, **{x: v for x, v in kw.items() if x != "delay"})
        sa, sc = W.w.c002.stats(a, W.rf("long")), W.w.c002.stats(c, W.rf("long"))
        out[k] = {"cagr": sa["cagr"], "mdd": sa["max_dd"], "core_cagr": sc["cagr"], "core_mdd": sc["max_dd"], "gap": sa["cagr"] - sc["cagr"]}
    out["entry"] = {}
    for d in ROB["entry_dates"]:
        t = pd.Timestamp(str(d))
        rs = {n: W.w.c002.stats(acct(W, "long", start=t, **spec(n)), W.rf("long")) for n in ("ACCOUNT", "CORE", "SPY")}
        out["entry"][str(t.date())] = {n: {"cagr": r["cagr"], "irr": r["irr"], "mdd": r["max_dd"]} for n, r in rs.items()}
    return out


def crashes(units: dict, era_units: dict | None) -> dict:
    out = {}
    for k, (a, b) in ROB["crashes"].items():
        src, panel = (era_units, "era") if k == "1987" else (units, "long")
        if src is None:
            continue
        out[k] = {n: S.crash_return(src[f"{n}|{panel}"], a, b) for n in ("ACCOUNT", "CORE", "SPY", "QQQ", "60/40") if f"{n}|{panel}" in src}
    return out


def era(W: World) -> tuple[dict, dict]:
    """1968-87, descriptive: the account with the S&P version of LOGVOL (UPRO) and portfolio/005's managed-futures proxy in the core."""
    rows, units = {}, {}
    names = {"ACCOUNT": {}, "ACCOUNT_C3": {"core": {"E:GDE": 0.55, "E:RSST_C3": 0.45}}, "CORE": {"target": 0.0},
             "SPY": spec("SPY"), "60/40": spec("60/40")}
    for n, kw in names.items():
        res = acct(W, "era", **({"core": {"E:GDE": 0.55, "E:RSST": 0.45}} | kw))
        rows[n], units[f"{n}|era"] = metrics(W, res, "era"), res.net.unit
    rows["ACCOUNT"]["p_over_CORE"] = R6.p_over(W.w, units["ACCOUNT|era"], units["CORE|era"])["p"]
    rows["ACCOUNT"]["p_over_SPY"] = R6.p_over(W.w, units["ACCOUNT|era"], units["SPY|era"])["p"]
    return rows, units


def overfit(W: World, reb_units: dict, reb: dict) -> dict:
    """The PBO of the seven configurations (REAL, before tax), the seven gates on the account's excess over the core alone, and the
    deflated Sharpe of the best admissible configuration other than the current rule (its excess over it) at n = 7."""
    keys = list(reb_units)
    mat = np.column_stack([reb_units[k]["real_pre"].pct_change().fillna(0.0).to_numpy() for k in keys])
    p = pbo(mat, META["validation"]["pbo"]["blocks"])
    C17 = W.w.R7.C17
    eq = C17.diff_equity(reb_units[CURRENT]["real_pre"], acct(W, "real", target=0.0, tax=0.0).net.unit)
    rerun = lambda m: C17.diff_equity(acct(W, "real", tax=0.0, cost_mult=m).net.unit, acct(W, "real", target=0.0, tax=0.0, cost_mult=m).net.unit)  # noqa: E731
    cfg = {k: v for k, v in META["validation"].items() if k in GATE_KEYS}
    g = run_gates(eq, config=cfg, seed=SEED, rerun=rerun, pbo_returns=mat)
    rows = reb["rows"]
    pool = [k for k in reb["choice"]["admissible"] if k != CURRENT] or [k for k in rows if k != CURRENT]
    other = max(pool, key=lambda k: rows[k]["long_cagr"])   # the choice rule keeps d5, so its own excess is zero: the best admissible other rule
    d = C17.diff_equity(reb_units[other]["real_pre"], reb_units[CURRENT]["real_pre"]).pct_change().dropna()
    return {"pbo": float(p["pbo"]), "pbo_columns": keys, "gates": {k: bool(v) for k, v in g["passes"].items()},
            "required_passed": int(sum(bool(g["passes"].get(k, False)) for k in REQUIRED)), "required": list(REQUIRED),
            "dsr_p_family": float(g["gates"]["dsr"]["p_value_family"]), "n_family": int(g["gates"]["dsr"]["n_trials_family"]),
            "walk_forward": [int(g["gates"]["walk_forward"]["positive_windows"]), int(g["gates"]["walk_forward"]["n_windows"])],
            "bootstrap_ci": [float(g["gates"]["bootstrap"]["ci_low"]), float(g["gates"]["bootstrap"]["ci_high"])],
            "rebalancing_dsr": {"of": other, "against": CURRENT, "n": META["n_trials"], "p": float(dsr(d, META["n_trials"])["p_value"])}}


def verdicts(s: dict) -> dict:
    pf, rl, mc, rb, ro = s["performance"], s["rolling"]["10"], s["monte_carlo"]["horizons"]["20"], s["rebalancing"], s["robustness"]
    acc = pf["ACCOUNT|long"]
    rows = rb["rows"]
    a, cur, f, g = rows["a_NEVER"], rows[CURRENT], rows["d5_BAND5"], rows["g_SIDE"]
    return {"H1": acc["p_over_CORE"] >= 0.95 and acc["p_over_SPY"] >= 0.95 and acc["cagr"] > pf["CORE|long"]["cagr"] and acc["cagr"] > pf["SPY|long"]["cagr"] and acc["max_dd"] >= FLOOR,
            "H2": rl["account_above"]["CORE"] >= 0.90 and rl["account_above"]["SPY"] >= 0.90,
            "H3": mc["ACCOUNT@1"]["p_dd_below_floor"] <= 0.05 and mc["ACCOUNT@1"]["p_beats_core"] >= 0.80 and mc["ACCOUNT@0"]["p_beats_core"] <= 0.50,
            "H4": rb["choice"]["kept_current"],
            "H5": abs(f["long_cagr"] - g["long_cagr"]) < 0.0030,
            "H6": a["long"]["share_max"] > 0.60 and a["long_dd"] <= cur["long_dd"] - 0.05,
            "H7": all(ro[k]["gap"] > 0 for k in ("cost3", "d2", "tax225")) and all(v["ACCOUNT"]["cagr"] > v["CORE"]["cagr"] for v in ro["entry"].values()),
            "H8": s["overfit"]["dsr_p_family"] > 0.05}


# ---- run ----------------------------------------------------------------------------------------------------------

def main_run() -> tuple[dict, dict]:
    t0 = time.time()
    W = World()
    t0 = tick("world", t0)
    s: dict = {"slug": META["slug"], "seed": SEED, "family": META["family"], "n_trials": META["n_trials"], "proxy": json.loads((RESULTS / "proxy.json").read_text())}
    s["identities"] = identities(W)
    t0 = tick("identities", t0)
    s["performance"], units = performance(W)
    t0 = tick("performance", t0)
    s["era"], era_units = era(W)
    s["crashes"] = crashes(units, era_units)
    t0 = tick("era", t0)
    s["rebalancing"], reb_units = rebalancing(W)
    t0 = tick("rebalancing", t0)
    s["robustness"] = robustness(W)
    t0 = tick("robustness", t0)
    s["overfit"] = overfit(W, reb_units, s["rebalancing"])
    t0 = tick("overfit", t0)
    s["monte_carlo"] = monte_carlo(W)
    t0 = tick("monte carlo", t0)
    s["rolling"] = rolling(W)
    tick("rolling", t0)
    s["hypotheses"] = verdicts(s)
    s = plain(s)
    return s, {"units": units, "era_units": era_units, "reb_units": reb_units}


def smoke() -> None:
    """The identities and one small piece of every block, with timings, to size the full run."""
    t0 = time.time()
    W = World()
    t0 = tick("world", t0)
    identities(W)
    t0 = tick("identities", t0)
    performance(W, names=("ACCOUNT", "SPY"), panels=("long",))
    t0 = tick("performance: 2 accounts on LONG", t0)
    era(W)
    t0 = tick("era", t0)
    rebalancing(W, configs={k: CONFIGS[k] for k in ("c_MONTHLY", "g_SIDE")})
    t0 = tick("rebalancing: 2 configs x 3 runs", t0)
    rolling(W, names=("ACCOUNT", "CORE"), lengths=[10], limit=16)
    t0 = tick("rolling: 32 ten-year windows (pool of 4)", t0)
    monte_carlo(W, horizons=[30], paths=500)
    tick("monte carlo: 30 y, 500 paths", t0)


# ---- tables and figures -------------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "" if x is None else f"{100 * x:.{d}f}%"


def tb(rows: list[dict]) -> str:
    return markdown_table(rows, list(rows[0]))


def tables(s: dict) -> str:
    out = ["# portfolio/007: tables\n", "Generated by `src/run.py` from `results/summary.json`.\n"]
    pf = s["performance"]
    for p in ("long", "real", "intra"):
        out.append(f"\n## Q1: the accounts, {p.upper()}\n")
        out.append(tb([{"account": n, "CAGR": pc(r["cagr"]), "IRR": pc(r["irr"]), "Sharpe": f"{r['sharpe']:.2f}", "Sortino": f"{r['sortino']:.2f}",
                                    "max DD": pc(r["max_dd"]), "worst year": pc(r["worst_year"]), "Ulcer": pc(r["ulcer"]),
                                    "longest underwater (y)": f"{r['longest_days'] / 365.25:.1f}", "time underwater": pc(r["share_of_time"], 0),
                                    "P(account above)": "" if n == "ACCOUNT" else f"{pf[f'ACCOUNT|{p}'][f'p_over_{n}']:.3f}"}
                                   for n in ACCOUNTS for r in [pf[f"{n}|{p}"]]]) + "\n")
    out.append("\n## Era 1968-87 (descriptive: another rule on another index)\n")
    out.append(tb([{"account": n, "CAGR": pc(r["cagr"]), "IRR": pc(r["irr"]), "Sharpe": f"{r['sharpe']:.2f}", "max DD": pc(r["max_dd"]),
                                "worst year": pc(r["worst_year"])} for n, r in s["era"].items()]) + "\n")
    out.append("\n## Q2: rolling windows (fresh account per monthly start; the windows overlap)\n")
    for y, r in s["rolling"].items():
        out.append(f"\n### {y} years: {r['windows']} windows ({r['first']} to {r['last']}), {r['skipped']} skipped\n")
        out.append(tb([{"account": n, "CAGR p5": pc(r["cagr"][n]["p5"]), "median": pc(r["cagr"][n]["p50"]), "p95": pc(r["cagr"][n]["p95"]),
                                    "worst": pc(r["worst_cagr"][n]), "max DD median": pc(r["max_dd"][n]["p50"]), "worst DD": pc(r["worst_dd"][n]),
                                    "account above": pc(r["account_above"].get(n), 0)} for n in ACCOUNTS]) + "\n")
    out.append("\n## Q3: Monte Carlo (same paths for every account)\n")
    for y, h in s["monte_carlo"]["horizons"].items():
        out.append(f"\n### {y} years\n")
        out.append(tb([{"account": k, "P(DD < -55%)": pc(v["p_dd_below_floor"]), "P(beats core)": pc(v["p_beats_core"]), "P(beats SPY)": pc(v["p_beats_spy"]),
                                    "final p5": f"{v['final']['p5']:,.0f}", "final median": f"{v['final']['p50']:,.0f}", "final p95": f"{v['final']['p95']:,.0f}",
                                    "IRR p5": pc(v["irr"]["p5"]), "IRR median": pc(v["irr"]["p50"]), "IRR p95": pc(v["irr"]["p95"])} for k, v in h.items()]) + "\n")
    out.append("\n## Q4: rebalancing\n")
    rb = s["rebalancing"]
    out.append(tb([{"config": k, "CAGR LONG": pc(r["long"]["cagr"], 2), "IRR LONG": pc(r["long"]["irr"], 2), "max DD LONG": pc(r["long"]["max_dd"]),
                                "CAGR REAL": pc(r["real"]["cagr"], 2), "max DD REAL": pc(r["real"]["max_dd"]), "tax paid LONG": f"{r['long']['tax_total']:,.0f}",
                                "turnover/yr": f"{r['long']['turnover']:.2f}", "transfers/yr": f"{r['long']['transfers_year']:.1f}",
                                "share min-max": f"{pc(r['long']['share_min'], 0)}-{pc(r['long']['share_max'], 0)}",
                                "P(above current)": "" if r["p_vs_current"] is None else f"{r['p_vs_current']:.3f}"} for k, r in rb["rows"].items()]) + "\n")
    out.append(f"\nChoice: {json.dumps(rb['choice'])}\n")
    out.append("\n## Q5: robustness (LONG)\n")
    ro = s["robustness"]
    out.append(tb([{"stress": k, "account CAGR": pc(v["cagr"], 2), "account DD": pc(v["mdd"]), "core CAGR": pc(v["core_cagr"], 2), "gap (pp)": f"{100 * v['gap']:+.2f}"}
                               for k, v in ro.items() if k != "entry"]) + "\n")
    out.append(tb([{"entry": d, **{f"{n} CAGR": pc(v[n]["cagr"]) for n in v}, **{f"{n} DD": pc(v[n]["mdd"]) for n in v}} for d, v in ro["entry"].items()]) + "\n")
    out.append(tb([{"crash": k, **{n: pc(x) for n, x in v.items()}} for k, v in s["crashes"].items()]) + "\n")
    o = s["overfit"]
    out.append(f"\n## Overfit\n\nPBO {o['pbo']:.3f} over {len(o['pbo_columns'])} configurations; required gates {o['required_passed']} of {len(o['required'])}: {json.dumps(o['gates'])}; "
               f"DSR p at the family's n ({o['n_family']:,}) {o['dsr_p_family']:.3f}; walk-forward {o['walk_forward']}; bootstrap CI {o['bootstrap_ci']}; "
               f"rebalancing DSR {json.dumps(o['rebalancing_dsr'])}\n")
    out.append(f"\n## Hypotheses\n\n{json.dumps(s['hypotheses'])}\n\n## Identities\n\n{json.dumps(s['identities'])}\n\n## Proxy\n\n{json.dumps(s['proxy'])}\n")
    return "\n".join(out)


def figures(s: dict, art: dict) -> None:
    ASSETS.mkdir(exist_ok=True)
    u = art["units"]
    names = ("ACCOUNT", "CORE", "SPY", "QQQ", "60/40")
    eq = pd.DataFrame({n: u[f"{n}|long"] for n in names})
    sub = "After the single 15% tax, 5 bps, 10k USD + 1k USD a month (time-weighted), LONG 1988-2026"
    charts.save(charts.line(eq, title="The account in use against the core, SPY, QQQ and 60/40", subtitle=sub + ", log scale", log=True, benchmark="SPY", dashes=True),
                ASSETS / "fig01-equity-long.png")
    dd = eq[["ACCOUNT", "CORE", "SPY"]]
    charts.save(charts.line(dd / dd.cummax() - 1, title="Drawdown of the account, the core alone and SPY", subtitle=sub, percent=True, benchmark="SPY", dashes=True),
                ASSETS / "fig02-drawdown-long.png")
    rl = s["rolling"]
    bars = pd.DataFrame({n: [100 * rl[y]["cagr"][n]["p50"] for y in rl] for n in names}, index=[f"{y} y" for y in rl])
    charts.save(charts.bar(bars, title="Median CAGR of the rolling windows, by length", subtitle="A fresh account per monthly start, after tax; the windows overlap",
                           y_title="median CAGR (%)", value_format="{:.1f}"),
                ASSETS / "fig03-rolling-median.png")
    h = s["monte_carlo"]["horizons"]["20"]
    pts = pd.DataFrame({k: [100 * v["irr"][q] for q in ("p5", "p50", "p95")] for k, v in h.items()}, index=["5th percentile", "median", "95th percentile"]).T
    charts.save(charts.bar(pts, title="Investor IRR after 20 bootstrapped years", subtitle="The same 5,000 paths for every account; 10k USD + 1k USD a month; ACCOUNT@e = the slice keeping e of its edge",
                           y_title="IRR (% a year)", value_format="{:.0f}"), ASSETS / "fig04-mc-irr-20y.png")
    rb = s["rebalancing"]["rows"]
    sc = pd.DataFrame([{"config": k.split("_")[0], "max drawdown (%)": 100 * r["long"]["max_dd"], "CAGR (%)": 100 * r["long"]["cagr"]} for k, r in rb.items()
                       if k in s["rebalancing"]["choice"]["admissible"]])
    charts.save(charts.scatter(sc, x="max drawdown (%)", y="CAGR (%)", label="config", title="The admissible rebalancing rules: CAGR against maximum drawdown (LONG)",
                               subtitle="After tax; d5 is the rule in use; a and e (never sell, -50%) are off the chart"), ASSETS / "fig05-rebalancing.png")
    ee = pd.DataFrame({n: art["era_units"][f"{n}|era"] for n in ("ACCOUNT", "CORE", "SPY", "60/40")})
    charts.save(charts.line(ee, title="1968-87: the account with LOGVOL on the S&P 500 and the proxy core", subtitle="Descriptive only: another rule on another index; log scale",
                            log=True, benchmark="SPY", dashes=True), ASSETS / "fig06-era.png")


def write(s: dict, art: dict | None) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    (RESULTS / "tables.md").write_text(tables(s))
    if art is not None:
        try:
            figures(s, art)
        except Exception as e:     # kaleido needs Chrome: the numbers are written either way
            print(f"figures skipped: {e}", file=sys.stderr)


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        smoke()
    elif "--tables" in sys.argv:
        (RESULTS / "tables.md").write_text(tables(json.loads((RESULTS / "summary.json").read_text())))
    else:
        s, art = main_run()
        write(s, art)
        print(json.dumps({"hypotheses": s["hypotheses"], "choice": s["rebalancing"]["choice"]}, indent=1))
