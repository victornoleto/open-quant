"""The seven promotion gates, with per-study overrides."""

import numpy as np
import pandas as pd
import pytest
import yaml

from oq_tools.validation import gates

DAYS = pd.bdate_range("2005-01-03", periods=20 * 252)
ALL = {g: {} for g in gates.REQUIRED + gates.MONITORING}


def equity(sharpe_ann: float, seed: int = 0, days=DAYS) -> pd.Series:
    r = np.random.default_rng(seed).normal(0, 0.01, len(days))
    r = (r - r.mean()) / r.std() * 0.01 + sharpe_ann * 0.01 / np.sqrt(252)
    return pd.Series(10_000 * np.cumprod(1 + r), days)


@pytest.fixture
def ledger(tmp_path):
    reg, led = tmp_path / "f.yaml", tmp_path / "T.csv"
    reg.write_text(yaml.safe_dump({"fam": {"opened": "2026-12-07", "hypothesis": "h", "differs_from": "none",
                                           "power": 0.5}}))
    led.write_text("date,family,study,n_configs,source\n2026-12-07,fam,x,20,meta.yaml\n")
    return {"ledger": led, "registry": reg}


def config(**over):
    c = {**ALL, "dsr": {"family": "fam", "ledger_rows": 1}, "bootstrap": {"resamples": 400}}
    c.update(over)
    return c


def matrix(eq: pd.Series, seed: int = 5) -> np.ndarray:
    r = eq.pct_change().dropna().to_numpy()
    others = np.random.default_rng(seed).normal(0, 0.01, (len(r), 19))
    return np.column_stack([r, others])


def test_a_needle_passes_all_seven(ledger):
    eq = equity(3.0)
    out = gates.run_gates(eq, config=config(), rerun=lambda m: eq, pbo_returns=matrix(eq), **ledger)
    assert set(out["passes"]) == set(gates.REQUIRED + gates.MONITORING)
    assert all(out["passes"].values()), out["passes"]
    assert out["overall_pass"] is True
    assert out["monitoring"] == {"oos_block": True, "forward_stress": True}
    assert out["gates"]["dsr"]["n_trials_family"] == 20 and out["gates"]["dsr"]["n_trials_program"] == 20


def test_a_null_study_fails(ledger):
    eq = equity(0.0)
    out = gates.run_gates(eq, config=config(), rerun=lambda m: eq, pbo_returns=matrix(eq), **ledger)
    assert out["overall_pass"] is False and out["passes"]["dsr"] is False


def test_dsr_needs_a_family(ledger):
    with pytest.raises(ValueError, match="family"):
        gates.run_gates(equity(1.0), config={"dsr": {"ledger_rows": 1}}, **ledger)


def test_dsr_needs_a_ledger_snapshot(ledger):
    with pytest.raises(ValueError, match="ledger_rows: 1"):
        gates.run_gates(equity(1.0), config={"dsr": {"family": "fam"}}, **ledger)


def test_dsr_ignores_rows_appended_after_the_snapshot(ledger):
    with open(ledger["ledger"], "a") as fh:
        fh.write("2026-12-08,fam,y,30,meta.yaml\n")
    out = gates.run_gates(equity(1.0), config={"dsr": {"family": "fam", "ledger_rows": 1}}, **ledger)
    assert out["gates"]["dsr"]["n_trials_family"] == 20 and out["gates"]["dsr"]["n_trials_program"] == 20


def test_missing_inputs_fail_with_an_error(ledger):
    out = gates.run_gates(equity(3.0), config={"pbo": {}, "cost_stress": {}}, **ledger)
    assert out["passes"] == {"pbo": False, "cost_stress": False}
    assert "error" in out["gates"]["pbo"] and "error" in out["gates"]["cost_stress"]
    out = gates.run_gates(equity(3.0), config={"cost_stress": {}}, rerun=lambda m: None, **ledger)
    assert out["passes"]["cost_stress"] is False and "error" in out["gates"]["cost_stress"]


def test_short_curve_fails_monitoring_only(ledger):
    eq = equity(3.0, days=pd.bdate_range("2020-01-01", periods=120))
    out = gates.run_gates(eq, config={"oos_block": {}, "forward_stress": {}, "walk_forward": {}}, **ledger)
    assert "error" in out["gates"]["oos_block"] and out["passes"]["oos_block"] is False
    assert out["passes"]["forward_stress"] is True and out["overall_pass"] is False


def test_too_few_points_for_walk_forward(ledger):
    eq = equity(3.0, days=pd.bdate_range("2020-01-01", periods=5))
    out = gates.run_gates(eq, config={"walk_forward": {}}, **ledger)
    assert out["passes"]["walk_forward"] is False and "error" in out["gates"]["walk_forward"]


def test_nan_gaps_and_tz_are_accepted(ledger):
    eq = equity(3.0)
    eq.index = eq.index.tz_localize("America/New_York")
    eq.iloc[100:105] = np.nan
    out = gates.run_gates(eq, config={"walk_forward": {}, "oos_block": {}}, **ledger)
    assert out["passes"] == {"walk_forward": True, "oos_block": True}


def test_override_changes_the_verdict(ledger):
    eq = equity(0.8, seed=2)
    base = gates.run_gates(eq, config={"walk_forward": {"min_positive": 1}}, **ledger)
    k = base["gates"]["walk_forward"]["positive_windows"]
    assert base["passes"]["walk_forward"] is True
    strict = gates.run_gates(eq, config={"walk_forward": {"min_positive": k + 1}}, **ledger)
    assert strict["passes"]["walk_forward"] is False
