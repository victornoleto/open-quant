"""Study static-leverage/003: the fund series of the mixes (RSST, GDE, ZROZ, AVUV, SPMO, UPRO, SSO, TMF, 2x ZROZ, T-bills), the SPMO proxy, the
premium haircuts and the count of trials. The rules of study return-stacking/000 (RSSTSIM) and of studies static-leverage/002 and static-leverage/000 (expense-ratio rule,
splice, schedules) are imported from their files, not copied.

Everything takes the `load_prices` frame or plain series, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
ER = META["costs"]["er"]                      # % a year, registered before the run
FUNDS = ("SPY", "RSST", "GDE", "ZROZ", "AVUV", "SPMO", "UPRO", "SSO", "TMF", "ZROZ2X", "TBILL")
WEIGHTS = {"ZMIX": {"RSST": 0.40, "GDE": 0.35, "ZROZ": 0.25},
           "ZAV": {"RSST": 0.40, "GDE": 0.30, "ZROZ": 0.20, "AVUV": 0.10},
           "NOB": {"RSST": 0.50, "GDE": 0.30, "AVUV": 0.20},
           "EVEN": {"RSST": 0.40, "GDE": 0.40, "AVUV": 0.10, "SPMO": 0.10},
           "HALF": {"RSST": 0.50, "GDE": 0.50},
           "R40G60": {"RSST": 0.40, "GDE": 0.60},
           "NOB_SSO": {"RSST": 0.40, "GDE": 0.30, "AVUV": 0.20, "SSO": 0.10},
           "R30G60S10": {"RSST": 0.30, "GDE": 0.60, "SSO": 0.10},
           "R10G90": {"RSST": 0.10, "GDE": 0.90},
           "ZMIX_2XZROZ": {"RSST": 0.40, "GDE": 0.35, "ZROZ2X": 0.25},
           "ZMIX_TMF": {"RSST": 0.40, "GDE": 0.35, "TMF": 0.25},
           "TMF13": {"RSST": 0.47, "GDE": 0.40, "TMF": 0.13},
           "ZUPRO": {"RSST": 0.40, "GDE": 0.30, "ZROZ": 0.20, "UPRO": 0.10},
           "REL": {"RSST": 0.40, "GDE": 0.40, "AVUV": 0.10, "UPRO": 0.10},
           "R40G50U10": {"RSST": 0.40, "GDE": 0.50, "UPRO": 0.10},
           "C32": {"RSST": 0.50, "UPRO": 0.25, "ZROZ": 0.25},
           "RSST100": {"RSST": 1.0}, "GDE100": {"GDE": 1.0}, "AVUV100": {"AVUV": 1.0}, "SPMO100": {"SPMO": 1.0},
           "ZROZ100": {"ZROZ": 1.0},
           "SPY": {"SPY": 1.0}}
NAMES = tuple(WEIGHTS)
GRIDS = {k: tuple(v) for k, v in META["grids"].items() if isinstance(v, list) and k != "union_over"}
UNION_OVER = tuple(META["grids"]["union_over"])
PAIRS = {"GDE": "GDESIM", "ZROZ": "ZROZSIM", "AVUV": "VBRSIM", "UPRO": "UPROSIM", "SSO": "SSOSIM", "TMF": "TMFSIM"}


@cache
def load_006():
    """Study return-stacking/000's core (its RSSTSIM stand-in) loaded from its file, under another module name."""
    spec = importlib.util.spec_from_file_location("core_006", STUDIES / "return-stacking/000-return-stacked-core" / "src" / "core.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_005():
    return load_006().load_005()


def load_003():
    return load_005().load_003()


# ---- the expense-ratio rule and the SPMO proxy -----------------------------------------------------

def er_rules(px: pd.DataFrame) -> dict:
    """Study static-leverage/002's rule for each fund with a simulated series before launch."""
    s5 = load_005()
    return {fund: s5.er_rule(px[fund].dropna(), px[sim].dropna(), ER[fund]) for fund, sim in PAIRS.items()}


def fit_spmo(spy: pd.Series, spmo: pd.Series, mom: pd.Series, start: str, end: str) -> dict:
    """Least squares of the daily return of the real SPMO less SPY's on the daily MOM factor (a fraction) with an intercept,
    between `start` and `end`. The result is the proxy of SPMO before its launch: SPY + alpha + beta x MOM."""
    d = pd.concat([spmo.pct_change() - spy.pct_change(), mom], axis=1, keys=["y", "x"], sort=True).dropna().loc[start:end]
    X = np.column_stack([np.ones(len(d)), d["x"].to_numpy()])
    alpha, beta = np.linalg.lstsq(X, d["y"].to_numpy(), rcond=None)[0]
    res = d["y"].to_numpy() - X @ np.array([alpha, beta])
    month = lambda x: (1 + x).groupby(x.index.to_period("M")).prod() - 1  # noqa: E731
    fit = pd.Series(X @ np.array([alpha, beta]), d.index) + spy.pct_change().reindex(d.index)
    act = spmo.pct_change().reindex(d.index)
    cagr = lambda x: float((1 + x).prod() ** (365.25 / (x.index[-1] - x.index[0]).days) - 1)  # noqa: E731
    return {"alpha_day": float(alpha), "alpha_per_year": float(alpha * TRADING_DAYS), "beta": float(beta), "n": int(len(d)),
            "r2": float(1 - res.var() / d["y"].var()), "corr_daily": float(act.corr(fit)),
            "corr_monthly": float(month(act).corr(month(fit))),
            "tracking_error_monthly": float((month(act) - month(fit)).std() * np.sqrt(12)),
            "cagr_actual": cagr(act), "cagr_proxy": cagr(fit)}


def spmo_before(spy: pd.Series, mom: pd.Series, alpha_day: float, beta: float) -> pd.Series:
    """Daily returns of the SPMO proxy: SPY + alpha + beta x MOM, on the days both exist (the first, a missing return, is the base day)."""
    r = spy.pct_change()
    return r + alpha_day + beta * mom.reindex(r.index)


def build_funds(px: pd.DataFrame, mom: pd.Series, er_pre: dict, spmo_fit: dict | None = None, spmo_alpha: bool = True) -> pd.DataFrame:
    """The eleven fund series (columns `FUNDS`, levels, 1 on the first common day) from the `load_prices` frame and the MOM factor
    (daily, a fraction): each real fund from its launch, spliced by returns onto its simulated series less the expense ratio
    `er_pre[fund]` (% a year, 0 when absent) before the launch. RSST is study return-stacking/000's (RSSTSIM before 2023-09-06), SPMO the proxy
    fitted by `fit_spmo` over the real fund's own history (`spmo_alpha` False drops its intercept), SPY is SPYSIM (no expense
    ratio), 2x ZROZ is `ZROZSIM?L=2` and TBILL is CASHX."""
    p3 = load_003()
    spy = px["SPYSIM"].dropna()
    spmo = px["SPMO"].dropna()
    fit = spmo_fit or fit_spmo(spy, spmo, mom, str((spmo.index[0] + pd.Timedelta(days=1)).date()), "2026-09-30")
    funds = {"SPY": spy / spy.iloc[0],
             "RSST": p3.splice(px["RSST"].dropna(), px["RSSTSIM"].dropna().pct_change()),     # study return-stacking/000's base: RSSTSIM, no extra expense ratio
             "SPMO": p3.splice(spmo, spmo_before(spy, mom, fit["alpha_day"] if spmo_alpha else 0.0, fit["beta"]))}
    for fund, sim in PAIRS.items():
        funds[fund] = p3.splice(px[fund].dropna(), p3.less_er(px[sim].dropna().pct_change(), er_pre.get(fund, 0.0) / 100))
    z2 = px["ZROZSIM?L=2"].dropna()
    funds["ZROZ2X"] = z2 / z2.iloc[0]
    cash = px["CASHX"].dropna()
    funds["TBILL"] = cash / cash.iloc[0]
    out = pd.DataFrame(funds)[list(FUNDS)].dropna()
    return out / out.iloc[0]


# ---- the premiums of the diversifiers --------------------------------------------------------------

def solve_drag(r: np.ndarray, target: float) -> float:
    """The constant daily drag d with prod(1 + r - d) = `target` (a growth over the days of `r`), by bisection: the log growth
    falls with d, from above the target at d = -0.5 to minus infinity at the edge 1 + min(r) of its domain."""
    r = np.asarray(r, dtype=float)
    goal = np.log(target)
    lo, hi = -0.5, float(r.min()) + 1 - 1e-12
    for _ in range(200):
        mid = (lo + hi) / 2
        if np.log1p(r - mid).sum() > goal:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-17:
            break
    return (lo + hi) / 2


def drag_for(leg: np.ndarray, base: np.ndarray, level: float) -> float:
    """The drag that takes the growth of `leg` to the geometric blend of its own (weight `level`) and `base`'s (1 - level)."""
    if level >= 1.0:
        return 0.0
    target = np.exp(level * np.log1p(leg).sum() + (1 - level) * np.log1p(base).sum())
    return solve_drag(leg, float(target))


def haircut(funds: pd.DataFrame, aux: pd.DataFrame, level: float, cpi_cagr: float) -> tuple[pd.DataFrame, dict]:
    """The funds with `level` of each diversifier's premium (1 = all, 0.5 = half, 0 = none) over the days of `funds`; `aux` holds
    the levels of GLDSIM, TLTSIM and CASHX on the same days. Each leg keeps its daily returns less a constant drag so that its
    growth over the window is the blend of its own and its baseline's: gold (GLDSIM) against inflation (the CPI at its own
    CAGR), trend (r(RSST) - r(SPY) + r(CASHX)) against cash, ZROZ and TLT against cash, AVUV and SPMO against SPY. The funds are
    rebuilt with their own leverage (GDE less 0.9 of the gold drag, RSST less the trend drag, 2x ZROZ less twice the ZROZ drag,
    TMF less three times the TLT drag); SPY, UPRO, SSO and TBILL do not change. Returns the levels and the drags per day."""
    r = funds.pct_change().iloc[1:]
    a = aux.pct_change().iloc[1:]
    n = len(r)
    cpi = np.full(n, (1 + cpi_cagr) ** (1 / TRADING_DAYS) - 1)
    leg = {"gold": (a["GLDSIM"].to_numpy(), cpi),
           "trend": ((r["RSST"] - r["SPY"] + a["CASHX"]).to_numpy(), a["CASHX"].to_numpy()),
           "zroz": (r["ZROZ"].to_numpy(), a["CASHX"].to_numpy()),
           "tlt": (a["TLTSIM"].to_numpy(), a["CASHX"].to_numpy()),
           "avuv": (r["AVUV"].to_numpy(), r["SPY"].to_numpy()),
           "spmo": (r["SPMO"].to_numpy(), r["SPY"].to_numpy())}
    d = {k: drag_for(x, b, level) for k, (x, b) in leg.items()}
    h = r.copy()
    h["GDE"] = r["GDE"] - 0.9 * d["gold"]
    h["RSST"] = r["RSST"] - d["trend"]
    h["ZROZ"] = r["ZROZ"] - d["zroz"]
    h["ZROZ2X"] = r["ZROZ2X"] - 2 * d["zroz"]
    h["TMF"] = r["TMF"] - 3 * d["tlt"]
    h["AVUV"] = r["AVUV"] - d["avuv"]
    h["SPMO"] = r["SPMO"] - d["spmo"]
    lv = pd.concat([pd.DataFrame([np.ones(len(h.columns))], [funds.index[0]], h.columns), (1 + h).cumprod()])
    return lv, d


# ---- trials ----------------------------------------------------------------------------------------

def _embed(grid: np.ndarray, over: tuple, funds: tuple) -> np.ndarray:
    """The weight vectors (in units of the step) of a grid over `funds`, as rows over the funds `over`."""
    out = np.zeros((len(grid), len(over)), dtype=np.int64)
    for j, f in enumerate(funds):
        out[:, over.index(f)] = np.rint(grid[:, j] * 20).astype(np.int64)
    return out


def n_trials(rules: int | None = None) -> dict:
    """The honest count of configurations: the union of the weight vectors of the three grids over the seven funds, the four
    configurations off the grid, the rebuilt dynamic rules, the four walk-forward processes, and the family's total with the
    legacy gbm rules. `rules` is the number of rebuilt rules (938 from the grid by default)."""
    from sweep import grid
    union = np.unique(np.concatenate([_embed(grid(len(GRIDS[k])), UNION_OVER, GRIDS[k])
                                      for k in ("mixes_10626", "search_53130", "search_10626_zroz")]), axis=0)
    off_grid = 4                                         # ZMIX_2XZROZ, ZMIX_TMF, TMF13, SPY
    rules = META["dynamic"]["counts"]["rebuilt"] if rules is None else rules
    processes = 4
    total = len(union) + off_grid + rules + processes
    return {"union": int(len(union)), "off_grid": off_grid, "rules": int(rules), "processes": processes, "total": int(total),
            "legacy": int(sum(META["legacy_trials"].values())), "family": int(total + sum(META["legacy_trials"].values()))}
