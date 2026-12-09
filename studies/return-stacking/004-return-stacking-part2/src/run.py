"""Study return-stacking/004: return stacking, part 2. Leveraged sleeves (UPRO, TQQQ, TECL) in RSST 40 / GDE 40, "beat SPY and fall less", the 15% tax on six mixes,
the moving-average band tested on the UPRO slice alone over 1928-2026, the neighbourhood rule over a grid of 128 settings, the risk-off asset,
the other stacked trend funds, and the final rule of the slice (SMA200 +-2% -> UPRO / IEF).

`uv run python studies/return-stacking/004-return-stacking-part2/src/run.py` writes results/ and assets/ and prints the verdicts. Bars, gates, dates and the
family come from meta.yaml, written before the first run. The 1999-12-31 to 2026-09-30 *parity* version reproduces the post's setting (its
signal bug included); the *base* runs to 2026-11-27 with the signal computed on SPYSIM's full history.
"""

from __future__ import annotations

import datetime
import importlib.util
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

from oq_data import store
from oq_tools.core.backtest import load_prices
from oq_tools.core.relative import relative_equity, relative_summary, telltale, windows
from oq_tools.report.tables import markdown_table
from oq_tools.validation.bootstrap import stationary_indices
from oq_tools.validation.gates import REQUIRED, run_gates
from oq_tools.validation.pbo import pbo as pbo_fn

META, STUDY = C.META, C.STUDY
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
C7 = C.load_007()
C5 = C7.load_005()
P3 = C.load_003()
REL = C.load_007_relative()


def _load_run_005():
    """The headline helper of study static-leverage/002's run, loaded from its file (not copied)."""
    spec = importlib.util.spec_from_file_location("run_005", STUDY.parents[1] / "static-leverage/002-beat-spy-static-stacks" / "src" / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


R5 = _load_run_005()
BARS = META["bars"]
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 10_000
TAX = META["costs"]["tax_rate"]
INITIAL = C.INITIAL
HS = tuple(BARS["relative_horizons"])
WS = dict(zip(BARS["relative_horizons"], BARS["relative_weights"]))
PARITY_END = str(META["parity"]["window"][1])
SLEEVE_START = str(META["datasets"]["sleeve_start"])
TOL = META["parity"]["tolerance"]
FROM_2010 = "2010-01-01"
WORKING = ("CASH", "UPRO", "SPY", "IEF")

# ---- the portfolios --------------------------------------------------------------------------------

FIXED = {"REF": {"RSST": 0.4, "GDE": 0.4, "AVUV": 0.1, "SPMO": 0.1},
         "UPRO_FIXED": {"RSST": 0.4, "GDE": 0.4, "UPRO": 0.2}, "TQQQ_FIXED": {"RSST": 0.4, "GDE": 0.4, "TQQQ": 0.2},
         "TECL_FIXED": {"RSST": 0.4, "GDE": 0.4, "TECL": 0.2},
         "SSO21": {"RSST": 0.25, "GDE": 0.30, "ZROZ": 0.21, "SSO": 0.24}, "ZUPRO10": {"RSST": 0.4, "GDE": 0.3, "ZROZ": 0.2, "UPRO": 0.1},
         "ZMIX": {"RSST": 0.4, "GDE": 0.35, "ZROZ": 0.25}, "NOB": {"RSST": 0.5, "GDE": 0.3, "AVUV": 0.2},
         "SSO20": {"RSST": 0.4, "GDE": 0.4, "SSO": 0.2}, "UPRO10_ZROZ10": {"RSST": 0.4, "GDE": 0.4, "UPRO": 0.1, "ZROZ": 0.1},
         "SPMO20": {"RSST": 0.4, "GDE": 0.4, "SPMO": 0.2}, "C32": {"RSST": 0.5, "UPRO": 0.25, "ZROZ": 0.25}, **{k: C7.WEIGHTS[k] for k in ("ZAV", "EVEN", "HALF", "R40G60")}}
BASE_OF = {"UPRO": "SPY", "TQQQ": "QQQ", "TECL": "XLK"}
SLEEVE = {"UPRO_SMA": ("UPRO", "sma", "TBILL", "asset"), "TQQQ_SMA": ("TQQQ", "sma", "TBILL", "asset"), "TECL_SMA": ("TECL", "sma", "TBILL", "asset"),
          "UPRO_SMA1X": ("UPRO", "sma", "SPY", "asset"), "TQQQ_SMA1X": ("TQQQ", "sma", "QQQ", "asset"), "TECL_SMA1X": ("TECL", "sma", "XLK", "asset"),
          **{f"UPRO_{s}": ("UPRO", s, "TBILL", "asset") for s in ("sma_5", "ema", "ema_5", "sma_1", "sma_2", "sma_3", "closes3", "month_end")},
          **{f"UPRO_{s}_PR": ("UPRO", s, None, "prorata") for s in ("sma", "sma_5", "ema", "ema_5")},
          "FINAL": ("UPRO", "sma_2", "IEF", "asset")}
SLEEVE["UPRO_sma"] = SLEEVE["UPRO_SMA"]
STEP11 = ("REF", "UPRO_FIXED", "TQQQ_FIXED", "TECL_FIXED", "UPRO_SMA", "TQQQ_SMA", "TECL_SMA", "UPRO_SMA1X", "TQQQ_SMA1X", "TECL_SMA1X")
STEP12 = ("UPRO_SMA", "SSO21", "ZUPRO10", "ZMIX", "NOB")
STEP14 = ("SSO20", "UPRO10_ZROZ10", "SPMO20", "SSO21", "NOB", "UPRO_SMA")
STEP15 = ("sma", "sma_5", "ema", "ema_5")
STEP16 = ("sma", "sma_1", "sma_2", "sma_3", "sma_5", "ema_5", "closes3", "month_end")
LABEL = {"REF": "AVUV 10 / SPMO 10 (reference)", "UPRO_FIXED": "UPRO, fixed", "TQQQ_FIXED": "TQQQ, fixed", "TECL_FIXED": "TECL, fixed",
         "UPRO_SMA": "UPRO, SMA200 -> T-bills", "TQQQ_SMA": "TQQQ, SMA200 -> T-bills", "TECL_SMA": "TECL, SMA200 -> T-bills",
         "UPRO_SMA1X": "UPRO, SMA200 -> SPY", "TQQQ_SMA1X": "TQQQ, SMA200 -> QQQ", "TECL_SMA1X": "TECL, SMA200 -> XLK",
         "SSO21": "25 RSST / 30 GDE / 21 ZROZ / 24 SSO", "ZUPRO10": "40 RSST / 30 GDE / 20 ZROZ / 10 UPRO", "ZMIX": "40 RSST / 35 GDE / 25 ZROZ",
         "NOB": "50 RSST / 30 GDE / 20 AVUV", "SSO20": "40 RSST / 40 GDE / 20 SSO", "UPRO10_ZROZ10": "40 RSST / 40 GDE / 10 UPRO / 10 ZROZ",
         "SPMO20": "40 RSST / 40 GDE / 20 SPMO", "C32": "50 RSST / 25 UPRO / 25 ZROZ", "SPY": "SPY",
         "FINAL": "40 RSST / 40 GDE / 20 sleeve (SMA200 +-2% -> UPRO / IEF)", "FINAL_TBILL": "the same, exit into T-bills",
         "sma": "SMA200", "sma_1": "SMA200 +-1%", "sma_2": "SMA200 +-2%", "sma_3": "SMA200 +-3%", "sma_5": "SMA200 +-5%", "ema": "EMA125",
         "ema_5": "EMA125 +-5%", "closes3": "SMA200, 3 closes in a row", "month_end": "SMA200, month-end check only"}
LONG = {"UPRO_SMA": "40 RSST / 40 GDE / 20 UPRO, SMA200 -> T-bills", "UPRO_sma_2": "40 RSST / 40 GDE / 20 UPRO, SMA200 +-2% -> T-bills"}
LABEL["UPRO_sma_2"] = LONG["UPRO_sma_2"]


def lab(n: str) -> str:
    """The long name of a portfolio, for the tables outside step 11 (where every row is '20% of ...')."""
    return LONG.get(n, LABEL.get(n, n))


def tick(label: str, t0: float) -> float:
    print(f"[{time.time() - t0:7.1f}s] {label}", file=sys.stderr, flush=True)
    return time.time()


def prices() -> pd.DataFrame:
    return load_prices(META["datasets"]["tickers"])


# ---- the signals -----------------------------------------------------------------------------------

def make_state(p: pd.Series, sig) -> pd.Series:
    """The state of a signal on the price series `p`: a key of meta.yaml's `signals`, one of the two filters, or a (kind, n, band) cell of the grid."""
    if sig == "closes3":
        return C.confirmed(p, 200, 3)
    if sig == "month_end":
        return C.month_end_state(C.sleeve_state(p, "sma", 200, 0.0))
    kind, n, band = sig if isinstance(sig, tuple) else C.SIGNALS[sig]
    return C.sleeve_state(p, kind, n, band)


class Setup:
    """The funds of one run (full premium and half), the signals' price series and a cache of curves. `bug` computes the signal on the panel only
    (the post's own, from the first session of the panel)."""

    def __init__(self, tag: str, funds: pd.DataFrame, half: pd.DataFrame, px: pd.DataFrame, bug: bool):
        self.tag, self.funds, self.half, self.px, self.bug = tag, funds, half, px, bug
        self.idx, self.cash, self.spy = funds.index, funds["TBILL"], funds["SPY"]
        self.base_px = {"SPY": px["SPYSIM"].dropna(), "QQQ": px["QQQSIM"].dropna(), "XLK": px["XLKSIM"].dropna()}
        self._state, self._curve, self._win = {}, {}, {}

    def sliced(self, start: str) -> "Setup":
        f, h = self.funds.loc[start:], self.half.loc[start:]
        return Setup(f"{self.tag}@{start}", f / f.iloc[0], h / h.iloc[0], self.px, self.bug)

    def state(self, base: str, sig) -> pd.Series:
        key = (base, sig)
        if key not in self._state:
            p = self.base_px[base]
            if self.bug:
                p = p.loc[self.idx[0]:]
            self._state[key] = make_state(p, sig).reindex(self.idx, method="ffill").fillna(0).astype(int)
        return self._state[key]

    def weights(self, name: str, lag: int = 1) -> pd.DataFrame:
        if name in FIXED:
            return C.fixed_weights(self.idx, FIXED[name])
        etf, sig, off, risk_off = SLEEVE[name]
        return C.sleeve_weights(self.state(BASE_OF[etf], sig), C.BASE, C.SLEEVE_WEIGHT, etf, off, risk_off, lag)

    def curve(self, name: str, *, half: bool = False, tax: float = 0.0, cost: float = COST, lag: int = 1, freq: str = "M", d1: bool = False) -> pd.Series:
        if name == "SPY":
            return INITIAL * self.spy / self.spy.iloc[0]
        key = (name, half, tax, cost, lag, freq, d1)
        if key not in self._curve:
            self._curve[key] = C.portfolio_curve(self.weights(name, lag), self.half if half else self.funds, cost, tax=tax, freq=freq, d1=d1)
        return self._curve[key]

    def wins(self, name: str, *, half: bool = False, tax: float = 0.0) -> dict:
        key = (name, half, tax)
        if key not in self._win:
            eq = self.curve(name, half=half, tax=tax)
            pos = C.month_end_positions(eq.index)
            self._win[key] = {h: C.window_stats(eq, pos, h) for h in HS}
        return self._win[key]

    def bfl(self, name: str, *, half: bool = False, tax: float = 0.0, margin: float = 0.0, start=None, before=None) -> dict:
        mix, spy = self.wins(name, half=half, tax=tax), self.wins("SPY")
        if before is not None:
            cut = pd.Timestamp(before)
            mix, spy = {h: t[t.index < cut] for h, t in mix.items()}, {h: t[t.index < cut] for h, t in spy.items()}
        return C.beat_and_fell_less(mix, spy, WS, margin=margin, start=start)


# ---- statistics ------------------------------------------------------------------------------------

def sharpe_post(eq: pd.Series, cash: pd.Series) -> float:
    """The post's Sharpe: monthly returns in excess of T-bills, times the square root of 12."""
    pos = C.month_end_positions(eq.index)
    e, c = eq.to_numpy(float)[pos], cash.reindex(eq.index).ffill().to_numpy(float)[pos]
    x = e[1:] / e[:-1] - c[1:] / c[:-1]
    return float(x.mean() / x.std(ddof=1) * np.sqrt(12))


def head(eq: pd.Series, cash: pd.Series) -> dict:
    h = R5.headline(eq, cash)
    h["sharpe_post"] = sharpe_post(eq, cash)
    return h


def lens(eq: pd.Series, spy: pd.Series) -> dict:
    """Final wealth over SPY (weighted geometric mean over horizons), share of windows ahead, the worst point below SPY, on the month ends."""
    pos = C.month_end_positions(eq.index)
    R = REL.relative_levels(eq.to_numpy(float)[pos][None, :], spy.to_numpy(float)[pos])
    w = REL.ending_wealth(R, HS, tuple(WS.values()))
    return {"wealth": float(w["wealth"][0]), "share": float(w["share"][0]), "worst": float(REL.worst_point(R, HS)[0])}


def window_return(eq: pd.Series, a: str, b: str) -> float:
    """Return from the close of `a` (or the first session on or after it) to the close of `b` (or the last session on or before it)."""
    x = eq.loc[str(a):str(b)]
    return float(x.iloc[-1] / x.iloc[0] - 1)


def peak_to_trough(eq: pd.Series, a: str, b: str) -> float:
    x = eq.loc[str(a):str(b)]
    return float(x.min() / x.iloc[0] - 1)


def cagr_of(level: pd.Series) -> float:
    return float((level.iloc[-1] / level.iloc[0]) ** (365.25 / (level.index[-1] - level.index[0]).days) - 1)


def mdd_of(level: pd.Series) -> float:
    return float((level / level.cummax()).min() - 1)


def stress(eq: pd.Series) -> dict:
    out = {}
    for name, (a, b) in BARS["stress"].items():
        a, b = pd.Timestamp(str(a)), pd.Timestamp(str(b))
        before = eq.loc[:a - pd.Timedelta(days=1) if (a.month, a.day) == (1, 1) else a]
        out[name] = None if before.empty or eq.index[0] > a else float(eq.loc[:b].iloc[-1] / before.iloc[-1] - 1)
    return out


def summary_of(S: Setup, name: str, *, tax: float = 0.0, half: bool = False, windows_too: bool = False) -> dict:
    """One portfolio's block: headline, the lens relative to SPY, the Covid peak to trough, the stress returns and, on request, the windows."""
    eq = S.curve(name, half=half, tax=tax)
    out = {"headline": head(eq, S.cash), "lens": lens(eq, S.spy), "covid": peak_to_trough(eq, *BARS["stress"]["COVID"]), "stress": stress(eq)}
    if windows_too:
        out["bfl_all"] = S.bfl(name, half=half, tax=tax)["share"]
        out["bfl_2010"] = S.bfl(name, half=half, tax=tax, start=FROM_2010)["share"]
    return out


def drawdown_bootstrap(rets: dict, spy: np.ndarray, paths: int, mean_block: int, seed: int, chunk: int = 250) -> dict:
    """Stationary-bootstrap paths of the daily returns (the same indices for every curve and SPY): the chance that a curve's maximum drawdown in a
    path is worse than SPY's in the same path, and the median of its maximum drawdown."""
    rng = np.random.default_rng(seed)
    n = len(spy)
    idx = np.stack([stationary_indices(n, n, mean_block, rng) for _ in range(paths)])

    def mdd(r: np.ndarray) -> np.ndarray:
        out = np.empty(paths)
        for a in range(0, paths, chunk):
            eq = np.cumprod(1 + r[idx[a:a + chunk]], axis=1)
            out[a:a + chunk] = (eq / np.maximum(np.maximum.accumulate(eq, axis=1), 1.0) - 1).min(1)
        return out

    base = mdd(spy)
    out = {"SPY": {"p_worse": 0.0, "median_max_drawdown": float(np.median(base))}}
    for name, r in rets.items():
        m = mdd(r)
        out[name] = {"p_worse": float((m < base).mean()), "median_max_drawdown": float(np.median(m))}
    return out


def cagr_bootstrap(a: pd.Series, b: pd.Series, paths: int, mean_block: int, seed: int) -> dict:
    """Paired stationary bootstrap of the monthly returns of two curves: the chance that `a`'s CAGR is above `b`'s."""
    pos = C.month_end_positions(a.index)
    ra, rb = (np.diff(x.to_numpy(float)[pos]) / x.to_numpy(float)[pos][:-1] for x in (a, b))
    rng = np.random.default_rng(seed)
    n = len(ra)
    wins_, gaps = 0, []
    for _ in range(paths):
        i = stationary_indices(n, n, mean_block, rng)
        ga, gb = np.prod(1 + ra[i]) ** (12 / n) - 1, np.prod(1 + rb[i]) ** (12 / n) - 1
        wins_ += ga > gb
        gaps.append(ga - gb)
    return {"p_above": float(wins_ / paths), "gap_median": float(np.median(gaps)), "paths": paths}


def pbo_of(curves: dict, cash: pd.Series, n_blocks: int, over: str = "cash") -> dict:
    """PBO (CSCV) of the monthly returns of `curves` in excess of T-bills (or of SPY, `over` "spy")."""
    pos = C.month_end_positions(next(iter(curves.values())).index)
    ref = cash if over == "cash" else curves["SPY"]
    r = ref.reindex(next(iter(curves.values())).index).ffill().to_numpy(float)[pos]
    cols = [n for n in curves if not (over == "spy" and n == "SPY")]
    m = np.column_stack([np.diff(curves[n].to_numpy(float)[pos]) / curves[n].to_numpy(float)[pos][:-1] - np.diff(r) / r[:-1] for n in cols])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        p = pbo_fn(m, n_blocks)
    return {"pbo": float(p["pbo"]), "n_blocks": int(p["n_blocks"]), "n_configs": int(m.shape[1]), "n_combinations": int(p["n_combinations"])}


# ---- the sleeve alone ------------------------------------------------------------------------------

def alone(f: pd.DataFrame, sig, *, off: str = "CASH", lag: int = 2, cost: float = COST, start: str = SLEEVE_START, end: str | None = None) -> dict:
    """The UPRO slice alone: UPRO while the state of `sig` (on SPY's full history) is on, `off` otherwise, 5 bps a leg at each switch, before tax,
    from the first session on or after `start` (the level is 1 there). Returns the level, the position and the daily returns."""
    pos = C.position(make_state(f["SPY"], sig), lag)
    r = C.sleeve_returns(f["UPRO"].pct_change(), f[off].pct_change(), pos, cost).loc[start:end]
    r = r.copy()
    r.iloc[0] = 0.0
    level = (1 + r).cumprod()
    return {"level": level, "pos": pos.loc[level.index], "r": r}


def buy_hold(f: pd.DataFrame, col: str, start: str, end: str | None) -> pd.Series:
    x = f[col].loc[start:end]
    return x / x.iloc[0]


def era_stats(level: pd.Series, a: str, b: str | None) -> dict:
    x = level.loc[a:b]
    return {"cagr": cagr_of(x), "max_drawdown": mdd_of(x)}


ERAS = {k: tuple(None if x is None else str(x) for x in v) for k, v in META["sleeve"]["eras"].items()}
OVERFIT_SIGNALS = {"SMA200": "sma", "EMA125": "ema", "SMA200 +-5%": "sma_5", "EMA125 +-5%": "ema_5"}
HORIZONS_LONG = tuple(META["sleeve"]["windows"]["horizons_years"])


def overfit_block(f: pd.DataFrame, end: str | None) -> tuple[dict, pd.Series]:
    """Step 15, the overfitting test, on the slice alone: the average CAGR and maximum drawdown of the rolling windows of 1 to 30 years for the four
    signals, UPRO and SPY; how often EMA125 +-5% beats SMA200; the eras; the switches a year; the 10-year gap by window start."""
    runs = {k: alone(f, s, end=end) for k, s in OVERFIT_SIGNALS.items()}
    first = next(iter(runs.values()))["level"].index
    levels = {**{k: v["level"] for k, v in runs.items()}, "UPRO": buy_hold(f, "UPRO", first[0], end).reindex(first),
              "SPY": buy_hold(f, "SPY", first[0], end).reindex(first)}
    pos = C.month_end_positions(first)
    tabs = {k: {h: C.window_stats(lv, pos, h) for h in HORIZONS_LONG} for k, lv in levels.items()}
    avg = {k: {h: float(t[h]["cagr"].mean()) for h in HORIZONS_LONG} for k, t in tabs.items()}
    avg_dd = {k: {h: float(t[h]["max_drawdown"].mean()) for h in HORIZONS_LONG} for k, t in tabs.items()}
    n_windows = {h: int(len(tabs["SMA200"][h])) for h in HORIZONS_LONG}
    share = {h: {"cagr": float((tabs["EMA125 +-5%"][h]["cagr"] > tabs["SMA200"][h]["cagr"]).mean()),
                 "max_drawdown": float((tabs["EMA125 +-5%"][h]["max_drawdown"] > tabs["SMA200"][h]["max_drawdown"]).mean())} for h in HORIZONS_LONG}
    ema_vs_sma = {h: float((tabs["EMA125"][h]["cagr"] > tabs["SMA200"][h]["cagr"]).mean()) for h in HORIZONS_LONG}
    eras = {era: {k: era_stats(lv, *ERAS[era]) for k, lv in levels.items()} for era in ERAS}
    gap10 = (tabs["EMA125 +-5%"][10]["cagr"] - tabs["SMA200"][10]["cagr"])
    before = gap10[gap10.index < "1972-01-01"]
    after = gap10[gap10.index >= "1972-01-01"]
    return {"window": [str(first[0].date()), str(first[-1].date())], "avg_cagr": avg, "avg_max_drawdown": avg_dd, "n_windows": n_windows,
            "ema5_beats_sma": share, "ema_beats_sma": ema_vs_sma, "eras": eras,
            "switches_per_year": {k: C.switches_per_year(runs[k]["pos"]) for k in runs},
            "gap10": {"worst": float(gap10.min()), "best": float(gap10.max()), "share_positive_before_1972": float((before > 0).mean()), "n_before": int(len(before)),
                      "share_positive_since_1972": float((after > 0).mean()), "n_after": int(len(after))}}, gap10


def grid_block(f: pd.DataFrame, end: str | None) -> tuple[dict, np.ndarray, pd.DataFrame]:
    """Step 16: the 128 settings on the slice alone (UPRO <-> T-bills, 1928 on): the average 10-year CAGR, the CAGR in 1928-1999 and 2000 on, the
    switches a year, the neighbourhood score of each; the two noise filters; the band curve of the SMA200. Returns the block, the daily-return
    matrix of the 128 and the table."""
    rows, rets = [], []
    for kind, n, band in C.SIGNAL_GRID:
        a = alone(f, (kind, n, band), end=end)
        lv = a["level"]
        pos = C.month_end_positions(lv.index)
        rows.append({"kind": kind, "n": n, "band": band, "c10": C.mean_window_cagr(lv, pos, 10), "early": cagr_of(lv.loc[:"1999-12-31"]),
                     "late": cagr_of(lv.loc["1999-12-31":]), "switches": C.switches_per_year(a["pos"])})
        rets.append(a["r"].to_numpy())
    t = pd.DataFrame(rows)
    t["worst_era"] = t[["early", "late"]].min(axis=1)
    t["nb"] = np.nan
    for kind in ("sma", "ema"):
        m = t[t["kind"] == kind]
        piv = m.pivot(index="n", columns="band", values="c10")
        nb = C.neighborhood(piv).stack()
        t.loc[m.index, "nb"] = [nb[(n, b)] for n, b in zip(m["n"], m["band"])]
    cell = lambda k, n, b: t[(t["kind"] == k) & (t["n"] == n) & np.isclose(t["band"], b)].iloc[0].to_dict()  # noqa: E731
    best = t.sort_values("nb", ascending=False).iloc[0].to_dict()
    filters = {}
    for sig in ("closes3", "month_end"):
        a = alone(f, sig, end=end)
        lv = a["level"]
        filters[sig] = {"c10": C.mean_window_cagr(lv, C.month_end_positions(lv.index), 10), "early": cagr_of(lv.loc[:"1999-12-31"]),
                        "late": cagr_of(lv.loc["1999-12-31":]), "switches": C.switches_per_year(a["pos"])}
    bands = {f"{b:g}": cell("sma", 200, b) for b in META["signals"]["grid"]["bands"]}
    out = {"best_neighbourhood": best, "top5": t.sort_values("nb", ascending=False).head(5).to_dict("records"),
           "sma200_2": cell("sma", 200, 0.02), "sma200": cell("sma", 200, 0.0), "ema125": cell("ema", 125, 0.0), "ema125_5": cell("ema", 125, 0.05),
           "neighbours": {"sma200_1": cell("sma", 200, 0.01)["c10"], "sma200_3": cell("sma", 200, 0.03)["c10"], "sma175_2": cell("sma", 175, 0.02)["c10"],
                          "sma250_2": cell("sma", 250, 0.02)["c10"]},
           "best_sma_nb": float(t[t["kind"] == "sma"]["nb"].max()), "best_ema_nb": float(t[t["kind"] == "ema"]["nb"].max()),
           "block_sma_150_250_to_3": {"min": float(t[(t["kind"] == "sma") & t["n"].between(150, 250) & (t["band"] <= 0.03 + 1e-9)]["c10"].min()),
                                      "max": float(t[(t["kind"] == "sma") & t["n"].between(150, 250) & (t["band"] <= 0.03 + 1e-9)]["c10"].max())},
           "filters": filters, "bands_sma200": bands, "n_settings": int(len(t))}
    return out, np.column_stack(rets), t


# ---- the post's own numbers ------------------------------------------------------------------------
# What the post printed (its simulated series, 1999-12-31 to 2026-09-30, 5 bps a side, signals that started counting on the panel's first day).
POST14 = {
    "step9": {"C32": (0.115, -0.58, 0.55), "SPY": (0.083, -0.55, 0.48), "y2000_2019": {"SPY": 0.061, "mixes": (0.107, 0.116)},
              "y2010_2019": {"SPY": 0.135, "mixes": (0.144, 0.168)}, "windows_ending_2019": 121,
              "scv": {"boom": (0.184, 0.622, 0.283), "crash": (-0.081, -0.829, -0.474), "faang": (0.143, 0.234, 0.166), "y2022": (-0.049, -0.326, -0.181),
                      "ai": (0.168, 0.346, 0.233), "all": (0.114, 0.088, 0.083)}},
    "step11": {"REF": (1.82, 0.136, -0.46, -0.34, 0.12), "UPRO_FIXED": (2.16, 0.138, -0.64, -0.55, 0.98), "TQQQ_FIXED": (3.01, 0.142, -0.77, -0.77, 1.00),
               "UPRO_SMA": (2.16, 0.145, -0.43, -0.35, 0.08), "TQQQ_SMA": (2.65, 0.158, -0.46, -0.46, 0.26), "pbo": 0.99},
    "step12": {"UPRO_SMA": (0.145, -0.42, 0.93, 0.92, 0.88), "SSO21": (0.123, -0.47, 0.93, 0.88, 0.86), "ZUPRO10": (0.128, -0.45, 0.93, 0.86, 0.86),
               "ZMIX": (0.125, -0.32, 0.85, 0.73, 0.42), "NOB": (0.135, -0.47, 0.75, 0.74, 0.04)},
    "covid": {"SPY": -0.337, "SSO21": -0.324, "UPRO_SMA": -0.325, "SPMO20": -0.336, "UPRO_sma_2": -0.340, "UPRO10_ZROZ10": -0.354, "NOB": -0.371, "SSO20": -0.396},
    "step14": {"SSO20": (0.135, 0.127, -0.56, 1.74, 1.31, -0.15, 0.98, 0.02, 0.00), "UPRO10_ZROZ10": (0.135, 0.126, -0.51, 1.74, 1.28, -0.17, 0.98, 0.75, 0.02),
               "SPMO20": (0.133, 0.125, -0.46, 1.62, 1.21, -0.23, 0.95, 0.92, 0.83), "SSO21": (0.123, 0.113, -0.49, 1.52, 1.19, -0.20, 0.94, 0.90, 0.74),
               "NOB": (0.135, 0.127, -0.48, 1.55, 1.15, -0.22, 0.93, 0.75, 0.03), "UPRO_SMA": (0.149, 0.138, -0.43, 1.85, 1.39, -0.19, 0.97, 0.93, 0.87),
               "pbo": 0.73},
    "step15": {"sma": (0.138, -0.43, 5.9, 0.93, 0.88, 0.87), "sma_5": (0.143, -0.42, 0.6, 0.75, 0.74, 0.02), "ema": (0.137, -0.43, 10.6, 0.92, 0.88, 0.84),
               "ema_5": (0.147, -0.41, 0.8, 0.93, 0.91, 0.86), "prorata_mdd": {"ema_5": -0.48, "sma": -0.50}, "bootstrap_p": 0.96, "pbo": 0.36},
    "overfit": {"avg_cagr": {"SMA200": (0.273, 0.193, 0.182, 0.178, 0.178, 0.177, 0.177, 0.174), "EMA125": (0.277, 0.198, 0.187, 0.181, 0.183, 0.181, 0.182, 0.182),
                             "SMA200 +-5%": (0.253, 0.177, 0.166, 0.163, 0.166, 0.166, 0.166, 0.163), "EMA125 +-5%": (0.265, 0.186, 0.172, 0.165, 0.167, 0.168, 0.168, 0.167),
                             "UPRO": (0.286, 0.154, 0.138, 0.132, 0.132, 0.128, 0.127, 0.126), "SPY": (0.121, 0.105, 0.106, 0.107, 0.108, 0.108, 0.110, 0.111)},
                "eras": {"1928-1962": {"SMA200": (0.252, -0.90), "EMA125": (0.239, -0.85), "SMA200 +-5%": (0.157, -0.95), "EMA125 +-5%": (0.146, -0.94), "SPY": (0.091, -0.84)},
                         "1962-1999": {"SMA200": (0.141, -0.80), "EMA125": (0.178, -0.62), "SMA200 +-5%": (0.150, -0.78), "EMA125 +-5%": (0.157, -0.82), "SPY": (0.127, -0.45)},
                         "1928-1999": {"SMA200": (0.194, -0.90), "EMA125": (0.207, -0.85), "SMA200 +-5%": (0.153, -0.95), "EMA125 +-5%": (0.152, -0.94), "SPY": (0.109, -0.84)},
                         "2000-2026": {"SMA200": (0.128, -0.57), "EMA125": (0.115, -0.77), "SMA200 +-5%": (0.151, -0.54), "EMA125 +-5%": (0.182, -0.53), "SPY": (0.083, -0.55)}},
                "switches": {"SMA200": 5.5, "EMA125": 8.9}, "gap_before_1972": 0.04, "gap_since_1972": 0.96, "n_windows": (826, 1174)},
    "grid": {"sma200_2": {"c10": 0.183, "nb": 0.178, "early": 0.187, "late": 0.167, "switches": 1.5}, "sma200": {"c10": 0.178, "switches": 5.5},
             "ema125": {"c10": 0.181, "switches": 8.9}, "ema125_5": {"c10": 0.165}, "sma200_1": 0.184, "sma200_3": 0.176, "sma175_2": 0.180, "sma250_2": 0.174,
             "best_ema_nb": 0.165, "closes3": {"c10": 0.192, "switches": 2.5}, "month_end": {"early": 0.151}, "sma200_early": 0.194,
             "bands": {"0": 0.178, "1": 0.184, "2": 0.183, "3": 0.176, "5": 0.163, "10": 0.144}, "band_switches": {"0": 5.5, "1": 2.3, "2": 1.5, "3": 1.1, "5": 0.8}},
    "step16": {"sma": (5.9, 0.138, -0.43, 1.85, 0.93, 0.87, -0.325), "sma_1": (2.9, 0.139, -0.43, 1.93, 0.76, 0.04, -0.373), "sma_2": (1.5, 0.144, -0.42, 2.09, 0.75, 0.04, -0.340),
               "sma_3": (0.9, 0.144, -0.41, 2.08, 0.75, 0.04, -0.352), "sma_5": (0.6, 0.143, -0.41, 2.00, 0.74, 0.02, -0.352), "ema_5": (0.8, 0.147, -0.41, 2.16, 0.93, 0.86, -0.336),
               "closes3": (2.7, 0.142, -0.42, 2.00, 0.75, 0.04, -0.352), "month_end": (1.2, 0.140, -0.40, 2.02, 0.91, 0.83, -0.319)},
    "final": {"bugged": {"cagr": 0.144}, "fixed": {"cagr": 0.1407, "max_drawdown": -0.418, "wealth": 2.08}, "spy": {"cagr": 0.083, "max_drawdown": -0.55},
              "ahead_share": 0.98, "growth_10k": {"FINAL": 365_000, "SPY": 85_000}},
    "step13": {"MATE_corr": 0.75, "JPFP_corr_22_weeks": 0.24},
}


def cell(cells: list, step: str, name: str, post, got, tol: float) -> None:
    ok = None if got is None else bool(abs(got - post) <= tol + 1e-9)
    cells.append({"step": step, "cell": name, "post": post, "rebuilt": None if got is None else float(got), "within": ok, "tolerance": tol})


# ---- the steps -------------------------------------------------------------------------------------

def step9(S: Setup, P: Setup, px: pd.DataFrame, cells: list) -> dict:
    """Quick checks: the 50 RSST / 25 UPRO / 25 ZROZ mix, the SCV phases, the 2000-2019 and 2010-2019 windows and the 10-year windows ending by 2019."""
    post = POST14["step9"]
    h = head(P.curve("C32"), P.cash)
    hs = head(P.curve("SPY"), P.cash)
    for k, (n, h_) in (("C32", ("C32", h)), ("SPY", ("SPY", hs))):
        cell(cells, "9", f"{n} CAGR", post[k][0], h_["cagr"], TOL["cagr"])
        cell(cells, "9", f"{n} max drawdown", post[k][1], h_["max_drawdown"], TOL["max_drawdown"])
        cell(cells, "9", f"{n} Sharpe", post[k][2], h_["sharpe_post"], TOL["sharpe"])
    scv = P3.splice(px["AVUV"].dropna(), px["VBRSIM"].dropna().pct_change())
    series = {"SCV": scv, "QQQ": px["QQQSIM"].dropna(), "SPY": px["SPYSIM"].dropna()}
    phases = {"boom": ("1994-12-30", "2000-03-24", "per_year"), "crash": ("2000-03-24", "2002-10-09", "total"), "faang": ("2012-12-31", "2021-12-31", "per_year"),
              "y2022": ("2021-12-31", "2022-12-30", "total"), "ai": ("2022-12-30", "2026-05-29", "per_year"), "all": ("1999-12-31", "2026-05-29", "per_year")}
    ph = {}
    for name, (a, b, kind) in phases.items():
        ph[name] = {}
        for k, s in series.items():
            x = s.loc[a:b]
            tot = float(x.iloc[-1] / x.iloc[0] - 1)
            ph[name][k] = tot if kind == "total" else float((1 + tot) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1)
        for k, want in zip(("SCV", "QQQ", "SPY"), post["scv"][name]):
            cell(cells, "9", f"{name} {k}", want, ph[name][k], 0.02)
    mixes = ("ZMIX", "ZAV", "NOB", "EVEN", "HALF")
    out = {"c32": h, "spy": hs, "phases": ph, "windows": {}}
    for tag, a, b in (("y2000_2019", "1999-12-31", "2019-12-31"), ("y2010_2019", "2009-12-31", "2019-12-31")):
        c = {n: cagr_of(S.curve(n).loc[a:b]) for n in mixes}
        spy = cagr_of(S.curve("SPY").loc[a:b])
        out["windows"][tag] = {"spy": spy, "mixes": c, "min": min(c.values()), "max": max(c.values())}
        cell(cells, "9", f"{tag} SPY", post[tag]["SPY"], spy, TOL["cagr"])
    no_bond = {}
    for n in ("NOB", "EVEN", "HALF", "R40G60"):
        w, sp = S.wins(n)[10], S.wins("SPY")[10]
        keep = w["end"] <= pd.Timestamp("2019-12-31")
        no_bond[n] = {"windows": int(keep.sum()), "beat_spy_share": float((w["cagr"][keep] > sp["cagr"][keep]).mean())}
    out["no_bond_10y_ending_2019"] = no_bond
    cell(cells, "9", "10-year windows ending by 2019", post["windows_ending_2019"], no_bond["NOB"]["windows"], 0)
    return out


def step11(S: Setup, P: Setup, cells: list, t0: float) -> tuple[dict, dict]:
    """A leveraged ETF in the 20%: the ten portfolios, the bootstrap odds of a worse drawdown than SPY at half the premium, the PBO."""
    rows = {n: summary_of(S, n) for n in STEP11}
    for n in STEP11:
        rows[n]["dotcom_depth"] = peak_to_trough(S.curve(n), *BARS["stress"]["dot-com"])
    rets = {n: S.curve(n, half=True).pct_change().dropna().to_numpy() for n in STEP11}
    boot = drawdown_bootstrap(rets, S.spy.pct_change().dropna().to_numpy(), META["bootstrap"]["drawdown"]["paths"], META["bootstrap"]["drawdown"]["mean_block"], SEED)
    for n in STEP11:
        rows[n]["p_worse_dd_half"] = boot[n]["p_worse"]
        rows[n]["median_mdd_half"] = boot[n]["median_max_drawdown"]
    curves = {n: S.curve(n) for n in STEP11}
    pbo = {"cash": pbo_of(curves, S.cash, 10), "spy": pbo_of({**curves, "SPY": S.curve("SPY")}, S.cash, 10, over="spy")}
    post = POST14["step11"]
    for n in ("REF", "UPRO_FIXED", "TQQQ_FIXED", "UPRO_SMA", "TQQQ_SMA"):
        pr = summary_of(P, n)
        w, c, d, d0, p = post[n]
        cell(cells, "11", f"{n} x SPY", w, pr["lens"]["wealth"], 0.05)
        cell(cells, "11", f"{n} CAGR", c, pr["headline"]["cagr"], TOL["cagr"])
        cell(cells, "11", f"{n} max drawdown", d, pr["headline"]["max_drawdown"], TOL["max_drawdown"])
        cell(cells, "11", f"{n} 2000-02 depth", d0, peak_to_trough(P.curve(n), *BARS["stress"]["dot-com"]), TOL["max_drawdown"])
        cell(cells, "11", f"{n} odds worse DD", p, rows[n]["p_worse_dd_half"], 0.05)
    cell(cells, "11", "PBO of the 10 (excess over SPY)", post["pbo"], pbo["spy"]["pbo"], 0.2)
    tick("step 11", t0)
    return {"portfolios": rows, "pbo": pbo, "bootstrap": META["bootstrap"]["drawdown"]}, boot


def step12(S: Setup, P: Setup, cells: list, t0: float) -> dict:
    """Beat SPY and fall less: the five mixes all, at half premium and from 2010; the margin curves; Covid peak to trough."""
    rows = {}
    for n in STEP12:
        rows[n] = {"headline": head(S.curve(n), S.cash), "all": S.bfl(n)["share"], "half": S.bfl(n, half=True)["share"], "since_2010": S.bfl(n, start=FROM_2010)["share"],
                   "n_windows": S.bfl(n)["n"], "margin_2pp_2010": S.bfl(n, margin=0.02, start=FROM_2010)["share"],
                   "margin_5pp_before_2010": S.bfl(n, margin=0.05, before=FROM_2010)["share"], "before_2010": S.bfl(n, before=FROM_2010)["share"]}
    curve_names = ("UPRO_SMA", "UPRO_sma_2", "SSO21", "SPMO20", "NOB", "UPRO10_ZROZ10", "SSO20")
    margins = {n: {f"{m:g}": S.bfl(n, margin=m, start=FROM_2010)["share"] for m in BARS["margins"]} for n in curve_names}
    covid = {n: peak_to_trough(S.curve(n), *BARS["stress"]["COVID"]) for n in (*curve_names, "SPY")}
    covid_post = {n: peak_to_trough(P.curve(n), *BARS["stress"]["COVID"]) for n in curve_names + ("SPY",)}
    post = POST14["step12"]
    for n in STEP12:
        pr = {"headline": head(P.curve(n), P.cash), "all": P.bfl(n)["share"], "half": P.bfl(n, half=True)["share"], "since_2010": P.bfl(n, start=FROM_2010)["share"]}
        c, d, a, hf, s10 = post[n]
        cell(cells, "12", f"{n} CAGR", c, pr["headline"]["cagr"], TOL["cagr"])
        cell(cells, "12", f"{n} max drawdown", d, pr["headline"]["max_drawdown"], TOL["max_drawdown"])
        cell(cells, "12", f"{n} beat and fell less, all", a, pr["all"], TOL["share"])
        cell(cells, "12", f"{n} beat and fell less, half premium", hf, pr["half"], TOL["share"])
        cell(cells, "12", f"{n} beat and fell less, 2010+", s10, pr["since_2010"], TOL["share"])
    for n, want in POST14["covid"].items():
        cell(cells, "12", f"Covid {n}", want, covid_post[n], 0.01)
    tick("step 12", t0)
    return {"portfolios": rows, "margins": margins, "covid": covid, "covid_parity": covid_post}


def step13(px: pd.DataFrame, cells: list) -> dict:
    """The other stacked trend funds: the weekly correlation of each trend leg with RSST's, on the common sessions."""
    spy, cash, rsst = px["SPYSIM"].dropna().pct_change(), px["CASHX"].dropna().pct_change(), px["RSST"].dropna().pct_change()
    leg_r = C.trend_leg(rsst, spy.reindex(rsst.index), cash.reindex(rsst.index))
    out = {}
    for f in META["bars"]["trend_legs"]["funds"]:
        r = px[f].dropna().pct_change()
        leg = C.trend_leg(r, spy.reindex(r.index), cash.reindex(r.index))
        common = pd.concat([leg, leg_r], axis=1, keys=["a", "b"], sort=True).dropna()
        w = (1 + common).resample("W-FRI").prod() - 1
        out[f] = {"first": str(r.dropna().index[0].date()), "last": str(r.dropna().index[-1].date()), "sessions": int(len(common)), "weeks": int(len(w)),
                  "corr_weekly": float(w["a"].corr(w["b"])) if len(w) > 2 else None}
        if f == "JPFP":
            w22 = w.iloc[:22]
            out[f]["corr_first_22_weeks"] = float(w22["a"].corr(w22["b"]))
    cell(cells, "13", "MATE trend-leg correlation with RSST", POST14["step13"]["MATE_corr"], out["MATE"]["corr_weekly"], 0.1)
    cell(cells, "13", "JPFP trend-leg correlation, first 22 weeks", POST14["step13"]["JPFP_corr_22_weeks"], out["JPFP"]["corr_first_22_weeks"], 0.1)
    return out


def step14(S: Setup, P: Setup, cells: list, t0: float) -> dict:
    """Taxes and six mixes: before and after the 15% tax, drawdown, wealth over SPY (full and half premium), the worst shortfall, ahead share, beat-and-fell-less."""
    rows = {}
    for n in STEP14:
        pre, net = S.curve(n), S.curve(n, tax=TAX)
        netl = lens(net, S.spy)
        rows[n] = {"cagr_pre": R5.headline(pre, S.cash)["cagr"], "headline_net": head(net, S.cash), "lens_net": netl, "lens_half_net": lens(S.curve(n, half=True, tax=TAX), S.spy),
                   "bfl_all": S.bfl(n, tax=TAX)["share"], "bfl_2010": S.bfl(n, tax=TAX, start=FROM_2010)["share"], "trades": None}
        rows[n]["tax_cost"] = rows[n]["cagr_pre"] - rows[n]["headline_net"]["cagr"]
    nets = {n: S.curve(n, tax=TAX) for n in STEP14}
    pbo = {"cash": pbo_of(nets, S.cash, 10), "spy": pbo_of({**nets, "SPY": S.curve("SPY")}, S.cash, 10, over="spy")}
    fixed = [n for n in STEP14 if n != "UPRO_SMA"]
    med = float(np.median([rows[n]["tax_cost"] for n in fixed]))
    post = POST14["step14"]
    for n in STEP14:
        pre, net = P.curve(n), P.curve(n, tax=TAX)
        hn = head(net, P.cash)
        ln, lh = lens(net, P.spy), lens(P.curve(n, half=True, tax=TAX), P.spy)
        cp, cn, d, w, wh, sh, ah, ba, b10 = post[n]
        cell(cells, "14", f"{n} CAGR before tax", cp, R5.headline(pre, P.cash)["cagr"], TOL["cagr"])
        cell(cells, "14", f"{n} CAGR after tax", cn, hn["cagr"], TOL["cagr"])
        cell(cells, "14", f"{n} max drawdown after tax", d, hn["max_drawdown"], TOL["max_drawdown"])
        cell(cells, "14", f"{n} x SPY", w, ln["wealth"], 0.05)
        cell(cells, "14", f"{n} x SPY, half premium", wh, lh["wealth"], 0.05)
        cell(cells, "14", f"{n} worst shortfall", sh, ln["worst"], 0.05)
        cell(cells, "14", f"{n} ends ahead of SPY", ah, ln["share"], TOL["share"])
        cell(cells, "14", f"{n} beat and fell less, all", ba, P.bfl(n, tax=TAX)["share"], TOL["share"])
        cell(cells, "14", f"{n} beat and fell less, 2010+", b10, P.bfl(n, tax=TAX, start=FROM_2010)["share"], TOL["share"])
    cell(cells, "14", "PBO of the six (excess over SPY)", post["pbo"], pbo["spy"]["pbo"], 0.2)
    tick("step 14", t0)
    return {"portfolios": rows, "pbo": pbo, "median_fixed_tax_cost": med, "rotation_minus_median": rows["UPRO_SMA"]["tax_cost"] - med,
            "spy": {"headline": head(S.curve("SPY"), S.cash)}}


def pname(sig: str) -> str:
    return "UPRO_SMA" if sig == "sma" else f"UPRO_{sig}"


def step15(S: Setup, P: Setup, f_long: pd.DataFrame, f_parity: pd.DataFrame, cells: list, t0: float) -> tuple[dict, dict]:
    """SMA against EMA with and without the band: the portfolio after tax (T-bills and risk-off into the rest), the bootstrap and PBO of the pre-registered
    test, and the overfitting test on the slice alone."""
    port = {}
    for sig in STEP15:
        n = pname(sig)
        net = S.curve(n, tax=TAX)
        port[sig] = {"headline": head(net, S.cash), "switches_per_year": C.switches_per_year(S.state("SPY", sig)), "bfl_all": S.bfl(n, tax=TAX)["share"],
                     "bfl_half": S.bfl(n, tax=TAX, half=True)["share"], "bfl_2010": S.bfl(n, tax=TAX, start=FROM_2010)["share"],
                     "prorata": {"headline": head(S.curve(f"UPRO_{sig}_PR", tax=TAX), S.cash)}}
        port[sig]["prorata"]["mdd_deeper"] = port[sig]["headline"]["max_drawdown"] - port[sig]["prorata"]["headline"]["max_drawdown"]
        port[sig]["prorata"]["cagr_gap"] = port[sig]["prorata"]["headline"]["cagr"] - port[sig]["headline"]["cagr"]
    nets = {s: S.curve(pname(s), tax=TAX) for s in STEP15}
    boot = cagr_bootstrap(nets["ema_5"], nets["sma"], META["bootstrap"]["cagr"]["paths"], META["bootstrap"]["cagr"]["mean_block_months"], SEED)
    pbo = pbo_of(nets, S.cash, 10)
    post = POST14["step15"]
    for sig in STEP15:
        pp = {"headline": head(P.curve(pname(sig), tax=TAX), P.cash), "sw": C.switches_per_year(P.state("SPY", sig)), "a": P.bfl(pname(sig), tax=TAX)["share"],
              "h": P.bfl(pname(sig), tax=TAX, half=True)["share"], "s": P.bfl(pname(sig), tax=TAX, start=FROM_2010)["share"]}
        c, d, sw, a, h, s10 = post[sig]
        cell(cells, "15", f"{sig} CAGR after tax", c, pp["headline"]["cagr"], TOL["cagr"])
        cell(cells, "15", f"{sig} max drawdown", d, pp["headline"]["max_drawdown"], TOL["max_drawdown"])
        cell(cells, "15", f"{sig} switches a year", sw, pp["sw"], TOL["switches_per_year"])
        cell(cells, "15", f"{sig} beat and fell less, all", a, pp["a"], TOL["share"])
        cell(cells, "15", f"{sig} beat and fell less, half premium", h, pp["h"], TOL["share"])
        cell(cells, "15", f"{sig} beat and fell less, 2010+", s10, pp["s"], TOL["share"])
    for sig, want in post["prorata_mdd"].items():
        cell(cells, "15", f"{sig} risk off into the portfolio, max drawdown", want, head(P.curve(f"UPRO_{sig}_PR", tax=TAX), P.cash)["max_drawdown"], TOL["max_drawdown"])
    cell(cells, "15", "bootstrap odds EMA125 +-5% CAGR above SMA200", post["bootstrap_p"], boot["p_above"], 0.1)
    cell(cells, "15", "PBO of the four signals", post["pbo"], pbo["pbo"], 0.2)
    over, gap10 = overfit_block(f_long, None)
    over_p, _ = overfit_block(f_parity, PARITY_END)
    po = POST14["overfit"]
    for k, vals in po["avg_cagr"].items():
        for h, want in zip(HORIZONS_LONG, vals):
            cell(cells, "15", f"slice {k} average CAGR, {h}y", want, over_p["avg_cagr"][k][h], 0.01)
    for era, d in po["eras"].items():
        for k, (c, m) in d.items():
            cell(cells, "15", f"slice {k} {era} CAGR", c, over_p["eras"][era][k]["cagr"], 0.01)
            cell(cells, "15", f"slice {k} {era} max drawdown", m, over_p["eras"][era][k]["max_drawdown"], 0.03)
    for k, want in po["switches"].items():
        cell(cells, "15", f"slice {k} switches a year", want, over_p["switches_per_year"][k], TOL["switches_per_year"])
    cell(cells, "15", "band wins 10y windows starting before 1972", po["gap_before_1972"], over_p["gap10"]["share_positive_before_1972"], 0.05)
    cell(cells, "15", "band wins 10y windows starting 1972+", po["gap_since_1972"], over_p["gap10"]["share_positive_since_1972"], 0.05)
    tick("step 15", t0)
    return {"portfolio": port, "bootstrap": boot, "pbo": pbo, "overfit": over, "overfit_parity": over_p}, {"gap10": gap10}


def step16(S: Setup, P: Setup, f_long: pd.DataFrame, f_parity: pd.DataFrame, cells: list, t0: float) -> tuple[dict, dict]:
    """Picking the signal without overfitting it: the grid of 128, the neighbourhood, the band curve, the filters, and the eight signals in the portfolio."""
    grid, rets, table = grid_block(f_long, None)
    grid_p, _, _ = grid_block(f_parity, PARITY_END)
    port = {}
    for sig in STEP16:
        n = pname(sig)
        net = S.curve(n, tax=TAX)
        port[sig] = {"headline": head(net, S.cash), "lens": lens(net, S.spy), "switches_per_year": C.switches_per_year(S.state("SPY", sig)), "bfl_all": S.bfl(n, tax=TAX)["share"],
                     "bfl_2010": S.bfl(n, tax=TAX, start=FROM_2010)["share"], "covid": peak_to_trough(net, *BARS["stress"]["COVID"])}
    post = POST14["step16"]
    for sig in STEP16:
        n = pname(sig)
        net = P.curve(n, tax=TAX)
        hd, ln = head(net, P.cash), lens(net, P.spy)
        sw, c, d, w, a, s10, cv = post[sig]
        cell(cells, "16", f"{sig} switches a year", sw, C.switches_per_year(P.state("SPY", sig)), TOL["switches_per_year"])
        cell(cells, "16", f"{sig} CAGR after tax", c, hd["cagr"], TOL["cagr"])
        cell(cells, "16", f"{sig} max drawdown", d, hd["max_drawdown"], TOL["max_drawdown"])
        cell(cells, "16", f"{sig} x SPY", w, ln["wealth"], 0.05)
        cell(cells, "16", f"{sig} beat and fell less, all", a, P.bfl(n, tax=TAX)["share"], TOL["share"])
        cell(cells, "16", f"{sig} beat and fell less, 2010+", s10, P.bfl(n, tax=TAX, start=FROM_2010)["share"], TOL["share"])
        cell(cells, "16", f"{sig} Covid peak to trough", cv, peak_to_trough(net, *BARS["stress"]["COVID"]), 0.01)
    pg = POST14["grid"]
    cell(cells, "16", "SMA200 +-2% average 10y CAGR", pg["sma200_2"]["c10"], grid_p["sma200_2"]["c10"], 0.01)
    cell(cells, "16", "SMA200 +-2% neighbourhood score", pg["sma200_2"]["nb"], grid_p["sma200_2"]["nb"], 0.01)
    cell(cells, "16", "SMA200 +-2% CAGR 1928-1999", pg["sma200_2"]["early"], grid_p["sma200_2"]["early"], 0.01)
    cell(cells, "16", "SMA200 +-2% CAGR 2000-2026", pg["sma200_2"]["late"], grid_p["sma200_2"]["late"], 0.01)
    cell(cells, "16", "SMA200 +-2% switches a year", pg["sma200_2"]["switches"], grid_p["sma200_2"]["switches"], TOL["switches_per_year"])
    cell(cells, "16", "SMA200 average 10y CAGR", pg["sma200"]["c10"], grid_p["sma200"]["c10"], 0.01)
    cell(cells, "16", "SMA200 switches a year", pg["sma200"]["switches"], grid_p["sma200"]["switches"], TOL["switches_per_year"])
    cell(cells, "16", "EMA125 average 10y CAGR", pg["ema125"]["c10"], grid_p["ema125"]["c10"], 0.01)
    cell(cells, "16", "EMA125 switches a year", pg["ema125"]["switches"], grid_p["ema125"]["switches"], TOL["switches_per_year"])
    cell(cells, "16", "EMA125 +-5% average 10y CAGR", pg["ema125_5"]["c10"], grid_p["ema125_5"]["c10"], 0.01)
    for k in ("sma200_1", "sma200_3", "sma175_2", "sma250_2"):
        cell(cells, "16", f"{k} average 10y CAGR", pg[k], grid_p["neighbours"][k], 0.01)
    cell(cells, "16", "best EMA neighbourhood", pg["best_ema_nb"], grid_p["best_ema_nb"], 0.01)
    cell(cells, "16", "3 closes in a row average 10y CAGR", pg["closes3"]["c10"], grid_p["filters"]["closes3"]["c10"], 0.01)
    cell(cells, "16", "3 closes in a row switches a year", pg["closes3"]["switches"], grid_p["filters"]["closes3"]["switches"], TOL["switches_per_year"])
    cell(cells, "16", "month-end check CAGR 1928-1999", pg["month_end"]["early"], grid_p["filters"]["month_end"]["early"], 0.01)
    cell(cells, "16", "SMA200 CAGR 1928-1999", pg["sma200_early"], grid_p["sma200"]["early"], 0.01)
    for b, want in pg["bands"].items():
        cell(cells, "16", f"SMA200 band {b}% average 10y CAGR", want, grid_p["bands_sma200"][f"{float(b) / 100:g}"]["c10"], 0.01)
    for b, want in pg["band_switches"].items():
        cell(cells, "16", f"SMA200 band {b}% switches a year", want, grid_p["bands_sma200"][f"{float(b) / 100:g}"]["switches"], TOL["switches_per_year"])
    tick("step 16", t0)
    return {"grid": grid, "grid_parity": grid_p, "portfolio": port}, {"rets": rets, "table": table}


# ---- the rule of the slice -------------------------------------------------------------------------

def sleeve_block(f: pd.DataFrame) -> dict:
    """The slice alone with the exit into IEF and into T-bills from 1962-01-02 (IEFSIM's first session), the long T-bills slice, and the 1885 start."""
    out = {}
    for tag, off in (("ief", "IEF"), ("tbills", "CASH")):
        a = alone(f, "sma_2", off=off, start="1962-01-02")
        lv = a["level"]
        out[tag] = {"window": [str(lv.index[0].date()), str(lv.index[-1].date())], **era_stats(lv, "1962-01-02", None), "switches_per_year": C.switches_per_year(a["pos"]),
                    "share_on_upro": float((a["pos"] == 1).mean()), "eras": {"1962-1999": era_stats(lv, "1962-01-02", "1999-12-31"), "2000-2026": era_stats(lv, "1999-12-31", None)},
                    "end_multiple": float(lv.iloc[-1])}
    a = alone(f, "sma_2")
    out["tbills_1928"] = {"window": [str(a["level"].index[0].date()), str(a["level"].index[-1].date())], **era_stats(a["level"], SLEEVE_START, None)}
    a = alone(f, "sma_2", start=str(f.index[0].date()))
    out["tbills_1885"] = {"window": [str(a["level"].index[0].date()), str(a["level"].index[-1].date())], **era_stats(a["level"], str(f.index[0].date()), None),
                          "switches_per_year": C.switches_per_year(a["pos"])}
    out["lag"] = {}
    for tag, lag in (("t_plus_0_same_close", 1), ("t_plus_1_base", 2), ("t_plus_2_one_later", 3)):
        lv = alone(f, "sma_2", off="IEF", lag=lag, start="1962-01-02")["level"]
        out["lag"][tag] = era_stats(lv, "1962-01-02", None)
    out["cost"] = {}
    for m in (0, 1, *META["costs"]["stress"]):
        lv = alone(f, "sma_2", off="IEF", cost=COST * m, start="1962-01-02")["level"]
        out["cost"][f"{m}x"] = era_stats(lv, "1962-01-02", None)
    return out


def final_rule(S: Setup, P: Setup, Pf: Setup, cells: list, t0: float) -> dict:
    """The portfolio with the registered rule and its T-bills exit: before and after tax, the lens, the switches, the signal bug line, the parity cells."""
    out = {}
    for tag, n in (("FINAL", "FINAL"), ("FINAL_TBILL", "UPRO_sma_2")):
        net = S.curve(n, tax=TAX)
        st = S.state("SPY", "sma_2")
        out[tag] = {"pre": head(S.curve(n), S.cash), "net": head(net, S.cash), "lens_net": lens(net, S.spy), "lens_pre": lens(S.curve(n), S.spy),
                    "bfl_all": S.bfl(n, tax=TAX)["share"], "bfl_2010": S.bfl(n, tax=TAX, start=FROM_2010)["share"], "covid": peak_to_trough(net, *BARS["stress"]["COVID"]),
                    "stress": stress(net), "switches_per_year": C.switches_per_year(st), "switches": int((st != st.shift(1)).iloc[1:].sum()),
                    "share_days_on_upro": float(C.position(st, 2).mean()), "end_value_10k": float(net.iloc[-1]), "liquidation": None}
    out["SPY"] = {"headline": head(S.curve("SPY"), S.cash), "end_value_10k": float(S.curve("SPY").iloc[-1])}
    pg = POST14["final"]
    bug = P.curve("UPRO_sma_2", tax=TAX)
    fix = Pf.curve("UPRO_sma_2", tax=TAX)
    hf = head(fix, Pf.cash)
    out["signal_bug"] = {"parity_window": [str(P.idx[0].date()), str(P.idx[-1].date())], "bugged": head(bug, P.cash), "fixed": hf, "fixed_wealth": lens(fix, Pf.spy)["wealth"],
                         "bugged_wealth": lens(bug, P.spy)["wealth"], "cagr_gap": hf["cagr"] - head(bug, P.cash)["cagr"],
                         "state_bugged_first_on": str(P.state("SPY", "sma_2").pipe(lambda s: s[s == 1].index[0]).date()),
                         "state_fixed_first_on": str(Pf.state("SPY", "sma_2").pipe(lambda s: s[s == 1].index[0]).date())}
    cell(cells, "final", "SMA200 +-2% -> T-bills CAGR after tax, with the bug", pg["bugged"]["cagr"], head(bug, P.cash)["cagr"], TOL["cagr"])
    cell(cells, "final", "corrected CAGR after tax", pg["fixed"]["cagr"], hf["cagr"], TOL["cagr"])
    cell(cells, "final", "corrected max drawdown", pg["fixed"]["max_drawdown"], hf["max_drawdown"], TOL["max_drawdown"])
    cell(cells, "final", "corrected x SPY", pg["fixed"]["wealth"], out["signal_bug"]["fixed_wealth"], 0.05)
    cell(cells, "final", "SPY CAGR", pg["spy"]["cagr"], head(P.curve("SPY"), P.cash)["cagr"], TOL["cagr"])
    cell(cells, "final", "SPY max drawdown", pg["spy"]["max_drawdown"], head(P.curve("SPY"), P.cash)["max_drawdown"], TOL["max_drawdown"])
    cell(cells, "final", "ends ahead of SPY (share of windows), with the bug", pg["ahead_share"], lens(bug, P.spy)["share"], TOL["share"])
    cell(cells, "final", "growth of $10,000, the pick", pg["growth_10k"]["FINAL"], float(bug.iloc[-1]), 0.1 * pg["growth_10k"]["FINAL"])
    cell(cells, "final", "growth of $10,000, SPY", pg["growth_10k"]["SPY"], float(P.curve("SPY").iloc[-1]), 0.1 * pg["growth_10k"]["SPY"])
    tick("final rule", t0)
    return out


def robustness(S: Setup) -> dict:
    """The final portfolio under other costs, executions, rebalancing, premium and entry dates; sub-periods against SPY."""
    def both(**kw):
        return {"pre": head(S.curve("FINAL", **{k: v for k, v in kw.items() if k != "tax"}), S.cash), "net": head(S.curve("FINAL", tax=TAX, **{k: v for k, v in kw.items() if k != "tax"}), S.cash)}

    out = {"base": both(), "no_cost": both(cost=0.0), **{f"cost_{m}x": both(cost=COST * m) for m in META["costs"]["stress"]},
           "same_close": both(lag=0), "one_session_later": both(lag=2), "daily_rebalance": both(freq="D"), "yearly_rebalance": both(freq="Y"), "d_plus_1_rebalance": both(d1=True),
           "half_premium": {"pre": head(S.curve("FINAL", half=True), S.cash), "net": head(S.curve("FINAL", half=True, tax=TAX), S.cash)}}
    out["exit_tbills"] = {"pre": head(S.curve("UPRO_sma_2"), S.cash), "net": head(S.curve("UPRO_sma_2", tax=TAX), S.cash)}
    out["entries"] = {}
    for start in ("2003-01-02", "2010-01-04", "2015-01-02"):
        s = S.sliced(start)
        out["entries"][start] = {"final": head(s.curve("FINAL", tax=TAX), s.cash), "spy": head(s.curve("SPY"), s.cash)}
    out["sub_periods"] = {}
    for name, (a, b) in BARS["sub_periods"].items():
        cut = slice(str(a), None if b is None else str(b))
        e, bm = S.curve("FINAL", tax=TAX).loc[cut], S.curve("SPY").loc[cut]
        he, hb = R5.headline(e, S.cash), R5.headline(bm, S.cash)
        out["sub_periods"][name] = {**he, "cagr_gap": he["cagr"] - hb["cagr"], "drawdown_gap": he["max_drawdown"] - hb["max_drawdown"], "spy": hb}
    return out


def gates_block(S: Setup, f: pd.DataFrame, grid_rets: np.ndarray, names: tuple, t0: float) -> dict:
    """The gates of oq_tools.validation on the final portfolio (before tax, 5 bps), on the slice alone UPRO <-> T-bills from 1928 (PBO over the 128 cells)
    and UPRO <-> IEF from 1962."""
    cfg = {k: v for k, v in META["validation"].items() if k in ("pbo", "dsr", "walk_forward", "bootstrap", "cost_stress", "oos_block", "forward_stress")}
    mat = np.column_stack([S.curve(n).pct_change().fillna(0.0).to_numpy() for n in names])

    def run_one(eq, rerun, pbo_returns, c):
        g = run_gates(eq, config=c, seed=SEED, rerun=rerun, pbo_returns=pbo_returns)
        return {"passes": g["passes"], "overall_pass": all(g["passes"].get(x, False) for x in REQUIRED), "detail": g["gates"]}

    out = {"portfolio": run_one(S.curve("FINAL"), lambda m: S.curve("FINAL", cost=COST * m), mat, cfg), "portfolio_pbo_configs": list(names)}
    out["sleeve_tbills_1928"] = run_one(alone(f, "sma_2")["level"], lambda m: alone(f, "sma_2", cost=COST * m)["level"], grid_rets, cfg)
    cfg_nopbo = {k: v for k, v in cfg.items() if k != "pbo"}
    out["sleeve_ief_1962"] = run_one(alone(f, "sma_2", off="IEF", start="1962-01-02")["level"], lambda m: alone(f, "sma_2", off="IEF", cost=COST * m, start="1962-01-02")["level"], None, cfg_nopbo)
    tick("gates", t0)
    return out


def relative_block(S: Setup) -> dict:
    out = {}
    spy = S.curve("SPY")
    for n in ("FINAL", "UPRO_sma_2", "REF", "UPRO_FIXED"):
        eq = S.curve(n, tax=TAX)
        out[n] = {"relative": relative_summary(relative_equity(eq, spy), warmup=BARS["warmup"]),
                  "telltale": {str(h): telltale(windows(eq, spy, h, warmup=BARS["warmup"]), h) for h in (5, 10)}}
    return out


# ---- the hypotheses --------------------------------------------------------------------------------

def hypotheses(s: dict) -> dict:
    """The eight registered bars, each with what was measured and whether it passed (read from the summary only)."""
    b = BARS
    out = {}
    p11 = s["step11"]["portfolios"]
    gain = p11["UPRO_SMA"]["headline"]["max_drawdown"] - p11["UPRO_FIXED"]["headline"]["max_drawdown"]
    ref_gap = p11["REF"]["headline"]["max_drawdown"] - p11["UPRO_SMA"]["headline"]["max_drawdown"]
    pbo = s["step11"]["pbo"]["cash"]["pbo"]
    out["H1"] = {"depth_gain": gain, "deeper_than_reference_by": ref_gap, "pbo": pbo, "pass": bool(gain >= b["h1"]["depth_gain_min"] and ref_gap <= b["h1"]["reference_max_deeper"] and pbo >= b["h1"]["pbo_min"])}
    m2 = {n: s["step12"]["portfolios"][n]["margin_2pp_2010"] for n in b["h2"]["mixes"]}
    out["H2"] = {"share_by_mix": m2, "pass": bool(all(v < b["h2"]["share_max"] for v in m2.values()))}
    t14 = s["step14"]["portfolios"]
    costs = {n: t14[n]["tax_cost"] for n in b["h3"]["mixes"]}
    out["H3"] = {"tax_cost": costs, "rotation_minus_median_fixed": s["step14"]["rotation_minus_median"],
                 "pass": bool(all(b["h3"]["cost_min"] <= v <= b["h3"]["cost_max"] for v in costs.values()) and s["step14"]["rotation_minus_median"] <= b["h3"]["rotation_vs_median_fixed_max"])}
    e = s["step15"]["overfit"]["eras"]["1928-1999"]
    out["H4"] = {"ema_5": e["EMA125 +-5%"]["cagr"], "sma": e["SMA200"]["cagr"], "pass": bool(e["EMA125 +-5%"]["cagr"] < e["SMA200"]["cagr"])}
    deeper = {sig: s["step15"]["portfolio"][sig]["prorata"]["mdd_deeper"] for sig in b["h5"]["signals"]}
    out["H5"] = {"deeper": deeper, "pass": bool(all(v >= b["h5"]["deeper_min"] for v in deeper.values()))}
    g = s["step16"]["grid"]
    best, s2, s0 = g["best_neighbourhood"], g["sma200_2"], g["sma200"]
    c10_gap, ratio = s2["c10"] - s0["c10"], s2["switches"] / s0["switches"]
    ok_best = best["kind"] == "sma" and b["h6"]["best_neighbourhood"]["lookback"][0] <= best["n"] <= b["h6"]["best_neighbourhood"]["lookback"][1] and best["band"] <= b["h6"]["best_neighbourhood"]["band_max"] + 1e-9
    out["H6"] = {"best": {"kind": best["kind"], "n": best["n"], "band": best["band"], "nb": best["nb"]}, "c10_gap": c10_gap, "switch_ratio": ratio,
                 "pass": bool(ok_best and abs(c10_gap) <= b["h6"]["sma200_2_vs_plain"]["cagr10_gap_max"] and ratio <= b["h6"]["sma200_2_vs_plain"]["switches_ratio_max"])}
    fr, sl = s["final_rule"], s["sleeve"]
    cg = fr["FINAL"]["net"]["cagr"] - fr["FINAL_TBILL"]["net"]["cagr"]
    dg = fr["FINAL"]["net"]["max_drawdown"] - fr["FINAL_TBILL"]["net"]["max_drawdown"]
    sg = sl["ief"]["cagr"] - sl["tbills"]["cagr"]
    out["H7"] = {"portfolio_cagr_gap": cg, "portfolio_drawdown_gap": dg, "slice_cagr_gap_1962": sg,
                 "pass": bool(cg >= b["h7"]["portfolio"]["cagr_min_gap"] and dg >= -b["h7"]["portfolio"]["drawdown_worse_max"] and sg >= b["h7"]["sleeve_alone"]["cagr_min_gap"])}
    spy = fr["SPY"]["headline"]
    f = fr["FINAL"]["net"]
    out["H8"] = {"cagr": f["cagr"], "spy_cagr": spy["cagr"], "max_drawdown": f["max_drawdown"], "spy_max_drawdown": spy["max_drawdown"], "wealth": fr["FINAL"]["lens_net"]["wealth"],
                 "pass": bool(f["cagr"] > spy["cagr"] and f["max_drawdown"] > spy["max_drawdown"] and fr["FINAL"]["lens_net"]["wealth"] >= b["h8"]["wealth_min"])}
    return out


def verdicts(s: dict) -> dict:
    return {k: v["pass"] for k, v in hypotheses(s).items()}


# ---- run -------------------------------------------------------------------------------------------

def build(px: pd.DataFrame, mom: pd.Series) -> tuple[Setup, Setup, Setup, dict]:
    rules = {**C7.er_rules(px), **C.extra_er_rules(px)}
    er_pre = {f: r["deducted"] for f, r in rules.items()}
    spmo_fit = C7.fit_spmo(px["SPYSIM"].dropna(), px["SPMO"].dropna(), mom, "2015-10-13", "2026-09-30")
    funds = C.build_funds(px, mom, er_pre, spmo_fit)
    if funds.index[0] != pd.Timestamp(str(META["datasets"]["start"])):
        raise ValueError(f"the funds start on {funds.index[0].date()}, not on the registered base day {META['datasets']['start']}")
    cpi = store.read("indicator", "CPIAUCSL").loc["1999-12-01":]
    cpi_cagr = float((cpi.iloc[-1] / cpi.iloc[0]) ** (365.25 / (cpi.index[-1] - cpi.index[0]).days) - 1)

    def halved(f: pd.DataFrame) -> pd.DataFrame:
        aux = px[["GLDSIM", "TLTSIM", "CASHX"]].reindex(f.index)
        return C7.haircut(f, aux / aux.iloc[0], 0.5, cpi_cagr)[0]

    fp = funds.loc[:PARITY_END]
    fp = fp / fp.iloc[0]
    S = Setup("base", funds, halved(funds), px, bug=False)
    hp = halved(fp)
    P, Pf = Setup("parity", fp, hp, px, bug=True), Setup("parity_fixed", fp, hp, px, bug=False)
    info = {"er_rules": rules, "er_pre": er_pre, "spmo_fit": spmo_fit, "cpi_cagr": cpi_cagr, "window": [str(funds.index[0].date()), str(funds.index[-1].date())],
            "sessions": int(len(funds)), "parity_window": [str(fp.index[0].date()), str(fp.index[-1].date())], "parity_sessions": int(len(fp))}
    return S, P, Pf, info


NAMED = tuple(dict.fromkeys([*STEP11, *STEP12, *STEP14, *(pname(s) for s in STEP15), *(pname(s) for s in STEP16), *(f"UPRO_{s}_PR" for s in STEP15), "FINAL"]))


def run() -> tuple[dict, dict]:
    t0 = time.time()
    px = prices()
    mom = store.read("factor", "MOM") / 100
    S, P, Pf, info = build(px, mom)
    f_long = C.long_frame(px, upro_er=True)
    f_par = C.long_frame(px, upro_er=False)
    t0 = tick("funds ready", t0)
    cells: list = []
    s9 = step9(S, P, px, cells)
    s11, boot11 = step11(S, P, cells, t0)
    s12 = step12(S, P, cells, t0)
    s13 = step13(px, cells)
    s14 = step14(S, P, cells, t0)
    s15, x15 = step15(S, P, f_long, f_par, cells, t0)
    s16, x16 = step16(S, P, f_long, f_par, cells, t0)
    fr = final_rule(S, P, Pf, cells, t0)
    sl = sleeve_block(f_long)
    rob = robustness(S)
    t0 = tick("robustness", t0)
    gates = gates_block(S, f_long, x16["rets"], NAMED, t0)
    rel = relative_block(S)
    outside = [c for c in cells if c["within"] is False]
    summary = {"window": info["window"], "data": {k: v for k, v in info.items() if k != "window"},
               "sleeve_rule": META["sleeve_rule"], "trials": {"groups": C.TRIALS, "total": C.n_trials(), "registered": META["n_trials"]},
               "parity": {"n": len(cells), "within": sum(c["within"] is True for c in cells), "outside": len(outside), "cells": cells},
               "step9": s9, "step11": s11, "step12": s12, "step13": s13, "step14": s14, "step15": s15, "step16": s16, "final_rule": fr, "sleeve": sl,
               "relative": rel, "robustness": rob, "gates": gates}
    summary["hypotheses"] = hypotheses(summary)
    summary["verdicts"] = {k: v["pass"] for k, v in summary["hypotheses"].items()}
    extra = {"S": S, "P": P, "x15": x15, "x16": x16, "f_long": f_long, "boot11": boot11}
    tick("done", t0)
    return summary, extra


# ---- tables ----------------------------------------------------------------------------------------

def pc(x, d: int = 1) -> str:
    return "—" if x is None else f"{x * 100:.{d}f}%"


def tb(rows: list, cols: list) -> str:
    return markdown_table(rows, cols)


def t_parity(s: dict) -> str:
    by = {}
    for c in s["parity"]["cells"]:
        b = by.setdefault(c["step"], [0, 0])
        b[0] += c["within"] is True
        b[1] += 1
    rows = [{"step": k, "cells": v[1], "within the tolerance": v[0], "outside": v[1] - v[0]} for k, v in by.items()]
    rows.append({"step": "all", "cells": s["parity"]["n"], "within the tolerance": s["parity"]["within"], "outside": s["parity"]["outside"]})
    return tb(rows, ["step", "cells", "within the tolerance", "outside"])


def t_parity_outside(s: dict) -> str:
    rows = [{"step": c["step"], "cell": c["cell"], "post": f"{c['post']:.4g}", "rebuilt": f"{c['rebuilt']:.4g}", "tolerance": f"{c['tolerance']:.3g}"}
            for c in s["parity"]["cells"] if c["within"] is False]
    return tb(rows, ["step", "cell", "post", "rebuilt", "tolerance"])


def t_step11(s: dict) -> str:
    rows = [{"portfolio (RSST 40 / GDE 40 / 20% of ...)": LABEL[n], "x SPY": f"{p['lens']['wealth']:.2f}", "CAGR": pc(p["headline"]["cagr"]), "Max DD": pc(p["headline"]["max_drawdown"], 0),
             "2000-02 depth": pc(p["dotcom_depth"], 0), "odds of a worse DD than SPY": pc(p["p_worse_dd_half"], 0), "Sharpe": f"{p['headline']['sharpe']:.2f}"}
            for n, p in s["step11"]["portfolios"].items()]
    return tb(rows, list(rows[0]))


def t_step12(s: dict) -> str:
    st = s["step12"]["portfolios"]
    rows = [{"mix": lab(n), "CAGR / max DD": f"{pc(p['headline']['cagr'])} / {pc(p['headline']['max_drawdown'], 0)}", "beat and fell less: all": pc(p["all"], 0), "half premium": pc(p["half"], 0),
             "2010+": pc(p["since_2010"], 0), "2010+, 2 pp margin": pc(p["margin_2pp_2010"], 0), "before 2010, 5 pp margin": pc(p["margin_5pp_before_2010"], 0)} for n, p in st.items()]
    return tb(rows, list(rows[0]))


def t_margins(s: dict) -> str:
    ms = list(next(iter(s["step12"]["margins"].values())))
    rows = [{"mix": lab(n), **{f"{float(m) * 100:g} pp": pc(v[m], 0) for m in ms}} for n, v in s["step12"]["margins"].items()]
    return tb(rows, list(rows[0]))


def t_covid(s: dict) -> str:
    rows = [{"portfolio": lab(n), "Covid peak to trough": pc(v)} for n, v in sorted(s["step12"]["covid"].items(), key=lambda kv: -kv[1])]
    return tb(rows, ["portfolio", "Covid peak to trough"])


def t_step14(s: dict) -> str:
    rows = [{"mix": lab(n), "CAGR before -> after tax": f"{pc(p['cagr_pre'])} -> {pc(p['headline_net']['cagr'])}", "tax cost (pp/yr)": f"{p['tax_cost'] * 100:.2f}",
             "Max DD": pc(p["headline_net"]["max_drawdown"], 0), "x SPY": f"{p['lens_net']['wealth']:.2f}", "x SPY at half premium": f"{p['lens_half_net']['wealth']:.2f}",
             "worst shortfall": pc(p["lens_net"]["worst"], 0), "ends ahead": pc(p["lens_net"]["share"], 0), "beat and fell less: all / 2010+": f"{pc(p['bfl_all'], 0)} / {pc(p['bfl_2010'], 0)}"}
            for n, p in s["step14"]["portfolios"].items()]
    h = s["step14"]["spy"]["headline"]
    rows.append({"mix": "SPY", "CAGR before -> after tax": f"{pc(h['cagr'])} (no tax)", "Max DD": pc(h["max_drawdown"], 0), "x SPY": "1.00"})
    return tb(rows, list(rows[0]) if False else ["mix", "CAGR before -> after tax", "tax cost (pp/yr)", "Max DD", "x SPY", "x SPY at half premium", "worst shortfall", "ends ahead", "beat and fell less: all / 2010+"])


def t_step15(s: dict) -> str:
    rows = [{"signal": LABEL[sig], "CAGR after tax": pc(p["headline"]["cagr"]), "Max DD": pc(p["headline"]["max_drawdown"], 0), "switches/yr": f"{p['switches_per_year']:.1f}",
             "beat and fell less: all / half / 2010+": f"{pc(p['bfl_all'], 0)} / {pc(p['bfl_half'], 0)} / {pc(p['bfl_2010'], 0)}",
             "risk off into the portfolio: CAGR / Max DD": f"{pc(p['prorata']['headline']['cagr'])} / {pc(p['prorata']['headline']['max_drawdown'], 0)}",
             "Max DD deeper by (pp)": f"{p['prorata']['mdd_deeper'] * 100:.1f}"} for sig, p in s["step15"]["portfolio"].items()]
    return tb(rows, list(rows[0]))


def t_overfit(s: dict) -> str:
    o = s["step15"]["overfit"]
    rows = [{"horizon (years)": k, **{h: pc(o["avg_cagr"][k][h]) for h in map(str, HORIZONS_LONG)}} for k in o["avg_cagr"]]
    return tb(rows, ["horizon (years)", *map(str, HORIZONS_LONG)])


def t_eras(s: dict) -> str:
    o = s["step15"]["overfit"]["eras"]
    cols = list(next(iter(o.values())))
    rows = [{"era": era, **{k: f"{pc(v[k]['cagr'])} / {pc(v[k]['max_drawdown'], 0)}" for k in cols}} for era, v in o.items()]
    return tb(rows, ["era", *cols])


def t_windows_share(s: dict) -> str:
    o = s["step15"]["overfit"]
    rows = [{"horizon (years)": h, "windows": o["n_windows"][h], "EMA125 +-5% beats SMA200, CAGR": pc(o["ema5_beats_sma"][h]["cagr"], 0),
             "EMA125 +-5% beats SMA200, max DD": pc(o["ema5_beats_sma"][h]["max_drawdown"], 0), "EMA125 beats SMA200, CAGR": pc(o["ema_beats_sma"][h], 0)} for h in map(str, HORIZONS_LONG)]
    return tb(rows, list(rows[0]))


def t_grid_top(s: dict) -> str:
    g = s["step16"]["grid"]
    rows = [{"setting": f"{r['kind'].upper()}{int(r['n'])} +-{r['band'] * 100:g}%", "neighbourhood score": pc(r["nb"]), "average 10y CAGR": pc(r["c10"]), "1928-1999": pc(r["early"]),
             "2000-2026": pc(r["late"]), "switches/yr": f"{r['switches']:.1f}"} for r in g["top5"]]
    return tb(rows, list(rows[0]))


def t_band(s: dict) -> str:
    g = s["step16"]["grid"]["bands_sma200"]
    rows = [{"band": f"+-{float(b) * 100:g}%", "average 10y CAGR": pc(v["c10"]), "1928-1999": pc(v["early"]), "2000-2026": pc(v["late"]), "switches/yr": f"{v['switches']:.1f}"} for b, v in g.items()]
    return tb(rows, list(rows[0]))


def t_filters(s: dict) -> str:
    f = s["step16"]["grid"]["filters"]
    rows = [{"filter (slice alone)": LABEL[k], "average 10y CAGR": pc(v["c10"]), "1928-1999": pc(v["early"]), "2000-2026": pc(v["late"]), "switches/yr": f"{v['switches']:.1f}"} for k, v in f.items()]
    return tb(rows, list(rows[0]))


def t_step16(s: dict) -> str:
    rows = [{"signal": LABEL[sig], "switches/yr": f"{p['switches_per_year']:.1f}", "CAGR after tax": pc(p["headline"]["cagr"]), "Max DD": pc(p["headline"]["max_drawdown"], 0),
             "x SPY": f"{p['lens']['wealth']:.2f}", "beat and fell less: all / 2010+": f"{pc(p['bfl_all'], 0)} / {pc(p['bfl_2010'], 0)}", "Covid": pc(p["covid"])} for sig, p in s["step16"]["portfolio"].items()]
    return tb(rows, list(rows[0]))


def t_exit(s: dict) -> str:
    sl, fr = s["sleeve"], s["final_rule"]
    rows = [{"setting": "slice alone, 1962-01-02 to the end, before tax", "exit": "IEF", "CAGR": pc(sl["ief"]["cagr"]), "Max DD": pc(sl["ief"]["max_drawdown"], 0),
             "1962-1999 CAGR": pc(sl["ief"]["eras"]["1962-1999"]["cagr"]), "2000-2026 CAGR": pc(sl["ief"]["eras"]["2000-2026"]["cagr"])},
            {"setting": "slice alone, 1962-01-02 to the end, before tax", "exit": "T-bills", "CAGR": pc(sl["tbills"]["cagr"]), "Max DD": pc(sl["tbills"]["max_drawdown"], 0),
             "1962-1999 CAGR": pc(sl["tbills"]["eras"]["1962-1999"]["cagr"]), "2000-2026 CAGR": pc(sl["tbills"]["eras"]["2000-2026"]["cagr"])}]
    for tag, name in (("FINAL", "IEF"), ("FINAL_TBILL", "T-bills")):
        rows.append({"setting": "portfolio 40 / 40 / 20, 1999-12-31 to the end, after tax", "exit": name, "CAGR": pc(fr[tag]["net"]["cagr"]), "Max DD": pc(fr[tag]["net"]["max_drawdown"], 0),
                     "1962-1999 CAGR": None, "2000-2026 CAGR": None})
    return tb(rows, ["setting", "exit", "CAGR", "Max DD", "1962-1999 CAGR", "2000-2026 CAGR"])


def t_final(s: dict) -> str:
    fr = s["final_rule"]
    rows = []
    for tag, label in (("FINAL", LABEL["FINAL"]), ("FINAL_TBILL", LABEL["FINAL_TBILL"])):
        f = fr[tag]
        rows.append({"portfolio": label, "CAGR before -> after tax": f"{pc(f['pre']['cagr'])} -> {pc(f['net']['cagr'])}", "Max DD after tax": pc(f["net"]["max_drawdown"]),
                     "Sharpe": f"{f['net']['sharpe']:.2f}", "x SPY": f"{f['lens_net']['wealth']:.2f}", "ends ahead": pc(f["lens_net"]["share"], 0),
                     "beat and fell less: all / 2010+": f"{pc(f['bfl_all'], 0)} / {pc(f['bfl_2010'], 0)}", "switches/yr": f"{f['switches_per_year']:.2f}", "Covid": pc(f["covid"]),
                     "$10,000 ends at": f"{f['end_value_10k']:,.0f}"})
    h = fr["SPY"]["headline"]
    rows.append({"portfolio": "SPY", "CAGR before -> after tax": f"{pc(h['cagr'])} (no tax)", "Max DD after tax": pc(h["max_drawdown"]), "Sharpe": f"{h['sharpe']:.2f}", "x SPY": "1.00",
                 "$10,000 ends at": f"{fr['SPY']['end_value_10k']:,.0f}"})
    return tb(rows, ["portfolio", "CAGR before -> after tax", "Max DD after tax", "Sharpe", "x SPY", "ends ahead", "beat and fell less: all / 2010+", "switches/yr", "Covid", "$10,000 ends at"])


def t_bug(s: dict) -> str:
    b = s["final_rule"]["signal_bug"]
    rows = [{"signal": "computed on the panel only (the post's)", "CAGR after tax": pc(b["bugged"]["cagr"], 2), "Max DD": pc(b["bugged"]["max_drawdown"], 1), "x SPY": f"{b['bugged_wealth']:.2f}", "first session on": b["state_bugged_first_on"]},
            {"signal": "computed on SPYSIM's full history", "CAGR after tax": pc(b["fixed"]["cagr"], 2), "Max DD": pc(b["fixed"]["max_drawdown"], 1), "x SPY": f"{b['fixed_wealth']:.2f}", "first session on": b["state_fixed_first_on"]}]
    return tb(rows, ["signal", "CAGR after tax", "Max DD", "x SPY", "first session on"])


ROBUST_LABEL = {"same_close": "switch at the signal's close", "one_session_later": "switch one session later", "daily_rebalance": "rebalance daily",
                "yearly_rebalance": "rebalance yearly", "d_plus_1_rebalance": "rebalance the day after month-end", "exit_tbills": "exit into T-bills"}
SLEEVE_LABEL = {"t_plus_0_same_close": "switch at the signal's close", "t_plus_1_base": "base: switch at the next close", "t_plus_2_one_later": "switch at the close after next"}


def t_robust(s: dict) -> str:
    r = s["robustness"]
    rows = []
    for k, v in r.items():
        if k in ("entries", "sub_periods"):
            continue
        rows.append({"variant": ROBUST_LABEL.get(k, k.replace("_", " ")), "CAGR before tax": pc(v["pre"]["cagr"]), "CAGR after tax": pc(v["net"]["cagr"]), "Max DD after tax": pc(v["net"]["max_drawdown"]), "Sharpe after tax": f"{v['net']['sharpe']:.2f}"})
    for k, v in r["entries"].items():
        rows.append({"variant": f"entry {k}", "CAGR before tax": None, "CAGR after tax": pc(v["final"]["cagr"]), "Max DD after tax": pc(v["final"]["max_drawdown"]), "Sharpe after tax": f"{v['final']['sharpe']:.2f}"})
        rows.append({"variant": f"SPY from {k}", "CAGR before tax": None, "CAGR after tax": pc(v["spy"]["cagr"]), "Max DD after tax": pc(v["spy"]["max_drawdown"]), "Sharpe after tax": f"{v['spy']['sharpe']:.2f}"})
    return tb(rows, ["variant", "CAGR before tax", "CAGR after tax", "Max DD after tax", "Sharpe after tax"])


def t_subperiods(s: dict) -> str:
    rows = [{"period": k, "CAGR": pc(v["cagr"]), "SPY CAGR": pc(v["spy"]["cagr"]), "CAGR gap": pc(v["cagr_gap"]), "Max DD": pc(v["max_drawdown"], 0), "SPY Max DD": pc(v["spy"]["max_drawdown"], 0)}
            for k, v in s["robustness"]["sub_periods"].items()]
    return tb(rows, list(rows[0]))


def t_sleeve_robust(s: dict) -> str:
    sl = s["sleeve"]
    rows = [{"variant": SLEEVE_LABEL.get(k, k), "CAGR": pc(v["cagr"]), "Max DD": pc(v["max_drawdown"], 0)} for k, v in sl["lag"].items()]
    rows += [{"variant": f"cost {k}", "CAGR": pc(v["cagr"]), "Max DD": pc(v["max_drawdown"], 0)} for k, v in sl["cost"].items()]
    rows += [{"variant": "UPRO <-> T-bills from 1927-12-30", "CAGR": pc(sl["tbills_1928"]["cagr"]), "Max DD": pc(sl["tbills_1928"]["max_drawdown"], 0)},
             {"variant": "UPRO <-> T-bills from 1885-03-20", "CAGR": pc(sl["tbills_1885"]["cagr"]), "Max DD": pc(sl["tbills_1885"]["max_drawdown"], 0)}]
    return tb(rows, ["variant", "CAGR", "Max DD"])


def t_gates(s: dict) -> str:
    rows = []
    for k, v in s["gates"].items():
        if not isinstance(v, dict) or "passes" not in v:
            continue
        rows.append({"series": k.replace("_", " "), **{g: ("pass" if ok else "fail") for g, ok in v["passes"].items()}, "required five": "pass" if v["overall_pass"] else "fail"})
    cols = ["series", *dict.fromkeys(g for r in rows for g in r if g not in ("series", "required five")), "required five"]
    return tb(rows, cols)


def t_dsr(s: dict) -> str:
    rows = []
    for k in ("portfolio", "sleeve_tbills_1928", "sleeve_ief_1962"):
        d = s["gates"][k]["detail"]["dsr"]
        rows.append({"series": k.replace("_", " "), "n family": d["n_trials_family"], "n program": d["n_trials_program"], "p (family)": f"{d['p_value_family']:.3f}", "p (program)": f"{d['p_value_program']:.3f}"})
    return tb(rows, list(rows[0]))


def _meas(v) -> str:
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k} {_meas(x)}" for k, x in v.items()) + "}"
    return f"{v:.3f}" if isinstance(v, float) else str(v)


def t_hyp(s: dict) -> str:
    rows = [{"hypothesis": k, "measured": ", ".join(f"{a} {_meas(b)}" for a, b in v.items() if a != "pass"), "result": "pass" if v["pass"] else "fail"} for k, v in s["hypotheses"].items()]
    return tb(rows, ["hypothesis", "measured", "result"])


def t_step13(s: dict) -> str:
    rows = [{"fund": f, "first session": v["first"], "weeks": v["weeks"], "weekly correlation of the trend leg with RSST's": f"{v['corr_weekly']:.2f}",
             "first 22 weeks": None if "corr_first_22_weeks" not in v else f"{v['corr_first_22_weeks']:.2f}"} for f, v in s["step13"].items()]
    return tb(rows, list(rows[0]))


def t_step9(s: dict) -> str:
    ph = s["step9"]["phases"]
    names = {"boom": "Dot-com boom (Dec 94 - Mar 00), per year", "crash": "Dot-com crash (Mar 00 - Oct 02), total", "faang": "FAANG (2013-2021), per year", "y2022": "2022, total",
             "ai": "AI (2023 - May 26), per year", "all": "2000 - May 26, per year"}
    rows = [{"phase": names[k], "SCV": pc(v["SCV"]), "QQQ": pc(v["QQQ"]), "SPY": pc(v["SPY"])} for k, v in ph.items()]
    return tb(rows, ["phase", "SCV", "QQQ", "SPY"])


def t_step9b(s: dict) -> str:
    s9 = s["step9"]
    c, sp = s9["c32"], s9["spy"]
    rows = [{"portfolio": "50 RSST / 25 UPRO / 25 ZROZ", "CAGR": pc(c["cagr"]), "Max DD": pc(c["max_drawdown"], 0), "Sharpe": f"{c['sharpe_post']:.2f}"},
            {"portfolio": "SPY", "CAGR": pc(sp["cagr"]), "Max DD": pc(sp["max_drawdown"], 0), "Sharpe": f"{sp['sharpe_post']:.2f}"}]
    return tb(rows, ["portfolio", "CAGR", "Max DD", "Sharpe"])


def t_step9c(s: dict) -> str:
    w = s["step9"]["windows"]
    rows = [{"window": k.replace("y", "").replace("_", "-"), "SPY": pc(v["spy"]), "mixes (min - max)": f"{pc(v['min'])} - {pc(v['max'])}"} for k, v in w.items()]
    nb = s["step9"]["no_bond_10y_ending_2019"]
    rows += [{"window": f"10-year windows ending by 2019 ({v['windows']}), {k}", "SPY": None, "mixes (min - max)": f"beat SPY in {pc(v['beat_spy_share'], 0)}"} for k, v in nb.items()]
    return tb(rows, ["window", "SPY", "mixes (min - max)"])


def t_data(s: dict) -> str:
    rows = [{"fund": f, "overlap from": r["overlap_from"], "correlation": f"{r['corr']:.5f}", "CAGR gap": f"{r['cagr_gap']:.5f}", "identical": r["identical"], "ER deducted before launch (% a year)": r["deducted"]}
            for f, r in s["data"]["er_rules"].items()]
    return tb(rows, list(rows[0]))


TABLES = (t_parity, t_parity_outside, t_step9, t_step9b, t_step9c, t_step11, t_step12, t_margins, t_covid, t_step13, t_step14, t_step15, t_overfit, t_eras, t_windows_share, t_grid_top, t_band, t_filters,
          t_step16, t_exit, t_final, t_bug, t_robust, t_subperiods, t_sleeve_robust, t_gates, t_dsr, t_hyp, t_data)


# ---- figures ---------------------------------------------------------------------------------------

SUB = "Rebuilt: fund series spliced onto simulations, monthly rebalancing and switch days, 5 bps a side"


def _save(fig, name: str) -> None:
    from oq_tools.report import charts
    charts.save(fig, ASSETS / name)


def figures(s: dict, extra: dict) -> None:
    from oq_tools.report import charts

    S, f_long = extra["S"], extra["f_long"]
    show = ["FINAL", "UPRO_sma_2", "SSO20", "SPMO20", "NOB", "SPY"]
    eq = pd.DataFrame({lab(n): S.curve(n, tax=TAX) / INITIAL for n in show})
    _save(charts.line(eq, title="Growth of 1 after the 15% tax, 2000-2026", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date", subtitle=SUB), "fig01-growth-after-tax.png")

    p11 = s["step11"]["portfolios"]
    df = pd.DataFrame({"max drawdown (deeper is taller)": [-p11[n]["headline"]["max_drawdown"] for n in STEP11]}, index=[LABEL[n] for n in STEP11])
    _save(charts.bar(df, title="Step 11: maximum drawdown of RSST 40 / GDE 40 with 20% of each satellite", value_format="{:.0%}", orientation="h", y_title=None,
                     subtitle="Before tax, 5 bps a side; the number at each bar is the maximum drawdown"), "fig02-step11-drawdown.png")

    m = s["step12"]["margins"]
    names = ["UPRO_SMA", "UPRO_sma_2", "SSO21", "SPMO20", "NOB"]
    dm = pd.DataFrame({lab(n): [m[n][k] for k in m[n]] for n in names}, index=[float(k) * 100 for k in m["UPRO_SMA"]])
    _save(charts.line(dm, title="Windows from 2010 that beat SPY and fall less, by required margin", percent=True, dashes=True, x_title="required margin on the maximum drawdown (pp)",
                      y_title="share of windows", subtitle="3, 5, 10, 15 and 20 years, weighted by length; before tax"), "fig03-beat-and-fell-less-margin.png")

    cv = s["step12"]["covid"]
    dc = pd.DataFrame({"Covid peak to trough": [cv[n] for n in sorted(cv, key=lambda k: cv[k])]}, index=[lab(n) for n in sorted(cv, key=lambda k: cv[k])])
    _save(charts.bar(dc, title="Covid crash, peak to trough (2020-02-19 to 2020-03-23)", value_format="{:.1%}", orientation="h", subtitle=SUB), "fig04-covid.png")

    dd = pd.DataFrame({"risk off into T-bills": S.curve("UPRO_SMA", tax=TAX), "risk off into RSST / GDE": S.curve("UPRO_sma_PR", tax=TAX)})
    dd = dd / dd.cummax() - 1
    _save(charts.line(dd, title="Drawdown of 40 RSST / 40 GDE / 20 UPRO with SMA200, after tax", percent=True, dashes=True, y_title="drawdown", x_title="date",
                      subtitle="Where the 20% goes when the signal is off"), "fig05-risk-off-drawdown.png")

    er = s["step15"]["overfit"]["eras"]
    cols = list(next(iter(er.values())))
    de = pd.DataFrame({k: [er[e][k]["cagr"] for e in er] for k in cols if k != "UPRO"}, index=list(er))
    _save(charts.bar(de, title="CAGR of the UPRO slice by era and signal", value_format="{:.1%}", y_title="CAGR", subtitle="UPRO <-> T-bills, 5 bps a side, before tax"), "fig06-era-cagr.png")

    gap = extra["x15"]["gap10"]
    _save(charts.line(pd.DataFrame({"EMA125 +-5% minus SMA200": gap}), title="10-year CAGR of EMA125 +-5% minus SMA200, by window start", percent=True, y_title="CAGR difference",
                      x_title="start of the window", subtitle="UPRO slice alone, 1928-2026"), "fig07-band-gap-by-start.png")

    t = extra["x16"]["table"]
    for kind, name, fig in (("sma", "SMA", "fig08-grid-sma.png"), ("ema", "EMA", "fig09-grid-ema.png")):
        piv = t[t["kind"] == kind].pivot(index="n", columns="band", values="c10")
        piv.columns = [f"band {b * 100:g}%" for b in piv.columns]
        piv.index = [f"{n} d" for n in piv.index]
        txt = piv.map(lambda x: f"{x * 100:.1f}")
        _save(charts.heatmap(piv, title=f"Average 10-year CAGR of the {name} grid, 1928-2026", text=txt, subtitle="Rows: lookback in days; columns: band; each cell is printed in %"), fig)

    sm = t[(t["kind"] == "sma") & (t["n"] == 200)].set_index("band")
    db = pd.DataFrame({"1928-2026 average 10y": sm["c10"], "1928-1999": sm["early"], "2000-2026": sm["late"]})
    db.index = [b * 100 for b in db.index]
    _save(charts.line(db, title="SMA200 on the UPRO slice, by band width", percent=True, dashes=True, x_title="band (+-%)", y_title="CAGR", subtitle="UPRO <-> T-bills, before tax"), "fig10-band-curve.png")

    lv = {"UPRO <-> IEF": alone(f_long, "sma_2", off="IEF", start="1962-01-02")["level"], "UPRO <-> T-bills": alone(f_long, "sma_2", start="1962-01-02")["level"],
          "SPY": buy_hold(f_long, "SPY", "1962-01-02", None)}
    de = pd.DataFrame(lv)
    _save(charts.line(de, title="The slice alone, 1962-2026: exit into IEF against T-bills", log=True, benchmark="SPY", dashes=True, y_title="growth of 1 (log)", x_title="date",
                      subtitle="SMA200 +-2%, 5 bps a leg per switch, before tax"), "fig11-exit-asset.png")


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.ndarray):
        return _plain(o.tolist())
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer, np.floating)):
        return o.item()
    if isinstance(o, (datetime.date, pd.Timestamp)):
        return o.isoformat()
    return o


def main() -> None:
    summary, extra = run()
    RESULTS.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    summary = _plain(summary)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n")
    figures(summary, extra)
    (RESULTS / "tables.md").write_text("\n\n".join(f"<!-- {t.__name__} -->\n{t(summary)}" for t in TABLES) + "\n")
    pd.DataFrame(summary["parity"]["cells"]).to_csv(RESULTS / "parity.csv", index=False)
    extra["x16"]["table"].to_csv(RESULTS / "grid.csv", index=False)
    print(json.dumps(summary["verdicts"]))


if __name__ == "__main__":
    main()
