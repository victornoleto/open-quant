"""Portfolio allocators: closed-form checks on independent panels, input guards, solver failures."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from oq_tools.optimization import allocators
from oq_tools.optimization.allocators import (bootstrap_weights, hrp, inverse_vol, max_sharpe, min_cvar,
                                              min_variance, risk_contributions)
from oq_tools.optimization.optimizer import hrp as optimizer_hrp


def _indep_panel(sig, mu, n: int = 2520, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    cols = [chr(ord("A") + i) for i in range(len(sig))]
    x = rng.standard_normal((n, len(sig))) * np.asarray(sig) + np.asarray(mu)
    return pd.DataFrame(x, columns=cols, index=pd.bdate_range("2000-01-03", periods=n))


def test_inverse_vol_1_to_2():
    w = inverse_vol(_indep_panel(sig=[0.01, 0.02], mu=[0, 0]))
    assert np.allclose(w.values, [2 / 3, 1 / 3], atol=0.02)


def test_min_variance_closed_form():
    r = _indep_panel(sig=[0.01, 0.02, 0.03], mu=[0, 0, 0])
    target = np.linalg.solve(r.cov().values, np.ones(3))  # Σ⁻¹1, all positive here (≈ 1/σ²)
    target /= target.sum()
    assert np.allclose(min_variance(r).values, target, atol=1e-4)


def test_max_sharpe_closed_form():
    r = _indep_panel(sig=[0.01, 0.02], mu=[0.0005, 0.0006])
    t = r.mean().values / r.var().values
    t /= t.sum()
    assert np.allclose(max_sharpe(r).values, t, atol=0.02)


def test_max_sharpe_all_negative_is_valid():
    w = max_sharpe(_indep_panel(sig=[0.01, 0.02], mu=[-0.001, -0.002]))
    assert np.isfinite(w).all() and abs(w.sum() - 1) < 1e-8 and (w >= -1e-12).all()


def test_min_cvar_drops_dominated():
    r = _indep_panel(sig=[0.01], mu=[0.0003])
    r["B"] = r["A"].where(r.index.day != 15, -0.08)  # B = A except on the crashes: dominated
    assert min_cvar(r)["B"] < 0.05


def test_hrp_delegates_to_the_optimizer():
    r = _indep_panel(sig=[0.01, 0.02, 0.03], mu=[0, 0, 0])
    w = hrp(r)
    assert list(w.index) == list(r.columns)
    assert np.array_equal(w.to_numpy(), optimizer_hrp(r.cov().to_numpy()))


def test_zero_variance_raises_naming_the_column():
    r = _indep_panel(sig=[0.01, 0.02], mu=[0, 0])
    r["C"] = 0.0
    for f in (inverse_vol, min_variance, max_sharpe):
        with pytest.raises(ValueError, match=r"zero variance in \['C'\]"):
            f(r)


@pytest.mark.parametrize("bad", [np.nan, np.inf])
def test_non_finite_returns_raise(bad):
    r = _indep_panel(sig=[0.01, 0.02], mu=[0, 0])
    r.iloc[5, 0] = bad
    for f in (inverse_vol, min_variance, max_sharpe, min_cvar, hrp):
        with pytest.raises(ValueError, match="drop the dates without a return"):
            f(r)


def test_min_cvar_alpha_must_be_a_fraction():
    r = _indep_panel(sig=[0.01, 0.02], mu=[0, 0])
    for alpha in (0.0, 1.0, -0.1):
        with pytest.raises(ValueError, match="alpha"):
            min_cvar(r, alpha=alpha)


def test_all_weights_valid():
    r = _indep_panel(sig=[0.01, 0.015, 0.02], mu=[0.0003, 0.0002, 0.0004])
    for f in (inverse_vol, min_variance, max_sharpe, min_cvar, hrp):
        w = f(r)
        assert list(w.index) == list(r.columns) and abs(w.sum() - 1) < 1e-8 and (w >= -1e-12).all()


def test_bootstrap_weights_deterministic_and_valid():
    r = _indep_panel(sig=[0.01, 0.02], mu=[0, 0])
    a = bootstrap_weights(r, inverse_vol, n=20, seed=3)
    b = bootstrap_weights(r, inverse_vol, n=20, seed=3)
    pd.testing.assert_series_equal(a, b)
    assert abs(a.sum() - 1) < 1e-8 and list(a.index) == list(r.columns)


def test_bootstrap_weights_near_full_sample_for_stable_allocator():
    r = _indep_panel(sig=[0.01, 0.02], mu=[0, 0])
    assert np.allclose(bootstrap_weights(r, inverse_vol, n=50).values, inverse_vol(r).values, atol=0.03)


def test_bootstrap_weights_short_sample_raises():
    r = _indep_panel(sig=[0.01, 0.02, 0.03], mu=[0, 0, 0], n=30)
    with pytest.raises(ValueError, match="raise sample_frac"):
        bootstrap_weights(r, inverse_vol, sample_frac=0.1)


def test_risk_contributions_symmetric_assets_share_equally():
    rc = risk_contributions(pd.Series({"A": 0.5, "B": 0.5}),
                            pd.DataFrame(np.eye(2), index=list("AB"), columns=list("AB")))
    assert np.allclose(rc.to_numpy(), [0.5, 0.5])


def test_risk_contributions_closed_form_two_assets():
    w = np.array([0.9, 0.1])
    cov = np.array([[0.04, 0.006], [0.006, 0.36]])  # vols 20% and 60%, correlation 0.05
    rc = risk_contributions(pd.Series(w, index=list("AB")), pd.DataFrame(cov, index=list("AB"), columns=list("AB")))
    var = w @ cov @ w
    assert np.isclose(rc["B"], w[1] * (cov @ w)[1] / var) and np.isclose(rc.sum(), 1.0)


def test_solver_failure_raises_with_the_solver_message(monkeypatch):
    r = _indep_panel(sig=[0.01, 0.02], mu=[0.0003, 0.0002], n=200)
    monkeypatch.setattr(allocators, "minimize", lambda *a, **k: SimpleNamespace(success=False, message="stalled"))
    monkeypatch.setattr(allocators, "linprog", lambda *a, **k: SimpleNamespace(status=2, message="infeasible"))
    for f in (min_variance, max_sharpe):
        with pytest.raises(ValueError, match="stalled"):
            f(r)
    with pytest.raises(ValueError, match="infeasible"):
        min_cvar(r)


# ---- parity with the legacy lab ---------------------------------------------------------------------------------
# `LEGACY` is the output of the legacy allocators (numpy 1.26, scipy 1.17) on the panel below, run once and pinned;
# the one-off generator is kept with the migration notes and this test never reads the legacy repository.
# `bootstrap_weights` draws its blocks through this package's `stationary_indices`, so its stream differs from the
# legacy one and only the statistics are comparable.
LEGACY = {
    "checksum": -1.4945257963485832,
    "inverse_vol": [
        0.2769053756047867,
        0.2285874432034147,
        0.22051591005757276,
        0.14960604341371342,
        0.12438522772051247,
    ],
    "min_variance": [
        0.5332288069590561,
        0.042330058440517564,
        0.1679463221062297,
        0.20523766611199865,
        0.051257146382198124,
    ],
    "max_sharpe": [
        0.0,
        0.46813396611698016,
        0.5061351243188195,
        0.025730909564200405,
        9.56674210386985e-17,
    ],
    "min_cvar": [
        0.49193449601914346,
        0.07416889202980094,
        0.20539832395318408,
        0.1942725087759951,
        0.0342257792218764,
    ],
    "hrp": [
        0.2820810801272635,
        0.19222767988845546,
        0.27263332599910006,
        0.1496271489311628,
        0.10343076505401816,
    ],
    "bootstrap_inverse_vol": [
        0.28050975149727114,
        0.2303166295256979,
        0.21837269964413786,
        0.14845599116655006,
        0.12234492816634311,
    ],
    "bootstrap_hrp": [
        0.3456795366787295,
        0.20445277744431214,
        0.22996802504771754,
        0.13802118746796704,
        0.08187847336127375,
    ],
    "risk_contributions_hrp": [
        0.20611677603570536,
        0.20237236352214943,
        0.3162021648670566,
        0.12980728877353023,
        0.1455014068015584,
    ],
}
COLS = list("ABCDE")


def _parity_panel() -> pd.DataFrame:
    # exact copy of the recipe of the one-off generator
    rng = np.random.default_rng(7)
    z = rng.standard_normal((1500, 5))
    L = np.array([[0.010, 0.000, 0.000, 0.000, 0.000],
                  [0.006, 0.010, 0.000, 0.000, 0.000],
                  [0.003, 0.002, 0.012, 0.000, 0.000],
                  [-0.005, 0.004, 0.003, 0.017, 0.000],
                  [0.002, 0.001, 0.004, 0.002, 0.020]])
    mu = np.array([0.0004, 0.0006, 0.0002, 0.0008, 0.0003])
    x = z @ L.T + mu
    x[::50, 4] -= 0.06
    return pd.DataFrame(x, columns=COLS, index=pd.bdate_range("2015-01-01", periods=1500))


@pytest.fixture(scope="module")
def panel() -> pd.DataFrame:
    r = _parity_panel()
    assert np.isclose(r.to_numpy().sum(), LEGACY["checksum"], rtol=1e-12), (
        "numpy no longer draws the same stream for this seed: regenerate the numbers with the one-off generator "
        "kept with the migration notes")
    return r


@pytest.mark.parametrize("name, fn, tol", [
    ("inverse_vol", inverse_vol, {"rtol": 1e-10}),
    ("hrp", hrp, {"rtol": 1e-10}),
    ("min_variance", min_variance, {"atol": 1e-5}),
    ("max_sharpe", max_sharpe, {"atol": 1e-5}),
    ("min_cvar", min_cvar, {"atol": 1e-5}),
])
def test_parity_weights(panel, name, fn, tol):
    np.testing.assert_allclose(fn(panel).to_numpy(), LEGACY[name], **tol)


def test_parity_risk_contributions(panel):
    rc = risk_contributions(pd.Series(LEGACY["hrp"], index=COLS), panel.cov())
    np.testing.assert_allclose(rc.to_numpy(), LEGACY["risk_contributions_hrp"], rtol=1e-10)


@pytest.mark.parametrize("name, allocator", [("bootstrap_inverse_vol", inverse_vol), ("bootstrap_hrp", hrp)])
def test_parity_bootstrap_weights_is_statistical(panel, name, allocator):
    w = bootstrap_weights(panel, allocator, n=50, seed=3)
    np.testing.assert_allclose(w.to_numpy(), LEGACY[name], atol=0.01)
