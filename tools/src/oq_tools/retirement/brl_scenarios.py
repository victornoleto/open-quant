"""Scenario paths for `brl_lifecycle`: block bootstrap (circular on request) with indices common to every plan and, on top of it, a shift of
the means by explicit assumptions that keeps volatility, correlation and tails.

Ported and adapted from the legacy life-cycle study (`bt/scenarios.py`), not rewritten. The other samplers do not
cover it: `retirement.montecarlo.draw` draws daily blocks of variable size one scenario at a time, and
`validation.bootstrap.stationary_indices` resamples a single series with random block lengths.

Everything is in monthly log returns. `d` is a monthly DataFrame already cut to the window, with one column per
fixed-income index, per asset (`a` in BRL and `a_usd`), the blocks (SP_usd, XUS_usd, GLD_usd, MF_usd, ust_usd),
cash_usd, us_cpi, fx (USD in BRL), cdi and ipca. An equity asset is described by exposures to the blocks, in excess
of USD cash, through one of:

    {"block": "SP"}                                 the asset is the block: beta 1, alpha 0
    {"exposures": {...}, "funded_leverage": x}      fixed weights; alpha is the mean residual
    {} or {"funded_leverage": x}                    OLS regression with intercept

What is left over is the historical alpha, which `alpha_cut` removes when positive.

One cut rule for every asset: equity exposure (SP + XUS) above 1 that the asset does not fund is leverage without a
financing cost, so its share of the equity premium is cut like alpha. `funded_leverage` (default 0) is the leverage
paid at the cash rate, already inside the asset's return: full exposure minus 1 (RSST 1.0, GDE 0.8, NTSX 0.5).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd

BLOCKS = {"SP": "SP_usd", "XUS": "XUS_usd", "GOLD": "GLD_usd", "MF": "MF_usd", "UST": "ust_usd"}
_PARAMS = ("real_rate", "equity", "gold", "fx", "alpha_cut")  # bond_premium is optional
_SPEC_KEYS = ("block", "exposures", "funded_leverage")


def _require(d: pd.DataFrame, columns: Sequence[str]) -> None:
    if missing := [c for c in columns if c not in d.columns]:
        raise ValueError(f"the monthly frame lacks column(s) {missing}")


def _log(d: pd.DataFrame, column: str) -> np.ndarray:
    return np.log1p(d[column].to_numpy(float))


def block_indices(T: int, H: int, block: int, n: int, seed: int, *, circular: bool = False) -> np.ndarray:
    """(H, n) row indices into a history of T months: n paths of consecutive blocks of `block` months. `circular`
    lets a block start in any month and wrap to the first one, so every month is drawn equally often; without it (the
    legacy draw) the first and last `block` - 1 months come up less."""
    if not 1 <= block <= T:
        raise ValueError(f"block must be between 1 and the {T} months of history, got {block}")
    rng = np.random.default_rng(seed)
    nb = -(-H // block)
    starts = rng.integers(0, T if circular else T - block + 1, size=(nb, n))
    idx = (starts[:, None, :] + np.arange(block)[None, :, None]).reshape(nb * block, n)[:H] % T
    return idx.astype(np.int32)


def apply(R: np.ndarray, shift: np.ndarray) -> np.ndarray:
    """Returns `R` with `shift` added to each column's log return."""
    return np.expm1(np.log1p(R) + shift)


def columns(rf: Sequence[str], assets: Mapping[str, dict]) -> list[str]:
    """Column order of `matrix` and `shifts`."""
    return [*rf, *assets, "cdi", "ipca"]


def matrix(d: pd.DataFrame, rf: Sequence[str], assets: Mapping[str, dict]) -> tuple[np.ndarray, list[str]]:
    """(months, columns) of BRL returns and the column names."""
    names = columns(rf, assets)
    _require(d, names)
    return d[names].to_numpy(float), names


def _check_spec(asset: str, spec: dict) -> None:
    if unknown := sorted(set(spec) - set(_SPEC_KEYS)):
        raise ValueError(f"asset {asset}: unknown key(s) {unknown}; known keys are {list(_SPEC_KEYS)}")
    if "block" in spec and "exposures" in spec:
        raise ValueError(f"asset {asset}: give block or exposures, not both")
    used = [spec["block"]] if "block" in spec else list(spec.get("exposures", {}))
    if unknown := [k for k in used if k not in BLOCKS]:
        raise ValueError(f"asset {asset}: unknown block(s) {unknown}; blocks are {list(BLOCKS)}")
    if spec.get("funded_leverage", 0) < 0:
        raise ValueError(f"asset {asset}: funded_leverage cannot be negative")


def exposures(d: pd.DataFrame, assets: Mapping[str, dict]) -> tuple[pd.DataFrame, pd.Series]:
    """Betas (asset x block) and annual log alpha, on returns in excess of USD cash."""
    for a, spec in assets.items():
        _check_spec(a, spec)
    _require(d, ["cash_usd", *BLOCKS.values(), *(f"{a}_usd" for a, s in assets.items() if "block" not in s)])
    cash = _log(d, "cash_usd")
    X = np.column_stack([_log(d, c) - cash for c in BLOCKS.values()])
    rows, alpha = {}, {}
    for a, spec in assets.items():
        if "block" in spec:
            b, al = np.array([float(k == spec["block"]) for k in BLOCKS]), 0.0
        elif "exposures" in spec:
            b = np.array([float(spec["exposures"].get(k, 0.0)) for k in BLOCKS])
            al = float(np.mean(_log(d, f"{a}_usd") - cash - X @ b)) * 12
        else:
            coef, *_ = np.linalg.lstsq(np.column_stack([np.ones(len(d)), X]), _log(d, f"{a}_usd") - cash, rcond=None)
            al, b = float(coef[0]) * 12, coef[1:]
        rows[a], alpha[a] = b, al
    return pd.DataFrame(rows, index=list(BLOCKS)).T, pd.Series(alpha)


def bond_premium_shift(d: pd.DataFrame, rf: Sequence[str], premium: float, *, base: str = "SELIC") -> dict[str, float]:
    """Monthly log shift per fixed-income index so that the one with the highest historical premium over `base`
    earns `premium` a year over it; the others keep their historical proportion to it. `base` does not move."""
    _require(d, [base, *rf])
    hist = {k: float(np.mean(_log(d, k) - _log(d, base))) for k in rf}
    others = [k for k in rf if k != base]
    anchor = max(others, key=hist.get, default=None)
    if anchor is None or hist[anchor] <= 0:
        raise ValueError(f"no index in {list(rf)} earned a premium over {base} in the window: nothing to scale")
    target = np.log1p(premium) / 12
    return {k: 0.0 if k == base else target * hist[k] / hist[anchor] - hist[k] for k in rf}


def shifts(d: pd.DataFrame, rf: Sequence[str], assets: Mapping[str, dict], params: Mapping[str, float], *,
           base: str = "SELIC") -> np.ndarray:
    """Monthly log shift per column of `matrix` under the assumptions `params`, all per year: real_rate (Brazilian
    real rate of `base`), equity (real USD return of the SP block, XUS moving with it), gold (real USD return),
    fx (real change of the dollar), alpha_cut (share of positive alpha removed) and, optionally, bond_premium."""
    if unknown := sorted(set(params) - {*_PARAMS, "bond_premium"}):
        raise ValueError(f"unknown params key(s) {unknown}; known keys are {[*_PARAMS, 'bond_premium']}")
    if missing := [k for k in _PARAMS if k not in params]:
        raise ValueError(f"missing params key(s) {missing}")
    betas, alpha = exposures(d, assets)
    _require(d, [base, *rf, "ipca", "SP_usd", "XUS_usd", "us_cpi", "GLD_usd", "MF_usd", "cash_usd", "fx"])
    h = params["alpha_cut"]
    delta = {
        "SP": np.log1p(params["equity"]) / 12 - np.mean(_log(d, "SP_usd") - _log(d, "us_cpi")),
        "GOLD": np.log1p(params["gold"]) / 12 - np.mean(_log(d, "GLD_usd") - _log(d, "us_cpi")),
        "MF": -h * max(np.mean(_log(d, "MF_usd") - _log(d, "cash_usd")), 0.0),  # cuts a positive premium only
        "UST": 0.0,
    }
    delta["XUS"] = delta["SP"]
    d_fx = np.log1p(params["fx"]) / 12 - np.mean(_log(d, "fx") + _log(d, "us_cpi") - _log(d, "ipca"))
    d_rate = np.log1p(params["real_rate"]) / 12 - np.mean(_log(d, base) - _log(d, "ipca"))
    rf_d = (bond_premium_shift(d, rf, params["bond_premium"], base=base) if "bond_premium" in params
            else dict.fromkeys(rf, 0.0))
    # monthly log equity premium over USD cash, with the assumption already applied
    excess = {k: float(np.mean(_log(d, BLOCKS[k]) - _log(d, "cash_usd"))) + delta[k] for k in ("SP", "XUS")}
    dvec = np.array([delta[k] for k in BLOCKS])
    out = []
    for n in columns(rf, assets):
        if n in rf:
            out.append(d_rate + rf_d[n])
        elif n == "cdi":
            out.append(d_rate)
        elif n == "ipca":
            out.append(0.0)
        else:
            # negative alpha (financing or structure cost) is not sample luck, so it stays
            v = float(betas.loc[n].to_numpy() @ dvec) - h * max(alpha[n], 0.0) / 12 + d_fx
            b = betas.loc[n]
            exposure = b["SP"] + b["XUS"]
            unfunded = max(exposure - 1 - assets[n].get("funded_leverage", 0.0), 0.0)
            if unfunded > 0:
                equity = b["SP"] * excess["SP"] + b["XUS"] * excess["XUS"]
                v -= h * unfunded / exposure * max(equity, 0.0)
            out.append(v)
    return np.array(out)
