"""The seven promotion gates: one implementation for every study.

Five are required (`REQUIRED`): `pbo` (CSCV over the configurations tried), `dsr` (deflated by the family's n in the
trial ledger), `walk_forward` (the curve cut into equal windows, most of them positive), `bootstrap` (lower bound of
the Sharpe interval above zero) and `cost_stress` (Sharpe still positive at 2× and 3× costs). Two are monitoring
(`MONITORING`): the return of the last 12 and 3 months, read after promotion as retirement triggers; on their own
they pass many strategies with no edge, so `overall_pass` ignores them.

A study asks for gates in its `meta.yaml` `validation:` mapping (gate → overrides of `DEFAULTS`); only the gates named
there run. A gate that cannot be computed fails with an `error`. Thresholds are the legacy mandate's (2026-11-29).
Ported from the legacy `core/validation/gates.py` (search track; the confirmation track and MCPT are left out until
a study needs them). Citations: walk-forward Pardo (2008); DSR and PBO Lopez de Prado (2018); bootstrap Masters (2018).
"""

from __future__ import annotations

import csv
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from oq_tools.validation import trials
from oq_tools.validation.bootstrap import sharpe_ci
from oq_tools.validation.pbo import pbo
from oq_tools.validation.sharpe import dsr, sharpe

DEFAULTS = {
    "pbo": {"max": 0.5},
    "dsr": {"max_p": 0.05},
    "walk_forward": {"n_windows": 8, "min_positive": 6},
    "bootstrap": {"resamples": 5000, "block_mean": 21, "ci": 0.999, "min_ci_low": 0.0},
    "cost_stress": {"multipliers": [2, 3], "min_sharpe": 0.0},
    "oos_block": {"months": 12},
    "forward_stress": {"months": 3},
}
REQUIRED = ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress")
MONITORING = ("oos_block", "forward_stress")


def walk_forward_positive(equity: pd.Series, *, n_windows: int = 8) -> dict:
    """The curve cut into `n_windows` equal, contiguous windows (by observation); each runs from the previous
    window's last point to its own."""
    eq = equity.dropna()
    if len(eq) <= n_windows:
        return {"error": f"{len(eq)} points cannot make {n_windows} windows"}
    edges = np.linspace(0, len(eq) - 1, n_windows + 1).round().astype(int)
    rets = [float(eq.iloc[b] / eq.iloc[a] - 1) for a, b in zip(edges[:-1], edges[1:])]
    return {"n_windows": len(rets), "positive_windows": sum(r > 0 for r in rets), "window_returns": rets,
            "window_ends": [eq.index[e].strftime("%Y-%m-%d") for e in edges[1:]]}


def trailing_return(equity: pd.Series, *, months: int) -> dict:
    """Return of the last `months` calendar months."""
    eq = equity.dropna()
    cut = eq.index[-1] - pd.DateOffset(months=months)
    if cut < eq.index[0]:
        return {"months": months, "error": f"curve shorter than {months} months"}
    return {"months": months, "start": cut.strftime("%Y-%m-%d"), "end": eq.index[-1].strftime("%Y-%m-%d"),
            "return": float(eq.iloc[-1] / eq.asof(cut) - 1)}


def run_gates(equity: pd.Series, *, config: dict, rerun: Callable[[float], pd.Series | None] | None = None,
              pbo_returns: np.ndarray | None = None, ledger: Path | str = trials.LEDGER,
              registry: Path | str = trials.REGISTRY, seed: int = 0) -> dict:
    """Runs the gates named in `config` on `equity`. `rerun(mult)` re-simulates with costs × mult; `pbo_returns` is
    the T × N matrix of daily returns of every configuration tried."""
    cfg = {name: {**DEFAULTS.get(name, {}), **(over or {})} for name, over in config.items()}
    rets = equity.dropna().pct_change().dropna()
    gates, passes = {}, {}
    if "pbo" in cfg:
        if pbo_returns is None:
            gates["pbo"] = {"error": "PBO needs the matrix of returns of every configuration tried (pbo_returns)"}
            passes["pbo"] = False
        else:
            p = pbo(pbo_returns)
            gates["pbo"] = {k: p[k] for k in ("pbo", "n_blocks", "n_combinations")} | {"n_configs": pbo_returns.shape[1]}
            passes["pbo"] = p["pbo"] < cfg["pbo"]["max"]
    if "dsr" in cfg:
        family = cfg["dsr"].get("family")
        if not family:
            raise ValueError("the dsr gate needs `validation.dsr.family` in meta.yaml: a family of "
                             f"{registry} (register it before the first run)")
        rows = cfg["dsr"].get("ledger_rows")
        if rows is None:
            with open(ledger, newline="", encoding="utf-8") as fh:
                now = sum(1 for _ in csv.DictReader(fh))
            raise ValueError(f"the dsr gate needs `validation.dsr.ledger_rows` in meta.yaml, the ledger rows this study "
                             f"saw (the ledger holds {now} now: ledger_rows: {now} once its own rows are recorded)")
        n_fam = trials.family_n(family, ledger, registry=registry, rows=rows)
        n_prog = trials.totals(ledger, rows=rows)["program"]
        d_fam, d_prog = dsr(rets, n_fam), dsr(rets, n_prog)
        gates["dsr"] = {"family": family, "n_trials_family": n_fam, "n_trials_program": n_prog,
                        "p_value_family": d_fam["p_value"], "p_value_program": d_prog["p_value"],
                        "sr_periodic": d_fam["sr"], "sr0_periodic_family": d_fam["sr0"]}
        passes["dsr"] = d_fam["p_value"] < cfg["dsr"]["max_p"]
    if "walk_forward" in cfg:
        wf = walk_forward_positive(equity, n_windows=cfg["walk_forward"]["n_windows"])
        gates["walk_forward"] = wf
        passes["walk_forward"] = "error" not in wf and wf["positive_windows"] >= cfg["walk_forward"]["min_positive"]
    if "bootstrap" in cfg:
        b = cfg["bootstrap"]
        ci = sharpe_ci(rets, resamples=b["resamples"], block_mean=b["block_mean"], ci=b["ci"], seed=seed)
        gates["bootstrap"] = ci
        passes["bootstrap"] = ci["ci_low"] > b["min_ci_low"]
    if "cost_stress" in cfg:
        c = cfg["cost_stress"]
        curves = {str(m): rerun(float(m)) if rerun else None for m in c["multipliers"]}
        if any(v is None for v in curves.values()):
            gates["cost_stress"] = {"error": "cost stress needs rerun(multiplier) returning the re-simulated curve"}
            passes["cost_stress"] = False
        else:
            by = {m: sharpe(v.dropna().pct_change().dropna()) for m, v in curves.items()}
            gates["cost_stress"] = {"sharpe_by_multiplier": by, "base_sharpe": sharpe(rets)}
            passes["cost_stress"] = all(v > c["min_sharpe"] for v in by.values())
    for name in MONITORING:
        if name in cfg:
            tr = trailing_return(equity, months=cfg[name]["months"])
            gates[name] = tr
            passes[name] = "return" in tr and tr["return"] > 0
    return {"gates": gates, "passes": passes, "monitoring": {g: passes[g] for g in MONITORING if g in passes},
            "overall_pass": all(passes.get(g, False) for g in REQUIRED)}
