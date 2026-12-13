"""Scenario paths: common-index block bootstrap and mean shifts by assumption."""

import numpy as np
import pandas as pd
import pytest

from oq_tools.retirement import brl_scenarios as sc

RF = ["SELIC", "IMAB5"]
ASSETS = {
    "SP": {"block": "SP"},
    "XUS": {"block": "XUS"},
    "GLD": {"block": "GOLD"},
    "MF": {"block": "MF"},
    "RSST": {"exposures": {"SP": 1.0, "MF": 1.0}, "funded_leverage": 1.0},
    "GDE": {"exposures": {"SP": 0.9, "GOLD": 0.9}, "funded_leverage": 0.8},
    "VT": {},
}
CENTRAL = {"real_rate": 0.05, "equity": 0.05, "alpha_cut": 0.5, "gold": 0.01, "fx": 0.0}


def monthly(seed: int = 7, months: int = 360) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    def draw(mean: float, sd: float) -> np.ndarray:
        return rng.normal(mean, sd, months)

    d = {"cash_usd": draw(0.002, 0.001), "us_cpi": draw(0.002, 0.002), "fx": draw(0.003, 0.03),
         "ipca": draw(0.005, 0.002), "SP_usd": draw(0.009, 0.04), "XUS_usd": draw(0.006, 0.045),
         "GLD_usd": draw(0.005, 0.04), "MF_usd": draw(0.006, 0.03), "ust_usd": draw(0.003, 0.02),
         "SELIC": draw(0.009, 0.001)}
    d["cdi"] = d["SELIC"] + 0.0001
    d["IMAB5"] = d["SELIC"] + draw(0.002, 0.004)
    d["RSST_usd"] = d["SP_usd"] + d["MF_usd"] - d["cash_usd"] + draw(0.001, 0.005)
    d["GDE_usd"] = 0.9 * d["SP_usd"] + 0.9 * d["GLD_usd"] - 0.8 * d["cash_usd"] + draw(0.001, 0.005)
    d["VT_usd"] = 0.6 * d["SP_usd"] + 0.4 * d["XUS_usd"] + 0.2 * d["MF_usd"] + draw(0.001, 0.005)
    for a in ASSETS:
        usd = d[f"{a}_usd"]
        d[a] = (1 + usd) * (1 + d["fx"]) - 1
    return pd.DataFrame(d, index=pd.period_range("1996-01", periods=months, freq="M"))


@pytest.fixture(scope="module")
def d() -> pd.DataFrame:
    return monthly()


NAMES = sc.columns(RF, ASSETS)


def real_annual(R, a, b):
    return np.mean(np.log1p(R[:, NAMES.index(a)]) - np.log1p(R[:, NAMES.index(b)])) * 12


def cut(d, assets=ASSETS, params=CENTRAL):
    """Effect of going from no alpha cut to a full one, per column."""
    return sc.shifts(d, RF, assets, {**params, "alpha_cut": 1.0}) - sc.shifts(d, RF, assets,
                                                                              {**params, "alpha_cut": 0.0})


def premium(d, column):
    return float(np.mean(np.log1p(d[column]) - np.log1p(d["cash_usd"])))


# --- bootstrap ---------------------------------------------------------------------------------------------------

def test_block_indices_shape_and_reproduction():
    a = sc.block_indices(T=360, H=720, block=12, n=50, seed=42)
    assert a.shape == (720, 50) and a.dtype == np.int32
    assert a.min() >= 0 and a.max() < 360
    assert (a == sc.block_indices(360, 720, 12, 50, 42)).all()
    assert (np.diff(a[:12, 0]) == 1).all()  # contiguous block
    assert not (a == sc.block_indices(360, 720, 12, 50, 43)).all()


@pytest.mark.parametrize("block", [0, 13])
def test_block_indices_rejects_a_block_longer_than_the_history(block):
    with pytest.raises(ValueError, match="block must be between"):
        sc.block_indices(12, 24, block, 1, 0)


def test_block_indices_are_not_circular_by_default():
    starts = np.random.default_rng(42).integers(0, 360 - 12 + 1, size=(2, 3))
    want = (starts[:, None, :] + np.arange(12)[None, :, None]).reshape(24, 3)
    assert (sc.block_indices(360, 24, 12, 3, 42) == want).all()


def test_circular_blocks_wrap_around_the_end():
    a = sc.block_indices(T=24, H=600, block=6, n=50, seed=1, circular=True)
    assert a.shape == (600, 50) and a.min() == 0 and a.max() == 23
    step = np.diff(a.reshape(100, 6, 50), axis=1)
    assert set(np.unique(step)) == {1, -23}  # inside a block: the next month, or back to the first one


def test_circular_blocks_weigh_every_month_alike():
    def ratio(circular):
        count = np.bincount(sc.block_indices(24, 60, 6, 20_000, 3, circular=circular).ravel(), minlength=24)
        return count.min() / count.max()

    assert ratio(True) > 0.9 and ratio(False) < 0.3  # not circular: the first month enters one block in 19


def test_apply_moves_the_mean_and_keeps_volatility_and_correlation():
    R = np.random.default_rng(0).normal(0.01, 0.05, (360, 3))
    s = np.array([0.002, -0.001, 0.0])
    before, after = np.log1p(R), np.log1p(sc.apply(R, s))
    assert after.mean(0) - before.mean(0) == pytest.approx(s, abs=1e-12)
    assert after.std(0) == pytest.approx(before.std(0))
    assert np.corrcoef(after.T) == pytest.approx(np.corrcoef(before.T))


def test_apply_never_goes_below_minus_100():
    assert (sc.apply(np.array([[-0.9]]), np.array([-0.5])) > -1).all()


def test_matrix_column_order(d):
    R, names = sc.matrix(d, RF, ASSETS)
    assert names == NAMES == [*RF, *ASSETS, "cdi", "ipca"]
    assert R.shape == (len(d), len(names))
    assert (R[:, names.index("VT")] == d["VT"]).all()


# --- exposures and shifts ----------------------------------------------------------------------------------------

def test_exposures_of_fixed_block_and_regression_assets(d):
    betas, alpha = sc.exposures(d, ASSETS)
    assert list(betas.columns) == ["SP", "XUS", "GOLD", "MF", "UST"]
    assert betas.loc["GDE"].tolist() == [0.9, 0.0, 0.9, 0.0, 0.0]
    assert betas.loc["SP"].tolist() == [1.0, 0, 0, 0, 0] and alpha["SP"] == 0
    assert betas.loc["GLD", "GOLD"] == 1 and alpha["GLD"] == 0
    assert betas.loc["VT", ["SP", "XUS", "MF"]].tolist() == pytest.approx([0.6, 0.4, 0.2], abs=0.05)
    assert alpha["VT"] > 0


def test_central_reaches_the_real_rate(d):
    R, _ = sc.matrix(d, RF, ASSETS)
    Ra = sc.apply(R, sc.shifts(d, RF, ASSETS, CENTRAL))
    assert real_annual(Ra, "SELIC", "ipca") == pytest.approx(np.log1p(0.05), abs=1e-9)
    assert real_annual(Ra, "cdi", "ipca") - real_annual(R, "cdi", "ipca") == pytest.approx(
        real_annual(Ra, "SELIC", "ipca") - real_annual(R, "SELIC", "ipca"))


def test_central_reaches_the_real_equity_return_with_no_real_fx_move(d):
    R, _ = sc.matrix(d, RF, ASSETS)
    Ra = sc.apply(R, sc.shifts(d, RF, ASSETS, CENTRAL))
    assert real_annual(Ra, "SP", "ipca") == pytest.approx(np.log1p(0.05), abs=1e-9)


def test_stacked_assets_follow_the_equity_assumption(d):
    moved = sc.shifts(d, RF, ASSETS, {**CENTRAL, "equity": 0.03}) - sc.shifts(d, RF, ASSETS, CENTRAL)
    sp = moved[NAMES.index("SP")]
    assert sp * 12 == pytest.approx(np.log1p(0.03) - np.log1p(0.05))
    assert moved[NAMES.index("RSST")] == pytest.approx(sp)
    assert moved[NAMES.index("GDE")] == pytest.approx(0.9 * sp)
    assert moved[NAMES.index("SELIC")] == 0 and moved[NAMES.index("GLD")] == 0


def test_inflation_is_not_shifted(d):
    assert sc.shifts(d, RF, ASSETS, CENTRAL)[NAMES.index("ipca")] == 0


def test_alpha_cut(d):
    betas, alpha = sc.exposures(d, ASSETS)
    moved, mf = cut(d), premium(d, "MF_usd")
    assert mf > 0
    assert moved[NAMES.index("MF")] == pytest.approx(-mf)
    assert moved[NAMES.index("VT")] == pytest.approx(-max(alpha["VT"], 0) / 12 - betas.loc["VT", "MF"] * mf)
    assert moved[NAMES.index("RSST")] == pytest.approx(-max(alpha["RSST"], 0) / 12 - mf)


def test_the_cut_removes_positive_alpha_only(d, monkeypatch):
    betas, alpha = sc.exposures(d, ASSETS)
    alpha = alpha.copy()
    alpha["RSST"], alpha["VT"] = -0.015, 0.02
    monkeypatch.setattr(sc, "exposures", lambda *a, **k: (betas, alpha))
    moved, mf = cut(d), premium(d, "MF_usd")
    assert moved[NAMES.index("RSST")] == pytest.approx(-mf)  # the structural cost stays
    assert moved[NAMES.index("VT")] == pytest.approx(-0.02 / 12 - betas.loc["VT", "MF"] * mf)


# --- one rule for equity exposure above 1 ------------------------------------------------------------------------

def test_fixed_weights_and_regression_get_the_same_cut(d, monkeypatch):
    assets = {**ASSETS, "FIXED": {"exposures": {"SP": 1.5}}, "REG": {}}
    d = d.assign(FIXED=d["SP"], FIXED_usd=d["SP_usd"], REG=d["SP"], REG_usd=d["SP_usd"])
    betas, alpha = sc.exposures(d, assets)
    betas, alpha = betas.copy(), alpha.copy()
    betas.loc["REG"] = [1.5, 0.0, 0.0, 0.0, 0.0]
    alpha["FIXED"] = alpha["REG"] = 0.0
    monkeypatch.setattr(sc, "exposures", lambda *a, **k: (betas, alpha))
    names = sc.columns(RF, assets)
    moved = cut(d, assets)
    sp_excess = premium(d, "SP_usd") + np.log1p(0.05) / 12 - np.mean(np.log1p(d["SP_usd"]) - np.log1p(d["us_cpi"]))
    assert sp_excess > 0
    assert moved[names.index("FIXED")] == pytest.approx(-(0.5 / 1.5) * 1.5 * sp_excess)
    assert moved[names.index("REG")] == moved[names.index("FIXED")]


def test_funded_leverage_is_not_cut(d):
    assets = {**ASSETS, "GDE": {"exposures": {"SP": 1.5}, "funded_leverage": 0.5}}
    betas, alpha = sc.exposures(d, assets)
    assert betas.loc["GDE", "SP"] == 1.5
    assert cut(d, assets)[NAMES.index("GDE")] == pytest.approx(-max(alpha["GDE"], 0) / 12)


def test_exposure_up_to_1_is_not_cut(d, monkeypatch):
    betas, alpha = sc.exposures(d, ASSETS)
    betas, alpha = betas.copy(), alpha.copy()
    betas.loc["VT"] = [0.6, 0.4, 0.0, 0.0, 0.0]
    alpha["VT"] = 0.0
    monkeypatch.setattr(sc, "exposures", lambda *a, **k: (betas, alpha))
    assert cut(d)[NAMES.index("VT")] == pytest.approx(0.0)


# --- fixed-income premium ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("target", [0.0, 0.01, 0.02])
def test_bond_premium_over_the_policy_rate(d, target):
    R, _ = sc.matrix(d, RF, ASSETS)
    Ra = sc.apply(R, sc.shifts(d, RF, ASSETS, {**CENTRAL, "bond_premium": target}))
    assert real_annual(Ra, "IMAB5", "SELIC") == pytest.approx(np.log1p(target), abs=1e-9)
    assert real_annual(Ra, "SELIC", "ipca") == pytest.approx(np.log1p(0.05), abs=1e-9)


def test_without_bond_premium_the_historical_one_stays(d):
    R, _ = sc.matrix(d, RF, ASSETS)
    Ra = sc.apply(R, sc.shifts(d, RF, ASSETS, CENTRAL))
    assert real_annual(Ra, "IMAB5", "SELIC") == pytest.approx(real_annual(R, "IMAB5", "SELIC"))


def test_bond_premium_is_proportional_between_indices():
    rng = np.random.default_rng(5)
    selic = rng.normal(0.008, 0.001, 360)
    d = pd.DataFrame({"SELIC": selic, "B5": selic + 0.001 + rng.normal(0, 0.002, 360),
                      "B5P": selic + 0.002 + rng.normal(0, 0.004, 360)})
    hist = {k: np.mean(np.log1p(d[k]) - np.log1p(d["SELIC"])) for k in ("B5", "B5P")}
    shift = sc.bond_premium_shift(d, ["SELIC", "B5", "B5P"], 0.01)
    assert shift["SELIC"] == 0
    assert shift["B5P"] == pytest.approx(np.log1p(0.01) / 12 - hist["B5P"])
    assert shift["B5"] == pytest.approx(np.log1p(0.01) / 12 * hist["B5"] / hist["B5P"] - hist["B5"])


def test_bond_premium_needs_an_index_above_the_base():
    d = pd.DataFrame({"SELIC": [0.01, 0.01], "B5": [0.0, 0.0]})
    with pytest.raises(ValueError, match="premium over"):
        sc.bond_premium_shift(d, ["SELIC", "B5"], 0.01)
    with pytest.raises(ValueError, match="premium over"):
        sc.bond_premium_shift(d, ["SELIC"], 0.01)


# --- validation --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("column", ["VT_usd", "us_cpi"])
def test_a_missing_column_is_named(d, column):
    with pytest.raises(ValueError, match=column):
        sc.shifts(d.drop(columns=column), RF, ASSETS, CENTRAL)


def test_matrix_names_a_missing_column(d):
    with pytest.raises(ValueError, match="IMAB5"):
        sc.matrix(d.drop(columns="IMAB5"), RF, ASSETS)


@pytest.mark.parametrize(("spec", "message"), [
    ({"block": "SP", "exposures": {"SP": 1.0}}, "not both"),
    ({"block": "EM"}, "unknown block"),
    ({"exposures": {"EM": 1.0}}, "unknown block"),
    ({"funded_leverage": -0.1}, "funded_leverage"),
    ({"leverage": 1.0}, "unknown key"),
])
def test_rejects_bad_asset_specs(d, spec, message):
    with pytest.raises(ValueError, match=message):
        sc.exposures(d, {"VT": spec})


@pytest.mark.parametrize("params", [{**CENTRAL, "h": 0.5}, {"equity": 0.05}])
def test_rejects_bad_params(d, params):
    with pytest.raises(ValueError, match="params"):
        sc.shifts(d, RF, ASSETS, params)
