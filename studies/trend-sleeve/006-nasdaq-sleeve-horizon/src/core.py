"""Study trend-sleeve/006: holding a leveraged Nasdaq-100 fund for 10, 20 and 30 years against QQQ, and the QLD / TQQQ rotation rules against the base slice.

Two parts. The horizon part is a vectorised account of one asset at a time over many paths (the 8 strategies of the legacy `ndx-letf-horizon`): the states come from `oq_tools.signals`, the account is a port of the legacy
`hz.py` (5 bps a side, a 15% tax on the gain realised in each year, the wealth read after the tax on the unrealised gain too), and the paths are the historical windows or a Monte Carlo (stationary bootstrap, a Student-t
and a three-state HMM fitted here in numpy). The rotation part builds the target weights of the legacy `sleeve-vs-letf-rotation` on `oq_tools.signals` and hands them to study return-stacking/004's simulator (through study trend-sleeve/005's
helpers), exactly as study trend-sleeve/005 does for its rules.

Study return-stacking/004's, portfolio/000's, trend-sleeve/001's, trend-sleeve/002's, trend-sleeve/003's, trend-sleeve/004's and trend-sleeve/005's code is loaded from their files, never copied and never edited. Everything takes plain arrays, series or frames, so the tests run on synthetic data.
"""

from __future__ import annotations

import importlib.util
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.signals.composite import rearm, vote
from oq_tools.signals.trend import aroon_signal, ar1_signal, band, ma_signal, realized_vol, sma, vol_rank_signal, vol_signal
from oq_tools.validation.bootstrap import stationary_indices

STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
COST = META["costs"]["base_bps"] / 10_000
TAX = META["tax"]["rate"]
PPY, WARM = 252, META["monte_carlo"]["warmup"]
STEP = 21                                                  # one entry every 21 sessions in the windows and one contribution every 21 sessions
COLS = ("X1", "X2", "X3", "SPY", "UPRO", "IEF")            # the columns of every panel of returns the engine reads
X1, X2, X3, SPY, UPRO, IEF = range(6)
MARKS = {10: 10 * PPY, 20: 20 * PPY, 30: 30 * PPY}         # sessions after the entry at which the wealth is read
T_MC = WARM + MARKS[30]
SEED, N_PATHS, CHUNK = META["monte_carlo"]["seed"], META["monte_carlo"]["paths"], META["monte_carlo"]["chunk"]
STRATS = ("X1_BH", "X2_BH", "X3_BH", "SPY_BH", "SMA_X2", "TAT-NDX200", "R08", "AROON_X2", "AROON_X3", "TAT-SMA200", "MIX-50")
COUNTED = ("X2_BH", "X3_BH", "SMA_X2", "TAT-NDX200", "R08", "MIX-50", "AROON_X2", "AROON_X3")
PRIM = ("X1", "SPY", "IEF")
DF_T = 4.0
ER_PRE = {fund: pct / 100.0 for fund, pct in META["costs"]["er"].items() if fund in ("UPRO", "SSO", "QLD", "TQQQ", "IEF", "ZROZ")}
SIM_OF = {"UPRO": "UPROSIM", "SSO": "SSOSIM", "QLD": "QLDSIM", "TQQQ": "TQQQSIM", "IEF": "IEFSIM", "ZROZ": "ZROZSIM"}
LEGS = ("SPY", "QQQ", "CASH", "UPRO", "SSO", "QLD", "TQQQ", "IEF", "ZROZ", "QLD12", "TQQQ12")
MOD12 = {"QLD12": "QLDSIM?L=1.2", "TQQQ12": "TQQQSIM?L=1.2"}
ROTATION = ("LRS_UPRO", "QUAD_K2", "REARM_T35D60", "REARM_T20D120", "OCTA_K6_QLD", "OCTA_K6_TQQQ")
REARM_PARAMS = {"REARM_T35D60": (35, 60), "REARM_T20D120": (20, 120)}
HORIZON_CANDIDATES = ("TAT-NDX200", "R08", "AROON_X3")
CANDIDATES = tuple(META["decision_rule"]["candidates"])


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_021():
    """Study trend-sleeve/005's core (`leg_levels`, `held_weights`, `two_asset`, `era_cagr`, `decide`), under another module name; it also loads studies return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/002, trend-sleeve/003 and trend-sleeve/004's code."""
    return _load("core_021", STUDIES / "trend-sleeve/005-aroon-vs-sma200" / "src" / "core.py")


def load_020():
    return load_021().load_020()


def load_019():
    return load_021().load_019()


def load_018():
    return load_021().load_018()


def load_017():
    return load_021().load_017()


def load_015():
    return load_021().load_015()


def load_013():
    return load_021().load_013()


def load_run_013():
    return load_021().load_run_013()


def load_run_015():
    return load_021().load_run_015()


# ---- the legs and the panels of returns -------------------------------------------------------------------------------

def leg_levels(px: pd.DataFrame) -> pd.DataFrame:
    """The daily levels of the legs (`LEGS`) from the frame of `load_prices`: SPY and QQQ are the index total return (SPYSIM, QQQSIM) and CASH is CASHX; UPRO, SSO, QLD, TQQQ, IEF and ZROZ are the real
    fund from its launch on its simulation less the stated expense ratio before it (study return-stacking/004's and trend-sleeve/004's rule); QLD12 and TQQQ12 are the store's 1.2x modifiers of the simulations (they charge the financing)."""
    p3 = load_013().load_003()
    cols = {"SPY": px["SPYSIM"].dropna(), "QQQ": px["QQQSIM"].dropna(), "CASH": px["CASHX"].dropna()}
    for fund, sim in SIM_OF.items():
        s = px[sim].dropna()
        cols[fund] = p3.splice(px[fund].dropna(), p3.less_er(s.pct_change(), ER_PRE[fund]))
    for leg, ticker in MOD12.items():
        cols[leg] = px[ticker].dropna()
    return pd.DataFrame(cols).sort_index()[list(LEGS)]


def returns(levels: pd.DataFrame, universe: str, start, end) -> pd.DataFrame:
    """Daily returns of the six vehicles (`COLS`) and CASH between `start` and `end`. NDX: QQQ, QLD, TQQQ as X1, X2, X3. SPX: SPY, SSO, UPRO, and IEF is cash before IEFSIM exists (1962). Sessions with a missing value are dropped."""
    src = {"NDX": ["QQQ", "QLD", "TQQQ"], "SPX": ["SPY", "SSO", "UPRO"]}
    if universe not in src:
        raise ValueError(f"universe must be 'NDX' or 'SPX', got {universe!r}")
    r = levels[src[universe] + ["SPY", "UPRO", "IEF", "CASH"]].pct_change(fill_method=None)
    r.columns = [*COLS, "CASH"]
    r["IEF"] = r["IEF"].fillna(r["CASH"])
    r = r.loc[pd.Timestamp(str(start)):pd.Timestamp(str(end))].dropna()
    if r.empty:
        raise ValueError(f"no session of the {universe} legs between {start} and {end}: check the series dates in meta.yaml")
    return r


# ---- the states of one path -------------------------------------------------------------------------------------------

def stretched_state(px: pd.Series) -> pd.Series:
    """Rule 08's stretched index: Dz = (price / SMA200 - 1) / realised volatility of 252 sessions (log returns, x sqrt(252)); on above 1.0, off at or below 0.5, held in between (`oq_tools.signals.trend.band` against
    the constant 1.0 with a 0 entry band and a 0.5 exit band, which are the thresholds 1.0 and 0.5 with no float round-off)."""
    dz = (px / sma(px, 200) - 1.0) / realized_vol(px, PPY, log=True)
    return band(dz, pd.Series(1.0, px.index), enter=0.0, exit=0.5)


def path_states(x1: np.ndarray, spy: np.ndarray) -> dict:
    """The four 0/1 states of one path from the total-return levels of its 1x index and of its SPY: the SMA200 +-2% and the stretched index of the 1x index, its Aroon(180) +-60, and the SMA200 +-2% of the SPY."""
    p1 = pd.Series(x1)
    ps = pd.Series(spy)
    return {"sma": ma_signal(p1, 200, enter=0.02, exit=0.02).to_numpy(), "ext": stretched_state(p1).to_numpy(), "aroon": aroon_signal(p1, 180, 60).to_numpy(),
            "spy": ma_signal(ps, 200, enter=0.02, exit=0.02).to_numpy()}


def codes_of(st: dict) -> dict:
    """The asset decided at the close of each session, per strategy of one asset at a time, from the states of one path (`path_states`)."""
    T = len(st["sma"])
    full = lambda k: np.full(T, k, np.int8)  # noqa: E731
    pick = lambda on, k: np.where(on == 1, k, IEF).astype(np.int8)  # noqa: E731
    return {"X1_BH": full(X1), "X2_BH": full(X2), "X3_BH": full(X3), "SPY_BH": full(SPY), "SMA_X2": pick(st["sma"], X2), "TAT-NDX200": pick(st["sma"], X3),
            "R08": np.where(st["sma"] == 1, np.where(st["ext"] == 1, X1, X3), IEF).astype(np.int8), "AROON_X2": pick(st["aroon"], X2), "AROON_X3": pick(st["aroon"], X3),
            "TAT-SMA200": pick(st["spy"], UPRO)}


def codes(R: np.ndarray) -> dict:
    """`codes_of` for every path of R (paths x sessions x 6): {strategy: int8 array paths x sessions}. The states are read on the level of each path's X1 and SPY (the cumulated returns)."""
    P, T = R.shape[:2]
    out = {s: np.empty((P, T), np.int8) for s in STRATS if s != "MIX-50"}
    lvl1 = np.cumprod(1.0 + R[:, :, X1].astype(np.float64), axis=1)
    lvls = np.cumprod(1.0 + R[:, :, SPY].astype(np.float64), axis=1)
    for p in range(P):
        for s, c in codes_of(path_states(lvl1[p], lvls[p])).items():
            out[s][p] = c
    return out


# ---- the account ----------------------------------------------------------------------------------------------------

def _snap(V, basis, realized):
    """(the wealth as the engine of study return-stacking/004 reads it, the liquidated wealth: the 15% tax also on the gain not yet realised), both floored at zero: a position that collapsed after a gain was realised owes more tax than it has left."""
    return np.maximum(V - TAX * np.maximum(realized, 0), 0.0), np.maximum(V - TAX * np.maximum(realized + V - basis, 0), 0.0)     # the account cannot go below zero


def run_single(R: np.ndarray, code: np.ndarray, marks, *, newyear=None, contrib: float = 0.0, every: int = STEP, bench: np.ndarray | None = None, keep: bool = False, cost: float = COST) -> dict:
    """The account of one asset at a time. R: paths x sessions x assets; `code[:, t]` is the asset decided at the close of t, bought at the close of t + 1. The account starts at session WARM. `marks`: sessions since the
    entry at which the result is read. `newyear`: where a tax year starts, a bool per session since the entry (a vector, or paths x sessions); by default every 252 sessions. `bench`: the daily wealth of the benchmark
    (paths x sessions) for the longest run below it. Returns {mark: {raw, liq, mdd, below}} and, with `keep`, the daily wealth under "nav"."""
    P, T = code.shape
    n = T - WARM
    if n < 2:
        raise ValueError(f"the paths have {T} sessions: at least {WARM + 2} are needed (the warm-up of {WARM} and an entry)")
    ar = np.arange(P)
    ny = (np.arange(n) % PPY == 0) if newyear is None else np.asarray(newyear)
    tgt = code[:, WARM - 1:T - 1]
    cur = tgt[:, 0].copy()
    V = np.full(P, 1.0 - cost)
    basis, realized = V.copy(), np.zeros(P)
    peak, mdd = np.ones(P), np.zeros(P)
    run, longest = np.zeros(P, np.int32), np.zeros(P, np.int32)
    nav = np.empty((P, n), np.float32) if keep else None
    if keep:
        nav[:, 0] = 1.0
    out, marks = {}, set(marks)
    for d in range(1, n):
        V = V * (1.0 + R[ar, WARM + d, cur])
        m = ny[..., d]
        if np.any(m):
            due = np.minimum(TAX * np.maximum(realized, 0), V)      # the pro rata sale cannot sell more than the position
            f = np.divide(due, V, out=np.zeros_like(due), where=V > 0)
            realized = np.where(m, f * (V - basis), realized)
            basis = np.where(m, basis * (1.0 - f), basis)
            V = np.where(m, V - due, V)
        sw = tgt[:, d] != cur
        if sw.any():
            realized[sw] += V[sw] - basis[sw]
            V[sw] *= 1.0 - 2.0 * cost
            basis[sw] = V[sw]
            cur[sw] = tgt[sw, d]
        if contrib and d % every == 0:
            V = V + contrib * (1.0 - cost)
            basis = basis + contrib * (1.0 - cost)
        peak = np.maximum(peak, V)
        mdd = np.minimum(mdd, V / peak - 1.0)
        if bench is not None:
            run = np.where(V < bench[:, d], run + 1, 0)
            longest = np.maximum(longest, run)
        if keep:
            nav[:, d] = V
        if d + 1 in marks:
            raw, liq = _snap(V, basis, realized)
            out[d + 1] = {"raw": raw, "liq": liq, "mdd": mdd.copy(), "below": longest.copy()}
    if keep:
        out["nav"] = nav
    return out


def run_mix(R: np.ndarray, assets, w, marks, *, newyear=None, contrib: float = 0.0, every: int = STEP, bench: np.ndarray | None = None, cost: float = COST) -> dict:
    """Fixed weights `w` in `assets`, brought back to target on the last session of each block of 252 sessions since the entry, with the tax of `run_single`."""
    P, T = R.shape[:2]
    n = T - WARM
    w = np.asarray(w, float)
    ny = (np.arange(n) % PPY == 0) if newyear is None else np.asarray(newyear)
    H = np.tile(w * (1.0 - cost), (P, 1))
    basis, realized = H.copy(), np.zeros(P)
    peak, mdd = np.ones(P), np.zeros(P)
    run, longest = np.zeros(P, np.int32), np.zeros(P, np.int32)
    out, marks = {}, set(marks)
    for d in range(1, n):
        H = H * (1.0 + R[:, WARM + d, assets])
        m = ny[..., d]
        if np.any(m):
            f = (np.minimum(TAX * np.maximum(realized, 0) / H.sum(1), 1.0))[:, None]
            mm = np.reshape(m, (-1, 1)) if np.ndim(m) else m
            realized = np.where(m, (f * (H - basis)).sum(1), realized)
            basis, H = np.where(mm, basis * (1.0 - f), basis), np.where(mm, H * (1.0 - f), H)
        if (d + 1) % PPY == 0:
            V = H.sum(1, keepdims=True)
            new = w * V * (1.0 - cost * np.abs(w - H / V).sum(1, keepdims=True))
            sold = np.maximum(H - new, 0)
            realized = realized + (sold * (1.0 - basis / H)).sum(1)
            basis = basis * (1.0 - sold / H) + np.maximum(new - H, 0)
            H = new
        if contrib and d % every == 0:
            add = w * contrib * (1.0 - cost)
            H, basis = H + add, basis + add
        V = H.sum(1)
        peak = np.maximum(peak, V)
        mdd = np.minimum(mdd, V / peak - 1.0)
        if bench is not None:
            run = np.where(V < bench[:, d], run + 1, 0)
            longest = np.maximum(longest, run)
        if d + 1 in marks:
            raw, liq = _snap(V, basis.sum(1), realized)
            out[d + 1] = {"raw": raw, "liq": liq, "mdd": mdd.copy(), "below": longest.copy()}
    return out


def run_all(R: np.ndarray, marks, *, contrib: float = 0.0, newyear=None, C: dict | None = None, keep: tuple = ()) -> dict:
    """Every strategy of `STRATS` on the same paths: {strategy: {mark: {raw, liq, mdd, below}}}. `below` is the longest run of sessions below the 1x index held (X1_BH). `C`: decisions already computed (the
    historical windows read the signals with the memory of the whole history and slice them by window)."""
    C = codes(R) if C is None else C
    bench = run_single(R, C["X1_BH"], marks, newyear=newyear, contrib=contrib, keep=True)["nav"]
    res = {}
    for name, code in C.items():
        res[name] = run_single(R, code, marks, newyear=newyear, contrib=contrib, bench=bench, keep=name in keep)
    res["MIX-50"] = run_mix(R, [X3, IEF], [0.5, 0.5], marks, newyear=newyear, contrib=contrib, bench=bench)
    if "X1_BH" in keep:
        res["X1_BH"]["nav"] = bench
    return res


# ---- the historical windows -----------------------------------------------------------------------------------------

def window_entries(T: int, n: int) -> np.ndarray:
    """The sessions at which a window of `n` sessions enters, every 21 sessions from the end of the warm-up, as long as the window fits."""
    return np.arange(WARM, T - n + 1, STEP)


def history_windows(r: pd.DataFrame, years: int, contrib: float = 0.0) -> dict | None:
    """Every holding period of `years` years of the historical path `r` (returns of `COLS`), entering every 21 sessions after a 252-session warm-up, with the states read on the whole history and cut by window, the
    tax years following the calendar (a year starts on the first session of a calendar year). None where no window of that length fits."""
    R = r[list(COLS)].to_numpy(np.float32)[None]
    n = years * PPY
    e = window_entries(R.shape[1], n)
    if len(e) == 0:
        return None
    C = codes(R)
    rows = e[:, None] + np.arange(-WARM, n)[None]
    yr = r.index.year.to_numpy()
    sess = e[:, None] + np.arange(n)[None]
    ny = np.zeros((len(e), n), bool)
    ny[:, 1:] = yr[sess[:, 1:]] != yr[sess[:, :-1]]
    res = run_all(R[0][rows], [n], contrib=contrib, newyear=ny, C={k: v[0][rows] for k, v in C.items()})
    return {"dates": r.index[e], "res": res, "n": n}


def _stats(res: dict, s: str, years: int, contrib: float, dates, invested: float) -> dict:
    w, mdd, below = res[s]["liq"], res[s]["mdd"], res[s]["below"] / PPY
    b1, bs = res["X1_BH"]["liq"], res["SPY_BH"]["liq"]
    q = w / b1
    deep = mdd < -0.8
    out = {"p_beat_x1": float((w > b1).mean()), "p_beat_spy": float((w > bs).mean()), "ratio_median": float(np.median(q)), "ratio_mean": float(q.mean()), "ratio_p05": float(np.quantile(q, 0.05)),
           "ratio_p01": float(np.quantile(q, 0.01)), "ratio_min": float(q.min()), "ratio_max": float(q.max()), "p_below_invested": float((w < invested).mean()), "wealth_median": float(np.median(w)),
           "wealth_p05": float(np.quantile(w, 0.05)), "raw_growth_median": float(np.log(np.median(res[s]["raw"])) / years) if not contrib else None, "cagr_median": float(np.median(w) ** (1.0 / years) - 1.0) if not contrib else None, "mdd_median": float(np.median(mdd)), "mdd_worst": float(mdd.min()),
           "p_mdd_80": float(deep.mean()), "p_mdd_90": float((mdd < -0.9).mean()), "p_mdd_99": float((mdd < -0.99).mean()), "n_mdd_80": int(deep.sum()),
           "p_beat_x1_given_mdd_80": float((w > b1)[deep].mean()) if deep.any() else None, "years_below_median": float(np.median(below)), "years_below_p95": float(np.quantile(below, 0.95)),
           "years_below_max": float(below.max())}
    if dates is not None:
        out["worst_entry"] = str(dates[int(q.argmin())].date())
    return out


def summarize_mark(res: dict, years: int, m: int, contrib: float = 0.0, every: int = STEP, dates=None) -> dict:
    """The statistics at the mark of `years` years of a run (`run_all` with a mark list): the invested capital counts the contributions made by then; `p_r08_beats_tat` and `p_aroon3_beats_tat` are
    the paired probabilities that the strategy ends above TAT-NDX200."""
    invested = 1.0 + contrib * ((m - 1) // every)
    flat = {s: v[m] for s, v in res.items()}
    out = {"years": years, "invested": invested, **{s: _stats(flat, s, years, contrib, dates, invested) for s in flat}}
    for name, key in (("R08", "p_r08_beats_tat"), ("AROON_X3", "p_aroon3_beats_tat")):
        out[key] = float((flat[name]["liq"] > flat["TAT-NDX200"]["liq"]).mean())
    return out


# ---- the Monte Carlo ------------------------------------------------------------------------------------------------

def boot(h: np.ndarray, P: int, T: int, block: float, seed) -> np.ndarray:
    """P paths of T sessions by the stationary bootstrap (mean block `block`) of the rows of `h` (sessions x 6 returns): the rows are resampled together, so the vehicles keep their joint behaviour."""
    rng = np.random.default_rng(seed)
    return np.stack([h[stationary_indices(len(h), T, block, rng)] for _ in range(P)])


def letf_cost(r: pd.DataFrame) -> dict:
    """The yearly cost implied by each simulated leveraged leg on k r - (k - 1) cash: {2: X2, 3: X3, 'u': UPRO}."""
    f = lambda k, a, b: float((k * r[a] - (k - 1) * r["CASH"] - r[b]).mean() * PPY)  # noqa: E731
    return {2: f(2, "X1", "X2"), 3: f(3, "X1", "X3"), "u": f(3, "SPY", "UPRO")}


def vehicles(X: np.ndarray, cash: float, c: dict) -> np.ndarray:
    """Log returns of [X1, SPY, IEF] (paths x sessions x 3) to the six vehicles, the leveraged ones derived as k r - (k - 1) cash - c_k; a return is floored at -99%."""
    x = np.expm1(X)
    x1, spy = x[..., 0], x[..., 1]
    R = np.stack([x1, 2 * x1 - cash - c[2] / PPY, 3 * x1 - 2 * cash - c[3] / PPY, spy, 3 * spy - 2 * cash - c["u"] / PPY, x[..., 2]], axis=-1)
    return np.clip(R, -0.99, None).astype(np.float32)


def param(r: pd.DataFrame) -> dict:
    """The parameters the parametric scenarios take from a sample: the mean and covariance of the log returns of `PRIM`, the mean daily cash return and the implied costs of the leveraged legs."""
    L = np.log1p(r[list(PRIM)])
    return {"mu": L.mean().to_numpy(), "cov": L.cov().to_numpy(), "cash": float(r["CASH"].mean()), "c": letf_cost(r)}


def t_paths(b: dict, P: int, T: int, seed) -> np.ndarray:
    """Multivariate Student-t paths (`DF_T` degrees of freedom, the sample's covariance) of the log returns of `PRIM`, as the six vehicles."""
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((P, T, 3)) @ np.linalg.cholesky(b["cov"] * (DF_T - 2) / DF_T).T
    w = rng.chisquare(DF_T, (P, T, 1)) / DF_T
    return vehicles(b["mu"] + z / np.sqrt(w), b["cash"], b["c"])


def _log_density(L: np.ndarray, means: np.ndarray, covs: np.ndarray) -> np.ndarray:
    """Log density of every row of L under each Gaussian state (sessions x states)."""
    out = np.empty((len(L), len(means)))
    for k in range(len(means)):
        chol = np.linalg.cholesky(covs[k])
        z = np.linalg.solve(chol, (L - means[k]).T)
        out[:, k] = -0.5 * (z * z).sum(0) - np.log(np.diag(chol)).sum() - 0.5 * L.shape[1] * np.log(2 * np.pi)
    return out


def _em(L: np.ndarray, means, covs, trans, start, n_iter: int, tol: float, min_covar: float = 1e-3) -> tuple:
    """Baum-Welch with the scaled forward-backward: iterates until the log likelihood gains less than `tol` or `n_iter` steps. Returns (log likelihood, start, trans, means, covs)."""
    T, K = len(L), len(means)
    prev = -np.inf
    for _ in range(n_iter):
        logb = _log_density(L, means, covs)
        top = logb.max(1)
        B = np.exp(logb - top[:, None])
        alpha, c = np.empty((T, K)), np.empty(T)
        a = start * B[0]
        c[0] = a.sum()
        alpha[0] = a / c[0]
        for t in range(1, T):
            a = (alpha[t - 1] @ trans) * B[t]
            c[t] = a.sum()
            alpha[t] = a / c[t]
        ll = float(np.log(c).sum() + top.sum())
        beta = np.empty((T, K))
        beta[-1] = 1.0
        for t in range(T - 2, -1, -1):
            beta[t] = trans @ (B[t + 1] * beta[t + 1]) / c[t + 1]
        gamma = alpha * beta
        gamma /= gamma.sum(1, keepdims=True)
        xi = (alpha[:-1].T @ (B[1:] * beta[1:] / c[1:, None])) * trans
        start = gamma[0]
        trans = xi / xi.sum(1, keepdims=True)
        weight = gamma.sum(0)
        means = (gamma.T @ L) / weight[:, None]
        covs = np.stack([((gamma[:, k, None] * (L - means[k])).T @ (L - means[k])) / weight[k] + min_covar * np.eye(L.shape[1]) for k in range(K)])
        if ll - prev < tol:
            break
        prev = ll
    return ll, start, trans, means, covs


def fit_hmm(r: pd.DataFrame, n_states: int = 3, n_init: int = 8, n_iter: int = 300, tol: float = 1e-4) -> dict:
    """A Gaussian HMM with full covariances on the log returns (in percent) of `PRIM`, fitted by Baum-Welch from `n_init` starts (k-means from random rows, seeded by the start's index) and keeping the best log
    likelihood; the states are ordered by the mean of the index (crash first). `hmmlearn` is not a dependency of the repository, so this is the study's own, tested on a synthetic chain. Returns trans, means and covs in decimal returns."""
    L = np.log1p(r[list(PRIM)]).to_numpy() * 100.0
    best, score = None, -np.inf
    for k in range(n_init):
        rng = np.random.default_rng(k)
        cent = L[rng.choice(len(L), n_states, replace=False)]
        for _ in range(10):
            lab = ((L[:, None, :] - cent[None]) ** 2).sum(2).argmin(1)
            cent = np.stack([L[lab == j].mean(0) if (lab == j).any() else cent[j] for j in range(n_states)])
        means = cent
        covs = np.stack([np.cov(L[lab == j].T) + 1e-3 * np.eye(L.shape[1]) if (lab == j).sum() > L.shape[1] else np.cov(L.T) for j in range(n_states)])
        ll, start, trans, means, covs = _em(L, means, covs, np.full((n_states, n_states), 1.0 / n_states), np.full(n_states, 1.0 / n_states), n_iter, tol)
        if ll > score:
            best, score = (trans, means, covs), ll
    trans, means, covs = best
    o = np.argsort(means[:, 0])
    return {"trans": trans[np.ix_(o, o)], "means": means[o] / 100.0, "covs": covs[o] / 1e4, "loglik": float(score)}


def stationary(trans: np.ndarray) -> np.ndarray:
    """The stationary distribution of a transition matrix."""
    vals, vecs = np.linalg.eig(trans.T)
    pi = np.real(vecs[:, np.argmin(np.abs(vals - 1))])
    return pi / pi.sum()


def crash_doubled(trans: np.ndarray) -> np.ndarray:
    """Doubles P(i -> crash) for every state i other than the crash (state 0) and rescales the rest of the row, so the rows still sum to 1."""
    t = trans.copy()
    for i in range(1, len(t)):
        p = t[i, 0]
        if 2 * p >= 1:
            raise ValueError(f"P(state {i} -> crash) of {p:.3f} cannot be doubled: the row would exceed 1")
        t[i, 1:] *= (1 - 2 * p) / (1 - p)
        t[i, 0] = 2 * p
    return t


def hmm_paths(b: dict, h: dict, P: int, T: int, seed, crash2: bool = False) -> np.ndarray:
    """Paths of the HMM's states and returns as the six vehicles. With `crash2` the means of each state stay the fitted ones: more time in the crash state lowers the unconditional mean."""
    rng = np.random.default_rng(seed)
    trans = crash_doubled(h["trans"]) if crash2 else h["trans"]
    K = len(trans)
    cum, pi = np.cumsum(trans, axis=1), stationary(trans)
    s = rng.choice(K, P, p=pi)
    S = np.empty((P, T), np.int8)
    u = rng.random((P, T))
    for t in range(T):
        S[:, t] = s
        s = np.minimum((u[:, t, None] > cum[s]).sum(1), K - 1)
    z = rng.standard_normal((P, T, 3))
    X = np.empty((P, T, 3))
    for k in range(K):
        m = S == k
        X[m] = h["means"][k] + z[m] @ np.linalg.cholesky(h["covs"][k]).T
    return vehicles(X, b["cash"], b["c"])


def shifted(r: pd.DataFrame, idx: float = 0.0, lev: float = 0.0) -> pd.DataFrame:
    """`idx`: the yearly shift of the mean of the index (the 2x and 3x funds get two and three times it); `lev`: the yearly cost per unit of leverage above 1x (X2: 1, X3 and UPRO: 2)."""
    d, c = idx / PPY, lev / PPY
    return r.assign(X1=r["X1"] + d, X2=r["X2"] + 2 * d - c, X3=r["X3"] + 3 * d - 2 * c, UPRO=r["UPRO"] - 2 * c)


def scenarios(ndx: pd.DataFrame, spx: pd.DataFrame, h: dict) -> tuple[dict, dict]:
    """{name: (spec, contributes)} for the eleven scenarios of meta.yaml and the model numbers they carry. A spec is ("boot", rows, block), ("t", params) or ("hmm", params, hmm, crash2); the fits come from the Nasdaq sample."""
    gap = float((ndx["SPY"].mean() - ndx["X1"].mean()) * PPY)
    b = param(ndx)

    def B(r, blk):
        return ("boot", r[list(COLS)].to_numpy(np.float32), blk)

    sc = {"C1": (B(ndx, 63), True), "C2a": (B(ndx, 21), False), "C2b": (B(ndx, 252), False), "C3": (B(spx, 63), True), "C4a": (B(shifted(ndx, gap), 63), True),
          "C4b": (B(shifted(ndx, gap - 0.02), 63), False), "C5a": (("t", b), False), "C5b": (("hmm", b, h, False), False), "C6": (("hmm", b, h, True), False), "C7": (B(shifted(ndx, lev=0.01), 63), False),
          "E1": (B(ndx, 756), False)}
    info = {"premium_gap_ndx_minus_spy": -gap, "letf_cost": {str(k): v for k, v in b["c"].items()}, "cash": b["cash"],
            "hmm": {"trans": h["trans"].tolist(), "means_ann": (h["means"] * PPY).tolist(), "vol_ann": [np.sqrt(np.diag(c) * PPY).tolist() for c in h["covs"]], "pi": stationary(h["trans"]).tolist(),
                    "pi_crash2": stationary(crash_doubled(h["trans"])).tolist(), "loglik": h.get("loglik")}}
    return sc, info


def make_paths(spec: tuple, P: int, T: int, seed) -> np.ndarray:
    """P paths of T sessions of the six vehicles for a scenario spec (`scenarios`)."""
    kind = spec[0]
    if kind == "boot":
        return boot(spec[1], P, T, spec[2], seed)
    if kind == "t":
        return t_paths(spec[1], P, T, seed)
    if kind == "hmm":
        return hmm_paths(spec[1], spec[2], P, T, seed, crash2=spec[3])
    raise ValueError(f"unknown scenario kind {kind!r}: expected 'boot', 't' or 'hmm'")


def _chunk(args: tuple) -> dict:
    spec, seed, contrib, P, T, marks = args
    res = run_all(make_paths(spec, P, T, seed), marks, contrib=contrib)
    return {(s, m, k): v for s, d in res.items() for m, x in d.items() for k, v in x.items()}


def run_scenario(spec: tuple, contrib: float = 0.0, *, paths: int = N_PATHS, chunk: int = CHUNK, T: int = T_MC, workers: int = 1, seed: int = SEED, marks=tuple(MARKS.values())) -> dict:
    """The strategies of `STRATS` on `paths` paths of a scenario, in chunks of `chunk` paths whose seeds come from `np.random.SeedSequence(seed).spawn`: the result does not depend on `workers`. Returns
    {(strategy, mark, field): array over the paths}."""
    if paths % chunk:
        raise ValueError(f"paths ({paths}) must be a multiple of chunk ({chunk})")
    jobs = [(spec, s, contrib, chunk, T, tuple(marks)) for s in np.random.SeedSequence(seed).spawn(paths // chunk)]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as ex:
            parts = list(ex.map(_chunk, jobs))
    else:
        parts = [_chunk(j) for j in jobs]
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def summarize_scenario(res: dict, contrib: float = 0.0) -> dict:
    """{years: statistics} of a run of `run_scenario` at the three marks."""
    out = {}
    for y, m in MARKS.items():
        flat: dict = {}
        for (s, mark, k), v in res.items():
            if mark == m:
                flat.setdefault(s, {})[k] = v
        out[y] = summarize_mark({s: {m: d} for s, d in flat.items()}, y, m, contrib)
    return out


# ---- the Kelly arithmetic -------------------------------------------------------------------------------------------

def kelly(r: pd.DataFrame) -> dict:
    """g(k) = cash + k mu - k^2 sigma^2 / 2 - cost(k) and k* = mu / sigma^2 on a sample of returns (X1, X2, X3 and CASH): mu is the mean excess return of X1 over cash, sigma its volatility; the cost of k is the mean
    daily gap of the leg to k r - (k - 1) cash; `g_realized` is the mean log growth of the legs themselves and `sigma_breakeven_3x_vs_1x` the volatility at which the 3x growth meets the 1x's."""
    cash = float(np.log1p(r["CASH"]).mean() * PPY)
    mu = float(r["X1"].mean() * PPY - r["CASH"].mean() * PPY)
    sigma = float(r["X1"].std() * np.sqrt(PPY))
    cost = {1: 0.0, 2: float((2 * r["X1"] - r["CASH"] - r["X2"]).mean() * PPY), 3: float((3 * r["X1"] - 2 * r["CASH"] - r["X3"]).mean() * PPY)}
    return {"cash": cash, "mu_excess": mu, "sigma": sigma, "k_star": mu / sigma ** 2, "cost": cost, "g_formula": {k: cash + k * mu - k * k * sigma * sigma / 2 - cost[k] for k in (1, 2, 3)},
            "g_realized": {k: float(np.log1p(r[f"X{k}"]).mean() * PPY) for k in (1, 2, 3)}, "sigma_breakeven_3x_vs_1x": float(np.sqrt(max((2 * mu - cost[3]) / 4, 0.0)))}


# ---- the rotation rules on the slice --------------------------------------------------------------------------------

def quad_state(qld: pd.Series) -> pd.Series:
    """Quad Risk K2 on QLD's own simulation: 2 of 4 (price above SMA250, price above SMA100, 21-session volatility below 40%, AR(1) of 29 pairs above 0). The legacy left the vote undefined until every vote was ready
    (the SMA250, 249 sessions in), so the votes are zeroed until then. The legacy AR(1) of a 30-return window uses 29 pairs, which is `ar1_signal(px, 29)` (checked against the legacy formula in the tests)."""
    votes = pd.DataFrame({"s250": ma_signal(qld, 250), "s100": ma_signal(qld, 100), "vol": vol_signal(qld, 21, 0.40), "ar1": ar1_signal(qld, 29)})
    votes.iloc[:249] = 0                                   # the sessions before the SMA250 exists: see `rearm_state`
    return vote(votes, 2)


def rearm_state(quad: pd.Series, t: int, d: int, ready: int = 249) -> pd.Series:
    """The rearm window of Quad K2: `d` sessions from a return to on that follows at least `t` sessions off. The sessions before the votes are ready (`ready`: the SMA250 needs 249 earlier sessions) are not
    off, they are undefined, as in the legacy gate; the state is read from the first ready session on (`oq_tools.signals.rearm`: "pass the state from the first day every vote is ready and reindex with 0")."""
    return rearm(quad.iloc[ready:], t, d).reindex(quad.index, fill_value=0)


def decided_weights(rule: str, cal: pd.DatetimeIndex, *, spy: pd.Series, qqq: pd.Series, qld: pd.Series, zroz: pd.Series) -> pd.DataFrame:
    """The target weights decided with the close of each session of `cal` by a rotation rule (`ROTATION`) from the total-return simulations the rule reads (`spy`, `qqq`, `qld`, `zroz`): columns are the legs
    (UPRO, CASH, QLD, TQQQ, QLD12, TQQQ12, ZROZ), rows add to 1. A state that does not exist yet counts as off."""
    c21 = load_021()
    on = lambda s: c21.on_calendar(s, cal)  # noqa: E731
    if rule == "LRS_UPRO":
        return c21.two_asset(on(ma_signal(spy, 200)), "UPRO", "CASH")
    if rule in ("OCTA_K6_QLD", "OCTA_K6_TQQQ"):
        return c21.two_asset(on(load_020().octa_state(qqq)), rule.split("_")[-1], "ZROZ")
    quad = on(quad_state(qld))
    if rule == "QUAD_K2":
        return c21.two_asset(quad, "QLD", "ZROZ")
    if rule in REARM_PARAMS:
        t, d = REARM_PARAMS[rule]
        up = on(rearm_state(quad_state(qld), t, d)).astype(bool)
        hot = on(vol_rank_signal(zroz, 60, 1260, threshold=0.70)).astype(bool)
        isn = quad == 1
        on_w = np.where(hot, 0.75, 1.0) * isn
        return pd.DataFrame({"TQQQ12": on_w * up, "QLD12": on_w * ~up, "ZROZ": (~isn & ~hot).astype(float), "CASH": np.where(isn, 1.0 - on_w, hot.astype(float))}, cal)
    raise ValueError(f"unknown rotation rule {rule!r}: expected one of {ROTATION}")


def candidate_states(cal: pd.DatetimeIndex, *, qqq: pd.Series) -> dict:
    """The three states of the horizon candidates on the 1x Nasdaq total return, on `cal`: the SMA200 +-2% (TAT-NDX200), the stretched index (rule 08) and the Aroon(180) +-60."""
    c21 = load_021()
    return {"sma": c21.on_calendar(ma_signal(qqq, 200, enter=0.02, exit=0.02), cal), "ext": c21.on_calendar(stretched_state(qqq), cal), "aroon": c21.on_calendar(aroon_signal(qqq, 180, 60), cal)}


def candidate_weights(name: str, states: dict) -> pd.DataFrame:
    """The decided weights of a horizon candidate on the slice: TAT-NDX200 holds TQQQ while its state is on and IEF while off; rule 08 holds QQQ while the index is stretched; the Aroon rule uses the Aroon state."""
    c21 = load_021()
    if name == "TAT-NDX200":
        return c21.two_asset(states["sma"], "TQQQ", "IEF")
    if name == "AROON_X3":
        return c21.two_asset(states["aroon"], "TQQQ", "IEF")
    if name == "R08":
        full = states["sma"] * (1 - states["ext"])
        return pd.DataFrame({"TQQQ": full.astype(float), "QQQ": (states["sma"] * states["ext"]).astype(float), "IEF": (1 - states["sma"]).astype(float)})
    raise ValueError(f"unknown candidate {name!r}: expected one of {HORIZON_CANDIDATES}")
