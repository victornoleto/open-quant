"""Power of the five required gates: the chance that a strategy with a true annual Sharpe passes them all, after `n`
trials in its family.

The table (`gate_power.csv`, beside this module) is simulated by `tools/scripts/gate_power.py` through
`gates.run_gates`: GARCH(1,1) daily returns with t(5) shocks, 20 correlated candidates of which one carries the edge,
judged on that candidate. A lookup takes the cell at or below the request in years and Sharpe and at or above it in
trials, so it never overstates the power. Ported from the legacy `core/validation/power.py`.
"""

from __future__ import annotations

import csv
from pathlib import Path

TABLE = Path(__file__).with_name("gate_power.csv")


def p_pass(*, years: float, sharpe: float, trials: int, table: Path | str = TABLE) -> dict:
    with open(table, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(line for line in fh if not line.startswith("#")))
    ns = sorted(int(c[1:]) for c in rows[0] if c[0] == "n" and c[1:].isdigit())
    y = max((float(r["years"]) for r in rows if float(r["years"]) <= years), default=None)
    s = max((float(r["sharpe"]) for r in rows if float(r["sharpe"]) <= sharpe), default=None)
    n = min((v for v in ns if v >= trials), default=None)
    if y is None or s is None or n is None:
        return {"p_pass": 0.0, "years": years, "sharpe": sharpe, "trials": trials, "n_sims": 0}
    row = next(r for r in rows if float(r["years"]) == y and float(r["sharpe"]) == s)
    return {"p_pass": float(row[f"n{n}"]), "years": y, "sharpe": s, "trials": n, "n_sims": int(row["n_sims"])}
