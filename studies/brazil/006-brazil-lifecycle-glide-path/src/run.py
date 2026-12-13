"""Study brazil/006: Brazilian fixed income in the glide path of a life cycle, against 100% global equity.

`uv run python studies/brazil/006-brazil-lifecycle-glide-path/src/run.py [--workers N]` writes results/ and assets/ and
prints the verdicts; `--tables` rebuilds results/tables.md from the written summary with no run; `--quick` is a smoke
run with few paths and plans that writes to results_quick/ and its own cache. Windows, grid, scenarios, seeds, bars and
the family come from meta.yaml, written before the first run. Nothing here writes to the database. Every simulated batch
is kept under `$OQ_STUDY_CACHE` (default ~/.cache/open-quant)/brazil-006/<hash of meta, code and engine>/, so a run
that stops resumes, and a second run only rebuilds the results. The full run takes about 30 minutes on 22 processes
(9 GB at the peak).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_tools.report import charts  # noqa: E402
from oq_tools.report.tables import markdown_table  # noqa: E402
from oq_tools.retirement import brl_lifecycle, brl_scenarios  # noqa: E402
from oq_tools.validation import power, trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402

META, STUDY, BARS, CONFIGS = C.META, C.STUDY, C.BARS, C.CONFIGS
SCEN, SEL, WIN, OOS = META["scenarios"], META["selection"], META["windows"], META["oos"]
MAIN = (str(WIN["main"]["start"]), str(WIN["main"]["end"]))
SEEDS = SEL["report"]["seeds"]
CENTRALS = list(C.CENTRALS)
SHARES = CONFIGS["allocation_line"]
SURVIVORS = 300
RATES = SCEN["sweep_real_rate"]
STATS = ("m1", "m2", "income_p50", "wealth_p10", "wealth_p50", "final_p10", "ruin_share", "ruin_year_median",
         "bond_short_years")
FIGURES = ("fig01-equity-line", "fig02-grid-c5", "fig03-grid-c35", "fig04-turning-point", "fig05-sensitivity",
           "fig06-windows", "fig07-income", "fig08-wealth", "fig09-out-of-sample")


class Run:
    """The size of a run and where it writes. `quick` shrinks paths and the grid: a smoke test, never a result."""

    def __init__(self, workers: int, quick: bool) -> None:
        self.workers, self.quick = workers, quick
        self.batch_rows = META["execution_resources"]["batch_rows"]
        self.cache = Path()
        self.results = STUDY / ("results_quick" if quick else "results")
        self.assets = self.results / "assets" if quick else STUDY / "assets"
        self.seeds = SEEDS[:2] if quick else SEEDS
        self.thin = 301 if quick else 1          # quick keeps one plan in `thin` of the grid (odd: both horizons stay)
        self.t0 = time.time()

    def paths_of(self, n: int) -> int:
        return max(n // 50, 100) if self.quick else n

    def log(self, message: str) -> None:
        print(f"[{time.time() - self.t0:6.0f}s] {message}", flush=True)

    def simulate(self, tag: str, d: pd.DataFrame, plans: list[dict], *, n: int, seed: int, window: tuple = MAIN,
                 premises: dict | None = None, block: int = 12, circular: bool = True, params: dict | None = None,
                 per_path: bool = False) -> pd.DataFrame:
        """`run_plans` over `n` paths of the history of `window` under `premises`, drawn only if something is not
        cached yet. The cache key holds everything that decides the paths and the engine's parameters."""
        params = params or C.PARAMS
        assets = sorted(needed(plans))
        spec = json.dumps([str(window[0]), str(window[1]), premises, block, circular, n, seed, assets], sort_keys=True)
        folder = f"{tag}-{hashlib.sha1(spec.encode()).hexdigest()[:10]}".replace(" ", "_")
        key = hashlib.sha1(json.dumps([[C.plan_id(p) for p in plans], params, per_path], sort_keys=True).encode())
        file = self.cache / "sets" / f"{folder}-{key.hexdigest()}.pkl"
        if file.exists():
            return pd.read_pickle(file)
        paths = C.paths(C.window(d, *window), premises, n, seed, block=block, circular=circular, assets=assets)
        out = C.run_plans(paths, plans, params=params, workers=self.workers, batch_rows=self.batch_rows,
                          per_path=per_path, cache=self.cache / "batches" / folder)
        file.parent.mkdir(parents=True, exist_ok=True)
        out.to_pickle(file.with_suffix(".tmp"))
        file.with_suffix(".tmp").replace(file)
        return out


def plain(x):
    """JSON-safe copy: numpy scalars to python, NaN to null, dates and periods to text."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set, frozenset, np.ndarray)):
        return [plain(v) for v in x]
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else float(x)
    if isinstance(x, pd.Period):
        return str(x)
    if isinstance(x, (pd.Timestamp, datetime.date)):
        return x.isoformat()[:10]
    return x


def needed(plans: list[dict]) -> set[str]:
    return {n for p in plans for k in ("equity", "bonds_acc", "bonds_ret") for n in p.get(k, p["bonds_acc"])}


def unique(plans: list[dict]) -> list[dict]:
    return list({C.plan_id(p): p for p in plans}.values())


# ---- scenarios ---------------------------------------------------------------------------------------------

def scenario_set() -> dict[str, dict]:
    """{name: params (None: the history as it was), window, block} of every reported scenario."""
    full = MAIN
    since = {"2002-01": (str(WIN["no_cdi_proxy"]["start"]), MAIN[1]), "2003-10": (str(WIN["all_real"]["start"]), MAIN[1])}
    one = lambda params, window=full, block=SCEN["bootstrap"]["block"]: {"params": params, "window": window,  # noqa: E731
                                                                         "block": block}
    out = {c: one(dict(C.CENTRALS[c])) for c in CENTRALS}
    for c in CENTRALS:
        for key, values in SCEN["sensitivity"].items():
            if c != CENTRALS[0] and key == "real_rate":
                continue                                        # the same premises as around C5
            for v in values:
                out[f"{c} {key}={v:g}"] = one({**C.CENTRALS[c], key: v})
    for name, over in SCEN["stresses"].items():
        out[name] = one({**C.CENTRALS["C5"], **over})
    out["C5 real_rate=0.03 bond_premium=0"] = one({**C.CENTRALS["C5"], "real_rate": 0.03, "bond_premium": 0.0})
    out["A"] = one(None)
    for tag, window in since.items():
        out[f"A {tag}"] = one(None, window)
        out[f"C5 {tag}"] = one(dict(C.CENTRALS["C5"]), window)
    for c in CENTRALS:
        for block in SCEN["bootstrap"]["robustness_blocks"]:
            out[f"{c} block {block}"] = one(dict(C.CENTRALS[c]), block=block)
    for rate in RATES:
        if sweep_name(rate) not in out:
            out[sweep_name(rate)] = one({**C.CENTRALS["C5"], "real_rate": rate})
    return out


def sweep_name(rate: float) -> str:
    """The scenario that holds the sweep point `rate`."""
    if rate == C.CENTRALS["C5"]["real_rate"]:
        return "C5"
    if rate == C.CENTRALS["C35"]["real_rate"]:
        return "C35"
    return f"C5 real_rate={rate:g}"


def measure(run: Run, d: pd.DataFrame, name: str, scenario: dict, plans: list[dict], *, params: dict | None = None,
            tag: str = "") -> dict[str, dict]:
    """{plan id: mean over the report seeds of each metric, m1_sd across them, m1 by seed}."""
    n = run.paths_of(SEL["report"]["paths"])
    frames = [run.simulate(f"{name}-{seed}{tag}", d, plans, n=n, seed=seed, window=scenario["window"],
                           premises=scenario["params"], block=scenario["block"], params=params) for seed in run.seeds]
    out = {}
    for i, plan in enumerate(plans):
        m1 = np.array([f.m1[i] for f in frames], float)
        row = {k: float(np.mean([f[k][i] for f in frames])) for k in STATS if k != "ruin_year_median"}
        years = [f.ruin_year_median[i] for f in frames if not np.isnan(f.ruin_year_median[i])]
        row["ruin_year_median"] = float(np.mean(years)) if years else np.nan
        out[C.plan_id(plan)] = {**row, "m1_sd": float(m1.std(ddof=1)), "m1_seeds": [float(x) for x in m1]}
    return out


# ---- blocks ------------------------------------------------------------------------------------------------

def data_block(raw: dict, d: pd.DataFrame) -> dict:
    proxies = {}
    for c in [c for c in d.columns if c.endswith("_proxy") and d[c].any()]:
        m = d.index[d[c]]
        proxies[c[:-6]] = {"months": len(m), "first": m[0], "last": m[-1]}
    halves = WIN["halves"]
    expo = {}
    for tag, (a, b) in {"full": MAIN, "first": halves["first"], "second": halves["second"],
                        "2003-10": (str(WIN["all_real"]["start"]), MAIN[1])}.items():
        betas, alpha = brl_scenarios.exposures(C.window(d, a, b), C.SPECS)
        expo[tag] = {n: {**betas.loc[n].to_dict(), "alpha": float(alpha[n])} for n in betas.index}
    R, names = brl_scenarios.matrix(d, C.RF, C.SPECS)
    ipca = np.log1p(R[:, -1])
    real = {}
    for tag, params in {"history": None, **C.CENTRALS}.items():
        x = np.log1p(R) if params is None else np.log1p(R) + brl_scenarios.shifts(d, C.RF, C.SPECS, params)
        real[tag] = {n: float(np.expm1((x[:, i] - ipca).mean() * 12)) for i, n in enumerate(names[:-2])}
    vol = {n: float(np.log1p(R[:, i]).std() * np.sqrt(12)) for i, n in enumerate(names[:-2])}
    return {"months": len(d), "first": d.index[0], "last": d.index[-1], "proxies": proxies, "exposures": expo,
            "implied_real": real, "vol": vol, "synthetic_fit": C.synthetic_fit(raw),
            "synthetic_fit_kmlm_only": C.synthetic_fit({**raw, "sim": {**raw["sim"], "DBMFSIM": raw["sim"]["KMLMSIM"]}}),
            "ptax": {"start": float(raw["ptax"].loc[:str(d.index[0] - 1)].iloc[-1]),
                     "end": float(raw["ptax"].loc[:str(d.index[-1])].iloc[-1])}}


def parity_block(run: Run, d: pd.DataFrame) -> dict:
    """H1: section 2 of the legacy review in legacy mode (not circular, seed 42, the legacy engine behaviour)."""
    h1 = BARS["h1"]
    champion = {"equity": C.MIXES["45 RSST / 55 GDE"], "bonds_acc": {"IMAB5P": 1.0}, "bonds_ret": {"IMAB5P": 1.0},
                "equity_acc": 0.4, "equity_ret": 0.4, "glide_years": 0, "rebalance": "R4", "acc_years": 30,
                "ret_years": 30}
    n = run.paths_of(10_000)
    rows = {}
    for name, row in h1["rows"].items():
        plans = [C.allocation(champion, C.MIXES[row["mix"]], w) for w in h1["weights"]]
        spec = row["scenario"]
        start = str(WIN["legacy_history_2003"]["start"]) if spec == "history_2003" else MAIN[0]
        params = None if str(spec).startswith("history") else {**C.CENTRALS["C5"], **(spec if isinstance(spec, dict) else {})}
        out = run.simulate(f"parity-{name}", d, plans, n=n, seed=42, window=(start, MAIN[1]), premises=params,
                           circular=False, params=C.PARITY_PARAMS)
        rows[name] = {"values": [float(x) / 1000 for x in out.m1], "legacy": row["values"], "weights": h1["weights"],
                      "mix": row["mix"]}
    return rows


def bridge_block(run: Run, d: pd.DataFrame) -> dict:
    """From the legacy central table to the rebuilt one, one change at a time (added after the first run; no bar):
    circular blocks, the CDI leftover fix, no offset of bond losses, the report seeds."""
    row = BARS["h1"]["rows"]["central_4555"]
    champion = {"equity": C.MIXES[row["mix"]], "bonds_acc": {"IMAB5P": 1.0}, "bonds_ret": {"IMAB5P": 1.0},
                "equity_acc": 0.4, "equity_ret": 0.4, "glide_years": 0, "rebalance": "R4", "acc_years": 30,
                "ret_years": 30}
    plans = [C.allocation(champion, champion["equity"], w) for w in BARS["h1"]["weights"]]
    n = run.paths_of(10_000)
    steps = {"legacy": (False, [42], C.PARITY_PARAMS),
             "circular blocks": (True, [42], C.PARITY_PARAMS),
             "CDI leftover kept": (True, [42], {**C.PARITY_PARAMS, "reinvest_cdi_leftover": True}),
             "no offset of bond losses": (True, [42], C.PARAMS),
             "report seeds": (True, run.seeds, C.PARAMS)}
    out = {}
    for name, (circular, seeds, params) in steps.items():
        m1 = [run.simulate(f"bridge-{seed}", d, plans, n=n, seed=seed, premises=C.CENTRALS["C5"], circular=circular,
                           params=params).m1.to_numpy() for seed in seeds]
        out[name] = [float(x) / 1000 for x in np.mean(m1, axis=0)]
    sd = [float(x) / 1000 for x in np.std(m1, axis=0, ddof=1)]      # the last step is the only one with several seeds
    return {"weights": BARS["h1"]["weights"], "steps": out, "report_seeds_sd": sd}


def screening_block(run: Run, d: pd.DataFrame, window: tuple, params: dict | None, seed: int, tag: str) -> dict:
    cfg = CONFIGS["screening"]
    h = C.window(d, *window)
    names = list(C.MIXES)
    plans = [C.reference_plan(C.MIXES[x]) for x in names]
    n = run.paths_of(cfg["paths"])
    res = run.simulate(f"screen-{tag}", d, plans, n=n, seed=seed, window=window, premises=params)
    table = {}
    ipca, cdi, imab5 = (h[c].to_numpy() for c in ("ipca", "cdi", "IMAB5"))
    for i, name in enumerate(names):
        rv = sum(w * h[a].to_numpy() for a, w in C.MIXES[name].items())      # rebalanced monthly, gross of tax
        table[name] = {"m1": float(res.m1[i]), "m2": float(res.m2[i]),
                       "history_100": C.history_metrics(rv, ipca, cdi),
                       "history_50": C.history_metrics(0.5 * rv + 0.5 * imab5, ipca, cdi)}
    order = sorted(names, key=lambda x: -table[x]["m1"])
    best = [x for x in order if x not in cfg["always"]][:cfg["select"]]
    keep = set(best) | set(cfg["always"])
    return {"table": table, "selected": [x for x in order if x in keep]}


def selection(run: Run, d: pd.DataFrame, window: tuple, scenarios: dict, grid: list[dict], seeds: tuple,
              tag: str) -> dict:
    """Stage 1 (few paths, the whole grid) and stage 2 (the survivors) of each scenario of `scenarios`
    ({name: params}) on the history of `window`."""
    out = {}
    for name, premises in scenarios.items():
        n1, n2 = run.paths_of(SEL["stage1"]["paths"]), run.paths_of(SEL["stage2"]["paths"])
        first = run.simulate(f"stage1-{tag}-{name}", d, grid, n=n1, seed=seeds[0], window=window, premises=premises)
        keep: dict[str, dict] = {}
        for horizon in sorted({p["acc_years"] for p in grid}):
            ids = np.array([i for i, p in enumerate(grid) if p["acc_years"] == horizon])
            best = ids[np.argsort(-first.m1.to_numpy()[ids], kind="stable")][:SURVIVORS]
            all_eq = [i for i in ids if grid[i]["equity_acc"] == 1.0 and grid[i]["equity_ret"] == 1.0]
            for i in [*best, *all_eq]:
                keep[C.plan_id(grid[i])] = grid[i]
        plans = list(keep.values())
        second = run.simulate(f"stage2-{tag}-{name}", d, plans, n=n2, seed=seeds[1], window=window, premises=premises)
        run.log(f"selection {tag} {name}: {len(grid)} plans, {len(plans)} survivors")
        out[name] = {"stage1": first, "plans": plans, "stage2": second.assign(id=[C.plan_id(p) for p in plans],
                                                                             acc_years=[p["acc_years"] for p in plans])}
    return out


def champion_of(sel: dict, horizon: int) -> dict:
    s = sel["stage2"]
    s = s[s.acc_years == horizon]
    return sel["plans"][int(s.m1.idxmax())]


def stage1_cells(grid: list[dict], sel: dict) -> pd.DataFrame:
    """Best stage-1 M1 by central, horizon, equity mix and the two equity shares."""
    base = pd.DataFrame([C.plan_row(p) for p in grid])
    out = []
    for c, s in sel.items():
        t = base.assign(central=c, m1=s["stage1"].m1.to_numpy())
        out.append(t.groupby(["central", "acc_years", "rv", "equity_acc", "equity_ret"], as_index=False).m1.max())
    return pd.concat(out, ignore_index=True)


def cells_block(run: Run, d: pd.DataFrame, scen: dict, grid: list[dict], sel: dict) -> dict:
    """The heatmaps: the best stage-1 plan of each pair of equity shares (30+30), measured on the report seeds."""
    out = {}
    for c, stage in sel.items():
        m1 = stage["stage1"].m1.to_numpy()
        best: dict[tuple, int] = {}
        for i, plan in enumerate(grid):
            key = plan["equity_acc"], plan["equity_ret"]
            if plan["acc_years"] == 30 and (key not in best or m1[i] > m1[best[key]]):
                best[key] = i
        plans = [grid[i] for _, i in sorted(best.items())]
        table = measure(run, d, c, scen[c], plans, tag="-cells")
        out[c] = [{"equity_acc": p["equity_acc"], "equity_ret": p["equity_ret"], "id": C.plan_id(p),
                   "m1": table[C.plan_id(p)]["m1"], "m1_sd": table[C.plan_id(p)]["m1_sd"]} for p in plans]
    return out


def rule_medians(grid: list[dict], sel: dict) -> dict:
    rules = np.array([p["rebalance"] for p in grid])
    return {c: {r: float(np.median(s["stage1"].m1.to_numpy()[rules == r])) for r in CONFIGS["rules"]}
            for c, s in sel.items()}


def plan_sets(sel: dict) -> tuple[dict, list[dict]]:
    """The champions by (central, horizon), and the plans every scenario measures."""
    champs = {(c, h): champion_of(sel[c], h) for c in CENTRALS for h, _ in CONFIGS["horizons"]}
    roles: dict[str, dict] = {}
    for (c, h), p in champs.items():
        roles[f"champion {c} {h}+30"] = p
        roles[f"rv100 {c} {h}+30"] = C.all_equity(p, p["equity"])
    top = champs["C5", 30]
    for mix in ("SP", "VT"):
        roles[f"{mix.lower()}100 C5 30+30"] = C.all_equity(top, C.MIXES[mix])
    for share in SHARES:
        roles[f"line rv {share:g}"] = C.allocation(top, top["equity"], share)
        roles[f"line sp {share:g}"] = C.allocation(top, C.MIXES["SP"], share)
    for rule in CONFIGS["rules"]:
        roles[f"rule {rule}"] = C.canonical({**top, "rebalance": rule})
    return roles, unique(list(roles.values()))


def ratio(table: dict, a: str, b: str) -> float:
    return table[a]["m1"] / table[b]["m1"]


def line_ratio(table: dict, ids: dict, extra: str | None = None) -> float:
    """The best M1 with fixed income (the constant allocations below 100%, and `extra`) over the 100% one."""
    with_bonds = [table[ids[f"line rv {s:g}"]]["m1"] for s in SHARES if s < 1]
    if extra:
        with_bonds.append(table[ids[extra]]["m1"])
    return max(with_bonds) / table[ids[f"line rv {1.0:g}"]]["m1"]


def region_block(run: Run, sel: dict, report: dict, ids: dict) -> tuple[dict, dict]:
    """Members of the region of each (central, horizon) and the plans to measure for each central."""
    out, extra = {}, {c: [] for c in CENTRALS}
    for c in CENTRALS:
        s = sel[c]["stage2"]
        for h, _ in CONFIGS["horizons"]:
            champ = ids[f"champion {c} {h}+30"]
            mine = s[s.acc_years == h]
            best = float(mine.m1.max())
            sd = report[c][champ]["m1_sd"]
            members = C.region(mine, best, sd)
            plans = [sel[c]["plans"][i] for i in members.index]
            rows = pd.DataFrame([C.plan_row(p) for p in plans])
            out[f"{c} {h}+30"] = {
                "size": len(plans), "sd": sd, "champion_stage2_m1": best, "members": [C.plan_id(p) for p in plans],
                "composition": {k: rows[k].value_counts().to_dict() for k in
                                ("rv", "bonds_acc", "bonds_ret", "equity_acc", "equity_ret", "glide_years", "rule")},
                "equity_acc": [float(rows.equity_acc.min()), float(rows.equity_acc.max())],
                "equity_ret": [float(rows.equity_ret.min()), float(rows.equity_ret.max())]}
            extra[c] += plans
    ranked = sel["C5"]["stage2"]
    ranked = ranked[ranked.acc_years == 30].sort_values("m1", ascending=False, kind="stable").head(BARS["h9"]["rank"])
    top20 = [sel["C5"]["plans"][i] for i in ranked.index]
    extra["C5"] += top20
    out["top20_C5_30"] = [C.plan_id(p) for p in top20]
    return out, {c: unique(v) for c, v in extra.items()}


def extras_block(run: Run, d: pd.DataFrame, scen: dict, roles: dict, extra: dict) -> dict:
    """Costs, withdrawal rates, the fixed real withdrawal, the paired rules: in the centrals."""
    out: dict = {"costs": {}, "withdrawal_rate": {}, "fixed_real": {}}
    named = [p for k, p in roles.items() if k.startswith(("champion", "rv100", "sp100", "vt100"))]
    for c in CENTRALS:
        members = [p for p in extra[c]]
        for mult in META["costs"]["stress"]:
            params = {**C.PARAMS, "fx_cost_out": mult * C.PARAMS["fx_cost_out"],
                      "fx_cost_in": mult * C.PARAMS["fx_cost_in"]}
            table = measure(run, d, c, scen[c], unique(named + members), params=params, tag=f"-cost{mult}")
            out["costs"][f"{c} x{mult}"] = table
        rated = [{**p, "withdrawal_rate": w} for p in members for w in (0.03, 0.035, 0.045, 0.05)]
        out["withdrawal_rate"][c] = measure(run, d, c, scen[c], unique(rated), tag="-wr")
        fixed = [{**p, "withdrawal": "fixed_real"} for k, p in roles.items() if k.startswith(("champion", "rv100", "line"))]
        out["fixed_real"][c] = measure(run, d, c, scen[c], unique(fixed), tag="-fixed")
        run.log(f"costs, withdrawal rates and fixed withdrawal in {c}")
    n = run.paths_of(SEL["report"]["paths"])
    pair = [roles["rule R2"], roles["rule R1"]]
    shares = []
    for seed in run.seeds:
        r = run.simulate(f"paired-{seed}", d, pair, n=n, seed=seed, window=scen["C5"]["window"],
                         premises=scen["C5"]["params"], per_path=True)
        shares.append(float(np.mean(r.income_mean[0] > r.income_mean[1])))
    out["paired"] = {"share_r2_beats_r1": float(np.mean(shares)), "by_seed": shares}
    return out


def fans_block(run: Run, d: pd.DataFrame, scen: dict, roles: dict) -> dict:
    """Percentiles of real net wealth and of real income by year in C5, one report seed."""
    n = run.paths_of(SEL["report"]["paths"])
    out = {}
    names_of = {"champion": "champion C5 30+30", "same equity at 100%": "rv100 C5 30+30", "S&P 500 at 100%": "sp100 C5 30+30"}
    for label, role in names_of.items():
        plan = roles[role]
        R, cdi, ipca, names = C.paths(C.window(d, *scen["C5"]["window"]), scen["C5"]["params"], n, run.seeds[0],
                                      assets=needed([plan]))
        o = brl_lifecycle.simulate(R, cdi, ipca, names, [plan], C.PARAMS, keep_paths=True, dtype=np.float32)
        wealth = o["net_wealth"] / o["deflator"]
        q = [5, 10, 25, 50, 75, 95]
        out[label] = {"percentiles": q,
                      "wealth": np.percentile(wealth[11::12], q, axis=1).T,
                      "income": np.percentile(o["income_real"], q, axis=1).T}
    return out


def rolling_block(run: Run, d: pd.DataFrame, roles: dict) -> tuple[dict, pd.DataFrame]:
    """H11 and the retirement windows: the history in sequence, one account per start month."""
    champ, rv = roles["champion C5 30+30"], roles["rv100 C5 30+30"]
    cond = d[["selic_real12", "fx_real", "cape"]].set_axis(d.index.astype(str))
    real_from = str(WIN["all_real"]["start"])
    out: dict = {"accumulation": {}, "accumulation_from_2003_10": {}, "retirement": {}}
    rows = []
    for years in WIN["rolling"]["horizons_years"]:
        plans = [{**p, "acc_years": years, "ret_years": 0, "glide_years": min(p["glide_years"], years),
                  "rebalance": "R1"} for p in (champ, rv)]
        R, cdi, ipca, names, starts = C.historical_paths(d, 12 * years, assets=needed(plans))
        res = C.run_plans((R, cdi, ipca, names), plans, batch_rows=run.batch_rows, per_path=True)
        index = starts.astype(str)
        a, b = pd.Series(res.wealth[0], index), pd.Series(res.wealth[1], index)
        out["accumulation"][str(years)] = C.advantage(a, b, cond)
        out["accumulation_from_2003_10"][str(years)] = C.advantage(a[a.index >= real_from], b[b.index >= real_from], cond)
        rows += [{"years": years, "start": s, "champion": float(a[s]), "rv100": float(b[s]),
                  "log_diff": float(np.log(a[s] / b[s])), **{k: float(cond.at[s, k]) for k in cond.columns}}
                 for s in index]
        lc = {**C.PARAMS, "initial": 100.0, "monthly": 0.0}
        retired = [C.canonical({**p, "bonds_acc": p["bonds_ret"], "equity_acc": p["equity_ret"], "acc_years": 0,
                                "ret_years": years, "glide_years": 0, "rebalance": rule})
                   for rule in CONFIGS["rules"] for p in (champ, rv)]
        R, cdi, ipca, names, _ = C.historical_paths(d, 12 * years, assets=needed(retired))
        res = C.run_plans((R, cdi, ipca, names), retired, params=lc, batch_rows=run.batch_rows, per_path=True)
        table = {}
        for k, rule in enumerate(CONFIGS["rules"]):
            i, j = 2 * k, 2 * k + 1
            table[rule] = {"champion_income_p10": float(np.percentile(res.income_mean[i], 10)),
                           "rv100_income_p10": float(np.percentile(res.income_mean[j], 10)),
                           "champion_worst_year": float(np.min(res.income_min[i])),
                           "rv100_worst_year": float(np.min(res.income_min[j])),
                           "champion_wins": float(np.mean(res.income_mean[i] > res.income_mean[j]))}
        out["retirement"][str(years)] = table
    return out, pd.DataFrame(rows)


def oos_block(run: Run, d: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """H8: the whole selection inside each half on its own history, with no shift of the means."""
    halves, seeds = {k: tuple(v) for k, v in WIN["halves"].items()}, OOS["seeds"]
    screens = {k: screening_block(run, d, w, None, seeds["screening"], f"oos-{k}") for k, w in halves.items()}
    rvs = {x: C.MIXES[x] for x in screens["first"]["selected"]}
    grid = C.plan_grid(rvs, horizons=[[30, 30]])[::run.thin]
    run.log(f"out of sample: {len(grid)} plans of {list(rvs)}")
    first = selection(run, d, halves["first"], {"history": None}, grid, (seeds["stage1"], seeds["stage2"]), "oos-first")
    champ = champion_of(first["history"], 30)
    rv = C.all_equity(champ, champ["equity"])
    second = selection(run, d, halves["second"], {"history": None}, grid, (seeds["stage1"], seeds["stage2"]),
                       "oos-second")
    a, b = first["history"], second["history"]
    m1 = {k: s["history"]["stage2"].set_index("id").m1 for k, s in (("first", first), ("second", second))}
    s1 = pd.DataFrame({"first": a["stage1"].m1.to_numpy(), "second": b["stage1"].m1.to_numpy()})
    # the first half's champion and its equity at 100%, measured on the stage-2 paths of each half
    pair, n2, ratios = [champ, rv], run.paths_of(SEL["stage2"]["paths"]), {}
    for half, window in halves.items():
        res = run.simulate(f"oos-{half}-champion", d, pair, n=n2, seed=seeds["stage2"], window=window)
        ratios[half] = float(res.m1[0] / res.m1[1])
    n = OOS["top"]
    tops = {k: v.nlargest(n) for k, v in m1.items()}
    out = {"selected_first": screens["first"]["selected"], "selected_second": screens["second"]["selected"],
           "plans": len(grid), "overlap": C.top_overlap(m1["first"], m1["second"], n),
           "spearman": float(s1["first"].rank().corr(s1["second"].rank())), "champion_first": C.plan_id(champ),
           "champion_second": C.plan_id(champion_of(b, 30)),
           "ratio": ratios,
           "top_region": {k: {"equity_acc": float(np.median([p["equity_acc"] for p in grid if C.plan_id(p) in t.index])),
                              "equity_ret": float(np.median([p["equity_ret"] for p in grid if C.plan_id(p) in t.index])),
                              "rv": pd.Series([C.mix_name(p["equity"]) for p in grid if C.plan_id(p) in t.index]).value_counts().to_dict(),
                              "bonds": pd.Series([C.bonds_name(p["bonds_acc"]) for p in grid if C.plan_id(p) in t.index]).value_counts().to_dict()}
                          for k, t in tops.items()}}
    # each half's stage-1 M1 and rank of every plan: the figure and the csv read the first half's best
    table = s1.assign(id=[C.plan_id(p) for p in grid], rank_first=s1["first"].rank(ascending=False),
                      rank_second=s1["second"].rank(ascending=False))
    keep = table[(table.rank_first <= 500) | (table.rank_second <= 500)].sort_values("rank_first")
    return out, keep[["id", "first", "second", "rank_first", "rank_second"]]


def gates_block(run: Run, d: pd.DataFrame, roles: dict, screen_selected: list[str]) -> dict:
    champ = roles["champion C5 30+30"]
    cost = C.PARAMS["fx_cost_out"]
    bonds, equity = champ.get("bonds_ret", champ["bonds_acc"]), champ["equity"]
    plan_w = C.mix_weights(equity, bonds, champ["equity_ret"])
    rv_w = C.mix_weights(equity, bonds, 1.0)

    def excess(mult: float = 1.0) -> pd.Series:
        a, b = (C.account_curve(d, w, cost * mult) for w in (plan_w, rv_w))
        return (1.0 + (a.pct_change() - b.pct_change()).fillna(0.0)).cumprod()

    matrix = {}
    for name in screen_selected:
        for rf in C.RF:
            for share in SHARES:
                w = C.mix_weights(C.MIXES[name], {rf: 1.0}, share)
                matrix.setdefault(tuple(sorted(w.items())), w)
    matrix = list(matrix.values())[::(20 if run.quick else 1)]
    returns = np.column_stack([C.account_curve(d, w, cost).pct_change().dropna().to_numpy() for w in matrix])
    run.log(f"gates: {returns.shape[1]} constant allocations")
    cfg = {k: v for k, v in META["validation"].items() if isinstance(v, dict)}
    curve = excess()
    g = run_gates(curve, config=cfg, rerun=excess, pbo_returns=returns, seed=META["seed"])
    r = curve.pct_change().dropna()
    return {"passed_required": int(sum(g["passes"].get(x, False) for x in REQUIRED)), "passes": g["passes"],
            "detail": g["gates"], "final": float(curve.iloc[-1]), "excess_cagr": float(curve.iloc[-1] ** (12 / len(r)) - 1),
            "sharpe_monthly_x_sqrt12": float(r.mean() / r.std(ddof=1) * np.sqrt(12)), "plan_weights": plan_w,
            "n_allocations": returns.shape[1]}


# ---- summary -----------------------------------------------------------------------------------------------

def build_summary(run: Run) -> tuple[dict, dict]:
    raw = C.load_raw()
    d = C.build(raw)
    data_digest = hashlib.sha1(pd.util.hash_pandas_object(d).to_numpy().tobytes()).hexdigest()
    run.cache = C.cache_root(data_digest + ("quick" if run.quick else ""))
    data = data_block(raw, d)
    run.log(f"matrix {d.index[0]}..{d.index[-1]}; cache {run.cache}")
    parity = parity_block(run, d)
    bridge = bridge_block(run, d)
    run.log("legacy parity")
    screen = screening_block(run, d, MAIN, C.CENTRALS["C5"], SEL["screening_seed"], "main")
    run.log(f"screening: {', '.join(screen['selected'])}")
    grid = C.plan_grid({x: C.MIXES[x] for x in screen["selected"]})
    distinct = len(grid)
    grid = grid[::run.thin]
    run.log(f"grid: {distinct} distinct plans")
    sel = selection(run, d, MAIN, C.CENTRALS, grid, (SEL["stage1"]["seed"], SEL["stage2"]["seed"]), "main")
    cells = stage1_cells(grid, sel)
    stage2 = pd.concat([pd.DataFrame([C.plan_row(p) for p in s["plans"]]).assign(
        central=c, id=s["stage2"].id, m1=s["stage2"].m1, m2=s["stage2"].m2, income_p50=s["stage2"].income_p50)
        for c, s in sel.items()], ignore_index=True)

    roles, core_plans = plan_sets(sel)
    ids = {k: C.plan_id(p) for k, p in roles.items()}
    scen = scenario_set()
    report = {}
    for name, s in scen.items():
        report[name] = measure(run, d, name, s, core_plans)
        run.log(f"scenario {name}")
    region, extra = region_block(run, sel, report, ids)
    for c in CENTRALS:
        report[c] |= measure(run, d, c, scen[c], extra[c], tag="-region")
        run.log(f"region of {c}: {len(extra[c])} plans")
    heat = cells_block(run, d, scen, grid, sel)
    run.log("heatmap cells")
    extras = extras_block(run, d, scen, roles, extra)
    fans = fans_block(run, d, scen, roles)
    rolling, windows = rolling_block(run, d, roles)
    run.log("historical windows")
    oos, oos_table = oos_block(run, d)
    gates = gates_block(run, d, roles, screen["selected"])

    # the parts of the verdicts
    top, rv = ids["champion C5 30+30"], ids["rv100 C5 30+30"]
    low, low_rv = ids["champion C35 30+30"], ids["rv100 C35 30+30"]
    sweep = {"rates": RATES, "ratios": [line_ratio(report[sweep_name(r)], ids) for r in RATES]}
    sweep["breakeven"] = C.breakeven(sweep["rates"], sweep["ratios"])
    # added after the first run (no bar): the champion itself against its equity mix at 100%, not the best allocation
    sweep["champion_ratios"] = [ratio(report[sweep_name(r)], ids["champion C5 30+30"], ids["rv100 C5 30+30"])
                                for r in RATES]
    sweep["champion_breakeven"] = C.breakeven(RATES, sweep["champion_ratios"])
    members = region["top20_C5_30"]
    champ = roles["champion C5 30+30"]
    fixed = extras["fixed_real"]["C5"]
    fixed_id = lambda k: C.plan_id({**roles[k], "withdrawal": "fixed_real"})  # noqa: E731
    parts = {
        "h1": parity,
        "h2": {"m1": report["C5"][top]["m1"], "sd": report["C5"][top]["m1_sd"], "m2": report["C5"][top]["m2"],
               "rv_m1": report["C5"][rv]["m1"], "rv_sd": report["C5"][rv]["m1_sd"], "rv_m2": report["C5"][rv]["m2"]},
        "h2b": {t: ratio(report[f"C5 {t}"], top, rv) for t in ("2002-01", "2003-10")},
        "h3": {"m1": report["C35"][low]["m1"], "rv_m1": report["C35"][low_rv]["m1"]},
        "h4": {"breakeven": sweep["breakeven"],
               "ratio_no_premium": line_ratio(report["C5 real_rate=0.03 bond_premium=0"], ids)},
        "h5": {"ratio": line_ratio(report["cheap_brazil"], ids)},
        "h6": {"equity_acc": champ["equity_acc"], "equity_ret": champ["equity_ret"]},
        "h7": {w: line_ratio(report[w], ids, "champion C5 30+30") for w in ("A", "A 2003-10")},
        "h8": {"overlap": oos["overlap"], **{f"alpha_{k}": {a: data["exposures"][k][a]["alpha"] for a in BARS["h8"]["alphas"]}
                                             for k in ("first", "second")}},
        "h9": {"first": report["C5"][members[0]]["m1"], "twentieth": report["C5"][members[-1]]["m1"]},
        "h10": {"champion": fixed[fixed_id("champion C5 30+30")]["ruin_share"],
                "rv": fixed[fixed_id("rv100 C5 30+30")]["ruin_share"]},
        "h11": rolling["accumulation"],
        "h12": {"share": extras["paired"]["share_r2_beats_r1"]},
        "h13": {"passed_required": gates["passed_required"]},
    }
    V = C.verdicts(parts)
    rows = META["validation"]["dsr"]["ledger_rows"]
    fam = trials.family_n(META["family"], rows=rows)
    stage1_top = {c: {f"{h}+30": float(s["stage1"].m1[[p["acc_years"] == h for p in grid]].max())
                      for h, _ in CONFIGS["horizons"]} for c, s in sel.items()}
    s = {"slug": META["slug"], "n_trials": META["n_trials"], "family": META["family"], "seeds": run.seeds, "bars": BARS,
         "family_n": {"family_snapshot": fam, "program_snapshot": trials.totals(rows=rows)["program"],
                      "this_study": META["n_trials"]},
         "power": power.p_pass(years=len(d) / 12, sharpe=META["power"]["expected_sharpe"], trials=fam),
         "window": list(MAIN), "data": data, "parity": parity, "bridge": bridge, "screening": screen,
         "grid": {"distinct": distinct, "simulated": len(grid), "registered": META["n_trials"] - len(screen["table"]), "rule_median_m1_stage1": rule_medians(grid, sel),
                  "stage1_best": stage1_top, "survivors": {c: len(v["plans"]) for c, v in sel.items()}},
         "plans": {C.plan_id(p): C.plan_row(p) for p in unique(core_plans + extra["C5"] + extra["C35"])},
         "roles": ids,
         "selection": {k: {"id": ids[f"champion {k}"],
                           "stage2_m1": float(sel[k.split()[0]]["stage2"].set_index("id").m1[ids[f"champion {k}"]])}
                       for k in (f"{c} {h}+30" for c in CENTRALS for h, _ in CONFIGS["horizons"])},
         "region": {k: ({x: y for x, y in v.items() if x != "members"} if isinstance(v, dict) else v)
                    for k, v in region.items()},
         "region_members": {k: {m: {x: report[k.split()[0]][m][x] for x in ("m1", "m1_sd", "m2")} for m in v["members"]}
                            for k, v in region.items() if isinstance(v, dict)},
         "report": {name: {i: table[i] for i in ids.values()} for name, table in report.items()},
         "sweep": sweep, "extras": {"costs": {k: {i: v[i] for i in ids.values() if i in v} for k, v in extras["costs"].items()},
                                    "costs_region": region_stats(extras["costs"], region),
                                    "withdrawal_rate": rate_stats(extras["withdrawal_rate"], roles, region),
                                    "fixed_real": extras["fixed_real"], "paired": extras["paired"]},
         "cells": heat, "fans": fans, "rolling": rolling, "oos": oos, "gates": gates, "parts": parts,
         "verdicts": {h: v["pass"] for h, v in V.items()}, "hypotheses": V}
    frames = {"stage2": stage2, "stage1_cells": cells, "rolling": windows, "oos": oos_table}
    return plain(s), frames


def region_stats(costs: dict, region: dict) -> dict:
    """Median and range of the region's M1 under each cost stress."""
    out = {}
    for name, table in costs.items():
        central = name.split()[0]
        for h, _ in CONFIGS["horizons"]:
            m1 = [table[i]["m1"] for i in region[f"{central} {h}+30"]["members"]]
            out[f"{name} {h}+30"] = {"min": min(m1), "median": float(np.median(m1)), "max": max(m1)}
    return out


def rate_stats(tables: dict, roles: dict, region: dict) -> dict:
    """The champion's and the region's M1 and ruin share by withdrawal rate."""
    out = {}
    for c, table in tables.items():
        for h, _ in CONFIGS["horizons"]:
            champ = roles[f"champion {c} {h}+30"]
            members = set(region[f"{c} {h}+30"]["members"])
            for w in (0.03, 0.035, 0.045, 0.05):
                m1 = [v["m1"] for k, v in table.items() if k.endswith(f"| {w:g}") and f"{k.rsplit('|', 1)[0]}| 0.04" in members]
                own = table[C.plan_id({**champ, "withdrawal_rate": w})]
                out[f"{c} {h}+30 {w:g}"] = {"champion_m1": own["m1"], "champion_m1_sd": own["m1_sd"],
                                            "champion_m2": own["m2"],
                                            "region_median_m1": float(np.median(m1)), "region_n": len(m1)}
    return out


# ---- results files -----------------------------------------------------------------------------------------

def money(x) -> str:
    return "—" if x is None else f"{x:,.0f}"


def tables(s: dict) -> str:
    out = []
    rows = [{"row": k, **{f"rv {100 * w:.0f}%": f"{n:.1f} ({o:.1f})" for w, n, o in zip(v["weights"], v["values"], v["legacy"])}}
            for k, v in s["parity"].items()]
    out += ["## Parity with the legacy review, M1 in R$ thousand a year: rebuilt (legacy)", markdown_table(rows, list(rows[0])), ""]
    rows = []
    for name, table in s["report"].items():
        ids = s["roles"]
        rows.append({"scenario": name, **{f"rv {100 * w:.0f}%": money(table[ids[f"line rv {w:g}"]]["m1"]) for w in SHARES},
                     "champion": money(table[ids["champion C5 30+30"]]["m1"]),
                     "champion sd": money(table[ids["champion C5 30+30"]]["m1_sd"]),
                     "S&P 100%": money(table[ids["sp100 C5 30+30"]]["m1"])})
    out += ["## M1 by scenario (30+30, C5 champion's equity mix, fixed income and rule)", markdown_table(rows, list(rows[0])), ""]
    rows = [{"role": k, "plan": v, "M1 C5": money(s["report"]["C5"][v]["m1"]), "sd": money(s["report"]["C5"][v]["m1_sd"]),
             "M2 C5": money(s["report"]["C5"][v]["m2"]), "M1 C35": money(s["report"]["C35"][v]["m1"]),
             "M2 C35": money(s["report"]["C35"][v]["m2"])}
            for k, v in s["roles"].items() if not k.startswith(("line", "rule"))]
    out += ["## Champions and comparators", markdown_table(rows, list(rows[0])), ""]
    rows = [{"mix": k, "M1 (screening)": money(v["m1"]), "real CAGR": f"{v['history_100']['real_cagr']:.2%}",
             "vol": f"{v['history_100']['vol']:.1%}", "max dd": f"{v['history_100']['max_dd']:.1%}",
             "selected": "yes" if k in s["screening"]["selected"] else "no"}
            for k, v in sorted(s["screening"]["table"].items(), key=lambda x: -x[1]["m1"])]
    out += ["## Screening of the equity mixes", markdown_table(rows, list(rows[0])), ""]
    rows = [{"hypothesis": h, "pass": v} for h, v in s["verdicts"].items()]
    out += ["## Verdicts", markdown_table(rows, ["hypothesis", "pass"]), ""]
    return "\n".join(out) + "\n"


def write_results(run: Run, s: dict, frames: dict) -> None:
    run.results.mkdir(exist_ok=True)
    (run.results / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    csv = lambda df, name: df.to_csv(run.results / name, index=False, float_format="%.6g")  # noqa: E731
    for name, df in frames.items():
        csv(df, f"{name}.csv")
    csv(pd.DataFrame([{"scenario": name, "role": role, "plan": i,
                       **{k: v for k, v in s["report"][name][i].items() if k != "m1_seeds"}}
                      for name in s["report"] for role, i in s["roles"].items()]), "scenarios.csv")
    (run.results / "tables.md").write_text(tables(json.loads((run.results / "summary.json").read_text())))


# ---- figures -----------------------------------------------------------------------------------------------

def figures(run: Run, s: dict, frames: dict) -> None:
    run.assets.mkdir(parents=True, exist_ok=True)
    sv = lambda fig, name: charts.save(fig, run.assets / f"{name}.png")  # noqa: E731
    ids, rep = s["roles"], s["report"]
    pct = [round(100 * w) for w in SHARES]

    shown = {"C5: 5% real rate": "C5", "C35: 3.5% real rate": "C35", "3% real rate": "C5 real_rate=0.03",
             "3%, no bond premium, S&P 7%": "cheap_brazil"}
    f1 = pd.DataFrame({k: [rep[v][ids[f"line rv {w:g}"]]["m1"] / 1000 for w in SHARES] for k, v in shown.items()}, index=pct)
    sv(charts.line(f1, title="Retirement income of the bad futures by equity share", subtitle="M1, R$ thousand a year per 1,000 reais saved a month, 30+30, the C5 champion's equity mix, fixed income and rule", y_title="R$ thousand a year", x_title="equity share, constant all life (%)", dashes=True), "fig01-equity-line")

    for central, name in (("C5", "fig02-grid-c5"), ("C35", "fig03-grid-c35")):
        t = pd.DataFrame(s["cells"][central]).set_index(["equity_acc", "equity_ret"]).m1.unstack() / 1000
        t.index = [f"saving at {x:.0%}" for x in t.index]
        t.columns = [f"retired {x:.0%}" for x in t.columns]
        sv(charts.heatmap(t, title=f"{central}: best M1 by equity share while saving and retired", subtitle="R$ thousand a year, 30+30, 10,000 paths; the plan in each cell was picked with 200", text=t.map(lambda x: f"{x:.1f}")), name)

    sweep = pd.DataFrame({"best allocation with fixed income": s["sweep"]["ratios"],
                          "C5 champion (20% equity)": s["sweep"]["champion_ratios"], "break even": 1.0},
                         index=[100 * r for r in s["sweep"]["rates"]])
    sv(charts.line(sweep, title="Where fixed income stops paying", subtitle="M1 over that of the same equity at 100%, the other premises as in C5", y_title="ratio", dashes=True, x_title="Brazilian real rate (% a year)", benchmark="break even"), "fig04-turning-point")

    top = ids["champion C5 30+30"]
    base = rep["C5"][top]["m1"]
    moves = {}
    for key, values in SCEN["sensitivity"].items():
        low, high = (rep[f"C5 {key}={v:g}"][top]["m1"] for v in values)
        moves[f"{key} {values[0]:g} to {values[1]:g}"] = {"low value": (low - base) / 1000, "high value": (high - base) / 1000}
    f5 = pd.DataFrame(moves).T
    f5 = f5.loc[(f5["high value"] - f5["low value"]).abs().sort_values(ascending=False).index]
    sv(charts.bar(f5, title="What moves the champion's M1", subtitle=f"One premise at a time around C5 (M1 {base / 1000:.1f} thousand)", y_title="change, R$ thousand a year", orientation="h", value_format="{:+.1f}"), "fig05-sensitivity")

    w = frames["rolling"]
    w10 = w[w.years == 10]
    f6 = pd.DataFrame({"x": 100 * w10.selic_real12.to_numpy(), "y": 100 * (np.exp(w10.log_diff.to_numpy()) - 1), "label": "",
                       "group": np.where(w10.start.to_numpy() < "2006-01", "starts up to 2005", "starts from 2006")})
    sv(charts.scatter(f6, x="x", y="y", label="label", color="group", title="Ten-year accumulations: the champion against its equity at 100%", subtitle="One point per start month, overlapping windows", x_title="real Selic of 12 months at the start (%)", y_title="champion's wealth over 100% equity (%)"), "fig06-windows")

    fans = s["fans"]
    q = fans["champion"]["percentiles"]
    for key, name, title, x_title in (("income", "fig07-income", "Real income by year of retirement in C5", "year of retirement"),
                                      ("wealth", "fig08-wealth", "Real net wealth in C5", "year")):
        cols = {}
        for label, v in fans.items():
            arr = np.array(v[key])
            cols[f"{label}, p10"] = arr[:, q.index(10)] / 1000
            cols[f"{label}, median"] = arr[:, q.index(50)] / 1000
        f = pd.DataFrame(cols, index=range(1, len(next(iter(cols.values()))) + 1))
        sv(charts.line(f, title=title, subtitle="C5, 30+30, per R$ 1,000 a month; 10th percentile and median", y_title="R$ thousand of today", x_title=x_title, dashes=True), name)

    o = frames["oos"]
    best = o[o.rank_first <= 500]
    f9 = pd.DataFrame({"x": best.rank_first, "y": best.rank_second, "label": ""})
    sv(charts.scatter(f9, x="x", y="y", label="label", title="Out of sample: the first half's 500 best plans", subtitle="Rank among all plans in 1996-2010 (chosen) and in 2011-2026 (measured); 1 is best", x_title="rank in the first half", y_title="rank in the second half"), "fig09-out-of-sample")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", action="store_true")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--workers", type=int, default=META["execution_resources"]["workers"])
    a = ap.parse_args()
    if a.tables:
        (STUDY / "results/tables.md").write_text(tables(json.loads((STUDY / "results/summary.json").read_text())))
        return
    run = Run(a.workers, a.quick)
    s, frames = build_summary(run)
    write_results(run, s, frames)
    figures(run, s, frames)
    run.log("done")
    print(json.dumps(s["verdicts"]))


if __name__ == "__main__":
    main()
