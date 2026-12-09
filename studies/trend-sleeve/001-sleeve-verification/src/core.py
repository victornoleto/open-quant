"""Study trend-sleeve/001: the rules that check the 20% slice (SMA200 +-2% on SPY -> UPRO, IEF when off): an independent band and look-ahead cuts, the alignment of the execution dates and the
cost and tax identities, the simulated series against the real ones, the return anatomy (episodes, drawdowns, attribution, crises), the difference curve that lets the gates read the
slice against SPY or against the portfolio without it, and the parallel diversifiers (the inverse-volatility weight, the slice weights, the paired Sharpe bootstrap).

Study return-stacking/004's code (the signal, the position, the target weights of a slice, the portfolio curve) and study portfolio/000's (the portfolio and its `FS` setup) are loaded from their files, never
copied and never edited; the signals come from `oq_tools.signals`. The anatomy is ported from the legacy `tat-anatomy`, adapted, not imported.

Everything takes plain arrays or series, so the tests run on synthetic prices.
"""

from __future__ import annotations

import importlib.util
import math
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from oq_tools.validation.bootstrap import stationary_indices

TRADING_DAYS = 252
STUDY = Path(__file__).resolve().parents[1]
STUDIES = STUDY.parents[1]
META = yaml.safe_load((STUDY / "meta.yaml").read_text())
INITIAL = 10_000.0
TBILL = "TBILL"          # CASHX (T-bills) held as an asset: the simulator keeps a column named CASH as uninvested money with no interest (study trend-sleeve/002 and portfolio/000 do the same)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@cache
def load_015():
    """Study portfolio/000's core (the one bar, `cited`, `scaled`, `gold_state`), under another module name; it also loads study return-stacking/004's code."""
    return _load("core_015", STUDIES / "portfolio/000-return-stacking-final-portfolio" / "src" / "core.py")


def load_013():
    """Study return-stacking/004's core (the signal, the position, the target weights of a slice, the portfolio curve)."""
    return load_015().load_013()


def load_run_013():
    """Study return-stacking/004's run (`Setup`, `head`, `cagr_bootstrap`, `build`)."""
    return load_015().load_run_013()


@cache
def load_run_015():
    """Study portfolio/000's run (`FS`, `SPECS`, `extended`, `BASE_F`): its module imports a sibling called `core`, so that name is pointed at study portfolio/000's core while it loads and put back
    after, with `sys.path` as it was (this study's own `core` stays this one)."""
    saved_path, saved_core = list(sys.path), sys.modules.get("core")
    sys.modules["core"] = load_015()
    try:
        return _load("run_015", STUDIES / "portfolio/000-return-stacking-final-portfolio" / "src" / "run.py")
    finally:
        sys.path[:] = saved_path
        if saved_core is None:
            sys.modules.pop("core", None)
        else:
            sys.modules["core"] = saved_core


# ---- H1: the independent band and the look-ahead cuts -------------------------------------------------

def band_loop(px: pd.Series, n: int, enter: float, exit: float) -> pd.Series:
    """The SMA band written as a plain loop, independent of `oq_tools.signals`: off until `n` closes exist; then on when the close is above (1 + `enter`) times the average of the last `n`
    closes (today included), off when it is at or below (1 - `exit`) times it, held in between; it starts off."""
    v = np.asarray(px, dtype=float)
    state, out = 0, np.zeros(len(v), dtype=int)
    for i in range(n - 1, len(v)):
        ref = float(np.mean(v[i - n + 1:i + 1]))
        if v[i] > ref * (1 + enter):
            state = 1
        elif v[i] <= ref * (1 - exit):
            state = 0
        out[i] = state
    return pd.Series(out, px.index)


def lookahead_cuts(px: pd.Series, fn, *, n: int = 20, seed: int = 0, min_len: int = 300) -> dict:
    """The state computed on the panel cut at `n` random sessions (each with at least `min_len` closes) against the full panel's state up to that session: `fn(series)` returns the state
    series. A causal signal passes every cut; one that reads the future does not."""
    full = fn(px)
    pool = np.arange(min_len, len(px) - 1)
    if len(pool) < n:
        raise ValueError(f"cannot draw {n} cuts with at least {min_len} closes from {len(px)} sessions: lower min_len or n")
    cuts = np.sort(np.random.default_rng(seed).choice(pool, n, replace=False))
    failed = [str(px.index[k].date()) for k in cuts if not fn(px.iloc[:k + 1]).equals(full.iloc[:k + 1])]
    return {"n": int(n), "passed": int(n - len(failed)), "dates": [str(px.index[k].date()) for k in cuts], "failed_dates": failed, "seed": int(seed)}


# ---- H2: execution dates, cost and tax ----------------------------------------------------------------

def slice_curve(state: pd.Series, funds: pd.DataFrame, on: str, off: str, *, lag: int = 1, cost: float = 0.0, tax: float = 0.0, freq: str = "M") -> pd.Series:
    """Equity of a slice alone (100% in `on` while the state of `lag` sessions earlier is 1, in `off` otherwise) through study return-stacking/004's simulator."""
    c13 = load_013()
    return c13.portfolio_curve(c13.sleeve_weights(state, {}, 1.0, on, off, "asset", lag), funds, cost, tax=tax, freq=freq)


def first_change_after(state: pd.Series, date) -> int:
    """The position of the first session after `date` on which the state differs from the session before."""
    start = int(state.index.searchsorted(pd.Timestamp(date), side="right"))
    v = state.to_numpy()
    for p in range(max(start, 1), len(v)):
        if v[p] != v[p - 1]:
            return p
    raise ValueError(f"no change of state after {pd.Timestamp(date).date()}")


def alignment(nav_ret: pd.Series, old_ret: pd.Series, new_ret: pd.Series, pos: int, *, offsets=range(5), tol: float = 1e-12) -> list[dict]:
    """Which asset the NAV carries at `pos` + each offset: "old" when its daily return is the old asset's (to `tol`), "new" when it is the new one's, "none" when it is neither (an old and a
    new asset with the same return that day read "old"). `residual` is the smaller of the two gaps."""
    rows = []
    for k in offsets:
        r, o, n = float(nav_ret.iloc[pos + k]), float(old_ret.iloc[pos + k]), float(new_ret.iloc[pos + k])
        gap_o, gap_n = abs(r - o), abs(r - n)
        rows.append({"offset": int(k), "date": str(nav_ret.index[pos + k].date()), "nav": r, "old": o, "new": n, "residual": min(gap_o, gap_n),
                     "tracks": "old" if gap_o < tol else "new" if gap_n < tol else "none"})
    return rows


def first_new_asset_offset(rows: list[dict]) -> int | None:
    """The first offset from which the NAV carries the new asset and keeps it, None when it never settles on it."""
    for i, r in enumerate(rows):
        if all(x["tracks"] == "new" for x in rows[i:]):
            return r["offset"]
    return None


def expected_switch_loss(cost: float) -> float:
    """The share of the NAV lost on a full-switch day at `cost` a side: the simulator leaves room for the fees in the target, so it sells the whole slice (value 1, fee `cost`) and buys
    1 - 2 x cost: `cost` x (sold + bought) = 2c - 2c^2."""
    return cost * (1 + (1 - 2 * cost))


def switch_loss(paid: pd.Series, free: pd.Series, pos: int) -> float:
    """The share of the NAV that the cost took on the session at `pos`: 1 less the ratio of the cost curve to the free one, session over session (earlier costs cancel)."""
    ratio = paid / free
    return float(1 - ratio.iloc[pos] / ratio.iloc[pos - 1])


def tax_case(rate: float = 0.15) -> dict:
    """A synthetic case with a known answer: a slice that holds an asset growing 0.1% a day, switches in July 2020 to a flat one, no cost. The gain realised in 2020 is the free NAV on the
    switch session less the 10,000 invested; the tax comes out on the first session of 2021 and never again."""
    c13 = load_013()
    idx = pd.bdate_range("2020-01-01", "2022-01-31")
    funds = pd.DataFrame({"X": 1.001 ** np.arange(len(idx)), "Y": 1.0}, idx)
    at = int(idx.searchsorted(pd.Timestamp("2020-07-01")))
    state = pd.Series(1, idx)
    state.iloc[at:] = 0
    free = slice_curve(state, funds, "X", "Y", lag=1, cost=0.0)
    net = slice_curve(state, funds, "X", "Y", lag=1, cost=0.0, tax=rate)
    gain = float(free.iloc[at + 1] - INITIAL)
    paid = (free - net).to_numpy()
    jumps = np.flatnonzero(np.abs(np.diff(paid, prepend=0.0)) > 1e-9)
    return {"gain": gain, "tax_expected": rate * gain, "tax_paid": float(paid[-1]), "payments": int(len(jumps)), "first_payment": str(idx[jumps[0]].date()) if len(jumps) else None}


# ---- H3: the simulated series against the real ones ---------------------------------------------------

def track_check(sim: pd.Series, real: pd.Series, *, start: str | None = None) -> dict:
    """The simulated level series against the real one on their common sessions (from `start` on): the correlation of the daily returns and the annualised difference (sim less real)
    over the period; the first session is the base day."""
    both = pd.concat([sim, real], axis=1, keys=["sim", "real"]).dropna()
    if start is not None:
        both = both.loc[pd.Timestamp(start):]
    if len(both) < 2:
        raise ValueError("the two series have no overlap of at least two sessions: pick another period")
    r = both.pct_change().dropna()
    years = (both.index[-1] - both.index[0]).days / 365.25
    cagr = both.iloc[-1] / both.iloc[0]
    sim_cagr, real_cagr = float(cagr["sim"] ** (1 / years) - 1), float(cagr["real"] ** (1 / years) - 1)
    return {"corr": float(r["sim"].corr(r["real"])), "cagr_sim": sim_cagr, "cagr_real": real_cagr, "cagr_diff": sim_cagr - real_cagr, "n": int(len(r)), "from": str(r.index[0].date()), "to": str(r.index[-1].date())}


# ---- the anatomy (ported from the legacy `tat-anatomy`) -------------------------------------------------

def episodes(nav: pd.Series, held: pd.Series, spy: pd.Series, upro: pd.Series, ief: pd.Series, whipsaw_days: int = 63) -> pd.DataFrame:
    """One episode per continuous run of days with the same `held` asset (1 = UPRO, 0 = the exit). For each: the return of the slice, of SPY, of UPRO and of IEF over it, the maximum fall inside
    it; for the on ones, the drag of daily leverage (UPRO against 3 x SPY compounded), the loss given back from the episode's peak to its exit and whether it is a whipsaw (shorter than
    `whipsaw_days` sessions and a loss); for the off ones, the rise of SPY from its trough to the re-entry."""
    grp = (held != held.shift()).cumsum()
    rows = []
    for _, g in held.groupby(grp):
        a, b = g.index[0], g.index[-1]
        i0 = nav.index.get_loc(a)
        prev = nav.index[i0 - 1] if i0 > 0 else a
        sl = nav.loc[prev:b]
        spy_s, upro_s, ief_s = (x.loc[prev:b] for x in (spy, upro, ief))
        on = int(g.iloc[0])
        r = {"start": a, "end": b, "on": on, "days": int(len(g)), "ret": float(sl.iloc[-1] / sl.iloc[0] - 1), "spy": float(spy_s.iloc[-1] / spy_s.iloc[0] - 1),
             "upro": float(upro_s.iloc[-1] / upro_s.iloc[0] - 1), "ief": float(ief_s.iloc[-1] / ief_s.iloc[0] - 1), "mdd_in": float((sl / sl.cummax() - 1).min()), "whipsaw": False}
        if on:
            r["lev_drag"] = (1 + r["upro"]) / (1 + 3 * r["spy"]) - 1 if 1 + 3 * r["spy"] > 0 else np.nan
            r["giveback"] = float(sl.iloc[-1] / sl.max() - 1)
            r["whipsaw"] = bool(r["days"] < whipsaw_days and r["ret"] < 0)
        else:
            r["missed_rebound_spy"] = float(spy_s.iloc[-1] / spy_s.min() - 1)
        rows.append(r)
    return pd.DataFrame(rows)


def drawdowns(nav: pd.Series, held: pd.Series, dd_min: float = 0.20) -> pd.DataFrame:
    """The drawdowns of the slice with a fall of at least `dd_min`: peak, trough, recovery (None when the sample ends first), depth, sessions down, and the log-return between the peak and
    the trough made on and off, plus the number of changes of state in it (0 = no exit)."""
    dd = nav / nav.cummax() - 1
    lr = np.log(nav).diff().fillna(0)
    out, t, n = [], 0, len(nav)
    while t < n:
        if dd.iloc[t] < 0:
            s = t - 1
            while t < n and dd.iloc[t] < 0:
                t += 1
            e = t                                    # the first session back at the peak (or the end of the sample)
            seg = dd.iloc[s + 1:e]
            if -seg.min() >= dd_min:
                trough, peak = seg.idxmin(), nav.index[s]
                w = slice(peak, trough)
                out.append({"peak": peak, "trough": trough, "recovery": nav.index[e] if e < n else None, "depth": float(seg.min()), "days_down": int(nav.index.get_loc(trough) - s),
                            "days_total": int((e if e < n else n - 1) - s), "loss_on": float(lr.loc[w][held.loc[w] == 1].sum()), "loss_off": float(lr.loc[w][held.loc[w] == 0].sum()),
                            "switches": int((held.loc[w].diff().abs() > 0).sum())})
        t += 1
    return pd.DataFrame(out)


def attribution(gross: pd.Series, net: pd.Series, ep: pd.DataFrame, held: pd.Series) -> dict:
    """Where the log-return of the slice comes from, in points a year: the long on episodes, the whipsaws, the time in the exit asset; the tax is the net less the gross; plus the
    counts, the median give-back before the exit, the leverage drag, the losing exit episodes and the share of days on."""
    yrs = (gross.index[-1] - gross.index[0]).days / 365.25
    lg = np.log1p(ep["ret"])
    on, off = ep[ep["on"] == 1], ep[ep["on"] == 0]
    total_gross, total_net = float(np.log(gross.iloc[-1] / gross.iloc[0])) / yrs, float(np.log(net.iloc[-1] / net.iloc[0])) / yrs
    return {"years": float(yrs), "total_gross": total_gross, "total_net": total_net, "on_trend": float(lg[(ep["on"] == 1) & ~ep["whipsaw"]].sum() / yrs),
            "on_whipsaw": float(lg[(ep["on"] == 1) & ep["whipsaw"]].sum() / yrs), "off": float(lg[ep["on"] == 0].sum() / yrs), "tax": total_net - total_gross,
            "n_on": int(len(on)), "n_off": int(len(off)), "n_whipsaw": int(on["whipsaw"].sum()), "giveback_median": float(on["giveback"].median()),
            "giveback_sum_log": float(np.log1p(on["giveback"]).sum() / yrs), "lev_drag_sum_log": float(np.log1p(on["lev_drag"].dropna()).sum() / yrs),
            "off_ief_neg_sum_log": float(np.log1p(off["ret"][off["ret"] < 0]).sum() / yrs), "missed_rebound_median_spy": float(off["missed_rebound_spy"].median()),
            "time_on": float(held.reindex(gross.index).mean())}


def crises(nav: pd.Series, held: pd.Series, spy: pd.Series, upro: pd.Series, windows: dict) -> pd.DataFrame:
    """The slice, SPY and UPRO held over each named window (first to last session inside it), the share of the window on UPRO, the state on its first day, the first exit and what SPY had
    lost by then, and the changes of state; a window with fewer than two sessions is left out."""
    rows = []
    for name, (a, b) in windows.items():
        s = nav.loc[a:b]
        if len(s) < 2:
            continue
        h = held.reindex(s.index)
        sp, up = spy.loc[a:b], upro.loc[a:b]
        exits = h.index[(h.diff() == -1).to_numpy()]
        sl = float(s.iloc[-1] / s.iloc[0] - 1)
        ur = float(up.iloc[-1] / up.iloc[0] - 1)
        rows.append({"crisis": str(name), "start": str(a), "end": str(b), "slice": sl, "spy": float(sp.iloc[-1] / sp.iloc[0] - 1), "upro": ur, "slice_minus_upro": sl - ur,
                     "on_at_start": int(h.iloc[0]), "share_on": float(h.mean()), "first_exit": str(exits[0].date()) if len(exits) else None,
                     "spy_at_exit": float(sp.loc[:exits[0]].iloc[-1] / sp.iloc[0] - 1) if len(exits) else None, "switches": int((h.diff().abs() > 0).sum())})
    return pd.DataFrame(rows)


# ---- the gates: the difference curve ----------------------------------------------------------------------

def diff_equity(a: pd.Series, b: pd.Series, initial: float = 1.0) -> pd.Series:
    """The curve of the daily log-return difference of `a` over `b`: `initial` x exp(cumulative sum of log r_a - log r_b). The gates read it as an equity curve: a flat one when the two are the same."""
    if not a.index.equals(b.index):
        raise ValueError("the two curves must share the same sessions: align them before taking the difference")
    d = (np.log(a).diff() - np.log(b).diff()).fillna(0.0)
    return initial * np.exp(d.cumsum())


# ---- the diversifier --------------------------------------------------------------------------------------

def iv_weight(ra: pd.Series, rb: pd.Series, window: int = 756) -> pd.Series:
    """Daily target weight of `a` in a two-way split proportional to 1 / the daily volatility over the last `window` sessions: read at the last session of each month and traded one session
    later, 50 / 50 until `window` sessions of history exist."""
    sa, sb = ra.rolling(window).std(), rb.rolling(window).std()
    iv = (1 / sa) / (1 / sa + 1 / sb)
    me = np.unique(pd.Series(np.arange(len(ra)), ra.index).groupby(ra.index.to_period("M")).max().to_numpy())
    fixed = pd.Series(np.nan, ra.index)
    fixed.iloc[me] = iv.iloc[me]
    return fixed.ffill().shift(1).fillna(0.5)


def diversifier_weights(on: pd.Series, slice_id: str, w_tat: pd.Series, gold_on: pd.Series) -> pd.DataFrame:
    """Daily target weights of the TAT (`w_tat` of the portfolio: UPRO while `on` is 1, IEF while 0) beside the rest in one slice: D0 T-bills (CASHX), D1 managed futures (MF), D2 gold (GLD), D3 gold
    while `gold_on` is 1 and IEF otherwise, D4 half MF and half gold. `on` and `gold_on` are the states of the sessions on which the targets are held (already lagged)."""
    rest = 1 - w_tat
    w = pd.DataFrame({"UPRO": w_tat * on, "IEF": w_tat * (1 - on)})
    if slice_id == "D0":
        w[TBILL] = rest
    elif slice_id == "D1":
        w["MF"] = rest
    elif slice_id == "D2":
        w["GLD"] = rest
    elif slice_id == "D3":
        w["GLD"] = rest * gold_on
        w["IEF"] = w["IEF"] + rest * (1 - gold_on)
    elif slice_id == "D4":
        w["MF"], w["GLD"] = rest / 2, rest / 2
    else:
        raise ValueError(f"unknown slice {slice_id!r}: the registered slices are D0 to D4")
    return w


def splice_returns(first: pd.Series, second: pd.Series, cutover) -> pd.Series:
    """Daily returns of `first` up to and including `cutover` and of `second` after it; raises on a gap (a missing return beyond the first session)."""
    r = first.where(first.index <= pd.Timestamp(cutover), second)
    if r.iloc[1:].isna().any():
        raise ValueError(f"the spliced series has a gap on {r.index[1:][r.iloc[1:].isna().to_numpy()][0].date()}: check the cutover {pd.Timestamp(cutover).date()}")
    return r


def sharpe_of(excess) -> float:
    """Annualised Sharpe of monthly excess returns: mean over the sample standard deviation, times the square root of 12; 0 when flat."""
    x = np.asarray(excess, dtype=float)
    sd = x.std(ddof=1)
    return float(x.mean() / sd * math.sqrt(12)) if sd > 1e-12 else 0.0


def monthly_excess(nav: pd.Series, cash: pd.Series) -> pd.Series:
    """Monthly returns of `nav` less the cash level's, read at the base day and each month end, indexed by month (the first is the partial month after the base day)."""
    pos = np.unique(np.r_[0, pd.Series(np.arange(len(nav)), nav.index).groupby(nav.index.to_period("M")).max().to_numpy()])
    n, c = nav.to_numpy(float)[pos], cash.reindex(nav.index).ffill().to_numpy(float)[pos]
    return pd.Series(n[1:] / n[:-1] - c[1:] / c[:-1], nav.index[pos[1:]].to_period("M"))


def sharpe_p(a: pd.Series, b: pd.Series, *, paths: int = 5000, mean_block: float = 12, seed: int = 0) -> float:
    """P(Sharpe of `a` above Sharpe of `b`): paired stationary bootstrap of two monthly excess-return series of the same months (the same resampled months for both)."""
    x = np.column_stack([np.asarray(a, dtype=float), np.asarray(b, dtype=float)])
    n = len(x)
    rng = np.random.default_rng(seed)
    wins = 0
    for _ in range(paths):
        y = x[stationary_indices(n, n, mean_block, rng)]
        sd = y.std(axis=0, ddof=1)
        s = np.divide(y.mean(axis=0), sd, out=np.zeros(2), where=sd > 1e-12)
        wins += s[0] > s[1]
    return float(wins / paths)
