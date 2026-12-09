"""Study trend-sleeve/005: the rules of Aroon(180) +-60 against the SMA200 +-2% in the rotation of the leveraged ETFs: the states (Aroon on the index price, the SMA200 on the total return), the regime machine of a third
party's page (an Aroon regime with an RSI bounce and a volatility trim) and its synthetic 3x fund, the fifteen rules of the legacy SPEC, the legs they hold, the weights of a slice and the era statistics.

Study return-stacking/004's code (the position, the portfolio curve, the long frame), portfolio/000's (the portfolio), trend-sleeve/001's (the difference curve), trend-sleeve/002's (the paired difference and `p_beats`), trend-sleeve/003's (the curve with the final
liquidation) and trend-sleeve/004's (`held`, `slice_weights`, `compose`, the frozen swap rule) are loaded from their files, never copied and never edited. The signals come from `oq_tools.signals`; the regime machine
(the bounce, the trim, the funding of the page's fund) is the position logic of a third party's strategy, built on those signals here: it is not a new signal. The ideas are ported from the legacy
`ndx-aroon-letf`, adapted, not imported. Everything takes plain arrays, series or frames, so the tests run on synthetic data.
"""

from __future__ import annotations

import importlib.util
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.signals.trend import aroon, aroon_signal, ma_signal, realized_vol, rsi

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
N_AROON, BAND_AROON = 180, 60
SMA_N, SMA_BAND = 200, 0.02
ER_PRE = {fund: pct / 100.0 for fund, pct in META["costs"]["er"].items() if fund in ("UPRO", "TQQQ", "QLD", "SSO", "IEF")}
SIM_OF = {"UPRO": "UPROSIM", "TQQQ": "TQQQSIM", "QLD": "QLDSIM", "SSO": "SSOSIM", "IEF": "IEFSIM"}
MOD = {"SQQQ": "QQQSIM?L=-3&E=0.95", "SPXU": "SPYSIM?L=-3&E=0.91", "TMF": "TLTSIM?L=3&E=0.91"}
SHORTS = ("SQQQ", "SPXU")
LEGS = ("SPY", "QQQ", "UPRO", "SSO", "QLD", "TQQQ", "IEF", "CASH", "SQQQ", "SPXU", "TMF")
GRID_N = tuple(META["grid"]["lengths"])
GRID_BAND = tuple(META["grid"]["bands"])
FUNDS = {"SPY": ("SPX", "SPYSIM"), "SSO": ("SPX", "SPYSIM"), "UPRO": ("SPX", "SPYSIM"), "QQQ": ("NDX", "QQQSIM"), "QLD": ("NDX", "QQQSIM"), "TQQQ": ("NDX", "QQQSIM")}   # fund: (index of the Aroon, series of the SMA200)
SP_FUNDS, NASDAQ_FUNDS = ("SPY", "SSO", "UPRO"), ("QQQ", "QLD", "TQQQ")

# the page's configurations (fractions): the post's defaults and the page's current ones
POST = {"n": 180, "band": 60, "bear": "SHORT_3X", "rsi_buy": 30, "rsi_len": 10, "stop": 0.05, "vol": 0.25, "vlen": 20, "freq": "WEEKLY", "dyn": False, "er": 0.0095, "spr": 0.0045, "trim": "CASH"}
SITE = {"n": 180, "band": 60, "bear": "SHORT_3X", "rsi_buy": 31, "rsi_len": 10, "stop": 0.02, "vol": 0.29, "vlen": 7, "freq": "WEEKLY", "dyn": True, "er": 0.0088, "spr": 0.0045, "trim": "TMF"}
REPLICATION = {"R_POST": (POST, 0), "R_SITE": (SITE, 0), "R_POST_delay1": (POST, 1), "R_SITE_delay1": (SITE, 1), "R_POST_fin": ({**POST, "dyn": True}, 0), "R_POST_trimTMF": ({**POST, "trim": "TMF"}, 0),
               "R_POST_er088_nofin_site": ({**SITE, "dyn": False, "er": 0.0095}, 0)}
SITE_VOL, POST_VOL = {"target": 0.29, "vlen": 7, "trim": "TMF"}, {"target": 0.25, "vlen": 20, "trim": "CASH"}
SITE_RSI, POST_RSI = {"rsi_buy": 31, "rsi_len": 10, "stop": 0.02}, {"rsi_buy": 30, "rsi_len": 10, "stop": 0.05}
# id: signal index, asset while on, asset while off, volatility trim, bounce (the legacy SPEC section 3)
RULES = {
    "A_CASH": {"sig": "NDX", "on": "TQQQ", "off": "CASH"},
    "A_SQQQ": {"sig": "NDX", "on": "TQQQ", "off": "SQQQ"},
    "A_TMF": {"sig": "NDX", "on": "TQQQ", "off": "TMF"},
    "A_IEF": {"sig": "NDX", "on": "TQQQ", "off": "IEF"},
    "A_SQQQ_VOL": {"sig": "NDX", "on": "TQQQ", "off": "SQQQ", "vol": SITE_VOL},
    "A_SQQQ_RSI": {"sig": "NDX", "on": "TQQQ", "off": "SQQQ", "bounce": SITE_RSI},
    "A_FULL_SITE": {"sig": "NDX", "on": "TQQQ", "off": "SQQQ", "vol": SITE_VOL, "bounce": SITE_RSI},
    "A_FULL_POST": {"sig": "NDX", "on": "TQQQ", "off": "SQQQ", "vol": POST_VOL, "bounce": POST_RSI},
    "A_QQQ": {"sig": "NDX", "on": "QQQ", "off": "CASH"},
    "A_QLD": {"sig": "NDX", "on": "QLD", "off": "CASH"},
    "S_CASH_UPRO": {"sig": "SPX", "on": "UPRO", "off": "CASH"},
    "S_IEF_UPRO": {"sig": "SPX", "on": "UPRO", "off": "IEF"},
    "S_SPXU_UPRO": {"sig": "SPX", "on": "UPRO", "off": "SPXU"},
    "S_SSO": {"sig": "SPX", "on": "SSO", "off": "CASH"},
    "S_SPY": {"sig": "SPX", "on": "SPY", "off": "CASH"},
}
NDX_RULES = tuple(r for r, v in RULES.items() if v["sig"] == "NDX")
SPX_RULES = tuple(r for r, v in RULES.items() if v["sig"] == "SPX")
CONTROLS = ("BASE", "TQQQ_BH", "UPRO_BH", "QQQ_BH", "SPY_BH", "NDX_SMA", "NDX_SMA_CASH", "SPX_SMA_CASH")
SAME_AS_HEAD_TO_HEAD = {"A_CASH": "TQQQ", "A_QQQ": "QQQ", "A_QLD": "QLD", "S_CASH_UPRO": "UPRO", "S_SSO": "SSO", "S_SPY": "SPY"}   # the rule is the Aroon column of that fund


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_020():
    """Study trend-sleeve/004's core (`held`, `slice_weights`, `compose`, `decide`), under another module name; it also loads studies return-stacking/004, portfolio/000, trend-sleeve/001, trend-sleeve/002 and trend-sleeve/003's code."""
    return _load("core_020", STUDIES / "trend-sleeve/004-sleeve-signal-upgrades" / "src" / "core.py")


def load_019():
    return load_020().load_019()


def load_018():
    return load_020().load_018()


def load_017():
    return load_020().load_017()


def load_015():
    return load_020().load_015()


def load_013():
    return load_020().load_013()


def load_run_013():
    return load_020().load_run_013()


def load_run_015():
    return load_020().load_run_015()


# ---- the states ---------------------------------------------------------------------------------------------------

def index_price(close: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """The close of a price index on the sessions of `index`: the last close on or before each session (forward fill), and only from the first close of the index on."""
    c = close.dropna()
    c = c[c > 0]
    if c.empty:
        raise ValueError("the index has no positive close: sync it with `oq-data sync yfinance --symbols <symbol>` and check the store")
    s = c.reindex(c.index.union(index)).ffill().reindex(index)
    return s.loc[c.index[0]:]


def aroon_state(px: pd.Series, n: int = N_AROON, band: float = BAND_AROON) -> pd.Series:
    """The Aroon(`n`) +-`band` state (`oq_tools.signals.trend.aroon_signal`): 1 above +band, 0 below -band, held on the edges and in between, 0 through the warm-up."""
    return aroon_signal(px, n, band)


def sma_state(px: pd.Series, n: int = SMA_N, band: float = SMA_BAND) -> pd.Series:
    """The SMA200 +-2% state (`oq_tools.signals.trend.ma_signal`) of the total-return series `px`."""
    return ma_signal(px, n, enter=band, exit=band)


def on_calendar(state: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """A 0/1 state on the sessions of `index`: the value of the same date, 0 where the state does not exist yet."""
    return state.reindex(index).fillna(0).astype(int)


# ---- the page's regime machine ------------------------------------------------------------------------------------

def regimes(px: pd.Series, n: int, band: float, rsi_buy: float | None, rsi_len: int, stop: float, pre: str = "ON") -> pd.Series:
    """The regime decided with the close of each day, "ON", "OFF" or "BOUNCE" (the page's `stepRegime`): ON above +`band`; below -`band` OFF, or BOUNCE when the RSI(`rsi_len`) is below `rsi_buy`
    and armed (the RSI at 45 or more arms it again; a bounce is bought once per arming); a BOUNCE ends in OFF when the index falls `stop` (a fraction) below its close at entry, and in ON above
    +`band`. `rsi_buy` None switches the bounce off; `pre` is the regime before the oscillator exists (the page holds ON, the rules of the study OFF)."""
    if pre not in ("ON", "OFF"):
        raise ValueError(f"pre must be 'ON' or 'OFF', got {pre!r}")
    ar = aroon(px, n)
    osc = (ar["up"] - ar["down"]).to_numpy()
    rs = rsi(px, rsi_len).to_numpy() if rsi_buy is not None else np.full(len(px), np.nan)
    x = px.to_numpy(float)
    out = np.empty(len(px), object)
    reg, entry, ready = pre, None, True
    for t in range(len(px)):
        if np.isnan(osc[t]):
            out[t] = reg = pre
            continue
        if not np.isnan(rs[t]) and rs[t] >= 45:
            ready = True
        if osc[t] > band:
            reg, entry, ready = "ON", None, True
        elif reg == "BOUNCE":
            if entry is not None and stop > 0 and x[t] / entry - 1 <= -stop:
                reg, entry = "OFF", None
        elif osc[t] < -band and rsi_buy is not None and not np.isnan(rs[t]) and rs[t] < rsi_buy and ready:
            reg, entry, ready = "BOUNCE", x[t], False
        elif osc[t] < -band:
            reg = "OFF"
        out[t] = reg
    return pd.Series(out, px.index)


def week_end(dates: pd.DatetimeIndex) -> np.ndarray:
    """True on the last session of each week (the next session falls on a weekday no later than today's) and on the last session of `dates`."""
    wd = np.asarray(dates.day_of_week)
    out = np.ones(len(dates), bool)
    out[:-1] = wd[1:] <= wd[:-1]
    return out


def vol_weights(px: pd.Series, reg: pd.Series, target: float | None, vlen: int, freq: str = "WEEKLY") -> np.ndarray:
    """The weight of the 3x core = clip(`target` / the realised volatility of `px` over `vlen` sessions, 0.15, 1), 1 while the volatility does not exist, reviewed on the last session of each week (or
    every session with `freq` other than WEEKLY) and on every change of regime, and held in between. `target` None or 0 gives 1."""
    if not target:
        return np.ones(len(px))
    v = realized_vol(px, vlen, log=True).to_numpy()
    ok = np.isfinite(v) & (v > 0)
    raw = np.where(ok, np.clip(target / np.where(ok, v, 1.0), 0.15, 1.0), 1.0)
    check = week_end(px.index) if freq == "WEEKLY" else np.ones(len(px), bool)
    r = reg.to_numpy()
    out, w, prev = np.empty(len(px)), raw[0], r[0]
    for t in range(len(px)):
        if r[t] != prev or check[t]:
            w = raw[t]
        prev = r[t]
        out[t] = w
    return out


# ---- the page's synthetic 3x fund ----------------------------------------------------------------------------------

def page_frame(ndx: pd.Series, tyx: pd.Series, irx: pd.Series) -> pd.DataFrame:
    """`ndx`, `tyx` and `irx` on the sessions of the Nasdaq-100 with the page's fill: the yield and the rate carried forward, the yield 7.5 and the rate 7.0 (percent) before their first valid close."""
    nd = ndx.dropna()
    nd = nd[nd > 0]
    ty = tyx.where(tyx > 0).reindex(nd.index.union(tyx.index)).ffill().reindex(nd.index).fillna(7.5)
    ir = irx.where(irx >= 0).reindex(nd.index.union(irx.index)).ffill().reindex(nd.index).fillna(7.0)
    return pd.DataFrame({"ndx": nd, "tyx": ty, "irx": ir})


def letftest(df: pd.DataFrame, cfg: dict, delay: int = 0) -> pd.DataFrame:
    """Daily returns of the page's strategy and of its 3x held, from `df` (`ndx`, `tyx`, `irx` as `page_frame` returns them). The regime decided with the close of t earns the return of t + 1 + `delay`
    (`delay` 0 is the page's own convention, the signal close). Funding: `dyn` off charges the fee only; on, the long fund pays the fee + 2 x (T-bill + spread) and the short earns the fee - 2 x max(0, T-bill
    - spread), the rate and the drag read from the day before; TMF is 3 x (yield / 252 - 17.5 x the change in yield) less the long fund's cost; every daily return is floored at -95%. `bear` is the
    asset while off ("SHORT_3X": the inverse 3x with the volatility trim, "TMF_3X", "CASH")."""
    if delay < 0:
        raise ValueError(f"delay must be at least 0, got {delay}")
    px, dates = df["ndx"], df.index
    rb = cfg["rsi_buy"] if cfg["rsi_buy"] and cfg["rsi_buy"] > 15 else None
    reg = regimes(px, cfg["n"], cfg["band"], rb, cfg["rsi_len"], cfg["stop"], pre="ON")
    w = vol_weights(px, reg, cfg["vol"], cfg["vlen"], cfg["freq"])
    fee, spr = cfg["er"], cfg["spr"]
    rf = df["irx"].to_numpy(float) / 100
    long_d, short_d = ((fee + 2 * (rf + spr)) / TRADING_DAYS, (fee - 2 * np.maximum(0.0, rf - spr)) / TRADING_DAYS) if cfg["dyn"] else (np.full(len(px), fee / TRADING_DAYS),) * 2
    x = px.to_numpy(float)
    r = np.zeros(len(x))
    r[1:] = x[1:] / x[:-1] - 1
    y = df["tyx"].to_numpy(float) / 100
    tlt = np.zeros(len(x))
    tlt[1:] = y[:-1] / TRADING_DAYS - 17.5 * np.diff(y)
    ld, sd = np.roll(long_d, 1), np.roll(short_d, 1)           # the drag of the day before (the first day earns nothing)
    tq, sq, tmf = np.maximum(-0.95, 3 * r - ld), np.maximum(-0.95, -3 * r - sd), np.maximum(-0.95, 3 * tlt - ld)
    k = 1 + delay
    regk = np.r_[np.full(k, reg.iloc[0]), reg.to_numpy()[:-k]]
    wk = np.r_[np.full(k, w[0]), w[:-k]]
    trim = tmf if cfg.get("trim", "TMF") == "TMF" else np.zeros(len(x))
    bear = {"SHORT_3X": wk * sq + (1 - wk) * trim, "TMF_3X": tmf, "CASH": np.zeros(len(x))}[cfg["bear"]]
    strat = np.where(regk == "OFF", bear, wk * tq + (1 - wk) * trim)
    strat[0] = tq[0] = 0.0
    return pd.DataFrame({"strat": strat, "bh": tq, "regime": regk, "weight": wk}, dates)


def nav_stats(r: pd.Series) -> dict:
    """CAGR (calendar years), maximum drawdown and the end value of 10,000 of a daily return series."""
    nav = (1.0 + r).cumprod()
    years = (r.index[-1] - r.index[0]).days / 365.25
    return {"cagr": float(nav.iloc[-1] ** (1 / years) - 1), "max_drawdown": float((nav / nav.cummax() - 1).min()), "end_10k": float(10_000 * nav.iloc[-1]), "years": float(years)}


# ---- the legs the rules hold ---------------------------------------------------------------------------------------

def leg_levels(px: pd.DataFrame, raw: bool = False) -> pd.DataFrame:
    """The daily levels of the legs (`LEGS`) from the frame of `load_prices`: SPY and QQQ are the index total return (SPYSIM, QQQSIM) and CASH is CASHX; UPRO, TQQQ, QLD, SSO and IEF are the real fund
    from its launch on its simulation less the stated expense ratio before it (study return-stacking/004's and trend-sleeve/004's rule; `raw` keeps the simulation as it is, as the legacy took it); SQQQ, SPXU and TMF are the store's
    modifiers, which carry their own ratio. A leg is missing before its series starts."""
    p3 = load_013().load_003()
    cols = {"SPY": px["SPYSIM"].dropna(), "QQQ": px["QQQSIM"].dropna(), "CASH": px["CASHX"].dropna()}
    for fund, sim in SIM_OF.items():
        s = px[sim].dropna()
        cols[fund] = s if raw else p3.splice(px[fund].dropna(), p3.less_er(s.pct_change(), ER_PRE[fund]))
    for leg, ticker in MOD.items():
        cols[leg] = px[ticker].dropna()
    return pd.DataFrame(cols).sort_index()[list(LEGS)]


def frame(levels: pd.DataFrame, cols, start, end=None) -> pd.DataFrame:
    """`cols` of `levels` from the first session on or after `start` to `end` (inclusive), the sessions where all of them exist, rebased to 1 on the first."""
    g = levels[list(cols)].loc[pd.Timestamp(str(start)):None if end is None else pd.Timestamp(str(end))].dropna()
    if g.empty:
        raise ValueError(f"no session between {start} and {end} holds every one of {list(cols)}: check the series dates in meta.yaml")
    return g / g.iloc[0]


# ---- the weights --------------------------------------------------------------------------------------------------

def rule_weights(px: pd.Series, index: pd.DatetimeIndex, rule: dict, n: int = N_AROON, band: float = BAND_AROON) -> pd.DataFrame:
    """The target weights decided with the close of each session of `index` by a rule of `RULES` on the index price `px` (on its own, later start): the on asset while ON or BOUNCE, the off asset while
    OFF, and the volatility trim (core weight clip(target / vol), the rest in the trim asset; the page applies it only when the off asset is a short). Before the index starts the off asset holds 100%.
    The warm-up of the oscillator is OFF."""
    spec = rule.get("bounce") or {}
    vol = rule.get("vol")
    on, off = rule["on"], rule["off"]
    reg = regimes(px, n, band, spec.get("rsi_buy"), spec.get("rsi_len", 10), spec.get("stop", 0.0), pre="OFF")
    w = vol_weights(px, reg, vol["target"] if vol else None, vol["vlen"] if vol else 7)
    is_off = (reg == "OFF").to_numpy()
    core = np.where(is_off & (off not in SHORTS), 1.0, w)
    acc: dict[str, np.ndarray] = {}

    def add(col: str, x) -> None:
        acc[col] = acc.get(col, 0.0) + x

    add(on, np.where(is_off, 0.0, core))
    add(off, np.where(is_off, core, 0.0))
    if vol:
        add(vol["trim"], 1.0 - core)
    out = pd.DataFrame(0.0, index=index, columns=list(acc))
    out.loc[px.index, list(acc)] = np.column_stack([acc[c] for c in acc])
    out.loc[index < px.index[0], off] = 1.0
    return out


def held_weights(decided: pd.DataFrame, sessions: pd.DatetimeIndex, off: str, lag: int = 1) -> pd.DataFrame:
    """The weights held on each session of `sessions`: the ones decided `lag` sessions earlier (`lag` 1: the signal of the close of t is traded at the close of t + 1, the new asset earns from t + 2),
    the first `lag` sessions entirely in `off`. The decision is read on the window's own sessions, as studies trend-sleeve/003 and trend-sleeve/004 read the state."""
    if lag < 0:
        raise ValueError(f"lag must be at least 0, got {lag}")
    w = decided.reindex(sessions).fillna(0.0).shift(lag)
    if lag:
        w.iloc[:lag] = 0.0
        if off not in w:
            w[off] = 0.0
        w.iloc[:lag, w.columns.get_loc(off)] = 1.0
    return w


def two_asset(state: pd.Series, on: str, off: str) -> pd.DataFrame:
    """Decided weights of a 0/1 state: `on` while 1 and `off` while 0 (one column when they are the same asset)."""
    if on == off:
        return pd.DataFrame({on: pd.Series(1.0, state.index)})
    return pd.DataFrame({on: state.astype(float), off: 1.0 - state.astype(float)})


# ---- the statistics -----------------------------------------------------------------------------------------------

def era_cagr(eq: pd.Series, start, end) -> float | None:
    """The CAGR of a curve between two dates (the base is the last close before `start`; None where the curve does not cover the era), by its own sessions: (final / base) ** (252 / sessions) - 1."""
    a = None if start is None else pd.Timestamp(str(start))
    b = None if end is None else pd.Timestamp(str(end))
    x = eq.loc[a:b] if a is not None or b is not None else eq
    if len(x) < 5 or (a is not None and eq.index[0] > a + pd.Timedelta(days=10)) or (b is not None and eq.index[-1] < b - pd.Timedelta(days=10)):
        return None
    ret = eq.pct_change().loc[a:b].dropna()          # the first session of the era earns its return from the close before it
    return float((1.0 + ret).prod() ** (TRADING_DAYS / len(ret)) - 1.0)


def era_gap(a: pd.Series, b: pd.Series, start, end) -> float | None:
    """The yearly gap of two curves in an era: `a`'s CAGR less `b`'s, as `era_cagr` reads them."""
    x, y = era_cagr(a, start, end), era_cagr(b, start, end)
    return None if x is None or y is None else x - y


def era_log_gap(a: pd.Series, b: pd.Series, start, end) -> float | None:
    """The post's statistic inside an era: the monthly log-return difference of the two curves cut to the era, as a yearly rate (`exp(12 x the mean) - 1`); None where either curve does not cover it."""
    if era_cagr(a, start, end) is None or era_cagr(b, start, end) is None:
        return None
    lo, hi = (None if start is None else pd.Timestamp(str(start))), (None if end is None else pd.Timestamp(str(end)))
    first = 0 if lo is None else max(int(a.index.searchsorted(lo)) - 1, 0)           # from the close before the era: the first session's return is the era's
    return float(load_018().delta_annual(monthly_gap(a.iloc[first:].loc[:hi], b.iloc[first:].loc[:hi])))


def monthly_gap(a: pd.Series, b: pd.Series) -> np.ndarray:
    """The monthly log-return difference of two curves on the same sessions (study trend-sleeve/002's)."""
    return load_018().log_diff_monthly(a, b)


def share_beating(cagrs: dict, base: float) -> float:
    """The share of the cells of a grid whose CAGR is above `base`."""
    return float(np.mean([v > base for v in cagrs.values()]))


def rank_of(cagrs: dict, key) -> int:
    """The rank (1 = best) of one cell among the cells of a grid."""
    return int(sum(v > cagrs[key] for v in cagrs.values()) + 1)


def decide(row: dict, rule: dict) -> dict:
    """Study trend-sleeve/004's frozen swap rule (`decide`): the three clauses are reported and the swap needs all of them."""
    return load_020().decide(row, rule)
