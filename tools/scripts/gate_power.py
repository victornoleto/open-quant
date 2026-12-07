"""Regenerates `oq_tools/validation/gate_power.csv`: the power of the five required gates on synthetic studies.

Each study is 20 candidate strategies with pairwise correlation 0.7, daily returns with GARCH(1,1) volatility and
t(5) shocks (annual volatility 15%); candidate `c00` carries the cell's true annual Sharpe, the others none. The
gates judge `c00` (the power to detect the true strategy) through `oq_tools.validation.gates.run_gates`: PBO over the
20 candidates, walk-forward, bootstrap and the cost stress (1x cost = 0.15 Sharpe points a year). The DSR gate is
read for each n of `NS` on the same curve. A cell passes when the four gates pass and the DSR p < 0.05.

    uv run python tools/scripts/gate_power.py grid --sims 1000 --workers 20 --raw /path/raw.parquet
    uv run python tools/scripts/gate_power.py aggregate --raw /path/raw.parquet

Ported from the legacy audit script (`gate_power.py`, modes `grid` and `aggregate`, daily series only); the
intraday and lumpy generators, the selected-candidate track and the side experiments are left out.
"""

from __future__ import annotations

import argparse
import math
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from oq_tools.validation import gates, power
from oq_tools.validation.sharpe import dsr

SIGMA_ANN = 0.15
YEARS = (5, 10, 20, 40)
SHARPES = (0.0, 0.3, 0.5, 0.8, 1.0, 1.5)
NS = (3, 20, 1_000, 100_000)
COST = 0.15          # cost at 1x, in Sharpe points a year
CANDIDATES, RHO = 20, 0.7
SEED = 2026


def _garch_scale(f: np.ndarray, alpha: float = 0.08, beta: float = 0.90) -> np.ndarray:
    """Volatility multiplier of a GARCH(1,1) with unit unconditional variance, driven by the shocks `f`."""
    omega, h, out = 1.0 - alpha - beta, 1.0, np.empty(len(f))
    for i, x in enumerate((f * f).tolist()):
        out[i] = h
        h = omega + (alpha * x + beta) * h
    return np.sqrt(out)


def make_study(sharpe_ann: float, years: float, rng: np.random.Generator) -> pd.DataFrame:
    """Daily returns of the 20 candidates; `c00` has true annual Sharpe `sharpe_ann`."""
    n, sigma = int(round(years * 252)), SIGMA_ANN / math.sqrt(252)

    def draw(size):
        return rng.standard_t(5, size) / math.sqrt(5.0 / 3.0)

    f = draw(n)
    z = math.sqrt(RHO) * f[:, None] + math.sqrt(1 - RHO) * draw((n, CANDIDATES))
    mu = np.r_[sharpe_ann, np.zeros(CANDIDATES - 1)] * sigma / math.sqrt(252)
    r = np.clip(mu + sigma * _garch_scale(f)[:, None] * z, -0.5, None)
    return pd.DataFrame(r, pd.bdate_range(end="2026-10-30", periods=n), [f"c{i:02d}" for i in range(CANDIDATES)])


def gate_study(study: pd.DataFrame, *, seed: int, resamples: int = 5000) -> dict:
    r = study["c00"]
    per_point = SIGMA_ANN / math.sqrt(252) / math.sqrt(252)   # one Sharpe point a year, as a daily return

    def equity(mult: float) -> pd.Series:
        return 10_000 * (1 + r - (mult - 1) * COST * per_point).cumprod()

    eq = equity(1.0)
    out = gates.run_gates(eq, config={"pbo": {}, "walk_forward": {}, "bootstrap": {"resamples": resamples},
                                      "cost_stress": {}}, rerun=equity, pbo_returns=study.to_numpy(), seed=seed)
    rets = eq.pct_change().dropna()
    return {"base": all(out["passes"].values()), **{f"dsr_p_{n}": dsr(rets, n)["p_value"] for n in NS},
            **{f"pass_{k}": v for k, v in out["passes"].items()}}


def build_cells() -> list[dict]:
    return [{"cell_id": i, "years": y, "sharpe": s}
            for i, (y, s) in enumerate((y, s) for y in YEARS for s in SHARPES)]


def _chunk(cell: dict, sims: list[int], resamples: int) -> list[dict]:
    rows = []
    for i in sims:
        rng = np.random.default_rng(np.random.SeedSequence([SEED, cell["cell_id"], i]))
        res = gate_study(make_study(cell["sharpe"], cell["years"], rng), seed=i, resamples=resamples)
        rows.append({**cell, "sim": i, **res})
    return rows


def run_grid(cells: list[dict], *, sims: int, workers: int, out: Path, resamples: int = 5000, chunk: int = 10) -> None:
    jobs = [(c, list(range(lo, min(lo + chunk, sims)))) for c in cells for lo in range(0, sims, chunk)]
    np.random.default_rng(0).shuffle(jobs)  # random order: progress estimates the end without bias
    rows, t0 = [], time.time()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_chunk, c, ids, resamples) for c, ids in jobs]
        for k, fut in enumerate(as_completed(futures), 1):
            rows.extend(fut.result())
            if k % 50 == 0:
                spent = time.time() - t0
                print(f"{k}/{len(futures)} chunks, {spent:.0f}s, ~{spent / k * (len(futures) - k) / 60:.0f} min left",
                      flush=True)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(out, index=False)
    print(f"wrote {out} ({len(rows)} rows) in {time.time() - t0:.0f}s")


def aggregate(raw: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (y, s), g in raw.groupby(["years", "sharpe"], sort=True):
        rows.append({"years": y, "sharpe": s, "n_sims": len(g),
                     **{f"n{n}": float((g["base"] & (g[f"dsr_p_{n}"] < 0.05)).mean()) for n in NS}})
    return pd.DataFrame(rows)


def write_table(agg: pd.DataFrame, path: Path, *, seed: int, sims: int) -> None:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    head = (f"# Generated by tools/scripts/gate_power.py on {date.today()} at commit {commit or 'unknown'}\n"
            f"# seed {seed}, {sims} studies per cell, GARCH(1,1) t(5), 20 candidates rho {RHO}, cost {COST}\n")
    Path(path).write_text(head + agg.to_csv(index=False, float_format="%.4f"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["grid", "aggregate"])
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--sims", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=20)
    ap.add_argument("--cells", type=int, nargs="*", help="cell ids to run (default: all)")
    a = ap.parse_args()
    if a.mode == "grid":
        cells = [c for c in build_cells() if a.cells is None or c["cell_id"] in a.cells]
        run_grid(cells, sims=a.sims, workers=a.workers, out=a.raw)
    else:
        raw = pd.read_parquet(a.raw)
        write_table(aggregate(raw), power.TABLE, seed=SEED, sims=int(raw.groupby("cell_id").size().min()))
        print(f"wrote {power.TABLE}")


if __name__ == "__main__":
    main()
