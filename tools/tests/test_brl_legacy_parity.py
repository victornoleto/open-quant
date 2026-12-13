"""Parity of `brl_lifecycle` and `brl_scenarios` with the legacy life-cycle study they were ported from.

`fixtures/brl_legacy_parity.json` holds what the legacy code (`bt.lifecycle.simulate_lifecycle` in float64 and
`bt.scenarios.shifts`, in /var/www/victor/financas/estudo-ciclo-de-vida) returned once on seeded synthetic inputs.
The inputs are not stored: they are rebuilt here from the same seeds and checked against their sums. To regenerate,
run the one-off generator kept with the migration notes (`gen_legacy_parity.py`) with the legacy project's
environment; it must use exactly the recipes of `paths` and `frame` below. This test never reads the legacy folder.

Only the rules the legacy had are compared: "percent" withdrawal, losses offset inside each compartment, and the
CDI account's leftover dropped when a plan has no bond target (`reinvest_cdi_leftover` False).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from oq_tools.retirement import brl_lifecycle, brl_scenarios

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "brl_legacy_parity.json").read_text())
STALE = "numpy no longer draws the same stream for this seed: regenerate the fixture (see the module docstring)"
PLAN_KEYS = {"rv": "equity", "rf_acc": "bonds_acc", "rf_ret": "bonds_ret", "rv_acc": "equity_acc",
             "rv_ret": "equity_ret", "glide_years": "glide_years", "rebal": "rebalance", "acc_years": "acc_years",
             "ret_years": "ret_years", "wr": "withdrawal_rate"}
OUTPUTS = {"wealth_at_ret_real": "wealth_at_retirement_real", "income_real": "income_real",
           "final_real": "final_real", "tax_acc": "tax_accumulation", "tax_ret": "tax_retirement",
           "fx_cost": "fx_cost", "rf_short_years": "bond_short_years"}
ASSETS = {"SP": {"block": "SP"}, "RSST": {"exposures": {"SP": 1.0, "MF": 1.0}, "funded_leverage": 1.0},
          "GDE": {"exposures": {"SP": 0.9, "GOLD": 0.9}, "funded_leverage": 0.8}, "VT": {}}


def paths(seed, months, S=6, K=4):
    rng = np.random.default_rng(seed)
    return (rng.normal(0.006, 0.05, (months, S, K)), rng.normal(0.008, 0.001, (months, S)),
            rng.normal(0.004, 0.002, (months, S)))


def frame(seed, months):
    rng = np.random.default_rng(seed)
    cols = ["SELIC", "IMAB5", "SP", "RSST", "GDE", "VT", "SP_usd", "RSST_usd", "GDE_usd", "VT_usd", "XUS_usd",
            "GLD_usd", "MF_usd", "ust_usd", "cash_usd", "us_cpi", "fx", "ipca", "cdi"]
    d = pd.DataFrame({c: rng.normal(0.005, 0.02, months) for c in cols},
                     index=pd.period_range("1996-01", periods=months, freq="M"))
    d["IMAB5"] = d["SELIC"] + rng.normal(0.002, 0.003, months)
    d["VT_usd"] = 1.3 * d["SP_usd"] + 0.2 * d["XUS_usd"] + rng.normal(0.001, 0.005, months)  # exposure above 1
    return d


@pytest.mark.parametrize("case", FIXTURE["cases"], ids=["accumulate-and-retire", "retire-only-single-pool"])
def test_engine_matches_the_legacy_engine(case):
    R, cdi, ipca = paths(case["seed"], case["months"])
    assert [R.sum(), cdi.sum(), ipca.sum()] == pytest.approx(case["sums"], rel=1e-12), STALE
    plans = [{PLAN_KEYS[k]: dict(v) if isinstance(v, list) else v for k, v in p.items()} for p in case["plans"]]
    params = {**case["params"], "domestic": ["A", "A2"], "reinvest_cdi_leftover": False}
    out = brl_lifecycle.simulate(R, cdi, ipca, FIXTURE["names"], plans, params)
    for legacy, new in OUTPUTS.items():
        assert out[new] == pytest.approx(np.array(case["expected"][legacy]), rel=1e-9, abs=1e-6), new


@pytest.mark.parametrize("case", FIXTURE["scenarios"]["cases"], ids=["central", "bond-premium-full-cut"])
def test_shifts_match_the_legacy_shifts(case):
    d = frame(FIXTURE["scenarios"]["seed"], FIXTURE["scenarios"]["months"])
    assert d.to_numpy().sum() == pytest.approx(FIXTURE["scenarios"]["sum"], rel=1e-12), STALE
    names = {"jrbr": "real_rate", "sp": "equity", "h": "alpha_cut", "gold": "gold", "fx": "fx",
             "rf_prem": "bond_premium"}
    params = {names[k]: v for k, v in case["params"].items()}
    out = brl_scenarios.shifts(d, ["SELIC", "IMAB5"], ASSETS, params)
    assert out == pytest.approx(np.array(case["expected"]), abs=1e-12)
