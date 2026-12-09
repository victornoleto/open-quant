"""Study trend-sleeve/007: the TQQQ "200-day SMA + dip-buy + volatility shield" rule of post #1: the page's port (fills and the synthetic 3x fund), what each state holds, the path engine's assets and decisions, the
grid of 3^5 cells and the three selection criteria.

The state machine is `oq_tools.signals.composite.dip_shield` (one series) and `dip_shield_panel` (many paths at once); nothing here re-implements a signal. Study trend-sleeve/006's engine (the account of one asset at a
time over many paths, the stationary bootstrap, the shifts of a scenario) and studies return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/003, trend-sleeve/004 and trend-sleeve/005's code are loaded from their files, never copied and never edited. Everything takes plain
arrays, series or frames, so the tests run on synthetic data.
"""

from __future__ import annotations

import importlib.util
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.signals.composite import dip_shield, dip_shield_panel
from oq_tools.signals.trend import ma_signal

STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
PPY = 252
STEP = 21
COST = META["costs"]["base_bps"] / 10_000
PAGE_COST = META["costs"]["page_bps"] / 10_000
SEED, N_PATHS, CHUNK, WARM = META["monte_carlo"]["seed"], META["monte_carlo"]["paths"], META["monte_carlo"]["chunk"], META["monte_carlo"]["warmup"]
MARKS = {10: 10 * PPY, 20: 20 * PPY, 30: 30 * PPY}
T_MC = WARM + MARKS[30]

# the columns of a path of the engine: the eight legs, the four half legs derived from them, and the recession alarm (a flag, never an asset)
ASSETS = ("X1", "X2", "X3", "SPY", "UPRO", "IEF", "CASH", "ZROZ", "HC2", "HC3", "HI2", "HI3")
X1, X2, X3, SPY, UPRO, IEF, CASH, ZROZ, HC2, HC3, HI2, HI3 = range(12)
ALARM = 12
SAMPLE = ("X1", "X2", "X3", "SPY", "UPRO", "IEF", "CASH", "ZROZ", "ALARM")         # what a bootstrap row holds
UNIVERSES = {"NDX": ("QQQ", "QLD", "TQQQ"), "SPX": ("SPY", "SSO", "UPRO")}

# ---- the grid ---------------------------------------------------------------------------------------------------------
AXES = {"band": (2, 3, 4), "rsi": (25, 30, 35), "vol": (40, 50, 60), "stop": (1, 2, 3), "roc": (25, 50, 100)}   # percent, RSI points, percent, percent, sessions
GRID = tuple("|".join(str(v) for v in c) for c in product(*AXES.values()))
DEFAULT, ADOPTED = "3|30|50|2|50", "4|30|40|2|50"


def cell_params(cell: str) -> dict:
    """The keyword arguments of `dip_shield` for a cell `band|rsi|vol|stop|roc` (percent in the key, fractions in the call)."""
    parts = str(cell).split("|")
    if len(parts) != len(AXES):
        raise ValueError(f"a cell has {len(AXES)} fields (band|rsi|vol|stop|roc), got {cell!r}")
    band, rsi, vol, stop, roc = (float(p) for p in parts)
    return {"band": band / 100, "rsi_buy": rsi, "vol": vol / 100, "stop": stop / 100, "rising": int(roc)}


def band_of(cell: str) -> int:
    return int(str(cell).split("|")[0])


def neighbours(cell: str) -> list[str]:
    """The cells one step away on a single axis of the grid (the values next to it on that axis)."""
    vals = [int(v) for v in str(cell).split("|")]
    out = []
    for i, (name, axis) in enumerate(AXES.items()):
        k = axis.index(vals[i])
        for j in (k - 1, k + 1):
            if 0 <= j < len(axis):
                out.append("|".join(str(axis[j] if m == i else vals[m]) for m in range(len(AXES))))
    return out


def centre_cell(cagr: dict) -> str:
    """The cell with the highest median CAGR among its one-step neighbours (ties: the first in grid order)."""
    return max((c for c in GRID if c in cagr), key=lambda c: (float(np.median([cagr[n] for n in neighbours(c) if n in cagr])), -GRID.index(c)))


def holdout_pick(filter_p: dict, ratio_median: dict, threshold: float) -> tuple[str, bool]:
    """The holdout criterion: among the cells whose filter P reaches `threshold` the highest median ratio; with none past the filter, the highest median without it. Returns (cell, fallback)."""
    ok = [c for c in ratio_median if filter_p.get(c, 0.0) >= threshold]
    pool, fallback = (ok, False) if ok else (list(ratio_median), True)
    return max(pool, key=lambda c: ratio_median[c]), fallback


def rank_pick(measures: dict, tiebreak: dict) -> tuple[str, dict]:
    """The robustness criterion: the mean rank (1 = highest) of each cell over the measures ({measure: {cell: value}}); `tiebreak` (the median maximum drawdown, negative) breaks a tie in favour of the shallower
    drawdown, the larger value. Returns (cell, {cell: mean rank})."""
    cells = list(next(iter(measures.values())))
    ranks = pd.DataFrame({m: pd.Series(v).rank(ascending=False, method="average") for m, v in measures.items()}).mean(axis=1)
    best = ranks.min()
    tied = [c for c in cells if ranks[c] <= best + 1e-12]
    return max(tied, key=lambda c: tiebreak[c]), {c: float(ranks[c]) for c in cells}


# ---- loading the earlier studies ---------------------------------------------------------------------------------------

def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_022():
    """Study trend-sleeve/006's core (its path engine, bootstrap and shifts), under another module name; it also loads studies return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/002, trend-sleeve/003, trend-sleeve/004 and trend-sleeve/005's code."""
    return _load("core_022", STUDIES / "trend-sleeve/006-nasdaq-sleeve-horizon" / "src" / "core.py")


def load_021():
    return load_022().load_021()


def load_020():
    return load_022().load_020()


def load_019():
    return load_022().load_019()


def load_018():
    return load_022().load_018()


def load_017():
    return load_022().load_017()


def load_015():
    return load_022().load_015()


def load_013():
    return load_022().load_013()


def load_run_013():
    return load_022().load_run_013()


def load_run_015():
    return load_022().load_run_015()


# ---- the states and what each holds -----------------------------------------------------------------------------------

def sma_ready(n_sessions: int, sma: int = 200) -> np.ndarray:
    """True from the session on which the SMA exists (the `sma`-th close)."""
    return np.arange(n_sessions) >= sma - 1


def states_of(px: pd.Series, cell: str, *, no_roc: bool = False) -> pd.DataFrame:
    """The four 0/1 states (`trend`, `dip`, `shield`, `half`) of the rule on a price series for a grid cell; `no_roc` drops the rising-SMA filter of the dip-buy."""
    kw = cell_params(cell)
    if no_roc:
        kw["rising"] = 0
    return dip_shield(px, **kw)


def dip_weights(st: pd.DataFrame, *, on: str, protect: str, mode: str = "FULL", alarm: pd.Series | None = None, x1: str | None = None, pre_on: np.ndarray | None = None) -> pd.DataFrame:
    """What each state holds (the decided weights, rows add to 1). `on` is the fund held while the trend is on or in a dip, `protect` the leg of the shield and, in the cash versions, of the off state. The shield
    beats the trend; the panic (`half`, always a shield) holds half the fund and half the protection leg. `mode`: FULL (everything), SMA (the trend alone), SHIELD (trend + shield), DIP (trend + dip, no shield).
    With `alarm` and `x1` (the exit of MACRO) the off state holds the 1x fund while the alarm is off and the protection leg while it is on. `pre_on`: sessions that count as trend (the page holds the fund until
    the SMA exists)."""
    if mode not in ("FULL", "SMA", "SHIELD", "DIP"):
        raise ValueError(f"unknown mode {mode!r}: expected FULL, SMA, SHIELD or DIP")
    if (alarm is None) != (x1 is None):
        raise ValueError("the MACRO exit needs both the alarm and the 1x fund: pass `alarm` and `x1` together")
    trend = st["trend"].to_numpy(bool)
    if pre_on is not None:
        trend = trend | np.asarray(pre_on, bool)
    on_state = trend | (st["dip"].to_numpy(bool) if mode in ("FULL", "DIP") else False)
    shield = st["shield"].to_numpy(bool) if mode in ("FULL", "SHIELD") else np.zeros(len(st), bool)
    half = st["half"].to_numpy(bool) & shield
    full_on = on_state & ~shield
    out_state = ~on_state & ~shield
    calm = np.zeros(len(st), bool) if alarm is None else (alarm.reindex(st.index).fillna(1).to_numpy() == 0)
    parts = [(on, full_on * 1.0 + half * 0.5), (protect, (shield & ~half) * 1.0 + half * 0.5 + (out_state & ~calm) * 1.0)]
    if x1 is not None:
        parts.append((x1, (out_state & calm) * 1.0))
    w = pd.DataFrame(index=st.index)
    for col, x in parts:
        w[col] = w[col] + x if col in w else x
    return w


def codes_dip(trend, dip, shield, half, alarm, *, x: int, protect: str, macro: bool) -> np.ndarray:
    """The asset decided at each close, for paths x sessions arrays of 0/1: the fund `x` (X2 or X3) on a trend or a dip; the shield holds the protection leg (CASH or IEF); the panic the half leg; off holds the
    protection leg, or with `macro` the 1x fund while the alarm is off. The shield beats the trend."""
    if x not in (X2, X3) or protect not in ("CASH", "IEF"):
        raise ValueError(f"x must be X2 or X3 and protect CASH or IEF, got {x!r} and {protect!r}")
    p = CASH if protect == "CASH" else IEF
    h = {(X2, CASH): HC2, (X3, CASH): HC3, (X2, IEF): HI2, (X3, IEF): HI3}[(x, p)]
    off = np.where(alarm == 0, X1, p) if macro else p
    code = np.where((trend == 1) | (dip == 1), x, off)
    code = np.where(shield == 1, p, code)
    return np.where(half == 1, h, code).astype(np.int8)


# ---- the page --------------------------------------------------------------------------------------------------------

def fill_returns(w: np.ndarray, r_on: np.ndarray, r_cash: np.ndarray, mode: str, bp: float, gap_on: np.ndarray | None = None, intra_on: np.ndarray | None = None) -> np.ndarray:
    """The page's `makeFiller`: the daily return of a weight decided at each close. CLOSE: the weight of t-1 earns t; NEXT: the weight of t-2 earns t (the fill at the next close); OPEN: the weight of t-2 earns the
    gap to the open, the weight of t-1 the rest of the day (cash earns only the intraday). `bp` per side on the change of weight (a fraction)."""
    n = len(w)
    a1 = np.r_[w[0], w[:-1]]
    a2 = np.r_[w[0], w[0], w[:-2]]
    a3 = np.r_[w[0], w[0], w[0], w[:-3]]
    if mode == "CLOSE":
        out = a1 * r_on + (1 - a1) * r_cash - bp * 2 * np.abs(a1 - a2)
    elif mode == "NEXT":
        out = a2 * r_on + (1 - a2) * r_cash - bp * 2 * np.abs(a2 - a3)
    elif mode == "OPEN":
        if gap_on is None or intra_on is None:
            raise ValueError("the OPEN fill needs the gap and the intraday returns of the fund")
        out = (1 + a2 * gap_on) * (1 + a1 * intra_on + (1 - a1) * r_cash) - 1 - bp * 2 * np.abs(a1 - a2)
    else:
        raise ValueError(f"unknown fill {mode!r}: expected CLOSE, NEXT or OPEN")
    out = np.array(out, float)
    out[0] = 0.0
    return out[:n]


def page_synthetic(ndx: pd.Series, irx: pd.Series, *, fee: float = 0.0088, spr: float = 0.0045, div: float = 0.008) -> pd.DataFrame:
    """The page's 3x fund on the ^NDX price: 3 x (the return + the dividend / 252) less the fee + 2 x (the previous day's ^IRX + the spread) over 252, floored at -95%; the cash is the previous ^IRX over 252.
    The ^IRX is not filled forward (a missing value is 4.0 percent) and the first day takes 4%."""
    px = ndx.to_numpy(float)
    rf = np.r_[0.04, (irx.reindex(ndx.index).fillna(4.0).to_numpy(float) / 100)[:-1]]
    r = np.r_[0.0, px[1:] / px[:-1] - 1]
    tq = np.maximum(-0.95, 3 * (r + div / PPY) - (fee + 2 * (rf + spr)) / PPY)
    tq[0] = 0.0
    return pd.DataFrame({"fund": tq, "cash": rf / PPY}, ndx.index)


def page_real(tqqq: pd.DataFrame, irx: pd.Series) -> pd.DataFrame:
    """The real TQQQ the page's second backtest reads, from its open (`o`), close (`c`) and adjusted close (`adj_c`): the adjusted return, the gap (the open over the previous adjusted close) and the intraday
    (the adjusted close over the open, both on the adjusted scale); the cash is the previous day's ^IRX (carried forward) over 252."""
    adj = tqqq["adj_c"].to_numpy(float)
    o = (tqqq["o"] * tqqq["adj_c"] / tqqq["c"]).to_numpy(float)
    prev = np.r_[np.nan, adj[:-1]]
    r_on, gap, intra = adj / prev - 1, o / prev - 1, adj / o - 1
    for a in (r_on, gap, intra):
        a[0] = 0.0
    rf = irx.reindex(irx.index.union(tqqq.index)).ffill().reindex(tqqq.index).to_numpy(float) / 100
    return pd.DataFrame({"fund": r_on, "gap": gap, "intra": intra, "cash": np.r_[0.0, rf[:-1]] / PPY}, tqqq.index)


def page_weight(st: pd.DataFrame, mode: str = "FULL") -> np.ndarray:
    """The page's weight in the fund (1, 0.5 or 0) decided at each close: the SMA's own warm-up holds the fund (the page's `pre='TQQQ'`)."""
    w = dip_weights(st, on="F", protect="C", mode=mode, pre_on=~sma_ready(len(st)))
    return w["F"].to_numpy(float)


def nav_cagr_mdd(r: pd.Series) -> tuple[float, float]:
    """CAGR (calendar years) and maximum drawdown of a daily return series."""
    nav = (1.0 + r).cumprod()
    years = (r.index[-1] - r.index[0]).days / 365.25
    return float(nav.iloc[-1] ** (1 / years) - 1), float((nav / nav.cummax() - 1).min())


# ---- the path engine's inputs ---------------------------------------------------------------------------------------

def sample_frame(levels: pd.DataFrame, universe: str, alarm: pd.Series, start, end) -> pd.DataFrame:
    """The daily returns of a universe between `start` and `end` as the columns of `SAMPLE`: X1, X2, X3 (QQQ, QLD, TQQQ or SPY, SSO, UPRO), SPY, UPRO, IEF, CASH, ZROZ and the recession alarm. IEF and ZROZ are
    cash before their simulations start (1962). Sessions with a missing value are dropped."""
    if universe not in UNIVERSES:
        raise ValueError(f"universe must be 'NDX' or 'SPX', got {universe!r}")
    cols = [*UNIVERSES[universe], "SPY", "UPRO", "IEF", "CASH", "ZROZ"]
    r = levels[cols].pct_change(fill_method=None)
    r.columns = list(SAMPLE[:-1])
    for leg in ("IEF", "ZROZ"):
        r[leg] = r[leg].fillna(r["CASH"])
    r["ALARM"] = alarm.reindex(r.index).fillna(1).astype(float)
    r = r.loc[pd.Timestamp(str(start)):pd.Timestamp(str(end))].dropna()
    if r.empty:
        raise ValueError(f"no session of the {universe} legs between {start} and {end}: check the series dates in meta.yaml")
    return r


def expand(S: np.ndarray) -> np.ndarray:
    """From the sample columns (paths x sessions x 9) to the engine's (x 13): the four half legs 0.5 x fund + 0.5 x protection leg, rebalanced every session, derived from the returns as they are (after a scenario's
    shift), and the alarm last."""
    R = np.empty(S.shape[:2] + (13,), np.float32)
    R[..., :8] = S[..., :8]
    R[..., HC2] = 0.5 * (S[..., X2] + S[..., CASH])
    R[..., HC3] = 0.5 * (S[..., X3] + S[..., CASH])
    R[..., HI2] = 0.5 * (S[..., X2] + S[..., IEF])
    R[..., HI3] = 0.5 * (S[..., X3] + S[..., IEF])
    R[..., ALARM] = S[..., 8]
    return R


def shifted_frame(r: pd.DataFrame, universe: str, idx: float = 0.0, lev: float = 0.0) -> pd.DataFrame:
    """A scenario's shift of a sample: `idx` moves the yearly mean of the index (the 2x and 3x funds two and three times it), `lev` charges a yearly cost per unit of leverage above 1x (X2: 1, X3 and UPRO: 2). On the
    S&P the index is X1 and SPY, the 3x fund X3 and UPRO."""
    d, c = idx / PPY, lev / PPY
    if universe == "NDX":
        return r.assign(X1=r["X1"] + d, X2=r["X2"] + 2 * d - c, X3=r["X3"] + 3 * d - 2 * c, UPRO=r["UPRO"] - 2 * c)
    if universe == "SPX":
        return r.assign(X1=r["X1"] + d, SPY=r["SPY"] + d, X2=r["X2"] + 2 * d - c, X3=r["X3"] + 3 * d - 2 * c, UPRO=r["UPRO"] + 3 * d - 2 * c)
    raise ValueError(f"universe must be 'NDX' or 'SPX', got {universe!r}")


def scenario_frames(r: pd.DataFrame, universe: str) -> dict:
    """{scenario: (sample, mean block)} of meta.yaml: b63, b21, b252, b756, cut (the Nasdaq's mean moved to the S&P's on the sample; the S&P -2 points a year) and fin (+1 point a year per unit of leverage)."""
    idx = float((r["SPY"].mean() - r["X1"].mean()) * PPY) if universe == "NDX" else -0.02
    return {"b63": (r, 63), "b21": (r, 21), "b252": (r, 252), "b756": (r, 756), "cut": (shifted_frame(r, universe, idx=idx), 63), "fin": (shifted_frame(r, universe, lev=0.01), 63)}


def ief_flat(r: pd.DataFrame) -> pd.DataFrame:
    """The sample with the mean daily return of IEF set to that of cash."""
    return r.assign(IEF=r["IEF"] - (r["IEF"].mean() - r["CASH"].mean()))


# ---- the strategies of the path engine ---------------------------------------------------------------------------------
# a spec: ("bh", asset) | ("sma", on, off, "x1" or "spy") | ("macro_sma",) | ("dip", cell, x, protect, macro) | ("octa", on)

def make_codes(R: np.ndarray, specs: dict) -> dict:
    """The asset decided at each close of every strategy of `specs` ({name: spec}) on the paths R (paths x sessions x 13): int8 arrays paths x sessions. The signals read the cumulated total return of each path's
    X1 (and SPY); the states of a cell are computed once for all the paths."""
    P, T = R.shape[:2]
    lvl = {k: np.cumprod(1.0 + R[:, :, a].astype(np.float64), axis=1) for k, a in (("x1", X1), ("spy", SPY))}
    alarm = R[:, :, ALARM]
    cache_s: dict = {}
    panels: dict = {}

    def sma_state(k):
        if k not in cache_s:
            cache_s[k] = np.stack([ma_signal(pd.Series(lvl[k][p]), 200, enter=0.02, exit=0.02).to_numpy() for p in range(P)])
        return cache_s[k]

    def panel(cell):
        if cell not in panels:
            px = pd.DataFrame(lvl["x1"].T)
            panels[cell] = {k: v.to_numpy().T for k, v in dip_shield_panel(px, **cell_params(cell)).items()}
        return panels[cell]

    out = {}
    for name, spec in specs.items():
        kind = spec[0]
        if kind == "bh":
            out[name] = np.full((P, T), spec[1], np.int8)
        elif kind == "sma":
            out[name] = np.where(sma_state(spec[3]) == 1, spec[1], spec[2]).astype(np.int8)
        elif kind == "macro_sma":
            out[name] = np.where(sma_state("spy") == 1, UPRO, np.where(alarm == 0, SPY, IEF)).astype(np.int8)
        elif kind == "dip":
            _, cell, x, protect, macro = spec
            s = panel(cell)
            out[name] = codes_dip(s["trend"], s["dip"], s["shield"], s["half"], alarm, x=x, protect=protect, macro=macro)
        elif kind == "octa":
            oc = load_020().octa_state
            out[name] = np.stack([np.where(oc(pd.Series(lvl["x1"][p])).to_numpy() == 1, spec[1], ZROZ) for p in range(P)]).astype(np.int8)
        else:
            raise ValueError(f"unknown strategy kind {kind!r}")
    return out


def run_specs(R: np.ndarray, specs: dict, marks, *, newyear=None, codes: dict | None = None) -> dict:
    """The account of study trend-sleeve/006 (5 bps a side, the 15% tax on the gain realised in each year, the liquidated wealth) of each strategy on the paths R: {(name, mark, field): array over the paths}, fields `liq`
    and `mdd`. `codes`: decisions already made (the historical windows read the signals with the memory of the whole history and slice them by window)."""
    c22 = load_022()
    codes = make_codes(R, specs) if codes is None else codes
    res = {}
    for name, code in codes.items():
        for m, d in c22.run_single(R, code, marks, newyear=newyear).items():
            res[(name, m, "liq")], res[(name, m, "mdd")] = d["liq"], d["mdd"]
    return res


def _chunk(args: tuple) -> dict:
    rows, block, seed, P, T, specs, marks = args
    S = load_022().boot(rows, P, T, block, seed)
    return run_specs(expand(S), specs, marks)


def run_scenario(rows: np.ndarray, block: float, specs: dict, *, paths: int = N_PATHS, chunk: int = CHUNK, T: int = T_MC, workers: int = 1, seed: int = SEED, marks=tuple(MARKS.values())) -> dict:
    """The strategies on `paths` paths of a bootstrap of `rows` (sessions x 9, the `SAMPLE` columns), in chunks of `chunk` paths whose seeds come from `np.random.SeedSequence(seed).spawn`: the result does not
    depend on `workers`. Returns {(name, mark, field): array over the paths}."""
    if paths % chunk:
        raise ValueError(f"paths ({paths}) must be a multiple of chunk ({chunk})")
    jobs = [(rows, block, s, chunk, T, specs, tuple(marks)) for s in np.random.SeedSequence(seed).spawn(paths // chunk)]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as ex:
            parts = list(ex.map(_chunk, jobs))
    else:
        parts = [_chunk(j) for j in jobs]
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def history_windows(r: pd.DataFrame, specs: dict, years: int) -> dict | None:
    """Every holding period of `years` years of the historical path `r` (the `SAMPLE` columns), entering every 21 sessions after a 252-session warm-up, the states read on the whole history and cut by window, the
    tax years following the calendar. None where no window of that length fits. Returns {"dates", "ends", "res"}."""
    c22 = load_022()
    S = r[list(SAMPLE)].to_numpy(np.float32)[None]
    R = expand(S)
    n = years * PPY
    e = c22.window_entries(R.shape[1], n)
    if len(e) == 0:
        return None
    C = make_codes(R, specs)
    rows = e[:, None] + np.arange(-WARM, n)[None]
    yr = r.index.year.to_numpy()
    sess = e[:, None] + np.arange(n)[None]
    ny = np.zeros((len(e), n), bool)
    ny[:, 1:] = yr[sess[:, 1:]] != yr[sess[:, :-1]]
    res = run_specs(R[0][rows], specs, [n], newyear=ny, codes={k: v[0][rows] for k, v in C.items()})
    return {"dates": r.index[e], "ends": r.index[e + n - 1], "res": res, "n": n}
